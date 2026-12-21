#!/usr/bin/env bash
# watch.sh — PreToolUse(*)·PostToolUse(Bash): 팀원 시간 예산·같은 실패 반복 감시 (ju-harness-public 집행 훅). 로직 libs/ju_watch.py. 끄기: JU_WATCH_DISABLED=1
#   bash watch.sh pre   (PreToolUse, matcher "*")      bash watch.sh post  (PostToolUse, matcher "Bash")
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_watch.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_watch.py"
[ -f "$LIB" ] || exit 0
exec python3 "$LIB" "${1:-pre}"
