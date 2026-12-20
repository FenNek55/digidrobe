"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Digidrobe backend."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATA_DIR: str = "/data"
    GEMINI_API_KEY: str = ""
    GEMINI_TEXT_MODEL: str = "gemini-2.5-flash"
    GEMINI_IMAGE_MODEL: str = "gemini-2.5-flash-image"
    ENABLE_GARMENT_PHOTO_ENHANCEMENT: bool = True
    SESSION_TTL_HOURS: int = 168
    COOKIE_SECURE: bool = False
    COOKIE_NAME: str = "digidrobe_session"
    ALLOW_REGISTRATION: bool = True
    REGISTRATION_INVITE_CODE: str = ""
    MAX_UPLOAD_MB: int = 10
    AI_RATE_LIMIT_PER_HOUR: int = 20
    AUTH_RATE_LIMIT_PER_MINUTE: int = 10

    @property
    def data_path(self) -> Path:
        return Path(self.DATA_DIR).resolve()

    @property
    def db_dir(self) -> Path:
        return self.data_path / "db"

    @property
    def db_path(self) -> Path:
        return self.db_dir / "digidrobe.db"

    @property
    def uploads_dir(self) -> Path:
        return self.data_path / "uploads"

    @property
    def generated_dir(self) -> Path:
        return self.data_path / "generated"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
