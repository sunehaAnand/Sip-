from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.content_item import FactCheckStatus


class ContentItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    title: str | None
    body: str
    published_at: datetime
    ingested_at: datetime
    fact_check_status: FactCheckStatus
    category: str | None = None
    topic: str | None = None
    keywords: list[str] | None = None


class ContentItemSearchResponse(BaseModel):
    items: list[ContentItemRead]
    next_cursor: str | None
