from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResearchDocRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    title: str
    file_name: str
    content_type: str
    version: int
    supersedes_id: UUID | None
    is_latest: bool
    uploaded_by: str
    created_at: datetime
    updated_at: datetime
