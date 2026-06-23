from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ShowFormatSegment(BaseModel):
    name: str
    duration_min: int
    description: str


class ShowFormatBase(BaseModel):
    name: str
    purpose: str
    format_type: str
    ideal_duration_min: int
    ideal_duration_max: int
    guest_count_min: int
    guest_count_max: int
    best_for: str
    segments: list[ShowFormatSegment]


class ShowFormatCreate(ShowFormatBase):
    pass


class ShowFormatUpdate(BaseModel):
    name: str | None = None
    purpose: str | None = None
    format_type: str | None = None
    ideal_duration_min: int | None = None
    ideal_duration_max: int | None = None
    guest_count_min: int | None = None
    guest_count_max: int | None = None
    best_for: str | None = None
    segments: list[ShowFormatSegment] | None = None


class ShowFormatRead(ShowFormatBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    supersedes_id: UUID | None
    active: bool
    created_at: datetime
    updated_at: datetime
