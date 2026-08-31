"""Publish queue management commands."""

from __future__ import annotations

from pathlib import Path

import click

from zhihu_cli.core.render import echo_info, echo_success, echo_warn, render
from zhihu_cli.scheduler import queue_add, queue_clear, queue_list, queue_remove, run_scheduler


@click.group()
def queue() -> None:
    """Manage the publish queue (定时发布队列)."""
    pass


@queue.command("add")
@click.option("--question", "target_id", required=True, help="Question ID")
@click.option("--content", required=True, help="Answer HTML/markdown, or @path for file")
@click.option("--title", default=None, help="Display title for tracking")
@click.option("--type", "type_", default="answer", type=click.Choice(["answer", "article"]))
def add(target_id: str, content: str, title: str | None, type_: str) -> None:
    """Add content to the publish queue."""
    if content.startswith("@"):
        content = Path(content[1:]).expanduser().read_text(encoding="utf-8")

    row_id = queue_add("zhihu", type_, target_id, content, title)
    echo_success(f"已加入队列 (id={row_id}): {title or target_id}")


@queue.command("list")
@click.option("--status", type=click.Choice(["pending", "scheduled", "published", "failed"]), default=None)
@click.pass_context
def list_cmd(ctx: click.Context, status: str | None) -> None:
    """List items in the publish queue."""
    items = queue_list(platform="zhihu", status=status)
    if not items:
        echo_warn("队列为空。")
        return

    display = []
    for item in items:
        display.append({
            "id": item["id"],
            "title": (item["title"] or item["target_id"])[:40],
            "status": item["status"],
            "scheduled": item["scheduled_at"] or "-",
            "published": item["published_at"] or "-",
            "error": (item["error_msg"] or "")[:30],
        })
    render(display, fmt=ctx.obj.get("format"), title="发布队列", columns=["id", "title", "status", "scheduled", "published", "error"])


@queue.command("clear")
@click.option("--status", type=click.Choice(["pending", "scheduled", "published", "failed"]), default=None,
              help="Only clear items with this status; omit to clear all")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def clear(status: str | None, yes: bool) -> None:
    """Clear the publish queue."""
    scope = f"status={status}" if status else "所有"
    if not yes and not click.confirm(f"确认清空 {scope} 队列？"):
        raise click.Abort()
    count = queue_clear(status)
    echo_success(f"已清空 {count} 条记录。")


@queue.command("remove")
@click.argument("item_id", type=int)
def remove(item_id: int) -> None:
    """Remove a single item from the queue."""
    if queue_remove(item_id):
        echo_success(f"已移除队列项 #{item_id}")
    else:
        echo_warn(f"未找到队列项 #{item_id}")


@queue.command("run")
@click.option("--hours", default=8.0, type=float, help="Time window in hours (default: 8)")
@click.option("--count", default=None, type=int, help="Max items to publish (default: all pending)")
@click.option("--dry-run", is_flag=True, help="Simulate without actually publishing")
def run(hours: float, count: int | None, dry_run: bool) -> None:
    """Start the scheduler — publish pending items over a random time window."""
    run_scheduler(hours=hours, count=count, dry_run=dry_run)
