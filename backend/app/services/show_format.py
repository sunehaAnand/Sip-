from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.show_format import ShowFormat
from app.schemas.show_format import ShowFormatCreate, ShowFormatUpdate


async def get_show_format(db: AsyncSession, format_id: UUID) -> ShowFormat | None:
    return await db.get(ShowFormat, format_id)


async def list_show_formats(
    db: AsyncSession, *, active_only: bool = True
) -> list[ShowFormat]:
    stmt = select(ShowFormat).order_by(ShowFormat.name)
    if active_only:
        stmt = stmt.where(ShowFormat.active.is_(True))
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_show_format(db: AsyncSession, payload: ShowFormatCreate) -> ShowFormat:
    show_format = ShowFormat(**payload.model_dump(), version=1, supersedes_id=None, active=True)
    db.add(show_format)
    await db.flush()
    await db.refresh(show_format)
    return show_format


async def update_show_format(
    db: AsyncSession, current: ShowFormat, payload: ShowFormatUpdate
) -> ShowFormat:
    """Create a new version superseding `current`; never edit it in place."""
    fields = {
        "name": current.name,
        "purpose": current.purpose,
        "format_type": current.format_type,
        "ideal_duration_min": current.ideal_duration_min,
        "ideal_duration_max": current.ideal_duration_max,
        "guest_count_min": current.guest_count_min,
        "guest_count_max": current.guest_count_max,
        "best_for": current.best_for,
        "segments": current.segments,
    }
    fields.update(payload.model_dump(exclude_unset=True))

    new_version = ShowFormat(
        **fields,
        version=current.version + 1,
        supersedes_id=current.id,
        active=True,
    )
    current.active = False

    db.add(new_version)
    await db.flush()
    await db.refresh(new_version)
    return new_version


async def deactivate_show_format(db: AsyncSession, show_format: ShowFormat) -> None:
    show_format.active = False
    await db.flush()


async def get_version_history(db: AsyncSession, format_id: UUID) -> list[ShowFormat]:
    """All versions of the lineage containing `format_id`, oldest first."""
    current = await get_show_format(db, format_id)
    if current is None:
        return []

    # Walk back to the root (version 1).
    root = current
    while root.supersedes_id is not None:
        parent = await get_show_format(db, root.supersedes_id)
        if parent is None:
            break
        root = parent

    # Walk forward from the root collecting each subsequent version.
    history = [root]
    node = root
    while True:
        child = await db.scalar(select(ShowFormat).where(ShowFormat.supersedes_id == node.id))
        if child is None:
            break
        history.append(child)
        node = child

    return history
