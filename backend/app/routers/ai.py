"""AI outfit stylist routes powered by Google AI Studio (Gemini)."""

import json

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, verify_csrf
from app.core.security import ai_rate_limiter, utcnow
from app.models.models import OutfitSuggestion, User, WardrobeItem
from app.schemas.schemas import AiStatusOut, AiSuggestRequest, OutfitSuggestionOut, outfit_to_out
from app.services import ai_stylist, storage

router = APIRouter(prefix="/ai", tags=["ai"])


def _parse_item_ids(item_ids_json: str) -> list[int]:
    try:
        raw = json.loads(item_ids_json)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(raw, list):
        return []
    result: list[int] = []
    for entry in raw:
        if isinstance(entry, int) and not isinstance(entry, bool):
            result.append(entry)
    return result


@router.get("/status", response_model=AiStatusOut)
def ai_status(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiStatusOut:
    """Return AI stylist readiness without exposing API credentials."""
    wardrobe_count = db.execute(
        select(func.count(WardrobeItem.id)).where(WardrobeItem.user_id == user.id)
    ).scalar_one()
    return AiStatusOut(
        configured=bool(settings.GEMINI_API_KEY.strip()),
        has_physique_photo=bool(user.physique_image_path),
        wardrobe_count=int(wardrobe_count or 0),
        text_model=settings.GEMINI_TEXT_MODEL,
        image_model=settings.GEMINI_IMAGE_MODEL,
    )


@router.post("/suggest", response_model=OutfitSuggestionOut, status_code=status.HTTP_201_CREATED)
async def suggest_outfit(
    payload: AiSuggestRequest,
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> OutfitSuggestionOut:
    """Generate a personalized outfit suggestion and optional virtual try-on preview."""
    if not ai_rate_limiter.check(
        key=f"ai:{user.id}",
        limit=settings.AI_RATE_LIMIT_PER_HOUR,
        window_seconds=3600,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Hourly AI suggestion limit reached. Please try again later.",
        )

    wardrobe_items = db.execute(
        select(WardrobeItem)
        .where(WardrobeItem.user_id == user.id)
        .order_by(desc(WardrobeItem.created_at), desc(WardrobeItem.id))
    ).scalars().all()

    if not wardrobe_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please add at least one item to your wardrobe before asking the AI stylist.",
        )

    try:
        result = await run_in_threadpool(
            ai_stylist.generate_outfit_suggestion,
            user,
            list(wardrobe_items),
            payload.prompt,
            payload.include_preview,
            payload.plain_background,
        )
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

    selected_ids: list[int] = result["selected_item_ids"]
    preview_image_path: str | None = result["preview_image_path"]

    outfit = OutfitSuggestion(
        user_id=user.id,
        prompt=payload.prompt,
        title=result["title"],
        styling_notes=result["styling_notes"],
        item_ids_json=json.dumps(selected_ids),
        preview_image_path=preview_image_path,
        preview_warning=result["preview_warning"],
        created_at=utcnow(),
    )
    db.add(outfit)
    try:
        db.commit()
    except Exception:
        db.rollback()
        if preview_image_path:
            storage.delete_stored_file(preview_image_path)
        raise

    db.refresh(outfit)

    item_map = {item.id: item for item in wardrobe_items}
    resolved_items = [item_map[item_id] for item_id in selected_ids if item_id in item_map]
    return outfit_to_out(outfit, resolved_items)


@router.get("/outfits", response_model=list[OutfitSuggestionOut])
def list_outfits(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OutfitSuggestionOut]:
    """Return the user's saved AI outfit suggestions newest first."""
    outfits = db.execute(
        select(OutfitSuggestion)
        .where(OutfitSuggestion.user_id == user.id)
        .order_by(desc(OutfitSuggestion.created_at), desc(OutfitSuggestion.id))
    ).scalars().all()

    if not outfits:
        return []

    wardrobe_items = db.execute(
        select(WardrobeItem).where(WardrobeItem.user_id == user.id)
    ).scalars().all()
    item_map = {item.id: item for item in wardrobe_items}

    results: list[OutfitSuggestionOut] = []
    for outfit in outfits:
        item_ids = _parse_item_ids(outfit.item_ids_json)
        resolved = [item_map[i] for i in item_ids if i in item_map]
        results.append(outfit_to_out(outfit, resolved))
    return results


@router.delete("/outfits/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_outfit(
    outfit_id: int,
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a saved outfit suggestion and its generated preview image."""
    outfit = db.execute(
        select(OutfitSuggestion).where(
            OutfitSuggestion.id == outfit_id,
            OutfitSuggestion.user_id == user.id,
        )
    ).scalar_one_or_none()
    if outfit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit suggestion not found.",
        )

    preview_path = outfit.preview_image_path
    db.delete(outfit)
    db.commit()
    storage.delete_stored_file(preview_path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
