import random
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

import app.services.performance_insights as perf_insights_module
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat

IST = ZoneInfo("Asia/Kolkata")


def _unique_monday() -> date:
    base = date(2034, 1, 2)  # a Monday, a different base year than other test files
    return base + timedelta(weeks=random.randint(0, 200_000))


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Perf Insights Endpoint Test Source {uuid4()}",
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
        external_id=f"perf-insights-endpoint-item-{uuid4()}",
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
        title="Tax Reform Brief",
        topic="Tax Reform",
        angle="Middle class impact",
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


async def _add_published_job(db_session, brief: ShowBrief, week_start: date) -> None:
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

    db_session.add(
        AnalyticsSnapshot(
            publish_job_id=job.id,
            reach=5000,
            watch_time_pct=40,
            retention_rate=30,
            shares=20,
            comments=8,
            ctr=2,
            new_followers=5,
            captured_at=published_at + timedelta(hours=1),
        )
    )
    await db_session.commit()


@pytest.mark.asyncio
async def test_analytics_lead_gets_insights(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    brief = await _make_show_brief(db_session)
    week_start = _unique_monday()
    await _add_published_job(db_session, brief, week_start)

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {
            "narrative": "Strong week for this show.",
            "recommendations": ["Do X", "Do Y", "Do Z"],
            "confidence": 90,
        }

    monkeypatch.setattr(perf_insights_module, "ai_call", fake_ai_call)
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/performance-insights",
        params={"week_start": week_start.isoformat()},
    )

    assert resp.status_code == 200
    assert resp.json()["narrative"] == "Strong week for this show."
    assert len(resp.json()["recommendations"]) == 3


@pytest.mark.asyncio
async def test_returns_409_when_no_performance_data(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/performance-insights",
        params={"week_start": _unique_monday().isoformat()},
    )

    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_returns_422_on_low_confidence(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    brief = await _make_show_brief(db_session)
    week_start = _unique_monday()
    await _add_published_job(db_session, brief, week_start)

    async def fake_ai_call(*, prompt_id, inputs, priority="normal", correlation_id=None):
        return {"narrative": "Unsure.", "recommendations": ["A", "B", "C"], "confidence": 10}

    monkeypatch.setattr(perf_insights_module, "ai_call", fake_ai_call)
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/performance-insights",
        params={"week_start": week_start.isoformat()},
    )

    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_returns_404_for_nonexistent_brief(async_client, set_current_user) -> None:
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{uuid4()}/performance-insights",
        params={"week_start": _unique_monday().isoformat()},
    )

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(
    async_client, db_session, set_current_user
) -> None:
    brief = await _make_show_brief(db_session)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/performance-insights",
        params={"week_start": _unique_monday().isoformat()},
    )

    assert resp.status_code == 403
