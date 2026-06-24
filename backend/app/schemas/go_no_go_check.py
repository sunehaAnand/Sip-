from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.go_no_go_check import GoNoGoStatus


class GoNoGoSignOffRequest(BaseModel):
    passed: bool
    notes: str | None = None


class GoNoGoCheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    checklist: dict[str, Any]
    status: GoNoGoStatus
    created_at: datetime
    updated_at: datetime
