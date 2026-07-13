from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.content_classification import Sentiment
from app.models.content_item import FactCheckStatus
from app.models.intelligence_source import SourceType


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
    # From ContentClassification (sip.content_classify_v1 output) — None until
    # POST /{id}/classification has run at least once.
    sentiment: Sentiment | None = None
    relevance_score: int | None = None
    # Denormalised from the item's IntelligenceSource so list views don't need
    # a second round-trip per row.
    source_name: str | None = None
    source_type: SourceType | None = None
    source_url: str | None = None


class ContentItemSearchResponse(BaseModel):
    items: list[ContentItemRead]
    next_cursor: str | None


class ContentItemFactCheckUpdate(BaseModel):
    status: FactCheckStatus


class ContentItemOverrideRequest(BaseModel):
    """Manual human override of the AI classification, F5-audited.

    Targets ContentClassification (not ContentTag — the latter has no
    populating pipeline yet, see content_tag.py). Requires the item to have
    been auto-classified first, since relevance_score/sentiment have no
    sensible default to invent for a brand-new row.
    """

    category: str | None = None
    relevance_score: int | None = Field(default=None, ge=0, le=100)
