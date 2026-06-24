from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guest_question import GuestQuestion
from app.schemas.guest_question import GuestQuestionCreate, GuestQuestionUpdate


async def get_guest_question(db: AsyncSession, question_id: UUID) -> GuestQuestion | None:
    return await db.get(GuestQuestion, question_id)


async def list_guest_questions(db: AsyncSession, guest_profile_id: UUID) -> list[GuestQuestion]:
    result = await db.execute(
        select(GuestQuestion)
        .where(GuestQuestion.guest_profile_id == guest_profile_id)
        .order_by(GuestQuestion.category, GuestQuestion.order_index)
    )
    return list(result.scalars().all())


async def create_guest_question(
    db: AsyncSession, *, guest_profile_id: UUID, payload: GuestQuestionCreate, created_by: str
) -> GuestQuestion:
    question = GuestQuestion(
        guest_profile_id=guest_profile_id, created_by=created_by, **payload.model_dump()
    )
    db.add(question)
    await db.flush()
    await db.refresh(question)
    return question


async def update_guest_question(
    db: AsyncSession, question: GuestQuestion, payload: GuestQuestionUpdate
) -> GuestQuestion:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(question, field, value)
    await db.flush()
    await db.refresh(question)
    return question


async def delete_guest_question(db: AsyncSession, question: GuestQuestion) -> None:
    await db.delete(question)
    await db.flush()
