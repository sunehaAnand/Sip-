from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.core.config import settings
from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.models.show_brief import ShowBrief, ShowBriefStatus
from app.models.show_format import ShowFormat


async def _make_show_brief(db_session) -> ShowBrief:
    source = IntelligenceSource(
        name=f"Metabase Embed Test Source {uuid4()}",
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
        external_id=f"metabase-embed-item-{uuid4()}",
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
    await db_session.commit()
    return brief


@pytest.mark.asyncio
async def test_analytics_lead_gets_a_signed_embed_url(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "metabase_secret_key", "test-secret")
    brief = await _make_show_brief(db_session)
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/analytics/embed-url")

    assert resp.status_code == 200
    assert resp.json()["embed_url"].startswith(settings.metabase_site_url)
    assert "expires_at" in resp.json()


@pytest.mark.asyncio
async def test_distribution_lead_can_also_read(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "metabase_secret_key", "test-secret")
    brief = await _make_show_brief(db_session)
    set_current_user("dist-1", {"distribution_lead"})

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/analytics/embed-url")

    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_returns_503_when_metabase_not_configured(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "metabase_secret_key", "")
    brief = await _make_show_brief(db_session)
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/analytics/embed-url")

    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_returns_404_for_nonexistent_brief(
    async_client, set_current_user, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "metabase_secret_key", "test-secret")
    set_current_user("analytics-1", {"analytics_lead"})

    resp = await async_client.get(f"/api/v1/show-briefs/{uuid4()}/analytics/embed-url")

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_access(
    async_client, db_session, set_current_user, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "metabase_secret_key", "test-secret")
    brief = await _make_show_brief(db_session)
    set_current_user("anchor-1", {"anchor"})

    resp = await async_client.get(f"/api/v1/show-briefs/{brief.id}/analytics/embed-url")

    assert resp.status_code == 403
