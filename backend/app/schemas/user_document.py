from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class UserDocumentCreate(BaseModel):
    document_type: Literal[
        "driving_license",
        "identity_proof",
        "other"
    ]

    document_number: str = Field(min_length=1, max_length=100)
    file_storage_key: str = Field(min_length=1, max_length=500)


class UserDocumentResponse(BaseModel):
    id: UUID
    user_id: UUID
    document_type: str
    document_number: str
    file_storage_key: str
    verification_status: Literal["pending", "verified", "rejected"]
    review_notes: str | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)