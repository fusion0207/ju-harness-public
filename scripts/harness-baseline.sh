#!/usr/bin/env bash
# harness-baseline.sh — ~/.claude/projects 세션 로그의 subagent_type·model 집계(편제가 실제로 도는지 보는 기준선).
#   bash ~/ju-harness-public/scripts/harness-baseline.sh [> docs/baselines/$(date +%F).md]
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_enforce.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_enforce.py"
exec python3 "$LIB" baseline
