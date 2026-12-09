
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken
from app.utils.security import (
    create_refresh_token,
    hash_refresh_token
)


def create_and_store_refresh_token(
    db: Session,
    user_id
) -> str:
    """
    Generate a refresh token and store its hash in the database.
    """

    token, expires_at = create_refresh_token(str(user_id))

    token_hash = hash_refresh_token(token)

    refresh_token_record = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at
    )

    db.add(refresh_token_record)
    db.flush()

    return token


def get_refresh_token_record(
    db: Session,
    token: str
) -> RefreshToken | None:
    """
    Find a refresh token using its SHA-256 hash.
    """

    token_hash = hash_refresh_token(token)

    return (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .with_for_update()
        .first()
    )


def revoke_refresh_token(
    db: Session,
    refresh_token_record: RefreshToken
) -> None:
    """
    Revoke a refresh token.
    """

    if not refresh_token_record.is_revoked:
        refresh_token_record.is_revoked = True
        refresh_token_record.revoked_at = datetime.now(timezone.utc)
