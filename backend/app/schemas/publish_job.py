from datetime import datetime
from typing import Literal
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
    external_ref: str | None
    retry_count: int
    last_error: str | None
    created_at: datetime
    updated_at: datetime


class PublishWebhookRequest(BaseModel):
    """POL-SIP-051: inbound status update from a platform (or, more
    realistically here, whatever dispatches on its behalf) calling back
    asynchronously once a publish actually completes or fails.
    """

    status: Literal["published", "failed"]
    external_ref: str | None = None
    error: str | None = None
