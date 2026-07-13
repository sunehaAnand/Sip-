from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.schemas.show_brief import ShowBriefCreate, ShowBriefUpdate


async def get_show_brief(db: AsyncSession, brief_id: UUID) -> ShowBrief | None:
    return await db.get(ShowBrief, brief_id)


async def list_show_briefs(
    db: AsyncSession,
    *,
    status: ShowBriefStatus | None = None,
    content_item_id: UUID | None = None,
    limit: int = 100,
) -> list[ShowBrief]:
    # No cursor pagination here (unlike content_items) — a flat limit is
    # enough to stop an unbounded fetch from shipping tens of thousands of
    # rows to the client; add cursor support if callers need to page through
    # more than `limit` results.
    stmt = (
        select(ShowBrief)
        .order_by(ShowBrief.created_at.desc())
        .limit(limit)
    )
    if status is not None:
        stmt = stmt.where(ShowBrief.status == status)
    if content_item_id is not None:
        stmt = stmt.where(ShowBrief.content_item_id == content_item_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_show_brief(
    db: AsyncSession, payload: ShowBriefCreate, *, created_by: str
) -> ShowBrief:
    brief = ShowBrief(
        **payload.model_dump(), status=ShowBriefStatus.DRAFT, created_by=created_by
    )
    db.add(brief)
    await db.flush()
    await db.refresh(brief)
    return brief


async def update_show_brief(
    db: AsyncSession, brief: ShowBrief, payload: ShowBriefUpdate
) -> ShowBrief:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(brief, field, value)
    await db.flush()
    await db.refresh(brief)
    return brief


async def delete_show_brief(db: AsyncSession, brief: ShowBrief) -> None:
    if brief.status is not ShowBriefStatus.DRAFT:
        raise ValueError(
            f"ShowBrief {brief.id} cannot be deleted: status is {brief.status.value}, "
            "only draft briefs can be deleted"
        )
    await db.delete(brief)
    await db.flush()
