from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_tag import ContentTag
from app.models.trend_score import TrendScore
from app.models.trend_score_history import TrendScoreHistory

DECAY_WINDOW_HOURS = 48
DEFAULT_TOP_N = 20


@dataclass
class TopicRanking:
    topic: str
    decayed_score: int
    item_count: int

    def as_dict(self) -> dict[str, object]:
        return {
            "topic": self.topic,
            "decayed_score": self.decayed_score,
            "item_count": self.item_count,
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
        select(TrendScore, ContentTag.topic)
        .join(ContentTag, ContentTag.item_id == TrendScore.item_id)
        .where(TrendScore.archived.is_(False))
    )
    result = await db.execute(stmt)

    by_topic: dict[str, TopicRanking] = {}
    for trend_score, topic in result.all():
        decayed = compute_decayed_score(trend_score, now)
        ranking = by_topic.setdefault(
            topic, TopicRanking(topic=topic, decayed_score=0, item_count=0)
        )
        ranking.decayed_score = max(ranking.decayed_score, decayed)
        ranking.item_count += 1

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
