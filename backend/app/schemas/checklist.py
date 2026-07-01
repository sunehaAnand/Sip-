from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChecklistCreate(BaseModel):
    title: str
    items: list[str] = Field(min_length=1)


class ChecklistRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sop_document_id: UUID
    title: str
    items: list[str]
    created_by: str
    created_at: datetime
    updated_at: datetime


class ChecklistProgressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    checklist_id: UUID
    user_sub: str
    completed_items: list[int]
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
