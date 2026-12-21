#!/bin/bash
# Fable 사용량(구독 한도/크레딧) 소진 시 임시 운영 스위치 — model-rollout.py 의 얇은 껍데기.
#   bash scripts/harness-fallback.sh on      # fable 자리(검증·게이트·전략실장)를 Opus 5.5(claude-opus-5-5)로 임시 전환(디스크 백업·실패 시 자동 원복)
#   bash scripts/harness-fallback.sh off     # Fable로 복귀 — 폴백으로 바꾼 것만 되돌린다(다른 전환은 건드리지 않음)
#   bash scripts/harness-fallback.sh status  # 현재 상태
# 실장(메인 세션)은 별도로 `/model claude-opus-5-5` ↔ `/model fable`로 전환한다. on 상태에서는 역할 파일을 커밋하지 않는다(임시 상태).
# 예전 구현의 표시 파일(.fallback-on)만 남아 있으면 off 가 예전 방식(claude-opus-5-5 → fable)으로 되돌리고 표시를 지운다.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; FB="${JU_FALLBACK_MODEL:-claude-opus-5-5}"; MR="$ROOT/scripts/model-rollout.py"; OLD="$ROOT/.fallback-on"
case "${1:-status}" in
  on)  python3 "$MR" apply fable "$FB" --yes --temp --tag fallback --note "Fable 한도 소진 — 임시 운영"
       echo "실장은 /model $FB 로 전환. 보고에 '임시 운영(Fable 한도)' 표기.";;
  off) if [ -f "$OLD" ] && [ ! -f "$ROOT/.model-rollout/last-apply.json" ]; then   # 예전 구현으로 켠 폴백 — 예전과 같은 의미로 되돌리고 확정
         if python3 "$MR" plan "$FB" fable >/dev/null; then      # 되돌릴 자리가 있을 때만 — 적용·확정 둘 다 성공해야 표시를 지운다
           python3 "$MR" apply "$FB" fable --yes --tag fallback-legacy --note "예전 폴백 표시(.fallback-on) 복귀" || { echo "예전 폴백 복귀 실패 — 표시(.fallback-on) 유지, 원인 확인 후 다시 off"; exit 1; }
           python3 "$MR" confirm --tag fallback-legacy || { echo "확정 실패 — 표시 유지"; exit 1; }
         fi
         rm -f "$OLD"; echo "예전 폴백 정리 완료 — 실장은 /model fable 로 복귀."
       else
         python3 "$MR" restore --tag fallback && echo "실장은 /model fable 로 복귀."
       fi;;
  *)   [ -f "$OLD" ] && echo "참고: 예전 폴백 표시(.fallback-on)가 남아 있다 — off 로 정리"
       python3 "$MR" status;;
esac
