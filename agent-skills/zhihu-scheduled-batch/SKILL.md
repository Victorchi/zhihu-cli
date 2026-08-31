---
name: zhihu-scheduled-batch
slug: zhihu-scheduled-batch
version: 0.1.0
description: "知乎批量定时发布：队列入队 + 随机时间调度。Use when user asks 批量发帖, 定时发送, 每天发X篇, 队列发布, zhihu queue."
metadata:
  requires:
    bins: ["zhihu"]
  cliHelp: "zhihu queue --help"
---

# 知乎批量定时发布

一次性准备多篇回答，后台随机时间自动发布。

## 适用场景

- "帮我写10篇今天发出去"
- "每天8小时随机发10个"
- "找热门话题批量写回答"
- "定时发送"

## 前置

- 凭据文件: `~/.zhihu-cli/credentials.json`
- 记忆数据库: `.memory/brain.db`（含 humanizer 规则 + publish_queue 表）

## 工作流

### 第一阶段：选题

```bash
# 拉热榜（用已安装的 zhihu CLI 的 Python 环境）
zhihu_python=$(head -1 $(which zhihu) | sed 's/#!//')
$zhihu_python -c "
from zhihu_cli.client import ZhihuClient
import json
client = ZhihuClient(debug=False)
try:
    payload = client.get_api('/api/v3/feed/topstory/hot-lists/total')
    data = payload.get('data', [])
    for i, item in enumerate(data[:50], 1):
        target = item.get('target', {})
        qid = target.get('id', '')
        title = target.get('title', '')
        heat = item.get('detail_text', '')
        print(f'{i}. [{qid}] {title}  ({heat})')
finally:
    client.close()
" 2>/dev/null
```

筛选标准（按 CLAUDE.md 增长策略）：
- 优先科技类：AI/芯片/新能源车/消费电子/互联网
- 热度 50万+ 优先
- 前2小时上榜的时效性优先

### 第二阶段：调研 + 写作

对每个选题：
1. 拉已有高赞回答，找差异化角度
2. 写草稿（500-1500字，需有增量信息）
3. 过两遍 humanizer（规则从 memory 加载）
4. 质量自检 67/70 分才过
5. 保存为 `.tmp/q{N}.html`

结构多样性要求：
- 10篇之间结构不能雷同
- 长分析 / 短评 / 技术向 / 产业分析 / 吐槽 混合
- 字数有明显差异（500-1000不等）

### 第三阶段：入队

```bash
zhihu queue add --question {QID} --content @.tmp/q1.html --title "标题摘要"
zhihu queue add --question {QID} --content @.tmp/q2.html --title "标题摘要"
# ... 重复
```

确认入队完成：

```bash
zhihu queue list
```

### 第四阶段：启动调度

```bash
# 预览时间分布
zhihu queue run --hours 8 --dry-run

# 正式启动（caffeinate 防止系统休眠）
nohup caffeinate -i zhihu queue run --hours 8 > /tmp/scheduler.log 2>&1 &
echo "PID: $!"
```

查看进度：

```bash
cat /tmp/scheduler.log
zhihu queue list --status published
```

## 队列管理命令

| 命令 | 作用 |
|------|------|
| `zhihu queue add --question ID --content @file --title "xxx"` | 入队 |
| `zhihu queue list` | 查看所有 |
| `zhihu queue list --status pending` | 只看待发 |
| `zhihu queue list --status published` | 只看已发 |
| `zhihu queue run --hours 8` | 启动 8h 随机调度 |
| `zhihu queue run --hours 4 --count 5` | 4h 内发 5 条 |
| `zhihu queue run --dry-run` | 模拟不真发 |
| `zhihu queue remove <id>` | 删单条 |
| `zhihu queue clear` | 清空全部 |
| `zhihu queue clear --status failed` | 只清失败的 |

## 调度器行为

- 随机时间点，任意两条间隔 ≥ 20 分钟
- 支持 Ctrl+C 优雅中断
- 认证失败自动停止
- 限流自动等待 Retry-After 后继续
- 其他错误标记 failed 继续下一条
- 全部完成后自动退出

## 电脑合盖问题

`caffeinate -i` 阻止自动休眠但不阻止手动合盖。解决方案：
1. 系统设置 → 电池 → 合盖不休眠
2. 或部署到服务器 / 树莓派
3. 或用 `pmset` 命令：`sudo pmset -b disablesleep 1`

## 注意事项

1. 每次启动调度前确认 cookies 有效：`zhihu auth status`
2. 知乎对频繁发布有风控，8h/10篇是相对安全的频率
3. 发完后检查结果：`zhihu queue list --status failed`
4. 失败的可以修改后重新入队
