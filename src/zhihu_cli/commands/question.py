"""Question commands."""

from __future__ import annotations

import click

from zhihu_cli.core.render import render
from zhihu_cli.api import question as question_api
from zhihu_cli.client import ZhihuClient


@click.group()
def question() -> None:
    """Fetch questions and answers."""
    pass


@question.command("view")
@click.argument("question_id")
@click.pass_context
def view(ctx: click.Context, question_id: str) -> None:
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = question_api.fetch_question(client, question_id)
        render(data, fmt=ctx.obj["format"], title=f"Question {question_id}")
    finally:
        client.close()


@question.command("answers")
@click.argument("question_id")
@click.option(
    "--sort",
    type=click.Choice(["default", "score", "created"]),
    default="default",
    show_default=True,
)
@click.option("--limit", default=20, show_default=True, type=int)
@click.pass_context
def answers(ctx: click.Context, question_id: str, sort: str, limit: int) -> None:
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        rows = question_api.fetch_answers(
            client,
            question_id,
            sort=sort,
            limit=limit,
        )
        render(rows, fmt=ctx.obj["format"], title=f"Answers: {question_id}")
    finally:
        client.close()
