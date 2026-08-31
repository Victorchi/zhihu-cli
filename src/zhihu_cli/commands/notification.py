"""Notification commands — view who replied to you."""

from __future__ import annotations

import click

from zhihu_cli.core.render import render
from zhihu_cli.api import notification as notif_api


@click.group("notification")
def notification() -> None:
    """View notifications (replies, likes, mentions)."""
    pass


@notification.command("list")
@click.option("--limit", default=10, show_default=True, type=int)
@click.pass_context
def list_cmd(ctx: click.Context, limit: int) -> None:
    """List recent notifications."""
    items = notif_api.list_notifications(limit=limit)
    columns = ["actor", "verb", "target_text", "comment_content", "answer_id", "comment_id", "reply_root_id"]
    render(items, fmt=ctx.obj["format"], title="Notifications", columns=columns)
