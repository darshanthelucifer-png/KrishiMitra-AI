from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.models.user import User
from app.schemas.auth import LoginRequest, RefreshTokenRequest, RegisterRequest, Token, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db_session)) -> Token:
    """Register a new user account with phone and password (rate limited: 10/min)."""
    return AuthService.register_user(db, payload)


@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db_session)) -> Token:
    """Authenticate existing user credentials and receive access and refresh JWT tokens (rate limited: 10/min)."""
    return AuthService.authenticate_user(db, payload)


@router.post("/refresh", response_model=Token)
@limiter.limit("30/minute")
def refresh_token(request: Request, payload: RefreshTokenRequest, db: Session = Depends(get_db_session)) -> Token:
    """Exchange a valid refresh token for a fresh access token (rate limited: 30/min)."""
    return AuthService.refresh_session_token(db, payload.refresh_token)


@router.get("/me", response_model=UserResponse)
@limiter.limit("60/minute")
def get_me(request: Request, current_user: User = Depends(get_current_user)) -> UserResponse:
    """Protected endpoint to retrieve the current authenticated user's profile."""
    return UserResponse.model_validate(current_user)

