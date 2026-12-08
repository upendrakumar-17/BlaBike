
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.email_verification import EmailVerification

from app.utils.password import hash_password, verify_password
from app.utils.otp import generate_otp, hash_otp, get_otp_expiry

from datetime import datetime, timezone, timedelta
from sqlalchemy import desc
from app.utils.otp import verify_otp

class DuplicateRegistrationError(Exception):
    pass
class OTPNotFoundError(Exception):
    pass
class InvalidOTPError(Exception):
    pass
class OTPExpiredError(Exception):
    pass
class OTPResendCooldownError(Exception):
    pass
class OTPAttemptsExceededError(Exception):
    pass
class EmailAlreadyVerifiedError(Exception):
    pass

class InvalidCredentialsError(Exception):
    pass
class EmailNotVerifiedError(Exception):
    pass
class AccountNotActiveError(Exception):
    pass

def register_user(
    db: Session,
    email: str,
    phone_number: str,
    password: str
) -> tuple[User, str]:

    try:
        # Check duplicate email or phone number
        existing_user = db.scalar(
            select(User.id).where(
                or_(
                    func.lower(User.email) == email.lower(),
                    User.phone_number == phone_number
                )
            )
        )

        if existing_user:
            raise DuplicateRegistrationError(
                "Email or phone number already registered"
            )

        # Create user
        user = User(
            email=email,
            phone_number=phone_number,
            password_hash=hash_password(password)
        )

        db.add(user)
        db.flush()

        # Generate OTP
        otp = generate_otp()

        verification = EmailVerification(
            user_id=user.id,
            otp_hash=hash_otp(otp),
            expires_at=get_otp_expiry()
        )

        db.add(verification)

        # Commit user and OTP together
        db.commit()
        db.refresh(user)

        return user, otp

    except DuplicateRegistrationError:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise DuplicateRegistrationError(
            "Email or phone number already registered"
        )

    except Exception:
        db.rollback()
        raise


def verify_email_otp(
    db: Session,
    email: str,
    otp: str
) -> User:

    try:
        # Find user
        user = db.scalar(
            select(User)
            .where(func.lower(User.email) == email.lower())
            .with_for_update()
        )

        if user is None:
            raise OTPNotFoundError("User not found")

        if user.is_email_verified:
            raise EmailAlreadyVerifiedError(
                "Email is already verified"
            )

        # Find latest OTP and lock it
        verification = db.scalar(
            select(EmailVerification)
            .where(
                EmailVerification.user_id == user.id,
                EmailVerification.consumed_at.is_(None)
            )
            .order_by(desc(EmailVerification.created_at))
            .limit(1)
            .with_for_update()
        )

        if verification is None:
            raise OTPNotFoundError("No active OTP found")

        # Check attempts
        if verification.attempts >= verification.max_attempts:
            raise OTPAttemptsExceededError(
                "Maximum OTP attempts exceeded"
            )

        # Check expiration
        if datetime.now(timezone.utc) >= verification.expires_at:
            raise OTPExpiredError("OTP has expired")

        # Verify OTP
        if not verify_otp(otp, verification.otp_hash):
            verification.attempts += 1
            db.commit()

            raise InvalidOTPError("Invalid OTP")

        # Mark OTP as verified and consumed
        now = datetime.now(timezone.utc)

        verification.verified_at = now
        verification.consumed_at = now

        # Update user
        user.is_email_verified = True

        db.commit()
        db.refresh(user)

        return user

    except (
        OTPNotFoundError,
        InvalidOTPError,
        OTPExpiredError,
        OTPAttemptsExceededError,
        EmailAlreadyVerifiedError
    ):
        raise

    except Exception:
        db.rollback()
        raise


def resend_email_otp(
    db: Session,
    email: str
) -> tuple[User, str]:

    try:
        # Lock user to prevent concurrent OTP requests
        user = db.scalar(
            select(User)
            .where(func.lower(User.email) == email.lower())
            .with_for_update()
        )

        if user is None:
            raise OTPNotFoundError("User not found")

        if user.is_email_verified:
            raise EmailAlreadyVerifiedError(
                "Email is already verified"
            )

        # Find the latest OTP record
        latest = db.scalar(
            select(EmailVerification)
            .where(EmailVerification.user_id == user.id)
            .order_by(desc(EmailVerification.created_at))
            .limit(1)
            .with_for_update()
        )

        now = datetime.now(timezone.utc)

        # Enforce 60-second cooldown
        if latest is not None:
            elapsed = now - latest.created_at

            if elapsed < timedelta(seconds=60):
                raise OTPResendCooldownError(
                    "Please wait before requesting another OTP"
                )

        # Invalidate previous unconsumed OTPs
        old_verifications = db.scalars(
            select(EmailVerification)
            .where(
                EmailVerification.user_id == user.id,
                EmailVerification.consumed_at.is_(None)
            )
            .with_for_update()
        ).all()

        for verification in old_verifications:
            verification.consumed_at = now

        # Generate new OTP
        otp = generate_otp()

        verification = EmailVerification(
            user_id=user.id,
            otp_hash=hash_otp(otp),
            expires_at=get_otp_expiry()
        )

        db.add(verification)
        db.commit()

        return user, otp

    except (
        OTPNotFoundError,
        EmailAlreadyVerifiedError,
        OTPResendCooldownError
    ):
        raise

    except Exception:
        db.rollback()
        raise


def login_user(
    db: Session,
    email: str,
    password: str
) -> User:

    user = db.scalar(
        select(User).where(
            func.lower(User.email) == email.lower()
        )
    )

    # Check user and password
    if user is None or not verify_password(
        password,
        user.password_hash
    ):
        raise InvalidCredentialsError(
            "Invalid email or password"
        )

    # Check email verification
    if not user.is_email_verified:
        raise EmailNotVerifiedError(
            "Please verify your email before logging in"
        )

    # Check account status
    if user.status != "active":
        raise AccountNotActiveError(
            "Your account is not active"
        )

    return user

