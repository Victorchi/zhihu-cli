---
name: zhihu-cli-init
slug: zhihu-cli-init
version: 0.1.0
description: "Install and initialize zhihu-cli: CLI install, auth login, AI skill sync for Cursor/Claude/Codex. Use when user asks to install/setup/init zhihu CLI, 知乎 CLI, 安装, 初始化."
metadata:
  requires:
    bins: []
  cliHelp: "zhihu --help"
---

# zhihu-cli-init — Install & Onboard

Guide the user through **install → login → skill sync → verify**. Run commands yourself; pause only when browser QR login needs the user.

> Platform command: `zhihu` (知乎). Config dir: `~/.zhihu-cli/`.

## 1. Assess current state

Run in parallel where possible:

```bash
command -v zhihu && zhihu --version || echo "zhihu: missing"
command -v uv && uv --version || echo "uv: missing"
ls ~/.cursor/skills/zhihu-usage ~/.claude/skills/zhihu-usage ~/.codex/skills/zhihu-usage 2>/dev/null || echo "skills: not synced"
zhihu auth status 2>/dev/null || true
```

**Decision:**

| Condition | Next step |
|-----------|-----------|
| `zhihu` missing | §2 Install CLI |
| CLI ok, not logged in | §3 Login |
| CLI ok, skills missing | §4 Sync skills |
| All ok | §5 Verify only |

## 2. Install CLI

Pick **one** path:

### A. From git repo (developers — recommended)

```bash
cd ~/advance/advancex/zhihu-cli   # or your clone path
make install    # CLI + skill symlinks
```

### B. uv tool only

```bash
uv tool install "git+ssh://git@<your-git-host>/<org>/zhihu-cli.git"
# or local path:
uv tool install --force ~/advance/advancex/zhihu-cli
```

### C. pipx

```bash
pipx install zhihu-cli
```

### PATH fix (if commands not found)

```bash
grep -q '.local/bin' ~/.zshrc || echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

## 3. Login (user action for QR)

```bash
zhihu auth login     # 知乎扫码
```

Manual cookie fallback:

```bash
zhihu auth login --manual
```

After login:

```bash
zhihu auth status && zhihu auth whoami
```

## 4. Sync AI Skills

Required after install path B/C. Also run after upgrades.

```bash
# from git checkout:
make install-skill
```

Skills synced to `~/.cursor/skills/`, `~/.claude/skills/`, `~/.codex/skills/`:

| Skill | Purpose |
|-------|---------|
| `zhihu-cli-init` | This onboarding guide |
| `zhihu-usage` | 知乎 CLI commands |
| `zhihu-answer-workflow` | 知乎回答写作发布流程 |
| `zhihu-scheduled-batch` | 知乎批量定时发布 |

**Tell the user:** restart Cursor / Claude Code / Codex after skill sync.

## 5. Verify (smoke test)

```bash
zhihu --version
zhihu auth status
zhihu hot --limit 3 --format json
ls ~/.codex/skills/zhihu-usage/SKILL.md
```

## 6. Report to user

```markdown
## zhihu-cli 初始化完成

- **CLI 版本:** <zhihu --version output>
- **知乎:** <auth status>
- **Skills:** zhihu-usage 等 → ~/.cursor/skills/ & ~/.codex/skills/

### 下一步
- 查热榜：直接说「查知乎热榜」
- 升级：`make install`
```

## 7. Upgrade (existing users)

```bash
# Git checkout
cd ~/advance/advancex/zhihu-cli && git pull && make install
```

## Agent rules

1. **Execute commands** — do not only print instructions unless the user prefers manual steps.
2. **Never commit** credentials or cookies to git.
3. **Use `--format json`** for machine-readable queries; **`--yes`** for write ops after user confirms.
4. Write operations (answer, article, pin) require explicit user confirmation unless `--yes` is given.