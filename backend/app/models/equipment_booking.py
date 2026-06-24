import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class EquipmentBooking(Base, UUIDPrimaryKeyMixin):
    """M08 equipment booking (CLAUDE.md §10: conflict detection "runs on
    every booking save — not just on submit"). Links a reusable
    EquipmentItem to a specific ShowBrief for a time window; the same
    item can have many bookings over its lifetime, but never two
    overlapping ones.
    """

    __tablename__ = "equipment_booking"

    equipment_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.equipment_item.id"), nullable=False
    )
    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False
    )
    call_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    wrap_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    booked_by: Mapped[str] = mapped_column(String, nullable=False)
