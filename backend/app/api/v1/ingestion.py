from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.models.intelligence_source import SourceType
from app.services import intelligence_source as source_service
from app.services.x_adapter import run_x_ingest

router = APIRouter(prefix="/ingestion", tags=["ingestion"])

_can_trigger_ingestion = require_roles("content_lead", "research_lead")


@router.post("/x/{source_id}")
async def trigger_x_ingestion(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_trigger_ingestion),
) -> dict[str, int]:
    source = await source_service.get_source(db, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    if source.type is not SourceType.X:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source {source_id} is not an X source",
        )
    if not source.active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source {source_id} is inactive",
        )

    created = await run_x_ingest(db, source)
    return {"created": created}
