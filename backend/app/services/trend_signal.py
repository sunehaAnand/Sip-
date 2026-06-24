from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.f6_ai import ai_call
from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.trend_score import TrendScore
from app.services.ai_confidence import require_confidence
from app.services.trend_scoring import compute_composite_score, get_trend_score

PROMPT_ID = "sip.trend_signal_v1"


def _clamp_0_100(value: int) -> int:
    return max(0, min(100, value))


async def enhance_trend_score(
    db: AsyncSession,
    content_item: ContentItem,
    tag: ContentTag,
    *,
    correlation_id: str | None = None,
) -> TrendScore:
    """AI-enhance an existing TrendScore (POL-SIP-019).

    Requires POL-SIP-017's deterministic scoring engine to have already run
    for this item — this only adds the judgment-based dimensions on top.
    """
    score = await get_trend_score(db, content_item.id)
    if score is None:
        raise ValueError(
            f"ContentItem {content_item.id} has no TrendScore yet — "
            "run the deterministic scoring engine before AI enhancement"
        )

    output = await ai_call(
        prompt_id=PROMPT_ID,
        inputs={
            "content_body": content_item.body,
            "topic": tag.topic,
            "category": tag.category,
            "search_volume_score": score.search_volume_score,
            "x_engagement_score": score.x_engagement_score,
            "news_frequency_score": score.news_frequency_score,
            "public_impact_score": score.public_impact_score,
            "national_importance_score": score.national_importance_score,
        },
        correlation_id=correlation_id,
    )

    # Reject before mutating anything — a low-confidence signal must not
    # leave the score partially AI-enhanced with values we don't trust.
    require_confidence(output["confidence"], context=PROMPT_ID)

    deterministic_composite = compute_composite_score(
        search_volume=score.search_volume_score,
        x_engagement=score.x_engagement_score,
        news_frequency=score.news_frequency_score,
        public_impact=score.public_impact_score,
        national_importance=score.national_importance_score,
    )

    score.educational_value_score = output["educational_value_score"]
    score.longevity_type = output["longevity_type"]
    score.contextual_boost = output["contextual_boost"]
    score.is_breaking_news = output["is_breaking_news"]
    score.confidence = output["confidence"]
    score.composite_score = _clamp_0_100(deterministic_composite + output["contextual_boost"])

    await db.flush()
    await db.refresh(score)
    return score
