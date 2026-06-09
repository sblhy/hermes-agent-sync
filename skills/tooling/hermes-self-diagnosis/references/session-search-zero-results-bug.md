# session_search / sessions list returns empty — v0.16.0 bug

## Symptoms

- `session_search()` browse mode returns "Showing 0 most recent sessions"
- `session_search(query="...")` returns "No matching sessions found" (both Chinese and English)
- `hermes sessions list` returns "No sessions found"
- `hermes sessions stats` reports "Total sessions: 0, Total messages: N" (N > 0)
- BUT `hermes doctor` reports the correct session count (e.g. "181 sessions")
- BUT direct SQL queries against state.db show sessions and messages intact
- BUT `session_search(session_id=..., around_message_id=...)` scroll mode works fine

## Quick confirmation

Run this in `execute_code`:

```python
import sqlite3
conn = sqlite3.connect(r"C:\Users\<user>\AppData\Local\hermes\state.db")
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM sessions")
print(f"Sessions: {cursor.fetchone()[0]}")
cursor.execute("SELECT COUNT(*) FROM messages")
print(f"Messages: {cursor.fetchone()[0]}")
conn.close()
```

If sessions > 0 and messages > 0 but session_search/hermes CLI return empty → this bug.

## Root cause: NULL `archived` and `active` columns after cross-machine migration

This bug specifically affects state.db files migrated from an older Hermes version to v0.16.0.
The `sessions.archived` and `messages.active` columns were added in a version after the old DB was created.
When the DB is migrated, these columns exist (schema migration added them) but their values are **all NULL**,
not the expected defaults (`0` for non-archived sessions, `1` for active messages).

The code uses **equality comparisons** against these columns, and in SQL `NULL = 0` evaluates to
`NULL` (not true), so every row is filtered out.

### Bug 1: `sessions.archived = 0` filters ALL sessions

- `hermes_state.py` L1685 (`list_sessions_rich`): `s.archived = 0` when `include_archived=False` (default)
- `hermes_state.py` L3229 (`session_count`): same filter
- DB reality: ALL sessions have `archived = NULL`

Affects: `hermes sessions list`, `sessions stats`, `session_search()` browse mode.

### Bug 2: `messages.active = 1` filters ALL messages

- `hermes_state.py` L2859 (`search_messages` default FTS path): `m.active = 1`
- `hermes_state.py` L2940 (`search_messages` trigram CJK path): `m.active = 1`
- DB reality: ALL messages have `active = NULL`

Affects: `session_search(query=...)` for all queries (Chinese and English).

### Verification SQL

```sql
-- Confirm the NULL values
SELECT archived, COUNT(*) FROM sessions GROUP BY archived;
-- Expected all-NULL after migration: "archived=None: N sessions"

SELECT active, COUNT(*) FROM messages GROUP BY active;
-- Expected all-NULL after migration: "active=None: N messages"

-- Prove the fix would work
SELECT COUNT(*) FROM sessions WHERE archived IS NULL OR archived = 0;
-- Should return all sessions

SELECT COUNT(*) FROM messages WHERE active IS NULL OR active = 1;
-- Should return all messages
```

## What still works

- **Scroll mode**: `session_search(session_id="20260518_xxx", around_message_id=1)` — works fine
- **Direct SQL queries** via `execute_code` — full access to all data
- **Both FTS indexes** at SQL level — `messages_fts` and `messages_fts_trigram` return correct results

## Workaround: list sessions via SQL

```python
import sqlite3
from datetime import datetime

conn = sqlite3.connect(r"C:\Users\<user>\AppData\Local\hermes\state.db")
cursor = conn.cursor()
cursor.execute("""
    SELECT id, title, started_at, message_count, model
    FROM sessions 
    WHERE message_count > 0
    ORDER BY started_at DESC 
    LIMIT 30
""")
for row in cursor.fetchall():
    sid, title, started, msg_count, model = row
    date_str = datetime.fromtimestamp(started).strftime('%m-%d %H:%M')
    print(f"{sid} | {date_str} | {msg_count:>4}msg | {(title or '(no title)')[:50]}")
conn.close()
```

## Workaround: search sessions by keyword via SQL

```python
# For Chinese/CJK: use messages_fts_trigram (minimum 3 CJK chars)
cursor.execute("""
    SELECT DISTINCT s.id, s.title, s.started_at
    FROM messages_fts_trigram fts
    JOIN messages m ON fts.rowid = m.rowid
    JOIN sessions s ON m.session_id = s.id
    WHERE messages_fts_trigram MATCH ?
    ORDER BY s.started_at DESC
""", (query,))

# For English/ASCII: use messages_fts
cursor.execute("""
    SELECT DISTINCT s.id, s.title, s.started_at
    FROM messages_fts fts
    JOIN messages m ON fts.rowid = m.rowid
    JOIN sessions s ON m.session_id = s.id
    WHERE messages_fts MATCH ?
    ORDER BY s.started_at DESC
""", (query,))

# Fallback: LIKE search (works for both, slower)
cursor.execute("""
    SELECT DISTINCT s.id, s.title, s.started_at, s.message_count
    FROM messages m
    JOIN sessions s ON m.session_id = s.id
    WHERE m.content LIKE ?
    ORDER BY s.started_at DESC
""", (f"%{keyword}%",))
```

## Permanent fix

Update the `active` and `archived` columns to their expected defaults:

```sql
UPDATE sessions SET archived = 0 WHERE archived IS NULL;
UPDATE messages SET active = 1 WHERE active IS NULL;
```

Or fix the code-level comparisons in `hermes_state.py`:
- `s.archived = 0` → `(s.archived IS NULL OR s.archived = 0)`
- `m.active = 1` → `(m.active IS NULL OR m.active = 1)`

## Resolution status

This is a Hermes code bug triggered by cross-version DB migration. Data is not lost.
