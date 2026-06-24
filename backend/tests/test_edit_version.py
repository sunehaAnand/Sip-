from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.edit_version import EditLevel
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.edit_version import (
    STAGE_ORDER,
    advance_or_revise_edit_version,
    create_initial_edit_version,
    download_edit_version_content,
    list_edit_versions,
    sign_off_edit_version,
)


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Edit Version Test Source {uuid4()}",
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
        external_id=f"edit-version-item-{uuid4()}",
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
async def test_create_initial_edit_version_starts_at_raw(db_session) -> None:
    brief = await _make_show_brief(db_session)

    version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="cut1.mp4",
        content_type="video/mp4",
        content=b"fake raw footage bytes",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    assert version.level.value == "raw"
    assert version.version == 1
    assert version.diff_metadata is None
    assert version.signed_off_by is None

    downloaded = await download_edit_version_content(version)
    assert downloaded == b"fake raw footage bytes"


@pytest.mark.asyncio
async def test_cannot_create_second_initial_version(db_session) -> None:
    brief = await _make_show_brief(db_session)
    await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="cut1.mp4",
        content_type="video/mp4",
        content=b"v1",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="already has an edit version"):
        await create_initial_edit_version(
            db_session,
            show_brief_id=brief.id,
            file_name="cut1-again.mp4",
            content_type="video/mp4",
            content=b"v1-again",
            uploaded_by="editor-1",
        )


@pytest.mark.asyncio
async def test_revision_within_same_level_preserves_diff_metadata(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="cut1.mp4",
        content_type="video/mp4",
        content=b"v1",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    v2 = await advance_or_revise_edit_version(
        db_session,
        v1,
        file_name="cut2.mp4",
        content_type="video/mp4",
        content=b"v2",
        level=v1.level,
        diff_metadata={"notes": "trimmed dead air at the top"},
        uploaded_by="editor-2",
    )
    await db_session.commit()

    assert v2.level == v1.level
    assert v2.version == 2
    assert v2.supersedes_id == v1.id
    assert v1.is_latest is False
    assert v2.diff_metadata == {"notes": "trimmed dead air at the top"}


@pytest.mark.asyncio
async def test_cannot_skip_a_level(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="cut1.mp4",
        content_type="video/mp4",
        content=b"v1",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="only a revision"):
        await advance_or_revise_edit_version(
            db_session,
            v1,
            file_name="skip.mp4",
            content_type="video/mp4",
            content=b"skip",
            level=STAGE_ORDER[2],  # raw -> fine, skipping rough
            diff_metadata=None,
            uploaded_by="editor-1",
        )


@pytest.mark.asyncio
async def test_master_has_no_next_level_but_allows_revision(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="v1.mp4",
        content_type="video/mp4",
        content=b"v1",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    for level in STAGE_ORDER[1:]:
        version = await advance_or_revise_edit_version(
            db_session,
            version,
            file_name=f"{level.value}.mp4",
            content_type="video/mp4",
            content=f"content at {level.value}".encode(),
            level=level,
            diff_metadata=None,
            uploaded_by="editor-1",
        )
        await db_session.commit()

    assert version.level.value == "master"

    # revision within master is allowed
    revised_master = await advance_or_revise_edit_version(
        db_session,
        version,
        file_name="master-v2.mp4",
        content_type="video/mp4",
        content=b"master fixed",
        level=EditLevel.MASTER,
        diff_metadata={"notes": "fixed audio sync"},
        uploaded_by="editor-1",
    )
    await db_session.commit()
    assert revised_master.level.value == "master"
    assert revised_master.version == 5  # raw, rough, fine, master, master-revision


@pytest.mark.asyncio
async def test_cannot_advance_a_stale_version(db_session) -> None:
    brief = await _make_show_brief(db_session)
    v1 = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="v1.mp4",
        content_type="video/mp4",
        content=b"v1",
        uploaded_by="editor-1",
    )
    await db_session.commit()
    await advance_or_revise_edit_version(
        db_session,
        v1,
        file_name="v2.mp4",
        content_type="video/mp4",
        content=b"v2",
        level=STAGE_ORDER[1],
        diff_metadata=None,
        uploaded_by="editor-1",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="not the latest version"):
        await advance_or_revise_edit_version(
            db_session,
            v1,
            file_name="stale.mp4",
            content_type="video/mp4",
            content=b"stale",
            level=STAGE_ORDER[1],
            diff_metadata=None,
            uploaded_by="editor-1",
        )


@pytest.mark.asyncio
async def test_sign_off_sets_signed_off_fields(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="v1.mp4",
        content_type="video/mp4",
        content=b"v1",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    signed = await sign_off_edit_version(db_session, version, signed_off_by="exec-1")
    await db_session.commit()

    assert signed.signed_off_by == "exec-1"
    assert signed.signed_off_at is not None


@pytest.mark.asyncio
async def test_full_raw_to_master_history_preserved(db_session) -> None:
    brief = await _make_show_brief(db_session)
    version = await create_initial_edit_version(
        db_session,
        show_brief_id=brief.id,
        file_name="raw.mp4",
        content_type="video/mp4",
        content=b"raw footage",
        uploaded_by="editor-1",
    )
    await db_session.commit()

    for level in STAGE_ORDER[1:]:
        version = await advance_or_revise_edit_version(
            db_session,
            version,
            file_name=f"{level.value}.mp4",
            content_type="video/mp4",
            content=f"content at {level.value}".encode(),
            level=level,
            diff_metadata={"notes": f"advanced to {level.value}"},
            uploaded_by="editor-1",
        )
        await db_session.commit()

    versions = await list_edit_versions(db_session, brief.id)
    assert [v.level.value for v in versions] == [s.value for s in STAGE_ORDER]
    assert [v.version for v in versions] == list(range(1, len(STAGE_ORDER) + 1))
    assert versions[0].diff_metadata is None
    assert all(v.diff_metadata is not None for v in versions[1:])
