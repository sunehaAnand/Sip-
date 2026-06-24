from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.crew_assignment import (
    CrewAssignmentCreate,
    CrewAssignmentRead,
    CrewAssignmentUpdate,
)
from app.services import crew_assignment as service
from app.services import show_brief as show_brief_service
from app.services.call_sheet import generate_call_sheet_pdf
from app.services.crew_assignment import CrewConflictError

router = APIRouter(prefix="/show-briefs/{brief_id}/crew", tags=["crew"])

# Same M07 pre-production ownership as the Script pipeline (POL-SIP-034):
# production_manager/executive_producer write, anchor gets read-only.
_can_write = require_roles("production_manager", "executive_producer")
_can_read = require_roles("production_manager", "executive_producer", "anchor")


async def _get_brief_or_404(db: AsyncSession, brief_id: UUID):
    brief = await show_brief_service.get_show_brief(db, brief_id)
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show brief not found")
    return brief


async def _get_assignment_or_404(db: AsyncSession, brief_id: UUID, assignment_id: UUID):
    assignment = await service.get_crew_assignment(db, assignment_id)
    if assignment is None or assignment.show_brief_id != brief_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Crew assignment not found"
        )
    return assignment


@router.post("", response_model=CrewAssignmentRead, status_code=status.HTTP_201_CREATED)
async def create_crew_assignment(
    brief_id: UUID,
    payload: CrewAssignmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> CrewAssignmentRead:
    await _get_brief_or_404(db, brief_id)

    try:
        assignment = await service.create_crew_assignment(
            db, show_brief_id=brief_id, payload=payload, created_by=current_user.sub
        )
    except CrewConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = CrewAssignmentRead.model_validate(assignment)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="crew_assignment.created",
        entity_type="CrewAssignment",
        entity_id=assignment.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[CrewAssignmentRead])
async def list_crew_assignments(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[CrewAssignmentRead]:
    await _get_brief_or_404(db, brief_id)
    assignments = await service.list_crew_assignments(db, brief_id)
    return [CrewAssignmentRead.model_validate(a) for a in assignments]


@router.get("/call-sheet")
async def get_call_sheet_pdf(
    brief_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> Response:
    brief = await _get_brief_or_404(db, brief_id)
    assignments = await service.list_crew_assignments(db, brief_id)
    pdf_bytes = generate_call_sheet_pdf(brief, assignments)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="call-sheet-{brief_id}.pdf"'},
    )


@router.get("/{assignment_id}", response_model=CrewAssignmentRead)
async def get_crew_assignment(
    brief_id: UUID,
    assignment_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> CrewAssignmentRead:
    await _get_brief_or_404(db, brief_id)
    assignment = await _get_assignment_or_404(db, brief_id, assignment_id)
    return CrewAssignmentRead.model_validate(assignment)


@router.patch("/{assignment_id}", response_model=CrewAssignmentRead)
async def update_crew_assignment(
    brief_id: UUID,
    assignment_id: UUID,
    payload: CrewAssignmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> CrewAssignmentRead:
    await _get_brief_or_404(db, brief_id)
    assignment = await _get_assignment_or_404(db, brief_id, assignment_id)
    before = CrewAssignmentRead.model_validate(assignment).model_dump(mode="json")

    try:
        updated = await service.update_crew_assignment(db, assignment, payload)
    except CrewConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    result = CrewAssignmentRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="crew_assignment.updated",
        entity_type="CrewAssignment",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_crew_assignment(
    brief_id: UUID,
    assignment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> None:
    await _get_brief_or_404(db, brief_id)
    assignment = await _get_assignment_or_404(db, brief_id, assignment_id)
    before = CrewAssignmentRead.model_validate(assignment).model_dump(mode="json")

    await service.delete_crew_assignment(db, assignment)

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="crew_assignment.deleted",
        entity_type="CrewAssignment",
        entity_id=assignment_id,
        before=before,
    )
