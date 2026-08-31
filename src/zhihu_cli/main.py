"""Zhihu CLI entry point."""

from __future__ import annotations

import click

from zhihu_cli.core.render import set_no_color


class AliasGroup(click.Group):
    """Click group that supports command aliases."""


@click.group(cls=AliasGroup)
@click.option("--debug", is_flag=True, default=False, help="Print HTTP debug traces (secrets redacted)")
@click.option("--format", "fmt", type=click.Choice(["json", "table", "csv", "markdown"]), default=None, help="Output format")
@click.option("--no-color", is_flag=True, default=False, help="Disable colored output")
@click.option("--yes", "-y", is_flag=True, default=False, help="Skip confirmations")
@click.option("--dry-run", is_flag=True, default=False, help="Parse only, don't submit")
@click.version_option(package_name="zhihu-cli", prog_name="zhihu")
@click.pass_context
def cli(ctx: click.Context, debug: bool, fmt: str | None, no_color: bool, yes: bool, dry_run: bool) -> None:
    """知乎 CLI — 热榜、搜索、问答、文章、想法"""
    ctx.ensure_object(dict)
    ctx.obj["debug"] = debug
    ctx.obj["format"] = fmt
    ctx.obj["no_color"] = no_color
    ctx.obj["yes"] = yes
    ctx.obj["dry_run"] = dry_run
    ctx.obj["platform"] = "zhihu"
    if no_color:
        set_no_color(True)


# ── Register command groups ──────────────────────────────

from zhihu_cli.commands.auth import auth  # noqa: E402
from zhihu_cli.commands.hot import hot  # noqa: E402
from zhihu_cli.commands.search import search  # noqa: E402
from zhihu_cli.commands.question import question  # noqa: E402
from zhihu_cli.commands.answer import answer  # noqa: E402
from zhihu_cli.commands.article import article  # noqa: E402
from zhihu_cli.commands.pin import pin  # noqa: E402
from zhihu_cli.commands.user import user  # noqa: E402
from zhihu_cli.commands.comment import comment  # noqa: E402
from zhihu_cli.commands.notification import notification  # noqa: E402
from zhihu_cli.commands.queue import queue  # noqa: E402

cli.add_command(auth)
cli.add_command(hot)
cli.add_command(search)
cli.add_command(question)
cli.add_command(answer)
cli.add_command(article)
cli.add_command(pin)
cli.add_command(user)
cli.add_command(comment)
cli.add_command(notification)
cli.add_command(queue)
