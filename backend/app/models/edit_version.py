import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class EditLevel(enum.StrEnum):
    RAW = "raw"
    ROUGH = "rough"
    FINE = "fine"
    MASTER = "master"


class EditVersion(Base, UUIDPrimaryKeyMixin):
    """M09 4-level edit tracker. CLAUDE.md §4 documents this entity as
    EditStage (production_job_id, level, output_file_ref, signed_off_by,
    signed_off_at); no ProductionJob exists anywhere in the sprint plan
    (same gap as every other M07/M08 entity), so this links to
    show_brief_id directly, and uses the ticket's literal name
    "EditVersion".

    Same never-overwrite + sequential-level discipline as Script
    (POL-SIP-034): raw -> rough -> fine -> master, one stage at a time.
    Content lives in F3 (like ResearchDoc, POL-SIP-033) since these are
    video files, not text — and since video can't be meaningfully
    text-diffed, `diff_metadata` is a manually-supplied note about what
    changed, not a computed diff.
    """

    __tablename__ = "edit_version"

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    level: Mapped[EditLevel] = mapped_column(
        Enum(
            EditLevel,
            name="edit_level",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    file_key: Mapped[str] = mapped_column(String, nullable=False)
    file_name: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    diff_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.edit_version.id"), nullable=True
    )
    is_latest: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    uploaded_by: Mapped[str] = mapped_column(String, nullable=False)
    signed_off_by: Mapped[str | None] = mapped_column(String, nullable=True)
    signed_off_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
