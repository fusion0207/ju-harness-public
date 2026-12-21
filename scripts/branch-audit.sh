#!/usr/bin/env bash
# branch-audit.sh — 원격 브랜치 점검·정리(rules/branch-naming.md §7)
#   사용:  bash scripts/branch-audit.sh <저장소 폴더>                    # 보고만(기본)
#          bash scripts/branch-audit.sh <저장소 폴더> --apply            # 병합 완료 브랜치만 원격 삭제
#          bash scripts/branch-audit.sh <저장소 폴더> --apply --keep claude/x --keep ui/y   # 지정 브랜치는 남김(열린 PR head 등)
#   분류:  보호(main·prod) / 병합 완료(main 에 모두 포함 → 삭제 대상) / 미병합(앞선 커밋 수·마지막 커밋 일수, 14일 이상 표시) / 이름 규칙 위반
#   보장:  보호 브랜치·--keep 브랜치·미병합 브랜치는 절대 지우지 않는다. 열린 PR 은 이 스크립트가 알 수 없으니 --keep 으로 넘긴다.
set -u
DIR="${1:-.}"; shift || true
APPLY=0; KEEP=()
while [ $# -gt 0 ]; do case "$1" in
  --apply) APPLY=1;; --keep) KEEP+=("${2:-}"); shift;;
  *) echo "✗ 알 수 없는 인자: $1"; exit 2;;
esac; shift; done
cd "$DIR" || { echo "✗ 폴더 없음: $DIR"; exit 2; }
PROTECT="main prod"
STALE_DAYS=14
NAME_RE='^(claude|codex|ui|ju)/[a-z0-9]{2,5}-[a-z]+-[a-z0-9.-]+-[0-9]{6}(-t(0|1|2|2c))?(-r[0-9]+)?$'
git fetch -q --prune origin '+refs/heads/*:refs/remotes/origin/*' || { echo "✗ 원격 조회 실패"; exit 1; }
NOW=$(date +%s)
echo "■ $(git remote get-url origin) — $(TZ=Asia/Seoul date '+%F %H:%M') KST"
DEL=()
for b in $(git for-each-ref --format='%(refname:strip=3)' refs/remotes/origin | grep -v '^HEAD$'); do
  case " $PROTECT " in *" $b "*) echo "  보호      $b"; continue;; esac
  ahead=$(git rev-list --count "origin/main..origin/$b")
  days=$(( (NOW - $(git log -1 --format=%ct "origin/$b")) / 86400 ))
  name=""; [[ "$b" =~ $NAME_RE ]] || name=" · 이름 규칙 위반"
  keep=""; for k in "${KEEP[@]:-}"; do [ "$k" = "$b" ] && keep=" · 유지 지정"; done
  if [ "$ahead" = 0 ]; then
    echo "  병합 완료 $b (${days}일 전)${keep}${name}"
    [ -z "$keep" ] && DEL+=("$b")
  else
    st=""; [ "$days" -ge "$STALE_DAYS" ] && st=" · ${STALE_DAYS}일 이상 — 사용자 결정 필요"
    echo "  미병합    $b (앞선 커밋 $ahead, 마지막 ${days}일 전)${st}${keep}${name}"
  fi
done
if [ ${#DEL[@]} -eq 0 ]; then echo "  → 삭제할 병합 완료 브랜치 없음"; exit 0; fi
if [ "$APPLY" = 1 ]; then
  for b in "${DEL[@]}"; do git push -q origin --delete "$b" && echo "  ✓ 삭제 $b" || echo "  ✗ 삭제 실패 $b"; done
else
  echo "  → 삭제 대상 ${#DEL[@]}개: ${DEL[*]}  (지우려면 --apply, 열린 PR head 는 --keep)"
fi
