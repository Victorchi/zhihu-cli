# Zhihu CLI

知乎命令行工具。Agent 通过 Shell 调用命令，通过 SKILL.md 发现能力。

## 安装

```bash
pipx install zhihu-cli
# 或开发模式
make install
```

安装后获得命令：`zhihu`。

## 快速开始

```bash
zhihu auth login              # 扫码登录
zhihu hot --limit 10          # 热榜
zhihu search "AI Agent"       # 搜索
zhihu article create --title "Hello" --content @article.md  # 发文章
zhihu answer create --qid 123456789 --content @answer.md    # 写回答
```

## 全局选项

```
--format json|table|csv|markdown   输出格式
--no-color                         关闭彩色
--debug                            HTTP 调试日志（自动脱敏）
--yes / -y                         跳过确认
--dry-run                          只解析不提交
```

## Agent 集成

Skills 见 `agent-skills/` 目录，安装：

```bash
make install          # CLI + 同步 skills 到 Cursor / Claude / Codex
# 或仅同步 skills
make install-skill
```

Skills 会安装到 `~/.cursor/skills/`、`~/.claude/skills/`、`~/.codex/skills/`。安装后重启 Agent 客户端。

## 项目结构

```
src/zhihu_cli/
├── core/           # 基础设施
│   ├── auth.py     # 认证框架
│   ├── client.py   # HTTP client 基类
│   ├── config.py   # 配置管理
│   ├── errors.py   # 错误类型
│   ├── rate_limiter.py  # 令牌桶限速
│   └── render.py   # TTY 感知输出
├── client.py       # 知乎 HTTP 客户端
├── signature.py    # x-zse-96 签名
├── scheduler.py    # 批量定时发布队列
├── api/            # API 端点
└── commands/       # CLI 命令组
```

## License

MIT