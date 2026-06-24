import httpx
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport

from app.core.security import get_current_user
from app.db.session import AsyncSessionLocal, engine
from app.integrations.f1_sso import KeycloakUser
from app.main import app


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: KeycloakUser(
        sub="test-user", preferred_username="tester", roles={"content_lead"}
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    # Each TestClient run gets its own event loop; the pooled asyncpg
    # connections from this run must not be reused by the next test's loop.
    engine.sync_engine.pool.dispose()


@pytest_asyncio.fixture
async def db_session():
    """Direct DB access for test setup that has no API surface yet.

    Only safe to use together with `async_client` (same event loop) — never
    mix with the sync `client` fixture, which runs its own separate loop.
    """
    async with AsyncSessionLocal() as session:
        yield session
        await session.commit()
    # Each test function gets its own event loop under pytest-asyncio's
    # default function scope; pooled asyncpg connections from this loop
    # must not be reused once it closes.
    await engine.dispose()


@pytest.fixture
def set_current_user():
    """Lets a test switch roles mid-flow (e.g. content_lead submits a brief,
    then executive_producer approves it) without standing up a second client.
    """

    def _set(sub: str, roles: set[str]) -> None:
        app.dependency_overrides[get_current_user] = lambda: KeycloakUser(
            sub=sub, preferred_username=sub, roles=roles
        )

    return _set


@pytest_asyncio.fixture
async def async_client():
    """HTTP client for tests that also need `db_session` in the same loop."""
    app.dependency_overrides[get_current_user] = lambda: KeycloakUser(
        sub="test-user", preferred_username="tester", roles={"content_lead"}
    )
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    await engine.dispose()
