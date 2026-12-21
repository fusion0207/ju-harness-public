#!/usr/bin/env bash
# session-brief.sh — SessionStart(startup|clear): 새 세션 시작 점검을 실장 문맥에 넣는다. 로직은 scripts/session-brief.py. 끄기: JU_SESSION_BRIEF=0
#  시간 제한: timeout(리눅스)·gtimeout(맥 coreutils) 중 있는 것, 없으면 그냥 실행(스크립트 안 호출마다 자체 제한)
set -u
PY="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/scripts/session-brief.py"
[ -f "$PY" ] || PY="$(cd "$(dirname "$0")/.." && pwd)/scripts/session-brief.py"
[ -f "$PY" ] || exit 0
TO=""; command -v timeout >/dev/null 2>&1 && TO="timeout 85"; [ -z "$TO" ] && command -v gtimeout >/dev/null 2>&1 && TO="gtimeout 85"
$TO python3 "$PY" 2>/dev/null || true
