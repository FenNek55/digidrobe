"""Authenticated private file serving routes with strict owner checks."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.models import OutfitSuggestion, User, WardrobeItem
from app.services import storage

router = APIRouter(prefix="/files", tags=["files"])


def _safe_file_response(
    relative_path: str | None,
    media_type: str,
    cache_control: str,
) -> FileResponse:
    if not relative_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found.",
        )
    try:
        resolved = storage.resolve_safe_path(relative_path)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found.",
        ) from exc

    if not resolved.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found.",
        )

    return FileResponse(
        path=resolved,
        media_type=media_type,
        headers={
            "Cache-Control": cache_control,
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )


@router.get("/physique")
def get_physique_file(user: User = Depends(get_current_user)) -> FileResponse:
    """Serve the authenticated user's physique reference photo."""
    return _safe_file_response(
        user.physique_image_path,
        media_type="image/jpeg",
        cache_control="private, no-cache",
    )


@router.get("/wardrobe/{item_id}")
def get_wardrobe_file(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Serve a wardrobe item image owned by the authenticated user."""
    item = db.execute(
        select(WardrobeItem).where(
            WardrobeItem.id == item_id,
            WardrobeItem.user_id == user.id,
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wardrobe item not found.",
        )
    return _safe_file_response(
        item.image_path,
        media_type="image/jpeg",
        cache_control="private, max-age=604800, immutable",
    )


@router.get("/outfits/{outfit_id}")
def get_outfit_preview_file(
    outfit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Serve a generated virtual try-on PNG owned by the authenticated user."""
    outfit = db.execute(
        select(OutfitSuggestion).where(
            OutfitSuggestion.id == outfit_id,
            OutfitSuggestion.user_id == user.id,
        )
    ).scalar_one_or_none()
    if outfit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit preview not found.",
        )
    return _safe_file_response(
        outfit.preview_image_path,
        media_type="image/png",
        cache_control="private, max-age=604800, immutable",
    )
