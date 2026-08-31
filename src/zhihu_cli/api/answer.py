"""Zhihu answer API helpers."""

from __future__ import annotations

from typing import Any

from zhihu_cli.client import ZhihuClient


def fetch_answer(client: ZhihuClient, answer_id: str) -> dict[str, Any]:
    return client.get_api(
        f"/answers/{answer_id}",
        params={
            "include": "content,voteup_count,comment_count,created_time,relationship.is_author",
        },
    )


def create_answer(client: ZhihuClient, question_id: str, content: str) -> dict[str, Any]:
    return client.post_api(
        f"/questions/{question_id}/answers",
        json_data={
            "content": content,
            "reshipment_settings": "disallowed",
            "comment_permission": "all",
            "can_reward": False,
            "reward_setting": {"can_reward": False},
        },
    )


def update_answer(client: ZhihuClient, answer_id: str, content: str) -> dict[str, Any]:
    return client.put_api(
        f"/answers/{answer_id}",
        json_data={"content": content},
    )


def delete_answer(client: ZhihuClient, answer_id: str) -> dict[str, Any]:
    return client.delete_api(f"/answers/{answer_id}")
