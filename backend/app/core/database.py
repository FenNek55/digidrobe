"""SQLAlchemy database engine, session management, and initialization."""

from collections.abc import Generator
import logging
import os
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


def _ensure_dir(path: Path, mode: int = 0o700) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, mode)
    except OSError:
        logger.debug("Could not chmod directory %s", path)


def _sqlite_url() -> str:
    return f"sqlite:///{settings.db_path}"


engine = create_engine(
    _sqlite_url(),
    connect_args={"check_same_thread": False},
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
    finally:
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create required storage directories and initialize database schema."""
    _ensure_dir(settings.data_path)
    _ensure_dir(settings.db_dir)
    _ensure_dir(settings.uploads_dir)
    _ensure_dir(settings.uploads_dir / "wardrobe")
    _ensure_dir(settings.uploads_dir / "physique")
    _ensure_dir(settings.generated_dir)

    # Import models so metadata is fully populated before create_all.
    from app.models import models as _models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    if settings.db_path.exists():
        try:
            os.chmod(settings.db_path, 0o600)
        except OSError:
            logger.debug("Could not chmod database file %s", settings.db_path)
