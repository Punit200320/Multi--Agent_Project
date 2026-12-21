"""Authentication endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.exceptions import ConflictError, UnauthorizedError
from backend.core.security import (
    create_access_token,
    get_current_token_payload,
    hash_password,
    verify_password,
)
from backend.db.session import get_db
from backend.models.entities import User
from backend.repositories.base import UserRepository
from backend.schemas.dtos import LoginRequest, RegisterRequest, TokenResponse, UserDTO

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    if body.role != "customer":
        from backend.core.exceptions import ForbiddenError
        raise ForbiddenError("Privileged roles must be assigned by an administrator.")
    body.email = body.email.strip().lower()
    repo = UserRepository(db)
    if repo.get_by_email(body.email) is not None:
        raise ConflictError("Email is already registered.")
    user = repo.create(
        User(
            email=body.email,
            full_name=body.full_name,
            password_hash=hash_password(body.password),
            role=body.role,
        )
    )
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserDTO.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    repo = UserRepository(db)
    user = repo.get_by_email(body.email.strip().lower())
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserDTO.model_validate(user))


@router.get("/me", response_model=UserDTO)
def me(
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> UserDTO:
    repo = UserRepository(db)
    user = repo.get_by_id(UUID(payload["sub"]))
    if user is None:
        raise UnauthorizedError("User not found.")
    return UserDTO.model_validate(user)
