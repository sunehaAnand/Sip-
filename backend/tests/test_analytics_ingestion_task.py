import asyncio
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.integrations import analytics_clients, credential_vault
from app.integrations.analytics_clients import AnalyticsClientError, RawMetrics
from app.models.analytics_snapshot import AnalyticsSnapshot
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.workers.analytics_ingestion_task import ingest_analytics_task


async def _seed_published_job(*, platform=Platform.YOUTUBE, external_ref="yt-123") -> str:
    async with AsyncSessionLocal() as session:
        source = IntelligenceSource(
            name=f"Analytics Task Test Source {uuid4()}",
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
            external_id=f"analytics-task-item-{uuid4()}",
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
        session.add(brief)
        await session.flush()

        target = PublishTarget(
            name=f"Target {uuid4()}",
            platform=platform,
            account_identifier=f"acct-{uuid4()}",
            credential_vault_ref="secretsmanager:sip/x",
            active=True,
        )
        session.add(target)
        await session.flush()

        job = PublishJob(
            show_brief_id=brief.id,
            publish_target_id=target.id,
            version_file_ref="s3://sip-files/masters/ep1-master.mp4",
            justification="x",
            status=PublishJobStatus.PUBLISHED,
            published_at=now,
            external_ref=external_ref,
        )
        session.add(job)
        await session.commit()
        return str(job.id)


async def _snapshot_count_for(job_id: str) -> int:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AnalyticsSnapshot).where(AnalyticsSnapshot.publish_job_id == job_id)
        )
        return len(result.scalars().all())


def _run(coro):
    # Async engine.dispose(), awaited inside the same loop the connection
    # was opened on — see analytics_ingestion_task.ingest_analytics_task's
    # docstring for why the sync pool.dispose() leaves loop-bound
    # connections behind for pool_pre_ping to choke on against the next
    # asyncio.run() call's loop.
    async def _run_and_dispose():
        try:
            return await coro
        finally:
            await engine.dispose()

    return asyncio.run(_run_and_dispose())


def test_ingest_records_a_snapshot_for_a_due_job(monkeypatch) -> None:
    job_id = _run(_seed_published_job())

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_fetch(platform, *, external_ref, credential):
        return RawMetrics(reach=1000, comments=10)

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(analytics_clients, "fetch_metrics", fake_fetch)

    recorded = ingest_analytics_task()

    assert recorded >= 1
    count = _run(_snapshot_count_for(job_id))
    assert count == 1


def test_ingest_skips_a_failing_job_without_blocking_others(monkeypatch) -> None:
    failing_job_id = _run(_seed_published_job(external_ref="yt-failing"))
    ok_job_id = _run(_seed_published_job(external_ref="yt-ok"))

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_fetch(platform, *, external_ref, credential):
        if external_ref == "yt-failing":
            raise AnalyticsClientError("platform outage")
        return RawMetrics(reach=1000)

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(analytics_clients, "fetch_metrics", fake_fetch)

    ingest_analytics_task()

    failing_count = _run(_snapshot_count_for(failing_job_id))
    ok_count = _run(_snapshot_count_for(ok_job_id))
    assert failing_count == 0
    assert ok_count == 1


def test_ingest_skips_jobs_outside_freshness_window(monkeypatch) -> None:
    monkeypatch.setattr(settings, "analytics_freshness_window_days", 0)
    job_id = _run(_seed_published_job())

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_fetch(platform, *, external_ref, credential):
        return RawMetrics(reach=1000)

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(analytics_clients, "fetch_metrics", fake_fetch)

    ingest_analytics_task()

    count = _run(_snapshot_count_for(job_id))
    assert count == 0
