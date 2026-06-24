from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.crew_assignment import CrewAssignment
from app.schemas.crew_assignment import CrewAssignmentCreate, CrewAssignmentUpdate
from app.services import preproduction_notifications


class CrewConflictError(Exception):
    pass


async def get_crew_assignment(db: AsyncSession, assignment_id: UUID) -> CrewAssignment | None:
    return await db.get(CrewAssignment, assignment_id)


async def list_crew_assignments(db: AsyncSession, show_brief_id: UUID) -> list[CrewAssignment]:
    result = await db.execute(
        select(CrewAssignment)
        .where(CrewAssignment.show_brief_id == show_brief_id)
        .order_by(CrewAssignment.call_time)
    )
    return list(result.scalars().all())


async def _find_conflict(
    db: AsyncSession,
    *,
    crew_member_name: str,
    call_time: datetime,
    wrap_time: datetime,
    exclude_id: UUID | None = None,
) -> CrewAssignment | None:
    """Same crew member, overlapping [call_time, wrap_time] window, across
    any assignment on any show. Double-booking a person during a live
    shoot is exactly the failure mode CLAUDE.md §10 calls "unforgivable"
    for equipment — same principle, applied to people.
    """
    stmt = select(CrewAssignment).where(
        CrewAssignment.crew_member_name.ilike(crew_member_name.strip()),
        CrewAssignment.call_time < wrap_time,
        CrewAssignment.wrap_time > call_time,
    )
    if exclude_id is not None:
        stmt = stmt.where(CrewAssignment.id != exclude_id)
    return await db.scalar(stmt)


def _conflict_message(name: str, conflict: CrewAssignment) -> str:
    return (
        f"{name} is already booked from {conflict.call_time} to {conflict.wrap_time} "
        f"(assignment {conflict.id}) — overlaps the requested window"
    )


async def create_crew_assignment(
    db: AsyncSession, *, show_brief_id: UUID, payload: CrewAssignmentCreate, created_by: str
) -> CrewAssignment:
    conflict = await _find_conflict(
        db,
        crew_member_name=payload.crew_member_name,
        call_time=payload.call_time,
        wrap_time=payload.wrap_time,
    )
    if conflict is not None:
        raise CrewConflictError(_conflict_message(payload.crew_member_name, conflict))

    assignment = CrewAssignment(
        show_brief_id=show_brief_id, created_by=created_by, **payload.model_dump()
    )
    db.add(assignment)
    await db.flush()
    await db.refresh(assignment)

    await preproduction_notifications.notify_crew_assigned(assignment)
    return assignment


async def update_crew_assignment(
    db: AsyncSession, assignment: CrewAssignment, payload: CrewAssignmentUpdate
) -> CrewAssignment:
    updates = payload.model_dump(exclude_unset=True)

    if "crew_member_name" in updates or "call_time" in updates or "wrap_time" in updates:
        name = updates.get("crew_member_name", assignment.crew_member_name)
        call_time = updates.get("call_time", assignment.call_time)
        wrap_time = updates.get("wrap_time", assignment.wrap_time)
        conflict = await _find_conflict(
            db,
            crew_member_name=name,
            call_time=call_time,
            wrap_time=wrap_time,
            exclude_id=assignment.id,
        )
        if conflict is not None:
            raise CrewConflictError(_conflict_message(name, conflict))

    for field, value in updates.items():
        setattr(assignment, field, value)
    await db.flush()
    await db.refresh(assignment)
    return assignment


async def delete_crew_assignment(db: AsyncSession, assignment: CrewAssignment) -> None:
    await db.delete(assignment)
    await db.flush()
