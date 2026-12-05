from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VehicleCreate(BaseModel):
    registration_number: str = Field(min_length=1, max_length=20)
    manufacturer: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    manufacturing_year: int = Field(ge=1900, le=2100)
    color: str | None = Field(default=None, max_length=50)
    passenger_seat_capacity: int = Field(default=1, ge=1)


class VehicleUpdate(BaseModel):
    registration_number: str | None = Field(default=None, min_length=1, max_length=20)
    manufacturer: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=100)
    manufacturing_year: int | None = Field(default=None, ge=1900, le=2100)
    color: str | None = Field(default=None, max_length=50)
    passenger_seat_capacity: int | None = Field(default=None, ge=1)


class VehicleResponse(BaseModel):
    id: UUID
    owner_id: UUID
    registration_number: str
    manufacturer: str
    model: str
    manufacturing_year: int
    color: str | None
    passenger_seat_capacity: int
    verification_status: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)