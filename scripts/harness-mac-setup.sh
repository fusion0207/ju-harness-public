#!/usr/bin/env bash
# harness-mac-setup.sh — 4단계 적용 뒤 맥(~/.claude 쪽)에서 해야 하는 일을 한 번에. 비파괴: 삭제 없음, settings.json 은 백업 후 키 1개만 추가/수정.
#   bash ~/ju-harness-public/scripts/harness-mac-setup.sh            전부 실행
#   bash ~/ju-harness-public/scripts/harness-mac-setup.sh --check    바꾸지 않고 현재 상태만 출력
# 한다: ① settings.json env CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS="0" ② ~/.claude 링크 갱신(스킬·에이전트·워크플로) ③ Claude Code 버전·워크플로 설정 확인
#       ④ harness-verify-v2.sh(폐기 역할 파일 포함) ⑤ 다음 명령(eval·파일럿)과 승인 대기 항목 출력
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; CHECK=0; [ "${1:-}" = "--check" ] && CHECK=1
S="$HOME/.claude/settings.json"
step(){ printf '\n\033[36m== %s ==\033[0m\n' "$1"; }
ok(){ printf '  \033[32m[OK]\033[0m %s\n' "$1"; }
wn(){ printf '  \033[33m[!!]\033[0m %s\n' "$1"; }

step "① settings.json — Agent Teams 플래그 기본 끔(이름 붙인 서브에이전트 모드, execution-modes.md)"
CUR="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])) if __import__("os").path.exists(sys.argv[1]) else {}; print((d.get("env") or {}).get("CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS","(없음)"))' "$S" 2>/dev/null || echo "(읽기 실패)")"
echo "  현재: CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS = $CUR"
if [ "$CHECK" = 0 ] && [ "$CUR" != "0" ]; then
  [ -f "$S" ] && cp -p "$S" "$S.bak-$(date +%Y%m%d-%H%M%S)"
  python3 - "$S" <<'PY'
import json,os,sys
p=sys.argv[1]; d=json.load(open(p)) if os.path.exists(p) else {}
d.setdefault("env",{})["CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"]="0"
json.dump(d,open(p,"w"),ensure_ascii=False,indent=2); open(p,"a").write("\n")
PY
  ok "env.CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=\"0\" 기록(백업 $S.bak-*) — 열린 세션에도 저장 즉시 반영됨(공식)"
else [ "$CUR" = "0" ] && ok "이미 0" || wn "--check: 바꾸지 않음"; fi
step "①-b db-guard 훅(PreToolUse Bash·SQL MCP) · 날짜 규칙 링크"
DBG="$(python3 -c 'import json,sys,os; p=sys.argv[1]; d=json.load(open(p)) if os.path.exists(p) else {}; print("yes" if "db-guard.sh" in json.dumps(d.get("hooks",{})) else "no")' "$S" 2>/dev/null || echo no)"
# 실패하면 막기: Claude Code 2.1.295+ 로 확인될 때만 "onFailure":"block" — 이미 등록된 PC 의 갱신은 아래 ①-d harness-hooks-register.py 가 맡는다(훅 파일이 있을 때만 붙임)
CCV="$(claude --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
if [ "$DBG" = yes ]; then ok "db-guard 훅 등록됨"
elif [ "$CHECK" = 0 ]; then
  [ -f "$S" ] && cp -p "$S" "$S.bak-$(date +%Y%m%d-%H%M%S)"
  python3 - "$S" "$ROOT" "$CCV" <<'PY'
import json,os,sys
p,root,ccv=sys.argv[1],sys.argv[2],sys.argv[3]; d=json.load(open(p)) if os.path.exists(p) else {}
pre=d.setdefault("hooks",{}).setdefault("PreToolUse",[])
h={"type":"command","command":f"bash {root}/hooks/db-guard.sh","timeout":10}
try: v=tuple(int(x) for x in ccv.split("."))
except ValueError: v=None
if v and v>=(2,1,295) and os.environ.get("JU_DBGUARD_ONFAIL")!="0" and os.path.isfile(f"{root}/hooks/db-guard.sh"): h["onFailure"]="block"
pre.append({"matcher":"Bash|mcp__.*(sql|migration|postgres|supabase|mysql).*","hooks":[h]})
json.dump(d,open(p,"w"),ensure_ascii=False,indent=2); open(p,"a").write("\n")
PY
  ok "db-guard 훅 추가(백업 $S.bak-*)"
