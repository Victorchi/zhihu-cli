"""Comment commands — reply, delete, list."""

from __future__ import annotations

import click

from zhihu_cli.core.render import echo_info, echo_success, render
from zhihu_cli.api import comment as comment_api
from zhihu_cli.client import load_content_text


@click.group()
def comment() -> None:
    """Manage comments on answers and questions."""
    pass


def _guard_write(ctx: click.Context, message: str) -> None:
    if ctx.obj.get("dry_run"):
        echo_info("Dry run — no request sent.")
        raise click.Abort()
    if not ctx.obj.get("yes") and not click.confirm(message):
        raise click.Abort()


@comment.command("reply")
@click.option("--answer", "answer_id", required=True, help="Answer ID the comment belongs to")
@click.option("--comment-id", "reply_to_id", required=True, type=int, help="Comment ID to reply to")
@click.option("--root-id", "root_comment_id", required=False, type=int, default=None, help="Root comment ID (defaults to comment-id)")
@click.option("--content", required=True, help="Reply text or @file")
@click.pass_context
def reply_cmd(
    ctx: click.Context,
    answer_id: str,
    reply_to_id: int,
    root_comment_id: int | None,
    content: str,
) -> None:
    """Reply to a comment."""
    text = load_content_text(content)
    _guard_write(ctx, f"Reply to comment {reply_to_id}?")

    data = comment_api.reply_comment(
        answer_id=answer_id,
        content=text,
        reply_to_id=reply_to_id,
        root_comment_id=root_comment_id or reply_to_id,
    )
    render(data, fmt=ctx.obj["format"], title="Reply sent")
    status = "reviewing" if data.get("reviewing") else "posted"
    echo_success(f"Comment {data.get('id')} — {status}")


@comment.command("post")
@click.option("--answer", "answer_id", default=None, help="Answer ID to comment on")
@click.option("--question", "question_id", default=None, help="Question ID to comment on")
@click.option("--content", required=True, help="Comment text or @file")
@click.pass_context
def post_cmd(ctx: click.Context, answer_id: str | None, question_id: str | None, content: str) -> None:
    """Post a top-level comment on an answer or question."""
    if not answer_id and not question_id:
        raise click.UsageError("Provide --answer or --question")
    text = load_content_text(content)
    target = f"answer {answer_id}" if answer_id else f"question {question_id}"
    _guard_write(ctx, f"Comment on {target}?")

    if answer_id:
        data = comment_api.comment_on_answer(answer_id=answer_id, content=text)
    else:
        data = comment_api.comment_on_question(question_id=question_id, content=text)

    render(data, fmt=ctx.obj["format"], title="Comment posted")
    echo_success(f"Comment {data.get('id')} posted")


@comment.command("delete")
@click.argument("comment_id")
@click.pass_context
def delete_cmd(ctx: click.Context, comment_id: str) -> None:
    """Delete a comment by ID."""
    _guard_write(ctx, f"Delete comment {comment_id}?")
    comment_api.delete_comment(comment_id)
    echo_success(f"Comment {comment_id} deleted")


@comment.command("list")
@click.option("--answer", "answer_id", default=None, help="List comments on this answer")
@click.option("--question", "question_id", default=None, help="List comments on this question")
@click.option("--limit", default=20, show_default=True, type=int)
@click.pass_context
def list_cmd(ctx: click.Context, answer_id: str | None, question_id: str | None, limit: int) -> None:
    """List comments on an answer or question."""
    if not answer_id and not question_id:
        raise click.UsageError("Provide --answer or --question")

    if answer_id:
        data = comment_api.list_comments("answer", answer_id, limit=limit)
    else:
        data = comment_api.list_comments("question", question_id, limit=limit)

    items = data.get("data", [data]) if isinstance(data, dict) else [data]
    rows = []
    for c in items:
        if isinstance(c, dict) and c.get("id"):
            author = c.get("author", {}).get("member", {})
            rows.append({
                "id": c["id"],
                "author": author.get("name", ""),
                "content": c.get("content", "")[:80],
                "time": c.get("created_time", ""),
            })

    render(rows or items, fmt=ctx.obj["format"], title="Comments", columns=["id", "author", "content", "time"])
