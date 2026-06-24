from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.show_brief import ShowBriefStatus
from app.schemas.brief_generation import BriefDraftRequest, BriefDraftResponse
from app.schemas.show_brief import ShowBriefCreate, ShowBriefRead, ShowBriefUpdate
from app.services import content_item as content_item_service
from app.services import content_tag as content_tag_service
from app.services import show_brief as service
from app.services import show_format as show_format_service
from app.services.ai_confidence import LowConfidenceError
from app.services.brief_generation import generate_show_brief_draft

router = APIRouter(prefix="/show-briefs", tags=["show-briefs"])

# M05 (show brief builder) is content_lead-owned per CLAUDE.md's role table.
_can_manage = require_roles("content_lead")


@router.post("/draft", response_model=BriefDraftResponse)
async def draft_show_brief(
    payload: BriefDraftRequest,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> BriefDraftResponse:
    content_item = await content_item_service.get_content_item(db, payload.content_item_id)
    if content_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found"
        )
    show_format = await show_format_service.get_show_format(db, payload.format_id)
    if show_format is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show format not found")
    tag = await content_tag_service.get_content_tag(db, payload.content_item_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Content item has no ContentTag yet — classify/tag it first",
        )

    try:
        draft = await generate_show_brief_draft(
            db, content_item, tag, show_format, angle=payload.angle
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LowConfidenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    return BriefDraftResponse(**draft)


@router.post("", response_model=ShowBriefRead, status_code=status.HTTP_201_CREATED)
async def create_show_brief(
    payload: ShowBriefCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ShowBriefRead:
    content_item = await content_item_service.get_content_item(db, payload.content_item_id)
    if content_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found"
        )
    show_format = await show_format_service.get_show_format(db, payload.format_id)
    if show_format is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show format not found")

    brief = await service.create_show_brief(db, payload, created_by=current_user.sub)
    result = ShowBriefRead.model_validate(brief)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="show_brief.created",
        entity_type="ShowBrief",
        entity_id=brief.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[ShowBriefRead])
async def list_show_briefs(
    status_filter: ShowBriefStatus | None = None,
    content_item_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[ShowBriefRead]:
    briefs = await service.list_show_briefs(
        db, status=status_filter, content_item_id=content_item_id
    )
    return [ShowBriefRead.model_validate(b) for b in briefs]


@router.get("/{brief_id}", response_model=ShowBriefRead)
async def get_show_brief(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> ShowBriefRead:
    brief = await service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return ShowBriefRead.model_validate(brief)


@router.patch("/{brief_id}", response_model=ShowBriefRead)
async def update_show_brief(
    brief_id: UUID,
    payload: ShowBriefUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ShowBriefRead:
    brief = await service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    before = ShowBriefRead.model_validate(brief).model_dump(mode="json")

    updated = await service.update_show_brief(db, brief, payload)
    result = ShowBriefRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="show_brief.updated",
        entity_type="ShowBrief",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{brief_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_show_brief(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> None:
    brief = await service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    before = ShowBriefRead.model_validate(brief).model_dump(mode="json")

    try:
        await service.delete_show_brief(db, brief)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="show_brief.deleted",
        entity_type="ShowBrief",
        entity_id=brief_id,
        before=before,
    )