else wn "--check: db-guard 미등록"; fi
OFB="$(python3 -c 'import json,sys,os; p=sys.argv[1]; d=json.load(open(p)) if os.path.exists(p) else {}; print("yes" if any(h.get("onFailure")=="block" for g in d.get("hooks",{}).get("PreToolUse",[]) for h in g.get("hooks",[]) if "db-guard.sh" in h.get("command","")) else "no")' "$S" 2>/dev/null || echo no)"
echo "  Claude Code ${CCV:-(버전 확인 못 함)} · db-guard 실패하면 막기: $OFB (2.1.295 이상이면 ①-d 훅 등록 점검이 붙인다 · 하네스 폴더를 옮기거나 지우기 전에 README 11-1 복구 절차)"
WCH="$(python3 -c 'import json,sys,os; p=sys.argv[1]; d=json.load(open(p)) if os.path.exists(p) else {}; print("yes" if "watch.sh" in json.dumps(d.get("hooks",{})) else "no")' "$S" 2>/dev/null || echo no)"
if [ "$WCH" = yes ]; then ok "watch 훅(시간 예산·반복 실패) 등록됨"
elif [ "$CHECK" = 0 ]; then
  [ -f "$S" ] && cp -p "$S" "$S.bak-$(date +%Y%m%d-%H%M%S)"
  python3 - "$S" "$ROOT" <<'PY'
import json,os,sys
p,root=sys.argv[1],sys.argv[2]; d=json.load(open(p)) if os.path.exists(p) else {}
h=d.setdefault("hooks",{})
h.setdefault("PreToolUse",[]).append({"matcher":"*","hooks":[{"type":"command","command":f"bash {root}/hooks/watch.sh pre","timeout":10}]})
h.setdefault("PostToolUse",[]).append({"matcher":"Bash","hooks":[{"type":"command","command":f"bash {root}/hooks/watch.sh post","timeout":10}]})
json.dump(d,open(p,"w"),ensure_ascii=False,indent=2); open(p,"a").write("\n")
PY
  ok "watch 훅 추가 — PreToolUse(*) 시간 예산 · PostToolUse(Bash) 반복 실패 (백업 $S.bak-*)"
else wn "--check: watch 훅 미등록"; fi
mkdir -p "$HOME/.claude/rules"
if [ -L "$HOME/.claude/rules/date-calculation.md" ] || [ -f "$HOME/.claude/rules/date-calculation.md" ]; then ok "날짜 규칙 링크 있음"
elif [ "$CHECK" = 0 ]; then ln -s "$ROOT/rules/date-calculation.md" "$HOME/.claude/rules/date-calculation.md" && ok "날짜 규칙 링크(~/.claude/rules/date-calculation.md, 상시 로드)"
else wn "--check: 날짜 규칙 링크 없음"; fi
if [ ! -e "$HOME/.claude/rules/progress-display.md" ]; then [ "$CHECK" = 0 ] && ln -s "$ROOT/rules/progress-display.md" "$HOME/.claude/rules/progress-display.md" && ok "진행 표시 규칙 링크(~/.claude/rules/progress-display.md, 상시 로드)" || wn "--check: 진행 표시 규칙 링크 없음"; else ok "진행 표시 규칙 링크 있음"; fi
step "①-c 언어 고정(한국어) — settings language · korean-lock 훅 · 규칙 링크"
KOR="$(python3 -c 'import json,sys,os; p=sys.argv[1]; d=json.load(open(p)) if os.path.exists(p) else {}; print("yes" if "korean-lock.sh" in json.dumps(d.get("hooks",{})) and d.get("language")=="korean" else "no")' "$S" 2>/dev/null || echo no)"
if [ "$KOR" = yes ]; then ok "언어 고정 등록됨(language=korean · korean-lock 훅)"
elif [ "$CHECK" = 0 ]; then
  [ -f "$S" ] && cp -p "$S" "$S.bak-$(date +%Y%m%d-%H%M%S)"
  python3 - "$S" "$ROOT" <<'PY'
