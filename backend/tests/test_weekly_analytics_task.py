import asyncio
import random
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select

import app.services.weekly_analytics_notifications as notif_module
from app.core.config import RoleContact, settings
from app.db.session import AsyncSessionLocal, engine
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.models.weekly_analytics_report import WeeklyAnalyticsReport
from app.workers.weekly_analytics_task import generate_weekly_analytics_report_task


def _unique_monday() -> date:
    base = date(2031, 1, 6)  # a Monday, a different base year than other test files
    return base + timedelta(weeks=random.randint(0, 200_000))


def _run(coro):
    async def _run_and_dispose():
        try:
            return await coro
        finally:
            await engine.dispose()

    return asyncio.run(_run_and_dispose())


async def _seed_published_show(week_start: date) -> None:
    async with AsyncSessionLocal() as session:
        source = IntelligenceSource(
            name=f"Weekly Task Test Source {uuid4()}",
            type=SourceType.RSS,
            url="https://example.com/feed.xml",
            language="en",
            region="national",
            reliability_grade="A",
            active=True,
        )
        session.add(source)
        await session.flush()

        now = datetime.now(UTC)
        item = ContentItem(
            source_id=source.id,
            external_id=f"weekly-task-item-{uuid4()}",
            body="content body",
            published_at=now,
            ingested_at=now,
        )
        session.add(item)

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
        session.add(fmt)
        await session.flush()

        brief = ShowBrief(
            content_item_id=item.id,
            format_id=fmt.id,
            title=f"Tax Reform Special {uuid4()}",
            topic="Tax Reform",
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
        session.add(brief)
        await session.flush()

        target = PublishTarget(
            name=f"Target {uuid4()}",
            platform=Platform.YOUTUBE,
            account_identifier=f"acct-{uuid4()}",
            credential_vault_ref="secretsmanager:sip/x",
            active=True,
        )
        session.add(target)
        await session.flush()

        job = PublishJob(
            show_brief_id=brief.id,
            publish_target_id=target.id,
            version_file_ref="s3://sip-files/masters/ep-master.mp4",
            justification="x",
            status=PublishJobStatus.PUBLISHED,
            published_at=datetime.combine(week_start, datetime.min.time(), tzinfo=UTC),
            external_ref="yt-1",
        )
        session.add(job)
        await session.flush()

        session.add(
            AnalyticsSnapshot(
                publish_job_id=job.id,
                reach=1000,
                watch_time_pct=0,
                retention_rate=0,
                shares=0,
                comments=0,
                ctr=0,
                new_followers=0,
                captured_at=now,
            )
        )
        await session.commit()


async def _fetch_report(week_start: date) -> WeeklyAnalyticsReport | None:
    async with AsyncSessionLocal() as session:
        return await session.scalar(
            select(WeeklyAnalyticsReport).where(
                WeeklyAnalyticsReport.week_start_date == week_start
            )
        )


def test_task_generates_report_for_explicit_week_and_sends_notification(monkeypatch) -> None:
    monkeypatch.setattr(
        settings,
        "notification_recipients",
        {"analytics_lead": RoleContact(email="analytics@politikos.in")},
    )
    email_calls = []

    async def fake_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(notif_module.f2_notifications, "send_email", fake_send_email)

    week_start = _unique_monday()
    _run(_seed_published_show(week_start))

    result = generate_weekly_analytics_report_task(week_start.isoformat())

    assert result == week_start.isoformat()
    report = _run(_fetch_report(week_start))
    assert report is not None
    assert any(s["topic"] == "Tax Reform" for s in report.top_shows)
    assert len(email_calls) == 1
    assert email_calls[0]["to_email"] == "analytics@politikos.in"
