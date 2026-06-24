import enum
import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class ScriptStage(enum.StrEnum):
    OUTLINE = "outline"
    DRAFT1 = "draft1"
    DRAFT2 = "draft2"
    REVIEW = "review"
    APPROVAL = "approval"
    FINAL = "final"
    LOCKED = "locked"


class Script(Base, UUIDPrimaryKeyMixin):
    """M07 7-stage script pipeline (CLAUDE.md §10): outline -> draft1 ->
    draft2 -> review -> approval -> final -> locked, sequential and never
    overwritten — every edit or stage advance appends a new version row
    with a diff against its predecessor (legal requirement for published
    content). `locked` is a terminal state: once a script's latest version
    reaches it, no further versions can be created.
    """

    __tablename__ = "script"

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    stage: Mapped[ScriptStage] = mapped_column(
        Enum(
            ScriptStage,
            name="script_stage",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    diff: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.script.id"), nullable=True
    )
    is_latest: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    author: Mapped[str] = mapped_column(String, nullable=False)
