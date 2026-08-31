"""User profile commands."""

from __future__ import annotations

import sys
from datetime import datetime

import click

from zhihu_cli.core.render import echo_info, render
from zhihu_cli.api import user as user_api
from zhihu_cli.client import ZhihuClient


@click.group()
def user() -> None:
    """User profiles."""
    pass


@user.command("profile")
@click.argument("id_or_url_token")
@click.pass_context
def profile(ctx: click.Context, id_or_url_token: str) -> None:
    """Show a user's public profile."""
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = user_api.fetch_profile(client, id_or_url_token)
        render(data, fmt=ctx.obj["format"], title=f"User {id_or_url_token}")
    finally:
        client.close()


@user.command("stats")
@click.option("--top", default=10, type=int, help="Show top N answers by likes")
@click.pass_context
def stats(ctx: click.Context, top: int) -> None:
    """Show engagement stats for all my answers and articles."""
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        me = user_api.fetch_self(client)
        url_token = me.get("url_token", "")
        name = me.get("name", "?")
        followers = me.get("follower_count", 0)
        total_voteup = me.get("voteup_count", 0)
        answer_count = me.get("answer_count", 0)
        article_count = me.get("articles_count", 0)

        echo_info(f"账号: {name} (@{url_token})")
        echo_info(f"粉丝: {followers}  总赞: {total_voteup}")
        echo_info(f"回答: {answer_count}  文章: {article_count}")
        echo_info("")

        answers = user_api.fetch_my_answers(client, url_token, limit=50)
        articles = user_api.fetch_my_articles(client, url_token, limit=20)

        answer_rows = []
        for a in answers:
            q = a.get("question", {})
            content = user_api.strip_html(a.get("content", ""))
            created = a.get("created_time", 0)
            dt = datetime.fromtimestamp(created).strftime("%m-%d %H:%M") if created else "?"
            answer_rows.append({
                "date": dt,
                "likes": a.get("voteup_count", 0),
                "comments": a.get("comment_count", 0),
                "chars": len(content),
                "title": q.get("title", "N/A")[:45],
            })

        answer_rows.sort(key=lambda r: r["likes"], reverse=True)

        total_answer_likes = sum(r["likes"] for r in answer_rows)
        total_answer_comments = sum(r["comments"] for r in answer_rows)
        zero_like_count = sum(1 for r in answer_rows if r["likes"] == 0)
        avg_chars = sum(r["chars"] for r in answer_rows) / len(answer_rows) if answer_rows else 0

        echo_info("── 回答概览 ──")
        echo_info(f"总赞: {total_answer_likes}  总评论: {total_answer_comments}")
        echo_info(f"0赞回答: {zero_like_count}/{len(answer_rows)} ({zero_like_count*100//len(answer_rows) if answer_rows else 0}%)")
        echo_info(f"平均字数: {avg_chars:.0f}")
        echo_info("")

        echo_info(f"── Top {top} 回答 ──")
        for r in answer_rows[:top]:
            echo_info(
                f"  [{r['date']}] 赞:{r['likes']:3d}  评:{r['comments']:2d}  "
                f"字:{r['chars']:5d}  | {r['title']}"
            )

        echo_info("")
        echo_info("── 文章 ──")
        total_article_likes = 0
        for art in articles:
            title = art.get("title", "N/A")[:45]
            likes = art.get("voteup_count", 0)
            comments = art.get("comment_count", 0)
            total_article_likes += likes
            echo_info(f"  赞:{likes:3d}  评:{comments:2d}  | {title}")

        if ctx.obj.get("format") == "json":
            import json
            json.dump({
                "profile": {
                    "name": name, "url_token": url_token,
                    "followers": followers, "total_voteup": total_voteup,
                },
                "answers": answer_rows,
                "summary": {
                    "total_answer_likes": total_answer_likes,
                    "total_article_likes": total_article_likes,
                    "zero_like_pct": zero_like_count * 100 // len(answer_rows) if answer_rows else 0,
                    "avg_chars": round(avg_chars),
                },
            }, sys.stdout, ensure_ascii=False, indent=2)
    finally:
        client.close()
