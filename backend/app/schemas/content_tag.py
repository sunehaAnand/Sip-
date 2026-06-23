from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.content_classification import Sentiment


class ContentTagBase(BaseModel):
    topic: str
    category: str
    keywords: list[str] = Field(min_length=5)
    sentiment: Sentiment
    target_audience: str
    complexity: str
    evergreen_score: int = Field(ge=1, le=10)
    show_suitability_score: int = Field(ge=0, le=100)


class ContentTagUpsert(ContentTagBase):
    pass


class ContentTagRead(ContentTagBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    item_id: UUID
    created_at: datetime
    updated_at: datetime
