# swap_monitor.sh — 完整参考实现

一个Linux swap使用情况监控脚本，包含完整的后台进程管理。

## 文件清单

- `swap_monitor.sh` — 采集脚本主体
- `run.sh` — 后台启动脚本  
- `stop.sh` — 停止脚本

## 用法

```bash
./run.sh 300 288   # 每5分钟采集一次，跑24小时
./run.sh 60        # 每60秒采集，无限循环（默认）
./stop.sh          # 停止监控
```

日志生成在同目录下的 `swap_monitor_log/`。

## 最佳实践: 统一日志模式

**关键原则:** 全程只用**一个** `log()` 函数写日志。每个行都带 `[时间戳]`。

详情见 SKILL.md 的 "CRITICAL: Use ONE unified logging function, never two" 章节。

## swap_monitor.sh (最新版 — 统一日志 + 按天/10M滚动)

```bash
#!/bin/bash
# swap_monitor.sh - 监控swap，每行带时间戳，按天+10M滚动
# 用法: ./swap_monitor.sh [间隔秒数(默认60)] [最大循环(默认0=无限)]

set -uo pipefail

INTERVAL=${1:-60}
MAX_LOOPS=${2:-0}
LOOP_COUNT=0
MAX_LOG_SIZE=$((10 * 1024 * 1024))

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="${SCRIPT_DIR}/swap_monitor_log"
PIDFILE="${LOGDIR}/swap_monitor.pid"
mkdir -p "${LOGDIR}"

if [ -f "${PIDFILE}" ] && kill -0 "$(cat "${PIDFILE}")" 2>/dev/null; then
    echo "[ERROR] swap_monitor 已在运行, PID=$(cat "${PIDFILE}")"
    exit 1
fi
echo $$ > "${PIDFILE}"
trap 'rm -f "${PIDFILE}"; exit' EXIT SIGINT SIGTERM

# ---------- 核心：统一日志接口 ----------
LOGFILE=""

log() {
    local now=$(date '+%Y-%m-%d %H:%M:%S')
    local base="${LOGDIR}/swap_$(date '+%Y-%m-%d')"
    local idx=0

    while [ -f "${base}.${idx}.log" ]; do
        local size=$(stat -c%s "${base}.${idx}.log" 2>/dev/null || echo 0)
        if [ "$size" -lt "$MAX_LOG_SIZE" ]; then break; fi
        idx=$((idx + 1))
    done

    local new_log="${base}.${idx}.log"

    if [ "$new_log" != "$LOGFILE" ]; then
        LOGFILE="$new_log"
        if [ ! -s "$LOGFILE" ]; then
            echo "========================================" >> "$LOGFILE"
            echo " Swap Monitor - $(hostname)" >> "$LOGFILE"
            echo " Start: $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOGFILE"
            echo " Interval: ${INTERVAL}s  MaxLoops: ${MAX_LOOPS:-unlimited}" >> "$LOGFILE"
            echo "========================================" >> "$LOGFILE"
        fi
    fi

    echo "[${now}] $*" >> "$LOGFILE"
}

log_block() {
    local label="$1"; shift
    log "=== ${label} ==="
    while IFS= read -r line; do
        if [ -n "$line" ]; then log "  ${line}"; fi
    done
}

# ---------- 采集函数 ----------
collect_system_basic() {
    log "=== 系统基础信息 #${LOOP_COUNT} ==="
    log "  主机名: $(hostname)"
    log "  内核: $(uname -r)"
    log "  运行时间: $(uptime)"
}

get_swap_pct() {
    local t=$(grep SwapTotal /proc/meminfo | awk '{print $2}')
    local f=$(grep SwapFree /proc/meminfo | awk '{print $2}')
    [ -z "$t" ] && t=0; [ -z "$f" ] && f=0
    local u=$((t - f)); local p=0
    [ "$t" -gt 0 ] && p=$((u * 100 / t))
    echo "$p"
}

collect_meminfo() {
    log_block "meminfo"
    grep -E '^(MemTotal|MemFree|MemAvailable|SwapTotal|SwapFree|SwapCached|AnonPages|Mapped|Shmem|Active|Inactive|Unevictable)' /proc/meminfo 2>/dev/null | while IFS= read -r line; do
        log "  ${line}"
    done
}

collect_vmstat() {
    log_block "vmstat"
    log "  $(vmstat 1 2 2>/dev/null | tail -1)"
    log_block "vmstat累计"
    vmstat -s 2>/dev/null | head -20 | while IFS= read -r line; do
        log "  ${line}"
    done
}

collect_swap_procs() {
    log_block "Swap进程 TOP 30"
    for pid_dir in /proc/[0-9]*/; do
        [ -d "${pid_dir}" ] || continue
        pid=$(basename "${pid_dir}")
        swap=$(grep -s '^VmSwap:' "${pid_dir}status" 2>/dev/null | awk '{print $2}')
        [ -z "${swap}" ] || [ "${swap}" = "0" ] || [ "${swap}" = "0kB" ] && continue
        comm=$(cat "${pid_dir}comm" 2>/dev/null || echo "?")
        echo "${swap} ${pid} ${comm}" >> "${LOGDIR}/.swap_tmp.$$"
    done
    if [ -f "${LOGDIR}/.swap_tmp.$$" ]; then
        sort -t' ' -k1 -rn "${LOGDIR}/.swap_tmp.$$" | head -30 | while read sw pid comm; do
            log "  PID=${pid} Swap=${sw} ${comm}"
        done
        rm -f "${LOGDIR}/.swap_tmp.$$"
    else
        log "  (无进程使用swap)"
    fi
}

collect_disk_io() {
    log_block "磁盘IO"
    if command -v iostat &>/dev/null; then
        iostat -x 1 2 2>/dev/null | tail -20 | while IFS= read -r line; do
            log "  ${line}"
        done
    else
        log "  iostat 未安装"
    fi
}

collect_top() {
    log_block "top (按%MEM)"
    if command -v top &>/dev/null; then
        top -b -n 1 -o '%MEM' 2>/dev/null | head -25 | while IFS= read -r line; do
            log "  ${line}"
        done
    else
        log "  top 不可用"
    fi
}

collect_dmesg_err() {
    log_block "dmesg (OOM/kill)"
    dmesg -T --level=err,warn 2>/dev/null | grep -i -E 'oom|swap|out of memory|killed' | tail -10 | while IFS= read -r line; do
        log "  ${line}"
    done
}

do_collect() {
    local level="$1"
    collect_system_basic
    case "$level" in
        full)
            collect_meminfo; collect_vmstat; collect_swap_procs
            collect_disk_io; collect_top; collect_dmesg_err ;;
        partial)
            collect_meminfo; collect_swap_procs; collect_top ;;
        procs)
            collect_swap_procs ;;
    esac
}

# ---------- 首次采集 ----------
LOOP_COUNT=$((LOOP_COUNT + 1))
do_collect "full"
log "首次采集完成"

# ---------- 主循环 ----------
while true; do
    sleep "${INTERVAL}"
    LOOP_COUNT=$((LOOP_COUNT + 1))
    if [ "${MAX_LOOPS}" -gt 0 ] 2>/dev/null && [ "${LOOP_COUNT}" -gt "${MAX_LOOPS}" ]; then
        log "达到最大循环次数(${MAX_LOOPS})，退出"
        break
    fi

    sw_pct=$(get_swap_pct)
    collect_system_basic

    if [ "$sw_pct" -ge 80 ]; then
        do_collect "full";   log "严重: Swap ${sw_pct}% (>=80%)"
    elif [ "$sw_pct" -ge 50 ]; then
        do_collect "partial"; log "高: Swap ${sw_pct}% (>=50%)"
    elif [ "$sw_pct" -ge 30 ]; then
        do_collect "procs";  log "中: Swap ${sw_pct}% (>=30%)"
    else
        log "正常: Swap ${sw_pct}%"
    fi

    log "采集 #${LOOP_COUNT} 完成"
done
```

