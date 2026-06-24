import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class LongevityType(enum.StrEnum):
    ONE_DAY = "1-day"
    ONE_WEEK = "1-week"
    EVERGREEN = "evergreen"


class TrendScore(Base, UUIDPrimaryKeyMixin):
    """M03 trend score (CLAUDE.md §4/§6), one row per ContentItem.

    POL-SIP-017's scoring engine is deterministic and fills in everything it
    has a real signal for: search_volume_score (velocity proxy),
    x_engagement_score, news_frequency_score, and the political-relevance
    pair (public_impact_score/national_importance_score). educational_value_score
    and longevity_type have no deterministic signal and stay nullable until
    POL-SIP-019's AI enhancement (sip.trend_signal_v1) fills them in.
    """

    __tablename__ = "trend_score"

    item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sip.content_item.id"),
        nullable=False,
        unique=True,
    )
    search_volume_score: Mapped[int] = mapped_column(Integer, nullable=False)
    x_engagement_score: Mapped[int] = mapped_column(Integer, nullable=False)
    news_frequency_score: Mapped[int] = mapped_column(Integer, nullable=False)
    public_impact_score: Mapped[int] = mapped_column(Integer, nullable=False)
    national_importance_score: Mapped[int] = mapped_column(Integer, nullable=False)
    educational_value_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    longevity_type: Mapped[LongevityType | None] = mapped_column(
        Enum(
            LongevityType,
            name="longevity_type",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=True,
    )
    composite_score: Mapped[int] = mapped_column(Integer, nullable=False)
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Set by the daily trend job (POL-SIP-018) once a score's 48h decay
    # window has fully elapsed — archived scores drop out of the dashboard.
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Set by POL-SIP-019's AI enhancement (sip.trend_signal_v1). contextual_boost
    # has already been folded into composite_score by the time it's stored here
    # — kept alongside for explainability ("why did this score change").
    contextual_boost: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_breaking_news: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    # Model's self-reported confidence in the AI signal (POL-SIP-024 gate —
    # enhance_trend_score() refuses to apply a signal below the threshold).
    confidence: Mapped[int | None] = mapped_column(Integer, nullable=True)
