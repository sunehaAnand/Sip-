from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.integrations.f5_audit import AuditLogEntry
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.publish_job import PublishJob, PublishJobStatus
from app.models.publish_target import Platform, PublishTarget
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _audit_entries_for(db_session, entity_id) -> list[AuditLogEntry]:
    result = await db_session.execute(
        select(AuditLogEntry)
        .where(AuditLogEntry.entity_id == str(entity_id))
        .order_by(AuditLogEntry.created_at)
    )
    return list(result.scalars().all())


async def _make_job(db_session, *, status=PublishJobStatus.PUBLISHING) -> PublishJob:
    source = IntelligenceSource(
        name=f"Webhook Test Source {uuid4()}",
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
        external_id=f"webhook-item-{uuid4()}",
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
        status=ShowBriefStatus.APPROVED,
        created_by="test-user",
    )
    db_session.add(brief)
    await db_session.flush()

    target = PublishTarget(
        name=f"Target {uuid4()}",
        platform=Platform.YOUTUBE,
        account_identifier=f"UC{uuid4()}",
        credential_vault_ref="secretsmanager:sip/x",
        active=True,
    )
    db_session.add(target)
    await db_session.flush()

    job = PublishJob(
        show_brief_id=brief.id,
        publish_target_id=target.id,
        version_file_ref="s3://sip-files/masters/ep1-master.mp4",
        justification="x",
        status=status,
    )
    db_session.add(job)
    await db_session.commit()
    return job


@pytest.mark.asyncio
async def test_missing_secret_header_returns_401(async_client, db_session, monkeypatch) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "topsecret")
    job = await _make_job(db_session)

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{job.id}/webhook",
        json={"status": "published", "external_ref": "yt-1"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_wrong_secret_returns_401(async_client, db_session, monkeypatch) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "topsecret")
    job = await _make_job(db_session)

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{job.id}/webhook",
        json={"status": "published", "external_ref": "yt-1"},
        headers={"X-Publish-Webhook-Secret": "wrong"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_secret_not_configured_refuses_everything(
    async_client, db_session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "")
    job = await _make_job(db_session)

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{job.id}/webhook",
        json={"status": "published", "external_ref": "yt-1"},
        headers={"X-Publish-Webhook-Secret": ""},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_webhook_marks_published_while_publishing(
    async_client, db_session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "topsecret")
    job = await _make_job(db_session)

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{job.id}/webhook",
        json={"status": "published", "external_ref": "yt-999"},
        headers={"X-Publish-Webhook-Secret": "topsecret"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "published"
    assert resp.json()["external_ref"] == "yt-999"

    audit_entries = await _audit_entries_for(db_session, job.id)
    assert [e.action for e in audit_entries] == ["publish_job.published_via_webhook"]
    assert audit_entries[0].actor_sub == "system:publish-webhook"


@pytest.mark.asyncio
async def test_webhook_marks_failed_while_publishing(
    async_client, db_session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "topsecret")
    job = await _make_job(db_session)

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{job.id}/webhook",
        json={"status": "failed", "error": "platform rejected the upload downstream"},
        headers={"X-Publish-Webhook-Secret": "topsecret"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "failed"
    assert resp.json()["last_error"] == "platform rejected the upload downstream"


@pytest.mark.asyncio
async def test_webhook_on_terminal_job_returns_409(
    async_client, db_session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "topsecret")
    job = await _make_job(db_session, status=PublishJobStatus.PUBLISHED)

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{job.id}/webhook",
        json={"status": "published", "external_ref": "late-update"},
        headers={"X-Publish-Webhook-Secret": "topsecret"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_webhook_for_nonexistent_job_returns_404(
    async_client, db_session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "publish_webhook_secret", "topsecret")

    resp = await async_client.post(
        f"/api/v1/publish-jobs/{uuid4()}/webhook",
        json={"status": "published", "external_ref": "yt-1"},
        headers={"X-Publish-Webhook-Secret": "topsecret"},
    )
    assert resp.status_code == 404
