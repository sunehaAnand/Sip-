from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.script import (
    STAGE_ORDER,
    advance_or_revise_script,
    create_initial_script,
    list_script_versions,
)


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Script Test Source {uuid4()}",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    now = datetime.now(UTC)
    item = ContentItem(
        source_id=source.id,
        external_id=f"script-item-{uuid4()}",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)

    fmt = ShowFormat(
        name=f"Panel {uuid4()}",
        purpose="Multi-guest debate",
        format_type="panel_discussion",
        ideal_duration_min=20,
        ideal_duration_max=35,
        guest_count_min=3,
        guest_count_max=5,
        best_for="Controversial topics",
        segments=[{"name": "Intro", "duration_min": 2, "description": "Setup"}],
        version=1,
        active=True,
    )
    db_session.add(fmt)
    await db_session.flush()

    brief = ShowBrief(
        content_item_id=item.id,
        format_id=fmt.id,
        title="Tax Reform Brief",
        topic="Tax Reform",
        angle="Middle class impact",
        why_selected="x",
        why_now="x",
        why_important="x",
        what_impact="x",
        what_awareness="x",
        audience_profile="x",
        episode_number=1,
        status=ShowBriefStatus.DRAFT,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.commit()
    return brief


@pytest.mark.asyncio
async def test_create_initial_script_starts_at_outline(db_session) -> None:
    brief = await _make_show_brief(db_session)

    script = await create_initial_script(
        db_session, show_brief_id=brief.id, content="INTRO: welcome to the show", author="pm-1"
    )
    await db_session.commit()

    assert script.stage.value == "outline"
    assert script.version == 1
    assert script.diff is None
    assert script.is_latest is True


@pytest.mark.asyncio
async def test_cannot_create_second_initial_script(db_session) -> None:
    brief = await _make_show_brief(db_session)
    await create_initial_script(
        db_session, show_brief_id=brief.id, content="v1", author="pm-1"
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="already has a script"):
        await create_initial_script(
            db_session, show_brief_id=brief.id, content="v1-again", author="pm-1"
        )


@pytest.mark.asyncio
async def test_revision_within_same_stage_computes_diff(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_script(
        db_session, show_brief_id=brief.id, content="line one\nline two\n", author="pm-1"
    )
    await db_session.commit()

    v2 = await advance_or_revise_script(
        db_session,
        v1,
        content="line one\nline two changed\n",
        stage=v1.stage,
        author="pm-2",
    )
    await db_session.commit()

    assert v2.stage == v1.stage  # still outline — a revision, not an advance
    assert v2.version == 2
    assert v2.supersedes_id == v1.id
    assert v1.is_latest is False
    assert v2.is_latest is True
    assert "line two changed" in v2.diff
    assert "-line two" in v2.diff


@pytest.mark.asyncio
async def test_cannot_skip_a_stage(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_script(
        db_session, show_brief_id=brief.id, content="outline text", author="pm-1"
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="only a revision"):
        await advance_or_revise_script(
            db_session, v1, content="skipping ahead", stage=STAGE_ORDER[2], author="pm-1"
        )  # outline -> draft2, skipping draft1


@pytest.mark.asyncio
async def test_cannot_move_backward(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_script(
        db_session, show_brief_id=brief.id, content="outline text", author="pm-1"
    )
    await db_session.commit()
    v2 = await advance_or_revise_script(
        db_session, v1, content="draft1 text", stage=STAGE_ORDER[1], author="pm-1"
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="only a revision"):
        await advance_or_revise_script(
            db_session, v2, content="back to outline", stage=STAGE_ORDER[0], author="pm-1"
        )


@pytest.mark.asyncio
async def test_locked_script_rejects_further_versions(db_session) -> None:
    brief = await _make_show_brief(db_session)
    script = await create_initial_script(
        db_session, show_brief_id=brief.id, content="v1", author="pm-1"
    )
    await db_session.commit()

    for stage in STAGE_ORDER[1:]:
        script = await advance_or_revise_script(
            db_session, script, content=f"content at {stage.value}", stage=stage, author="pm-1"
        )
        await db_session.commit()

    assert script.stage.value == "locked"

    with pytest.raises(ValueError, match="is locked"):
        await advance_or_revise_script(
            db_session, script, content="trying to edit locked", stage=script.stage, author="pm-1"
        )


@pytest.mark.asyncio
async def test_cannot_advance_a_stale_version(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_script(
        db_session, show_brief_id=brief.id, content="v1", author="pm-1"
    )
    await db_session.commit()
    await advance_or_revise_script(
        db_session, v1, content="v2", stage=STAGE_ORDER[1], author="pm-1"
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="not the latest version"):
        await advance_or_revise_script(
            db_session, v1, content="stale attempt", stage=STAGE_ORDER[1], author="pm-1"
        )


@pytest.mark.asyncio
async def test_full_outline_to_locked_history_preserved(db_session) -> None:
    brief = await _make_show_brief(db_session)
    script = await create_initial_script(
        db_session, show_brief_id=brief.id, content="outline", author="pm-1"
    )
    await db_session.commit()

    for stage in STAGE_ORDER[1:]:
        script = await advance_or_revise_script(
            db_session, script, content=f"content at {stage.value}", stage=stage, author="pm-1"
        )
        await db_session.commit()

    versions = await list_script_versions(db_session, brief.id)
    assert [v.stage.value for v in versions] == [s.value for s in STAGE_ORDER]
    assert [v.version for v in versions] == list(range(1, len(STAGE_ORDER) + 1))
    assert versions[0].diff is None
    assert all(v.diff is not None for v in versions[1:])
