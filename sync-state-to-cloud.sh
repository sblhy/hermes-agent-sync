#!/bin/bash
# 上传 state.db 到百度网盘（A电脑 → 云）
# 用法: bash sync-state-to-cloud.sh

SRC="$HOME/AppData/Local/hermes/state.db"
DST="E:/BaiduNetdisk/hermes-sync/state.db"
BAK="E:/BaiduNetdisk/hermes-sync/state.db.bak"

if [ -f "$SRC" ]; then
    # 备份旧文件
    [ -f "$DST" ] && cp "$DST" "$BAK"
    # 复制
    cp "$SRC" "$DST"
    SIZE=$(stat --format=%s "$DST" 2>/dev/null || wc -c < "$DST")
    echo "$(date '+%Y-%m-%d %H:%M:%S') uploaded state.db (${SIZE} bytes)"
else
    echo "ERROR: $SRC not found"
    exit 1
fi
