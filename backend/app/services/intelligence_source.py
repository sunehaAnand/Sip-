from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence_source import IntelligenceSource
from app.schemas.intelligence_source import (
    IntelligenceSourceCreate,
    IntelligenceSourceUpdate,
)


async def create_source(
    db: AsyncSession, payload: IntelligenceSourceCreate
) -> IntelligenceSource:
    source = IntelligenceSource(**payload.model_dump())
    db.add(source)
    await db.flush()
    await db.refresh(source)
    return source


async def get_source(db: AsyncSession, source_id: UUID) -> IntelligenceSource | None:
    return await db.get(IntelligenceSource, source_id)


async def list_sources(
    db: AsyncSession, *, active_only: bool = False
) -> list[IntelligenceSource]:
    stmt = select(IntelligenceSource).order_by(IntelligenceSource.name)
    if active_only:
        stmt = stmt.where(IntelligenceSource.active.is_(True))
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def update_source(
    db: AsyncSession, source: IntelligenceSource, payload: IntelligenceSourceUpdate
) -> IntelligenceSource:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    await db.flush()
    await db.refresh(source)
    return source


async def delete_source(db: AsyncSession, source: IntelligenceSource) -> None:
    await db.delete(source)
    await db.flush()
