"""Search command."""

from __future__ import annotations

import click

from zhihu_cli.core.render import render
from zhihu_cli.api import search as search_api
from zhihu_cli.client import ZhihuClient


@click.command("search")
@click.argument("keyword")
@click.option(
    "--type",
    "type_",
    type=click.Choice(["question", "answer", "article", "user"]),
    default="question",
    show_default=True,
    help="Search vertical",
)
@click.option(
    "--sort",
    type=click.Choice(["relevance", "score", "created"]),
    default="relevance",
    show_default=True,
)
@click.option("--limit", default=20, show_default=True, type=int)
@click.pass_context
def search(
    ctx: click.Context,
    keyword: str,
    type_: str,
    sort: str,
    limit: int,
) -> None:
    """Search Zhihu content."""
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        rows = search_api.search(
            client,
            keyword,
            type_=type_,
            sort=sort,
            limit=limit,
        )
        render(rows, fmt=ctx.obj["format"], title="Search results")
    finally:
        client.close()
