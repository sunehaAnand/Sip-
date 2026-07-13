from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.content_classification import ContentClassificationRead
from app.schemas.content_item import (
    ContentItemFactCheckUpdate,
    ContentItemOverrideRequest,
    ContentItemRead,
    ContentItemSearchResponse,
)
from app.schemas.content_tag import ContentTagRead, ContentTagUpsert
from app.schemas.trend_score import TrendScoreRead
from app.services import content_item as content_item_service
from app.services import content_tag as content_tag_service
from app.services import intelligence_source as source_service
from app.services.ai_confidence import LowConfidenceError
from app.services.content_classification import classify_content_item, get_classification
from app.services.content_search import (
    DEFAULT_LIMIT,
    get_enriched_content_item,
    search_content_items,
    search_content_items_balanced,
)
from app.services.cursor import InvalidCursorError
from app.services.trend_signal import enhance_trend_score

router = APIRouter(prefix="/content-items", tags=["content-items"])

_can_classify = require_roles("content_lead", "research_lead")
# M02 tagging (topic + full taxonomy) — same ownership as classification;
# required before M03 trend scoring can run for an item (see content_tag.py).
_can_tag = require_roles("content_lead", "research_lead")
_can_search = require_roles("content_lead", "research_lead")
_can_override = require_roles("content_lead", "research_lead")
_can_fact_check = require_roles("content_lead", "research_lead")
# M03 (trend discovery) is content_lead-owned per CLAUDE.md's role table —
# research_lead's scope stops at M01-M02/M07.
_can_score_trends = require_roles("content_lead")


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
    mix_sources: bool = False,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_search),
) -> ContentItemSearchResponse:
    if mix_sources:
        if cursor is not None or source_id is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="mix_sources cannot be combined with cursor or source_id",
            )
        rows = await search_content_items_balanced(
            db, q=q, category=category, topic=topic, limit=limit
        )
        items = [_row_to_content_item_read(row) for row in rows]
        return ContentItemSearchResponse(items=items, next_cursor=None)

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

    items = [_row_to_content_item_read(row) for row in rows]
    return ContentItemSearchResponse(items=items, next_cursor=next_cursor)


def _row_to_content_item_read(row) -> ContentItemRead:
    (
        item,
        category_,
        topic_,
        keywords_,
        sentiment_,
        relevance_score_,
        source_name_,
        source_type_,
        source_url_,
    ) = row
    return ContentItemRead(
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
        sentiment=sentiment_,
        relevance_score=relevance_score_,
        source_name=source_name_,
        source_type=source_type_,
        source_url=source_url_,
    )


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


@router.post(
    "/{content_item_id}/tags",
    response_model=ContentTagRead,
    status_code=status.HTTP_200_OK,
)
async def upsert_content_item_tag(
    content_item_id: UUID,
    payload: ContentTagUpsert,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_tag),
) -> ContentTagRead:
    """M02 topic tagging — required before M03 trend scoring can run for
    this item (see app/services/trend_scoring.py's ContentTag requirement).
    No AI call here; this just records the taxonomy directly.
    """
    content_item = await content_item_service.get_content_item(db, content_item_id)
    if content_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    tag = await content_tag_service.upsert_content_tag(db, content_item_id, payload)
    result = ContentTagRead.model_validate(tag)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="content_item.tagged",
        entity_type="ContentItem",
        entity_id=content_item.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.patch(
    "/{content_item_id}/overrides",
    response_model=ContentItemRead,
    status_code=status.HTTP_200_OK,
)
async def override_content_item(
    content_item_id: UUID,
    payload: ContentItemOverrideRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_override),
) -> ContentItemRead:
    content_item = await content_item_service.get_content_item(db, content_item_id)
    if content_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    classification = await get_classification(db, content_item_id)
    if classification is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Content item has not been classified yet — classify it before overriding",
        )

    for field in ("category", "relevance_score"):
        new_value = getattr(payload, field)
        if new_value is None:
            continue
        old_value = getattr(classification, field)
        if new_value == old_value:
            continue
        setattr(classification, field, new_value)
        await write_audit_log(
            db,
            actor_sub=current_user.sub,
            action="content_item.override",
            entity_type="ContentItem",
            entity_id=content_item.id,
            before={field: old_value},
            after={field: new_value},
        )

    await db.flush()

    row = await get_enriched_content_item(db, content_item_id)
    return _row_to_content_item_read(row)


@router.patch(
    "/{content_item_id}/fact-check",
    response_model=ContentItemRead,
    status_code=status.HTTP_200_OK,
)
async def update_fact_check_status(
    content_item_id: UUID,
    payload: ContentItemFactCheckUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_fact_check),
) -> ContentItemRead:
    content_item = await content_item_service.get_content_item(db, content_item_id)
    if content_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    old_status = content_item.fact_check_status
    if payload.status != old_status:
        content_item.fact_check_status = payload.status
        await write_audit_log(
            db,
            actor_sub=current_user.sub,
            action="content_item.fact_check_status_changed",
            entity_type="ContentItem",
            entity_id=content_item.id,
            before={"fact_check_status": old_status},
            after={"fact_check_status": payload.status},
        )
        await db.flush()

    row = await get_enriched_content_item(db, content_item_id)
    return _row_to_content_item_read(row)


@router.post(
    "/{content_item_id}/trend-signal",
    response_model=TrendScoreRead,
    status_code=status.HTTP_200_OK,
)
async def trigger_trend_signal_enhancement(
    content_item_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_score_trends),
) -> TrendScoreRead:
    content_item = await content_item_service.get_content_item(db, content_item_id)
    if content_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found")

    tag = await content_tag_service.get_content_tag(db, content_item_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Content item has no ContentTag yet — classify/tag it first",
        )

    correlation_id = getattr(request.state, "correlation_id", None)
    try:
        score = await enhance_trend_score(db, content_item, tag, correlation_id=correlation_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LowConfidenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    result = TrendScoreRead.model_validate(score)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="content_item.trend_signal_enhanced",
        entity_type="ContentItem",
        entity_id=content_item.id,
        after=result.model_dump(mode="json"),
    )
    return result
