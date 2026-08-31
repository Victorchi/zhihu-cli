"""Zhihu pin (想法) API helpers."""

from __future__ import annotations

from typing import Any

from zhihu_cli.client import ZhihuClient


def list_pins(client: ZhihuClient, *, url_token: str, limit: int = 20) -> list[dict[str, Any]]:
    data = client.get_api(
        f"/members/{url_token}/pins",
        params={
            "limit": limit,
            "offset": 0,
            "include": "data[*].author,content,comment_count,voteup_count,created,updated",
        },
    )
    items = data.get("data")
    if isinstance(items, list):
        return [x for x in items if isinstance(x, dict)]
    return []


def create_pin(
    client: ZhihuClient,
    *,
    content: str,
    image_tokens: list[str] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"content": content}
    if image_tokens:
        body["img_hash"] = ",".join(image_tokens)
    return client.post_api("/pins", json_data=body)


def delete_pin(client: ZhihuClient, pin_id: str) -> dict[str, Any]:
    return client.delete_api(f"/pins/{pin_id}")
