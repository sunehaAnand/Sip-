from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource
from app.models.trend_score import TrendScore
from app.models.trend_score_history import TrendScoreHistory

DECAY_WINDOW_HOURS = 48
DEFAULT_TOP_N = 20


@dataclass
class TopicRanking:
    topic: str
    decayed_score: int
    item_count: int
    # Aggregated across every TrendScore row grouped under this topic — not
    # a new signal, just averages/any-of over what get_top_topics already
    # fetches per item.
    avg_velocity: int = 0
    avg_engagement: int = 0
    avg_political_relevance: int = 0
    any_breaking: bool = False
    any_ai_boosted: bool = False
    dominant_category: str = ""
    item_ids: list[UUID] = field(default_factory=list)
    # How many of this topic's items came from each IntelligenceSource type
    # (e.g. {"rss": 3, "news_api": 1}) — lets the UI show which platforms
    # actually fed a trending topic instead of implying a single origin.
    source_type_counts: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict[str, object]:
        return {
            "topic": self.topic,
            "decayed_score": self.decayed_score,
            "item_count": self.item_count,
            "avg_velocity": self.avg_velocity,
            "avg_engagement": self.avg_engagement,
            "avg_political_relevance": self.avg_political_relevance,
            "any_breaking": self.any_breaking,
            "any_ai_boosted": self.any_ai_boosted,
            "dominant_category": self.dominant_category,
            "item_ids": [str(item_id) for item_id in self.item_ids],
            "source_type_counts": self.source_type_counts,
        }


def compute_decay_factor(scored_at: datetime, now: datetime) -> float:
    """Linear decay to zero over the 48h window."""
    hours_elapsed = (now - scored_at).total_seconds() / 3600
    return max(0.0, 1.0 - hours_elapsed / DECAY_WINDOW_HOURS)


def compute_decayed_score(trend_score: TrendScore, now: datetime) -> int:
    factor = compute_decay_factor(trend_score.scored_at, now)
    return round(trend_score.composite_score * factor)


async def archive_stale_scores(db: AsyncSession, now: datetime) -> int:
    """Mark scores whose 48h decay window has fully elapsed as archived.

    Run before ranking so a snapshot never surfaces a fully-decayed score.
    """
    cutoff = now - timedelta(hours=DECAY_WINDOW_HOURS)
    stmt = (
        update(TrendScore)
        .where(TrendScore.scored_at < cutoff, TrendScore.archived.is_(False))
        .values(archived=True)
    )
    result = await db.execute(stmt)
    return result.rowcount  # type: ignore[attr-defined]


async def get_top_topics(
    db: AsyncSession, now: datetime, *, n: int = DEFAULT_TOP_N
) -> list[dict[str, object]]:
    """Rank active (non-archived) trend scores by decayed score, grouped by topic."""
    stmt = (
        select(TrendScore, ContentTag.topic, ContentTag.category, IntelligenceSource.type)
        .join(ContentTag, ContentTag.item_id == TrendScore.item_id)
        .join(ContentItem, ContentItem.id == TrendScore.item_id)
        .join(IntelligenceSource, IntelligenceSource.id == ContentItem.source_id)
        .where(TrendScore.archived.is_(False))
    )
    result = await db.execute(stmt)

    by_topic: dict[str, TopicRanking] = {}
    velocity_sums: dict[str, int] = {}
    engagement_sums: dict[str, int] = {}
    relevance_sums: dict[str, int] = {}
    category_counts: dict[str, Counter] = {}
    source_type_counts: dict[str, Counter] = {}
    for trend_score, topic, category, source_type in result.all():
        decayed = compute_decayed_score(trend_score, now)
        ranking = by_topic.setdefault(
            topic, TopicRanking(topic=topic, decayed_score=0, item_count=0)
        )
        ranking.decayed_score = max(ranking.decayed_score, decayed)
        ranking.item_count += 1
        ranking.any_breaking = ranking.any_breaking or bool(trend_score.is_breaking_news)
        ranking.any_ai_boosted = ranking.any_ai_boosted or trend_score.contextual_boost is not None
        ranking.item_ids.append(trend_score.item_id)
        velocity_sums[topic] = velocity_sums.get(topic, 0) + trend_score.search_volume_score
        engagement_sums[topic] = engagement_sums.get(topic, 0) + trend_score.x_engagement_score
        relevance_sums[topic] = relevance_sums.get(topic, 0) + round(
            (trend_score.public_impact_score + trend_score.national_importance_score) / 2
        )
        category_counts.setdefault(topic, Counter())[category] += 1
        source_type_counts.setdefault(topic, Counter())[source_type.value] += 1

    for topic, ranking in by_topic.items():
        ranking.avg_velocity = round(velocity_sums[topic] / ranking.item_count)
        ranking.avg_engagement = round(engagement_sums[topic] / ranking.item_count)
        ranking.avg_political_relevance = round(relevance_sums[topic] / ranking.item_count)
        ranking.dominant_category = category_counts[topic].most_common(1)[0][0]
        ranking.source_type_counts = dict(source_type_counts[topic])

    ranked = sorted(by_topic.values(), key=lambda r: r.decayed_score, reverse=True)
    return [r.as_dict() for r in ranked[:n]]


async def upsert_trend_score_history(
    db: AsyncSession, snapshot_date: date, top_topics: list[dict[str, object]]
) -> TrendScoreHistory:
    snapshot = await db.scalar(
        select(TrendScoreHistory).where(TrendScoreHistory.snapshot_date == snapshot_date)
    )
    if snapshot is None:
        snapshot = TrendScoreHistory(snapshot_date=snapshot_date)
        db.add(snapshot)

    snapshot.top_topics = top_topics
    snapshot.generated_at = datetime.now(UTC)

    await db.flush()
    await db.refresh(snapshot)
    return snapshot


async def generate_daily_trend_dashboard(
    db: AsyncSession,
    snapshot_date: date,
    *,
    now: datetime | None = None,
    n: int = DEFAULT_TOP_N,
) -> TrendScoreHistory:
    now = now or datetime.now(UTC)
    await archive_stale_scores(db, now)
    top_topics = await get_top_topics(db, now, n=n)
    return await upsert_trend_score_history(db, snapshot_date, top_topics)
