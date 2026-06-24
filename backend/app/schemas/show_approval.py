from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.show_approval import ApprovalStage, ApprovalStatus


class ShowApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    stage: ApprovalStage
    checklist_snapshot: dict[str, Any] | None
    approved_by: str | None
    approved_at: datetime | None
    status: ApprovalStatus
    created_at: datetime
    updated_at: datetime


class ApprovalActionRequest(BaseModel):
    checklist_snapshot: dict[str, Any] | None = None
