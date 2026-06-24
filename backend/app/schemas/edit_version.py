from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.edit_version import EditLevel


class EditVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    level: EditLevel
    file_name: str
    content_type: str
    diff_metadata: dict[str, Any] | None
    version: int
    supersedes_id: UUID | None
    is_latest: bool
    uploaded_by: str
    signed_off_by: str | None
    signed_off_at: datetime | None
    created_at: datetime
    updated_at: datetime
