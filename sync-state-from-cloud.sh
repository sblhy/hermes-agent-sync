#!/bin/bash
# 从百度网盘下载 state.db（云 → B电脑）
# 用法: bash sync-state-from-cloud.sh

SRC="E:/BaiduNetdisk/hermes-sync/state.db"
DST="$HOME/AppData/Local/hermes/state.db"
BAK="$HOME/AppData/Local/hermes/state.db.bak_prev"

if [ -f "$SRC" ]; then
    SIZE_SRC=$(stat --format=%s "$SRC" 2>/dev/null || wc -c < "$SRC")
    # 备份当前
    [ -f "$DST" ] && cp "$DST" "$BAK"
    # 下载
    cp "$SRC" "$DST"
    SIZE_DST=$(stat --format=%s "$DST" 2>/dev/null || wc -c < "$DST")
    echo "$(date '+%Y-%m-%d %H:%M:%S') downloaded state.db (${SIZE_DST} bytes, cloud: ${SIZE_SRC} bytes)"
else
    echo "ERROR: $SRC not found - sync from A computer first"
    exit 1
fi
