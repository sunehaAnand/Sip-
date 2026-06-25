from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TrainingVideoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sop_document_id: UUID | None
    title: str
    video_url: str | None
    file_name: str | None
    content_type: str | None
    uploaded_by: str
    created_at: datetime
    updated_at: datetime
