from datetime import UTC, datetime, timedelta

import pytest

from app.models.content_item import ContentItem
from app.models.content_tag import ContentTag
from app.models.intelligence_source import IntelligenceSource, SourceType

_BASE_TIME = datetime(2026, 1, 1, tzinfo=UTC)


async def _make_source(
    db_session, name: str = "Search Test Source", *, source_type: SourceType = SourceType.RSS
) -> IntelligenceSource:
    source = IntelligenceSource(
        name=name,
        type=source_type,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()
    return source


async def _make_item(
    db_session,
    source: IntelligenceSource,
    *,
    external_id: str,
    title: str,
    body: str,
    minutes_offset: int,
) -> ContentItem:
    item = ContentItem(
        source_id=source.id,
        external_id=external_id,
        title=title,
        body=body,
        published_at=_BASE_TIME - timedelta(minutes=minutes_offset),
        ingested_at=_BASE_TIME,
    )
    db_session.add(item)
    await db_session.flush()
    return item


async def _tag_item(db_session, item: ContentItem, *, category: str, topic: str) -> None:
    tag = ContentTag(
        item_id=item.id,
        topic=topic,
        category=category,
        keywords=["a", "b", "c", "d", "e"],
        sentiment="neutral",
        target_audience="general",
        complexity="intermediate",
        evergreen_score=5,
        show_suitability_score=50,
    )
    db_session.add(tag)
    await db_session.flush()


@pytest.mark.asyncio
async def test_full_text_search_matches_body(async_client, db_session) -> None:
    source = await _make_source(db_session)
    await _make_item(
        db_session,
        source,
        external_id="fts-1",
        title="Energy news",
        body="Government announces renewable energy subsidies nationwide.",
        minutes_offset=0,
    )
    await _make_item(
        db_session,
        source,
        external_id="fts-2",
        title="Sports news",
        body="Local team wins championship match.",
        minutes_offset=1,
    )
    await db_session.commit()

    resp = await async_client.get(
        "/api/v1/content-items", params={"q": "renewable", "source_id": str(source.id)}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 1
    assert "Government" in body["items"][0]["body"]


@pytest.mark.asyncio
async def test_category_filter(async_client, db_session) -> None:
    source = await _make_source(db_session)
    energy_item = await _make_item(
        db_session, source, external_id="cat-1", title="A", body="Energy body", minutes_offset=0
    )
    sports_item = await _make_item(
        db_session, source, external_id="cat-2", title="B", body="Sports body", minutes_offset=1
    )
    await _tag_item(db_session, energy_item, category="Energy Policy", topic="Renewables")
    await _tag_item(db_session, sports_item, category="Sports", topic="Cricket")
    await db_session.commit()

    resp = await async_client.get(
        "/api/v1/content-items",
        params={"category": "Energy Policy", "source_id": str(source.id)},
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == str(energy_item.id)
    assert items[0]["category"] == "Energy Policy"


@pytest.mark.asyncio
async def test_date_range_filter(async_client, db_session) -> None:
    source = await _make_source(db_session)
    await _make_item(
        db_session, source, external_id="date-old", title="Old", body="old body", minutes_offset=100
    )
    recent = await _make_item(
        db_session,
        source,
        external_id="date-recent",
        title="Recent",
        body="recent body",
        minutes_offset=1,
    )
    await db_session.commit()

    resp = await async_client.get(
        "/api/v1/content-items",
        params={
            "source_id": str(source.id),
            "published_after": (_BASE_TIME - timedelta(minutes=10)).isoformat(),
        },
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == str(recent.id)


@pytest.mark.asyncio
async def test_source_filter(async_client, db_session) -> None:
    source_a = await _make_source(db_session, name="Source A")
    source_b = await _make_source(db_session, name="Source B")
    item_a = await _make_item(
        db_session, source_a, external_id="src-a", title="A", body="from source a", minutes_offset=0
    )
    await _make_item(
        db_session, source_b, external_id="src-b", title="B", body="from source b", minutes_offset=1
    )
    await db_session.commit()

    resp = await async_client.get(
        "/api/v1/content-items", params={"source_id": str(source_a.id)}
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == str(item_a.id)


@pytest.mark.asyncio
async def test_cursor_pagination_traverses_all_items_without_duplicates(
    async_client, db_session
) -> None:
    source = await _make_source(db_session)
    created_ids = []
    for i in range(5):
        item = await _make_item(
            db_session,
            source,
            external_id=f"page-{i}",
            title=f"Item {i}",
            body=f"body number {i}",
            minutes_offset=i,
        )
        created_ids.append(str(item.id))
    await db_session.commit()

    seen_ids: list[str] = []
    cursor = None
    for _ in range(10):  # safety bound against an infinite-loop bug
        params = {"limit": 2, "source_id": str(source.id)}
        if cursor:
            params["cursor"] = cursor
        resp = await async_client.get("/api/v1/content-items", params=params)
        assert resp.status_code == 200
        payload = resp.json()
        seen_ids.extend(item["id"] for item in payload["items"])
        cursor = payload["next_cursor"]
        if cursor is None:
            break

    assert len(seen_ids) == len(set(seen_ids)) == 5
    assert set(seen_ids) == set(created_ids)
    # newest (smallest minutes_offset) first
    assert seen_ids[0] == created_ids[0]
    assert seen_ids[-1] == created_ids[-1]


@pytest.mark.asyncio
async def test_invalid_cursor_returns_400(async_client) -> None:
    resp = await async_client.get("/api/v1/content-items", params={"cursor": "not-valid-base64!!"})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_mix_sources_interleaves_across_types(async_client, db_session) -> None:
    rss_source = await _make_source(db_session, name="RSS Source", source_type=SourceType.RSS)
    news_source = await _make_source(
        db_session, name="NewsAPI Source", source_type=SourceType.NEWS_API
    )
    # 5 fresh RSS items would fill a plain recency-ordered page of 4 on their
    # own — the balanced mode must still surface the NewsAPI items.
    for i in range(5):
        await _make_item(
            db_session,
            rss_source,
            external_id=f"rss-{i}",
            title=f"RSS {i}",
            body="rss body",
            minutes_offset=i,
        )
    for i in range(2):
        await _make_item(
            db_session,
            news_source,
            external_id=f"news-{i}",
            title=f"NewsAPI {i}",
            body="news body",
            minutes_offset=100 + i,  # much older than every RSS item
        )
    await db_session.commit()

    resp = await async_client.get(
        "/api/v1/content-items", params={"mix_sources": "true", "limit": 4}
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["next_cursor"] is None
    source_types = [item["source_type"] for item in payload["items"]]
    assert source_types.count("news_api") == 2
    assert source_types.count("rss") == 2


@pytest.mark.asyncio
async def test_mix_sources_rejects_cursor_and_source_id(async_client, db_session) -> None:
    source = await _make_source(db_session)
    await db_session.commit()

    resp = await async_client.get(
        "/api/v1/content-items",
        params={"mix_sources": "true", "source_id": str(source.id)},
    )
    assert resp.status_code == 400
