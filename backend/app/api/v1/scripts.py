from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.models.script import ScriptStage
from app.schemas.script import ScriptAdvanceRequest, ScriptCreateRequest, ScriptRead
from app.services import preproduction_notifications
from app.services import script as service
from app.services import show_brief as show_brief_service

router = APIRouter(prefix="/show-briefs/{brief_id}/scripts", tags=["scripts"])

# M07 pre-production is production_manager/executive_producer-owned per
# CLAUDE.md's role table; no separate "scriptwriter" role exists, so these
# two are the closest fit for authoring/advancing a script. anchor (whose
# CLAUDE.md scope explicitly includes "script review") gets read access
# but not write.
_can_write = require_roles("production_manager", "executive_producer")
_can_read = require_roles("production_manager", "executive_producer", "anchor")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_latest_or_404(db: AsyncSession, brief_id: UUID):
    script = await service.get_latest_script(db, brief_id)
    if script is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No script exists for this show brief"
        )
    return script


@router.post("", response_model=ScriptRead, status_code=status.HTTP_201_CREATED)
async def create_script(
    brief_id: UUID,
    payload: ScriptCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> ScriptRead:
    await _get_brief_or_404(db, brief_id)

    try:
        script = await service.create_initial_script(
            db, show_brief_id=brief_id, content=payload.content, author=current_user.sub
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = ScriptRead.model_validate(script)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="script.created",
        entity_type="Script",
        entity_id=script.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.post("/advance", response_model=ScriptRead)
async def advance_or_revise_script(
    brief_id: UUID,
    payload: ScriptAdvanceRequest,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> ScriptRead:
    brief = await _get_brief_or_404(db, brief_id)
    existing = await _get_latest_or_404(db, brief_id)
    before = ScriptRead.model_validate(existing).model_dump(mode="json")

    try:
        new_script = await service.advance_or_revise_script(
            db,
            existing,
            content=payload.content,
            stage=payload.stage,
            author=current_user.sub,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = ScriptRead.model_validate(new_script)
    action = "script.revised" if new_script.stage == existing.stage else "script.stage_advanced"
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action=action,
        entity_type="Script",
        entity_id=new_script.id,
        before=before,
        after=result.model_dump(mode="json"),
    )

    # Notify on the transition into final, not on every revision while
    # already there.
    if new_script.stage is ScriptStage.FINAL and existing.stage is not ScriptStage.FINAL:
        await preproduction_notifications.notify_script_ready(brief)
    return result


@router.get("", response_model=list[ScriptRead])
async def list_script_versions(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[ScriptRead]:
    await _get_brief_or_404(db, brief_id)
    versions = await service.list_script_versions(db, brief_id)
    return [ScriptRead.model_validate(v) for v in versions]


@router.get("/latest", response_model=ScriptRead)
async def get_latest_script(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> ScriptRead:
    await _get_brief_or_404(db, brief_id)
    script = await _get_latest_or_404(db, brief_id)
    return ScriptRead.model_validate(script)


@router.get("/{script_id}", response_model=ScriptRead)
async def get_script_version(
    brief_id: UUID,
    script_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> ScriptRead:
    await _get_brief_or_404(db, brief_id)
    script = await service.get_script(db, script_id)
    if script is None or script.show_brief_id != brief_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Script version not found"
        )
    return ScriptRead.model_validate(script)
