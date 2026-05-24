#!/bin/bash
# Hermes Agent GitHub 同步脚本
# 用法: ./sync.sh [push|pull|both]
#   push  - 只上传本地更改到 GitHub
#   pull  - 从 GitHub 下载更新
#   both  - 先 pull 再 push（默认）

set -e

HERMES_DIR="$HOME/.hermes"
cd "$HERMES_DIR"

MODE="${1:-both}"

echo "=== Hermes Agent Sync ==="
echo "Mode: $MODE"
echo "Dir: $HERMES_DIR"
echo ""

do_push() {
    echo "[Push] Adding and committing changes..."
    git add -A config.yaml SOUL.md .env auth.json memories/ skills/
    if git diff --staged --quiet; then
        echo "[Push] No changes, skipping"
    else
        git commit -m "Sync $(date '+%Y-%m-%d %H:%M')"
        echo "[Push] Pushing to GitHub..."
        git push origin master
        echo "[Push] Done"
    fi
}

do_pull() {
    echo "[Pull] Fetching from GitHub..."
    git fetch origin
    if git diff --quiet origin/master; then
        echo "[Pull] No new updates, skipping"
    else
        echo "[Pull] Pulling updates..."
        git pull origin master --rebase
        echo "[Pull] Done"
    fi
}

case "$MODE" in
    push)
        do_push
        ;;
    pull)
        do_pull
        ;;
    both)
        do_pull
        do_push
        ;;
    *)
        echo "Unknown mode: $MODE"
        echo "Usage: sync.sh [push|pull|both]"
        exit 1
        ;;
esac

echo ""
echo "=== Sync Complete ==="
