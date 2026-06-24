from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.equipment_item import EquipmentItem
from app.schemas.equipment_item import EquipmentItemCreate, EquipmentItemUpdate


async def get_equipment_item(db: AsyncSession, item_id: UUID) -> EquipmentItem | None:
    return await db.get(EquipmentItem, item_id)


async def list_equipment_items(db: AsyncSession) -> list[EquipmentItem]:
    result = await db.execute(select(EquipmentItem).order_by(EquipmentItem.name))
    return list(result.scalars().all())


async def create_equipment_item(db: AsyncSession, payload: EquipmentItemCreate) -> EquipmentItem:
    item = EquipmentItem(**payload.model_dump())
    db.add(item)
    await db.flush()
    await db.refresh(item)
    return item


async def update_equipment_item(
    db: AsyncSession, item: EquipmentItem, payload: EquipmentItemUpdate
) -> EquipmentItem:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    await db.flush()
    await db.refresh(item)
    return item


async def delete_equipment_item(db: AsyncSession, item: EquipmentItem) -> None:
    await db.delete(item)
    await db.flush()
