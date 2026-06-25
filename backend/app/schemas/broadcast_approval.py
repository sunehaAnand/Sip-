from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.broadcast_approval import BroadcastApprovalStatus, BroadcastGate


class BroadcastApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    gate: BroadcastGate
    checklist_snapshot: dict[str, Any] | None
    cleared_by: str | None
    cleared_at: datetime | None
    status: BroadcastApprovalStatus
    escalated_at: datetime | None
    created_at: datetime
    updated_at: datetime


class BroadcastApprovalActionRequest(BaseModel):
    checklist_snapshot: dict[str, Any] | None = None
