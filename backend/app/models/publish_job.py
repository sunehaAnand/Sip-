import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class PublishJobStatus(enum.StrEnum):
    QUEUED = "queued"
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PublishJob(Base, UUIDPrimaryKeyMixin):
    """M11 publish job (CLAUDE.md §4: PublishJob(production_job_id, platform,
    version_file_ref, scheduled_at, published_at, justification)).

    Two deliberate departures from that literal schema:
    - No ProductionJob exists anywhere in the sprint plan (same gap as
      every M07-M10 entity built so far), so this links to show_brief_id
      directly.
    - "platform" isn't its own column here — it's owned by PublishTarget
      (publish_target_id), which the ticket also asks for. Storing it on
      both rows would let job.platform and job.publish_target.platform
      drift out of sync; the target is the single source of truth.

    This ticket builds the queue and its state machine only — actually
    calling a platform's API to publish (and the retry/webhook handling
    that goes with it) is POL-SIP-051, same split as 048/049 and 028/029.
    """

    __tablename__ = "publish_job"

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    publish_target_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.publish_target.id"), nullable=False
    )
    version_file_ref: Mapped[str] = mapped_column(String, nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[PublishJobStatus] = mapped_column(
        Enum(
            PublishJobStatus,
            name="publish_job_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=PublishJobStatus.QUEUED,
    )
