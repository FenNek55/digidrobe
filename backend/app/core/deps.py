"""FastAPI authentication and CSRF dependencies."""

from datetime import timedelta

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_db
from app.core.security import hash_token, utcnow, verify_csrf_token
from app.models.models import User, UserSession


def get_current_session(
    request: Request,
    db: Session = Depends(get_db),
) -> UserSession:
    """Resolve and validate the active session from the HttpOnly cookie."""
    raw_token = request.cookies.get(settings.effective_cookie_name)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    token_digest = hash_token(raw_token)
    stmt = (
        select(UserSession)
        .options(joinedload(UserSession.user))
        .where(UserSession.token_hash == token_digest)
    )
    user_session = db.execute(stmt).scalar_one_or_none()
    if user_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
        )

    now = utcnow()
    if user_session.expires_at <= now:
        db.delete(user_session)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired.",
        )

    if user_session.user is None or not user_session.user.is_active:
        db.delete(user_session)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive.",
        )

    if user_session.last_seen_at <= now - timedelta(seconds=60):
        user_session.last_seen_at = now
        db.commit()

    return user_session


def get_current_user(session: UserSession = Depends(get_current_session)) -> User:
    """Return the authenticated user attached to the active session."""
    return session.user


def verify_csrf(
    request: Request,
    session: UserSession = Depends(get_current_session),
) -> None:
    """Validate the X-CSRF-Token header against the active session token."""
    provided = request.headers.get("x-csrf-token", "")
    if not verify_csrf_token(session.csrf_token, provided):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing CSRF token.",
        )
