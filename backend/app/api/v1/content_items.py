from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.content_classification import ContentClassificationRead
from app.schemas.content_item import ContentItemRead, ContentItemSearchResponse
from app.services import content_item as content_item_service
from app.services import intelligence_source as source_service
from app.services.content_classification import classify_content_item
from app.services.content_search import DEFAULT_LIMIT, search_content_items
from app.services.cursor import InvalidCursorError

router = APIRouter(prefix="/content-items", tags=["content-items"])

_can_classify = require_roles("content_lead", "research_lead")
_can_search = require_roles("content_lead", "research_lead")


@router.get("", response_model=ContentItemSearchResponse)
async def search_content_items_endpoint(
    q: str | None = None,
    category: str | None = None,
    topic: str | None = None,
    source_id: UUID | None = None,
    published_after: datetime | None = None,
    published_before: datetime | None = None,
    cursor: str | None = None,
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_search),
) -> ContentItemSearchResponse:
    try:
        rows, next_cursor = await search_content_items(
            db,
            q=q,
            category=category,
            topic=topic,
            source_id=source_id,
            published_after=published_after,
            published_before=published_before,
            cursor=cursor,
            limit=limit,
        )
    except InvalidCursorError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    items = [
        ContentItemRead(
            id=item.id,
            source_id=item.source_id,
            title=item.title,
            body=item.body,
            published_at=item.published_at,
            ingested_at=item.ingested_at,
            fact_check_status=item.fact_check_status,
            category=category_,
            topic=topic_,
            keywords=keywords_,
        )
        for item, category_, topic_, keywords_ in rows
    ]
    return ContentItemSearchResponse(items=items, next_cursor=next_cursor)


@router.post(
    "/{content_item_id}/classification",
    response_model=ContentClassificationRead,
    status_code=status.HTTP_200_OK,
)
async def trigger_content_classification(
    content_item_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_classify),
) -> ContentClassificationRead:
    content_item = await content_item_service.get_content_item(db, content_item_id)
    if content_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    source = await source_service.get_source(db, content_item.source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Content item's source no longer exists",
        )

    correlation_id = getattr(request.state, "correlation_id", None)
    classification = await classify_content_item(
        db, content_item, source.type, correlation_id=correlation_id
    )
    result = ContentClassificationRead.model_validate(classification)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="content_item.classified",
        entity_type="ContentItem",
        entity_id=content_item.id,
        after=result.model_dump(mode="json"),
    )
    return result
