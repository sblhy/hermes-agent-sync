---
name: linux-background-script
description: Create robust Linux background monitoring/daemon scripts with proper run.sh/stop.sh process management — PID files, graceful shutdown, nohup persistence, and bash pitfalls for long-running scripts.
tags: [bash, monitoring, daemon, process-management, linux, shell-scripting]
triggers:
  - user asks for monitoring script, daemon script, background script
  - swap, memory, cpu, disk monitoring
  - run.sh/stop.sh pattern
  - bash script that needs to survive terminal close
  - background process management on Linux
---

# Linux Background Monitoring/Daemon Scripts

Pattern for writing bash scripts that run in the background, survive terminal close, and can be stopped cleanly.

## Key Bash Pitfalls for Long-Running Scripts

### NEVER use `set -e` in monitoring/daemon scripts

```bash
# WRONG — any command with non-zero exit kills the whole script silently
set -euo pipefail

# CORRECT — monitoring scripts must survive individual failures
set -uo pipefail
```

**Why:** In a monitoring loop, `grep` for something not found, `[ "$X" -gt 0 ]` where X=0, `vmstat` returning non-zero — any of these kills the script instantly with `set -e`. The script exits silently and you have no idea why.

### CRITICAL: Use ONE unified logging function, never two

**This is the #1 bug pattern in long-running bash scripts.** Never split logging into `write_log`
(timestamped) and `echo_detail`/`separator` (non-timestamped) with separate implementations.

**HOW IT BREAKS:**
You create `write_log()` with condition `||` and `echo_detail()` with condition `&&`.
After a file already exists:
- `echo_detail` with `&&` skips setting `$LOGFILE` because new_file != old_file AND file exists
- `$LOGOFILE` stays empty or stale
- All detailed output between `echo_detail` and the next `write_log` call writes to a wrong/empty path
- Output silently lost, no error visible

**THE FIX — one function for everything:**

```bash
LOGFILE=""
log() {
    # resolve file (with rotation)
    local base="${LOGDIR}/log_$(date '+%Y-%m-%d')"
    local idx=0
    while [ -f "${base}.${idx}.log" ]; do
        local size=$(stat -c%s "${base}.${idx}.log" 2>/dev/null || echo 0)
        if [ "$size" -lt "$MAX_LOG_SIZE" ]; then break; fi
        idx=$((idx + 1))
    done
    local new_log="${base}.${idx}.log"

    # header on new file
    if [ "$new_log" != "$LOGFILE" ]; then
        LOGFILE="$new_log"
        if [ ! -s "$LOGFILE" ]; then
            echo "=== header ===" >> "$LOGFILE"
        fi
    fi

    # EVERY line gets a timestamp
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOGFILE"
}
```

**Rules:**
- Every write goes through `log()` — including detail lines, separators, section headers
- All lines are `[timestamp] content` format — consistent and grepable
- No `echo "content" >> "$LOGFILE"` outside `log()` — that's how you lose data
- Use `log_block "label"` to wrap multi-line command output:
  ```bash
  log_block "meminfo"
  grep '^MemTotal' /proc/meminfo | while read line; do
      log "  ${line}"
  done
  ```

### Guard commands that may fail

Always add `|| true` after commands that can legitimately fail:

```bash
grep -E '^SwapTotal' /proc/meminfo >> "${LOGFILE}" || true
vmstat 1 2 | tail -1 >> "${LOGFILE}" || true
```

### Use `if` instead of `&&` chains for exit-checking conditions

```bash
# WRONG — confusing and fragile
[ "${MAX_LOOPS}" -gt 0 ] && [ "${LOOP_COUNT}" -gt "${MAX_LOOPS}" ] && { break; }

# CORRECT
if [ "${MAX_LOOPS}" -gt 0 ] 2>/dev/null && [ "${LOOP_COUNT}" -gt "${MAX_LOOPS}" ]; then
    break
fi
```

### Guard `$()` value checks against empty strings

```bash
[ -z "${sw_total}" ] && sw_total=0
```

## Background Process Management (run.sh / stop.sh Pattern)

### run.sh — Start daemon with nohup + PID file

```bash
#!/bin/bash
cd "$(dirname "$0")"
nohup bash worker.sh "${INTERVAL:-60}" "${MAX_LOOPS:-0}" > /dev/null 2>&1 &
PID=$!
echo "${PID}" > .worker.pid
```

### stop.sh — Graceful stop then force kill

```bash
#!/bin/bash
cd "$(dirname "$0")"
PID=$(cat .worker.pid)
kill "${PID}" 2>/dev/null || true
sleep 2
kill -0 "${PID}" 2>/dev/null && kill -9 "${PID}" 2>/dev/null || true
rm -f .worker.pid
```

### trap cleanup in the worker script

```bash
PIDFILE="${SCRIPT_DIR}/.worker.pid"
echo $$ > "${PIDFILE}"
trap 'rm -f "${PIDFILE}"; exit' EXIT SIGINT SIGTERM
```

## Script Self-Containment

```bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="${SCRIPT_DIR}/worker_log"
```

Makes the script portable — copy the directory anywhere and it works.

## Reference Implementation

See `references/swap-monitor.md` for the full swap monitoring script with run/stop wrappers.
