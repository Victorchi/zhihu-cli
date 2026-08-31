"""Pin (想法) commands."""

from __future__ import annotations

from pathlib import Path

import click

from zhihu_cli.core.config import load_credentials
from zhihu_cli.core.cooldown import check_cooldown, record_publish
from zhihu_cli.core.render import echo_info, echo_success, render
from zhihu_cli.api import pin as pin_api
from zhihu_cli.api import upload as upload_api
from zhihu_cli.client import ZhihuClient, load_content_text


@click.group()
def pin() -> None:
    """Manage Zhihu pins (ideas)."""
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


def _hash_from_upload(payload: dict) -> list[str]:
    for key in ("hash", "img_hash"):
        val = payload.get(key)
        if val:
            return [str(val)]
    src = payload.get("src")
    if isinstance(src, str) and src:
        return [src]
    inner = payload.get("data")
    if isinstance(inner, dict):
        return _hash_from_upload(inner)
    return []


@pin.command("list")
@click.option("--limit", default=20, show_default=True, type=int)
@click.pass_context
def list_cmd(ctx: click.Context, limit: int) -> None:
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        rows = pin_api.list_pins(client, url_token=_mine_url_token(), limit=limit)
        render(rows, fmt=ctx.obj["format"], title="Pins")
    finally:
        client.close()


@pin.command("create")
@click.option("--content", required=True, help="Pin text")
@click.option("--image", type=click.Path(path_type=Path, exists=True), default=None)
@click.pass_context
def create(ctx: click.Context, content: str, image: Path | None) -> None:
    text = load_content_text(content)
    check_cooldown("zhihu")
    _guard_write(ctx, "Publish this pin?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        tokens: list[str] | None = None
        if image is not None:
            up = upload_api.upload_image(client, image)
            tokens = _hash_from_upload(up) or None
        data = pin_api.create_pin(client, content=text, image_tokens=tokens)
        record_publish("zhihu")
        render(data, fmt=ctx.obj["format"], title="Created pin")
        echo_success("Pin published.")
    finally:
        client.close()


@pin.command("delete")
@click.argument("pin_id")
@click.pass_context
def delete_cmd(ctx: click.Context, pin_id: str) -> None:
    _guard_write(ctx, f"Delete pin {pin_id}?")
    client = ZhihuClient(debug=ctx.obj["debug"])
    try:
        data = pin_api.delete_pin(client, pin_id)
        if data:
            render(data, fmt=ctx.obj["format"], title="Delete result")
        echo_success("Pin deleted.")
    finally:
        client.close()
