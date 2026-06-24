import difflib
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.script import Script, ScriptStage

STAGE_ORDER = [
    ScriptStage.OUTLINE,
    ScriptStage.DRAFT1,
    ScriptStage.DRAFT2,
    ScriptStage.REVIEW,
    ScriptStage.APPROVAL,
    ScriptStage.FINAL,
    ScriptStage.LOCKED,
]


def _compute_diff(old_content: str, new_content: str, *, old_version: int, new_version: int) -> str:
    lines = difflib.unified_diff(
        old_content.splitlines(keepends=True),
        new_content.splitlines(keepends=True),
        fromfile=f"v{old_version}",
        tofile=f"v{new_version}",
    )
    return "".join(lines)


async def get_latest_script(db: AsyncSession, show_brief_id: UUID) -> Script | None:
    return await db.scalar(
        select(Script).where(Script.show_brief_id == show_brief_id, Script.is_latest.is_(True))
    )


async def get_script(db: AsyncSession, script_id: UUID) -> Script | None:
    return await db.get(Script, script_id)


async def list_script_versions(db: AsyncSession, show_brief_id: UUID) -> list[Script]:
    result = await db.execute(
        select(Script)
        .where(Script.show_brief_id == show_brief_id)
        .order_by(Script.version)
    )
    return list(result.scalars().all())


async def create_initial_script(
    db: AsyncSession, *, show_brief_id: UUID, content: str, author: str
) -> Script:
    existing = await get_latest_script(db, show_brief_id)
    if existing is not None:
        raise ValueError(
            f"ShowBrief {show_brief_id} already has a script (version {existing.version}); "
            "use the advance/revise endpoint instead"
        )

    script = Script(
        show_brief_id=show_brief_id,
        stage=STAGE_ORDER[0],
        content=content,
        diff=None,
        version=1,
        supersedes_id=None,
        is_latest=True,
        author=author,
    )
    db.add(script)
    await db.flush()
    await db.refresh(script)
    return script


async def advance_or_revise_script(
    db: AsyncSession,
    existing: Script,
    *,
    content: str,
    stage: ScriptStage,
    author: str,
) -> Script:
    """Append a new version. `stage` must be either the same stage as
    `existing` (a revision within that stage) or the very next stage in
    STAGE_ORDER (an advance) — never backward, never skipping a stage.
    """
    if not existing.is_latest:
        raise ValueError(
            f"Script {existing.id} is not the latest version "
            "(a newer version already exists) — fetch the latest one first"
        )
    if existing.stage is ScriptStage.LOCKED:
        raise ValueError(f"Script {existing.id} is locked; no further versions can be created")

    # existing.stage is never LOCKED here (checked above), so there's
    # always a next stage to compare against.
    current_idx = STAGE_ORDER.index(existing.stage)
    target_idx = STAGE_ORDER.index(stage)
    next_stage = STAGE_ORDER[current_idx + 1]
    if target_idx not in (current_idx, current_idx + 1):
        raise ValueError(
            f"Cannot move from {existing.stage.value} to {stage.value}: only a revision "
            f"of {existing.stage.value} or an advance to {next_stage.value} is allowed"
        )

    diff = _compute_diff(
        existing.content, content, old_version=existing.version, new_version=existing.version + 1
    )
    new_script = Script(
        show_brief_id=existing.show_brief_id,
        stage=stage,
        content=content,
        diff=diff,
        version=existing.version + 1,
        supersedes_id=existing.id,
        is_latest=True,
        author=author,
    )
    existing.is_latest = False
    db.add(new_script)
    await db.flush()
    await db.refresh(new_script)
    return new_script
