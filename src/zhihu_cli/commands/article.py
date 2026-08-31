"""Article commands."""

from __future__ import annotations

from pathlib import Path

import click

from zhihu_cli.core.config import load_credentials
from zhihu_cli.core.cooldown import check_cooldown, record_publish
from zhihu_cli.core.render import echo_info, echo_success, render
from zhihu_cli.api import article as article_api
from zhihu_cli.client import ZhihuClient, load_content_text


@click.group()
def article() -> None:
    """Create, list, and manage Zhihu articles."""
    pass


def _guard_write(ctx: click.Context, message: str) -> None:
    if ctx.obj.get("dry_run"):
        echo_info("Dry run — no request sent.")
        raise click.Abort()
    if not ctx.obj.get("yes") and not click.confirm(message):
        raise click.Abort()


def _mine_url_token() -> str:
    creds = load_credentials("zhihu")
    token = creds.get("user", {}).get("url_token")
    if not token:
        raise click.ClickException("Not logged in or missing url_token — run `zhihu auth login`.")
    return str(token)


@article.command("list")
@click.option(
    "--mine/--no-mine",
    default=True,
    show_default=True,
    help="List the logged-in user's articles (default: on)",
)
@click.option("--limit", default=20, show_default=True, type=int)
@click.pass_context
def list_cmd(ctx: click.Context, mine: bool, limit: int) -> None:
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        if not mine:
            raise click.UsageError("Only personal article listings are supported; remove --no-mine.")
        token = _mine_url_token()
        rows = article_api.list_articles(client, url_token=token, limit=limit)
        render(rows, fmt=ctx.obj["format"], title="Articles")
    finally:
        client.close()


@article.command("view")
@click.argument("article_id")
@click.pass_context
def view(ctx: click.Context, article_id: str) -> None:
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = article_api.fetch_article(client, article_id)
        render(data, fmt=ctx.obj["format"], title=f"Article {article_id}")
    finally:
        client.close()


@article.command("create")
@click.option("--title", required=True)
@click.option("--content", required=True, help="Body text or @file")
@click.option("--column", "column_slug", default=None, help="Column name or slug when publishing to a column")
@click.pass_context
def create(ctx: click.Context, title: str, content: str, column_slug: str | None) -> None:
    body = load_content_text(content)
    check_cooldown("zhihu")
    _guard_write(ctx, "Create this article?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = article_api.create_article(
            client,
            title=title,
            content=body,
            column_slug=column_slug,
        )
        record_publish("zhihu")
        render(data, fmt=ctx.obj["format"], title="Created article")
        echo_success("Article created.")
    finally:
        client.close()


@article.command("edit")
@click.argument("article_id")
@click.option("--title", default=None)
@click.option("--content", default=None, help="Body or @file")
@click.pass_context
def edit(ctx: click.Context, article_id: str, title: str | None, content: str | None) -> None:
    if title is None and content is None:
        raise click.UsageError("Provide at least one of --title / --content")
    body = load_content_text(content) if content is not None else None
    _guard_write(ctx, f"Update article {article_id}?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = article_api.update_article(
            client,
            article_id,
            title=title,
            content=body,
        )
        render(data, fmt=ctx.obj["format"], title="Updated article")
        echo_success("Article updated.")
    finally:
        client.close()


@article.command("delete")
@click.argument("article_id")
@click.pass_context
def delete_cmd(ctx: click.Context, article_id: str) -> None:
    _guard_write(ctx, f"Delete article {article_id}?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = article_api.delete_article(client, article_id)
        if data:
            render(data, fmt=ctx.obj["format"], title="Delete result")
        echo_success("Article deleted.")
    finally:
        client.close()


@article.command("export")
@click.argument("article_id")
@click.option(
    "--output",
    type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
    default=".",
    show_default=True,
    help="Directory for exported markdown",
)
@click.pass_context
def export_cmd(ctx: click.Context, article_id: str, output: Path) -> None:
    import re
    safe_id = re.sub(r"[^a-zA-Z0-9_\-]", "_", article_id)
    if not safe_id:
        raise click.ClickException(f"Invalid article_id: {article_id}")

    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = article_api.fetch_article(client, article_id)
        title = str(data.get("title") or article_id)
        body = str(data.get("content") or "")
        output.mkdir(parents=True, exist_ok=True)
        path = (output / f"{safe_id}.md").resolve()
        if not path.is_relative_to(output.resolve()):
            raise click.ClickException("Path traversal detected — aborting export")
        path.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
        echo_success(f"Wrote {path}")
    finally:
        client.close()
