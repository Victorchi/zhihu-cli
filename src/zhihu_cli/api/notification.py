"""Zhihu notification API — requires x-zse-96 or browser-extracted headers."""

from __future__ import annotations

from typing import Any

import httpx

from zhihu_cli.core.config import load_credentials
from zhihu_cli.core.errors import APIError, AuthError


def _build_headers() -> tuple[dict[str, str], dict[str, str]]:
    creds = load_credentials("zhihu")
    cookies = creds.get("cookies", {})
    if not cookies.get("z_c0"):
        raise AuthError("Not logged in — run `zhihu auth login`")

    xsrf = cookies.get("_xsrf", "")
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36"
        ),
        "x-xsrftoken": xsrf,
        "x-requested-with": "fetch",
        "Referer": "https://www.zhihu.com/",
        "Accept": "*/*",
    }
    return headers, cookies


def list_notifications(*, limit: int = 10) -> list[dict[str, Any]]:
    """Fetch recent notifications (comment replies, likes, etc.).

    Falls back to /inbox if the v2 endpoint requires signing.
    """
    headers, cookies = _build_headers()

    # Try the v2 notifications endpoint first (needs x-zse-96 in some cases)
    resp = httpx.get(
        "https://www.zhihu.com/api/v4/notifications/v2/default",
        headers=headers,
        cookies=cookies,
        params={"limit": limit, "offset": 0},
        timeout=30,
    )

    if resp.status_code == 200:
        data = resp.json()
        return _normalize_notifications(data.get("data", []))

    # Fallback: inbox messages
    resp = httpx.get(
        "https://www.zhihu.com/api/v4/inbox",
        headers=headers,
        cookies=cookies,
        params={"limit": limit},
        timeout=30,
    )
    if resp.status_code == 200:
        data = resp.json()
        return _normalize_inbox(data.get("data", []))

    raise APIError(
        f"Cannot fetch notifications (status {resp.status_code})",
        status_code=resp.status_code,
    )


def _normalize_notifications(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract useful fields from v2/default notification items."""
    results = []
    for item in items:
        content = item.get("content", {})
        actors = content.get("actors", [])
        target = content.get("target", {})
        comment_target = item.get("target", {})

        results.append({
            "id": item.get("id"),
            "type": "notification",
            "verb": content.get("verb", ""),
            "actor": actors[0].get("name", "") if actors else "",
            "actor_url": actors[0].get("link", "") if actors else "",
            "target_text": target.get("text", ""),
            "target_link": target.get("link", ""),
            "comment_content": comment_target.get("content", ""),
            "comment_id": comment_target.get("id"),
            "reply_root_id": comment_target.get("reply_root_id"),
            "answer_id": _extract_answer_id(comment_target),
            "is_read": item.get("is_read", False),
            "time": item.get("create_time"),
        })
    return results


def _extract_answer_id(target: dict[str, Any]) -> str | None:
    """Try to get answer_id from nested target structure."""
    inner = target.get("target", {})
    if inner.get("type") == "answer":
        return str(inner.get("id", ""))
    url = inner.get("url", "")
    if "/answers/" in url:
        return url.split("/answers/")[-1]
    return None


def _normalize_inbox(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract useful fields from inbox messages."""
    results = []
    for item in items:
        participant = item.get("participant", {})
        results.append({
            "id": item.get("id"),
            "type": "inbox",
            "verb": "发来私信",
            "actor": participant.get("name", ""),
            "actor_url": "",
            "target_text": item.get("snippet", ""),
            "target_link": "",
            "comment_content": item.get("snippet", ""),
            "comment_id": None,
            "reply_root_id": None,
            "answer_id": None,
            "is_read": item.get("unread_count", 0) == 0,
            "time": item.get("updated_time"),
        })
    return results
