
import logging
import smtplib

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.auth import RegisterRequest, VerifyEmailOTPRequest, LoginRequest
from app.schemas.user import UserResponse
from app.services.auth_service import (
    register_user,
    DuplicateRegistrationError,
    login_user,
    InvalidCredentialsError,
    EmailNotVerifiedError,
    AccountNotActiveError
)
from app.services.email_service import send_verification_email
from app.schemas.auth import VerifyEmailOTPRequest
from app.services.auth_service import (
    verify_email_otp,
    OTPNotFoundError,
    InvalidOTPError,
    OTPExpiredError,
    OTPAttemptsExceededError,
    EmailAlreadyVerifiedError,
    resend_email_otp,
    OTPResendCooldownError
)
from app.utils.security import create_access_token
from app.api.dependencies import get_current_user
from app.models.user import User
from app.services.refresh_token_service import create_and_store_refresh_token
from datetime import datetime, timezone
from uuid import UUID

from jose.exceptions import JWTError

from app.schemas.auth import RefreshTokenRequest
from app.utils.security import decode_refresh_token
from app.services.refresh_token_service import (
    create_and_store_refresh_token,
    get_refresh_token_record,
    revoke_refresh_token
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):

    # Register user and generate OTP
    try:
        user, otp = register_user(
            db=db,
            email=str(request.email),
            phone_number=request.phone_number,
            password=request.password
        )

    except DuplicateRegistrationError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or phone number already registered"
        )

    # Send verification email
    try:
        send_verification_email(
            email=user.email,
            otp=otp
        )

    except (smtplib.SMTPException, OSError):
        logger.exception(
            "Verification email delivery failed for user ID %s",
            user.id
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Account created, but verification email delivery failed. "
                "Please request a new verification email."
            )
        )

    return user



@router.post(
    "/verify-email",
    response_model=UserResponse
)
def verify_email(
    request: VerifyEmailOTPRequest,
    db: Session = Depends(get_db)
):

    try:
        user = verify_email_otp(
            db=db,
            email=str(request.email),
            otp=request.otp
        )

        return user

    except OTPNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="User or active OTP not found"
        )

    except InvalidOTPError:
        raise HTTPException(
            status_code=400,
            detail="Invalid OTP"
        )

    except OTPExpiredError:
        raise HTTPException(
            status_code=400,
            detail="OTP has expired"
        )

    except OTPAttemptsExceededError:
        raise HTTPException(
            status_code=429,
            detail="Maximum OTP attempts exceeded"
        )

    except EmailAlreadyVerifiedError:
        raise HTTPException(
            status_code=409,
            detail="Email is already verified"
        )

@router.post("/resend-otp")
def resend_otp(
    email: str,
    db: Session = Depends(get_db)
):
    try:
        user, otp = resend_email_otp(
            db=db,
            email=email
        )

        send_verification_email(
            email=user.email,
            otp=otp
        )

        return {
            "message": "Verification OTP sent successfully"
        }

    except OTPNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    except EmailAlreadyVerifiedError:
        raise HTTPException(
            status_code=409,
            detail="Email is already verified"
        )

    except OTPResendCooldownError:
        raise HTTPException(
            status_code=429,
            detail="Please wait 60 seconds before requesting another OTP"
        )

    except (smtplib.SMTPException, OSError):
        logger.exception("OTP email delivery failed")

        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email. Please try again later."
        )


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    try:
        user = login_user(
            db=db,
            email=request.email,
            password=request.password
        )

        access_token, expires_in = create_access_token(
            user_id=str(user.id)
        )

        refresh_token = create_and_store_refresh_token(
            db=db,
            user_id=user.id
        )

        db.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": {
                "id": str(user.id),
                "email": user.email,
                "phone_number": user.phone_number
            }
        }

    except InvalidCredentialsError:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    except EmailNotVerifiedError:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in"
        )

    except AccountNotActiveError:
        raise HTTPException(
            status_code=403,
            detail="Your account is not active"
        )

    except Exception:
        db.rollback()
        raise

@router.get("/me")
def get_me(

    current_user: User = Depends(get_current_user)
):
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "phone_number": current_user.phone_number,
        "status": current_user.status
    }

@router.post("/refresh")
def refresh_access_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token"
    )

    # Step 1: Decode and validate JWT
    try:
        payload = decode_refresh_token(request.refresh_token)

        user_id = UUID(payload["sub"])

    except (JWTError, KeyError, ValueError, TypeError):
        raise credentials_exception

    try:
        # Step 2: Find the stored refresh token
        token_record = get_refresh_token_record(
            db=db,
            token=request.refresh_token
        )

        if (
            token_record is None
            or token_record.is_revoked
            or token_record.expires_at <= datetime.now(timezone.utc)
            or token_record.user_id != user_id
        ):
            raise credentials_exception

        # Step 3: Check user account
        user = db.query(User).filter(User.id == user_id).first()

        if user is None or user.status != "active":
            raise credentials_exception

        # Step 4: Revoke old refresh token
        revoke_refresh_token(db, token_record)

        # Step 5: Generate new tokens
        access_token, expires_in = create_access_token(
            user_id=str(user.id)
        )

        new_refresh_token = create_and_store_refresh_token(
            db=db,
            user_id=user.id
        )

        # Step 6: Commit rotation atomically
        db.commit()

        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise