import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class AnalyticsSnapshot(Base, UUIDPrimaryKeyMixin):
    """M13 analytics ingestion. The ticket calls this "AnalyticsSnapshot" —
    used that literal name over CLAUDE.md §4's documented entity for this
    data, PerformanceMetric, same as POL-SIP-043 preferred its ticket's
    "EditVersion" over CLAUDE.md's "EditStage". Fields otherwise match
    CLAUDE.md §4's PerformanceMetric schema exactly: publish_job_id, reach,
    watch_time_pct, retention_rate, shares, comments, ctr, new_followers,
    captured_at.

    Unlike most FKs built so far (which had to fall back to show_brief_id
    because no ProductionJob exists), publish_job_id is real — PublishJob
    (POL-SIP-050) already exists and is the right link: a published post.

    Many rows per PublishJob over time, not one upsert-able row — each
    ingestion run is a new point-in-time snapshot, which is the whole
    point per CLAUDE.md §10: "Analytics ingestion can lag by hours.
    Always display metrics with an explicit 'as of [timestamp]' label" —
    captured_at is that timestamp.
    """

    __tablename__ = "analytics_snapshot"

    publish_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.publish_job.id"), nullable=False
    )
    reach: Mapped[int] = mapped_column(Integer, nullable=False)
    watch_time_pct: Mapped[float] = mapped_column(Float, nullable=False)
    retention_rate: Mapped[float] = mapped_column(Float, nullable=False)
    shares: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[int] = mapped_column(Integer, nullable=False)
    ctr: Mapped[float] = mapped_column(Float, nullable=False)
    new_followers: Mapped[int] = mapped_column(Integer, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
