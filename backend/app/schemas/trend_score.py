from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.trend_score import LongevityType


class TrendScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    item_id: UUID
    search_volume_score: int
    x_engagement_score: int
    news_frequency_score: int
    public_impact_score: int
    national_importance_score: int
    educational_value_score: int | None
    longevity_type: LongevityType | None
    contextual_boost: int | None
    is_breaking_news: bool | None
    confidence: int | None
    composite_score: int
    scored_at: datetime
