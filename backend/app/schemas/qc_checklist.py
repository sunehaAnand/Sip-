from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.qc_checklist import QCStatus


class QCSignOffRequest(BaseModel):
    passed: bool
    notes: str | None = None


class QCChecklistRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    edit_version_id: UUID
    checklist: dict[str, Any]
    qc_score: int
    status: QCStatus
    created_at: datetime
    updated_at: datetime
