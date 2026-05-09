"""YouTube search helpers for LumaScale imports."""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional until requirements are installed
    load_dotenv = None


YOUTUBE_WATCH_URL = "https://www.youtube.com/watch?v={video_id}"


@dataclass(frozen=True)
class YouTubeVideoResult:
    video_id: str
    title: str
    channel_title: str
    published_at: str
    thumbnail_url: str
    video_url: str
    duration: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def get_youtube_api_key(api_key: str | None = None) -> str:
    """Load the YouTube API key from an explicit value or .env."""

    if api_key:
        return api_key
    if load_dotenv is not None:
        load_dotenv()
    key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Missing YOUTUBE_API_KEY. Add it to a .env file first.")
    return key


def parse_iso8601_duration(value: str) -> str:
    """Convert YouTube's PT#H#M#S duration into a small UI label."""

    match = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", value or "")
    if not match:
        return ""
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def search_youtube(query: str, max_results: int = 10, api_key: str | None = None) -> list[dict[str, str]]:
    """Search YouTube Data API v3 for videos."""

    query = query.strip()
    if not query:
        return []

    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError("Install google-api-python-client to search YouTube.") from exc

    key = get_youtube_api_key(api_key)
    youtube = build("youtube", "v3", developerKey=key)

    search_response = youtube.search().list(
        q=query,
        part="snippet",
        type="video",
        maxResults=max(1, min(10, max_results)),
        safeSearch="none",
    ).execute()

    video_ids = [
        item.get("id", {}).get("videoId", "")
        for item in search_response.get("items", [])
        if item.get("id", {}).get("videoId")
    ]
    durations: dict[str, str] = {}
    if video_ids:
        video_response = youtube.videos().list(
            id=",".join(video_ids),
            part="contentDetails",
        ).execute()
        for item in video_response.get("items", []):
            video_id = item.get("id", "")
            duration = item.get("contentDetails", {}).get("duration", "")
            durations[video_id] = parse_iso8601_duration(duration)

    results: list[dict[str, str]] = []
    for item in search_response.get("items", []):
        video_id = item.get("id", {}).get("videoId", "")
        if not video_id:
            continue
        snippet = item.get("snippet", {})
        thumbnails = snippet.get("thumbnails", {})
        thumbnail = (
            thumbnails.get("medium")
            or thumbnails.get("default")
            or thumbnails.get("high")
            or {}
        )
        results.append(
            YouTubeVideoResult(
                video_id=video_id,
                title=snippet.get("title", "Untitled video"),
                channel_title=snippet.get("channelTitle", ""),
                published_at=snippet.get("publishedAt", ""),
                thumbnail_url=thumbnail.get("url", ""),
                video_url=YOUTUBE_WATCH_URL.format(video_id=video_id),
                duration=durations.get(video_id, ""),
            ).to_dict()
        )
    return results

