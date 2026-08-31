---
name: zhihu-answer-workflow
slug: zhihu-answer-workflow
version: 0.1.0
description: "知乎回答完整工作流：选题→调研→Humanizer→发布。Use when user asks to 回答知乎问题, 写知乎回答, 发知乎内容."
metadata:
  requires:
    bins: ["zhihu"]
  cliHelp: "zhihu answer --help"
---

# 知乎回答工作流

从选题到发布的完整流程。

## 前置

- 凭据文件: `~/.zhihu-cli/credentials.json`
- 必须包含 cookies（含 `_xsrf` 和 `z_c0`）

## 步骤一：加载记忆

```bash
sqlite3 .memory/brain.db "SELECT category, key, content FROM memory WHERE tags LIKE '%知乎%' AND weight >= 0.8"
```

内化写作人设和约束后再动笔。

## 步骤二：选题（找问题）

用 cookies 请求知乎 API，不要裸请求：

```python
from zhihu_cli.core.config import load_credentials
import httpx

creds = load_credentials('zhihu')
cookies = creds['cookies']
headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
}

# 浏览推荐（不需登录）
r = httpx.get('https://www.zhihu.com/api/v3/explore/guest/feeds?limit=20', headers=headers)

# 带登录的接口（热榜、搜索等）加 cookies
r = httpx.get(url, headers=headers, cookies=cookies)
```

## 步骤三：调研已有回答

拉取问题下已有高赞回答，了解主流观点和争论焦点：

```python
qid = '问题ID'
url = f'https://www.zhihu.com/api/v4/questions/{qid}/answers?limit=10&sort_by=default&include=content,voteup_count,comment_count'
r = httpx.get(url, headers=headers, cookies=cookies)
```

目的：找差异化切入点，不重复别人说过的。

## 步骤四：写作

约束（从 memory 加载，这里仅列核心）：

- 不点题 — 读者看过问题了，不要开头复述
- 客观幽默，不站队不煽动
- 毛泽东思想隐式融入分析逻辑（唯物主义、矛盾分析、实践检验），不直接提及
- 不列 1、2、3，不用排比句
- 口语化，像微信群打字
- 不攻击具体人或群体（小米和殖人除外）
- 看完他人观点后形成自己独立的判断，不做综述不引用他人
- 不使用「说白了」「换句话说」这类自我翻译
- 严肃话题可以长，吐槽话题要短，自己拿捏

## 步骤五：Humanizer 后处理（两遍）

草稿写完后，发布前必须过两遍 humanizer。从 memory 加载完整规则：

```bash
sqlite3 .memory/brain.db "SELECT content FROM memory WHERE key='humanizer'"
```

### 第一遍：砍

必砍清单：
- 开头复述题目 → 读者知道问题是什么
- 「关于这个问题」「我来说说」→ 直接进观点
- 翻译句「说白了」「换句话说」「本质上」「归根结底」→ 前面说过不用再翻译
- 连接词「值得注意的是」「总的来说」「此外」「然而」「因此」→ 读者自己能跟上
- 表演好奇「但我比较好奇」「不禁想问」→ 直接给判断
- 设问自答「那答案是什么？」→ 砍
- 引用他人「评论区有人说」「高赞回答里」→ 自己的输出不提别人
- 否定排比「不仅...而且...」「这不是...而是...」→ 砍
- 对仗句「不是A，是B」→ 一篇最多用一次
- 三段式列举 → 两项或四项
- AI 高频词「至关重要」「格局」「充满活力」「标志着」→ 砍
- 金句 → 听起来像名言的重写

### 第二遍：调

结构多样性（最重要）：
- 禁止每篇都是"4段式"——回顾最近几篇回答，这篇必须跟前面结构不同
- 可选形态：一大段不分段 / 两句话结束 / 长短段极度不均 / 中间岔题再拉回 / 全短句像发微博 / 前面很长后面一句收
- 写之前先想：这个话题在群里随手打字是什么样？激动还是随口？认真分析还是吐槽两句划走？

语感：
- 像微信群打字，不像写稿
- 段落之间不需要逻辑连接词
- 比喻完不解释
- 偶尔不正经
- 允许跳跃、岔开
- 情绪可以变化，一篇里面可以从调侃变认真再变回来

长度：
- 严肃分析：可以长，可以不分段一口气写
- 吐槽观点：短平快，甚至一两句话
- 同一批发的回答之间长度要有明显差异

### 质量自检

5+1 维度，满分 70：
- 直接性 / 节奏 / 信任度 / 真实性 / 口语化（各 10 分，共 50）
- AI检测（×2 权重，满分 20）：跳出来用第三方视角整体审视——"如果我是读者，会不会觉得这是AI写的？"包括结构是否千篇一律、用词是否过于工整、节奏是否过于匀称。10分=完全像人随手打的，1分=一眼AI，乘以2计入总分。
67+ 才能发，低于 67 继续改。

通过后输出终稿给用户确认，确认后发布。

## 步骤六：发布

```python
import sys
sys.path.insert(0, 'src')
from zhihu_cli.core.config import load_credentials
import httpx

creds = load_credentials('zhihu')
cookies = creds['cookies']

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Referer': f'https://www.zhihu.com/question/{qid}',
    'Origin': 'https://www.zhihu.com',
    'x-requested-with': 'fetch',
    'x-xsrftoken': cookies.get('_xsrf', ''),
}

payload = {
    'content': '<p>正文HTML内容</p>',
    'reshipment_settings': 'disallowed',
    'comment_permission': 'all',
    'can_reward': False,
    'reward_setting': {'can_reward': False},
}

r = httpx.post(
    f'https://www.zhihu.com/api/v4/questions/{qid}/answers',
    headers=headers,
    cookies=cookies,
    json=payload,
    timeout=30,
)
```

### 关键注意事项

1. **不需要 x-zse-96 签名**，写操作只需 cookies + xsrftoken
2. **reshipment_settings 必须是字符串**（如 `"disallowed"`），不是 object
3. **content 是 HTML 格式**，段落用 `<p>` 标签包裹
4. **引号处理**：content 中有中文引号时不要用 Python 三引号直接拼，写入临时文件再读取
5. **先触发 client 初始化**再调用 require_auth（如用 ZhihuClient 的话 `_ = client.client`）

### 成功响应

```json
{
  "id": "回答ID",
  "type": "answer",
  "answer_type": "normal"
}
```

发布后链接：`https://www.zhihu.com/question/{qid}/answer/{id}`

## 常见错误

| 错误 | 原因 | 解决 |
|------|------|------|
| 422 reshipment_settings 类型错误 | 传了 object | 改为字符串 `"disallowed"` |
| 422 请求错误 | 缺少必要字段 | 加上 comment_permission、can_reward |
| 403 请求参数异常 | 带了无效的 x-zse-96 | 不要发 x-zse-96 header |
| AuthError | client 未初始化就调 require_auth | 先访问 `client.client` 属性 |
| SyntaxError | 中文引号与 Python 引号冲突 | 内容写文件再读取 |
