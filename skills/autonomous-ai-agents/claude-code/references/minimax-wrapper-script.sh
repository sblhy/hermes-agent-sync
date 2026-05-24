#!/bin/bash
# Claude Code wrapper for MiniMax M2.7
# Install: Replace /usr/local/bin/claude with this script (backup original first)
#
# Usage:
#   claude                    # Interactive mode
#   claude -p "task"         # Print mode (single shot)
#
# Notes:
#   - Claude Code binary is at /usr/local/bin/claude-original (backed up)
#   - Update MINIMAX_API_KEY below when your key changes
#   - The /anthropic suffix in BASE_URL is REQUIRED (/v1 fails with model error)

MINIMAX_API_KEY="YOUR_MINIMAX_API_KEY_HERE"
MINIMAX_BASE_URL="https://api.minimaxi.com/anthropic"
MODEL="minimax-2.7"

export ANTHROPIC_BASE_URL="$MINIMAX_BASE_URL"
export ANTHROPIC_API_KEY="$MINIMAX_API_KEY"

exec /usr/local/bin/claude-original --model "$MODEL" "$@"
