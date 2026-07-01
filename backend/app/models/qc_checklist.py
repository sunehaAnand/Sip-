import enum
import uuid
from typing import Any

from sqlalchemy import JSON, Enum, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class QCChecklistItem(enum.StrEnum):
    """Not specified in CLAUDE.md — a reasonable default set of 9
    post-production QC checks for the master edit, grounded in standard
    broadcast-readiness review: audio/video technical quality, brand and
    legal compliance markers, and export spec.
    """

    AUDIO_LEVELS = "audio_levels"
    COLOR_GRADING = "color_grading"
    CAPTION_ACCURACY = "caption_accuracy"
    LOWER_THIRDS_ACCURACY = "lower_thirds_accuracy"
    BRAND_GUIDELINES_COMPLIANCE = "brand_guidelines_compliance"
    DURATION_COMPLIANCE = "duration_compliance"
    WATERMARK_PLACEMENT = "watermark_placement"
    TRANSITION_SMOOTHNESS = "transition_smoothness"
    EXPORT_FORMAT_COMPLIANCE = "export_format_compliance"


class QCStatus(enum.StrEnum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"


class QCChecklist(Base, UUIDPrimaryKeyMixin):
    """M09 QC gate: one per EditVersion (the master cut — see
    app/services/qc_checklist.py for the master-only restriction), 9
    fixed checklist items. Unlike GoNoGoCheck's binary go/no_go gate,
    this also tracks a numeric qc_score (percentage of items passed)
    alongside the pass/fail status — see _compute_status_and_score in
    app/services/qc_checklist.py.
    """

    __tablename__ = "qc_checklist"

    edit_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sip.edit_version.id"), nullable=False, unique=True
    )
    # {item_value: {"passed": bool | None, "signed_off_by": str | None,
    #               "signed_off_at": str | None, "notes": str | None}}
    checklist: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    # Rounded percentage of items signed off as passed, out of 9 (e.g. 4 of
    # 9 passed -> 44). Integer to match the score convention already used
    # for TrendScore (CLAUDE.md's 0-100 composite_score style) elsewhere.
    qc_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[QCStatus] = mapped_column(
        Enum(
            QCStatus,
            name="qc_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=QCStatus.PENDING,
    )
