from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    phone_number: str = Field(
        min_length=8,
        max_length=16,
        pattern=r"^\+[1-9]\d{7,14}$"
    )
    password: str = Field(
        min_length=8,
        max_length=128
    )


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128
    )


class VerifyEmailOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$"
    )

class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1)