import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class QuestionCategory(enum.StrEnum):
    """Not specified in CLAUDE.md — a reasonable default covering the
    typical shape of an interview, used until product feedback says
    otherwise.
    """

    ICEBREAKER = "icebreaker"
    BACKGROUND = "background"
    CORE_TOPIC = "core_topic"
    CHALLENGING = "challenging"
    CLOSING = "closing"


class GuestQuestion(Base, UUIDPrimaryKeyMixin):
    """M07 guest-specific question bank (CLAUDE.md §6: "guest-specific
    question set"). Scoped to the guest profile, not a single show
    appearance — prep notes a producer builds up and reuses/refines across
    that guest's appearances over time.
    """

    __tablename__ = "guest_question"

    guest_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sip.guest_profile.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[QuestionCategory] = mapped_column(
        Enum(
            QuestionCategory,
            name="question_category",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_by: Mapped[str] = mapped_column(String, nullable=False)
