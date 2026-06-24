from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.equipment_booking import (
    EquipmentBookingCreate,
    EquipmentBookingRead,
    EquipmentBookingUpdate,
)
from app.schemas.equipment_item import EquipmentItemCreate, EquipmentItemRead, EquipmentItemUpdate
from app.services import equipment_booking as booking_service
from app.services import equipment_item as item_service
from app.services.equipment_booking import EquipmentConflictError, EquipmentUnavailableError

router = APIRouter(prefix="/equipment", tags=["equipment"])

# M08 production is production_manager/executive_producer-owned per
# CLAUDE.md's role table; no equipment-specific role exists.
_can_manage = require_roles("production_manager", "executive_producer")


async def _get_item_or_404(db: AsyncSession, item_id: UUID):
    item = await item_service.get_equipment_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    return item


async def _get_booking_or_404(db: AsyncSession, item_id: UUID, booking_id: UUID):
    booking = await booking_service.get_equipment_booking(db, booking_id)
    if booking is None or booking.equipment_item_id != item_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    return booking


@router.post("", response_model=EquipmentItemRead, status_code=status.HTTP_201_CREATED)
async def create_equipment_item(
    payload: EquipmentItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> EquipmentItemRead:
    item = await item_service.create_equipment_item(db, payload)
    result = EquipmentItemRead.model_validate(item)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="equipment_item.created",
        entity_type="EquipmentItem",
        entity_id=item.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[EquipmentItemRead])
async def list_equipment_items(
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[EquipmentItemRead]:
    items = await item_service.list_equipment_items(db)
    return [EquipmentItemRead.model_validate(i) for i in items]


@router.get("/{item_id}", response_model=EquipmentItemRead)
async def get_equipment_item(
    item_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> EquipmentItemRead:
    item = await _get_item_or_404(db, item_id)
    return EquipmentItemRead.model_validate(item)


@router.patch("/{item_id}", response_model=EquipmentItemRead)
async def update_equipment_item(
    item_id: UUID,
    payload: EquipmentItemUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> EquipmentItemRead:
    item = await _get_item_or_404(db, item_id)
    before = EquipmentItemRead.model_validate(item).model_dump(mode="json")

    updated = await item_service.update_equipment_item(db, item, payload)
    result = EquipmentItemRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="equipment_item.updated",
        entity_type="EquipmentItem",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_equipment_item(
    item_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> None:
    item = await _get_item_or_404(db, item_id)
    before = EquipmentItemRead.model_validate(item).model_dump(mode="json")

    await item_service.delete_equipment_item(db, item)

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="equipment_item.deleted",
        entity_type="EquipmentItem",
        entity_id=item_id,
        before=before,
    )


@router.post(
    "/{item_id}/bookings", response_model=EquipmentBookingRead, status_code=status.HTTP_201_CREATED
)
async def create_equipment_booking(
    item_id: UUID,
    payload: EquipmentBookingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> EquipmentBookingRead:
    item = await _get_item_or_404(db, item_id)

    try:
        booking = await booking_service.create_equipment_booking(
            db, item, payload, booked_by=current_user.sub
        )
    except (EquipmentConflictError, EquipmentUnavailableError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = EquipmentBookingRead.model_validate(booking)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="equipment_booking.created",
        entity_type="EquipmentBooking",
        entity_id=booking.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("/{item_id}/bookings", response_model=list[EquipmentBookingRead])
async def list_equipment_bookings(
    item_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[EquipmentBookingRead]:
    await _get_item_or_404(db, item_id)
    bookings = await booking_service.list_bookings_for_item(db, item_id)
    return [EquipmentBookingRead.model_validate(b) for b in bookings]


@router.get("/{item_id}/bookings/{booking_id}", response_model=EquipmentBookingRead)
async def get_equipment_booking(
    item_id: UUID,
    booking_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> EquipmentBookingRead:
    await _get_item_or_404(db, item_id)
    booking = await _get_booking_or_404(db, item_id, booking_id)
    return EquipmentBookingRead.model_validate(booking)


@router.patch("/{item_id}/bookings/{booking_id}", response_model=EquipmentBookingRead)
async def update_equipment_booking(
    item_id: UUID,
    booking_id: UUID,
    payload: EquipmentBookingUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> EquipmentBookingRead:
    await _get_item_or_404(db, item_id)
    booking = await _get_booking_or_404(db, item_id, booking_id)
    before = EquipmentBookingRead.model_validate(booking).model_dump(mode="json")

    try:
        updated = await booking_service.update_equipment_booking(db, booking, payload)
    except EquipmentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = EquipmentBookingRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="equipment_booking.updated",
        entity_type="EquipmentBooking",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{item_id}/bookings/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_equipment_booking(
    item_id: UUID,
    booking_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> None:
    await _get_item_or_404(db, item_id)
    booking = await _get_booking_or_404(db, item_id, booking_id)
    before = EquipmentBookingRead.model_validate(booking).model_dump(mode="json")

    await booking_service.delete_equipment_booking(db, booking)

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="equipment_booking.deleted",
        entity_type="EquipmentBooking",
        entity_id=booking_id,
        before=before,
    )
