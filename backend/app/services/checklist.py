from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.checklist import Checklist, ChecklistCompletion


class InvalidItemIndexError(Exception):
    pass


async def get_checklist(db: AsyncSession, checklist_id: UUID) -> Checklist | None:
    return await db.get(Checklist, checklist_id)


async def list_checklists_for_sop(db: AsyncSession, sop_document_id: UUID) -> list[Checklist]:
    result = await db.execute(
        select(Checklist)
        .where(Checklist.sop_document_id == sop_document_id)
        .order_by(Checklist.created_at)
    )
    return list(result.scalars().all())


async def create_checklist(
    db: AsyncSession, *, sop_document_id: UUID, title: str, items: list[str], created_by: str
) -> Checklist:
    checklist = Checklist(
        sop_document_id=sop_document_id, title=title, items=items, created_by=created_by
    )
    db.add(checklist)
    await db.flush()
    await db.refresh(checklist)
    return checklist


async def get_progress(
    db: AsyncSession, checklist_id: UUID, *, user_sub: str
) -> ChecklistCompletion | None:
    return await db.scalar(
        select(ChecklistCompletion).where(
            ChecklistCompletion.checklist_id == checklist_id,
            ChecklistCompletion.user_sub == user_sub,
        )
    )


async def _get_or_create_progress(
    db: AsyncSession, checklist_id: UUID, *, user_sub: str
) -> ChecklistCompletion:
    progress = await get_progress(db, checklist_id, user_sub=user_sub)
    if progress is None:
        progress = ChecklistCompletion(
            checklist_id=checklist_id, user_sub=user_sub, completed_items=[]
        )
        db.add(progress)
        await db.flush()
    return progress


async def set_item_completion(
    db: AsyncSession,
    checklist: Checklist,
    *,
    user_sub: str,
    item_index: int,
    completed: bool,
) -> ChecklistCompletion:
    if item_index < 0 or item_index >= len(checklist.items):
        raise InvalidItemIndexError(
            f"Checklist {checklist.id} has {len(checklist.items)} items; "
            f"index {item_index} is out of range"
        )

    progress = await _get_or_create_progress(db, checklist.id, user_sub=user_sub)
    items = set(progress.completed_items)
    if completed:
        items.add(item_index)
    else:
        items.discard(item_index)
    progress.completed_items = sorted(items)

    progress.completed_at = (
        datetime.now(UTC) if len(items) == len(checklist.items) else None
    )

    await db.flush()
    await db.refresh(progress)
    return progress
