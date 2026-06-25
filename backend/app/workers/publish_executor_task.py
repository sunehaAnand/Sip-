import asyncio
from uuid import UUID

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.integrations import credential_vault, publish_clients
from app.integrations.f5_audit import write_audit_log
from app.integrations.publish_clients import PublishClientError, PublishTransientError
from app.services import publish_executor
from app.services import publish_job as publish_job_service
from app.workers.celery_app import celery_app

_SYSTEM_ACTOR = "system:publish-executor"


def _run(coro):
    """Each call gets its own event loop (asyncio.run() tears it down on
    return) — the pooled asyncpg connections from this run must not be
    reused by the next asyncio.run() call's loop, whether that's later in
    this same task (a retry) or a different task entirely in this worker
    process. Same hygiene tests/conftest.py already needs for the same
    reason (there via the sync `engine.sync_engine.pool.dispose()`),
    applied here since this task is the first one in this codebase that
    can call asyncio.run() more than once per invocation. Disposing here
    needs the *async* `engine.dispose()`, awaited from inside the same
    loop the connections were opened on — the sync pool.dispose() can't
    actually close an asyncpg connection (that needs an await), so it
    leaves loop-bound connections behind for pool_pre_ping to choke on
    against the next, already-different, loop.
    """

    async def _run_and_dispose():
        try:
            return await coro
        finally:
            await engine.dispose()

    return asyncio.run(_run_and_dispose())


@celery_app.task(name="app.workers.publish_executor_task.dispatch_due_publish_jobs_task")
def dispatch_due_publish_jobs_task() -> int:
    """Celery beat entry point — finds every QUEUED job and every
    SCHEDULED job whose scheduled_at has passed, and fans each one out to
    its own execute_publish_job_task so a slow/retrying job can't block
    the others.
    """
    job_ids = _run(_find_due_job_ids())
    for job_id in job_ids:
        execute_publish_job_task.delay(str(job_id))
    return len(job_ids)


async def _find_due_job_ids() -> list[UUID]:
    async with AsyncSessionLocal() as session:
        jobs = await publish_executor.find_due_jobs(session)
        return [job.id for job in jobs]


@celery_app.task(bind=True, name="app.workers.publish_executor_task.execute_publish_job_task")
def execute_publish_job_task(self, job_id: str) -> str:
    try:
        return _run(_execute(job_id, retries=self.request.retries))
    except PublishTransientError as exc:
        backoff = settings.publish_retry_backoff_seconds * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=backoff) from exc


async def _execute(job_id: str, *, retries: int = 0) -> str:
    """Returns a status string, or raises PublishTransientError to signal
    the caller should retry. The to-be-raised exception is captured and
    re-raised only after the `async with` session block has fully exited
    — letting an exception unwind through an open AsyncSession's __aexit__
    triggers extra connection cleanup that doesn't play well with
    asyncio.run() tearing down its event loop right after, particularly
    when this function is called more than once in the same process
    (see _run() above and this module's tests).
    """
    pending_retry: PublishTransientError | None = None

    async with AsyncSessionLocal() as session:
        job = await publish_job_service.get_publish_job(session, UUID(job_id))
        if job is None:
            return "not_found"

        target = await publish_executor.get_publish_target(session, job)
        assert target is not None  # FK guarantees the target still exists

        await publish_executor.mark_publishing(session, job)
        await write_audit_log(
            session,
            actor_sub=_SYSTEM_ACTOR,
            action="publish_job.publishing_started",
            entity_type="PublishJob",
            entity_id=job.id,
            after={"status": job.status.value},
        )
        await session.commit()

        try:
            credential = await credential_vault.resolve_credential(target.credential_vault_ref)
            result = await publish_clients.publish(target, job, credential=credential)
        except PublishClientError as exc:
            await publish_executor.mark_failed(session, job, error=str(exc))
            await write_audit_log(
                session,
                actor_sub=_SYSTEM_ACTOR,
                action="publish_job.failed",
                entity_type="PublishJob",
                entity_id=job.id,
                after={"status": job.status.value, "last_error": job.last_error},
            )
            await session.commit()
            return "failed"
        except PublishTransientError as exc:
            await publish_executor.record_retry_attempt(session, job, error=str(exc))
            if retries >= settings.publish_max_retries:
                await publish_executor.mark_failed(
                    session, job, error=f"Retries exhausted: {exc}"
                )
                await write_audit_log(
                    session,
                    actor_sub=_SYSTEM_ACTOR,
                    action="publish_job.failed",
                    entity_type="PublishJob",
                    entity_id=job.id,
                    after={"status": job.status.value, "last_error": job.last_error},
                )
                await session.commit()
                return "failed"
            await session.commit()
            pending_retry = exc
        else:
            await publish_executor.mark_published(session, job, external_ref=result.external_ref)
            await write_audit_log(
                session,
                actor_sub=_SYSTEM_ACTOR,
                action="publish_job.published",
                entity_type="PublishJob",
                entity_id=job.id,
                after={"status": job.status.value, "external_ref": job.external_ref},
            )
            await session.commit()

    if pending_retry is not None:
        raise pending_retry
    return "published"
