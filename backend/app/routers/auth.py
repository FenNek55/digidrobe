"""Authentication routes: register, login, logout, and session check."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import delete, desc, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_session, verify_csrf
from app.core.security import (
    auth_rate_limiter,
    constant_time_equals,
    generate_token,
    get_client_ip,
    get_dummy_password_hash,
    hash_password,
    hash_token,
    needs_rehash,
    utcnow,
    verify_password,
)
from app.models.models import User, UserSession
from app.schemas.schemas import AuthResponse, LoginRequest, RegisterRequest, user_to_out

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=settings.effective_cookie_name,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        path="/",
        max_age=settings.SESSION_TTL_HOURS * 3600,
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.effective_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
    )


def _create_session(db: Session, user: User, request: Request) -> tuple[str, UserSession]:
    now = utcnow()
    # Prune expired sessions for this user and cap active concurrent sessions.
    db.execute(
        delete(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.expires_at <= now,
        )
    )
    max_sessions = max(1, settings.MAX_SESSIONS_PER_USER)
    existing_ids = db.execute(
        select(UserSession.id)
        .where(UserSession.user_id == user.id)
        .order_by(desc(UserSession.created_at), desc(UserSession.id))
    ).scalars().all()
    if len(existing_ids) >= max_sessions:
        to_remove = existing_ids[max_sessions - 1 :]
        db.execute(delete(UserSession).where(UserSession.id.in_(to_remove)))

    raw_token = generate_token()
    csrf_token = generate_token()
    user_agent = request.headers.get("user-agent")
    if user_agent:
        user_agent = user_agent[:255]

    user_session = UserSession(
        token_hash=hash_token(raw_token),
        user_id=user.id,
        csrf_token=csrf_token,
        created_at=now,
        expires_at=now + timedelta(hours=settings.SESSION_TTL_HOURS),
        last_seen_at=now,
        user_agent=user_agent,
        ip_address=get_client_ip(request),
    )
    db.add(user_session)
    db.commit()
    db.refresh(user_session)
    return raw_token, user_session


def _enforce_auth_rate_limit(request: Request, action: str, identifier: str | None = None) -> None:
    ip = get_client_ip(request)
    if not auth_rate_limiter.check(
        key=f"auth:{action}:ip:{ip}",
        limit=settings.AUTH_RATE_LIMIT_PER_MINUTE,
        window_seconds=60,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please wait a minute and try again.",
        )
    if identifier:
        if not auth_rate_limiter.check(
            key=f"auth:{action}:acct:{identifier}",
            limit=settings.AUTH_RATE_LIMIT_PER_MINUTE,
            window_seconds=60,
        ):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts for this account. Please wait a minute and try again.",
            )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Register a new user account and start an authenticated session."""
    _enforce_auth_rate_limit(request, "register")

    if not settings.ALLOW_REGISTRATION:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration is currently disabled.",
        )

    expected_invite = settings.REGISTRATION_INVITE_CODE.strip()
    if expected_invite:
        provided_invite = (payload.invite_code or "").strip()
        if not provided_invite or not constant_time_equals(expected_invite, provided_invite):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid invite code.",
            )

    existing = db.execute(
        select(User.id).where(
            or_(User.username == payload.username, User.email == payload.email)
        )
    ).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered.",
        )

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name or payload.username,
        is_active=True,
        created_at=utcnow(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered.",
        )
    db.refresh(user)

    raw_token, user_session = _create_session(db, user, request)
    _set_session_cookie(response, raw_token)
    return AuthResponse(user=user_to_out(user), csrf_token=user_session.csrf_token)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Authenticate using username or email and password."""
    _enforce_auth_rate_limit(request, "login", identifier=payload.identifier)

    user = db.execute(
        select(User).where(
            or_(User.username == payload.identifier, User.email == payload.identifier)
        )
    ).scalar_one_or_none()

    if user is None:
        # Run Argon2id verification against a dummy hash to equalize timing.
        verify_password(get_dummy_password_hash(), payload.password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    if not verify_password(user.password_hash, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive.",
        )

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
        db.commit()

    raw_token, user_session = _create_session(db, user, request)
    _set_session_cookie(response, raw_token)
    return AuthResponse(user=user_to_out(user), csrf_token=user_session.csrf_token)


@router.post("/logout")
def logout(
    response: Response,
    session: UserSession = Depends(get_current_session),
    _csrf: None = Depends(verify_csrf),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Revoke the current session and clear the session cookie."""
    db.delete(session)
    db.commit()
    _clear_session_cookie(response)
    return {"detail": "Logged out"}


@router.get("/me", response_model=AuthResponse)
def me(session: UserSession = Depends(get_current_session)) -> AuthResponse:
    """Return the authenticated user and active CSRF token."""
    return AuthResponse(user=user_to_out(session.user), csrf_token=session.csrf_token)
