import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class BroadcastGate(enum.StrEnum):
    LEGAL = "legal"
    EDITORIAL = "editorial"
    MANAGEMENT = "management"


class BroadcastApprovalStatus(enum.StrEnum):
    PENDING = "pending"
    CLEARED = "cleared"
    REJECTED = "rejected"


class BroadcastApproval(Base, UUIDPrimaryKeyMixin):
    """M10 3-gate broadcast approval (CLAUDE.md §4/§10): Legal -> Editorial ->
    Management, sequential and mandatory. CLAUDE.md §10 is explicit: "Legal
    must clear before Editorial finalises; both must clear before Management
    signs. Do not allow parallel gate completion." Same state-machine shape
    as ShowApproval (M06) — see app/services/broadcast_approval.py — with
    CLAUDE.md's literal field names for this entity (gate/cleared_by/cleared_at
    instead of stage/approved_by/approved_at).

    CLAUDE.md §4 documents this entity as BroadcastApproval(production_job_id,
    gate, checklist_snapshot, cleared_by, cleared_at) — no ProductionJob
    exists anywhere in the sprint plan (same gap as every M07-M09 entity
    built so far), so this links to show_brief_id directly.

    One row per (show_brief_id, gate), all three created together when the
    broadcast approval workflow starts.
    """

    __tablename__ = "broadcast_approval"
    __table_args__ = (
        UniqueConstraint("show_brief_id", "gate", name="uq_broadcast_approval_brief_gate"),
    )

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    gate: Mapped[BroadcastGate] = mapped_column(
        Enum(
            BroadcastGate,
            name="broadcast_gate",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    checklist_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    cleared_by: Mapped[str | None] = mapped_column(String, nullable=True)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[BroadcastApprovalStatus] = mapped_column(
        Enum(
            BroadcastApprovalStatus,
            name="broadcast_approval_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=BroadcastApprovalStatus.PENDING,
    )
    # Set once by POL-SIP-049's escalation job when this gate has been the
    # pipeline's actionable bottleneck for longer than the SLA threshold —
    # prevents re-notifying every time the periodic check runs.
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
