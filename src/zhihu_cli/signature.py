"""Zhihu x-zse-96 request signature (stub).

The real x-zse-96 algorithm is not implemented here; replace this module when
a correct signer is available.
"""

from __future__ import annotations

import click

from zhihu_cli.core.errors import SignatureError

SIGNATURE_IMPL_VERSION = "stub-0"

_warned = False


def sign(url: str, cookies: dict[str, str]) -> str:
    """Return the x-zse-96 header value for the given absolute request URL and cookies.

    Raises SignatureError if the stub is used for write operations.
    """
    global _warned
    if not _warned:
        click.echo(
            click.style(
                "Warning: x-zse-96 signing is not implemented (stub). "
                "Authenticated or protected API calls may fail until replaced.",
                fg="yellow",
            ),
            err=True,
        )
        _warned = True
    del url, cookies
    return f"2.0|{SIGNATURE_IMPL_VERSION}|unsigned"


def require_real_signature() -> None:
    """Gate for write operations that definitely need a valid signature."""
    if SIGNATURE_IMPL_VERSION.startswith("stub"):
        raise SignatureError(
            "x-zse-96 signing is required for this operation but only a stub is available"
        )
