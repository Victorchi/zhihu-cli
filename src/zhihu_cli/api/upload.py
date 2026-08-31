"""Zhihu upload helpers (images)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from zhihu_cli.client import ZhihuClient


def upload_image(client: ZhihuClient, image_path: str | Path) -> dict[str, Any]:
    path = Path(image_path).expanduser()
    raw = path.read_bytes()
    files = {"picture": (path.name, raw, "application/octet-stream")}
    return client.post_multipart("/uploaded_images", files=files)
