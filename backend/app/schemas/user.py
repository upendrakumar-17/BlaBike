from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    is_email_verified: bool
    phone_number: str
    status: Literal["active", "suspended", "inactive"]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)