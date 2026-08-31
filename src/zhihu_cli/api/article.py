"""Zhihu article API helpers.

Article lifecycle uses zhuanlan.zhihu.com:
  1. POST  /api/articles/drafts        → create draft, get ID
  2. PATCH /api/articles/{id}/draft     → write content
  3. PUT   /api/articles/{id}/publish   → publish (empty body)
"""

from __future__ import annotations

import re
from typing import Any

from zhihu_cli.core.errors import APIError
from zhihu_cli.client import ZhihuClient

_ARTICLE_INCLUDE = "data[*].author,title,updated,created,column,voteup_count,comment_count"


def _md_to_html(text: str) -> str:
    """Minimal markdown → HTML for Zhihu article body."""
    paragraphs = text.strip().split("\n\n")
    parts: list[str] = []
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
        p = p.replace("\n", "<br>")
        parts.append(f"<p>{p}</p>")
    return "".join(parts)


def list_articles(
    client: ZhihuClient,
    *,
    url_token: str,
    limit: int = 20,
) -> list[dict[str, Any]]:
    data = client.get_api(
        f"/members/{url_token}/articles",
        params={"limit": limit, "offset": 0, "include": _ARTICLE_INCLUDE},
    )
    items = data.get("data")
    if isinstance(items, list):
        return [x for x in items if isinstance(x, dict)]
    return []


def fetch_article(client: ZhihuClient, article_id: str) -> dict[str, Any]:
    return client.get_api(
        f"/articles/{article_id}",
        params={"include": "content,author,title,created,updated,column,voteup_count,comment_count"},
    )


def create_article(
    client: ZhihuClient,
    *,
    title: str,
    content: str,
    column_slug: str | None = None,
) -> dict[str, Any]:
    draft = client.zhuanlan_request(
        "POST", "/api/articles/drafts", json_data={"title": title},
    )
    article_id = draft.get("id")
    if not article_id:
        raise APIError("Failed to create draft", response_body=str(draft)[:500])

    html = _md_to_html(content)
    client.zhuanlan_request(
        "PATCH",
        f"/api/articles/{article_id}/draft",
        json_data={"content": html, "delta_time": 30},
    )

    result = client.zhuanlan_request(
        "PUT",
        f"/api/articles/{article_id}/publish",
        json_data={},
    )
    result["id"] = article_id
    result["url"] = f"https://zhuanlan.zhihu.com/p/{article_id}"
    return result


def update_article(
    client: ZhihuClient,
    article_id: str,
    *,
    title: str | None = None,
    content: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if title is not None:
        payload["title"] = title
    if content is not None:
        payload["content"] = _md_to_html(content)
    return client.zhuanlan_request(
        "PATCH",
        f"/api/articles/{article_id}/draft",
        json_data=payload,
    )


def delete_article(client: ZhihuClient, article_id: str) -> dict[str, Any]:
    return client.delete_api(f"/articles/{article_id}")
