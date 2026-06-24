from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.guest_profile import GuestProfileRead
from app.schemas.guest_recommendation import (
    GuestRecommendationRequest,
    GuestRecommendationResponse,
    RankedGuest,
)
from app.services.ai_confidence import LowConfidenceError
from app.services.guest_recommendation import NoGuestsAvailableError, recommend_guests

router = APIRouter(prefix="/guests", tags=["guests"])

# M05 (show brief builder) is content_lead-owned per CLAUDE.md's role table.
_can_manage = require_roles("content_lead")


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
