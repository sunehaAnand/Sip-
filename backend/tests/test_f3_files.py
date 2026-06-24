import pytest

from app.integrations import f3_files
from app.integrations.f3_files import download_file, upload_file


@pytest.mark.asyncio
async def test_upload_and_download_round_trip_against_real_minio() -> None:
    """Hits the actual sip-minio docker service — not mocked. Confirms the
    F3 integration code really talks to an S3-compatible store, not just
    that our mocks agree with themselves.
    """
    key = await upload_file(
        key=f"test-uploads/f3-roundtrip-{id(object())}.txt",
        content=b"hello from POL-SIP-033",
        content_type="text/plain",
    )

    downloaded = await download_file(key=key)
    assert downloaded == b"hello from POL-SIP-033"


@pytest.mark.asyncio
async def test_upload_creates_bucket_if_missing(monkeypatch) -> None:
    calls = []
    real_ensure_bucket = f3_files._ensure_bucket

    def spying_ensure_bucket(client):
        calls.append(True)
        real_ensure_bucket(client)

    monkeypatch.setattr(f3_files, "_ensure_bucket", spying_ensure_bucket)

    await upload_file(
        key=f"test-uploads/f3-bucket-check-{id(object())}.txt",
        content=b"x",
        content_type="text/plain",
    )

    assert calls == [True]
