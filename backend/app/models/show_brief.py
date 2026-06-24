import enum
import uuid
from typing import Any

from sqlalchemy import JSON, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class ShowBriefStatus(enum.StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class ShowBrief(Base, UUIDPrimaryKeyMixin):
    """M05 show brief (CLAUDE.md §4): the 5-question engine output that
    justifies turning a piece of content into a show, plus the ticket's
    planning fields (title, topic, angle, episode_number).

    `status` only tracks the brief's own lifecycle (draft -> submitted ->
    approved/rejected); the actual 3-stage Content->Editorial->Management
    approval workflow is a separate ShowApproval entity built in POL-SIP-028.
    """

    __tablename__ = "show_brief"

    content_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.content_item.id"), nullable=False
    )
    format_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_format.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    topic: Mapped[str] = mapped_column(String, nullable=False)
    angle: Mapped[str] = mapped_column(Text, nullable=False)
    # The 5-question engine (CLAUDE.md §4/§6).
    why_selected: Mapped[str] = mapped_column(Text, nullable=False)
    why_now: Mapped[str] = mapped_column(Text, nullable=False)
    why_important: Mapped[str] = mapped_column(Text, nullable=False)
    what_impact: Mapped[str] = mapped_column(Text, nullable=False)
    what_awareness: Mapped[str] = mapped_column(Text, nullable=False)
    audience_profile: Mapped[str] = mapped_column(Text, nullable=False)
    episode_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[ShowBriefStatus] = mapped_column(
        Enum(
            ShowBriefStatus,
            name="show_brief_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=ShowBriefStatus.DRAFT,
    )
    created_by: Mapped[str] = mapped_column(String, nullable=False)
    # AI-drafted (and human-editable) per-episode outline from POL-SIP-026's
    # sip.brief_generate_v1 — distinct from ShowFormat.segments, which is the
    # generic template this episode's outline was drafted from. Nullable:
    # briefs created without AI assistance won't have one.
    segments: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
