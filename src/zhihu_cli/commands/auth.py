"""Auth commands for Zhihu."""

from __future__ import annotations

import sys

import click

from zhihu_cli.core.render import render
from zhihu_cli.auth_provider import ZhihuAuthProvider


@click.group()
def auth() -> None:
    """Login, logout, and session status."""
    pass


@auth.command("login")
@click.option("--manual", is_flag=True, help="Paste cookies manually instead of QR login")
@click.pass_context
def login_cmd(ctx: click.Context, manual: bool) -> None:
    ZhihuAuthProvider().login(manual=manual)


@auth.command("logout")
@click.pass_context
def logout_cmd(ctx: click.Context) -> None:
    ZhihuAuthProvider().logout()


@auth.command("status")
@click.pass_context
def status_cmd(ctx: click.Context) -> None:
    ZhihuAuthProvider().status()


@auth.command("whoami")
@click.pass_context
def whoami_cmd(ctx: click.Context) -> None:
    provider = ZhihuAuthProvider()
    info = provider.whoami()
    if info is None:
        sys.exit(10)
    render(info, fmt=ctx.obj["format"], columns=["name", "url_token", "headline"], title="Current user")
