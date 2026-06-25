import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class Checklist(Base, UUIDPrimaryKeyMixin):
    """M14 SOP checklist (e.g. a role's onboarding checklist). Not
    documented in CLAUDE.md §4 — built from the ticket's named pieces.
    Items are freeform strings the trainer defines per SOP, unlike
    GoNoGoCheck/QCChecklist's fixed enum item sets (those are operational
    gates with a known, small item count; this is reference/training
    content where the item list varies per SOP and trainer).
    """

    __tablename__ = "checklist"

    sop_document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.sop_document.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    items: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String, nullable=False)


class ChecklistCompletion(Base, UUIDPrimaryKeyMixin):
    """Per-user progress against a Checklist — one row per (checklist,
    user). completed_items holds the *indices* into Checklist.items that
    this user has checked off; completed_at is set once every item is
    done and cleared again if an item is unchecked afterward (progress
    isn't a one-way ratchet — a trainee can revisit and uncheck something
    they want to redo).
    """

    __tablename__ = "checklist_completion"
    __table_args__ = (
        UniqueConstraint("checklist_id", "user_sub", name="uq_checklist_completion_user"),
    )

    checklist_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.checklist.id"), nullable=False
    )
    user_sub: Mapped[str] = mapped_column(String, nullable=False)
    completed_items: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
