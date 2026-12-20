"""User profile routes for managing the virtual try-on physique photo."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, verify_csrf
from app.core.security import utcnow
from app.models.models import User
from app.schemas.schemas import UserOut, user_to_out
from app.services import storage

router = APIRouter(prefix="/profile", tags=["profile"])


@router.post("/physique", response_model=UserOut)
async def upload_physique_photo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> UserOut:
    """Upload or replace the user's physique reference photo."""
    try:
        new_path = await storage.save_uploaded_image("physique", user.id, file)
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

    old_path = user.physique_image_path
    user.physique_image_path = new_path
    user.physique_updated_at = utcnow()

    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete_stored_file(new_path)
        raise

    db.refresh(user)
    if old_path and old_path != new_path:
        storage.delete_stored_file(old_path)

    return user_to_out(user)


@router.delete("/physique", response_model=UserOut)
def delete_physique_photo(
    user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> UserOut:
    """Remove the user's stored physique reference photo."""
    old_path = user.physique_image_path
    user.physique_image_path = None
    user.physique_updated_at = None
    db.commit()
    db.refresh(user)

    if old_path:
        storage.delete_stored_file(old_path)

    return user_to_out(user)
