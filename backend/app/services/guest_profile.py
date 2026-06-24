from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guest_profile import GuestProfile
from app.schemas.guest_profile import GuestProfileCreate, GuestProfileUpdate


async def get_guest_profile(db: AsyncSession, guest_id: UUID) -> GuestProfile | None:
    return await db.get(GuestProfile, guest_id)


async def list_guest_profiles(db: AsyncSession) -> list[GuestProfile]:
    """All guest profiles, used both by full CRUD listing and by
    POL-SIP-027's recommendation engine.
    """
    result = await db.execute(select(GuestProfile).order_by(GuestProfile.name))
    return list(result.scalars().all())


async def create_guest_profile(db: AsyncSession, payload: GuestProfileCreate) -> GuestProfile:
    guest = GuestProfile(**payload.model_dump())
    db.add(guest)
    await db.flush()
    await db.refresh(guest)
    return guest


async def update_guest_profile(
    db: AsyncSession, guest: GuestProfile, payload: GuestProfileUpdate
) -> GuestProfile:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(guest, field, value)
    await db.flush()
    await db.refresh(guest)
    return guest


async def delete_guest_profile(db: AsyncSession, guest: GuestProfile) -> None:
    await db.delete(guest)
    await db.flush()
