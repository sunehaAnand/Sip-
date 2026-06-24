import enum

from sqlalchemy import Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class EquipmentType(enum.StrEnum):
    """Not specified in CLAUDE.md — a reasonable default covering a
    typical studio/field shoot kit, used until product feedback says
    otherwise.
    """

    CAMERA = "camera"
    MICROPHONE = "microphone"
    LIGHTING = "lighting"
    TRIPOD = "tripod"
    SWITCHER = "switcher"
    MONITOR = "monitor"
    CABLE_KIT = "cable_kit"


class EquipmentStatus(enum.StrEnum):
    AVAILABLE = "available"
    IN_REPAIR = "in_repair"
    RETIRED = "retired"


class EquipmentItem(Base, UUIDPrimaryKeyMixin):
    """M08 equipment catalog (CLAUDE.md §10: "equipment double-booking is
    unforgivable during a live shoot"). Unlike CrewAssignment
    (POL-SIP-036), equipment is reusable physical inventory — the same
    camera gets booked many times — so it's a persistent catalog record,
    not embedded directly in each booking. See EquipmentBooking for the
    per-show, per-time-window booking itself.
    """

    __tablename__ = "equipment_item"

    name: Mapped[str] = mapped_column(String, nullable=False)
    equipment_type: Mapped[EquipmentType] = mapped_column(
        Enum(
            EquipmentType,
            name="equipment_type",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    serial_number: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[EquipmentStatus] = mapped_column(
        Enum(
            EquipmentStatus,
            name="equipment_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=EquipmentStatus.AVAILABLE,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
