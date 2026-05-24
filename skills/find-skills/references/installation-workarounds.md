# Installation Workarounds

## npx skills add 不可用时的替代方案

在某些环境（Windows + MSYS bash、CI沙箱等）下 `npx skills` 命令不可用，可用 Python 直接从 GitHub 下载 skill。

### 适用场景
- Windows 下 terminal 工具无法正确处理 `npx` 路径
- 沙箱环境禁止 `npx` 执行
- 网络可访问 GitHub 但 npm registry 不可用

### 安装步骤

```python
import urllib.request, pathlib, json

REPO = "owner/repo"          # 例如 "winterliu6/hermes-prompt-optimizer"
SKILL_NAME = "skill-name"    # 本地目录名
GITHUB_USER = "user"         # 可选：GitHub 用户名（用于 auth）
TOKEN = "ghp_xxx"            # 可选：GitHub token（私有仓库需要）

skill_dir = pathlib.Path.home() / ".hermes" / "skills" / SKILL_NAME
skill_dir.mkdir(parents=True, exist_ok=True)

# 获取仓库根目录内容
url = f"https://api.github.com/repos/{REPO}/contents/"
req = urllib.request.Request(url, headers={"Accept": "application/vnd.github.v3+json"})
if TOKEN:
    req.add_header("Authorization", f"token {TOKEN}")

with urllib.request.urlopen(req, timeout=10) as resp:
    items = json.loads(resp.read())

# 下载 SKILL.md（以及任何子目录中的文件）
for item in items:
    if item["name"].endswith(".md") or item["type"] == "dir":
        raw_url = f"https://raw.githubusercontent.com/{REPO}/main/{item['name']}"
        req = urllib.request.Request(raw_url)
        if TOKEN:
            req.add_header("Authorization", f"token {TOKEN}")
        with urllib.request.urlopen(req, timeout=10) as r:
            content = r.read().decode("utf-8")
        (skill_dir / item["name"]).write_text(content, encoding="utf-8")
        print(f"Downloaded: {item['name']}")
```

### 已知可用的 Skill 格式仓库

| 仓库 | 说明 |
|------|------|
| `winterliu6/hermes-prompt-optimizer` | SKILL.md 格式，prompt 优化 |
| `BRANDZ0/hermes-prompt-optimizer-workflow` | 多文件 skill，含 PROMPT_OPTIMIZER.md |
| `NousResearch/hermes-agent-self-evolution` | DSPy + GEPA，prompt 自动优化 |

### 验证安装

skill 安装后通过 `skill_view(name="skill-name")` 验证可用性。
