import random
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.weekly_analytics import (
    compute_top_shows,
    compute_top_topics,
    compute_underperformers,
    generate_weekly_report,
    get_weekly_report,
)

IST = ZoneInfo("Asia/Kolkata")


def _unique_monday() -> date:
    # This is a real, not-rolled-back Postgres DB shared across test runs —
    # a fixed week_start would let one test's shows leak into another's
    # aggregation (the same class of issue as the pre-existing
    # test_trend_dashboard.py flake). Each test gets its own week instead.
    base = date(2030, 1, 7)  # a Monday
    return base + timedelta(weeks=random.randint(0, 200_000))


async def _make_show_brief(db_session, *, topic: str) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Weekly Analytics Test Source {uuid4()}",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id=f"weekly-analytics-item-{uuid4()}",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel {uuid4()}",
        purpose="Multi-guest debate",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(fmt)
    await db_session.flush()

    brief = ShowBrief(
        content_item_id=item.id,
        format_id=fmt.id,
        title=f"Show about {topic} {uuid4()}",
        topic=topic,
        angle="x",
        why_selected="x",
        why_now="x",
        why_important="x",
        what_impact="x",
        what_awareness="x",
        audience_profile="x",
        episode_number=1,
        status=ShowBriefStatus.APPROVED,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.commit()
    return brief


async def _make_published_show(
    db_session, *, topic: str, reach: int, published_at: datetime
) -> ShowBrief:
    brief = await _make_show_brief(db_session, topic=topic)
    target = PublishTarget(
        name=f"Target {uuid4()}",
        platform=Platform.YOUTUBE,
        account_identifier=f"acct-{uuid4()}",
        credential_vault_ref="secretsmanager:sip/x",
        active=True,
    )
    db_session.add(target)
    await db_session.flush()

    job = PublishJob(
        show_brief_id=brief.id,
        publish_target_id=target.id,
        version_file_ref="s3://sip-files/masters/ep-master.mp4",
        justification="x",
        status=PublishJobStatus.PUBLISHED,
        published_at=published_at,
        external_ref="yt-1",
    )
    db_session.add(job)
    await db_session.flush()

    # Two snapshots, older with a lower reach — only the latest should count.
    db_session.add(
        AnalyticsSnapshot(
            publish_job_id=job.id,
            reach=reach // 2,
            watch_time_pct=0,
            retention_rate=0,
            shares=0,
            comments=0,
            ctr=0,
            new_followers=0,
            captured_at=published_at + timedelta(hours=1),
        )
    )
    db_session.add(
        AnalyticsSnapshot(
            publish_job_id=job.id,
            reach=reach,
            watch_time_pct=0,
            retention_rate=0,
            shares=0,
            comments=0,
            ctr=0,
            new_followers=0,
            captured_at=published_at + timedelta(days=2),
        )
    )
    await db_session.commit()
    return brief


def _within_week(week_start: date, offset_hours: int = 0) -> datetime:
    return datetime.combine(week_start, time.min, tzinfo=IST) + timedelta(hours=offset_hours)


@pytest.mark.asyncio
async def test_top_shows_ranks_by_latest_reach_descending(db_session) -> None:
    week_start = _unique_monday()
    high = await _make_published_show(
        db_session, topic="Tax Reform", reach=1000, published_at=_within_week(week_start, 10)
    )
    low = await _make_published_show(
        db_session, topic="Local Elections", reach=200, published_at=_within_week(week_start, 20)
    )

    top_shows = await compute_top_shows(db_session, week_start)
    by_id = {s["show_brief_id"]: s for s in top_shows}

    assert by_id[str(high.id)]["total_reach"] == 1000
    assert by_id[str(low.id)]["total_reach"] == 200
    ids_in_order = [s["show_brief_id"] for s in top_shows]
    assert ids_in_order.index(str(high.id)) < ids_in_order.index(str(low.id))


@pytest.mark.asyncio
async def test_shows_outside_the_week_are_excluded(db_session) -> None:
    week_start = _unique_monday()
    in_week = await _make_published_show(
        db_session, topic="Tax Reform", reach=500, published_at=_within_week(week_start, 5)
    )
    before_week = await _make_published_show(
        db_session,
        topic="Old News",
        reach=999,
        published_at=_within_week(week_start, 0) - timedelta(days=1),
    )
    after_week = await _make_published_show(
        db_session,
        topic="Future News",
        reach=999,
        published_at=_within_week(week_start, 0) + timedelta(days=8),
    )

    top_shows = await compute_top_shows(db_session, week_start)
    ids = {s["show_brief_id"] for s in top_shows}

    assert str(in_week.id) in ids
    assert str(before_week.id) not in ids
    assert str(after_week.id) not in ids


@pytest.mark.asyncio
async def test_top_topics_aggregates_reach_across_shows_sharing_a_topic(db_session) -> None:
    week_start = _unique_monday()
    await _make_published_show(
        db_session, topic="Tax Reform", reach=300, published_at=_within_week(week_start, 1)
    )
    await _make_published_show(
        db_session, topic="Tax Reform", reach=400, published_at=_within_week(week_start, 2)
    )
    await _make_published_show(
        db_session, topic="Local Elections", reach=100, published_at=_within_week(week_start, 3)
    )

    top_topics = await compute_top_topics(db_session, week_start)
    by_topic = {t["topic"]: t["total_reach"] for t in top_topics}

    assert by_topic["Tax Reform"] == 700
    assert by_topic["Local Elections"] == 100


@pytest.mark.asyncio
async def test_underperformer_flagged_below_half_the_weeks_average(db_session) -> None:
    week_start = _unique_monday()
    await _make_published_show(
        db_session, topic="Tax Reform", reach=1000, published_at=_within_week(week_start, 1)
    )
    underperformer = await _make_published_show(
        db_session, topic="Local Elections", reach=100, published_at=_within_week(week_start, 2)
    )
    # average = (1000 + 100) / 2 = 550; cutoff = 275 -> only the 100-reach show qualifies

    underperformers = await compute_underperformers(db_session, week_start)

    assert len(underperformers) == 1
    assert underperformers[0]["show_brief_id"] == str(underperformer.id)
    assert underperformers[0]["average_reach"] == 550


@pytest.mark.asyncio
async def test_no_underperformers_when_no_shows_published(db_session) -> None:
    underperformers = await compute_underperformers(db_session, _unique_monday())

    assert underperformers == []


@pytest.mark.asyncio
async def test_generate_weekly_report_upserts_on_rerun(db_session) -> None:
    week_start = _unique_monday()
    await _make_published_show(
        db_session, topic="Tax Reform", reach=1000, published_at=_within_week(week_start, 1)
    )

    first = await generate_weekly_report(db_session, week_start)
    await _make_published_show(
        db_session, topic="Local Elections", reach=50, published_at=_within_week(week_start, 2)
    )
    second = await generate_weekly_report(db_session, week_start)

    assert first.id == second.id  # same row, upserted not duplicated
    assert len(second.top_shows) == 2

    fetched = await get_weekly_report(db_session, week_start)
    assert fetched is not None
    assert fetched.id == second.id
