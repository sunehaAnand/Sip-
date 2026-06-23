import pytest
from fastapi.testclient import TestClient

from app.core.security import get_current_user
from app.db.session import engine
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
