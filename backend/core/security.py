"""Argon2 password hashing, JWT tokens, RBAC dependencies, and log redaction."""

import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.config import BackendSettings, get_backend_settings
from backend.core.exceptions import ForbiddenError, UnauthorizedError

_ph = PasswordHasher()
_bearer = HTTPBearer(auto_error=False)

_SECRET_PATTERNS = [
    re.compile(r"(AIza[0-9A-Za-z_-]{20,})"),
    re.compile(r"(gsk_[A-Za-z0-9]{10,})"),
    re.compile(r"(AQ\.[A-Za-z0-9_-]{10,})"),
    re.compile(r"(postgres(?:ql)?(?:\+psycopg)?://[^\s]+)"),
    re.compile(r"(Bearer\s+[A-Za-z0-9._-]+)"),
]


def redact_secrets(text: str) -> str:
    """Redact API keys, tokens, and database URLs from log strings."""
    redacted = text
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def create_access_token(
    user_id: UUID,
    role: str,
    settings: BackendSettings | None = None,
) -> str:
    """Create a signed JWT access token."""
    cfg = settings or get_backend_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=cfg.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, cfg.jwt_secret_key, algorithm=cfg.jwt_algorithm)


def decode_access_token(
    token: str,
    settings: BackendSettings | None = None,
) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    cfg = settings or get_backend_settings()
    try:
        return jwt.decode(token, cfg.jwt_secret_key, algorithms=[cfg.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired access token.") from exc


def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: BackendSettings = Depends(get_backend_settings),
) -> dict[str, Any]:
    """FastAPI dependency returning the decoded JWT payload."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Missing bearer token.")
    return decode_access_token(credentials.credentials, settings=settings)


def require_roles(*allowed_roles: str):
    """FastAPI dependency enforcing role-based access control."""

    def _checker(payload: dict[str, Any] = Depends(get_current_token_payload)) -> dict[str, Any]:
        role = payload.get("role")
        if role not in allowed_roles:
            raise ForbiddenError(f"Role '{role}' is not authorized for this resource.")
        return payload

    return _checker
