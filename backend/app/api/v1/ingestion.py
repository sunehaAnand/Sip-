from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.services import intelligence_source as source_service
from app.services.news_api_adapter import run_news_api_ingest
from app.services.rss_adapter import run_rss_ingest
from app.services.x_adapter import run_x_ingest

router = APIRouter(prefix="/ingestion", tags=["ingestion"])

_can_trigger_ingestion = require_roles("content_lead", "research_lead")


async def _resolve_source(
    db: AsyncSession, source_id: UUID, expected_type: SourceType
) -> IntelligenceSource:
    source = await source_service.get_source(db, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    if source.type is not expected_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source {source_id} is not a {expected_type.value} source",
        )
    if not source.active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source {source_id} is inactive",
        )
    return source


async def _audit_ingestion(
    db: AsyncSession, *, actor_sub: str, source: IntelligenceSource, created: int
) -> None:
    await write_audit_log(
        db,
        actor_sub=actor_sub,
        action=f"content_ingestion.{source.type.value}",
        entity_type="IntelligenceSource",
        entity_id=source.id,
        after={"created_count": created},
    )


@router.post("/x/{source_id}")
async def trigger_x_ingestion(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_trigger_ingestion),
) -> dict[str, int]:
    source = await _resolve_source(db, source_id, SourceType.X)
    created = await run_x_ingest(db, source)
    await _audit_ingestion(db, actor_sub=current_user.sub, source=source, created=created)
    return {"created": created}


@router.post("/rss/{source_id}")
async def trigger_rss_ingestion(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_trigger_ingestion),
) -> dict[str, int]:
    source = await _resolve_source(db, source_id, SourceType.RSS)
    created = await run_rss_ingest(db, source)
    await _audit_ingestion(db, actor_sub=current_user.sub, source=source, created=created)
    return {"created": created}


@router.post("/news-api/{source_id}")
async def trigger_news_api_ingestion(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_trigger_ingestion),
) -> dict[str, int]:
    source = await _resolve_source(db, source_id, SourceType.NEWS_API)
    created = await run_news_api_ingest(db, source)
    await _audit_ingestion(db, actor_sub=current_user.sub, source=source, created=created)
    return {"created": created}
