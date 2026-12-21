#!/usr/bin/env bash
# agent-budget.sh — PreToolUse(Agent): 소환 예산·Fable 동시 상주·역할 파일 없는 소환 거부 + 소환 트레이스 (ju-harness-public 집행 훅). 로직은 libs/ju_enforce.py. 끄기: JU_ENFORCE_DISABLED=1
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_enforce.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_enforce.py"
[ -f "$LIB" ] || exit 0          # 라이브러리가 없으면 조용히 허용
exec python3 "$LIB" pretool "$@"
