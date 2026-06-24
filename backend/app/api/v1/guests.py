from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.guest_profile import GuestProfileCreate, GuestProfileRead, GuestProfileUpdate
from app.schemas.guest_recommendation import (
    GuestRecommendationRequest,
    GuestRecommendationResponse,
    RankedGuest,
)
from app.services import guest_profile as profile_service
from app.services.ai_confidence import LowConfidenceError
from app.services.guest_recommendation import NoGuestsAvailableError, recommend_guests

router = APIRouter(prefix="/guests", tags=["guests"])

# M05 (show brief builder) is content_lead-owned per CLAUDE.md's role table.
_can_manage = require_roles("content_lead")

# M07 guest profile system is guest_manager-owned per CLAUDE.md's role
# table; production_manager owns M07 broadly. content_lead also gets read
# access (same reasoning as the /recommend endpoint above) to browse guests
# while building a brief.
_can_write_profile = require_roles("guest_manager", "production_manager")
_can_read_profile = require_roles("guest_manager", "production_manager", "content_lead")


@router.post("/recommend", response_model=GuestRecommendationResponse)
async def recommend_guests_endpoint(
    payload: GuestRecommendationRequest,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> GuestRecommendationResponse:
    try:
        ranked, confidence = await recommend_guests(
            db,
            topic=payload.topic,
            episode_number=payload.episode_number,
            angle=payload.angle,
            past_guest_ids=payload.past_guest_ids,
        )
    except NoGuestsAvailableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LowConfidenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    return GuestRecommendationResponse(
        ranked_guests=[
            RankedGuest(
                guest=GuestProfileRead.model_validate(entry["guest"]),
                match_score=entry["match_score"],
                justification=entry["justification"],
            )
            for entry in ranked
        ],
        confidence=confidence,
    )


@router.post("", response_model=GuestProfileRead, status_code=status.HTTP_201_CREATED)
async def create_guest_profile(
    payload: GuestProfileCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write_profile),
) -> GuestProfileRead:
    guest = await profile_service.create_guest_profile(db, payload)
    result = GuestProfileRead.model_validate(guest)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="guest_profile.created",
        entity_type="GuestProfile",
        entity_id=guest.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[GuestProfileRead])
async def list_guest_profiles_endpoint(
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read_profile),
) -> list[GuestProfileRead]:
    guests = await profile_service.list_guest_profiles(db)
    return [GuestProfileRead.model_validate(g) for g in guests]


@router.get("/{guest_id}", response_model=GuestProfileRead)
async def get_guest_profile_endpoint(
    guest_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read_profile),
) -> GuestProfileRead:
    guest = await profile_service.get_guest_profile(db, guest_id)
    if guest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")
    return GuestProfileRead.model_validate(guest)


@router.patch("/{guest_id}", response_model=GuestProfileRead)
async def update_guest_profile_endpoint(
    guest_id: UUID,
    payload: GuestProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write_profile),
) -> GuestProfileRead:
    guest = await profile_service.get_guest_profile(db, guest_id)
    if guest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")
    before = GuestProfileRead.model_validate(guest).model_dump(mode="json")

    updated = await profile_service.update_guest_profile(db, guest, payload)
    result = GuestProfileRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="guest_profile.updated",
        entity_type="GuestProfile",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{guest_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_guest_profile_endpoint(
    guest_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write_profile),
) -> None:
    guest = await profile_service.get_guest_profile(db, guest_id)
    if guest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")
    before = GuestProfileRead.model_validate(guest).model_dump(mode="json")

    await profile_service.delete_guest_profile(db, guest)

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="guest_profile.deleted",
        entity_type="GuestProfile",
        entity_id=guest_id,
        before=before,
    )
