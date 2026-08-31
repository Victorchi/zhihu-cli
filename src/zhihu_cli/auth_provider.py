"""Zhihu authentication: browser-based QR login, cookie validation, /me profile."""

from __future__ import annotations

import time
from typing import Any

import click
import httpx

from zhihu_cli.core.client import DEFAULT_UA
from zhihu_cli.core.auth import AuthProvider


_ZHIHU_ORIGIN = "https://www.zhihu.com"


def _me_headers() -> dict[str, str]:
    return {
        "User-Agent": DEFAULT_UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": f"{_ZHIHU_ORIGIN}/",
        "x-requested-with": "fetch",
    }


def _parse_me_body(data: dict[str, Any]) -> dict[str, Any]:
    root = data.get("data", data) if isinstance(data.get("data"), dict) else data
    return {
        "name": root.get("name", ""),
        "url_token": str(root.get("url_token", "")),
        "headline": root.get("headline", ""),
        "id": root.get("id"),
    }


def _browser_qr_login() -> dict[str, str]:
    """Launch Chromium to Zhihu sign-in page and wait for QR scan login."""
    from playwright.sync_api import sync_playwright

    cookies: dict[str, str] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        click.echo("正在打开知乎登录页面...", err=True)
        page.goto("https://www.zhihu.com/signin", wait_until="domcontentloaded")

        click.echo("请用知乎 App 扫描浏览器中的二维码", err=True)
        click.echo("登录成功后将自动关闭浏览器...", err=True)

        # Wait until login succeeds — detect by z_c0 cookie or URL change
        deadline = time.monotonic() + 300.0
        while time.monotonic() < deadline:
            time.sleep(2.0)
            browser_cookies = context.cookies("https://www.zhihu.com")
            cookie_map = {c["name"]: c["value"] for c in browser_cookies}
            if cookie_map.get("z_c0"):
                cookies = cookie_map
                click.echo("扫码成功，正在提取登录凭证...", err=True)
                break

        browser.close()

    return cookies


class ZhihuAuthProvider(AuthProvider):
    platform = "zhihu"

    def qr_login(self) -> dict[str, Any]:
        cookies = _browser_qr_login()
        if not cookies.get("z_c0"):
            return {}

        user = self.validate_cookies(cookies)
        if user is not None:
            return {"cookies": cookies, "user": user, "method": "qr"}
        return {}

    def validate_cookies(self, cookies: dict[str, str]) -> dict[str, Any] | None:
        headers = _me_headers()
        xsrf = cookies.get("_xsrf", "")
        if xsrf:
            headers["x-xsrftoken"] = xsrf
        with httpx.Client(
            base_url=_ZHIHU_ORIGIN,
            headers=headers,
            cookies=cookies,
            follow_redirects=True,
            timeout=httpx.Timeout(30.0, connect=10.0),
        ) as client:
            r = client.get("/api/v4/me")
            if r.status_code >= 400:
                return None
            try:
                data = r.json()
            except Exception:
                return None
            user = _parse_me_body(data)
            if not user.get("name") and not user.get("url_token"):
                return None
            return user

    def get_user_info(self, credentials: dict[str, Any]) -> dict[str, Any]:
        cookies = credentials.get("cookies", {})
        user = self.validate_cookies(cookies)
        if user is None:
            raise RuntimeError("Session invalid")
        return user
