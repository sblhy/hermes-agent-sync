---
name: hermes-self-diagnosis
description: Diagnose and fix Hermes Agent itself — data directory issues, upgrade migration, broken tools, missing history, config problems. Use when Hermes behaves unexpectedly after an upgrade, history disappears, tools stop working, or the user reports "Hermes broke".
---

# Hermes Self-Diagnosis

Trigger: user reports Hermes itself is broken — history gone after upgrade, tools failing, config lost, sessions empty, skills missing.

## Core principle

Hermes stores data in two possible locations on Windows; upgrades can silently switch between them. Always check both before concluding data is lost.

### Data directories (Windows)

| Location | Typical role |
|---|---|
| `%USERPROFILE%\.hermes\` | Legacy / old install |
| `%USERPROFILE%\AppData\Local\hermes\` | Newer install (post-upgrade) |

### Quick diagnostic checklist

1. Use `execute_code` (not terminal — see pitfall below) to list both directories
2. Compare `state.db` sizes — the larger one holds the real history
3. Count session files in `sessions/` under each directory
4. Compare `config.yaml` from both — different model/provider settings confirm separate installs
5. Check `skills/` and `memories/` in both locations

### Fix: redirect to old data directory

Set the `HERMES_HOME` environment variable to the old directory:
```powershell
[System.Environment]::SetEnvironmentVariable('HERMES_HOME', 'C:\Users\<user>\.hermes', 'User')
```
Then restart Hermes. The old sessions, memories, skills, and config will be picked up.

### Fix: merge configs

If keeping the new provider config but old data, manually merge `config.yaml` sections (model, providers) from the new config into the old one before setting `HERMES_HOME`.

## Pitfalls

- **Terminal tool fails when session cwd is invalid**: If the session working directory (e.g. `E:\`) doesn't exist on disk, the terminal tool will fail every command with "No such file or directory". Use `execute_code` instead — Python's `os` module handles Windows paths regardless of cwd. See `references/terminal-cwd-failure-workaround.md`.
- **skill_view / skills_list return empty**: The current profile only sees skills in the active data directory. If skills are in the old directory, they won't appear until `HERMES_HOME` is fixed.
- **session_search returns few results / empty**: Two possible causes:
  1. **Wrong directory**: A tiny state.db (4KB) means Hermes is looking at the wrong data directory. Check both `%USERPROFILE%\\.hermes\\` and `%USERPROFILE%\\AppData\\Local\\hermes\\`.
  2. **v0.16.0 FTS query bug**: `state.db` is large (100MB+) and SQL queries confirm sessions exist, but `session_search()` browse/search and `hermes sessions list` both return empty. This is a code-level bug — the app-layer query fails while raw SQL works fine. See `references/session-search-zero-results-bug.md` for full diagnostic recipe and workarounds.

## Verification

After setting `HERMES_HOME` and restarting:
- `session_search` should return many past sessions
- `skills_list` should show previously installed skills
- `state.db` should be large (100MB+ for heavy users)

### If session_search still returns empty (state.db is large, SQL confirms data)

This is the v0.16.0 bug — see `references/session-search-zero-results-bug.md`. Workarounds:
- **Scroll by ID**: `session_search(session_id="20260518_xxx", around_message_id=1)` works
- **Direct SQL**: Use `execute_code` with `sqlite3` to query sessions/messages tables
- **List sessions via SQL**: `SELECT id, title, started_at FROM sessions WHERE message_count > 0 ORDER BY started_at DESC`
