"""Zhihu platform HTTP client — x-zse-96 signing, CSRF handling."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from zhihu_cli.core.client import BaseClient
from zhihu_cli.core.config import load_credentials
from zhihu_cli.core.errors import APIError, NetworkError
from zhihu_cli.signature import sign


def load_content_text(content: str) -> str:
    """Expand @file paths to file contents; otherwise return the string as-is."""
    if content.startswith("@"):
        return Path(content[1:]).expanduser().read_text(encoding="utf-8")
    return content


class ZhihuClient(BaseClient):
    platform = "zhihu"
    base_url = "https://www.zhihu.com"

    def _build_cookies(self) -> dict[str, str]:
        creds = load_credentials(self.platform)
        return creds.get("cookies", {})

    def _build_headers(self) -> dict[str, str]:
        headers = super()._build_headers()
        headers["Referer"] = "https://www.zhihu.com/"
        headers["x-requested-with"] = "fetch"
        return headers

    def _inject_platform_headers(
        self, headers: dict[str, str], method: str, url: str
    ) -> dict[str, str]:
        cookies = self._credentials.get("cookies", {})
        xsrf = cookies.get("_xsrf", "")
        if xsrf:
            headers["x-xsrftoken"] = xsrf
        if "/api/" in url:
            headers["x-zse-96"] = sign(url, cookies)
        return headers

    @staticmethod
    def _parse_json(resp: httpx.Response) -> dict[str, Any]:
        """Parse JSON response, raising APIError on decode failure."""
        try:
            return resp.json()
        except (json.JSONDecodeError, ValueError) as e:
            raise APIError(
                f"Invalid JSON response: {e}",
                status_code=resp.status_code,
            )

    def get_api(
        self, path: str, *, params: dict[str, Any] | None = None, **kwargs: Any
    ) -> dict[str, Any]:
        """GET a Zhihu API endpoint and return parsed JSON."""
        if not path.startswith("/api"):
            path = f"/api/v4{path}"
        resp = self.get(path, params=params, **kwargs)
        return self._parse_json(resp)

    def post_api(
        self, path: str, *, json_data: dict[str, Any] | None = None, **kwargs: Any
    ) -> dict[str, Any]:
        if not path.startswith("/api"):
            path = f"/api/v4{path}"
        self.require_auth()
        resp = self.post(path, json_data=json_data, **kwargs)
        return self._parse_json(resp)

    def put_api(
        self, path: str, *, json_data: dict[str, Any] | None = None, **kwargs: Any
    ) -> dict[str, Any]:
        if not path.startswith("/api"):
            path = f"/api/v4{path}"
        self.require_auth()
        resp = self.put(path, json_data=json_data, **kwargs)
        return self._parse_json(resp)

    def delete_api(self, path: str, **kwargs: Any) -> dict[str, Any]:
        if not path.startswith("/api"):
            path = f"/api/v4{path}"
        self.require_auth()
        resp = self.delete(path, **kwargs)
        if not resp.content:
            return {}
        return self._parse_json(resp)

    def zhuanlan_request(
        self,
        method: str,
        path: str,
        *,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Authenticated request to zhuanlan.zhihu.com (article drafts/publish)."""
        self.require_auth()
        self.limiter.acquire("write")

        url = f"https://zhuanlan.zhihu.com{path}"
        cookies = self._credentials.get("cookies", {})
        cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())

        headers = self._build_headers()
        headers["Cookie"] = cookie_str
        headers["Referer"] = "https://zhuanlan.zhihu.com/"
        xsrf = cookies.get("_xsrf", "")
        if xsrf:
            headers["x-xsrftoken"] = xsrf

        self._debug_request(method, url, headers)

        try:
            resp = httpx.request(
                method, url, headers=headers, json=json_data, timeout=30.0,
            )
        except httpx.TimeoutException as e:
            raise NetworkError(f"Request timed out: {e}")
        except httpx.ConnectError as e:
            raise NetworkError(f"Connection failed: {e}")

        self._debug_response(resp)
        self._classify_error(resp)
        if not resp.content:
            return {}
        return self._parse_json(resp)

    def post_multipart(
        self,
        path: str,
        *,
        files: dict[str, Any],
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """POST multipart (e.g. image upload)."""
        if not path.startswith("/api"):
            path = f"/api/v4{path}"
        self.require_auth()
        self.limiter.acquire("write")
        url = path if path.startswith("http") else f"{self.base_url}{path}"
        headers = dict(self.client.headers)
        headers = self._inject_platform_headers(headers, "POST", url)
        for key in ("Content-Type", "content-type"):
            headers.pop(key, None)
        self._debug_request("POST", url, headers)
        try:
            resp = self.client.post(path, files=files, data=data, headers=headers)
        except httpx.TimeoutException as e:
            raise NetworkError(f"Request timed out: {e}")
        except httpx.ConnectError as e:
            raise NetworkError(f"Connection failed: {e}")
        self._debug_response(resp)
        self._classify_error(resp)
        return self._parse_json(resp)
