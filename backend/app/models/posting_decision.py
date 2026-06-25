import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class PostingJustification(enum.StrEnum):
    """Not specified in CLAUDE.md — a reasonable default set grounded in
    concepts the pipeline already scores for elsewhere: TrendScore's
    (M03) longevity_type (1-day/1-week/evergreen) and breaking-news
    detection (POL-SIP-019's sip.trend_signal_v1).
    """

    BREAKING_NEWS = "breaking_news"
    TRENDING_TOPIC = "trending_topic"
    EVERGREEN_CONTENT = "evergreen_content"
    SCHEDULED_FEATURE = "scheduled_feature"
    AUDIENCE_ENGAGEMENT = "audience_engagement"
    COMPETITIVE_RESPONSE = "competitive_response"


class PostingDecisionStatus(enum.StrEnum):
    APPROVED = "approved"
    PENDING_OVERRIDE = "pending_override"
    OVERRIDE_APPROVED = "override_approved"
    OVERRIDE_REJECTED = "override_rejected"


class PostingDecision(Base, UUIDPrimaryKeyMixin):
    """M12 posting justification + timing engine. CLAUDE.md §4 doesn't
    document this entity's schema (unlike most others) — built from the
    ticket's named pieces: a justification enum, a mandatory free-text
    reason, and an override-approval path.

    "Override" means deviating from the standard, distribution_lead-only
    decision path (e.g. posting outside the format's usual platform mix,
    or overriding the AI/timing guidance) — those require a separate
    approver, the same separation-of-duties the codebase already applies
    to EditVersion sign-off (POL-SIP-043). A non-override decision is
    APPROVED immediately; an override starts PENDING_OVERRIDE.

    One row per (show_brief, platform) posting decision — links to
    PublishTarget (POL-SIP-050) rather than a bare Platform enum value,
    since the decision is about a specific account, not just a platform
    in the abstract.
    """

    __tablename__ = "posting_decision"

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    publish_target_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.publish_target.id"), nullable=False
    )
    justification: Mapped[PostingJustification] = mapped_column(
        Enum(
            PostingJustification,
            name="posting_justification",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    planned_post_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_override: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[PostingDecisionStatus] = mapped_column(
        Enum(
            PostingDecisionStatus,
            name="posting_decision_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    decided_by: Mapped[str] = mapped_column(String, nullable=False)
    override_reviewed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    override_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
