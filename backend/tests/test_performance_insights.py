import random
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

import app.services.performance_insights as perf_insights_module
from app.integrations.f6_ai import load_prompt
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.ai_confidence import LowConfidenceError
from app.services.performance_insights import (
    NoPerformanceDataError,
    generate_performance_insights,
    get_show_weekly_metrics,
)

IST = ZoneInfo("Asia/Kolkata")


def _unique_monday() -> date:
    base = date(2033, 1, 3)  # a Monday, a different base year than other test files
    return base + timedelta(weeks=random.randint(0, 200_000))


def test_perf_insights_prompt_defines_expected_schemas() -> None:
    prompt = load_prompt("sip.perf_insights_v1")
    assert prompt["output_schema"]["required"] == ["narrative", "recommendations", "confidence"]


async def _make_show_brief(db_session, *, topic: str = "Tax Reform") -> ShowBrief:
    source = IntelligenceSource(
        name=f"Perf Insights Test Source {uuid4()}",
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
        external_id=f"perf-insights-item-{uuid4()}",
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


async def _add_published_job_with_snapshots(
    db_session, brief: ShowBrief, week_start: date, *, snapshots: list[dict]
) -> None:
    target = PublishTarget(
        name=f"Target {uuid4()}",
        platform=Platform.YOUTUBE,
        account_identifier=f"acct-{uuid4()}",
        credential_vault_ref="secretsmanager:sip/x",
        active=True,
    )
    db_session.add(target)
    await db_session.flush()

    published_at = datetime.combine(week_start, time.min, tzinfo=IST) + timedelta(hours=1)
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

    for offset, values in enumerate(snapshots):
        db_session.add(
            AnalyticsSnapshot(
                publish_job_id=job.id,
                reach=values.get("reach", 0),
                watch_time_pct=values.get("watch_time_pct", 0),
                retention_rate=values.get("retention_rate", 0),
                shares=values.get("shares", 0),
                comments=values.get("comments", 0),
                ctr=values.get("ctr", 0),
                new_followers=values.get("new_followers", 0),
                captured_at=published_at + timedelta(hours=offset + 1),
            )
        )
    await db_session.commit()


@pytest.mark.asyncio
async def test_get_show_weekly_metrics_returns_none_when_no_data(db_session) -> None:
    brief = await _make_show_brief(db_session)

    metrics = await get_show_weekly_metrics(db_session, brief.id, _unique_monday())

    assert metrics is None


@pytest.mark.asyncio
async def test_get_show_weekly_metrics_uses_latest_snapshot_only(db_session) -> None:
    brief = await _make_show_brief(db_session)
    week_start = _unique_monday()
    await _add_published_job_with_snapshots(
        db_session,
        brief,
        week_start,
        snapshots=[
            {"reach": 100, "watch_time_pct": 10, "shares": 1, "comments": 1},
            {"reach": 1000, "watch_time_pct": 50, "shares": 10, "comments": 5},
        ],
    )

    metrics = await get_show_weekly_metrics(db_session, brief.id, week_start)

    assert metrics is not None
    assert metrics["reach"] == 1000
    assert metrics["watch_time_pct"] == 50
    assert metrics["shares"] == 10
    assert metrics["comments"] == 5


@pytest.mark.asyncio
async def test_generate_performance_insights_raises_when_no_data(db_session) -> None:
    brief = await _make_show_brief(db_session)

    with pytest.raises(NoPerformanceDataError):
        await generate_performance_insights(db_session, brief, _unique_monday())


@pytest.mark.asyncio
async def test_generate_performance_insights_calls_ai_with_metrics_and_returns_output(
    db_session, monkeypatch
) -> None:
    brief = await _make_show_brief(db_session, topic="Tax Reform")
    week_start = _unique_monday()
    await _add_published_job_with_snapshots(
        db_session,
        brief,
        week_start,
        snapshots=[{"reach": 5000, "watch_time_pct": 40, "shares": 20, "comments": 8}],
    )

    captured_inputs = {}

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        assert prompt_id == "sip.perf_insights_v1"
        captured_inputs.update(inputs)
        return {
            "narrative": "Strong reach driven by a trending topic.",
            "recommendations": ["Do X", "Do Y", "Do Z"],
            "confidence": 85,
        }

    monkeypatch.setattr(perf_insights_module, "ai_call", fake_ai_call)

    result = await generate_performance_insights(db_session, brief, week_start)

    assert captured_inputs["title"] == brief.title
    assert captured_inputs["topic"] == "Tax Reform"
    assert captured_inputs["reach"] == 5000
    assert result.narrative == "Strong reach driven by a trending topic."
    assert result.recommendations == ["Do X", "Do Y", "Do Z"]
    assert result.confidence == 85


@pytest.mark.asyncio
async def test_generate_performance_insights_rejects_low_confidence(
    db_session, monkeypatch
) -> None:
    brief = await _make_show_brief(db_session)
    week_start = _unique_monday()
    await _add_published_job_with_snapshots(
        db_session, brief, week_start, snapshots=[{"reach": 100}]
    )

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "narrative": "Uncertain signal.",
            "recommendations": ["Do X", "Do Y", "Do Z"],
            "confidence": 20,
        }

    monkeypatch.setattr(perf_insights_module, "ai_call", fake_ai_call)

    with pytest.raises(LowConfidenceError):
        await generate_performance_insights(db_session, brief, week_start)
