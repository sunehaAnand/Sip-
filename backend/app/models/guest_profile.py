import enum

from sqlalchemy import ARRAY, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class OnCameraComfort(enum.StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class GuestProfile(Base, UUIDPrimaryKeyMixin):
    """M07 guest profile (CLAUDE.md §4).

    Built minimally here, ahead of its own ticket (POL-SIP-035), because
    POL-SIP-027's guest recommendation engine needs real guest data to rank
    against. POL-SIP-035 owns the CRUD API and question-bank features this
    ticket doesn't need.
    """

    __tablename__ = "guest_profile"

    name: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    domain_expertise: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    social_presence: Mapped[str] = mapped_column(String, nullable=False)
    # Added in POL-SIP-038: notifying a guest (confirmation requests) needs
    # somewhere to actually send to — social_presence is descriptive text,
    # not a contact channel. Nullable since existing profiles predate this.
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    whatsapp_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    previous_appearances: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    on_camera_comfort: Mapped[OnCameraComfort] = mapped_column(
        Enum(
            OnCameraComfort,
            name="on_camera_comfort",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    language_preference: Mapped[str] = mapped_column(String, nullable=False)
