from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.f6_ai import AIResponseValidationError, ai_call
from app.models.show_format import ShowFormat
from app.services import show_format as show_format_service
from app.services.ai_confidence import require_confidence

PROMPT_ID = "sip.format_select_v1"


class NoActiveFormatsError(Exception):
    pass


async def suggest_format(
    db: AsyncSession,
    *,
    topic: str,
    category: str,
    target_audience: str,
    correlation_id: str | None = None,
) -> tuple[ShowFormat, str, int]:
    """Recommend the best active ShowFormat for a topic/category/audience.

    Returns (recommended_format, justification, confidence). The model must
    pick from the active library — it never invents a format that doesn't
    exist (enforced below, not just by prompt instruction).
    """
    active_formats = await show_format_service.list_show_formats(db, active_only=True)
    if not active_formats:
        raise NoActiveFormatsError("No active show formats to recommend from")

    available_formats = [
        {
            "id": str(f.id),
            "name": f.name,
            "format_type": f.format_type,
            "purpose": f.purpose,
            "best_for": f.best_for,
            "ideal_duration_min": f.ideal_duration_min,
            "ideal_duration_max": f.ideal_duration_max,
        }
        for f in active_formats
    ]

    output = await ai_call(
        prompt_id=PROMPT_ID,
        inputs={
            "topic": topic,
            "category": category,
            "target_audience": target_audience,
            "available_formats": available_formats,
        },
        correlation_id=correlation_id,
    )

    require_confidence(output["confidence"], context=PROMPT_ID)

    by_id = {str(f.id): f for f in active_formats}
    recommended = by_id.get(output["recommended_format_id"])
    if recommended is None:
        raise AIResponseValidationError(
            f"{PROMPT_ID} recommended format id "
            f"{output['recommended_format_id']!r} is not among the active formats offered"
        )

    return recommended, output["justification"], output["confidence"]
