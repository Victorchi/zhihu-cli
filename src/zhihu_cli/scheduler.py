"""Publish queue scheduler — random-interval posting over a time window."""

from __future__ import annotations

import random
import signal
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import click

from zhihu_cli.core.cooldown import record_publish
from zhihu_cli.core.errors import APIError, AuthError, RateLimitError
from zhihu_cli.core.render import echo_error, echo_info, echo_success, echo_warn

DB_PATH = Path(__file__).resolve().parents[2] / ".memory" / "brain.db"

MIN_GAP_MINUTES = 20
MAX_JITTER_MINUTES = 8


def _get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def queue_add(
    platform: str,
    type_: str,
    target_id: str,
    content: str,
    title: str | None = None,
) -> int:
    """Insert a pending item into the publish queue. Returns row id."""
    conn = _get_db()
    try:
        cur = conn.execute(
            """INSERT INTO publish_queue (platform, type, target_id, title, content, status)
               VALUES (?, ?, ?, ?, ?, 'pending')""",
            (platform, type_, target_id, title, content),
        )
        conn.commit()
        return cur.lastrowid  # type: ignore[return-value]
    finally:
        conn.close()


def queue_list(
    platform: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    conn = _get_db()
    try:
        sql = "SELECT id, platform, type, target_id, title, content, status, scheduled_at, published_at, error_msg, created_at FROM publish_queue WHERE 1=1"
        params: list[Any] = []
        if platform:
            sql += " AND platform = ?"
            params.append(platform)
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY id"
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def queue_clear(status: str | None = None) -> int:
    conn = _get_db()
    try:
        if status:
            cur = conn.execute("DELETE FROM publish_queue WHERE status = ?", (status,))
        else:
            cur = conn.execute("DELETE FROM publish_queue")
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def queue_remove(item_id: int) -> bool:
    conn = _get_db()
    try:
        cur = conn.execute("DELETE FROM publish_queue WHERE id = ?", (item_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def _generate_schedule(count: int, hours: float) -> list[float]:
    """Generate `count` random delays (seconds from now) spread over `hours`.

    Guarantees MIN_GAP_MINUTES between consecutive posts and adds jitter
    to avoid patterns.
    """
    total_seconds = hours * 3600
    min_gap = MIN_GAP_MINUTES * 60

    if count <= 0:
        return []
    if count == 1:
        delay = random.uniform(60, total_seconds - 60)
        return [delay]

    required = min_gap * (count - 1)
    if required >= total_seconds:
        return [min_gap * i for i in range(count)]

    points: list[float] = []
    available = total_seconds - required
    for i in range(count):
        base = min_gap * i + random.uniform(0, available / count)
        jitter = random.uniform(-MAX_JITTER_MINUTES * 60, MAX_JITTER_MINUTES * 60)
        point = max(30, base + jitter)
        points.append(point)

    points.sort()

    for i in range(1, len(points)):
        if points[i] - points[i - 1] < min_gap:
            points[i] = points[i - 1] + min_gap + random.uniform(0, 120)

    if points[-1] > total_seconds:
        scale = (total_seconds - 60) / points[-1]
        points = [max(30, p * scale) for p in points]

    return points


def _update_status(
    item_id: int,
    status: str,
    *,
    scheduled_at: str | None = None,
    result_id: str | None = None,
    error_msg: str | None = None,
) -> None:
    conn = _get_db()
    try:
        sets = ["status = ?"]
        params: list[Any] = [status]
        if scheduled_at:
            sets.append("scheduled_at = ?")
            params.append(scheduled_at)
        if status == "published":
            sets.append("published_at = datetime('now', 'localtime')")
        if result_id:
            sets.append("result_id = ?")
            params.append(result_id)
        if error_msg:
            sets.append("error_msg = ?")
            params.append(error_msg)
        params.append(item_id)
        conn.execute(f"UPDATE publish_queue SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
    finally:
        conn.close()


def _publish_one(item: dict[str, Any]) -> dict[str, Any]:
    """Publish a single queue item. Returns API response."""
    platform = item["platform"]
    type_ = item["type"]

    if platform == "zhihu":
        from zhihu_cli.client import ZhihuClient

        client = ZhihuClient(debug=False)
        try:
            if type_ == "answer":
                from zhihu_cli.api import answer as answer_api
                return answer_api.create_answer(client, item["target_id"], item["content"])
            elif type_ == "article":
                from zhihu_cli.api import article as article_api
                return article_api.create_article(client, item["title"] or "Untitled", item["content"])
            else:
                raise ValueError(f"Unsupported type: {type_}")
        finally:
            client.close()
    else:
        raise ValueError(f"Unsupported platform: {platform}")


_stop = False


def _handle_signal(signum: int, frame: Any) -> None:
    global _stop
    _stop = True
    echo_warn("收到中断信号，当前任务完成后停止...")


def run_scheduler(hours: float = 8.0, count: int | None = None, dry_run: bool = False) -> None:
    """Main scheduler loop: pick pending items, generate random times, publish."""
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    items = queue_list(status="pending")
    if not items:
        echo_warn("发布队列为空，没有待发布内容。")
        return

    if count:
        items = items[:count]

    delays = _generate_schedule(len(items), hours)
    now = datetime.now()

    echo_info(f"调度 {len(items)} 条内容，{hours} 小时内随机发布")
    echo_info(f"开始时间: {now.strftime('%H:%M')}  结束时间: {(now + timedelta(hours=hours)).strftime('%H:%M')}")
    echo_info("")

    for i, (item, delay) in enumerate(zip(items, delays)):
        scheduled_time = now + timedelta(seconds=delay)
        _update_status(item["id"], "scheduled", scheduled_at=scheduled_time.strftime("%Y-%m-%d %H:%M:%S"))
        echo_info(f"  [{i+1}] {item['title'] or item['target_id']} → {scheduled_time.strftime('%H:%M:%S')}")

    echo_info("")

    published = 0
    failed = 0
    last_publish_time: float = 0

    for i, (item, delay) in enumerate(zip(items, delays)):
        if _stop:
            echo_warn(f"中断退出，已发布 {published} 条，跳过 {len(items) - i} 条")
            break

        elapsed = (datetime.now() - now).total_seconds()
        wait = max(0, delay - elapsed)

        # After resume from sleep: if multiple items are overdue,
        # enforce minimum gap so they don't all fire at once
        if wait == 0 and last_publish_time > 0:
            since_last = time.time() - last_publish_time
            cooldown = MIN_GAP_MINUTES * 60
            if since_last < cooldown:
                wait = cooldown - since_last + random.uniform(30, 180)
                echo_warn(f"检测到堆积，等待 {wait/60:.1f} 分钟后继续（防集中）...")

        if wait > 0:
            scheduled_time = now + timedelta(seconds=delay)
            if not (last_publish_time > 0 and delay - elapsed <= 0):
                echo_info(f"等待 {wait/60:.1f} 分钟，下一条 [{i+1}] 将在 {scheduled_time.strftime('%H:%M:%S')} 发布...")

            sleep_end = time.time() + wait
            while time.time() < sleep_end and not _stop:
                time.sleep(min(5, sleep_end - time.time()))

            if _stop:
                echo_warn(f"中断退出，已发布 {published} 条")
                break

        title = item["title"] or item["target_id"]
        echo_info(f"[{i+1}/{len(items)}] 正在发布: {title}")

        if dry_run:
            echo_success(f"[DRY RUN] 模拟发布成功: {title}")
            _update_status(item["id"], "published")
            published += 1
            continue

        try:
            result = _publish_one(item)
            result_id = str(result.get("id", ""))
            _update_status(item["id"], "published", result_id=result_id)
            record_publish(item["platform"])
            echo_success(f"发布成功: {title} (id={result_id})")
            published += 1
            last_publish_time = time.time()
        except (AuthError, RateLimitError) as e:
            _update_status(item["id"], "failed", error_msg=str(e))
            echo_error(f"发布失败 (认证/限流): {title} — {e}")
            failed += 1
            if isinstance(e, AuthError):
                echo_error("认证失败，停止调度。请重新登录。")
                break
            if isinstance(e, RateLimitError) and e.retry_after:
                echo_warn(f"限流，等待 {e.retry_after:.0f} 秒后继续...")
                time.sleep(e.retry_after)
        except (APIError, Exception) as e:
            _update_status(item["id"], "failed", error_msg=str(e))
            echo_error(f"发布失败: {title} — {e}")
            failed += 1

    echo_info("")
    echo_info(f"调度完成: 成功 {published}, 失败 {failed}, 跳过 {len(items) - published - failed}")
