import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from jose import jwt
from jose.exceptions import JWTError
from app.core.config import settings


def create_access_token(user_id: str) -> tuple[str, int]:

    expires_delta = timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    expire = datetime.now(timezone.utc) + expires_delta

    payload = {
        "sub": user_id,
        "exp": expire,
        "type": "access"
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return token, int(expires_delta.total_seconds())


def create_refresh_token(user_id: str) -> tuple[str, datetime]:

    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    payload = {
        "sub": user_id,
        "exp": expire,
        "type": "refresh",
        "jti": secrets.token_urlsafe(32)
    }

    token = jwt.encode(
        payload,
        settings.REFRESH_TOKEN_SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return token, expire


def decode_access_token(token: str) -> dict:

    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM]
    )

    if payload.get("type") != "access":
        raise JWTError("Invalid token type")

    return payload


def decode_refresh_token(token: str) -> dict:

    payload = jwt.decode(
        token,
        settings.REFRESH_TOKEN_SECRET_KEY,
        algorithms=[settings.ALGORITHM]
    )

    if payload.get("type") != "refresh":
        raise JWTError("Invalid token type")

    return payload


def hash_refresh_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()
