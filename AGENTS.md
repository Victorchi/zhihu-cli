# Zhihu CLI — Agent Guide (Codex / Cursor / Claude)

知乎 CLI。Agent 通过 Shell 调用，JSON 走 stdout。

## 前置

- CLI 已全局安装：`zhihu`（`~/.local/bin`）
- Skills 在 `~/.codex/skills/`（`make install-skill` 同步）
- 写操作需登录：`zhihu auth login`

## 命令速查

| 场景 | 常用命令 |
|------|----------|
| 热榜 | `zhihu hot` |
| 搜索 | `zhihu search` |
| 问答 | `zhihu question`、`zhihu answer create` |
| 文章 | `zhihu article create` |
| 想法 | `zhihu pin` |
| 批量定时 | `zhihu queue` |

## Agent 约定

- 查询加 `--format json`（全局选项，放在子命令前）：`zhihu --format json hot --limit 5`
- 写操作加 `--yes` 跳过确认（用户已明确要求时）
- 错误在 stderr；exit code：10=auth, 11=rate-limit, 12=api

## Skills

按需加载 `~/.codex/skills/` 下对应 skill：

- `zhihu-usage` — 知乎日常操作
- `zhihu-answer-workflow` — 写知乎回答完整流程
- `zhihu-scheduled-batch` — 批量定时发布
- `zhihu-cli-init` — 安装/初始化

详细命令见 `agent-skills/` 目录。