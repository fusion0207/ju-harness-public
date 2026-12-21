#!/usr/bin/env bash
# gate-enforce.sh — Stop: 등급 L/XL 임무의 최종 게이트(판정: APPROVE) 없으면 종료 차단(최대 2회) (ju-harness-public 집행 훅). 로직은 libs/ju_enforce.py. 끄기: JU_ENFORCE_DISABLED=1
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_enforce.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_enforce.py"
[ -f "$LIB" ] || exit 0          # 라이브러리가 없으면 조용히 허용
exec python3 "$LIB" stop "$@"
