#!/usr/bin/env bash
# harness-verify-v2.sh — 기존 harness-verify.sh 를 먼저 돌리고, v2 정합·다이어트 검사 9종을 더한다
#   bash ~/ju-harness-public/scripts/harness-verify-v2.sh            → 마지막 줄 RESULT: PASS|FAIL
# 검사: ① v1 잔재(TeamCreate/TeamDelete, 실험 플래그 =1 지시) ② `/effort` 전환 지시 ③ description 길이 ④ 본문·CLAUDE.md 예산(harness-budget.py)
#       ⑤ CLAUDE.md 포인터 전용(조직표 표 없음) ⑥ docs/ORG.md 동기 ⑦ 폐기 역할 파일(~/.claude/agents/legacy-agent-*) ⑧ eval 음성·경계 케이스 ≥10 ⑨ 오라클 절의 결과 파일 규칙
set -u
JU="${JU_HARNESS_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"; cd "$JU" || exit 1
fail=0; warn=0
ok(){ echo "  [OK] $1"; }
ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
wn(){ echo "  [!!] $1"; warn=$((warn+1)); }

if [ -f scripts/harness-verify.sh ]; then
  echo "== 0. 기존 harness-verify.sh"
  OUT="$(bash scripts/harness-verify.sh 2>&1)"; echo "$OUT" | tail -3 | sed 's/^/  /'
  echo "$OUT" | grep -q "RESULT: PASS" && ok "기존 검증 PASS" || ng "기존 harness-verify.sh FAIL"
fi

echo "== 1. v1 잔재 (TeamCreate/TeamDelete 도구 지시, 실험 플래그 =1 지시)"
R="$(grep -rn "TeamCreate\|TeamDelete" skills agents rules --include='*.md' 2>/dev/null | grep -v "폐기\|없다\|없음\|agent-teams-spec\|execution-modes.md:")"
[ -z "$R" ] && ok "TeamCreate/TeamDelete 지시 없음" || { ng "v1 도구 지시 잔존:"; echo "$R" | cut -c1-140 | sed 's/^/     /'; }
R="$(grep -rn "EXPERIMENTAL_AGENT_TEAMS=1\|EXPERIMENTAL_AGENT_TEAMS\`=1\|EXPERIMENTAL_AGENT_TEAMS\`) 필요\|EXPERIMENTAL_AGENT_TEAMS=1\` 필요" skills agents rules --include='*.md' 2>/dev/null | grep -v "agent-teams-spec\|execution-modes.md\|기본 끔\|기본 \*\*끔")"
[ -z "$R" ] && ok "실험 플래그 '필요' 지시 없음(기본 끔)" || { ng "실험 플래그 지시 잔존:"; echo "$R" | cut -c1-140 | sed 's/^/     /'; }

echo "== 2. /effort 전환 지시 (모델이 실행할 수 없는 명령)"
R="$(grep -rn '`/effort' skills agents rules --include='*.md' 2>/dev/null | grep -v "고정\|사용자 명령\|전환하지 않는다\|실행할 수 없다\|사용자\|claude --model\|agent-teams-spec\|description-2026")"
[ -z "$R" ] && ok "/effort 전환 지시 없음" || { ng "/effort 전환 지시 잔존:"; echo "$R" | cut -c1-140 | sed 's/^/     /'; }

echo "== 3·4. description 길이 · 본문/CLAUDE.md 예산 (harness-budget.py)"
BUD="$(JU_HARNESS_DIR="$JU" python3 scripts/harness-budget.py 2>&1)"; echo "$BUD" | grep "^\s*\[" | sed 's/^/  /'
echo "$BUD" | grep -q "판정: FAIL" && ng "예산 초과" || { echo "$BUD" | grep -q "판정: WARN" && wn "예산 경고(위)" || ok "예산 안"; }

echo "== 5. CLAUDE.md 포인터 전용"
grep -q "^| 조직 |" CLAUDE.md && ng "CLAUDE.md 에 조직표 표가 남아 있다(docs/ORG.md 로)" || ok "조직표 표 없음"
grep -q "docs/ORG.md" CLAUDE.md && ok "ORG.md 포인터" || wn "ORG.md 포인터 없음"
grep -q "docs/CHANGELOG.md" CLAUDE.md && ok "CHANGELOG 포인터" || wn "CHANGELOG 포인터 없음"

echo "== 6. docs/ORG.md 동기"
JU_HARNESS_DIR="$JU" python3 scripts/harness-org.py --check >/dev/null 2>&1 && ok "ORG.md 최신" || wn "ORG.md 가 agents/·skills/ 와 다름 — python3 scripts/harness-org.py"

echo "== 7. 폐기 역할 파일 (~/.claude/agents)"
L="$(ls "$HOME"/.claude/agents/legacy-agent-*.md 2>/dev/null)"
[ -z "$L" ] && ok "legacy-agent-* 없음" || { wn "폐기 역할 파일 남음(집행 훅이 소환은 거부함) — 사용자 승인 뒤 삭제:"; echo "$L" | sed 's/^/     /'; }

echo "== 8. eval 음성·경계 케이스"
N="$(python3 -c 'import json; c=json.load(open("evals/cases.json",encoding="utf-8"))["cases"]; print(sum(1 for x in c if x.get("kind") in ("negative","boundary")))' 2>/dev/null || echo 0)"
[ "${N:-0}" -ge 10 ] && ok "음성·경계 ${N}건" || ng "음성·경계 케이스 ${N:-0}건 < 10 (트리거 경계 테스트)"

echo "== 9. 오라클 절 결과 파일 규칙 (Stop 훅 요구와 일치)"
M="$(for t in research-team webdev-pipeline audit-team datapipe-team campaign-team strategy-team design-team youtube-team cost-team ops-team lib-team; do grep -L "03_oracle_<이름>.md" skills/$t/SKILL.md 2>/dev/null; done)"
[ -z "$M" ] && ok "팀 11 오라클 절에 결과 파일 규칙" || { wn "결과 파일 규칙 누락:"; echo "$M" | sed 's/^/     /'; }

echo; echo "검사 결과: NG $fail · 경고 $warn"
[ $fail -eq 0 ] && echo "RESULT: PASS" || echo "RESULT: FAIL"
[ $fail -eq 0 ]
