"""Wardrobe item CRUD, filtering, and favorite toggle routes."""

import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, verify_csrf
from app.core.security import garment_analyze_rate_limiter, garment_enhance_rate_limiter, utcnow
from app.models.models import User, WardrobeItem
from app.schemas.schemas import (
    GarmentAnalysisOut,
    WardrobeFiltersOut,
    WardrobeItemOut,
    WardrobeListOut,
    item_to_out,
)
from app.services import ai_stylist, storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/wardrobe", tags=["wardrobe"])


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _clean_required(value: str, field_name: str, max_len: int, lowercase: bool = False) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{field_name} cannot be empty.",
        )
    if len(cleaned) > max_len:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{field_name} must be {max_len} characters or fewer.",
        )
    return cleaned.lower() if lowercase else cleaned


def _clean_optional(value: str | None, field_name: str, max_len: int) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_len:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{field_name} must be {max_len} characters or fewer.",
        )
    return cleaned


def _get_owned_item(db: Session, user_id: int, item_id: int) -> WardrobeItem:
    item = db.execute(
        select(WardrobeItem).where(
            WardrobeItem.id == item_id,
            WardrobeItem.user_id == user_id,
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wardrobe item not found.",
        )
    return item


def _build_filters(db: Session, user_id: int) -> WardrobeFiltersOut:
    rows = db.execute(
        select(
            WardrobeItem.category,
            WardrobeItem.color,
            WardrobeItem.season,
        ).where(WardrobeItem.user_id == user_id)
    ).all()
    categories = sorted({r[0] for r in rows if r[0]})
    colors = sorted({r[1] for r in rows if r[1]})
    seasons = sorted({r[2] for r in rows if r[2]})
    return WardrobeFiltersOut(
        categories=categories,
        colors=colors,
        seasons=seasons,
    )


@router.get("", response_model=WardrobeListOut)
def list_wardrobe_items(
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=40),
    color: str | None = Query(default=None, max_length=40),
    season: str | None = Query(default=None, max_length=30),
    favorite: bool | None = Query(default=None),
    sort: str = Query(default="newest"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WardrobeListOut:
    """List the authenticated user's wardrobe items with search, filtering, and sorting."""
    stmt = select(WardrobeItem).where(WardrobeItem.user_id == user.id)

    if search and search.strip():
        pattern = f"%{_escape_like(search.strip())}%"
        stmt = stmt.where(
            or_(
                WardrobeItem.name.ilike(pattern, escape="\\"),
                WardrobeItem.brand.ilike(pattern, escape="\\"),
                WardrobeItem.description.ilike(pattern, escape="\\"),
                WardrobeItem.category.ilike(pattern, escape="\\"),
                WardrobeItem.color.ilike(pattern, escape="\\"),
            )
        )

    if category and category.strip():
        stmt = stmt.where(WardrobeItem.category == category.strip().lower())
    if color and color.strip():
        stmt = stmt.where(WardrobeItem.color == color.strip().lower())
    if season and season.strip():
        stmt = stmt.where(WardrobeItem.season == season.strip().lower())
    if favorite is not None:
        stmt = stmt.where(WardrobeItem.is_favorite.is_(favorite))

    order_map = {
        "newest": (desc(WardrobeItem.created_at), desc(WardrobeItem.id)),
        "oldest": (asc(WardrobeItem.created_at), asc(WardrobeItem.id)),
        "name_asc": (asc(WardrobeItem.name), asc(WardrobeItem.id)),
        "name_desc": (desc(WardrobeItem.name), desc(WardrobeItem.id)),
    }
    order_clause = order_map.get(sort, order_map["newest"])
    stmt = stmt.order_by(*order_clause)

    items = db.execute(stmt).scalars().all()
    filters = _build_filters(db, user.id)

    return WardrobeListOut(
        items=[item_to_out(item) for item in items],
        total=len(items),
        filters=filters,
    )


async def _process_and_store_wardrobe_image(
    user_id: int,
    upload: UploadFile,
    *,
    enhance_photo: bool,
    name: str,
    category: str,
    color: str,
) -> str:
    """Validate an uploaded garment photo, optionally polish via Gemini, and persist it."""
    clean_img = await storage.load_uploaded_image(upload)
    enhanced_img = None
    try:
        if (
            enhance_photo
            and settings.ENABLE_GARMENT_PHOTO_ENHANCEMENT
            and settings.GEMINI_API_KEY.strip()
        ):
            if garment_enhance_rate_limiter.check(
                key=f"enhance:{user_id}",
                limit=settings.GARMENT_ENHANCE_RATE_LIMIT_PER_HOUR,
                window_seconds=3600,
            ):
                enhanced_img = await run_in_threadpool(
                    ai_stylist.enhance_garment_photo,
                    clean_img,
                    name=name,
                    category=category,
                    color=color,
                )
            else:
                logger.warning(
                    "Garment photo enhancement rate limit reached for user_id=%d; saving original image.",
                    user_id,
                )
        target_img = enhanced_img if enhanced_img is not None else clean_img
        return storage.save_pil_image("wardrobe", user_id, target_img, quality=90)
    finally:
        if enhanced_img is not None:
            try:
                enhanced_img.close()
            except Exception:
                pass
        try:
            clean_img.close()
        except Exception:
            pass


@router.post("/analyze", response_model=GarmentAnalysisOut)
async def analyze_wardrobe_image(
    image: UploadFile = File(...),
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
) -> GarmentAnalysisOut:
    """Analyze an uploaded garment photo with Gemini vision to prefill item metadata."""
    if not garment_analyze_rate_limiter.check(
        key=f"analyze:{user.id}",
        limit=settings.GARMENT_ANALYZE_RATE_LIMIT_PER_HOUR,
        window_seconds=3600,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Hourly AI photo scan limit reached. You can fill fields manually.",
        )

    try:
        clean_img = await storage.load_uploaded_image(image)
    except storage.FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except storage.InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    try:
        metadata = await run_in_threadpool(ai_stylist.analyze_garment_metadata, clean_img)
    except ai_stylist.AiNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ai_stylist.AiServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    finally:
        try:
            clean_img.close()
        except Exception:
            pass

    return GarmentAnalysisOut(**metadata)


@router.post("", response_model=WardrobeItemOut, status_code=status.HTTP_201_CREATED)
async def create_wardrobe_item(
    name: str = Form(...),
    category: str = Form(...),
    color: str = Form(...),
    season: str = Form("all-season"),
    brand: str | None = Form(None),
    size: str | None = Form(None),
    description: str | None = Form(None),
    is_favorite: bool = Form(False),
    enhance_photo: bool = Form(True),
    image: UploadFile = File(...),
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    """Create a new wardrobe item with a validated, optionally AI-polished studio image."""
    current_count = db.execute(
        select(func.count(WardrobeItem.id)).where(WardrobeItem.user_id == user.id)
    ).scalar_one()
    if int(current_count or 0) >= settings.MAX_WARDROBE_ITEMS_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Wardrobe item limit reached ({settings.MAX_WARDROBE_ITEMS_PER_USER}).",
        )

    clean_name = _clean_required(name, "Name", 120)
    clean_category = _clean_required(category, "Category", 40, lowercase=True)
    clean_color = _clean_required(color, "Color", 40, lowercase=True)
    clean_season = _clean_required(season, "Season", 30, lowercase=True)
    clean_brand = _clean_optional(brand, "Brand", 80)
    clean_size = _clean_optional(size, "Size", 30)
    clean_description = _clean_optional(description, "Description", 2000)

    try:
        image_path = await _process_and_store_wardrobe_image(
            user.id,
            image,
            enhance_photo=bool(enhance_photo),
            name=clean_name,
            category=clean_category,
            color=clean_color,
        )
    except storage.FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except storage.InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    now = utcnow()
    item = WardrobeItem(
        user_id=user.id,
        name=clean_name,
        category=clean_category,
        color=clean_color,
        season=clean_season,
        brand=clean_brand,
        size=clean_size,
        description=clean_description,
        is_favorite=bool(is_favorite),
        image_path=image_path,
        created_at=now,
        updated_at=now,
    )
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete_stored_file(image_path)
        raise

    db.refresh(item)
    return item_to_out(item)


@router.get("/{item_id}", response_model=WardrobeItemOut)
def get_wardrobe_item(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    """Fetch a single wardrobe item owned by the current user."""
    item = _get_owned_item(db, user.id, item_id)
    return item_to_out(item)


@router.put("/{item_id}", response_model=WardrobeItemOut)
async def update_wardrobe_item(
    item_id: int,
    name: str | None = Form(None),
    category: str | None = Form(None),
    color: str | None = Form(None),
    season: str | None = Form(None),
    brand: str | None = Form(None),
    size: str | None = Form(None),
    description: str | None = Form(None),
    is_favorite: bool | None = Form(None),
    enhance_photo: bool = Form(True),
    image: UploadFile | None = File(None),
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    """Update fields and/or replace the image of an existing wardrobe item."""
    item = _get_owned_item(db, user.id, item_id)

    if name is not None:
        item.name = _clean_required(name, "Name", 120)
    if category is not None:
        item.category = _clean_required(category, "Category", 40, lowercase=True)
    if color is not None:
        item.color = _clean_required(color, "Color", 40, lowercase=True)
    if season is not None:
        item.season = _clean_required(season, "Season", 30, lowercase=True)
    if brand is not None:
        item.brand = _clean_optional(brand, "Brand", 80)
    if size is not None:
        item.size = _clean_optional(size, "Size", 30)
    if description is not None:
        item.description = _clean_optional(description, "Description", 2000)
    if is_favorite is not None:
        item.is_favorite = bool(is_favorite)

    new_image_path: str | None = None
    if image is not None and image.filename:
        try:
            new_image_path = await _process_and_store_wardrobe_image(
                user.id,
                image,
                enhance_photo=bool(enhance_photo),
                name=item.name,
                category=item.category,
                color=item.color,
            )
        except storage.FileTooLargeError as exc:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=str(exc),
            ) from exc
        except storage.InvalidImageError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        item.image_path = new_image_path

    item.updated_at = utcnow()
    try:
        db.commit()
    except Exception:
        db.rollback()
        if new_image_path:
            storage.delete_stored_file(new_image_path)
        raise

    db.refresh(item)
    return item_to_out(item)


@router.patch("/{item_id}/favorite", response_model=WardrobeItemOut)
def toggle_favorite(
    item_id: int,
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    """Toggle the favorite flag on a wardrobe item."""
    item = _get_owned_item(db, user.id, item_id)
    item.is_favorite = not item.is_favorite
    item.updated_at = utcnow()
    db.commit()
    db.refresh(item)
    return item_to_out(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_wardrobe_item(
    item_id: int,
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a wardrobe item DB record while keeping its image archived on disk."""
    item = _get_owned_item(db, user.id, item_id)
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
