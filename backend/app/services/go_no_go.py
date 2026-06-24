from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.go_no_go_check import GoNoGoCheck, GoNoGoItem, GoNoGoStatus

GO_NO_GO_ITEMS = list(GoNoGoItem)


def _initial_checklist() -> dict[str, dict[str, object]]:
    return {
        item.value: {"passed": None, "signed_off_by": None, "signed_off_at": None, "notes": None}
        for item in GO_NO_GO_ITEMS
    }


def _compute_status(checklist: dict[str, dict[str, object]]) -> GoNoGoStatus:
    passed_values = [entry["passed"] for entry in checklist.values()]
    if any(value is False for value in passed_values):
        return GoNoGoStatus.NO_GO
    if all(value is True for value in passed_values):
        return GoNoGoStatus.GO
    return GoNoGoStatus.PENDING


async def get_go_no_go_check(db: AsyncSession, check_id: UUID) -> GoNoGoCheck | None:
    return await db.get(GoNoGoCheck, check_id)


async def get_go_no_go_check_for_brief(
    db: AsyncSession, show_brief_id: UUID
) -> GoNoGoCheck | None:
    return await db.scalar(select(GoNoGoCheck).where(GoNoGoCheck.show_brief_id == show_brief_id))


async def create_go_no_go_check(db: AsyncSession, *, show_brief_id: UUID) -> GoNoGoCheck:
    existing = await get_go_no_go_check_for_brief(db, show_brief_id)
    if existing is not None:
        raise ValueError(f"ShowBrief {show_brief_id} already has a go/no-go check")

    check = GoNoGoCheck(
        show_brief_id=show_brief_id,
        checklist=_initial_checklist(),
        status=GoNoGoStatus.PENDING,
    )
    db.add(check)
    await db.flush()
    await db.refresh(check)
    return check


async def sign_off_item(
    db: AsyncSession,
    check: GoNoGoCheck,
    item: GoNoGoItem,
    *,
    passed: bool,
    notes: str | None,
    signed_off_by: str,
) -> GoNoGoCheck:
    checklist = dict(check.checklist)
    checklist[item.value] = {
        "passed": passed,
        "signed_off_by": signed_off_by,
        "signed_off_at": datetime.now(UTC).isoformat(),
        "notes": notes,
    }
    check.checklist = checklist
    check.status = _compute_status(checklist)
    await db.flush()
    await db.refresh(check)
    return check
