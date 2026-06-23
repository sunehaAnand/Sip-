import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.models.content_item import ContentItem
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.schemas.content_tag import ContentTagUpsert
from app.services.content_tag import get_content_tag, upsert_content_tag


async def _make_content_item(db_session) -> ContentItem:
    source = IntelligenceSource(
        name="Tag Test Source",
        type=SourceType.RSS,
        url="https://example.com/feed.xml",
        language="en",
        region="national",
        reliability_grade="A",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    item = ContentItem(
        source_id=source.id,
        external_id="tag-test-1",
        body="Some content body for tagging.",
        published_at=datetime.now(UTC),
        ingested_at=datetime.now(UTC),
    )
    db_session.add(item)
    await db_session.flush()
    await db_session.refresh(item)
    return item


def _payload(**overrides) -> ContentTagUpsert:
    data = {
        "topic": "Renewable Energy",
        "category": "Energy Policy",
        "keywords": ["solar", "policy", "grid", "subsidy", "renewable"],
        "sentiment": "positive",
        "target_audience": "general",
        "complexity": "intermediate",
        "evergreen_score": 7,
        "show_suitability_score": 80,
    }
    data.update(overrides)
    return ContentTagUpsert(**data)


@pytest.mark.asyncio
async def test_upsert_creates_tag_with_keywords_round_tripped(db_session) -> None:
    item = await _make_content_item(db_session)

    tag = await upsert_content_tag(db_session, item.id, _payload())
    await db_session.commit()

    assert tag.item_id == item.id
    assert tag.keywords == ["solar", "policy", "grid", "subsidy", "renewable"]
    assert tag.evergreen_score == 7
    assert tag.show_suitability_score == 80


@pytest.mark.asyncio
async def test_upsert_replaces_existing_tag_instead_of_duplicating(db_session) -> None:
    item = await _make_content_item(db_session)

    first = await upsert_content_tag(db_session, item.id, _payload())
    await db_session.commit()

    second = await upsert_content_tag(db_session, item.id, _payload(topic="Updated Topic"))
    await db_session.commit()

    assert first.id == second.id
    fetched = await get_content_tag(db_session, item.id)
    assert fetched.topic == "Updated Topic"


@pytest.mark.asyncio
async def test_tag_requires_existing_content_item(db_session) -> None:
    with pytest.raises(IntegrityError):
        await upsert_content_tag(db_session, uuid.uuid4(), _payload())
    await db_session.rollback()


def test_schema_rejects_fewer_than_five_keywords() -> None:
    with pytest.raises(ValidationError):
        _payload(keywords=["solar", "policy"])


def test_schema_rejects_out_of_range_scores() -> None:
    with pytest.raises(ValidationError):
        _payload(evergreen_score=11)
    with pytest.raises(ValidationError):
        _payload(show_suitability_score=101)
