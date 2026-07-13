import asyncio
import uuid

from app.db.session import AsyncSessionLocal, engine
from app.models.intelligence_source import IntelligenceSource, SourceType
from app.workers import content_ingestion_task


async def _seed_sources() -> dict[str, uuid.UUID]:
    async with AsyncSessionLocal() as session:
        active_a = IntelligenceSource(
            name=f"RSS Active A {uuid.uuid4()}", type=SourceType.RSS,
            url="https://example.com/a.xml", language="en", region="national",
            reliability_grade="A", active=True,
        )
        active_b = IntelligenceSource(
            name=f"RSS Active B {uuid.uuid4()}", type=SourceType.RSS,
            url="https://example.com/b.xml", language="en", region="national",
            reliability_grade="A", active=True,
        )
        inactive = IntelligenceSource(
            name=f"RSS Inactive {uuid.uuid4()}", type=SourceType.RSS,
            url="https://example.com/c.xml", language="en", region="national",
            reliability_grade="A", active=False,
        )
        other_type = IntelligenceSource(
            name=f"NewsAPI Source {uuid.uuid4()}", type=SourceType.NEWS_API,
            url="cricket", language="en", region="national",
            reliability_grade="A", active=True,
        )
        session.add_all([active_a, active_b, inactive, other_type])
        await session.commit()
        return {
            "active_a": active_a.id, "active_b": active_b.id,
            "inactive": inactive.id, "other_type": other_type.id,
        }


def test_ingest_all_rss_task_only_fetches_active_rss_sources(monkeypatch) -> None:
    ids = asyncio.run(_seed_sources())
    engine.sync_engine.pool.dispose()

    calls: list[uuid.UUID] = []

    async def fake_run_rss_ingest(session, source) -> int:
        calls.append(source.id)
        return 3

    monkeypatch.setattr(content_ingestion_task, "run_rss_ingest", fake_run_rss_ingest)

    result = content_ingestion_task.ingest_all_rss_task()
    engine.sync_engine.pool.dispose()

    # This dev DB accumulates leftover RSS sources from other tests' fixtures
    # (never cleaned between runs), so assert our two are included rather
    # than that they're the *only* ones fetched.
    assert {ids["active_a"], ids["active_b"]} <= set(calls)
    assert result[str(ids["active_a"])] == 3
    assert result[str(ids["active_b"])] == 3
    assert str(ids["inactive"]) not in result
    assert str(ids["other_type"]) not in result


def test_ingest_all_rss_task_isolates_per_source_failures(monkeypatch) -> None:
    ids = asyncio.run(_seed_sources())
    engine.sync_engine.pool.dispose()

    async def flaky_run_rss_ingest(session, source) -> int:
        if source.id == ids["active_a"]:
            raise RuntimeError("feed unreachable")
        return 5

    monkeypatch.setattr(content_ingestion_task, "run_rss_ingest", flaky_run_rss_ingest)

    result = content_ingestion_task.ingest_all_rss_task()
    engine.sync_engine.pool.dispose()

    assert result[str(ids["active_a"])] == -1
    assert result[str(ids["active_b"])] == 5
