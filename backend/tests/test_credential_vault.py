import pytest

from app.integrations import credential_vault
from app.integrations.credential_vault import UnsupportedVaultReferenceError, resolve_credential


@pytest.mark.asyncio
async def test_resolve_credential_rejects_unsupported_scheme() -> None:
    with pytest.raises(UnsupportedVaultReferenceError, match="Unsupported credential vault"):
        await resolve_credential("vault://sip/publish-targets/youtube-main")


@pytest.mark.asyncio
async def test_resolve_credential_resolves_secretsmanager_ref(monkeypatch) -> None:
    captured_secret_ids = []

    class _FakeSecretsManagerClient:
        def get_secret_value(self, SecretId):  # noqa: N803 - matches boto3's real param name
            captured_secret_ids.append(SecretId)
            return {"SecretString": "the-real-token"}

    monkeypatch.setattr(
        credential_vault, "_secrets_manager_client", lambda: _FakeSecretsManagerClient()
    )

    result = await resolve_credential("secretsmanager:sip/publish-targets/youtube-main")

    assert result == "the-real-token"
    assert captured_secret_ids == ["sip/publish-targets/youtube-main"]
