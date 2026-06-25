from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.sop_document import SopLayer


class SopDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    layer: SopLayer
    parent_id: UUID | None
    module_ref: str
    title: str
    version: int
    file_name: str | None
    content_type: str | None
    supersedes_id: UUID | None
    is_latest: bool
    published_at: datetime | None
    created_by: str
    created_at: datetime
    updated_at: datetime


class SopDocumentUpdate(BaseModel):
    title: str | None = None
    module_ref: str | None = None
