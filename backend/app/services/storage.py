"""Safe image validation, EXIF stripping, and local filesystem storage."""

from io import BytesIO
import logging
import os
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings

logger = logging.getLogger(__name__)

MAX_IMAGE_DIMENSION = 1600
MAX_IMAGE_PIXELS = 40_000_000
ALLOWED_KINDS = {"wardrobe", "physique"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF", "BMP", "TIFF", "MPO"}
READ_CHUNK_SIZE = 65536

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


class StorageError(Exception):
    """Base exception for file storage errors."""


class FileTooLargeError(StorageError):
    """Raised when an uploaded file exceeds MAX_UPLOAD_MB."""


class InvalidImageError(StorageError):
    """Raised when an uploaded or generated image fails validation."""


def _ensure_dir(path: Path, mode: int = 0o700) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, mode)
    except OSError:
        logger.debug("Could not chmod directory %s", path)


def _set_file_mode(path: Path, mode: int = 0o600) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        logger.debug("Could not chmod file %s", path)


def resolve_safe_path(relative_path: str) -> Path:
    """Resolve a stored relative path strictly within DATA_DIR."""
    if not relative_path or "\x00" in relative_path:
        raise ValueError("Invalid file path.")
    rel = Path(relative_path)
    if rel.is_absolute():
        raise ValueError("Absolute file paths are not allowed.")
    base_dir = settings.data_path
    resolved = (base_dir / rel).resolve()
    try:
        resolved.relative_to(base_dir)
    except ValueError as exc:
        raise ValueError("Path escapes data directory.") from exc
    return resolved


def _to_clean_rgb(img: Image.Image) -> Image.Image:
    """Convert any PIL image mode to a clean RGB image without metadata."""
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    if img.mode != "RGB":
        return img.convert("RGB")
    return img.copy()


def _validate_and_load_bytes(raw_bytes: bytes) -> Image.Image:
    """Validate raw image bytes with Pillow and return a clean, transposed copy."""
    if not raw_bytes:
        raise InvalidImageError("Uploaded file is empty.")

    try:
        with Image.open(BytesIO(raw_bytes)) as probe:
            img_format = (probe.format or "").upper()
            if img_format not in ALLOWED_FORMATS:
                raise InvalidImageError("Unsupported image format.")
            width, height = probe.size
            if width <= 0 or height <= 0:
                raise InvalidImageError("Invalid image dimensions.")
            if width * height > MAX_IMAGE_PIXELS:
                raise InvalidImageError("Image resolution exceeds safety limit.")
            probe.verify()
    except InvalidImageError:
        raise
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImageError("Invalid or corrupted image file.") from exc

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            transposed = ImageOps.exif_transpose(img)
            transposed.load()
            if transposed.width * transposed.height > MAX_IMAGE_PIXELS:
                raise InvalidImageError("Image resolution exceeds safety limit.")
            transposed.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)
            # Reconstructing the pixel buffer guarantees no EXIF/GPS/comment metadata remains.
            clean = _to_clean_rgb(transposed)
            return clean
    except InvalidImageError:
        raise
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImageError("Failed to process image file.") from exc


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an UploadFile in chunks without exceeding max_bytes + 1."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(READ_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise FileTooLargeError(f"File exceeds maximum size of {settings.MAX_UPLOAD_MB} MB.")
        chunks.append(chunk)
    return b"".join(chunks)


def validate_image_bytes(raw_bytes: bytes) -> Image.Image:
    """Validate raw image bytes with Pillow and return a clean, EXIF-stripped RGB image."""
    return _validate_and_load_bytes(raw_bytes)


async def load_uploaded_image(upload: UploadFile) -> Image.Image:
    """Read, validate, EXIF-strip, and return an uploaded image as a clean RGB PIL Image."""
    if upload.content_type and not upload.content_type.lower().startswith("image/"):
        raise InvalidImageError("Only image files are allowed.")

    raw_bytes = await _read_upload_bounded(upload, settings.max_upload_bytes)
    return _validate_and_load_bytes(raw_bytes)


def save_pil_image(kind: str, user_id: int, img: Image.Image, quality: int = 90) -> str:
    """Save a clean RGB PIL image as a UUID-named JPEG under uploads/{kind}/{user_id}/."""
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"Unsupported upload kind: {kind}")

    working = _to_clean_rgb(img)
    try:
        working.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)
        relative_path = f"uploads/{kind}/{int(user_id)}/{uuid4().hex}.jpg"
        target_path = resolve_safe_path(relative_path)
        _ensure_dir(target_path.parent)

        buffer = BytesIO()
        working.save(buffer, format="JPEG", quality=quality, optimize=True)
    finally:
        working.close()

    target_path.write_bytes(buffer.getvalue())
    _set_file_mode(target_path, 0o600)
    return relative_path


async def save_uploaded_image(kind: str, user_id: int, upload: UploadFile) -> str:
    """Validate, EXIF-strip, re-encode as JPEG, and persist an uploaded image."""
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"Unsupported upload kind: {kind}")

    clean_img = await load_uploaded_image(upload)
    try:
        return save_pil_image(kind, user_id, clean_img, quality=88)
    finally:
        clean_img.close()


def save_generated_image(user_id: int, raw_bytes: bytes) -> str:
    """Validate and save an AI-generated image as a clean PNG."""
    clean_img = _validate_and_load_bytes(raw_bytes)

    relative_path = f"generated/{int(user_id)}/{uuid4().hex}.png"
    target_path = resolve_safe_path(relative_path)
    _ensure_dir(target_path.parent)

    buffer = BytesIO()
    try:
        clean_img.save(buffer, format="PNG", optimize=True)
    finally:
        clean_img.close()

    target_path.write_bytes(buffer.getvalue())
    _set_file_mode(target_path, 0o600)
    return relative_path


def delete_stored_file(relative_path: str | None) -> None:
    """Safely remove a stored file from DATA_DIR if it exists."""
    if not relative_path:
        return
    try:
        target = resolve_safe_path(relative_path)
        target.unlink(missing_ok=True)
    except ValueError:
        logger.warning("Refused to delete invalid stored path: %s", relative_path)
    except OSError:
        logger.exception("Failed to delete stored file: %s", relative_path)


def load_image_for_ai(relative_path: str, max_dim: int = 1024) -> Image.Image:
    """Load a stored image as an RGB thumbnail detached from disk."""
    target = resolve_safe_path(relative_path)
    with Image.open(target) as img:
        img.load()
        resized = img.convert("RGB")
        resized.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        return resized.copy()