import json,os,sys
p,root=sys.argv[1],sys.argv[2]; d=json.load(open(p)) if os.path.exists(p) else {}
d["language"]="korean"
h=d.setdefault("hooks",{}); cmd=f"bash {root}/hooks/korean-lock.sh"
if "korean-lock.sh" not in json.dumps(h):
    h.setdefault("UserPromptSubmit",[]).append({"hooks":[{"type":"command","command":cmd,"timeout":5}]})
    h.setdefault("SessionStart",[]).append({"matcher":"startup|resume|clear|compact","hooks":[{"type":"command","command":cmd,"timeout":5}]})
if "korean-guard.py" not in json.dumps(h):
    h.setdefault("Stop",[]).append({"hooks":[{"type":"command","command":f"python3 {root}/hooks/korean-guard.py","timeout":10}]})
json.dump(d,open(p,"w"),ensure_ascii=False,indent=2); open(p,"a").write("\n")
PY
  ok "language=korean · korean-lock 훅(UserPromptSubmit·SessionStart) 추가 (백업 $S.bak-*)"
else wn "--check: 언어 고정 미등록"; fi
for r in korean-only branch-naming-core branch-naming korean-prose-quality ci-actions-budget; do   # branch-naming·prose·ci 는 paths 조건부
  if [ -e "$HOME/.claude/rules/$r.md" ]; then ok "규칙 링크 있음: $r"
  elif [ "$CHECK" = 0 ]; then ln -s "$ROOT/rules/$r.md" "$HOME/.claude/rules/$r.md" && ok "규칙 링크(~/.claude/rules/$r.md, 상시 로드)"
  else wn "--check: 규칙 링크 없음: $r"; fi
done
step "①-d 훅·스킬 목록 일괄 점검"
if [ "$CHECK" = 0 ]; then python3 "$ROOT/scripts/harness-hooks-register.py" && ok "훅 등록 점검 완료(빠진 것만 추가)"; python3 "$ROOT/scripts/harness-skill-listing.py" >/dev/null && ok "스킬 목록 name-only 적용"
else python3 "$ROOT/scripts/harness-hooks-register.py" --check || wn "--check: 빠진 훅 있음"; fi
grep -q '"disableWorkflows": *true' "$S" 2>/dev/null && wn "disableWorkflows=true — 워크플로 파일럿을 쓰려면 끄기" || ok "disableWorkflows 아님"

step "② ~/.claude 링크 갱신 (스킬·에이전트·워크플로)"
if [ "$CHECK" = 0 ]; then
  bash "$ROOT/scripts/harness-link-user.sh" 2>&1 | tail -1 | sed 's/^/  /'
  bash "$ROOT/scripts/harness-link-workflows.sh" 2>&1 | sed 's/^/  /'
else echo "  (--check) 링크 수: skills $(ls ~/.claude/skills 2>/dev/null | wc -l | tr -d ' ') · agents $(ls ~/.claude/agents 2>/dev/null | wc -l | tr -d ' ') · workflows $(ls ~/.claude/workflows 2>/dev/null | wc -l | tr -d ' ')"; fi
[ -e "$HOME/.claude/skills/chief" ] && ok "chief 링크" || wn "chief 링크 없음"

