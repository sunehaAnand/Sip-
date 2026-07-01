from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.models.publish_target import Platform


class AnalyticsClientError(Exception):
    pass


@dataclass
class RawMetrics:
    reach: int = 0
    watch_time_pct: float = 0.0
    retention_rate: float = 0.0
    shares: int = 0
    comments: int = 0
    ctr: float = 0.0
    new_followers: int = 0


def _youtube_extractor(data: dict[str, Any]) -> RawMetrics:
    """YouTube Data API v3 videos.list statistics — real and simple, but
    only covers view/like/comment counts. watch_time_pct/retention_rate
    need the separate YouTube Analytics API (different OAuth scope and
    report-query shape entirely) — out of scope here, default to 0.
    """
    stats = (data.get("items") or [{}])[0].get("statistics", {})
    return RawMetrics(
        reach=int(stats.get("viewCount", 0)),
        comments=int(stats.get("commentCount", 0)),
    )


def _x_extractor(data: dict[str, Any]) -> RawMetrics:
    """X API v2 tweet public_metrics — impression_count is the closest
    analogue to reach; retweet_count as shares. watch_time_pct/
    retention_rate don't apply to a tweet; new_followers isn't a
    per-tweet metric (it's account-level) — default to 0.
    """
    metrics = data.get("data", {}).get("public_metrics", {})
    return RawMetrics(
        reach=int(metrics.get("impression_count", 0)),
        shares=int(metrics.get("retweet_count", 0)),
        comments=int(metrics.get("reply_count", 0)),
    )


def _meta_extractor(data: dict[str, Any]) -> RawMetrics:
    """Meta Graph API insights, shared by Instagram and Facebook — the
    closest real fields are reach/shares/comments; ctr needs a paid-ads
    context Graph API insights doesn't expose for organic posts, and
    new_followers is account-level, not per-post — both default to 0.
    """
    values = {entry["name"]: entry["values"][0]["value"] for entry in data.get("data", [])}
    return RawMetrics(
        reach=int(values.get("reach", 0)),
        shares=int(values.get("shares", 0)),
        comments=int(values.get("comments", 0)),
    )


def _linkedin_extractor(data: dict[str, Any]) -> RawMetrics:
    """LinkedIn Content Analytics API's organizationalEntityShareStatistics
    — impressionCount as reach, shareCount/commentCount map directly.
    """
    stats = (data.get("elements") or [{}])[0].get("totalShareStatistics", {})
    return RawMetrics(
        reach=int(stats.get("impressionCount", 0)),
        shares=int(stats.get("shareCount", 0)),
        comments=int(stats.get("commentCount", 0)),
    )


def _spotify_extractor(data: dict[str, Any]) -> RawMetrics:
    """Spotify doesn't have a comprehensive public podcast-analytics API
    (Spotify for Podcasters' analytics are dashboard-only) — this models
    the shape CLAUDE.md §7 names anyway, treating plays as reach and
    avg_listen_percentage as retention; everything else genuinely has no
    real source here and defaults to 0.
    """
    return RawMetrics(
        reach=int(data.get("plays", 0)),
        retention_rate=float(data.get("avg_listen_percentage", 0.0)),
    )


_METRICS_PATHS: dict[Platform, str] = {
    Platform.YOUTUBE: "/youtube/v3/videos",
    Platform.X: "/2/tweets",
    Platform.INSTAGRAM: "/insights",
    Platform.FACEBOOK: "/insights",
    Platform.LINKEDIN: "/v2/organizationalEntityShareStatistics",
    Platform.SPOTIFY: "/episodes",
}

_EXTRACTORS: dict[Platform, Callable[[dict[str, Any]], RawMetrics]] = {
    Platform.YOUTUBE: _youtube_extractor,
    Platform.X: _x_extractor,
    Platform.INSTAGRAM: _meta_extractor,
    Platform.FACEBOOK: _meta_extractor,
    Platform.LINKEDIN: _linkedin_extractor,
    Platform.SPOTIFY: _spotify_extractor,
}

# The 5 pollers the ticket names (Meta counts once, covering both
# Instagram and Facebook) — WhatsApp Channels/Telegram/Threads/ShareChat/
# Website (the other 6 of PublishTarget's 11 platforms) have no analytics
# ingestion per CLAUDE.md §7's explicit platform list.
SUPPORTED_PLATFORMS = frozenset(_METRICS_PATHS)


async def fetch_metrics(
    platform: Platform, *, external_ref: str, credential: str
) -> RawMetrics:
    if platform not in SUPPORTED_PLATFORMS:
        raise AnalyticsClientError(f"No analytics poller for platform {platform.value}")

    base_url = settings.analytics_platform_base_urls.get(platform.value)
    if not base_url:
        raise AnalyticsClientError(f"No analytics base URL configured for {platform.value}")

    path = f"{_METRICS_PATHS[platform]}/{external_ref}"
    try:
        async with httpx.AsyncClient(base_url=base_url) as client:
            response = await client.get(
                path, headers={"Authorization": f"Bearer {credential}"}
            )
            response.raise_for_status()
            data: dict[str, Any] = response.json()
    except httpx.HTTPError as exc:
        raise AnalyticsClientError(str(exc)) from exc

    return _EXTRACTORS[platform](data)
