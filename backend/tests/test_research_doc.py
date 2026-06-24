from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat
from app.services.research_doc import (
    download_research_doc_content,
    list_research_docs,
    upload_new_version,
    upload_research_doc,
)


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Research Doc Test Source {uuid4()}",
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
        external_id=f"research-doc-item-{uuid4()}",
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
async def test_upload_research_doc_stores_real_content_in_f3(db_session) -> None:
    brief = await _make_show_brief(db_session)

    doc = await upload_research_doc(
        db_session,
        show_brief_id=brief.id,
        title="Budget Background",
        file_name="background.pdf",
        content_type="application/pdf",
        content=b"%PDF-1.4 fake content",
        uploaded_by="researcher-1",
    )
    await db_session.commit()

    assert doc.version == 1
    assert doc.is_latest is True
    assert doc.supersedes_id is None

    downloaded = await download_research_doc_content(doc)
    assert downloaded == b"%PDF-1.4 fake content"


@pytest.mark.asyncio
async def test_new_version_never_overwrites_and_flips_is_latest(db_session) -> None:
    brief = await _make_show_brief(db_session)

    v1 = await upload_research_doc(
        db_session,
        show_brief_id=brief.id,
        title="Budget Background",
        file_name="background_v1.pdf",
        content_type="application/pdf",
        content=b"version one content",
        uploaded_by="researcher-1",
    )
    await db_session.commit()

    v2 = await upload_new_version(
        db_session,
        v1,
        file_name="background_v2.pdf",
        content_type="application/pdf",
        content=b"version two content",
        uploaded_by="researcher-2",
    )
    await db_session.commit()

    assert v2.version == 2
    assert v2.supersedes_id == v1.id
    assert v2.is_latest is True
    assert v1.is_latest is False

    # the old version's file still exists, untouched, at its own key
    v1_content = await download_research_doc_content(v1)
    assert v1_content == b"version one content"
    v2_content = await download_research_doc_content(v2)
    assert v2_content == b"version two content"

    latest_docs = await list_research_docs(db_session, brief.id)
    assert len(latest_docs) == 1
    assert latest_docs[0].id == v2.id


@pytest.mark.asyncio
async def test_cannot_version_a_non_latest_doc(db_session) -> None:
    brief = await _make_show_brief(db_session)

    v1 = await upload_research_doc(
        db_session,
        show_brief_id=brief.id,
        title="Budget Background",
        file_name="background_v1.pdf",
        content_type="application/pdf",
        content=b"version one",
        uploaded_by="researcher-1",
    )
    await db_session.commit()

    await upload_new_version(
        db_session,
        v1,
        file_name="background_v2.pdf",
        content_type="application/pdf",
        content=b"version two",
        uploaded_by="researcher-2",
    )
    await db_session.commit()

    with pytest.raises(ValueError, match="not the latest version"):
        await upload_new_version(
            db_session,
            v1,
            file_name="background_v3_attempt.pdf",
            content_type="application/pdf",
            content=b"stale attempt",
            uploaded_by="researcher-1",
        )
