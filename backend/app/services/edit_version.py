from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations import f3_files
from app.models.edit_version import EditLevel, EditVersion

STAGE_ORDER = [EditLevel.RAW, EditLevel.ROUGH, EditLevel.FINE, EditLevel.MASTER]


def _object_key(show_brief_id: UUID, file_name: str) -> str:
    return f"edit-versions/{show_brief_id}/{uuid4()}_{file_name}"


async def get_edit_version(db: AsyncSession, version_id: UUID) -> EditVersion | None:
    return await db.get(EditVersion, version_id)


async def get_latest_edit_version(db: AsyncSession, show_brief_id: UUID) -> EditVersion | None:
    return await db.scalar(
        select(EditVersion).where(
            EditVersion.show_brief_id == show_brief_id, EditVersion.is_latest.is_(True)
        )
    )


async def list_edit_versions(db: AsyncSession, show_brief_id: UUID) -> list[EditVersion]:
    result = await db.execute(
        select(EditVersion)
        .where(EditVersion.show_brief_id == show_brief_id)
        .order_by(EditVersion.version)
    )
    return list(result.scalars().all())


async def create_initial_edit_version(
    db: AsyncSession,
    *,
    show_brief_id: UUID,
    file_name: str,
    content_type: str,
    content: bytes,
    uploaded_by: str,
) -> EditVersion:
    existing = await get_latest_edit_version(db, show_brief_id)
    if existing is not None:
        raise ValueError(
            f"ShowBrief {show_brief_id} already has an edit version (version "
            f"{existing.version}); use the advance endpoint instead"
        )

    key = await f3_files.upload_file(
        key=_object_key(show_brief_id, file_name), content=content, content_type=content_type
    )
    version = EditVersion(
        show_brief_id=show_brief_id,
        level=STAGE_ORDER[0],
        file_key=key,
        file_name=file_name,
        content_type=content_type,
        diff_metadata=None,
        version=1,
        supersedes_id=None,
        is_latest=True,
        uploaded_by=uploaded_by,
    )
    db.add(version)
    await db.flush()
    await db.refresh(version)
    return version


async def advance_or_revise_edit_version(
    db: AsyncSession,
    existing: EditVersion,
    *,
    file_name: str,
    content_type: str,
    content: bytes,
    level: EditLevel,
    diff_metadata: dict[str, Any] | None,
    uploaded_by: str,
) -> EditVersion:
    """Append a new version. `level` must be either the same level as
    `existing` (a revision) or the very next level in STAGE_ORDER (an
    advance) — never backward, never skipping. Same rule as Script
    (POL-SIP-034), applied to video files instead of text.
    """
    if not existing.is_latest:
        raise ValueError(
            f"EditVersion {existing.id} is not the latest version "
            "(a newer version already exists) — fetch the latest one first"
        )

    current_idx = STAGE_ORDER.index(existing.level)
    target_idx = STAGE_ORDER.index(level)
    has_next_level = current_idx + 1 < len(STAGE_ORDER)
    allowed_idxs = (current_idx, current_idx + 1) if has_next_level else (current_idx,)
    if target_idx not in allowed_idxs:
        if has_next_level:
            next_level = STAGE_ORDER[current_idx + 1]
            allowed_desc = (
                f"a revision of {existing.level.value} or an advance to {next_level.value}"
            )
        else:
            allowed_desc = f"a revision of {existing.level.value}"
        raise ValueError(
            f"Cannot move from {existing.level.value} to {level.value}: only {allowed_desc} "
            "is allowed"
        )

    key = await f3_files.upload_file(
        key=_object_key(existing.show_brief_id, file_name),
        content=content,
        content_type=content_type,
    )
    new_version = EditVersion(
        show_brief_id=existing.show_brief_id,
        level=level,
        file_key=key,
        file_name=file_name,
        content_type=content_type,
        diff_metadata=diff_metadata,
        version=existing.version + 1,
        supersedes_id=existing.id,
        is_latest=True,
        uploaded_by=uploaded_by,
    )
    existing.is_latest = False
    db.add(new_version)
    await db.flush()
    await db.refresh(new_version)
    return new_version


async def sign_off_edit_version(
    db: AsyncSession, version: EditVersion, *, signed_off_by: str
) -> EditVersion:
    version.signed_off_by = signed_off_by
    version.signed_off_at = datetime.now(UTC)
    await db.flush()
    await db.refresh(version)
    return version


async def download_edit_version_content(version: EditVersion) -> bytes:
    return await f3_files.download_file(key=version.file_key)
