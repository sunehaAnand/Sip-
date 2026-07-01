from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.publish_target import PublishTarget
from app.schemas.publish_target import PublishTargetCreate, PublishTargetUpdate


class DuplicatePublishTargetError(Exception):
    pass


async def get_publish_target(db: AsyncSession, target_id: UUID) -> PublishTarget | None:
    return await db.get(PublishTarget, target_id)


async def list_publish_targets(db: AsyncSession) -> list[PublishTarget]:
    result = await db.execute(select(PublishTarget).order_by(PublishTarget.name))
    return list(result.scalars().all())


async def create_publish_target(
    db: AsyncSession, payload: PublishTargetCreate
) -> PublishTarget:
    target = PublishTarget(**payload.model_dump())
    db.add(target)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise DuplicatePublishTargetError(
            f"A {payload.platform.value} target for account "
            f"{payload.account_identifier!r} already exists"
        ) from exc
    await db.refresh(target)
    return target


async def update_publish_target(
    db: AsyncSession, target: PublishTarget, payload: PublishTargetUpdate
) -> PublishTarget:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(target, field, value)
    await db.flush()
    await db.refresh(target)
    return target


async def delete_publish_target(db: AsyncSession, target: PublishTarget) -> None:
    await db.delete(target)
    await db.flush()
