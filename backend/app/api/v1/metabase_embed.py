from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.metabase import MetabaseNotConfiguredError
from app.schemas.metabase_embed import EmbedTokenRead
from app.services import metabase_embed as service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/analytics", tags=["metabase-embed"])

# Same read access as analytics-snapshots (POL-SIP-056): analytics_lead
# owns M13, distribution_lead needs to see how their own published shows
# are performing.
_can_read = require_roles("analytics_lead", "distribution_lead")


@router.get("/embed-url", response_model=EmbedTokenRead)
async def get_dashboard_embed_url(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> EmbedTokenRead:
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")

    try:
        token = service.build_show_dashboard_embed_url(brief_id)
    except MetabaseNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    return EmbedTokenRead(embed_url=token.embed_url, expires_at=token.expires_at)
