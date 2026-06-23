from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.content_classification import Sentiment


class ContentClassificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    content_item_id: UUID
    category: str
    sentiment: Sentiment
    relevance_score: int
    classified_at: datetime
