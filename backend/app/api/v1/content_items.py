from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.content_classification import ContentClassificationRead
from app.services import content_item as content_item_service
from app.services import intelligence_source as source_service
from app.services.content_classification import classify_content_item

router = APIRouter(prefix="/content-items", tags=["content-items"])

_can_classify = require_roles("content_lead", "research_lead")


@router.post(
    "/{content_item_id}/classification",
    response_model=ContentClassificationRead,
    status_code=status.HTTP_200_OK,
)
async def trigger_content_classification(
    content_item_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_classify),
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
    return ContentClassificationRead.model_validate(classification)
