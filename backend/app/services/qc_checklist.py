from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.edit_version import EditLevel, EditVersion
from app.models.qc_checklist import QCChecklist, QCChecklistItem, QCStatus

QC_ITEMS = list(QCChecklistItem)


def _initial_checklist() -> dict[str, dict[str, object]]:
    return {
        item.value: {"passed": None, "signed_off_by": None, "signed_off_at": None, "notes": None}
        for item in QC_ITEMS
    }


def _compute_status_and_score(
    checklist: dict[str, dict[str, object]]
) -> tuple[QCStatus, int]:
    passed_values = [entry["passed"] for entry in checklist.values()]
    score = round(100 * sum(1 for value in passed_values if value is True) / len(QC_ITEMS))
    if any(value is False for value in passed_values):
        return QCStatus.FAILED, score
    if all(value is True for value in passed_values):
        return QCStatus.PASSED, score
    return QCStatus.PENDING, score


async def get_qc_checklist(db: AsyncSession, checklist_id: UUID) -> QCChecklist | None:
    return await db.get(QCChecklist, checklist_id)


async def get_qc_checklist_for_version(
    db: AsyncSession, edit_version_id: UUID
) -> QCChecklist | None:
    return await db.scalar(
        select(QCChecklist).where(QCChecklist.edit_version_id == edit_version_id)
    )


async def create_qc_checklist(db: AsyncSession, *, edit_version: EditVersion) -> QCChecklist:
    if edit_version.level != EditLevel.MASTER:
        raise ValueError("QC can only be run against the master edit version")

    existing = await get_qc_checklist_for_version(db, edit_version.id)
    if existing is not None:
        raise ValueError(f"EditVersion {edit_version.id} already has a QC checklist")

    checklist = QCChecklist(
        edit_version_id=edit_version.id,
        checklist=_initial_checklist(),
        qc_score=0,
        status=QCStatus.PENDING,
    )
    db.add(checklist)
    await db.flush()
    await db.refresh(checklist)
    return checklist


async def sign_off_item(
    db: AsyncSession,
    qc_checklist: QCChecklist,
    item: QCChecklistItem,
    *,
    passed: bool,
    notes: str | None,
    signed_off_by: str,
) -> QCChecklist:
    checklist = dict(qc_checklist.checklist)
    checklist[item.value] = {
        "passed": passed,
        "signed_off_by": signed_off_by,
        "signed_off_at": datetime.now(UTC).isoformat(),
        "notes": notes,
    }
    qc_checklist.checklist = checklist
    qc_checklist.status, qc_checklist.qc_score = _compute_status_and_score(checklist)
    await db.flush()
    await db.refresh(qc_checklist)
    return qc_checklist
