from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.format_selection import FormatSuggestionRequest, FormatSuggestionResponse
from app.schemas.show_format import ShowFormatCreate, ShowFormatRead, ShowFormatUpdate
from app.services import show_format as service
from app.services.ai_confidence import LowConfidenceError
from app.services.format_selection import NoActiveFormatsError, suggest_format

router = APIRouter(prefix="/show-formats", tags=["show-formats"])

# M04 (format library) is content_lead-owned per CLAUDE.md's role table.
_can_manage = require_roles("content_lead")


@router.post("/suggest", response_model=FormatSuggestionResponse)
async def suggest_show_format(
    payload: FormatSuggestionRequest,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> FormatSuggestionResponse:
    try:
        recommended, justification, confidence = await suggest_format(
            db,
            topic=payload.topic,
            category=payload.category,
            target_audience=payload.target_audience,
        )
    except NoActiveFormatsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LowConfidenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    return FormatSuggestionResponse(
        format=ShowFormatRead.model_validate(recommended),
        justification=justification,
        confidence=confidence,
    )


@router.post("", response_model=ShowFormatRead, status_code=status.HTTP_201_CREATED)
async def create_show_format(
    payload: ShowFormatCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ShowFormatRead:
    show_format = await service.create_show_format(db, payload)
    result = ShowFormatRead.model_validate(show_format)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="show_format.created",
        entity_type="ShowFormat",
        entity_id=show_format.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[ShowFormatRead])
async def list_show_formats(
    active_only: bool = True,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[ShowFormatRead]:
    formats = await service.list_show_formats(db, active_only=active_only)
    return [ShowFormatRead.model_validate(f) for f in formats]


@router.get("/{format_id}", response_model=ShowFormatRead)
async def get_show_format(
    format_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> ShowFormatRead:
    show_format = await service.get_show_format(db, format_id)
    if show_format is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show format not found")
    return ShowFormatRead.model_validate(show_format)


@router.get("/{format_id}/history", response_model=list[ShowFormatRead])
async def get_show_format_history(
    format_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[ShowFormatRead]:
    history = await service.get_version_history(db, format_id)
    if not history:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show format not found")
    return [ShowFormatRead.model_validate(f) for f in history]


@router.patch("/{format_id}", response_model=ShowFormatRead)
async def update_show_format(
    format_id: UUID,
    payload: ShowFormatUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> ShowFormatRead:
    current = await service.get_show_format(db, format_id)
    if current is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show format not found")
    before = ShowFormatRead.model_validate(current).model_dump(mode="json")

    new_version = await service.update_show_format(db, current, payload)
    result = ShowFormatRead.model_validate(new_version)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="show_format.updated",
        entity_type="ShowFormat",
        entity_id=new_version.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{format_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_show_format(
    format_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_manage),
) -> None:
    show_format = await service.get_show_format(db, format_id)
    if show_format is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show format not found")
    before = ShowFormatRead.model_validate(show_format).model_dump(mode="json")

    await service.deactivate_show_format(db, show_format)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="show_format.deactivated",
        entity_type="ShowFormat",
        entity_id=show_format.id,
        before=before,
    )
