from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.equipment_booking import EquipmentBooking
from app.models.equipment_item import EquipmentItem, EquipmentStatus
from app.schemas.equipment_booking import EquipmentBookingCreate, EquipmentBookingUpdate


class EquipmentConflictError(Exception):
    pass


class EquipmentUnavailableError(Exception):
    pass


async def get_equipment_booking(db: AsyncSession, booking_id: UUID) -> EquipmentBooking | None:
    return await db.get(EquipmentBooking, booking_id)


async def list_bookings_for_item(
    db: AsyncSession, equipment_item_id: UUID
) -> list[EquipmentBooking]:
    result = await db.execute(
        select(EquipmentBooking)
        .where(EquipmentBooking.equipment_item_id == equipment_item_id)
        .order_by(EquipmentBooking.call_time)
    )
    return list(result.scalars().all())


async def list_bookings_for_brief(db: AsyncSession, show_brief_id: UUID) -> list[EquipmentBooking]:
    result = await db.execute(
        select(EquipmentBooking)
        .where(EquipmentBooking.show_brief_id == show_brief_id)
        .order_by(EquipmentBooking.call_time)
    )
    return list(result.scalars().all())


async def _find_conflict(
    db: AsyncSession,
    *,
    equipment_item_id: UUID,
    call_time: datetime,
    wrap_time: datetime,
    exclude_id: UUID | None = None,
) -> EquipmentBooking | None:
    """Same equipment item, overlapping [call_time, wrap_time] window.
    CLAUDE.md §10: double-booking equipment is "unforgivable during a
    live shoot"; this check runs on every booking save (create and
    update), not just on submit.
    """
    stmt = select(EquipmentBooking).where(
        EquipmentBooking.equipment_item_id == equipment_item_id,
        EquipmentBooking.call_time < wrap_time,
        EquipmentBooking.wrap_time > call_time,
    )
    if exclude_id is not None:
        stmt = stmt.where(EquipmentBooking.id != exclude_id)
    return await db.scalar(stmt)


def _conflict_message(conflict: EquipmentBooking) -> str:
    return (
        f"This equipment item is already booked from {conflict.call_time} to "
        f"{conflict.wrap_time} (booking {conflict.id}) — overlaps the requested window"
    )


async def create_equipment_booking(
    db: AsyncSession,
    equipment_item: EquipmentItem,
    payload: EquipmentBookingCreate,
    *,
    booked_by: str,
) -> EquipmentBooking:
    if equipment_item.status is not EquipmentStatus.AVAILABLE:
        raise EquipmentUnavailableError(
            f"{equipment_item.name} is {equipment_item.status.value} and cannot be booked"
        )

    conflict = await _find_conflict(
        db,
        equipment_item_id=equipment_item.id,
        call_time=payload.call_time,
        wrap_time=payload.wrap_time,
    )
    if conflict is not None:
        raise EquipmentConflictError(_conflict_message(conflict))

    booking = EquipmentBooking(
        equipment_item_id=equipment_item.id, booked_by=booked_by, **payload.model_dump()
    )
    db.add(booking)
    await db.flush()
    await db.refresh(booking)
    return booking


async def update_equipment_booking(
    db: AsyncSession, booking: EquipmentBooking, payload: EquipmentBookingUpdate
) -> EquipmentBooking:
    updates = payload.model_dump(exclude_unset=True)

    if "call_time" in updates or "wrap_time" in updates:
        call_time = updates.get("call_time", booking.call_time)
        wrap_time = updates.get("wrap_time", booking.wrap_time)
        conflict = await _find_conflict(
            db,
            equipment_item_id=booking.equipment_item_id,
            call_time=call_time,
            wrap_time=wrap_time,
            exclude_id=booking.id,
        )
        if conflict is not None:
            raise EquipmentConflictError(_conflict_message(conflict))

    for field, value in updates.items():
        setattr(booking, field, value)
    await db.flush()
    await db.refresh(booking)
    return booking


async def delete_equipment_booking(db: AsyncSession, booking: EquipmentBooking) -> None:
    await db.delete(booking)
    await db.flush()
