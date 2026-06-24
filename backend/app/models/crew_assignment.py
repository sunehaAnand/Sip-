import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class CrewRole(enum.StrEnum):
    """Not specified in CLAUDE.md — a reasonable default covering a
    typical studio/field shoot crew, used until product feedback says
    otherwise.
    """

    DIRECTOR = "director"
    PRODUCER = "producer"
    CAMERA_OPERATOR = "camera_operator"
    AUDIO_ENGINEER = "audio_engineer"
    LIGHTING_TECHNICIAN = "lighting_technician"
    EDITOR = "editor"
    PRODUCTION_ASSISTANT = "production_assistant"


class CrewAssignment(Base, UUIDPrimaryKeyMixin):
    """M07 crew planning (CLAUDE.md §11 DPDP: crew contact/availability is
    personal data, retained only for active production). No separate crew
    roster entity exists anywhere in the sprint plan, so identity, role,
    and the assignment itself live in one row here, scoped to the show
    it's staffing — same shape as ResearchDoc/Script/GuestQuestion.
    """

    __tablename__ = "crew_assignment"

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    crew_member_name: Mapped[str] = mapped_column(String, nullable=False)
    crew_member_contact: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[CrewRole] = mapped_column(
        Enum(
            CrewRole,
            name="crew_role",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    call_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    wrap_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    location: Mapped[str] = mapped_column(String, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by: Mapped[str] = mapped_column(String, nullable=False)
