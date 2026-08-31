---
name: zhihu-usage
slug: zhihu-usage
version: 0.1.0
description: "知乎 CLI：热榜、搜索、问答、文章、想法、发布回答。Use when user mentions 知乎, Zhihu, 热榜, 知乎搜索, 知乎问答, 知乎文章, 知乎回答."
metadata:
  requires:
    bins: ["zhihu"]
  cliHelp: "zhihu --help"
---

# 知乎 CLI

通过 `zhihu` 命令访问知乎平台——热榜、搜索、问答、文章、想法。

## 认证

```bash
zhihu auth login           # 二维码扫码登录
zhihu auth login --manual  # 手动粘贴 Cookie
zhihu auth status          # 检查登录状态
zhihu auth whoami          # 当前用户信息
zhihu auth logout          # 退出登录
```

## 只读操作（部分不需要登录）

```bash
# 热榜
zhihu hot --limit 10
zhihu hot --format json

# 搜索
zhihu search "AI Agent" --type answer --sort score --limit 20
zhihu search "Python" --type question

# 问题
zhihu question view 12345678
zhihu question answers 12345678 --sort score --limit 5

# 回答
zhihu answer view 87654321

# 文章
zhihu article list --mine
zhihu article view 12345678

# 想法
zhihu pin list --limit 20

# 用户
zhihu user profile someone-url-token
```

## 写操作（需要登录）

```bash
# 回答
zhihu answer create --question 12345678 --content @answer.md --yes
zhihu answer edit 87654321 --content @updated.md
zhihu answer delete 87654321 --yes

# 文章
zhihu article create --title "CLI 工具链" --content @article.md
zhihu article edit 12345678 --content @updated.md
zhihu article delete 12345678 --yes
zhihu article export 12345678 --output ./export/

# 想法
zhihu pin create --content "今天发现一个有趣的工具"
zhihu pin delete 12345678 --yes

# 问题
zhihu question create --title "如何评价 X？" --content @detail.md
```

## Agent 场景

```bash
# 帮用户回答技术问题
zhihu question view 12345678 --format json
zhihu question answers 12345678 --sort score --limit 3 --format json
zhihu answer create --question 12345678 --content @agent-answer.md --yes

# 把本地笔记发布为知乎文章
zhihu article create --title "从笔记到发布" --content @note.md --yes

# 做知乎内容调研
zhihu search "Sales Bot 出海" --type answer --sort score --limit 20 --format json
```

## 全局选项

```
--format json|table|csv|markdown   输出格式
--no-color                         关闭彩色
--debug                            HTTP 调试日志
--yes / -y                         跳过确认
--dry-run                          只解析不提交
```
