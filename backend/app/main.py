"""Digidrobe FastAPI application entrypoint."""

from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import delete, text

from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.core.security import utcnow
from app.models.models import UserSession
from app.routers import ai, auth, files, profile, wardrobe

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _purge_expired_sessions() -> None:
    now = utcnow()
    with SessionLocal() as db:
        result = db.execute(delete(UserSession).where(UserSession.expires_at <= now))
        db.commit()
        if result.rowcount:
            logger.info("Purged %d expired sessions on startup.", result.rowcount)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    _purge_expired_sessions()
    logger.info("Digidrobe backend initialized.")
    yield


app = FastAPI(
    title="Digidrobe API",
    version="1.0.0",
    docs_url="/api/docs" if settings.DEBUG_DOCS else None,
    openapi_url="/api/openapi.json" if settings.DEBUG_DOCS else None,
    redoc_url=None,
    lifespan=lifespan,
)


@app.middleware("http")
async def add_security_headers(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


@app.get("/api/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Liveness endpoint for container healthchecks (also keeps SQLite warm)."""
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(auth.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(wardrobe.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(files.router, prefix="/api")
