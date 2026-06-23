import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class FactCheckStatus(enum.StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    FLAGGED = "flagged"
    REJECTED = "rejected"


class ContentItem(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "content_item"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_content_item_source_external"),
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.intelligence_source.id"), nullable=False
    )
    # Adapter-native id (tweet id, RSS guid, etc.) — required to dedupe re-polled items.
    external_id: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fact_check_status: Mapped[FactCheckStatus] = mapped_column(
        Enum(
            FactCheckStatus,
            name="fact_check_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=FactCheckStatus.PENDING,
    )
    # Sum of likes/retweets/replies/quotes — only populated for X-sourced
    # items (the only adapter with engagement data); 0 for RSS/NewsAPI/manual.
    engagement_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
