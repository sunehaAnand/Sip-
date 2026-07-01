from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.models.publish_job import PublishJob
from app.models.publish_target import Platform, PublishTarget


class PublishClientError(Exception):
    """Terminal failure — misconfiguration or a platform-side rejection
    (4xx). Not worth retrying; the executor marks the job FAILED directly.
    """


class PublishTransientError(Exception):
    """Network failure or a 5xx from the platform — the executor retries
    these (see app/services/publish_executor.py).
    """


@dataclass
class PublishResult:
    external_ref: str
    raw_response: dict[str, Any]


def _default_payload(target: PublishTarget, job: PublishJob) -> dict[str, Any]:
    return {
        "account": target.account_identifier,
        "media_url": job.version_file_ref,
        "caption": job.justification,
    }


def _telegram_payload(target: PublishTarget, job: PublishJob) -> dict[str, Any]:
    """Telegram's Bot API sendVideo accepts a hosted video URL directly —
    one of the few platforms here with a genuinely simple, real publish
    call (see config.py's note on why most of the other 10 don't).
    """
    return {
        "chat_id": target.account_identifier,
        "video": job.version_file_ref,
        "caption": job.justification,
    }


def _meta_payload(target: PublishTarget, job: PublishJob) -> dict[str, Any]:
    """Meta Graph API's page video-publish endpoint accepts file_url for a
    hosted video, shared by Instagram and Facebook.
    """
    return {"file_url": job.version_file_ref, "description": job.justification}


# Platform-specific payload shaping. Platforms not listed fall back to
# _default_payload — same {account, media_url, caption} shape under their
# own path, since none of these can be verified against live platform
# credentials in this environment regardless of how much per-platform
# protocol detail is modeled.
_PAYLOAD_BUILDERS: dict[Platform, Callable[[PublishTarget, PublishJob], dict[str, Any]]] = {
    Platform.TELEGRAM: _telegram_payload,
    Platform.INSTAGRAM: _meta_payload,
    Platform.FACEBOOK: _meta_payload,
}

_PUBLISH_PATHS: dict[Platform, str] = {
    Platform.YOUTUBE: "/youtube/v3/videos",
    Platform.INSTAGRAM: "/me/media_publish",
    Platform.FACEBOOK: "/me/videos",
    Platform.X: "/2/tweets",
    Platform.LINKEDIN: "/v2/ugcPosts",
    Platform.SPOTIFY: "/episodes",
    Platform.WHATSAPP_CHANNEL: "/whatsapp/channel/messages",
    Platform.TELEGRAM: "/sendVideo",
    Platform.THREADS: "/me/threads",
    Platform.SHARECHAT: "/v1/posts",
    Platform.WEBSITE: "/api/posts",
}


async def publish(target: PublishTarget, job: PublishJob, *, credential: str) -> PublishResult:
    base_url = settings.publish_platform_base_urls.get(target.platform.value)
    if not base_url:
        raise PublishClientError(f"No base URL configured for platform {target.platform.value}")

    path = _PUBLISH_PATHS[target.platform]
    payload_builder = _PAYLOAD_BUILDERS.get(target.platform, _default_payload)
    payload = payload_builder(target, job)

    try:
        async with httpx.AsyncClient(base_url=base_url) as client:
            response = await client.post(
                path, json=payload, headers={"Authorization": f"Bearer {credential}"}
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code >= 500:
            raise PublishTransientError(str(exc)) from exc
        raise PublishClientError(str(exc)) from exc
    except httpx.RequestError as exc:
        raise PublishTransientError(str(exc)) from exc

    external_ref = str(data.get("id") or data.get("external_id") or "")
    return PublishResult(external_ref=external_ref, raw_response=data)
