"""Zhihu comment API — reply, delete, list comments."""

from __future__ import annotations

from typing import Any

import httpx

from zhihu_cli.core.config import load_credentials
from zhihu_cli.core.errors import APIError, AuthError


def _build_headers() -> tuple[dict[str, str], dict[str, str]]:
    """Build headers and cookies for comment API (no x-zse-96 needed)."""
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
        "Content-Type": "application/json",
        "Referer": "https://www.zhihu.com/",
        "Accept": "*/*",
    }
    return headers, cookies


def _check_response(resp: httpx.Response) -> dict[str, Any]:
    if resp.status_code == 204:
        return {}
    if resp.status_code >= 400:
        try:
            body = resp.json()
            msg = body.get("error", {}).get("message", resp.text[:200])
        except Exception:
            msg = resp.text[:200]
        raise APIError(f"Comment API error ({resp.status_code}): {msg}", status_code=resp.status_code)
    try:
        return resp.json()
    except Exception:
        return {}


def reply_comment(
    *,
    answer_id: str,
    content: str,
    reply_to_id: int | str,
    root_comment_id: int | str,
) -> dict[str, Any]:
    """Reply to a comment under an answer."""
    headers, cookies = _build_headers()
    resp = httpx.post(
        f"https://www.zhihu.com/api/v4/answers/{answer_id}/comments",
        headers=headers,
        cookies=cookies,
        json={
            "content": content,
            "reply_to_id": int(reply_to_id),
            "root_comment_id": int(root_comment_id),
        },
        timeout=30,
    )
    return _check_response(resp)


def comment_on_answer(*, answer_id: str, content: str) -> dict[str, Any]:
    """Post a top-level comment on an answer."""
    headers, cookies = _build_headers()
    resp = httpx.post(
        f"https://www.zhihu.com/api/v4/answers/{answer_id}/comments",
        headers=headers,
        cookies=cookies,
        json={"content": content},
        timeout=30,
    )
    return _check_response(resp)


def comment_on_question(*, question_id: str, content: str) -> dict[str, Any]:
    """Post a top-level comment on a question."""
    headers, cookies = _build_headers()
    resp = httpx.post(
        f"https://www.zhihu.com/api/v4/questions/{question_id}/comments",
        headers=headers,
        cookies=cookies,
        json={"content": content},
        timeout=30,
    )
    return _check_response(resp)


def delete_comment(comment_id: str | int) -> dict[str, Any]:
    """Delete a comment by ID."""
    headers, cookies = _build_headers()
    resp = httpx.delete(
        f"https://www.zhihu.com/api/v4/comments/{comment_id}",
        headers=headers,
        cookies=cookies,
        timeout=30,
    )
    return _check_response(resp)


def list_comments(
    resource_type: str,
    resource_id: str,
    *,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    """List comments on a resource (answer/question/article)."""
    headers, cookies = _build_headers()
    resp = httpx.get(
        f"https://www.zhihu.com/api/v4/{resource_type}s/{resource_id}/comments",
        headers=headers,
        cookies=cookies,
        params={"limit": limit, "offset": offset, "order": "normal"},
        timeout=30,
    )
    return _check_response(resp)
