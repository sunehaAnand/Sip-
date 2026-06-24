import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class ApprovalStage(enum.StrEnum):
    CONTENT = "content"
    EDITORIAL = "editorial"
    MANAGEMENT = "management"


class ApprovalStatus(enum.StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ShowApproval(Base, UUIDPrimaryKeyMixin):
    """M06 3-stage show approval (CLAUDE.md §4/§10): Content -> Editorial ->
    Management, sequential and mandatory — no stage can be skipped. Enforced
    in app/services/show_approval.py, not just at the UI layer.

    One row per (show_brief_id, stage), all three created together when the
    brief is submitted for approval.
    """

    __tablename__ = "show_approval"
    __table_args__ = (
        UniqueConstraint("show_brief_id", "stage", name="uq_show_approval_brief_stage"),
    )

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    stage: Mapped[ApprovalStage] = mapped_column(
        Enum(
            ApprovalStage,
            name="approval_stage",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    checklist_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[ApprovalStatus] = mapped_column(
        Enum(
            ApprovalStatus,
            name="approval_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=ApprovalStatus.PENDING,
    )
