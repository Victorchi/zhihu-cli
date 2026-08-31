"""Zhihu search API helpers."""

from __future__ import annotations

from typing import Any

from zhihu_cli.client import ZhihuClient

_VERTICAL = {
    "question": "question",
    "answer": "answer",
    "article": "article",
    "user": "people",
}

_SORT = {
    "relevance": "default",
    "score": "voteup_count",
    "created": "created_time",
}


def search(
    client: ZhihuClient,
    keyword: str,
    *,
    type_: str = "question",
    sort: str = "relevance",
    limit: int = 20,
) -> list[dict[str, Any]]:
    vertical = _VERTICAL.get(type_, type_)
    sort_param = _SORT.get(sort, sort)
    data = client.get_api(
        "/search_v3",
        params={
            "q": keyword,
            "offset": 0,
            "limit": limit,
            "vertical": vertical,
            "sort": sort_param,
            "show_all_topics": 0,
        },
    )
    items = data.get("data")
    if isinstance(items, list):
        return [x for x in items if isinstance(x, dict)]
    return []
