from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.services import guest_profile as guest_service
from app.services import preproduction_notifications
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/guests/{guest_id}", tags=["guest-confirmations"])

# content_lead builds the brief; guest_manager owns M07's guest profile
# system per CLAUDE.md's role table — both plausibly trigger this.
_can_request = require_roles("content_lead", "guest_manager")


@router.post("/request-confirmation", status_code=status.HTTP_202_ACCEPTED)
async def request_guest_confirmation(
    brief_id: UUID,
    guest_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_request),
) -> dict[str, str]:
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")

    guest = await guest_service.get_guest_profile(db, guest_id)
    if guest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    if not guest.email and not guest.whatsapp_phone:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Guest {guest.name} has no email or WhatsApp number on file",
        )

    await preproduction_notifications.notify_guest_confirmation_requested(guest, brief)
    return {"status": "confirmation_requested"}
