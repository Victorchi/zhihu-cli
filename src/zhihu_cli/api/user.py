"""Zhihu member / user profile API helpers."""

from __future__ import annotations

import re
from typing import Any

from zhihu_cli.client import ZhihuClient


def fetch_profile(client: ZhihuClient, id_or_url_token: str) -> dict[str, Any]:
    return client.get_api(
        f"/members/{id_or_url_token}",
        params={
            "include": "follower_count,following_count,articles_count,answer_count,"
            "voteup_count,pins_count,question_count,commercial_question_count,"
            "gender,badge,badge_v2,locations,description"
        },
    )


def fetch_self(client: ZhihuClient) -> dict[str, Any]:
    return client.get_api(
        "/me",
        params={
            "include": "follower_count,following_count,answer_count,"
            "articles_count,voteup_count,thanked_count"
        },
    )


def fetch_my_answers(
    client: ZhihuClient,
    url_token: str,
    *,
    limit: int = 50,
    sort_by: str = "created",
) -> list[dict[str, Any]]:
    data = client.get_api(
        f"/members/{url_token}/answers",
        params={
            "include": "data[*].content,voteup_count,comment_count,"
            "created_time,updated_time,question",
            "limit": limit,
            "offset": 0,
            "sort_by": sort_by,
        },
    )
    items = data.get("data")
    return [x for x in items if isinstance(x, dict)] if isinstance(items, list) else []


def fetch_my_articles(
    client: ZhihuClient,
    url_token: str,
    *,
    limit: int = 20,
) -> list[dict[str, Any]]:
    data = client.get_api(
        f"/members/{url_token}/articles",
        params={
            "include": "data[*].voteup_count,comment_count,created",
            "limit": limit,
            "offset": 0,
            "sort_by": "created",
        },
    )
    items = data.get("data")
    return [x for x in items if isinstance(x, dict)] if isinstance(items, list) else []


def strip_html(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html)
