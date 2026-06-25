from datetime import UTC, datetime, timedelta
from uuid import uuid4

from jose import jwt

from app.core.config import settings
from app.services.metabase_embed import build_show_dashboard_embed_url


def test_build_show_dashboard_embed_url_locks_to_the_show(monkeypatch) -> None:
    monkeypatch.setattr(settings, "metabase_secret_key", "test-secret")
    monkeypatch.setattr(settings, "metabase_dashboard_id", 42)
    monkeypatch.setattr(settings, "metabase_token_ttl_seconds", 600)

    show_brief_id = uuid4()
    before = datetime.now(UTC)
    token = build_show_dashboard_embed_url(show_brief_id)
    after = datetime.now(UTC)

    assert token.embed_url.startswith(settings.metabase_site_url)
    assert before + timedelta(seconds=599) < token.expires_at < after + timedelta(seconds=601)

    jwt_token = token.embed_url.split("/embed/dashboard/")[1].split("#")[0]
    payload = jwt.decode(jwt_token, "test-secret", algorithms=["HS256"])
    assert payload["resource"] == {"dashboard": 42}
    assert payload["params"] == {"show_brief_id": [str(show_brief_id)]}
