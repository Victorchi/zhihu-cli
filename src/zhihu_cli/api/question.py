"""Zhihu question API helpers."""

from __future__ import annotations

from typing import Any

from zhihu_cli.client import ZhihuClient

_ANSWER_INCLUDE = (
    "data[*].is_normal,suggest_edit,content,relationship.is_authorized,"
    "voteup_count,reshipment_settings,comment_count,created_time,updated_at,"
    "relationship.is_author"
)


def fetch_question(client: ZhihuClient, question_id: str) -> dict[str, Any]:
    return client.get_api(f"/questions/{question_id}")


def fetch_answers(
    client: ZhihuClient,
    question_id: str,
    *,
    sort: str = "default",
    limit: int = 20,
) -> list[dict[str, Any]]:
    sort_by = sort if sort in ("default", "created", "updated") else "default"
    if sort == "score":
        sort_by = "voteups"
    data = client.get_api(
        f"/questions/{question_id}/answers",
        params={
            "include": _ANSWER_INCLUDE,
            "limit": limit,
            "offset": 0,
            "sort_by": sort_by,
        },
    )
    items = data.get("data")
    if isinstance(items, list):
        return [x for x in items if isinstance(x, dict)]
    return []
