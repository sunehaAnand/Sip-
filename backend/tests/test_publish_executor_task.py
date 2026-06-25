import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.integrations import credential_vault, publish_clients
from app.integrations.f5_audit import AuditLogEntry
from app.integrations.publish_clients import (
    PublishClientError,
    PublishResult,
    PublishTransientError,
)
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.workers.publish_executor_task import (
    _execute,
    dispatch_due_publish_jobs_task,
    execute_publish_job_task,
)


async def _seed_job(*, status=PublishJobStatus.QUEUED) -> str:
    async with AsyncSessionLocal() as session:
        source = IntelligenceSource(
            name=f"Executor Task Test Source {uuid4()}",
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
            external_id=f"executor-task-item-{uuid4()}",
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
            platform=Platform.YOUTUBE,
            account_identifier=f"UC{uuid4()}",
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
            status=status,
        )
        session.add(job)
        await session.commit()
        return str(job.id)


async def _fetch_job(job_id: str) -> PublishJob:
    async with AsyncSessionLocal() as session:
        job = await session.get(PublishJob, job_id)
        assert job is not None
        return job


async def _audit_actions_for(entity_id: str) -> list[str]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AuditLogEntry)
            .where(AuditLogEntry.entity_id == entity_id)
            .order_by(AuditLogEntry.created_at)
        )
        return [e.action for e in result.scalars().all()]


def _run(coro):
    # Async engine.dispose(), awaited inside the same loop the connection
    # was opened on — see publish_executor_task._run's docstring for why
    # the sync pool.dispose() leaves loop-bound connections behind for
    # pool_pre_ping to choke on against the next asyncio.run() call's loop.
    async def _run_and_dispose():
        try:
            return await coro
        finally:
            await engine.dispose()

    return asyncio.run(_run_and_dispose())


def test_execute_publish_job_task_success_path(monkeypatch) -> None:
    job_id = _run(_seed_job())

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_publish(target, job, *, credential):
        return PublishResult(external_ref="yt-123", raw_response={"id": "yt-123"})

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)

    outcome = execute_publish_job_task.apply(args=(job_id,)).get()

    assert outcome == "published"
    job = _run(_fetch_job(job_id))
    assert job.status is PublishJobStatus.PUBLISHED
    assert job.external_ref == "yt-123"

    actions = _run(_audit_actions_for(job_id))
    assert actions == ["publish_job.publishing_started", "publish_job.published"]


def test_execute_publish_job_task_terminal_error_does_not_retry(monkeypatch) -> None:
    job_id = _run(_seed_job())
    call_count = 0

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_publish(target, job, *, credential):
        nonlocal call_count
        call_count += 1
        raise PublishClientError("platform rejected payload")

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)

    outcome = execute_publish_job_task.apply(args=(job_id,)).get()

    assert outcome == "failed"
    assert call_count == 1  # terminal error: no retry attempted
    job = _run(_fetch_job(job_id))
    assert job.status is PublishJobStatus.FAILED
    assert job.last_error == "platform rejected payload"


def test_retries_transient_then_succeeds_across_separate_invocations(monkeypatch) -> None:
    """Each Celery retry is a genuinely separate task invocation in
    production (the broker re-delivers the message later, possibly to a
    different worker process) — not a tight in-process loop. Driving
    _execute() directly with an explicit `retries` count, once per
    simulated invocation, matches that rather than relying on
    `.apply()`'s eager-mode retry loop, which calls asyncio.run() several
    times back to back in the same process and trips Windows'
    ProactorEventLoop/asyncpg connection reuse across torn-down loops —
    a test-harness limitation, not something the real worker hits.
    """
    job_id = _run(_seed_job())
    call_count = 0

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_publish(target, job, *, credential):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise PublishTransientError("temporary network blip")
        return PublishResult(external_ref="yt-456", raw_response={"id": "yt-456"})

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)

    with pytest.raises(PublishTransientError):
        _run(_execute(job_id, retries=0))
    with pytest.raises(PublishTransientError):
        _run(_execute(job_id, retries=1))
    outcome = _run(_execute(job_id, retries=2))

    assert outcome == "published"
    assert call_count == 3
    job = _run(_fetch_job(job_id))
    assert job.status is PublishJobStatus.PUBLISHED
    assert job.retry_count == 2


def test_exhausting_retries_finalizes_as_failed_within_the_same_call(monkeypatch) -> None:
    job_id = _run(_seed_job())

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_publish(target, job, *, credential):
        raise PublishTransientError("always down")

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)
    monkeypatch.setattr(settings, "publish_max_retries", 2)

    with pytest.raises(PublishTransientError):
        _run(_execute(job_id, retries=0))
    with pytest.raises(PublishTransientError):
        _run(_execute(job_id, retries=1))
    # third attempt's retries (2) meets publish_max_retries -> finalizes
    # as failed instead of raising for the caller to retry again
    outcome = _run(_execute(job_id, retries=2))

    assert outcome == "failed"
    job = _run(_fetch_job(job_id))
    assert job.status is PublishJobStatus.FAILED
    assert job.retry_count == 3
    assert "Retries exhausted" in job.last_error


def test_execute_publish_job_task_wrapper_calls_self_retry_on_transient_error(
    monkeypatch,
) -> None:
    """A thin check that the bound Celery task's wrapper logic actually
    calls self.retry() (with the right exponential backoff) when _execute
    raises — exercised by running the task's own underlying `run` method
    with Celery's push_request/pop_request to control self.request.retries
    (the documented way to fake task context for a bound task), and
    monkeypatching the task instance's own .retry() so nothing actually
    hits the broker. Bypasses .apply()'s eager retry loop (and the
    Windows event-loop issue above) entirely.
    """
    job_id = _run(_seed_job())

    async def fake_resolve(vault_ref: str) -> str:
        return "tok"

    async def fake_publish(target, job, *, credential):
        raise PublishTransientError("temporary network blip")

    monkeypatch.setattr(credential_vault, "resolve_credential", fake_resolve)
    monkeypatch.setattr(publish_clients, "publish", fake_publish)
    monkeypatch.setattr(settings, "publish_retry_backoff_seconds", 60)

    retry_calls = []

    class _Sentinel(Exception):
        pass

    def fake_retry(*, exc, countdown):
        retry_calls.append((exc, countdown))
        raise _Sentinel

    monkeypatch.setattr(execute_publish_job_task, "retry", fake_retry)

    execute_publish_job_task.push_request(retries=0)
    try:
        with pytest.raises(_Sentinel):
            execute_publish_job_task.run(job_id)
    finally:
        execute_publish_job_task.pop_request()

    assert len(retry_calls) == 1
    assert retry_calls[0][1] == 60  # backoff * 2**0


def test_dispatch_due_publish_jobs_task_fans_out_to_execute_task(monkeypatch) -> None:
    queued_job_id = _run(_seed_job(status=PublishJobStatus.QUEUED))
    published_job_id = _run(_seed_job(status=PublishJobStatus.PUBLISHED))

    dispatched_ids = []

    class _FakeDelay:
        @staticmethod
        def delay(job_id: str) -> None:
            dispatched_ids.append(job_id)

    monkeypatch.setattr(
        "app.workers.publish_executor_task.execute_publish_job_task", _FakeDelay
    )

    count = dispatch_due_publish_jobs_task()

    # Other test files leave their own QUEUED jobs lying around in this
    # shared Postgres DB, so don't assert an exact count — just that this
    # test's own due job was dispatched and its published one wasn't.
    assert count >= 1
    assert queued_job_id in dispatched_ids
    assert published_job_id not in dispatched_ids
