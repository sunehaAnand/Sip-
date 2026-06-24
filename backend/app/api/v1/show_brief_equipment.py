from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.equipment_booking import EquipmentBookingRead
from app.services import equipment_booking as booking_service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/equipment-bookings", tags=["equipment"])

_can_read = require_roles("production_manager", "executive_producer")


@router.get("", response_model=list[EquipmentBookingRead])
async def list_equipment_bookings_for_brief(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[EquipmentBookingRead]:
    """All equipment booked for a show, across every item — the
    equipment-side counterpart to the crew call sheet (POL-SIP-036).
    """
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")

    bookings = await booking_service.list_bookings_for_brief(db, brief_id)
    return [EquipmentBookingRead.model_validate(b) for b in bookings]
