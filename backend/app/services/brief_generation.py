from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.f6_ai import ai_call
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.show_format import ShowFormat
from app.services.ai_confidence import require_confidence
from app.services.trend_scoring import get_trend_score

PROMPT_ID = "sip.brief_generate_v1"


async def generate_show_brief_draft(
    db: AsyncSession,
    content_item: ContentItem,
    tag: ContentTag,
    show_format: ShowFormat,
    *,
    angle: str,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Draft ShowBrief content from a ContentItem/format/angle (POL-SIP-026).

    Returns the raw F6 output (title, the 5-question fields, audience_profile,
    segments, confidence) for the caller to review and optionally persist via
    POL-SIP-025's create endpoint — this never writes a ShowBrief itself.

    Requires the item to already have a TrendScore (POL-SIP-017) — the model
    is given the current composite score as context.
    """
    trend_score = await get_trend_score(db, content_item.id)
    if trend_score is None:
        raise ValueError(
            f"ContentItem {content_item.id} has no TrendScore yet — "
            "run trend scoring before drafting a brief"
        )

    output = await ai_call(
        prompt_id=PROMPT_ID,
        inputs={
            "topic": tag.topic,
            "category": tag.category,
            "content_body": content_item.body,
            "trend_composite_score": trend_score.composite_score,
            "format": {
                "name": show_format.name,
                "format_type": show_format.format_type,
                "purpose": show_format.purpose,
                "best_for": show_format.best_for,
                "ideal_duration_min": show_format.ideal_duration_min,
                "ideal_duration_max": show_format.ideal_duration_max,
            },
            "angle": angle,
        },
        correlation_id=correlation_id,
    )

    require_confidence(output["confidence"], context=PROMPT_ID)

    return output
