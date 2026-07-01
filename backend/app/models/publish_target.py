import enum

from sqlalchemy import Boolean, Enum, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class Platform(enum.StrEnum):
    """Not specified in CLAUDE.md beyond "11-platform" in the ticket title
    and the M13 analytics-ingestion platform list (CLAUDE.md §7: YouTube,
    Meta/Instagram+Facebook, X, LinkedIn, Spotify). Rounds that 6 out to
    11 with the other distribution channels CLAUDE.md's M11/M12 language
    implies for an Indian political content operation: WhatsApp Channels,
    Telegram, Threads, ShareChat, and the team's own website.
    """

    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    X = "x"
    LINKEDIN = "linkedin"
    SPOTIFY = "spotify"
    WHATSAPP_CHANNEL = "whatsapp_channel"
    TELEGRAM = "telegram"
    THREADS = "threads"
    SHARECHAT = "sharechat"
    WEBSITE = "website"


class PublishTarget(Base, UUIDPrimaryKeyMixin):
    """M11 platform catalog entry (CLAUDE.md §5 lists "platform catalog"
    under F4 Master Data; SIP owns its own F1-F9, so this is the local
    table rather than a call to a separate F4 service — same pattern as
    ShowFormat/GuestProfile).

    "Credential vault" per the ticket means this table never stores a raw
    token/secret — only credential_vault_ref, a pointer into wherever the
    actual credential lives (e.g. an AWS Secrets Manager ARN). Resolving
    that reference into a usable credential is the publish executor's job
    (POL-SIP-051), not this catalog's.
    """

    __tablename__ = "publish_target"
    __table_args__ = (
        UniqueConstraint(
            "platform", "account_identifier", name="uq_publish_target_platform_account"
        ),
    )

    name: Mapped[str] = mapped_column(String, nullable=False)
    platform: Mapped[Platform] = mapped_column(
        Enum(
            Platform,
            name="publish_platform",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    account_identifier: Mapped[str] = mapped_column(String, nullable=False)
    credential_vault_ref: Mapped[str] = mapped_column(String, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
