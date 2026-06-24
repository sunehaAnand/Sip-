from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guest_profile import GuestProfile


async def get_guest_profile(db: AsyncSession, guest_id: UUID) -> GuestProfile | None:
    return await db.get(GuestProfile, guest_id)


async def list_guest_profiles(db: AsyncSession) -> list[GuestProfile]:
    """All guest profiles. No CRUD/filtering here — that's POL-SIP-035's job;
    this is just enough read access for POL-SIP-027's recommendation engine.
    """
    result = await db.execute(select(GuestProfile).order_by(GuestProfile.name))
    return list(result.scalars().all())
