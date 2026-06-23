from datetime import date, datetime

import pytest

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services.daily_report import IST, compute_top_topics, upsert_daily_report

_REPORT_DATE = date(2026, 2, 10)


async def _make_source(db_session) -> IntelligenceSource:
    source = IntelligenceSource(
        name="Daily Report Test Source",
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


async def _make_tagged_item(
    db_session,
    source: IntelligenceSource,
    *,
    external_id: str,
    topic: str,
    published_at: datetime,
) -> ContentItem:
    item = ContentItem(
        source_id=source.id,
        external_id=external_id,
        body=f"content about {topic}",
        published_at=published_at,
        ingested_at=published_at,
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
    await db_session.flush()
    return item


@pytest.mark.asyncio
async def test_compute_top_topics_ranks_by_frequency_within_ist_day(db_session) -> None:
    source = await _make_source(db_session)
    in_day = datetime(_REPORT_DATE.year, _REPORT_DATE.month, _REPORT_DATE.day, 10, tzinfo=IST)

    # "Energy" appears 3x, "Sports" 1x — both inside the target IST day.
    for i in range(3):
        await _make_tagged_item(
            db_session, source, external_id=f"energy-{i}", topic="Energy", published_at=in_day
        )
    await _make_tagged_item(
        db_session, source, external_id="sports-1", topic="Sports", published_at=in_day
    )

    # Outside the target day entirely — must not be counted.
    other_day = datetime(
        _REPORT_DATE.year, _REPORT_DATE.month, _REPORT_DATE.day + 1, 10, tzinfo=IST
    )
    await _make_tagged_item(
        db_session, source, external_id="other-day", topic="Energy", published_at=other_day
    )
    await db_session.commit()

    top_topics = await compute_top_topics(db_session, _REPORT_DATE, n=10, source_id=source.id)

    assert top_topics[0] == {"topic": "Energy", "count": 3}
    assert top_topics[1] == {"topic": "Sports", "count": 1}
    assert len(top_topics) == 2


@pytest.mark.asyncio
async def test_compute_top_topics_respects_limit(db_session) -> None:
    source = await _make_source(db_session)
    in_day = datetime(_REPORT_DATE.year, _REPORT_DATE.month, _REPORT_DATE.day, 12, tzinfo=IST)

    for topic in ["A", "B", "C"]:
        await _make_tagged_item(
            db_session, source, external_id=f"limit-{topic}", topic=topic, published_at=in_day
        )
    await db_session.commit()

    top_topics = await compute_top_topics(db_session, _REPORT_DATE, n=2)
    assert len(top_topics) == 2


@pytest.mark.asyncio
async def test_upsert_daily_report_replaces_instead_of_duplicating(db_session) -> None:
    first = await upsert_daily_report(
        db_session, _REPORT_DATE, [{"topic": "Energy", "count": 3}]
    )
    await db_session.commit()

    second = await upsert_daily_report(
        db_session, _REPORT_DATE, [{"topic": "Sports", "count": 5}]
    )
    await db_session.commit()

    assert first.id == second.id
    assert second.top_topics == [{"topic": "Sports", "count": 5}]
