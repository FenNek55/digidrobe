"""SQLAlchemy database engine, session management, and initialization."""

from collections.abc import Generator
import logging
import os
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event, text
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
    try:
        _ensure_dir(settings.data_path)
        _ensure_dir(settings.db_dir)
        _ensure_dir(settings.uploads_dir)
        _ensure_dir(settings.uploads_dir / "wardrobe")
        _ensure_dir(settings.uploads_dir / "physique")
        _ensure_dir(settings.generated_dir)
    except PermissionError:
        logger.error(
            "Permission denied initializing data directory %s. "
            "The backend runs as non-root UID/GID 1000:1000; on the host run: "
            "sudo chown -R 1000:1000 <HOST_DATA_DIR>/db <HOST_DATA_DIR>/uploads <HOST_DATA_DIR>/generated",
            settings.data_path,
        )
        raise

    # Import models so metadata is fully populated before create_all.
    from app.models import models as _models  # noqa: F401

    try:
        Base.metadata.create_all(bind=engine)
        _migrate_drop_occasion_column()
    except PermissionError:
        logger.error(
            "Permission denied writing SQLite database %s. "
            "On the host run: sudo chown -R 1000:1000 <HOST_DATA_DIR>/db",
            settings.db_path,
        )
        raise

    if settings.db_path.exists():
        try:
            os.chmod(settings.db_path, 0o600)
        except OSError:
            logger.debug("Could not chmod database file %s", settings.db_path)


def _migrate_drop_occasion_column() -> None:
    """Drop legacy occasion column/index from existing SQLite databases."""
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(wardrobe_items)")).all()}
        if "occasion" in cols:
            logger.info("Migrating wardrobe_items: dropping legacy occasion column.")
            conn.execute(text("DROP INDEX IF EXISTS ix_wardrobe_items_occasion"))
            conn.execute(text("ALTER TABLE wardrobe_items DROP COLUMN occasion"))
