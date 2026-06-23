import uuid
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class ShowFormat(Base, UUIDPrimaryKeyMixin):
    """M04 show format library (CLAUDE.md §4).

    Versioned like SopDocument (CLAUDE.md §10 gotcha: "never edit the live
    one") — editing a format creates a new row with version+1 and
    supersedes_id pointing at the row it replaces; the old row's `active`
    flips to False so only the latest version is selectable.
    """

    __tablename__ = "show_format"

    name: Mapped[str] = mapped_column(String, nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    format_type: Mapped[str] = mapped_column(String, nullable=False)
    ideal_duration_min: Mapped[int] = mapped_column(Integer, nullable=False)
    ideal_duration_max: Mapped[int] = mapped_column(Integer, nullable=False)
    guest_count_min: Mapped[int] = mapped_column(Integer, nullable=False)
    guest_count_max: Mapped[int] = mapped_column(Integer, nullable=False)
    best_for: Mapped[str] = mapped_column(Text, nullable=False)
    # [{"name": str, "duration_min": int, "description": str}, ...]
    segments: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_format.id"), nullable=True
    )
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
