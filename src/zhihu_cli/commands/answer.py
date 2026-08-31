"""Answer commands."""

from __future__ import annotations

import click

from zhihu_cli.core.cooldown import check_cooldown, record_publish
from zhihu_cli.core.render import echo_info, echo_success, render
from zhihu_cli.api import answer as answer_api
from zhihu_cli.client import ZhihuClient, load_content_text


@click.group()
def answer() -> None:
    """View or edit answers."""
    pass


def _guard_write(ctx: click.Context, message: str) -> None:
    if ctx.obj.get("dry_run"):
        echo_info("Dry run — no request sent.")
        raise click.Abort()
    if not ctx.obj.get("yes") and not click.confirm(message):
        raise click.Abort()


@answer.command("view")
@click.argument("answer_id")
@click.pass_context
def view(ctx: click.Context, answer_id: str) -> None:
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = answer_api.fetch_answer(client, answer_id)
        render(data, fmt=ctx.obj["format"], title=f"Answer {answer_id}")
    finally:
        client.close()


@answer.command("create")
@click.option("--question", required=True, help="Question ID")
@click.option("--content", required=True, help="Answer HTML/markdown, or @path for file")
@click.pass_context
def create(ctx: click.Context, question: str, content: str) -> None:
    text = load_content_text(content)
    check_cooldown("zhihu")
    _guard_write(ctx, f"Post answer to question {question}?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = answer_api.create_answer(client, question, text)
        record_publish("zhihu")
        render(data, fmt=ctx.obj["format"], title="Created answer")
        echo_success("Answer submitted.")
    finally:
        client.close()


@answer.command("edit")
@click.argument("answer_id")
@click.option("--content", required=True, help="New content, or @path for file")
@click.pass_context
def edit(ctx: click.Context, answer_id: str, content: str) -> None:
    text = load_content_text(content)
    _guard_write(ctx, f"Update answer {answer_id}?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = answer_api.update_answer(client, answer_id, text)
        render(data, fmt=ctx.obj["format"], title="Updated answer")
        echo_success("Answer updated.")
    finally:
        client.close()


@answer.command("delete")
@click.argument("answer_id")
@click.pass_context
def delete_cmd(ctx: click.Context, answer_id: str) -> None:
    _guard_write(ctx, f"Delete answer {answer_id}?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = answer_api.delete_answer(client, answer_id)
        if data:
            render(data, fmt=ctx.obj["format"], title="Delete result")
        echo_success("Answer deleted.")
    finally:
        client.close()
