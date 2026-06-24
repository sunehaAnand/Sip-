import asyncio
from typing import Any

import boto3
from botocore.exceptions import ClientError

from app.core.config import settings


def _s3_client() -> Any:
    return boto3.client(
        "s3",
        endpoint_url=settings.f3_s3_endpoint_url,
        aws_access_key_id=settings.f3_s3_access_key,
        aws_secret_access_key=settings.f3_s3_secret_key,
        region_name=settings.f3_s3_region,
    )


def _ensure_bucket(client: Any) -> None:
    try:
        client.head_bucket(Bucket=settings.f3_s3_bucket)
    except ClientError:
        client.create_bucket(Bucket=settings.f3_s3_bucket)


def _upload_sync(*, key: str, content: bytes, content_type: str) -> None:
    client = _s3_client()
    _ensure_bucket(client)
    client.put_object(
        Bucket=settings.f3_s3_bucket, Key=key, Body=content, ContentType=content_type
    )


def _download_sync(*, key: str) -> bytes:
    client = _s3_client()
    response = client.get_object(Bucket=settings.f3_s3_bucket, Key=key)
    return response["Body"].read()


async def upload_file(*, key: str, content: bytes, content_type: str) -> str:
    """Store a file in the F3 object store and return its key (file_ref).

    boto3 is synchronous; offloaded to a thread so it doesn't block the
    event loop other requests are running on.
    """
    await asyncio.to_thread(_upload_sync, key=key, content=content, content_type=content_type)
    return key


async def download_file(*, key: str) -> bytes:
    return await asyncio.to_thread(_download_sync, key=key)
