
import secrets
import hmac
import hashlib

from datetime import datetime, timedelta, timezone

from app.core.config import settings


OTP_EXPIRE_MINUTES = 5


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode(),
        otp.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_otp(otp: str, otp_hash: str) -> bool:
    generated_hash = hash_otp(otp)

    return hmac.compare_digest(generated_hash, otp_hash)


def get_otp_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(
        minutes=OTP_EXPIRE_MINUTES
    )
