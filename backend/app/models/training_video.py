import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class TrainingVideo(Base, UUIDPrimaryKeyMixin):
    """M14 training video catalog. Not documented in CLAUDE.md §4 — built
    from the ticket's named pieces. "Video URL and F3 ref" per the ticket
    means either is supported: an externally-hosted video (video_url,
    e.g. an unlisted YouTube link) or one uploaded into F3 object storage
    (file_key) — same optional-attachment shape as SopDocument
    (POL-SIP-063), not a forced choice between the two. sop_document_id
    is nullable: most training videos walk through a specific SOP's
    procedure, but general onboarding content isn't always tied to one.
    """

    __tablename__ = "training_video"

    sop_document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.sop_document.id"), nullable=True
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    video_url: Mapped[str | None] = mapped_column(String, nullable=True)
    file_key: Mapped[str | None] = mapped_column(String, nullable=True)
    file_name: Mapped[str | None] = mapped_column(String, nullable=True)
    content_type: Mapped[str | None] = mapped_column(String, nullable=True)
    uploaded_by: Mapped[str] = mapped_column(String, nullable=False)
