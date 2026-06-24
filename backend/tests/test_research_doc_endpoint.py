from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Research Doc Endpoint Test Source {uuid4()}",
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
        external_id=f"research-doc-endpoint-item-{uuid4()}",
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
async def test_upload_list_get_download_round_trip(async_client, db_session) -> None:
    brief = await _make_show_brief(db_session)

    upload_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/research-docs",
        data={"title": "Budget Background"},
        files={"file": ("background.pdf", b"%PDF-1.4 fake content", "application/pdf")},
    )
    assert upload_resp.status_code == 201
    doc = upload_resp.json()
    assert doc["version"] == 1
    assert doc["is_latest"] is True
    assert doc["uploaded_by"] == "test-user"

    list_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/research-docs")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    get_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/research-docs/{doc['id']}"
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Budget Background"

    download_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/research-docs/{doc['id']}/download"
    )
    assert download_resp.status_code == 200
    assert download_resp.content == b"%PDF-1.4 fake content"
    assert "background.pdf" in download_resp.headers["content-disposition"]

    audit_entries = await _audit_entries_for(db_session, doc["id"])
    assert audit_entries[0].action == "research_doc.uploaded"
    assert audit_entries[0].actor_sub == "test-user"


@pytest.mark.asyncio
async def test_new_version_endpoint_supersedes_and_audits(async_client, db_session) -> None:
    brief = await _make_show_brief(db_session)

    upload_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/research-docs",
        data={"title": "Budget Background"},
        files={"file": ("v1.pdf", b"v1 content", "application/pdf")},
    )
    doc_v1 = upload_resp.json()

    version_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/research-docs/{doc_v1['id']}/versions",
        files={"file": ("v2.pdf", b"v2 content", "application/pdf")},
    )
    assert version_resp.status_code == 201
    doc_v2 = version_resp.json()
    assert doc_v2["version"] == 2
    assert doc_v2["supersedes_id"] == doc_v1["id"]

    list_resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/research-docs")
    assert len(list_resp.json()) == 1
    assert list_resp.json()[0]["id"] == doc_v2["id"]

    v1_get_resp = await async_client.get(
        f"/api/v1/show-briefs/{brief.id}/research-docs/{doc_v1['id']}"
    )
    assert v1_get_resp.json()["is_latest"] is False

    audit_entries = await _audit_entries_for(db_session, doc_v2["id"])
    assert audit_entries[0].action == "research_doc.new_version"
    assert audit_entries[0].before["id"] == doc_v1["id"]


@pytest.mark.asyncio
async def test_versioning_a_stale_doc_returns_409(async_client, db_session) -> None:
    brief = await _make_show_brief(db_session)

    upload_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/research-docs",
        data={"title": "Budget Background"},
        files={"file": ("v1.pdf", b"v1 content", "application/pdf")},
    )
    doc_v1 = upload_resp.json()

    await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/research-docs/{doc_v1['id']}/versions",
        files={"file": ("v2.pdf", b"v2 content", "application/pdf")},
    )

    stale_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief.id}/research-docs/{doc_v1['id']}/versions",
        files={"file": ("v3_attempt.pdf", b"stale", "application/pdf")},
    )
    assert stale_resp.status_code == 409


@pytest.mark.asyncio
async def test_unknown_brief_returns_404(async_client) -> None:
    resp = await async_client.get(f"/api/v1/show-briefs/{uuid4()}/research-docs")
    assert resp.status_code == 404
