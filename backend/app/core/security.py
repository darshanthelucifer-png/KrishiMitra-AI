from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    """Creates a short-lived signed JWT access token (default 30-60 min)."""
    minutes = expires_minutes if expires_minutes is not None else settings.jwt_access_expiry_minutes
    expiry = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    payload = {
        "sub": str(subject),
        "exp": expiry,
        "type": "access",
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def create_refresh_token(subject: str, expires_days: int | None = None) -> str:
    """Creates a signed JWT refresh token with longer validity (default 7 days)."""
    days = expires_days if expires_days is not None else settings.jwt_refresh_expiry_days
    expiry = datetime.now(timezone.utc) + timedelta(days=days)
    payload = {
        "sub": str(subject),
        "exp": expiry,
        "type": "refresh",
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """Decodes and validates JWT signature and expiry."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
