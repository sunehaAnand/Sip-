import enum
import uuid
from typing import Any

from sqlalchemy import JSON, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class GoNoGoItem(enum.StrEnum):
    """Not specified in CLAUDE.md — a reasonable default set of 10
    pre-shoot readiness checks grounded in what M07/M08 already track
    (crew confirmation, equipment availability, script lock state), plus
    standard shoot-day basics CLAUDE.md doesn't model elsewhere.
    """

    CREW_CONFIRMED = "crew_confirmed"
    EQUIPMENT_READY = "equipment_ready"
    SCRIPT_LOCKED = "script_locked"
    GUEST_CONFIRMED = "guest_confirmed"
    LOCATION_SECURED = "location_secured"
    POWER_CONNECTIVITY_VERIFIED = "power_connectivity_verified"
    AV_EQUIPMENT_TESTED = "av_equipment_tested"
    LIGHTING_VERIFIED = "lighting_verified"
    LEGAL_CLEARANCE = "legal_clearance"
    SAFETY_CHECK = "safety_check"


class GoNoGoStatus(enum.StrEnum):
    PENDING = "pending"
    GO = "go"
    NO_GO = "no_go"


class GoNoGoCheck(Base, UUIDPrimaryKeyMixin):
    """M08 go/no-go gate: one per ShowBrief, 10 fixed checklist items, all
    of which must individually pass before the show is cleared to shoot
    (an "all-pass gate"). Each item is signed off independently — see
    app/services/go_no_go.py for the status computation (any explicit
    fail -> no_go, all 10 passed -> go, otherwise pending).
    """

    __tablename__ = "go_no_go_check"

    show_brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.show_brief.id"), nullable=False, unique=True
    )
    # {item_value: {"passed": bool | None, "signed_off_by": str | None,
    #               "signed_off_at": str | None, "notes": str | None}}
    checklist: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    status: Mapped[GoNoGoStatus] = mapped_column(
        Enum(
            GoNoGoStatus,
            name="go_no_go_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=GoNoGoStatus.PENDING,
    )
