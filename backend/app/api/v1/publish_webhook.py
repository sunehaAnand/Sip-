from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.integrations.f5_audit import write_audit_log
from app.schemas.publish_job import PublishJobRead, PublishWebhookRequest
from app.services import publish_executor as service
from app.services import publish_job as publish_job_service

router = APIRouter(prefix="/publish-jobs", tags=["publish-webhook"])

_SYSTEM_ACTOR = "system:publish-webhook"


async def _verify_webhook_secret(
    x_publish_webhook_secret: str | None = Header(default=None),
) -> None:
    """Platforms calling back asynchronously aren't SIP users and can't
    carry a Keycloak bearer token — a shared secret is the simplest
    verifiable alternative. Refuses everything if the secret isn't
    configured at all, rather than defaulting open.
    """
    secret_configured = bool(settings.publish_webhook_secret)
    secret_matches = x_publish_webhook_secret == settings.publish_webhook_secret
    if not secret_configured or not secret_matches:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook secret"
        )


@router.post(
    "/{job_id}/webhook",
    response_model=PublishJobRead,
    dependencies=[Depends(_verify_webhook_secret)],
)
async def receive_publish_status_webhook(
    job_id: UUID,
    payload: PublishWebhookRequest,
    db: AsyncSession = Depends(get_db),
) -> PublishJobRead:
    job = await publish_job_service.get_publish_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publish job not found")
    before = PublishJobRead.model_validate(job).model_dump(mode="json")

    try:
        updated = await service.apply_webhook_update(
            db,
            job,
            status=payload.status,
            external_ref=payload.external_ref,
            error=payload.error,
        )
    except service.PublishJobNotActionableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = PublishJobRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=_SYSTEM_ACTOR,
        action=f"publish_job.{payload.status}_via_webhook",
        entity_type="PublishJob",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result
