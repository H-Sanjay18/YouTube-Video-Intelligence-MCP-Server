"""Input validation (NFR-005) and sanitising of untrusted text (NFR-006).

Every MCP input passes through one of these functions *before* any provider call.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

from ytmcp.errors import InvalidInputError

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
HANDLE_RE = re.compile(r"^@[A-Za-z0-9._-]{3,30}$")
LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?$")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
MAX_REF_LENGTH = 200

_YOUTUBE_HOSTS = {"youtube.com", "m.youtube.com", "www.youtube.com", "music.youtube.com"}


def _parse_url(ref: str):
    return urlparse(ref if "://" in ref else "https://" + ref)


def _check_ref(ref: object, what: str) -> str:
    if not isinstance(ref, str) or not ref.strip():
        raise InvalidInputError(f"A {what} is required.")
    ref = ref.strip()
    if len(ref) > MAX_REF_LENGTH:
        raise InvalidInputError(f"The {what} is too long (max {MAX_REF_LENGTH} characters).")
    return ref


def parse_video_id(ref: str) -> str:
    """Accept an 11-character video ID or a youtube.com / youtu.be URL; return the ID."""
    ref = _check_ref(ref, "video URL or ID")
    if VIDEO_ID_RE.match(ref):
        return ref
    parsed = _parse_url(ref)
    host = (parsed.hostname or "").lower()
    candidate = ""
    if host == "youtu.be":
        candidate = parsed.path.lstrip("/").split("/")[0]
    elif host in _YOUTUBE_HOSTS:
        if parsed.path == "/watch":
            candidate = parse_qs(parsed.query).get("v", [""])[0]
        else:
            parts = parsed.path.strip("/").split("/")
            if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
                candidate = parts[1]
    if VIDEO_ID_RE.match(candidate):
        return candidate
    raise InvalidInputError(f"'{sanitize_text(ref, 60)}' is not a valid YouTube video URL or ID.")


def parse_channel_ref(ref: str) -> tuple[str, str]:
    """Return ("id", "UC...") or ("handle", "@name") from an ID, handle or channel URL."""
    ref = _check_ref(ref, "channel URL, handle or ID")
    if CHANNEL_ID_RE.match(ref):
        return "id", ref
    if HANDLE_RE.match(ref):
        return "handle", ref
    parsed = _parse_url(ref)
    if (parsed.hostname or "").lower() in _YOUTUBE_HOSTS:
        parts = parsed.path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] == "channel" and CHANNEL_ID_RE.match(parts[1]):
            return "id", parts[1]
        if parts and HANDLE_RE.match(parts[0]):
            return "handle", parts[0]
    raise InvalidInputError(
        f"'{sanitize_text(ref, 60)}' is not a valid channel ID (UC...), @handle or channel URL."
    )


def normalize_language(code: str | None) -> str | None:
    """'en-US' -> 'en'. Returns None for empty/unknown values."""
    if not code or not LANGUAGE_RE.match(code.strip()):
        return None
    return code.strip().split("-")[0].lower()


def validate_language(code: str | None) -> str | None:
    """Validate a user-supplied language constraint. Empty means 'no constraint'."""
    if code is None or not code.strip():
        return None
    normalized = normalize_language(code)
    if normalized is None:
        raise InvalidInputError(f"Language must be a code like 'en' or 'en-US', got '{code[:20]}'.")
    return normalized


def validate_topic(topic: str) -> str:
    if not isinstance(topic, str):
        raise InvalidInputError("Topic must be text.")
    cleaned = sanitize_text(topic, 1000)
    if not 2 <= len(cleaned) <= 100:
        raise InvalidInputError("Topic must be between 2 and 100 characters.")
    return cleaned


def validate_int(value: int, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise InvalidInputError(f"{name} must be an integer between {low} and {high}.")
    return value


def sanitize_text(text: str | None, limit: int) -> str:
    """Remove control characters, collapse whitespace and truncate untrusted text."""
    if not text:
        return ""
    cleaned = " ".join(CONTROL_CHARS_RE.sub(" ", text).split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "…"
