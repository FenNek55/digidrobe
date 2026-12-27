"""Password hashing, token generation, CSRF verification, and rate limiting."""

from collections import deque
from datetime import datetime, timezone
import hashlib
import hmac
import secrets
import threading
import time

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Request

_password_hasher = PasswordHasher(type=Type.ID)
_DUMMY_PASSWORD_HASH: str | None = None
_DUMMY_HASH_LOCK = threading.Lock()


def utcnow() -> datetime:
    """Return a timezone-naive UTC datetime for consistent SQLite comparisons."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """Return True if the stored hash parameters are outdated."""
    try:
        return _password_hasher.check_needs_rehash(password_hash)
    except (InvalidHashError, VerificationError):
        return False


def get_dummy_password_hash() -> str:
    """Lazily compute a dummy Argon2id hash to mitigate login timing enumeration."""
    global _DUMMY_PASSWORD_HASH
    if _DUMMY_PASSWORD_HASH is None:
        with _DUMMY_HASH_LOCK:
            if _DUMMY_PASSWORD_HASH is None:
                _DUMMY_PASSWORD_HASH = _password_hasher.hash(secrets.token_urlsafe(32))
    return _DUMMY_PASSWORD_HASH


def generate_token() -> str:
    """Generate a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Return the SHA-256 hex digest of a session token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_csrf_token(expected: str, provided: str) -> bool:
    """Compare CSRF tokens in constant time."""
    if not expected or not provided:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def constant_time_equals(expected: str, provided: str) -> bool:
    """Compare two secrets in constant time."""
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def get_client_ip(request: Request) -> str:
    """Extract the client IP address for rate limiting and session metadata."""
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        cleaned = real_ip.strip()
        if cleaned:
            return cleaned[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


class RateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, cleanup_interval_seconds: int = 300) -> None:
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._cleanup_interval = cleanup_interval_seconds
        self._last_cleanup = time.monotonic()

    def _cleanup_stale(self, now: float, max_window: float) -> None:
        if now - self._last_cleanup < self._cleanup_interval:
            return
        self._last_cleanup = now
        cutoff = now - max_window
        stale_keys = [
            key
            for key, timestamps in self._buckets.items()
            if not timestamps or timestamps[-1] <= cutoff
        ]
        for key in stale_keys:
            self._buckets.pop(key, None)

    def check(self, key: str, limit: int, window_seconds: int) -> bool:
        """Record an attempt for key and return True if allowed, False if limited."""
        if limit <= 0 or window_seconds <= 0:
            return False
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            self._cleanup_stale(now, max(window_seconds, 3600))
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True


auth_rate_limiter = RateLimiter()
ai_rate_limiter = RateLimiter()
garment_enhance_rate_limiter = RateLimiter()
garment_analyze_rate_limiter = RateLimiter()
