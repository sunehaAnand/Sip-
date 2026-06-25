import time

import pytest
from jose import jwt

from app.integrations.metabase import MetabaseNotConfiguredError, generate_signed_embed_url


def test_generates_a_valid_signed_url_with_locked_params() -> None:
    url = generate_signed_embed_url(
        site_url="http://metabase.example.com",
        secret_key="test-secret",
        dashboard_id=7,
        params={"show_brief_id": ["abc-123"]},
        ttl_seconds=600,
    )

    assert url.startswith("http://metabase.example.com/embed/dashboard/")
    assert "#bordered=true&titled=true" in url

    token = url.split("/embed/dashboard/")[1].split("#")[0]
    payload = jwt.decode(token, "test-secret", algorithms=["HS256"])

    assert payload["resource"] == {"dashboard": 7}
    assert payload["params"] == {"show_brief_id": ["abc-123"]}
    assert payload["exp"] > time.time()


def test_expiry_reflects_the_requested_ttl() -> None:
    url = generate_signed_embed_url(
        site_url="http://metabase.example.com",
        secret_key="test-secret",
        dashboard_id=1,
        params={},
        ttl_seconds=60,
    )
    token = url.split("/embed/dashboard/")[1].split("#")[0]
    payload = jwt.decode(token, "test-secret", algorithms=["HS256"])

    assert payload["exp"] <= round(time.time()) + 60
    assert payload["exp"] > round(time.time()) + 50


def test_missing_secret_key_raises_not_configured_error() -> None:
    with pytest.raises(MetabaseNotConfiguredError):
        generate_signed_embed_url(
            site_url="http://metabase.example.com",
            secret_key="",
            dashboard_id=1,
            params={},
            ttl_seconds=600,
        )


def test_bordered_and_titled_can_be_disabled() -> None:
    url = generate_signed_embed_url(
        site_url="http://metabase.example.com",
        secret_key="test-secret",
        dashboard_id=1,
        params={},
        ttl_seconds=600,
        bordered=False,
        titled=False,
    )

    assert "#bordered=false&titled=false" in url


def test_a_token_signed_with_a_different_secret_does_not_verify() -> None:
    url = generate_signed_embed_url(
        site_url="http://metabase.example.com",
        secret_key="real-secret",
        dashboard_id=1,
        params={},
        ttl_seconds=600,
    )
    token = url.split("/embed/dashboard/")[1].split("#")[0]

    with pytest.raises(jwt.JWTError):
        jwt.decode(token, "wrong-secret", algorithms=["HS256"])
