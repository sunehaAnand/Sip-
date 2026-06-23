import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.trend_scoring import (
    compute_composite_score,
    compute_engagement_score,
    compute_political_relevance,
    score_content_item,
)

_NOW = datetime(2026, 4, 1, 12, tzinfo=UTC)


async def _make_source(db_session) -> IntelligenceSource:
    source = IntelligenceSource(
        name="Trend Test Source",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()
    return source


async def _make_item(
    db_session,
    source: IntelligenceSource,
    *,
    external_id: str,
    published_at: datetime,
    engagement_count: int = 0,
) -> ContentItem:
    item = ContentItem(
        source_id=source.id,
        external_id=external_id,
        body=f"content {external_id}",
        published_at=published_at,
        ingested_at=published_at,
        engagement_count=engagement_count,
    )
    db_session.add(item)
    await db_session.flush()
    return item


async def _tag_item(db_session, item: ContentItem, *, topic: str, category: str) -> None:
    tag = ContentTag(
        item_id=item.id,
        topic=topic,
        category=category,
        keywords=["a", "b", "c", "d", "e"],
        sentiment="neutral",
        target_audience="general",
        complexity="intermediate",
        evergreen_score=5,
        show_suitability_score=50,
    )
    db_session.add(tag)
    await db_session.flush()


def test_compute_engagement_score_scales_linearly() -> None:
    assert compute_engagement_score(0) == 0
    assert compute_engagement_score(500) == 50
    assert compute_engagement_score(10_000) == 100  # clamped


@pytest.mark.parametrize(
    ("topic", "category", "expected"),
    [
        ("Election Reform", "Politics", (80, 80)),
        ("Local Cricket Match", "Sports", (20, 20)),
    ],
)
def test_compute_political_relevance_matches_keywords(topic, category, expected) -> None:
    assert compute_political_relevance(topic, category) == expected


def test_compute_composite_score_weights_dimensions() -> None:
    composite = compute_composite_score(
        search_volume=100, x_engagement=100, news_frequency=100,
        public_impact=100, national_importance=100,
    )
    assert composite == 100

    composite_zero = compute_composite_score(
        search_volume=0, x_engagement=0, news_frequency=0,
        public_impact=0, national_importance=0,
    )
    assert composite_zero == 0


@pytest.mark.asyncio
async def test_score_content_item_raises_without_tag(db_session) -> None:
    source = await _make_source(db_session)
    item = await _make_item(db_session, source, external_id="untagged", published_at=_NOW)

    with pytest.raises(ValueError, match="no ContentTag"):
        await score_content_item(db_session, item, now=_NOW)


@pytest.mark.asyncio
async def test_score_content_item_velocity_reflects_mention_growth(db_session) -> None:
    source = await _make_source(db_session)
    # Unique per run: velocity counts by exact topic string match, so a fixed
    # topic would accumulate stale rows from earlier runs at the same _NOW.
    topic = f"Budget Policy {uuid.uuid4()}"

    # Prior 6h window: 1 mention. Recent 6h window: 3 mentions -> net growth.
    prior_item = await _make_item(
        db_session, source, external_id="prior-1", published_at=_NOW - timedelta(hours=9)
    )
    await _tag_item(db_session, prior_item, topic=topic, category="Politics")

    target_item = await _make_item(
        db_session, source, external_id="target", published_at=_NOW - timedelta(hours=1)
    )
    await _tag_item(db_session, target_item, topic=topic, category="Politics")

    for i in range(2):
        extra = await _make_item(
            db_session, source, external_id=f"recent-{i}", published_at=_NOW - timedelta(hours=2)
        )
        await _tag_item(db_session, extra, topic=topic, category="Politics")

    await db_session.commit()

    score = await score_content_item(db_session, target_item, now=_NOW)
    await db_session.commit()

    # recent=3 (target + 2 extra), prior=1 -> net +2 -> 50 + 2*10 = 70
    assert score.search_volume_score == 70
    assert score.public_impact_score == 80
    assert score.national_importance_score == 80


@pytest.mark.asyncio
async def test_score_content_item_is_idempotent_upsert(db_session) -> None:
    source = await _make_source(db_session)
    item = await _make_item(
        db_session, source, external_id="upsert-test", published_at=_NOW, engagement_count=100
    )
    await _tag_item(db_session, item, topic=f"Cricket World Cup {uuid.uuid4()}", category="Sports")
    await db_session.commit()

    first = await score_content_item(db_session, item, now=_NOW)
    await db_session.commit()
    second = await score_content_item(db_session, item, now=_NOW)
    await db_session.commit()

    assert first.id == second.id
    assert second.x_engagement_score == 10
    assert second.public_impact_score == 20
