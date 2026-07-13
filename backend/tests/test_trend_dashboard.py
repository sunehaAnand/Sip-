import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.trend_score import TrendScore
from app.services.trend_dashboard import (
    archive_stale_scores,
    compute_decay_factor,
    generate_daily_trend_dashboard,
    get_top_topics,
)

_NOW = datetime(2026, 5, 1, 12, tzinfo=UTC)


async def _make_source(
    db_session, *, source_type: SourceType = SourceType.RSS
) -> IntelligenceSource:
    source = IntelligenceSource(
        name="Trend Dashboard Test Source",
        type=source_type,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()
    return source


async def _make_scored_item(
    db_session,
    source: IntelligenceSource,
    *,
    topic: str,
    composite_score: int,
    scored_at: datetime,
    archived: bool = False,
) -> TrendScore:
    item = ContentItem(
        source_id=source.id,
        external_id=f"item-{uuid.uuid4()}",
        body="content",
        published_at=scored_at,
        ingested_at=scored_at,
    )
    db_session.add(item)
    await db_session.flush()

    tag = ContentTag(
        item_id=item.id,
        topic=topic,
        category="General",
        keywords=["a", "b", "c", "d", "e"],
        sentiment="neutral",
        target_audience="general",
        complexity="intermediate",
        evergreen_score=5,
        show_suitability_score=50,
    )
    db_session.add(tag)

    score = TrendScore(
        item_id=item.id,
        search_volume_score=50,
        x_engagement_score=50,
        news_frequency_score=50,
        public_impact_score=50,
        national_importance_score=50,
        composite_score=composite_score,
        scored_at=scored_at,
        archived=archived,
    )
    db_session.add(score)
    await db_session.flush()
    return score


def test_decay_factor_at_key_points() -> None:
    assert compute_decay_factor(_NOW, _NOW) == 1.0
    assert compute_decay_factor(_NOW - timedelta(hours=24), _NOW) == pytest.approx(0.5)
    assert compute_decay_factor(_NOW - timedelta(hours=48), _NOW) == pytest.approx(0.0)
    assert compute_decay_factor(_NOW - timedelta(hours=72), _NOW) == 0.0  # clamped, not negative


@pytest.mark.asyncio
async def test_get_top_topics_ranks_by_decayed_score_and_groups_by_topic(db_session) -> None:
    source = await _make_source(db_session)
    topic_a = f"Topic A {uuid.uuid4()}"
    topic_b = f"Topic B {uuid.uuid4()}"

    # topic_a: two items, both fresh (no decay) -> max composite 90
    await _make_scored_item(db_session, source, topic=topic_a, composite_score=90, scored_at=_NOW)
    await _make_scored_item(db_session, source, topic=topic_a, composite_score=40, scored_at=_NOW)
    # topic_b: one item, 24h old -> decays to half of 100 = 50
    await _make_scored_item(
        db_session, source, topic=topic_b, composite_score=100, scored_at=_NOW - timedelta(hours=24)
    )
    await db_session.commit()

    top_topics = await get_top_topics(db_session, _NOW, n=20)
    by_topic = {entry["topic"]: entry for entry in top_topics}

    assert by_topic[topic_a]["decayed_score"] == 90
    assert by_topic[topic_a]["item_count"] == 2
    assert by_topic[topic_b]["decayed_score"] == 50
    assert by_topic[topic_b]["item_count"] == 1
    # topic_a (90) ranks above topic_b (50)
    assert [t["topic"] for t in top_topics].index(topic_a) < [
        t["topic"] for t in top_topics
    ].index(topic_b)


@pytest.mark.asyncio
async def test_get_top_topics_reports_source_type_breakdown(db_session) -> None:
    rss_source = await _make_source(db_session, source_type=SourceType.RSS)
    news_source = await _make_source(db_session, source_type=SourceType.NEWS_API)
    topic = f"Mixed Topic {uuid.uuid4()}"

    await _make_scored_item(db_session, rss_source, topic=topic, composite_score=80, scored_at=_NOW)
    await _make_scored_item(db_session, rss_source, topic=topic, composite_score=70, scored_at=_NOW)
    await _make_scored_item(
        db_session, news_source, topic=topic, composite_score=60, scored_at=_NOW
    )
    await db_session.commit()

    top_topics = await get_top_topics(db_session, _NOW, n=20)
    by_topic = {entry["topic"]: entry for entry in top_topics}

    assert by_topic[topic]["source_type_counts"] == {"rss": 2, "news_api": 1}


@pytest.mark.asyncio
async def test_get_top_topics_excludes_archived_scores(db_session) -> None:
    source = await _make_source(db_session)
    topic = f"Archived Topic {uuid.uuid4()}"
    await _make_scored_item(
        db_session, source, topic=topic, composite_score=100, scored_at=_NOW, archived=True
    )
    await db_session.commit()

    top_topics = await get_top_topics(db_session, _NOW, n=20)
    assert topic not in {t["topic"] for t in top_topics}


@pytest.mark.asyncio
async def test_archive_stale_scores_marks_scores_past_48h(db_session) -> None:
    source = await _make_source(db_session)
    stale = await _make_scored_item(
        db_session, source, topic=f"Stale {uuid.uuid4()}",
        composite_score=80, scored_at=_NOW - timedelta(hours=49),
    )
    fresh = await _make_scored_item(
        db_session, source, topic=f"Fresh {uuid.uuid4()}",
        composite_score=80, scored_at=_NOW - timedelta(hours=10),
    )
    await db_session.commit()

    archived_count = await archive_stale_scores(db_session, _NOW)
    await db_session.commit()

    assert archived_count >= 1
    await db_session.refresh(stale)
    await db_session.refresh(fresh)
    assert stale.archived is True
    assert fresh.archived is False


@pytest.mark.asyncio
async def test_generate_daily_trend_dashboard_creates_and_upserts_snapshot(db_session) -> None:
    source = await _make_source(db_session)
    topic = f"Snapshot Topic {uuid.uuid4()}"
    await _make_scored_item(db_session, source, topic=topic, composite_score=77, scored_at=_NOW)
    await db_session.commit()

    snapshot_date = _NOW.date()
    first = await generate_daily_trend_dashboard(db_session, snapshot_date, now=_NOW)
    await db_session.commit()

    assert any(t["topic"] == topic for t in first.top_topics)

    second = await generate_daily_trend_dashboard(db_session, snapshot_date, now=_NOW)
    await db_session.commit()

    assert first.id == second.id
