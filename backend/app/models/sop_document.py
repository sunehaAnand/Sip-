import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class SopLayer(enum.StrEnum):
    CATEGORY = "category"
    DEPARTMENT = "department"
    ROLE = "role"
    TASK = "task"


LAYER_ORDER = [SopLayer.CATEGORY, SopLayer.DEPARTMENT, SopLayer.ROLE, SopLayer.TASK]


class SopDocument(Base, UUIDPrimaryKeyMixin):
    """M14 SOP management. CLAUDE.md §4 documents this entity's fields
    (module_ref, layer, title, version, content_file_ref, published_at,
    supersedes_id) but not what "layer" means structurally — the ticket
    spells that out as a "4-layer hierarchy: Category/Department/Role/
    Task". Modeled as a real tree via parent_id (self-FK) rather than 4
    flat tag columns, since "hierarchy" implies nesting, not independent
    facets: a Task's full path is its ancestor chain up through Role,
    Department, to a root Category. module_ref keeps CLAUDE.md's literal
    field name, used as a free-text reference to which of the 14 pipeline
    modules (M01-M14) this SOP line covers — distinct from the
    Category/Department/Role/Task position, which is parent_id/layer.

    Versioning follows the same never-overwrite chain as ResearchDoc
    (POL-SIP-033) and Script (POL-SIP-034): supersedes_id + is_latest.
    CLAUDE.md §10 adds the one rule those two don't have: "a published
    SOP is immutable — create a new version, never edit the live one."
    A draft (published_at is None) can still be edited directly; only a
    published row forces app/services/sop_document.py's create_new_version
    path instead of an in-place update.
    """

    __tablename__ = "sop_document"

    layer: Mapped[SopLayer] = mapped_column(
        Enum(
            SopLayer,
            name="sop_layer",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.sop_document.id"), nullable=True
    )
    module_ref: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    file_key: Mapped[str | None] = mapped_column(String, nullable=True)
    file_name: Mapped[str | None] = mapped_column(String, nullable=True)
    content_type: Mapped[str | None] = mapped_column(String, nullable=True)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.sop_document.id"), nullable=True
    )
    is_latest: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String, nullable=False)
