# Terminal CWD Failure Workaround

## Symptom

Every `terminal()` call fails immediately with:
```
/bin/bash: line 2: cd: E:\: No such file or directory
exit_code: 126
```
The tool loop guardrail fires `same_tool_failure` warnings after 3 attempts.

## Root cause

The Hermes session working directory points to a path that doesn't exist on the filesystem. Bash (MSYS/git-bash) cannot `cd` into it, so every command fails before execution. This is common after upgrades or when switching between drives on Windows.

## Workaround

Use `execute_code` (Python) instead of `terminal()` for all filesystem operations:

```python
from hermes_tools import read_file, write_file, terminal

# Use Python's os module directly — it handles Windows paths
# regardless of the current working directory
import os, json, glob

# Check if paths exist
os.path.exists(r"C:\Users\li527\AppData\Local\hermes")

# Read files
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# List directories
os.listdir(directory_path)

# Get file sizes
os.path.getsize(file_path)
```

`execute_code` runs in the Python process which isn't constrained by the broken bash cwd — `os` module resolves absolute Windows paths correctly.

## Prevention

Fix the broken cwd in `config.yaml`:
```yaml
terminal:
  cwd: .   # relative to home, or set an absolute path that exists
```
Or set `HERMES_HOME` to fix the overall data directory issue (see parent SKILL.md).
