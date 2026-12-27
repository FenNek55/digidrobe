"""Pydantic request/response schemas and ORM serialization helpers."""

from datetime import datetime, timezone
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.models import OutfitSuggestion, User, WardrobeItem

_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]+$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _utc_timestamp(dt: datetime) -> int:
    if dt.tzinfo is None:
        return int(dt.replace(tzinfo=timezone.utc).timestamp())
    return int(dt.astimezone(timezone.utc).timestamp())


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    display_name: str
    has_physique_photo: bool
    physique_updated_at: datetime | None
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserOut
    csrf_token: str


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=100)
    invite_code: str | None = Field(default=None, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not 3 <= len(cleaned) <= 50:
            raise ValueError("Username must be between 3 and 50 characters.")
        if not _USERNAME_RE.match(cleaned):
            raise ValueError(
                "Username may only contain letters, numbers, underscores, dots, and hyphens."
            )
        return cleaned.lower()

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if len(cleaned) > 255 or not _EMAIL_RE.match(cleaned):
            raise ValueError("Please provide a valid email address.")
        return cleaned

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 100:
            raise ValueError("Display name must be 100 characters or fewer.")
        return cleaned


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Username or email is required.")
        return cleaned


class WardrobeItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    color: str
    season: str
    brand: str | None
    size: str | None
    description: str | None
    is_favorite: bool
    image_url: str
    created_at: datetime
    updated_at: datetime


class GarmentAnalysisOut(BaseModel):
    name: str
    category: str
    color: str
    season: str
    brand: str
    size: str
    description: str


class WardrobeFiltersOut(BaseModel):
    categories: list[str]
    colors: list[str]
    seasons: list[str]


class WardrobeListOut(BaseModel):
    items: list[WardrobeItemOut]
    total: int
    filters: WardrobeFiltersOut


class AiStatusOut(BaseModel):
    configured: bool
    has_physique_photo: bool
    wardrobe_count: int
    text_model: str
    image_model: str


class AiSuggestRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)
    include_preview: bool = True
    plain_background: bool = False

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Prompt must be at least 3 characters.")
        if len(cleaned) > 1000:
            raise ValueError("Prompt must be 1000 characters or fewer.")
        return cleaned


class OutfitSuggestionOut(BaseModel):
    id: int
    prompt: str
    title: str
    styling_notes: str
    items: list[WardrobeItemOut]
    preview_image_url: str | None
    preview_warning: str | None
    created_at: datetime


def user_to_out(user: User) -> UserOut:
    """Serialize a User ORM instance to UserOut."""
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        display_name=user.display_name,
        has_physique_photo=bool(user.physique_image_path),
        physique_updated_at=user.physique_updated_at,
        created_at=user.created_at,
    )


def item_to_out(item: WardrobeItem) -> WardrobeItemOut:
    """Serialize a WardrobeItem ORM instance to WardrobeItemOut."""
    version = _utc_timestamp(item.updated_at)
    return WardrobeItemOut(
        id=item.id,
        name=item.name,
        category=item.category,
        color=item.color,
        season=item.season,
        brand=item.brand,
        size=item.size,
        description=item.description,
        is_favorite=item.is_favorite,
        image_url=f"/api/files/wardrobe/{item.id}?v={version}",
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def outfit_to_out(
    outfit: OutfitSuggestion,
    items: list[WardrobeItem],
) -> OutfitSuggestionOut:
    """Serialize an OutfitSuggestion ORM instance with resolved wardrobe items."""
    preview_url: str | None = None
    if outfit.preview_image_path:
        version = _utc_timestamp(outfit.created_at)
        preview_url = f"/api/files/outfits/{outfit.id}?v={version}"
    return OutfitSuggestionOut(
        id=outfit.id,
        prompt=outfit.prompt,
        title=outfit.title,
        styling_notes=outfit.styling_notes,
        items=[item_to_out(item) for item in items],
        preview_image_url=preview_url,
        preview_warning=outfit.preview_warning,
        created_at=outfit.created_at,
    )
