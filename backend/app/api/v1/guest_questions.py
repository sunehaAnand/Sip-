from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.integrations.f1_sso import KeycloakUser
from app.integrations.f5_audit import write_audit_log
from app.schemas.guest_question import (
    GuestQuestionCreate,
    GuestQuestionRead,
    GuestQuestionUpdate,
)
from app.services import guest_profile as profile_service
from app.services import guest_question as service

router = APIRouter(prefix="/guests/{guest_id}/questions", tags=["guest-questions"])

# Same M07 ownership as the GuestProfile CRUD this is nested under.
_can_write = require_roles("guest_manager", "production_manager")
_can_read = require_roles("guest_manager", "production_manager", "content_lead")


async def _get_guest_or_404(db: AsyncSession, guest_id: UUID):
    guest = await profile_service.get_guest_profile(db, guest_id)
    if guest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")
    return guest


async def _get_question_or_404(db: AsyncSession, guest_id: UUID, question_id: UUID):
    question = await service.get_guest_question(db, question_id)
    if question is None or question.guest_profile_id != guest_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question


@router.post("", response_model=GuestQuestionRead, status_code=status.HTTP_201_CREATED)
async def create_guest_question(
    guest_id: UUID,
    payload: GuestQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> GuestQuestionRead:
    await _get_guest_or_404(db, guest_id)

    question = await service.create_guest_question(
        db, guest_profile_id=guest_id, payload=payload, created_by=current_user.sub
    )
    result = GuestQuestionRead.model_validate(question)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="guest_question.created",
        entity_type="GuestQuestion",
        entity_id=question.id,
        after=result.model_dump(mode="json"),
    )
    return result


@router.get("", response_model=list[GuestQuestionRead])
async def list_guest_questions(
    guest_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> list[GuestQuestionRead]:
    await _get_guest_or_404(db, guest_id)
    questions = await service.list_guest_questions(db, guest_id)
    return [GuestQuestionRead.model_validate(q) for q in questions]


@router.get("/{question_id}", response_model=GuestQuestionRead)
async def get_guest_question(
    guest_id: UUID,
    question_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_read),
) -> GuestQuestionRead:
    await _get_guest_or_404(db, guest_id)
    question = await _get_question_or_404(db, guest_id, question_id)
    return GuestQuestionRead.model_validate(question)


@router.patch("/{question_id}", response_model=GuestQuestionRead)
async def update_guest_question(
    guest_id: UUID,
    question_id: UUID,
    payload: GuestQuestionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> GuestQuestionRead:
    await _get_guest_or_404(db, guest_id)
    question = await _get_question_or_404(db, guest_id, question_id)
    before = GuestQuestionRead.model_validate(question).model_dump(mode="json")

    updated = await service.update_guest_question(db, question, payload)
    result = GuestQuestionRead.model_validate(updated)
    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="guest_question.updated",
        entity_type="GuestQuestion",
        entity_id=updated.id,
        before=before,
        after=result.model_dump(mode="json"),
    )
    return result


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_guest_question(
    guest_id: UUID,
    question_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: KeycloakUser = Depends(_can_write),
) -> None:
    await _get_guest_or_404(db, guest_id)
    question = await _get_question_or_404(db, guest_id, question_id)
    before = GuestQuestionRead.model_validate(question).model_dump(mode="json")

    await service.delete_guest_question(db, question)

    await write_audit_log(
        db,
        actor_sub=current_user.sub,
        action="guest_question.deleted",
        entity_type="GuestQuestion",
        entity_id=question_id,
        before=before,
    )
