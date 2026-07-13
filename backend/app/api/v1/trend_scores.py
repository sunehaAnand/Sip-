from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.trend_score import TopTopicsResponse, TrendScoreRead
from app.services import content_item as content_item_service
from app.services.trend_dashboard import archive_stale_scores, get_top_topics
from app.services.trend_scoring import score_content_item

router = APIRouter(prefix="/trend-scores", tags=["trend-scores"])

# M03 (trend discovery) is content_lead-owned per CLAUDE.md's role table —
# mirrors _can_score_trends in content_items.py.
_can_score_trends = require_roles("content_lead")


@router.get("/top-topics", response_model=TopTopicsResponse)
async def get_top_trend_topics(
    n: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_score_trends),
) -> TopTopicsResponse:
    """Live topic ranking (not the stored daily snapshot) — always reflects
    whatever TrendScore rows exist right now, decayed as of this request."""
    now = datetime.now(UTC)
    await archive_stale_scores(db, now)
    topics = await get_top_topics(db, now, n=n)
    return TopTopicsResponse(generated_at=now, topics=topics)


@router.post(
    "/{content_item_id}/generate",
    response_model=TrendScoreRead,
    status_code=status.HTTP_200_OK,
)
async def trigger_trend_scoring(
    content_item_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_score_trends),
) -> TrendScoreRead:
    """Run the deterministic scoring engine (POL-SIP-017) for one item.

    Nothing else in the app calls score_content_item yet — this is the
    entry point that was missing for the M03 pipeline to produce any
    TrendScore rows at all. Requires the item to already have a ContentTag.
    """
    content_item = await content_item_service.get_content_item(db, content_item_id)
    if content_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    try:
        score = await score_content_item(db, content_item)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = TrendScoreRead.model_validate(score)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="content_item.trend_scored",
        entity_type="ContentItem",
        entity_id=content_item.id,
        after=result.model_dump(mode="json"),
    )
    return result