## run.sh

```bash
#!/bin/bash
# run.sh - 启动swap监控脚本(后台守护模式)
# 用法: ./run.sh [间隔秒数(默认60)] [循环次数(默认0=无限)]

cd "$(dirname "$0")"

INTERVAL=${1:-60}
MAX_LOOPS=${2:-0}

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 启动 swap_monitor..."
echo "  间隔: ${INTERVAL}秒 | 最大循环: ${MAX_LOOPS:-无限}"

nohup bash swap_monitor.sh "${INTERVAL}" "${MAX_LOOPS}" > /dev/null 2>&1 &

PID=$!
echo "${PID}" > .swap_monitor.pid
echo "  PID: ${PID}"
echo "  停止命令: ./stop.sh"
```

## stop.sh

```bash
#!/bin/bash
# stop.sh - 停止swap监控脚本

cd "$(dirname "$0")"

PID_FILE=".swap_monitor.pid"

if [ ! -f "${PID_FILE}" ]; then
    PID=$(pgrep -f "swap_monitor.sh" 2>/dev/null | head -1)
    if [ -n "${PID}" ]; then
        echo "发现 swap_monitor 进程 PID=${PID}，停止中..."
        kill "${PID}" 2>/dev/null || true
        sleep 1
        if kill -0 "${PID}" 2>/dev/null; then
            kill -9 "${PID}" 2>/dev/null || true
            echo "已强制终止"
        else
            echo "已正常停止"
        fi
    else
        echo "swap_monitor 未在运行"
    fi
    exit 0
fi

PID=$(cat "${PID_FILE}")
kill "${PID}" 2>/dev/null || true
sleep 2
if kill -0 "${PID}" 2>/dev/null; then
    kill -9 "${PID}" 2>/dev/null || true
    echo "已强制终止"
else
    echo "已正常停止"
fi
rm -f "${PID_FILE}"
```
