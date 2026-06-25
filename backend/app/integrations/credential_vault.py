import asyncio
from typing import Any

import boto3

from app.core.config import settings

_SECRETSMANAGER_PREFIX = "secretsmanager:"


class UnsupportedVaultReferenceError(Exception):
    pass


def _secrets_manager_client() -> Any:
    kwargs: dict[str, str] = {"region_name": settings.aws_region}
    if settings.aws_access_key_id:
        kwargs["aws_access_key_id"] = settings.aws_access_key_id
        kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
    return boto3.client("secretsmanager", **kwargs)


def _resolve_sync(secret_id: str) -> str:
    client = _secrets_manager_client()
    response = client.get_secret_value(SecretId=secret_id)
    return str(response["SecretString"])


async def resolve_credential(vault_ref: str) -> str:
    """Resolve a PublishTarget.credential_vault_ref into a usable secret.

    Only the `secretsmanager:` scheme is supported — PublishTarget never
    stores the raw credential itself (POL-SIP-050), only a pointer like
    `secretsmanager:sip/publish-targets/youtube-main`. boto3 is
    synchronous; offloaded to a thread like F2's SES client.
    """
    if not vault_ref.startswith(_SECRETSMANAGER_PREFIX):
        raise UnsupportedVaultReferenceError(
            f"Unsupported credential vault reference scheme: {vault_ref!r}"
        )
    secret_id = vault_ref[len(_SECRETSMANAGER_PREFIX) :]
    return await asyncio.to_thread(_resolve_sync, secret_id)
