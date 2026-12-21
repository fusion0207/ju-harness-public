#!/usr/bin/env bash
# harness-feedback.sh — 임무 끝 피드백 적재(외부 학습 루프).
#   add <팀> <유형: 라우팅|품질|형식|속도|비용|기타> "<내용>"   같은 팀·유형 2회↑ → 세션 배너 알림 → 스킬 수정 제안
#   resolve <팀> <유형> [메모]                                스킬을 고친 뒤 닫기
#   summary | list
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_enforce.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_enforce.py"
exec python3 "$LIB" feedback "$@"
