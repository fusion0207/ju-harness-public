#!/usr/bin/env bash
# db-guard.sh — PreToolUse(Bash · SQL MCP): 파괴적 DB 명령 차단 (ju-harness-public 집행 훅). 로직은 libs/ju_dbguard.py. 끄기: JU_DBGUARD_DISABLED=1
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_dbguard.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_dbguard.py"
[ -f "$LIB" ] || exit 0
exec python3 "$LIB" "$@"