step "③ Claude Code 버전·훅 연결"
V="$(claude --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"; echo "  claude: ${V:-미설치/경로 없음}"
if [ -n "$V" ]; then python3 - "$V" <<'PY'
import sys; v=tuple(int(x) for x in sys.argv[1].split("."))
print("  [OK] 워크플로(/workflow-authoring) 가능: v2.1.248+" if v>=(2,1,248) else "  [!!] v2.1.248 미만 — `claude update` 뒤 워크플로 파일럿")
print("  [OK] fable 별칭·SUBAGENT_MODEL_FORCE: v2.1.257+" if v>=(2,1,257) else "  [!!] v2.1.257 미만 — `claude update` 권장")
print("  [OK] db-guard 실패하면 막기(onFailure): v2.1.295+" if v>=(2,1,295) else "  [!!] v2.1.295 미만 — db-guard 실패하면 막기 미적용(`claude update` 뒤 이 스크립트 재실행)")
print("  [OK] 서브에이전트 report·summary 파일 쓰기 수정: v2.1.347+ (이 맥 확인 결과를 실장에게 알리면 브리프 표준 문구 1번 줄 정리 가능)" if v>=(2,1,347) else "  [!!] v2.1.347 미만 — 브리프 표준 문구 'report·summary… 금지' 줄 유지")
PY
fi
for h in agent-budget gate-enforce mission-trace chief-intake harness-banner db-guard watch; do grep -q "$h.sh" "$S" 2>/dev/null && printf '  [OK] 훅 %s\n' "$h" || printf '  [!!] 훅 %s 가 settings.json 에 없음 — python3 ~/ju-harness-public/scripts/harness-hooks-register.py\n' "$h"; done

step "④ 검증 (harness-verify-v2.sh — 폐기 역할 파일 포함)"
JU_HARNESS_DIR="$ROOT" bash "$ROOT/scripts/harness-verify-v2.sh" 2>&1 | grep "\[NG\]\|\[!!\]\|RESULT\|legacy-agent\|     " | sed 's/^/  /'
JU_HARNESS_DIR="$ROOT" python3 "$ROOT/scripts/harness-budget.py" 2>&1 | grep "합계\|판정" | sed 's/^/  /'

step "⑤ 다음 — 손으로 (각 1회)"
cat <<EOF
  A. eval 20건 (Fable 20콜, 소환 없음, 5~10분):
       bash ~/ju-harness-public/scripts/harness-eval.sh --run --out ~/ju-harness-public/docs/evals/$(date +%F).md
     기대: positive 10 은 기대 팀, negative 5(E11·E12·E14·E18·E19) 는 chief-direct, boundary 5 는 표의 팀·등급. FAIL 행만 보내주면 라우팅 표·description 을 고친다.
  B. 워크플로 파일럿 (Dynamic workflows 가 /config 에서 켜져 있어야 함):
       새 Claude Code 세션 → /reload-skills → /audit-fanout "main..HEAD"   (또는 아무 git 범위)
     승인 카드가 뜨면 Yes. 끝나면 python3 ~/ju-harness-public/scripts/harness-roster.py --all 로 워크플로 에이전트가 트레이스에 잡혔는지 확인 → 이 결과가 모드 A 확장 여부를 정한다.
  C. claude.ai 번들(팀·스킬이 바뀐 때만): bash ~/ju-harness-public/scripts/harness-dist.sh ~/Downloads/claude-harness-skills-$(date +%F)
     로 만든 뒤 그 폴더의 *.skill 전부 → claude.ai 설정 > 기능 > 스킬 (기존 것 교체).
EOF
# D. 승인 대기(삭제라서 보류) — 대상이 있을 때만 보인다
NT=$(find "$ROOT/.git/objects" -name 'tmp_obj_*' 2>/dev/null | wc -l | tr -d ' '); N3=$(ls "$HOME"/.claude/agents/legacy-agent-*.md 2>/dev/null | wc -l | tr -d ' ')
if [ "$NT" != 0 ] || [ "$N3" != 0 ]; then
  echo "  D. 승인 대기(삭제라서 보류):"
  [ "$NT" != 0 ] && echo "     (1) ~/ju-harness-public/.git/objects/tmp_obj_* ${NT}개 — git 임시 파일, 무해"
  [ "$N3" != 0 ] && echo "     (2) ~/.claude/agents/legacy-agent-*.md ${N3}개 — 구 편제, 집행 훅이 소환 거부 중"
fi
exit 0
