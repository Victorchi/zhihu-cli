"""Hot list command."""

from __future__ import annotations

from typing import Any

import click

from zhihu_cli.core.render import render
from zhihu_cli.client import ZhihuClient


def _normalize_hot(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    data = payload.get("data", [])
    if not isinstance(data, list):
        return rows
    for i, item in enumerate(data, 1):
        if not isinstance(item, dict):
            continue
        target = item.get("target") or item
        if not isinstance(target, dict):
            target = {}
        title = ""
        excerpt = ""
        heat = ""
        ta = target.get("title_area")
        if isinstance(ta, dict):
            title = str(ta.get("text") or ta.get("title") or "")
        ea = target.get("excerpt_area")
        if isinstance(ea, dict):
            excerpt = str(ea.get("text") or "")
        ma = target.get("metrics_area")
        if isinstance(ma, dict):
            heat = str(ma.get("text") or "")
        if not title:
            q = target.get("question")
            if isinstance(q, dict):
                title = str(q.get("title") or "")
        if not title:
            title = str(target.get("title") or target.get("name") or "")
        rows.append({"rank": i, "title": title, "excerpt": excerpt, "heat": heat})
    return rows


@click.command("hot")
@click.option("--limit", default=50, show_default=True, type=int, help="Max items to include from feed")
@click.pass_context
def hot(ctx: click.Context, limit: int) -> None:
    """Show Zhihu hot list (top story)."""
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        payload = client.get_api("/api/v3/feed/topstory/hot-lists/total")
        rows = _normalize_hot(payload)[:limit]
        render(rows, fmt=ctx.obj["format"], columns=["rank", "title", "excerpt", "heat"], title="Hot")
    finally:
        client.close()
