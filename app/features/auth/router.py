"""Auth endpoints: register, login, refresh, logout, and `me` (a protected
route used by the frontend to validate a persisted session on app load).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.auth.schemas import (
    AuthResponse,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserPublic,
)
from app.features.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Annotated[Session, Depends(get_db)]) -> AuthResponse:
    user, tokens = AuthService(db).register(data)
    return AuthResponse(user=UserPublic.model_validate(user), **tokens.model_dump())


@router.post("/login", response_model=AuthResponse)
def login(data: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> AuthResponse:
    user, tokens = AuthService(db).login(data)
    return AuthResponse(user=UserPublic.model_validate(user), **tokens.model_dump())


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    return AuthService(db).refresh(data.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(data: RefreshRequest, db: Annotated[Session, Depends(get_db)]) -> MessageResponse:
    AuthService(db).logout(data.refresh_token)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserPublic)
def get_me(current_user: CurrentUser) -> UserPublic:
    return UserPublic.model_validate(current_user)
