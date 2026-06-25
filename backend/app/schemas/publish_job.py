from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.publish_job import PublishJobStatus


class PublishJobCreate(BaseModel):
    publish_target_id: UUID
    version_file_ref: str
    justification: str
    scheduled_at: datetime | None = None


class PublishJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    show_brief_id: UUID
    publish_target_id: UUID
    version_file_ref: str
    justification: str
    scheduled_at: datetime | None
    published_at: datetime | None
    status: PublishJobStatus
    created_at: datetime
    updated_at: datetime
