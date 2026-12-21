#!/usr/bin/env bash
# smoke-drift.sh — harness-drift.py(프로젝트 문서의 하네스 규칙 복제·어긋남 감시) 계약
set -u
JU="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; export JU_HARNESS_DIR="$JU"
pass=0; fail=0; ok(){ echo "  [OK] $1"; pass=$((pass+1)); }; ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
D(){ python3 "$JU/scripts/harness-drift.py" "$@"; }
mkdir -p "$T/clean" "$T/bad/.claude/agents"
printf '# 프로젝트\n\n언어 원천 `~/ju-harness-public/rules/korean-only.md`. 이 프로젝트 고유: DB 초기화 금지.\n' > "$T/clean/CLAUDE.md"
D "$T/clean" >/dev/null && ok "원천 한 줄만 가리키면 통과" || ng "깨끗한 문서 오탐: $(D "$T/clean")"
S=$(python3 - "$JU" <<'PY'
import re,sys,glob
b=open(sys.argv[1]+"/rules/korean-only.md",encoding="utf-8").read()
c=[re.sub(r"\s+"," ",x.strip("-*|# >")).strip() for x in re.split(r"(?<=[.。!?])\s+|\n+",b)]
print([x for x in c if len(x)>=50 and not x.startswith(("```","|"))][0])
PY
)
{ echo "# 프로젝트"; echo; echo "$S"; echo "세션 연결: 집행 훅은 미등록."; echo "참고 \`~/ju-harness-public/rules/없는규칙.md\`"; python3 -c 'print("- 검증 ju-harness-public `rules/verification-tiers.md` "+"가"*400)'; } > "$T/bad/CLAUDE.md"
echo x > "$T/bad/.claude/agents/a.md"
R=$(D "$T/bad"); rc=$?
[ $rc -eq 1 ] && ok "문제 있으면 실패 코드" || ng "rc=$rc"
for k in 복제 "긴 요약" "끊긴 참조" "옛 문장" "사본 폴더"; do printf '%s' "$R" | grep -q "\[$k\]" && ok "검출: $k" || ng "미검출: $k — $R"; done
echo; echo "결과: PASS $pass · FAIL $fail"; rm -rf "$T"; [ $fail -eq 0 ]
