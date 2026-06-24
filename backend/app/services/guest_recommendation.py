from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.f6_ai import AIResponseValidationError, ai_call
from app.services.ai_confidence import require_confidence
from app.services.guest_profile import list_guest_profiles

PROMPT_ID = "sip.guest_recommend_v1"


class NoGuestsAvailableError(Exception):
    pass


async def recommend_guests(
    db: AsyncSession,
    *,
    topic: str,
    episode_number: int,
    angle: str,
    past_guest_ids: list[UUID] | None = None,
    correlation_id: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Rank candidate guests for a show (POL-SIP-027).

    Returns (ranked entries [{guest, match_score, justification}], confidence).
    The model must rank from the real guest roster — it never invents an id
    (enforced below, not just by prompt instruction).
    """
    candidates = await list_guest_profiles(db)
    if not candidates:
        raise NoGuestsAvailableError("No guest profiles to recommend from")

    available_guests = [
        {
            "id": str(g.id),
            "name": g.name,
            "title": g.title,
            "domain_expertise": g.domain_expertise,
            "on_camera_comfort": g.on_camera_comfort.value,
            "language_preference": g.language_preference,
            "previous_appearances": g.previous_appearances,
        }
        for g in candidates
    ]

    output = await ai_call(
        prompt_id=PROMPT_ID,
        inputs={
            "topic": topic,
            "episode_number": episode_number,
            "angle": angle,
            "past_guest_ids": [str(gid) for gid in (past_guest_ids or [])],
            "available_guests": available_guests,
        },
        correlation_id=correlation_id,
    )

    require_confidence(output["confidence"], context=PROMPT_ID)

    by_id = {str(g.id): g for g in candidates}
    ranked: list[dict[str, Any]] = []
    for entry in output["ranked_guests"]:
        guest = by_id.get(entry["guest_id"])
        if guest is None:
            raise AIResponseValidationError(
                f"{PROMPT_ID} ranked guest id {entry['guest_id']!r} is not "
                "among the available guests offered"
            )
        ranked.append(
            {
                "guest": guest,
                "match_score": entry["match_score"],
                "justification": entry["justification"],
            }
        )

    return ranked, output["confidence"]
