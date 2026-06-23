import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from fastapi import HTTPException
from jose import jwk
from jose import jwt as jose_jwt

import app.integrations.f1_sso as f1_sso_module
from app.core.config import settings
from app.core.security import require_roles
from app.integrations.f1_sso import KeycloakUser, verify_token

_KID = "test-key-1"


def _generate_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=Encoding.PEM,
        format=PrivateFormat.PKCS8,
        encryption_algorithm=NoEncryption(),
    ).decode()
    public_jwk = jwk.construct(private_pem, algorithm="RS256").public_key().to_dict()
    public_jwk["kid"] = _KID
    public_jwk["use"] = "sig"
    return private_pem, {"keys": [public_jwk]}


def _make_token(private_pem: str, **claim_overrides) -> str:
    claims = {
        "sub": "user-123",
        "preferred_username": "alice",
        "iss": settings.keycloak_issuer,
        "aud": settings.keycloak_audience,
        "realm_access": {"roles": ["content_lead"]},
        **claim_overrides,
    }
    return jose_jwt.encode(claims, private_pem, algorithm="RS256", headers={"kid": _KID})


@pytest.mark.asyncio
async def test_verify_token_accepts_valid_signed_token(monkeypatch) -> None:
    private_pem, jwks = _generate_keypair()

    async def fake_get_jwks():
        return jwks

    monkeypatch.setattr(f1_sso_module, "_get_jwks", fake_get_jwks)
    monkeypatch.setattr(f1_sso_module, "_jwks_cache", None)

    token = _make_token(private_pem)
    user = await verify_token(token)

    assert user == KeycloakUser(sub="user-123", preferred_username="alice", roles={"content_lead"})


@pytest.mark.asyncio
async def test_verify_token_rejects_token_signed_by_unknown_key(monkeypatch) -> None:
    _, jwks = _generate_keypair()
    other_private_pem, _ = _generate_keypair()  # different keypair, same kid won't match signature

    async def fake_get_jwks():
        return jwks

    monkeypatch.setattr(f1_sso_module, "_get_jwks", fake_get_jwks)
    monkeypatch.setattr(f1_sso_module, "_jwks_cache", None)

    token = _make_token(other_private_pem)
    with pytest.raises(ValueError):
        await verify_token(token)


@pytest.mark.asyncio
async def test_verify_token_rejects_wrong_audience(monkeypatch) -> None:
    private_pem, jwks = _generate_keypair()

    async def fake_get_jwks():
        return jwks

    monkeypatch.setattr(f1_sso_module, "_get_jwks", fake_get_jwks)
    monkeypatch.setattr(f1_sso_module, "_jwks_cache", None)

    token = _make_token(private_pem, aud="some-other-app")
    with pytest.raises(ValueError):
        await verify_token(token)


@pytest.mark.asyncio
async def test_require_roles_allows_matching_role() -> None:
    checker = require_roles("content_lead", "research_lead")
    user = KeycloakUser(sub="u1", preferred_username="alice", roles={"content_lead"})

    result = await checker(user=user)
    assert result is user


@pytest.mark.asyncio
async def test_require_roles_allows_platform_admin_regardless_of_list() -> None:
    checker = require_roles("legal_team")
    user = KeycloakUser(sub="u1", preferred_username="admin", roles={"platform_admin"})

    result = await checker(user=user)
    assert result is user


@pytest.mark.asyncio
async def test_require_roles_denies_missing_role() -> None:
    checker = require_roles("legal_team")
    user = KeycloakUser(sub="u1", preferred_username="alice", roles={"content_lead"})

    with pytest.raises(HTTPException) as exc_info:
        await checker(user=user)
    assert exc_info.value.status_code == 403
