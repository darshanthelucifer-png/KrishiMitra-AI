"""
AuthService handles user registration, credential authentication, and JWT token issuance.

Learning Focus (Python Concepts):
- Object-Oriented Design (Single Responsibility Principle): All authentication business logic
  lives here rather than inside route handlers, making code easy to test and maintain.
- Static Methods (@staticmethod): Used for functions within a class that do not access
  instance state (self) or class state (cls), serving as pure namespaced helper functions.
- Cryptographic Hashing: Using bcrypt with automatic salting to prevent rainbow table attacks.
- JWT (JSON Web Tokens): Stateless authentication tokens containing signed claims (subject & expiration).
"""

from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, Token


class AuthService:
    """Business logic for user authentication and authorization."""

    @staticmethod
    def get_user_by_phone(db: Session, phone: str) -> User | None:
        """Fetch a user by unique phone number."""
        return db.query(User).filter(User.phone == phone).first()

    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> User | None:
        """Fetch a user by primary key ID."""
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def register_user(db: Session, payload: RegisterRequest) -> Token:
        """
        Registers a new user after verifying phone uniqueness.
        Hashes password securely before persisting to the database.
        """
        existing_user = AuthService.get_user_by_phone(db, payload.phone)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this phone number is already registered.",
            )

        hashed = hash_password(payload.password)
        new_user = User(
            phone=payload.phone,
            hashed_password=hashed,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        # Issue short access token (e.g. 60 min) + long refresh token (e.g. 7 days)
        access_token_str = create_access_token(subject=str(new_user.id))
        refresh_token_str = create_refresh_token(subject=str(new_user.id))
        return Token(
            access_token=access_token_str,
            refresh_token=refresh_token_str,
            token_type="bearer",
            expires_in=settings.jwt_access_expiry_minutes * 60,
        )

    @staticmethod
    def authenticate_user(db: Session, payload: LoginRequest) -> Token:
        """
        Authenticates a user by phone and password.
        Returns short-lived access token and refresh token on success.
        """
        user = AuthService.get_user_by_phone(db, payload.phone)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid phone number or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        access_token_str = create_access_token(subject=str(user.id))
        refresh_token_str = create_refresh_token(subject=str(user.id))
        return Token(
            access_token=access_token_str,
            refresh_token=refresh_token_str,
            token_type="bearer",
            expires_in=settings.jwt_access_expiry_minutes * 60,
        )

    @staticmethod
    def refresh_session_token(db: Session, refresh_token_str: str) -> Token:
        """
        Validates refresh token and issues a new access token (and rotates refresh token).
        """
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        try:
            payload = decode_token(refresh_token_str)
            token_type = payload.get("type")
            if token_type != "refresh":
                raise credentials_exception
            user_id_str = payload.get("sub")
            if not user_id_str:
                raise credentials_exception
            user_id = int(user_id_str)
        except (JWTError, ValueError):
            raise credentials_exception from None

        user = AuthService.get_user_by_id(db, user_id)
        if not user:
            raise credentials_exception

        new_access_token = create_access_token(subject=str(user.id))
        new_refresh_token = create_refresh_token(subject=str(user.id))
        return Token(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.jwt_access_expiry_minutes * 60,
        )
