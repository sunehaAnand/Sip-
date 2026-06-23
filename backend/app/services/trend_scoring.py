from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.trend_score import TrendScore
from app.services.content_tag import get_content_tag

# Velocity compares mention-rate in the most recent window against the one
# right before it — net growth nudges the score up, net decline pulls it down.
_VELOCITY_WINDOW = timedelta(hours=6)
_NEWS_FREQUENCY_WINDOW = timedelta(days=7)
_ENGAGEMENT_SCALE_DIVISOR = 10  # 1000 combined likes/retweets/replies -> 100

# Deterministic proxy for "political relevance" — no AI judgment available
# yet (that's POL-SIP-019's job); a category/topic keyword match is the best
# signal this ticket can produce on its own.
_POLITICAL_KEYWORDS = {
    "politics",
    "policy",
    "government",
    "election",
    "elections",
    "parliament",
    "minister",
    "legislation",
    "diplomacy",
    "foreign affairs",
    "geopolitics",
    "lawmaker",
    "senate",
    "congress",
}
_POLITICAL_SCORE = 80
_NON_POLITICAL_SCORE = 20


def _clamp(value: float, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, round(value)))


async def get_trend_score(db: AsyncSession, item_id: UUID) -> TrendScore | None:
    return await db.scalar(select(TrendScore).where(TrendScore.item_id == item_id))


async def _count_items_with_topic(
    db: AsyncSession, topic: str, start: datetime, end: datetime
) -> int:
    stmt = (
        select(func.count())
        .select_from(ContentItem)
        .join(ContentTag, ContentTag.item_id == ContentItem.id)
        .where(
            ContentTag.topic == topic,
            ContentItem.published_at >= start,
            ContentItem.published_at < end,
        )
    )
    return await db.scalar(stmt) or 0


async def compute_velocity_score(db: AsyncSession, topic: str, *, now: datetime) -> int:
    """Net change in mention rate between the last window and the one before it."""
    recent = await _count_items_with_topic(db, topic, now - _VELOCITY_WINDOW, now)
    prior = await _count_items_with_topic(
        db, topic, now - 2 * _VELOCITY_WINDOW, now - _VELOCITY_WINDOW
    )
    return _clamp(50 + (recent - prior) * 10)


def compute_engagement_score(engagement_count: int) -> int:
    return _clamp(engagement_count / _ENGAGEMENT_SCALE_DIVISOR)


async def compute_news_frequency_score(db: AsyncSession, topic: str, *, now: datetime) -> int:
    count = await _count_items_with_topic(db, topic, now - _NEWS_FREQUENCY_WINDOW, now)
    return _clamp(count * 5)


def compute_political_relevance(topic: str, category: str) -> tuple[int, int]:
    """Returns (public_impact_score, national_importance_score)."""
    haystack = f"{topic} {category}".lower()
    is_political = any(keyword in haystack for keyword in _POLITICAL_KEYWORDS)
    score = _POLITICAL_SCORE if is_political else _NON_POLITICAL_SCORE
    return score, score


def compute_composite_score(
    *,
    search_volume: int,
    x_engagement: int,
    news_frequency: int,
    public_impact: int,
    national_importance: int,
) -> int:
    relevance_avg = (public_impact + national_importance) / 2
    composite = (
        0.30 * search_volume + 0.25 * x_engagement + 0.25 * news_frequency + 0.20 * relevance_avg
    )
    return _clamp(composite)


async def score_content_item(
    db: AsyncSession, content_item: ContentItem, *, now: datetime | None = None
) -> TrendScore:
    """Compute and upsert the deterministic portion of a ContentItem's TrendScore.

    Requires the item to already have a ContentTag (trend scoring ranks by
    topic, so it can only run after M02 classification has assigned one).
    `now` defaults to the real current time; overridable for tests.
    """
    tag = await get_content_tag(db, content_item.id)
    if tag is None:
        raise ValueError(
            f"ContentItem {content_item.id} has no ContentTag yet — "
            "classify/tag it before trend scoring"
        )

    now = now or datetime.now(UTC)
    search_volume = await compute_velocity_score(db, tag.topic, now=now)
    engagement = compute_engagement_score(content_item.engagement_count)
    news_frequency = await compute_news_frequency_score(db, tag.topic, now=now)
    public_impact, national_importance = compute_political_relevance(tag.topic, tag.category)
    composite = compute_composite_score(
        search_volume=search_volume,
        x_engagement=engagement,
        news_frequency=news_frequency,
        public_impact=public_impact,
        national_importance=national_importance,
    )

    score = await get_trend_score(db, content_item.id)
    if score is None:
        score = TrendScore(item_id=content_item.id)
        db.add(score)

    score.search_volume_score = search_volume
    score.x_engagement_score = engagement
    score.news_frequency_score = news_frequency
    score.public_impact_score = public_impact
    score.national_importance_score = national_importance
    score.composite_score = composite
    score.scored_at = now

    await db.flush()
    await db.refresh(score)
    return score
