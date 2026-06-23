from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.db.session import get_db
from app.schemas.intelligence_source import (
    IntelligenceSourceCreate,
    IntelligenceSourceRead,
    IntelligenceSourceUpdate,
)
from app.services import intelligence_source as service

router = APIRouter(prefix="/intelligence-sources", tags=["intelligence-sources"])

_can_manage = require_roles("content_lead", "research_lead")


@router.post("", response_model=IntelligenceSourceRead, status_code=status.HTTP_201_CREATED)
async def create_intelligence_source(
    payload: IntelligenceSourceCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> IntelligenceSourceRead:
    source = await service.create_source(db, payload)
    return IntelligenceSourceRead.model_validate(source)


@router.get("", response_model=list[IntelligenceSourceRead])
async def list_intelligence_sources(
    active_only: bool = False,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> list[IntelligenceSourceRead]:
    sources = await service.list_sources(db, active_only=active_only)
    return [IntelligenceSourceRead.model_validate(s) for s in sources]


@router.get("/{source_id}", response_model=IntelligenceSourceRead)
async def get_intelligence_source(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> IntelligenceSourceRead:
    source = await service.get_source(db, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    return IntelligenceSourceRead.model_validate(source)


@router.patch("/{source_id}", response_model=IntelligenceSourceRead)
async def update_intelligence_source(
    source_id: UUID,
    payload: IntelligenceSourceUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> IntelligenceSourceRead:
    source = await service.get_source(db, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    source = await service.update_source(db, source, payload)
    return IntelligenceSourceRead.model_validate(source)


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_intelligence_source(
    source_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_can_manage),
) -> None:
    source = await service.get_source(db, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    await service.delete_source(db, source)
