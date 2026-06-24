from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_format import ShowFormat


async def _make_content_item(db_session) -> ContentItem:
    source = IntelligenceSource(
        name="Show Brief Test Source",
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
        external_id="brief-test-item",
        body="content body",
        published_at=now,
        ingested_at=now,
    )
    db_session.add(item)
    await db_session.commit()
    return item


async def _make_show_format(db_session) -> ShowFormat:
    show_format = ShowFormat(
        name="Panel Discussion",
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
    db_session.add(show_format)
    await db_session.commit()
    return show_format


def _payload(content_item_id: str, format_id: str, **overrides) -> dict:
    data = {
        "content_item_id": content_item_id,
        "format_id": format_id,
        "title": "Budget Battle: What It Means For You",
        "topic": "Union Budget 2026",
        "angle": "How the new tax slabs hit the middle class",
        "why_selected": "High public interest and direct financial impact",
        "why_now": "Budget was announced this week",
        "why_important": "Affects every taxpayer",
        "what_impact": "Viewers understand their new tax liability",
        "what_awareness": "Raises awareness of new compliance deadlines",
        "audience_profile": "Working professionals, 25-45",
        "episode_number": 42,
    }
    data.update(overrides)
    return data


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_create_show_brief_starts_as_draft(async_client, db_session) -> None:
    item = await _make_content_item(db_session)
    fmt = await _make_show_format(db_session)

    resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item.id), str(fmt.id))
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "draft"
    assert body["created_by"] == "test-user"
    assert body["episode_number"] == 42


@pytest.mark.asyncio
async def test_create_rejects_missing_content_item(async_client, db_session) -> None:
    fmt = await _make_show_format(db_session)
    missing_id = "00000000-0000-0000-0000-000000000000"

    resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(missing_id, str(fmt.id))
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_rejects_missing_format(async_client, db_session) -> None:
    item = await _make_content_item(db_session)
    missing_id = "00000000-0000-0000-0000-000000000000"

    resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item.id), missing_id)
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_submit_show_brief_starts_approval_workflow(async_client, db_session) -> None:
    item = await _make_content_item(db_session)
    fmt = await _make_show_format(db_session)

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]

    submit_resp = await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    assert submit_resp.status_code == 200
    stages = [s["stage"] for s in submit_resp.json()]
    assert stages == ["content", "editorial", "management"]
    assert all(s["status"] == "pending" for s in submit_resp.json())

    get_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert get_resp.json()["status"] == "pending_approval"
    # untouched fields carry over
    assert get_resp.json()["title"] == "Budget Battle: What It Means For You"


@pytest.mark.asyncio
async def test_delete_requires_draft_status(async_client, db_session) -> None:
    item = await _make_content_item(db_session)
    fmt = await _make_show_format(db_session)

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")

    delete_resp = await async_client.delete(f"/api/v1/show-briefs/{brief_id}")
    assert delete_resp.status_code == 409

    get_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert get_resp.status_code == 200  # still exists


@pytest.mark.asyncio
async def test_delete_draft_show_brief_succeeds(async_client, db_session) -> None:
    item = await _make_content_item(db_session)
    fmt = await _make_show_format(db_session)

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]

    delete_resp = await async_client.delete(f"/api/v1/show-briefs/{brief_id}")
    assert delete_resp.status_code == 204

    get_resp = await async_client.get(f"/api/v1/show-briefs/{brief_id}")
    assert get_resp.status_code == 404


async def _approve_through_all_stages(async_client, set_current_user, brief_id: str) -> None:
    """Drive a submitted brief to fully approved: content_lead clears stage
    1, executive_producer clears stages 2-3, matching real role ownership.
    """
    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")
    content_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/content/approve", json={}
    )
    assert content_resp.status_code == 200

    set_current_user("exec-1", {"executive_producer"})
    editorial_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/editorial/approve", json={}
    )
    assert editorial_resp.status_code == 200
    management_resp = await async_client.post(
        f"/api/v1/show-briefs/{brief_id}/approvals/management/approve", json={}
    )
    assert management_resp.status_code == 200
    set_current_user("test-user", {"content_lead"})


@pytest.mark.asyncio
async def test_list_show_briefs_filters_by_status_and_content_item(
    async_client, db_session, set_current_user
) -> None:
    item_a = await _make_content_item(db_session)
    fmt = await _make_show_format(db_session)

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item_a.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]
    await _approve_through_all_stages(async_client, set_current_user, brief_id)

    filtered_resp = await async_client.get(
        "/api/v1/show-briefs",
        params={"content_item_id": str(item_a.id), "status_filter": "approved"},
    )
    assert filtered_resp.status_code == 200
    ids = [b["id"] for b in filtered_resp.json()]
    assert brief_id in ids

    mismatched_resp = await async_client.get(
        "/api/v1/show-briefs",
        params={"content_item_id": str(item_a.id), "status_filter": "draft"},
    )
    assert brief_id not in [b["id"] for b in mismatched_resp.json()]


@pytest.mark.asyncio
async def test_create_and_submit_write_audit_entries(async_client, db_session) -> None:
    item = await _make_content_item(db_session)
    fmt = await _make_show_format(db_session)

    create_resp = await async_client.post(
        "/api/v1/show-briefs", json=_payload(str(item.id), str(fmt.id))
    )
    brief_id = create_resp.json()["id"]

    await async_client.post(f"/api/v1/show-briefs/{brief_id}/submit")

    entries = await _audit_entries_for(db_session, brief_id)
    actions = [e.action for e in entries]
    assert "show_brief.created" in actions
    assert "show_brief.submitted" in actions

    submit_entry = next(e for e in entries if e.action == "show_brief.submitted")
    assert submit_entry.after["status"] == "pending_approval"
    assert len(submit_entry.after["stages"]) == 3
