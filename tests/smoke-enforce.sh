#!/usr/bin/env bash
# smoke-enforce.sh — 집행 훅 5개를 가짜 훅 JSON 으로 돌려 계약을 확인한다 (apply.sh 6단계와 수동 실행 공용).
#   bash tests/smoke-enforce.sh [ju-harness-public 루트]
set -u
KIT="$(cd "$(dirname "$0")/.." && pwd)"
JU="$(cd "${1:-$KIT}" && pwd)"       # 키트 자체로도, 적용된 저장소로도 테스트 가능(절대 경로로)
export JU_HARNESS_DIR="$JU"
export JU_GATE_REQUIRE_ORACLE=0 JU_GATE_REQUIRE_LOOPSTATE=0   # 기존 케이스는 게이트 판정만 본다. 오라클·수렴 요구는 10절에서 켠다
export JU_REQUIRE_LEAD=0   # 팀장 계층 요구는 13절에서 켠다(저장소 agents/ 에 *-lead 가 있어 기존 케이스에 걸리므로)
export JU_REQUIRE_RETURN=0 JU_INTAKE_BACKOFF=0   # 수집 마감·알림 백오프는 16절에서 켠다
export JU_REQUIRE_JR=0   # 합동 검토 차단은 smoke-joint.sh 가 본다
T="$(mktemp -d)"; export JU_STATE_DIR="$T/state" JU_TRACE_DIR="$T/trace"
W="$T/work"; mkdir -p "$W/docs/harness/cost/smoke/_workspace" "$T/agents"
# 가짜 역할 파일(등록 판별용): 실제 ~/.claude/agents 를 쓰지 않도록 HOME 을 바꾼다
export HOME="$T/home"; mkdir -p "$HOME/.claude/agents" "$HOME/.claude/skills/chief"
printf -- '---\nname: cost-analyst\nmodel: opus\n---\n' > "$HOME/.claude/agents/cost-analyst.md"
printf -- '---\nname: chief-verifier-detail\nmodel: fable\neffort: xhigh\n---\n' > "$HOME/.claude/agents/chief-verifier-detail.md"
printf -- '---\nname: chief-verifier-final\nmodel: fable\neffort: xhigh\n---\n' > "$HOME/.claude/agents/chief-verifier-final.md"
pass=0; fail=0
ok(){ echo "  [OK] $1"; pass=$((pass+1)); }
ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
H(){ bash "$JU/hooks/$1"; }                       # 훅 실행(stdin JSON)
J(){ python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$1"; }   # JSON 경로 추출
cd "$W"
SID="smoke-$$"

echo "== 1. 임무 없음 + fork 소환 → strict 거부, Explore 허용 =="
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"fork","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && ok "fork 거부(임무 없음·strict)" || ng "fork 거부 실패: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"Explore","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && ok "Explore 허용" || ng "Explore: $R"
R=$(JU_ENFORCE_STRICT=0 printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"general-purpose","prompt":"x"}}' "$SID" "$W" | JU_ENFORCE_STRICT=0 H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && ok "strict=0 이면 general-purpose 허용" || ng "strict=0: $R"

echo "== 2. 임무 open(XL) → 등록 소환 허용(model 미명시 경고), fork 거부 =="
bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/smoke" XL cost-team >/dev/null && ok "mission open" || ng "mission open"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-analyst","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && printf '%s' "$R" | grep -q "model 매개변수" && ok "등록 소환 허용 + model 미명시 경고" || ng "등록 소환: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"fork","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && ok "XL 임무 중 fork 거부" || ng "XL fork: $R"

echo "== 3. Fable 동시 상주 ≤2: start 2개 후 3번째 fable 소환 거부 =="
for i in 1 2; do printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"a%s","agent_type":"chief-verifier-v%s"}' "$SID" "$W" "$i" "$i" | H mission-trace.sh; done
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"chief-verifier-detail","model":"fable","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && ok "fable 동시 상주 초과 거부" || ng "동시 상주: $R"
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"a1","agent_type":"chief-verifier-detail","last_assistant_message":"판정: APPROVE"}' "$SID" "$W" | H mission-trace.sh
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"chief-verifier-detail","model":"fable","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && ok "하나 종료 후 fable 소환 허용" || ng "종료 후: $R"

printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"a3","agent_type":"chief-verifier-detail"}' "$SID" "$W" | H mission-trace.sh>/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"chief-verifier-detail","model":"fable","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && ok "다시 2개 상주 → 거부" || ng "재상주: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"chief-verifier-detail","model":"fable","prompt":"x"}}' "$SID" "$W" | JU_FABLE_STALE_MIN=0 H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && printf '%s' "$R" | grep -q "agent-done" && ok "활동 없는 fable 도 자동 제외 안 함 — 거부문에 agent-done 안내(Codex 회차2 재검증 M6)" || ng "stale fable: $R"
CLAUDE_CODE_SESSION_ID="$SID" bash "$JU/scripts/mission.sh" agent-done a3 "한도로 끊김 확인" >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"chief-verifier-detail","model":"fable","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && ok "agent-done 로 종료 기록 뒤 fable 소환 허용" || ng "agent-done: $R"
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"a3","agent_type":"chief-verifier-detail"}' "$SID" "$W" | H mission-trace.sh>/dev/null

echo "== 4. 예산: JU_BUDGET_AGENTS=3 → 4번째 소환 거부 =="
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-analyst","model":"opus","prompt":"x"}}' "$SID" "$W" | JU_BUDGET_AGENTS=3 H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && printf '%s' "$R" | grep -q "예산" && ok "소환 예산 거부" || ng "예산: $R"

echo "== 5. Stop: XL + 게이트 파일 없음 → 차단 2회 → 3회째 허용(기록) =="
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: cost-team\\n- 등급: XL\\n- 편성표: …\\n- 검증: 미실행"}' "$SID" "$W" | H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && ok "1차 차단(최종 보고 형식)" || ng "1차: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && ok "2차 차단" || ng "2차: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ -z "$R" ] && grep -q gate_bypass_after_blocks "$JU_TRACE_DIR"/*.jsonl && ok "3차 허용 + bypass 기록" || ng "3차: '$R'"

echo "== 5b. Stop: 중간 턴(질문·승인 요청)은 막지 않고, 최종 보고 형식(등급·편성표·검증)만 막는다 =="
bash "$JU/scripts/mission.sh" reset >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"Codex 판정이 리포트와 갈립니다. 배포 보류로 갈까요, 수정 후 재검토로 갈까요?"}' "$SID" "$W" | H gate-enforce.sh)
[ -z "$R" ] && grep -q gate_skip_midturn "$JU_TRACE_DIR"/*.jsonl && ok "중간 질문 턴 통과" || ng "midturn: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"## 종합 보고\\n- 배정: audit-team\\n- 등급: XL\\n- 편성표: …\\n- 검증: 정밀·최종 검증 미실행\\n- 산출물 경로: docs/…"}' "$SID" "$W" | H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && ok "최종 보고 턴 차단" || ng "final: $R"
bash "$JU/scripts/mission.sh" reset >/dev/null && ok "mission reset"

echo "== 6. Stop: 게이트 파일에 판정: APPROVE → 허용 / REQUEST_CHANGES → 차단 =="
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/smoke" L cost-team >/dev/null
printf '# 최종 검증\n판정: REQUEST_CHANGES\n' > "$W/docs/harness/cost/smoke/_workspace/04_gate_final.md"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && printf '%s' "$R" | grep -q REQUEST_CHANGES && ok "REQUEST_CHANGES 차단" || ng "RC: $R"
printf '# 최종 검증\n실사용 모델: fable xhigh\n판정: APPROVE · rev abc123\n' > "$W/docs/harness/cost/smoke/_workspace/04_gate_final.md"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "APPROVE 허용" || ng "APPROVE: $R"

echo "== 6b. D=저장소 루트 + 게이트 파일이 docs/harness/<팀>/<slug>/_workspace 에 있을 때 → 찾아서 허용 =="
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W" XL audit-team >/dev/null
mkdir -p "$W/docs/harness/audit/ui-x/_workspace"; printf '판정: APPROVE\n' > "$W/docs/harness/audit/ui-x/_workspace/04_gate_final.md"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "저장소 루트 D 에서도 중첩 게이트 파일 인식" || ng "nested: $R"
printf '판정: REQUEST_CHANGES\n' > "$W/docs/harness/audit/ui-x/_workspace/04_gate_final.md"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && ok "중첩 게이트 REQUEST_CHANGES 차단" || ng "nested RC: $R"
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/smoke" L cost-team >/dev/null
printf '# 최종 검증\n판정: APPROVE\n' > "$W/docs/harness/cost/smoke/_workspace/04_gate_final.md"

echo "== 7. close: L/XL 비승인은 사유 필수, UNVERIFIED+사유 OK → Stop 허용 =="
bash "$JU/scripts/mission.sh" close UNVERIFIED >/dev/null 2>&1 && ng "사유 없는 UNVERIFIED close 가 통과함" || ok "사유 없는 close 거절"
bash "$JU/scripts/mission.sh" close UNVERIFIED "최종 검증 폴백(Opus) — 재검증 불가" >/dev/null && ok "UNVERIFIED+사유 close" || ng "close"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "closed 임무 → Stop 허용" || ng "closed stop: $R"

echo "== 8. intake / banner / S·M 임무 =="
R=$(printf '{"session_id":"%s","cwd":"%s","prompt":"우리 회사 9월 원가 점검 돌려줘 — 지점별로"}' "$SID" "$W" | H chief-intake.sh)
printf '%s' "$R" | grep -q "chief §2 접수" && ok "intake 리마인드" || ng "intake: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","prompt":"/relay"}' "$SID" "$W" | H chief-intake.sh); [ -z "$R" ] && ok "슬래시 명령은 무시" || ng "slash: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SessionStart","source":"startup"}' "$SID" "$W" | H harness-banner.sh)
printf '%s' "$R" | grep -q "하네스 베이스" && ok "banner" || ng "banner: $R"
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/ops/smoke" M ops-team >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"general-purpose","prompt":"x"}}' "$SID" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && printf '%s' "$R" | grep -q "권장" && ok "M 임무: 미등록 허용+경고" || ng "M: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | H gate-enforce.sh); [ -z "$R" ] && ok "M 임무 Stop 허용" || ng "M stop: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","prompt":"FAQ만 다시 봐줘 톤 바꿔서"}' "$SID" "$W" | H chief-intake.sh)
printf '%s' "$R" | grep -q "진행 중 임무" && ok "진행 중 임무 알림" || ng "진행중: $R"

echo "== 9. roster / disabled =="
python3 "$JU/scripts/harness-roster.py" --all | grep -q "편성표" && ok "roster 출력" || ng "roster"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"fork","prompt":"x"}}' "$SID" "$W" | JU_ENFORCE_DISABLED=1 H agent-budget.sh); [ -z "$R" ] && ok "DISABLED=1 무동작" || ng "disabled: $R"
R=$(printf 'not json' | H agent-budget.sh); ok "깨진 입력도 세션을 막지 않음(출력: '${R:0:30}')"

echo "== 10. 승격: 폐기 역할 파일 거부 / L·XL 종료에 오라클·loop_state 요구 =="
printf -- '---\nname: legacy-agent-verifier-detail\nmodel: fable\n---\n' > "$HOME/.claude/agents/legacy-agent-verifier-detail.md"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"legacy-agent-verifier-detail","model":"fable","prompt":"x"}}' "$SID" "$W" | JU_ENFORCE_DISABLED= H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && printf '%s' "$R" | grep -q "폐기된 역할 파일" && ok "legacy-agent-* 소환 거부(등록돼 있어도)" || ng "폐기 거부: $R"
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/smoke" L cost-team >/dev/null
printf '# 최종 검증\n판정: APPROVE\n' > "$W/docs/harness/cost/smoke/_workspace/04_gate_final.md"
rm -f "$W/docs/harness/cost/smoke/_workspace/03_oracle_"*.md "$W/docs/harness/cost/smoke/_workspace/loop_state.json"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: cost-team\\n- 등급: L\\n- 검증: APPROVE"}' "$SID" "$W" | JU_GATE_REQUIRE_ORACLE=1 JU_GATE_REQUIRE_LOOPSTATE=1 H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && printf '%s' "$R" | grep -q "03_oracle_" && printf '%s' "$R" | grep -q "loop_state" && ok "APPROVE 여도 오라클·loop_state 없으면 차단(둘 다 사유에)" || ng "승격 차단: $R"
printf '# oracle\n합계 OK\n' > "$W/docs/harness/cost/smoke/_workspace/03_oracle_numbers.md"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | JU_GATE_REQUIRE_ORACLE=1 JU_GATE_REQUIRE_LOOPSTATE=1 H gate-enforce.sh)
[ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && ! printf '%s' "$R" | grep -q "03_oracle_" && printf '%s' "$R" | grep -q "loop_state" && ok "오라클만 있으면 loop_state 사유로 차단" || ng "부분: $R"
(cd "$W/docs/harness/cost/smoke" && python3 "$JU/scripts/loop-state.py" add V1 APPROVE >/dev/null 2>&1 || python3 - <<'EOF'
import json; json.dump({"rounds":[{"ts":"t","verifier":"V1","verdict":"APPROVE","findings":[],"remaining":0}]}, open("_workspace/loop_state.json","w"))
EOF
)
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | JU_GATE_REQUIRE_ORACLE=1 JU_GATE_REQUIRE_LOOPSTATE=1 H gate-enforce.sh)
[ -z "$R" ] && ok "오라클 + loop_state + APPROVE → 허용" || ng "승격 허용: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' "$SID" "$W" | JU_GATE_REQUIRE_ORACLE=0 JU_GATE_REQUIRE_LOOPSTATE=0 H gate-enforce.sh)
[ -z "$R" ] && ok "env 로 끄면 판정만 본다" || ng "끔: $R"

echo "== 11. db-guard (PreToolUse Bash·SQL MCP) =="
D(){ python3 -c 'import json,sys; t=sys.argv[1]; v=sys.argv[2]; print(json.dumps({"tool_name":t,"tool_input":({"command":v} if t=="Bash" else {"query":v})}))' "$1" "$2" | H db-guard.sh | python3 -c 'import json,sys; s=sys.stdin.read(); print(json.loads(s)["hookSpecificOutput"]["permissionDecision"] if s else "allow")'; }
[ "$(D Bash 'psql "$DATABASE_URL" -c "DELETE FROM orders"')" = deny ] && ok "원격/불명 WHERE 없는 DELETE → deny" || ng "db-guard deny"
[ "$(D Bash 'psql -h localhost -c "TRUNCATE sales"')" = ask ] && ok "로컬 TRUNCATE → ask" || ng "db-guard ask"
[ "$(D Bash 'psql -c "DELETE FROM t WHERE id=1"')" = allow ] && ok "WHERE 있는 DELETE 허용" || ng "db-guard where"
[ "$(D Bash 'grep -rn "DROP TABLE" src/')" = allow ] && ok "DB 클라이언트 없는 문자열은 무시" || ng "db-guard grep"
[ "$(D Bash 'npx prisma migrate reset --force')" = deny ] && ok "prisma migrate reset → deny" || ng "db-guard prisma"
[ "$(D mcp__supabase__execute_sql 'DROP TABLE users')" = deny ] && ok "SQL MCP DROP → deny" || ng "db-guard mcp"
[ "$(D Bash 'psql --command="DROP TABLE x"')" = deny ] && ok "--command= 붙여 쓴 SQL 도 잡음" || ng "db-guard optprefix"
[ "$(D Bash 'git commit -m "fix: DROP TABLE in psql docs"')" = allow ] && ok "DB 클라이언트 아닌 명령의 인자는 무시(git commit)" || ng "db-guard git"
[ "$(JU_DBGUARD_DISABLED=1 D Bash 'dropdb x')" = allow ] && ok "JU_DBGUARD_DISABLED=1 무동작" || ng "db-guard disabled"

echo "== 12. 진행 표시 (mission-trace systemMessage) =="
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"p1","agent_type":"campaign-copywriter"}' "$SID" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "데이비드 팀 크루(campaign-copywriter) 작업 시작" && ok "SubagentStart → ▶ 호칭 표시" || ng "progress start: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"p1","agent_type":"campaign-copywriter"}' "$SID" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "✓ 데이비드 팀 크루(campaign-copywriter) 완료" && ok "SubagentStop → ✓ 완료 표시" || ng "progress stop: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"p2","agent_type":"chief-verifier-detail"}' "$SID" "$W" | JU_PROGRESS_MSG=0 H mission-trace.sh)
[ -z "$R" ] && ok "JU_PROGRESS_MSG=0 무표시" || ng "progress off: $R"

echo "== 13. 팀장 계층 (lead-enforce) =="
export JU_REQUIRE_LEAD=1
printf -- '---\nname: cost-lead\nmodel: opus\n---\n' > "$HOME/.claude/agents/cost-lead.md"
SID2="lead-$$"
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/lead" M cost-team >/dev/null
FIN='{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: cost-team\\n- 등급: M\\n- 검증: APPROVE"}'
R=$(printf "$FIN" "$SID2" "$W" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "lead-enforce" && ok "M 임무 팀장 소환 0건 최종 보고 → 차단" || ng "lead block: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-lead","model":"opus","prompt":"x"}}' "$SID2" "$W" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && ok "팀장 소환 허용" || ng "lead spawn: $R"
R=$(printf "$FIN" "$SID2" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "팀장 소환 후 M 최종 보고 허용" || ng "lead allow: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"l1","agent_type":"cost-lead"}' "$SID2" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "월튼 팀장(cost-lead)" && ok "진행 표시: 팀장 호칭" || ng "lead nick: $R"
SID3="lead2-$$"; bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/lead2" M cost-team >/dev/null
R=$(printf "$FIN" "$SID3" "$W" | JU_REQUIRE_LEAD=0 H gate-enforce.sh)
[ -z "$R" ] && ok "JU_REQUIRE_LEAD=0 무동작" || ng "lead off: $R"
R=$(printf "$FIN" "$SID3" "$W" | H gate-enforce.sh); R2=$(printf "$FIN" "$SID3" "$W" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "lead-enforce" && [ -z "$R2" ] && ok "1회 차단 후 허용(트레이스 lead_bypass)" || ng "lead max: $R / $R2"
SID4="lead3-$$"; bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/lead3" M cost-team direct >/dev/null
R=$(printf "$FIN" "$SID4" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "직접 호출(direct) 임무 면제" || ng "lead direct: $R"
SID5="lead4-$$"; bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/cost/lead4" L cost-team gate=none >/dev/null
R=$(printf "$FIN" "$SID5" "$W" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "lead-enforce" && printf '%s' "$R" | grep -q "UNVERIFIED" && ! printf '%s' "$R" | grep -q "close NA" && ok "L 임무 출구는 UNVERIFIED(NA 안내 없음)" || ng "lead L exit: $R"
bash "$JU/scripts/mission.sh" clear >/dev/null

echo "== 14. 시간 예산·반복 실패 (watch) =="
export JU_WATCH_DIR="$T/watch"
WP(){ printf '%s' "$1" | bash "$JU/hooks/watch.sh" "$2"; }
WAGE(){ python3 - "$JU_WATCH_DIR/$1.json" "$2" "$3" <<'PY'
import json,sys,datetime as d
p,a,m=sys.argv[1],sys.argv[2],int(sys.argv[3]); s=json.load(open(p)); k=d.timezone(d.timedelta(hours=9))
s["agents"][a]["first"]=(d.datetime.now(k)-d.timedelta(minutes=m)).isoformat(); json.dump(s,open(p,"w"))
PY
}
WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' pre >/dev/null
WAGE w1 c1 17; R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' pre)
printf '%s' "$R" | grep -q "80%" && ok "크루 17분 → 80% 경고" || ng "watch warn: $R"
WAGE w1 c1 22; R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' pre)
printf '%s' "$R" | grep -q "자동 연장" && ! printf '%s' "$R" | grep -q '"deny"' && ok "크루 22분 → 자동 연장 1회(허용·체크포인트 요구)" || ng "watch extend: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' pre)
[ -z "$R" ] && ok "연장 안(25분 미만)에서는 계속 허용" || ng "watch extended run: $R"
WAGE w1 c1 31; R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' pre)
printf '%s' "$R" | grep -q '"deny"' && ok "크루 31분(연장 소진) → 새 명령 거부(정리 단계)" || ng "watch over: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Write","tool_input":{}}' pre)
[ -z "$R" ] && ok "정리 단계 Write 허용" || ng "watch wrapup: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"SubagentHandback","tool_input":{}}' pre)
[ -z "$R" ] && ok "정리 단계 반환(SubagentHandback) 허용" || ng "watch wrapup handback: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"git add -A && git commit -qm wip"}}' pre)
[ -z "$R" ] && ok "정리 단계 git add·commit 허용" || ng "watch wrapup git: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"git add -A && git commit -m \"정리; 결과 | 남은 일\\n둘째 줄\""}}' pre)
[ -z "$R" ] && ok "정리 단계 커밋 메시지 안의 ; | 개행 허용" || ng "watch wrapup quoted msg: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"touch _workspace/crew-a.done"}}' pre)
[ -z "$R" ] && ok "정리 단계 touch(.done) 허용" || ng "watch wrapup touch: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"git status # \"\nprintf x\n# \""}}' pre)
printf '%s' "$R" | grep -q '"deny"' && ok "정리 단계 주석 속 따옴표 우회 거부" || ng "watch comment bypass: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"git commit -m \"$(id)\""}}' pre)
printf '%s' "$R" | grep -q '"deny"' && ok "정리 단계 명령 치환 커밋 거부" || ng "watch wrapup subst: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"git push origin x"}}' pre)
printf '%s' "$R" | grep -q '"deny"' && ok "정리 단계 git push 거부" || ng "watch wrapup push: $R"
WAGE w1 c1 41; R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' pre)
printf '%s' "$R" | grep -q "2배" && printf '%s' "$R" | grep -q '"permissionDecision": *"deny"' && ok "2배 초과 → 새 작업 거부" || ng "watch hard: $R"
R=$(WP '{"session_id":"w1","agent_id":"c1","agent_type":"campaign-copywriter","tool_name":"Write","tool_input":{}}' pre)
[ -z "$R" ] && ok "2배 초과에도 결과 쓰기(Write) 허용 — 반환 정리" || ng "watch hard wrapup: $R"
for TC in '"Bash","tool_input":{"command":"git add -A && git commit -qm wip"}' '"SendMessage","tool_input":{}' '"SubagentHandback","tool_input":{}'; do
  R=$(WP "{\"session_id\":\"w1\",\"agent_id\":\"c1\",\"agent_type\":\"campaign-copywriter\",\"tool_name\":$TC}" pre)
  [ -z "$R" ] && ok "2배 초과 허용: ${TC%%,*}" || ng "watch hard allow $TC: $R"
done
for TC in '"Grep","tool_input":{"pattern":"x"}' '"Agent","tool_input":{}' '"Bash","tool_input":{"command":"git status\\nid"}' '"Bash","tool_input":{"command":"git status & id"}' '"Bash","tool_input":{"command":"git diff --ext-diff"}'; do
  R=$(WP "{\"session_id\":\"w1\",\"agent_id\":\"c1\",\"agent_type\":\"campaign-copywriter\",\"tool_name\":$TC}" pre)
  printf '%s' "$R" | grep -q '"permissionDecision": *"deny"' && ok "2배 초과 거부: $TC" || ng "watch hard deny $TC: $R"
done
WPG(){ printf '%s' "$1" | JU_WATCH_GRADE=XL bash "$JU/hooks/watch.sh" pre; }
WPG '{"session_id":"w5","agent_id":"c2","agent_type":"webdev-runner","tool_name":"Bash","tool_input":{"command":"ls"}}' >/dev/null
WAGE w5 c2 21; R=$(WPG '{"session_id":"w5","agent_id":"c2","agent_type":"webdev-runner","tool_name":"Bash","tool_input":{"command":"ls"}}')
printf '%s' "$R" | grep -q "80%" && ! printf '%s' "$R" | grep -q '"deny"' && ok "XL 크루 21분 → 80% 경고만(예산 25분 — S·M·L 이면 이미 연장)" || ng "watch XL: $R"
WP '{"session_id":"w1","agent_id":"l1","agent_type":"campaign-lead","tool_name":"Read","tool_input":{}}' pre >/dev/null
WAGE w1 l1 40; R=$(WP '{"session_id":"w1","agent_id":"l1","agent_type":"campaign-lead","tool_name":"Bash","tool_input":{"command":"ls"}}' pre)
[ -z "$R" ] && ok "팀장 40분 → 허용(예산 60분)" || ng "watch lead: $R"
R=$(WP '{"session_id":"w1","tool_name":"Read","tool_input":{}}' pre); [ -z "$R" ] && ok "메인 세션은 시간 예산 제외" || ng "watch main: $R"
for i in 1 2 3; do R=$(WP '{"session_id":"w2","tool_name":"Bash","tool_input":{"command":"npm test"},"tool_response":{"stdout":"Tests: 2 failed"}}' post); done
printf '%s' "$R" | grep -q "3회 연속 실패" && ok "같은 실패 3회 → 경고" || ng "watch fail warn: $R"
for i in 4 5; do WP '{"session_id":"w2","tool_name":"Bash","tool_input":{"command":"npm test"},"tool_response":{"stdout":"FAIL a.test"}}' post >/dev/null; done
R=$(WP '{"session_id":"w2","tool_name":"Bash","tool_input":{"command":"npm test"}}' pre); printf '%s' "$R" | grep -q '"deny"' && ok "같은 실패 5회 → 6번째 거부" || ng "watch fail block: $R"
WP '{"session_id":"w3","tool_name":"Bash","tool_input":{"command":"npm test"},"tool_response":{"stdout":"FAIL"}}' post >/dev/null
WP '{"session_id":"w3","tool_name":"Bash","tool_input":{"command":"npm test"},"tool_response":{"stdout":"Tests: 0 failed, 9 passed"}}' post >/dev/null
grep -q '"fails": {}' "$JU_WATCH_DIR/w3.json" && ok "성공(0 failed)이면 연속 기록 초기화" || ng "watch reset: $(cat "$JU_WATCH_DIR/w3.json")"
R=$(printf '%s' '{"session_id":"w4","agent_id":"x","agent_type":"campaign-copywriter","tool_name":"Bash","tool_input":{"command":"ls"}}' | JU_WATCH_DISABLED=1 bash "$JU/hooks/watch.sh" pre); [ -z "$R" ] && ok "JU_WATCH_DISABLED=1 무동작" || ng "watch off"

echo "== 15. 위험도별 검증 (gate=detail · risk-tier) =="
export JU_REQUIRE_LEAD=0
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/webdev/t2" L webdev-pipeline gate=detail >/dev/null
mkdir -p "$W/docs/harness/webdev/t2/_workspace"; printf '판정: APPROVE\n' > "$W/docs/harness/webdev/t2/_workspace/04_gate_detail.md"
R=$(printf '{"session_id":"t2-%s","cwd":"%s","hook_event_name":"Stop"}' "$$" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "gate=detail: 정밀 검증 APPROVE 로 L 종료 허용" || ng "gate detail: $R"
bash "$JU/scripts/mission.sh" clear >/dev/null; bash "$JU/scripts/mission.sh" open "$W/docs/harness/webdev/t2b" L webdev-pipeline >/dev/null
mkdir -p "$W/docs/harness/webdev/t2b/_workspace"; printf '판정: APPROVE\n' > "$W/docs/harness/webdev/t2b/_workspace/04_gate_detail.md"
R=$(printf '{"session_id":"t2b-%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: webdev\\n- 등급: L\\n- 검증: V1"}' "$$" "$W" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "block" && ok "gate 기본(최종 검증): 정밀 검증만으로는 차단" || ng "gate final default: $R"
bash "$JU/scripts/mission.sh" clear >/dev/null
# 옛 이름 호환: gate=v1·gate_v1.md·gate_v2.md 는 계속 받고, 옛 역할 이름 소환은 새 이름을 알려 준다
for k in "v1 gate=v1 04_gate_v1.md" "v1n gate=v1 04_gate_detail.md" "v2  04_gate_v2.md"; do
  read -r id a b <<<"$k"; [ -n "$b" ] || { b="$a"; a=""; }
  bash "$JU/scripts/mission.sh" open "$W/docs/harness/webdev/old-$id" L webdev-pipeline $a >/dev/null
  mkdir -p "$W/docs/harness/webdev/old-$id/_workspace"; printf '판정: APPROVE\n' > "$W/docs/harness/webdev/old-$id/_workspace/$b"
  R=$(printf '{"session_id":"old-%s-%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: webdev\\n- 등급: L\\n- 검증: 통과"}' "$id" "$$" "$W" | H gate-enforce.sh)
  [ -z "$R" ] && ok "옛 이름 호환: ${a:-기본} + $b 통과" || ng "옛 이름 $id: $R"
  bash "$JU/scripts/mission.sh" clear all >/dev/null
done
R=$(printf '{"session_id":"old-a-%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"chief-verifier-v2","model":"fable","prompt":"x"}}' "$$" "$W" | H agent-budget.sh)
printf '%s' "$R" | grep -q "chief-verifier-final" && [ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && ok "옛 역할 이름 소환 → 새 이름 안내" || ng "옛 역할 이름: $R"
[ "$(python3 "$JU/scripts/risk-tier.py" --json src/lib/auth.ts docs/a.md | J 'd["tier"]')" = T2c ] && ok "risk-tier: auth → T2c" || ng "risk-tier auth"
[ "$(python3 "$JU/scripts/risk-tier.py" --json src/app/admin/costs/page.tsx | J 'd["tier"]')" = T1 ] && ok "risk-tier: costs 화면(page.tsx) → T1(파일 이름 규칙)" || ng "risk-tier page"
[ "$(python3 "$JU/scripts/risk-tier.py" --json docs/x/auth.md src/app/a.css | J 'd["tier"]')" = T0 ] && ok "risk-tier: 문서·스타일만 → T0" || ng "risk-tier T0"
[ "$(python3 "$JU/scripts/risk-tier.py" --json src/auth/login.ts | J 'd["tier"]')" = T2c ] && ok "risk-tier: auth/ 폴더 안 파일 → T2c(T2c 폴더 이름 매칭)" || ng "risk-tier auth dir"
[ "$(python3 "$JU/scripts/risk-tier.py" --json src/app/api/auth/login/route.ts | J 'd["tier"]')" = T2c ] && ok "risk-tier: api/auth 라우트 → T2c" || ng "risk-tier api auth"
[ "$(python3 "$JU/scripts/risk-tier.py" --json src/app/admin/costs/actions.tsx | J 'd["tier"]')" = T1 ] && ok "risk-tier: T2 규칙은 폴더 이름에 안 맞춤(costs/ → T1)" || ng "risk-tier T2 dir"
python3 "$JU/scripts/risk-tier.py" a.ts | tail -1 | grep -q "^임무 기록: .*mission.sh open" && ok "risk-tier: 임무 명령이 출력 마지막 줄" || ng "risk-tier last line"
python3 "$JU/scripts/risk-tier.py" --direct a.ts | tail -1 | grep -q " direct$" && ok "risk-tier --direct: 임무 명령에 direct(직접 호출 면제)" || ng "risk-tier direct"
RT="$T/rt"; mkdir -p "$RT/.harness"; printf '{"replace":["T2"],"T2":["**/orders/actions.ts"]}' > "$RT/.harness/risk-tiers.json"
[ "$(python3 "$JU/scripts/risk-tier.py" --repo "$RT" --json src/app/admin/schedule/actions.ts | J 'd["tier"]')" = T1 ] && ok "risk-tier replace: 프로젝트가 대체한 T2 밖 actions.ts → T1" || ng "risk-tier replace T1"
[ "$(python3 "$JU/scripts/risk-tier.py" --repo "$RT" --json src/app/admin/orders/actions.ts | J 'd["tier"]')" = T2 ] && ok "risk-tier replace: 프로젝트 T2 목록 → T2" || ng "risk-tier replace T2"
[ "$(python3 "$JU/scripts/risk-tier.py" --repo "$RT" --json src/lib/auth.ts | J 'd["tier"]')" = T2c ] && ok "risk-tier replace: 대체하지 않은 T2c 기본 규칙 유지" || ng "risk-tier replace T2c"
export JU_REQUIRE_LEAD=1

echo "== 16. b3os 비교 반영: 경량 M · 수집 마감 · 반환 분류 · 브리프 상한 · 백오프 · 훅 등록 =="
export JU_REQUIRE_LEAD=1
D16="$W/docs/harness/cost/lite"; mkdir -p "$D16/_workspace"
bash "$JU/scripts/mission.sh" clear >/dev/null
bash "$JU/scripts/mission.sh" open "$D16" L cost-team lite >/dev/null 2>&1 && ng "lite L 거부" || ok "lite 는 M 만(L 거부)"
bash "$JU/scripts/mission.sh" open "$D16" M cost-team lite >/dev/null
S16="s16-$$"; FINAL='"last_assistant_message":"## 종합 보고\\n- 배정: cost-team\\n- 등급: M\\n- 편성표: …\\n- 검증: 오라클"'
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop",%s}' "$S16" "$W" "$FINAL" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "경량(lite)" && ok "lite: 크루 0명이면 1회 차단" || ng "lite 차단: $R"
bash "$JU/scripts/mission.sh" reset >/dev/null
printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-analyst","model":"opus","prompt":"x"}}' "$S16" "$W" | H agent-budget.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop",%s}' "$S16" "$W" "$FINAL" | H gate-enforce.sh)
[ -z "$R" ] && ok "lite: 크루 소환 있으면 팀장 없이 통과" || ng "lite 통과: $R"
# 수집 마감: 시작만 하고 반환 안 한 팀원
export JU_REQUIRE_RETURN=1
bash "$JU/scripts/mission.sh" clear >/dev/null; sleep 1
bash "$JU/scripts/mission.sh" open "$D16" M cost-team direct >/dev/null
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"a16","agent_type":"cost-analyst"}' "$S16" "$W" | H mission-trace.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop",%s}' "$S16" "$W" "$FINAL" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "미반환 1명" && ok "수집 마감: 미반환 팀원 1회 차단" || ng "수집 마감: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop",%s}' "$S16" "$W" "$FINAL" | H gate-enforce.sh)
[ -z "$R" ] && ok "수집 마감: 2회째는 통과(무기한 대기 없음)" || ng "수집 마감 2회: $R"
export JU_REQUIRE_RETURN=0
# 반환 분류 + 토큰
TR="$T/sub.jsonl"
printf '%s\n' '{"message":{"id":"m1","usage":{"input_tokens":100,"cache_read_input_tokens":1000,"output_tokens":50}}}' '{"message":{"id":"m1","usage":{"input_tokens":100,"cache_read_input_tokens":1000,"output_tokens":50}}}' '{"message":{"id":"m2","usage":{"input_tokens":10,"output_tokens":5}}}' > "$TR"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"a16","agent_type":"cost-analyst","last_assistant_message":"확인했습니다. 진행하겠습니다.","agent_transcript_path":"%s"}' "$S16" "$W" "$TR" | H mission-trace.sh)
printf '%s' "$R" | grep -q "△" && ok "반환 분류: 형식 응답은 △(완료 아님)" || ng "ack 분류: $R"
tail -1 "$JU_TRACE_DIR"/*.jsonl | grep -q '"in": 110' && ok "토큰: 기록 합산(같은 응답 중복 제외)" || ng "토큰: $(tail -1 "$JU_TRACE_DIR"/*.jsonl)"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"a17","agent_type":"cost-analyst","last_assistant_message":"【입력 필요】 단가 기준일을 정해 주세요."}' "$S16" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "⏸" && ok "반환 분류: 입력 필요는 ⏸" || ng "input 분류: $R"
# 브리프 상한(그림자 → 강제)
BIG=$(python3 -c 'print("가"*7000)')
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-analyst","model":"opus","prompt":"%s"}}' "$S16" "$W" "$BIG" | H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && printf '%s' "$R" | grep -q "브리프 상한" && ok "브리프 상한: 그림자 모드는 허용+경고" || ng "brief shadow: ${R:0:200}"
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-analyst","model":"opus","prompt":"%s"}}' "$S16" "$W" "$BIG" | JU_BRIEF_MODE=enforce H agent-budget.sh)
[ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = deny ] && ok "브리프 상한: enforce 는 거부" || ng "brief enforce: ${R:0:200}"
# 알림 백오프: 임무 없음 · 같은 세션 5회 → 1·2·4번째만
bash "$JU/scripts/mission.sh" clear >/dev/null
n=0; for i in 1 2 3 4 5; do R=$(printf '{"session_id":"bo-%s","cwd":"%s","prompt":"이건 스무 글자가 넘는 작업 요청 문장입니다 정말로"}' "$$" "$W" | JU_INTAKE_BACKOFF=1 H chief-intake.sh); [ -n "$R" ] && n=$((n+1)); done
[ "$n" = 3 ] && ok "백오프: 5턴 중 3회만 주입(1·2·4)" || ng "백오프: $n회"
# 언어 훅: 매 턴은 한 줄
[ "$(printf '{"hook_event_name":"UserPromptSubmit"}' | bash "$JU/hooks/korean-lock.sh" | wc -c)" -lt 300 ] && ok "korean-lock: 매 턴 300바이트 미만" || ng "korean-lock 턴 크기"
[ "$(printf '{"hook_event_name":"SessionStart"}' | bash "$JU/hooks/korean-lock.sh" | wc -l)" = 2 ] && ok "korean-lock: 세션 시작은 전문 2줄" || ng "korean-lock 시작"
# 훅 등록: 두 번 실행해도 중복 없음
SP="$T/settings.json"
JU_SETTINGS_PATH="$SP" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null && JU_SETTINGS_PATH="$SP" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(grep -c 'agent-budget.sh' "$SP")" = 1 ] && JU_SETTINGS_PATH="$SP" python3 "$JU/scripts/harness-hooks-register.py" --check >/dev/null && ok "훅 등록: 12종 · 재실행 중복 없음" || ng "훅 등록"

# 재발 방지: 백그라운드 대기 턴은 통과(차단 횟수 안 씀) → 이후 최종 보고에서 차단 / 역할 형식 짧은 요약은 완료
export JU_REQUIRE_RETURN=1
bash "$JU/scripts/mission.sh" clear >/dev/null; sleep 1
bash "$JU/scripts/mission.sh" open "$D16" M cost-team direct >/dev/null
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"bg1","agent_type":"cost-lead"}' "$S16" "$W" | H mission-trace.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: cost-team\\n- 등급: M — 팀장을 백그라운드로 투입했습니다. 결과가 오면 통합해 보고합니다."}' "$S16" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "수집 마감: 백그라운드 대기 턴은 통과" || ng "대기 턴: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop",%s}' "$S16" "$W" "$FINAL" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "미반환 1명" && ok "수집 마감: 대기 턴 뒤 최종 보고는 차단(차단 횟수 보존)" || ng "대기 뒤 최종: $R"
export JU_REQUIRE_RETURN=0
for msg in "논문 12편 · 근거 위계 A3/B5/C4 — _workspace/01_academic.md 에 저장" "리포트를 _workspace/02_web.md 에 썼습니다. 출처 18건, 상충 2건." "심각도별 H2 M3 L5, 금액 영향 합계 1,240만 원"; do
  R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"x","agent_type":"cost-analyst","last_assistant_message":"%s"}' "$S16" "$W" "$msg" | H mission-trace.sh)
  printf '%s' "$R" | grep -q "✓" && ok "반환 분류: 짧은 정상 요약 완료 — ${msg:0:14}" || ng "M1 오분류: $msg → $R"
done
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"y","agent_type":"cost-analyst","last_assistant_message":"분석을 마쳤고 확인 필요 사항은 없습니다. 결과는 _workspace/03.md"}' "$S16" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "✓" && ok "반환 분류: '확인 필요 사항은 없습니다' 는 입력 요청 아님" || ng "L4: $R"
SP2="$T/settings2.json"; JU_SETTINGS_PATH="$SP2" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null; JU_SETTINGS_PATH="$SP2" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(ls "$T" | grep -c 'settings2.json.bak-')" = 0 ] && ok "훅 등록: 변경 없으면 백업·쓰기 생략" || ng "백업 누적: $(ls "$T" | grep settings2)"
# Codex 교차검증 반영: matcher 부족 보완 · 판정 단문은 완료
SP3="$T/settings3.json"; echo '{"hooks":{"PreToolUse":[{"matcher":"Task","hooks":[{"type":"command","command":"bash /x/hooks/agent-budget.sh"}]}]}}' > "$SP3"
JU_SETTINGS_PATH="$SP3" python3 "$JU/scripts/harness-hooks-register.py" --check >/dev/null && ng "matcher 부족 미검출" || ok "훅 등록: matcher 부족(Task만) 검출"
JU_SETTINGS_PATH="$SP3" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(python3 -c "import json;d=json.load(open('$SP3'));print(sorted(g['matcher'] for g in d['hooks']['PreToolUse'] if 'agent-budget' in json.dumps(g)))")" = "['Agent', 'Task']" ] && JU_SETTINGS_PATH="$SP3" python3 "$JU/scripts/harness-hooks-register.py" --check >/dev/null && ok "훅 등록: 빠진 대상(Agent)만 새 그룹으로 보완 · 기존 그룹 유지" || ng "matcher 보완: $(cat "$SP3" | head -c 300)"
# 기존 그룹의 다른 사용자 훅은 범위가 바뀌지 않는다
SP4="$T/settings4.json"; echo '{"hooks":{"PreToolUse":[{"matcher":"Task","hooks":[{"type":"command","command":"bash /x/hooks/agent-budget.sh"},{"type":"command","command":"bash /my/own.sh"}]}]}}' > "$SP4"
JU_SETTINGS_PATH="$SP4" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(python3 -c "import json;d=json.load(open('$SP4'));print([g['matcher'] for g in d['hooks']['PreToolUse'] if 'own.sh' in json.dumps(g)])")" = "['Task']" ] && ok "훅 등록: 같은 그룹 사용자 훅 범위 불변" || ng "그룹 격리"
# 실패하면 막기: db-guard 만 · 2.1.295 이상만 · 기존 PC 갱신 · 2.1.294 이하·--no-onfailure 는 뗌 · 버전 모르면 그대로
OF(){ python3 -c "import json,sys;d=json.load(open(sys.argv[1]));h=[x for ev in d['hooks'].values() for g in ev for x in g['hooks'] if 'onFailure' in x];print(len(h), all('db-guard.sh' in x['command'] for x in h))" "$1"; }
unset CLAUDE_CODE_REMOTE   # 클라우드에서 돌려도 맥 분기를 시험한다(클라우드 분기는 아래에서 따로)
SPO="$T/settings5o.json"; JU_CC_VERSION=2.1.294 JU_SETTINGS_PATH="$SPO" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(OF "$SPO")" = "0 True" ] && ok "실패하면 막기: 2.1.294 이하는 안 붙임" || ng "onFailure 구버전: $(OF "$SPO")"
JU_CC_VERSION=2.1.295 JU_SETTINGS_PATH="$SPO" python3 "$JU/scripts/harness-hooks-register.py" --check >/dev/null && ng "onFailure 갱신 필요 미검출" || ok "실패하면 막기: 기존 등록분 갱신 필요 검출(--check)"
JU_CC_VERSION=2.1.295 JU_SETTINGS_PATH="$SPO" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(OF "$SPO")" = "1 True" ] && ok "실패하면 막기: 기존 PC 의 db-guard 1건에만 붙임" || ng "onFailure 갱신: $(OF "$SPO")"
JU_CC_VERSION= JU_SETTINGS_PATH="$SPO" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(OF "$SPO")" = "1 True" ] && ok "실패하면 막기: 버전 모르면 그대로" || ng "onFailure 미확인 버전: $(OF "$SPO")"
JU_CC_VERSION=2.1.348 JU_SETTINGS_PATH="$SPO" python3 "$JU/scripts/harness-hooks-register.py" --no-onfailure >/dev/null
[ "$(OF "$SPO")" = "0 True" ] && ok "실패하면 막기: --no-onfailure 로 뗌" || ng "onFailure 떼기: $(OF "$SPO")"
# 훅 파일 확인: 명령 속 db-guard.sh 가 없으면 붙이지 않고, 이미 붙어 있으면 떼고 경고
SPM="$T/settings5m.json"; python3 -c "import json,sys,shlex;json.dump({'hooks':{'PreToolUse':[{'matcher':'Bash','hooks':[{'type':'command','command':'bash /없는/옛경로/hooks/db-guard.sh','timeout':10,'onFailure':'block'},{'type':'command','command':'bash '+shlex.quote(sys.argv[2]+'/hooks/db-guard.sh'),'timeout':10}]}]}},open(sys.argv[1],'w'),ensure_ascii=False)" "$SPM" "$JU"
W5=$(JU_CC_VERSION=2.1.348 JU_SETTINGS_PATH="$SPM" python3 "$JU/scripts/harness-hooks-register.py" 2>&1 >/dev/null)
[ "$(OF "$SPM")" = "1 True" ] && python3 -c "import json,sys;d=json.load(open(sys.argv[1]));h=[x for g in d['hooks']['PreToolUse'] for x in g['hooks'] if '옛경로' in x['command']];sys.exit(0 if h and 'onFailure' not in h[0] else 1)" "$SPM" && printf '%s' "$W5" | grep -q "훅 파일이 없어" && ok "실패하면 막기: 훅 파일 없는 옛 경로는 떼고 경고 · 있는 경로에만 붙임" || ng "훅 파일 확인: $(OF "$SPM") / $W5"
# 클라우드: --cloud 또는 CLAUDE_CODE_REMOTE=true 면 붙이지 않고, 붙어 있으면 뗀다 · JU_DBGUARD_ONFAIL=1 이면 붙임
SPC="$T/settings5c.json"; JU_CC_VERSION=2.1.348 JU_SETTINGS_PATH="$SPC" python3 "$JU/scripts/harness-hooks-register.py" --cloud >/dev/null
R1=$(OF "$SPC"); JU_CC_VERSION=2.1.348 JU_DBGUARD_ONFAIL=1 CLAUDE_CODE_REMOTE=true JU_SETTINGS_PATH="$SPC" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
R2=$(OF "$SPC"); JU_CC_VERSION=2.1.348 CLAUDE_CODE_REMOTE=true JU_SETTINGS_PATH="$SPC" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$R1 / $R2 / $(OF "$SPC")" = "0 True / 1 True / 0 True" ] && ok "실패하면 막기: 클라우드는 안 붙임·원격 표지면 뗌·JU_DBGUARD_ONFAIL=1 이면 붙임" || ng "클라우드 분기: $R1 / $R2 / $(OF "$SPC")"
# 공백 경로: 인용된 watch.sh 를 같은 훅으로 식별 → 재실행 중복 없음
JS="$T/하네스 경로"; mkdir -p "$JS/hooks"; SP5="$T/settings5.json"; [ ! -e "$SP5" ] || ng "인용 경로 시험: settings5.json 이 미리 채워짐(G1-19)"
JU_HARNESS_DIR="$JS" JU_SETTINGS_PATH="$SP5" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null 2>&1; JU_HARNESS_DIR="$JS" JU_SETTINGS_PATH="$SP5" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null 2>&1
[ "$(grep -c 'watch.sh' "$SP5")" = 2 ] && JU_HARNESS_DIR="$JS" JU_SETTINGS_PATH="$SP5" python3 "$JU/scripts/harness-hooks-register.py" --check >/dev/null 2>&1 && ok "훅 등록: 인용 경로도 같은 훅으로 식별(중복 없음)" || ng "인용 경로 중복: $(grep -c watch.sh "$SP5")"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"z","agent_type":"chief-verifier-detail","last_assistant_message":"판정: APPROVE"}' "$S16" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "✓" && ok "반환 분류: '판정: APPROVE' 단문은 완료" || ng "판정 단문: $R"
# '대기' 단어만 있는 최종 보고는 검사 · 대기 턴은 ack 가 섞여도 통과 · 착수 응답은 숫자·경로가 있어도 ack
export JU_REQUIRE_RETURN=1
bash "$JU/scripts/mission.sh" clear >/dev/null; sleep 1
bash "$JU/scripts/mission.sh" open "$D16" M cost-team direct >/dev/null
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"w1","agent_type":"cost-analyst"}' "$S16" "$W" | H mission-trace.sh >/dev/null
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"w2","agent_type":"cost-verifier"}' "$S16" "$W" | H mission-trace.sh >/dev/null
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"w2","agent_type":"cost-verifier","last_assistant_message":"확인했습니다. 1분 후 진행하겠습니다."}' "$S16" "$W" | H mission-trace.sh | grep -q "△" && ok "반환 분류: 숫자 있는 착수 응답은 △" || ng "착수 응답"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"- 배정: cost-team\\n- 등급: M — cost-analyst 결과가 오면 통합해 보고합니다."}' "$S16" "$W" | H gate-enforce.sh)
[ -z "$R" ] && ok "수집 마감: 대기 턴은 ack 섞여도 통과(횟수 소비 없음)" || ng "대기+ack: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"## 종합 보고\\n- 배정: cost-team\\n- 등급: M\\n- 결과: 대기 시간 개선 완료\\n- 검증: 오라클"}' "$S16" "$W" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "미반환 1명" && printf '%s' "$R" | grep -q "실질 산출 없음 1명" && ok "수집 마감: '대기' 단어만 있는 최종 보고는 검사" || ng "대기 단어: $R"
export JU_REQUIRE_RETURN=0
# 대안별 앵커 matcher · bash -c 로 감싼 기존 훅 · 결과 뒤 착수 표현
SP6="$T/settings6.json"; echo '{"hooks":{"PreToolUse":[{"matcher":"^Task$|^Bash$","hooks":[{"type":"command","command":"bash /x/hooks/agent-budget.sh"}]},{"matcher":"*","hooks":[{"type":"command","command":"bash -c \"bash /x/hooks/watch.sh pre\""}]}]}}' > "$SP6"
JU_SETTINGS_PATH="$SP6" python3 "$JU/scripts/harness-hooks-register.py" --check 2>/dev/null | grep -q "agent-budget.sh(matcher 부족: Agent)" && ok "훅 등록: '^Task\$|^Bash\$' 에서 Agent 부족 검출" || ng "앵커 대안: $(JU_SETTINGS_PATH="$SP6" python3 "$JU/scripts/harness-hooks-register.py" --check)"
JU_SETTINGS_PATH="$SP6" python3 "$JU/scripts/harness-hooks-register.py" >/dev/null
[ "$(grep -c 'watch.sh' "$SP6")" = 2 ] && ok "훅 등록: bash -c 로 감싼 기존 watch.sh pre 를 식별(중복 없음)" || ng "bash -c 식별: $(grep -c watch.sh "$SP6")"
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"q","agent_type":"cost-verifier","last_assistant_message":"검증 결과: PASS, 테스트 12개 통과. 다음 요청을 기다리겠습니다."}' "$S16" "$W" | H mission-trace.sh)
printf '%s' "$R" | grep -q "✓" && ok "반환 분류: 결과 뒤 착수 표현이 있어도 완료" || ng "결과+착수: $R"
# 괄호 앵커 matcher · printf 문자열은 훅 아님 · 예정 문장은 PASS 낱말이 있어도 ack
SP7="$T/settings7.json"; echo '{"hooks":{"PreToolUse":[{"matcher":"^(Task|Bash)$","hooks":[{"type":"command","command":"bash /x/hooks/agent-budget.sh"}]},{"matcher":"*","hooks":[{"type":"command","command":"printf \"%s\" \"bash /x/hooks/watch.sh pre\""}]}]}}' > "$SP7"
C7=$(JU_SETTINGS_PATH="$SP7" python3 "$JU/scripts/harness-hooks-register.py" --check)
printf '%s' "$C7" | grep -q "agent-budget.sh(matcher 부족: Agent)" && printf '%s' "$C7" | grep -q "PreToolUse:watch.sh pre" && ok "훅 등록: '^(Task|Bash)\$' Agent 부족 검출 · printf 문자열은 훅으로 안 봄" || ng "4차 등록: $C7"
for msg in "테스트 12개가 통과하는지 확인하겠습니다." "테스트를 실행하여 PASS 여부를 확인하겠습니다."; do
  R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"f","agent_type":"cost-verifier","last_assistant_message":"%s"}' "$S16" "$W" "$msg" | H mission-trace.sh)
  printf '%s' "$R" | grep -q "△" && ok "반환 분류: 예정 문장은 △ — ${msg:0:14}" || ng "예정 문장: $msg → $R"
done
# 원리 기반 판정 사례표(반환 분류 9 · 훅 식별 10)
python3 -B - "$JU" <<'PY2' && ok "사례표: 반환 분류 11건·훅 식별 12건 일치" || ng "사례표 불일치"
import sys, importlib.util
ju=sys.argv[1]; sys.path.insert(0, ju+"/libs"); import ju_enforce as j
C={"테스트 12개를 실행해 모두 통과했으며, 다음 요청을 기다리겠습니다.":"done","_workspace/01.md에 작성하겠습니다. 테스트 12개를 실행하겠습니다.":"ack",
"테스트 12개가 통과하는지 확인하겠습니다.":"ack","테스트를 실행하여 PASS 여부를 확인하겠습니다.":"ack","검증 결과: PASS, 테스트 12개 통과. 다음 요청을 기다리겠습니다.":"done",
"확인했습니다. 1분 후 진행하겠습니다.":"ack","판정: APPROVE":"done","논문 12편 · 근거 위계 A3/B5/C4 — _workspace/01_academic.md 에 저장":"done","확인했습니다. 진행하겠습니다.":"ack","테스트 12개를 실행해 PASS 또는 FAIL로 보고하겠습니다.":"ack","테스트 12개가 통과한 것을 확인했습니다. 다음 요청을 기다리겠습니다.":"done"}
spec=importlib.util.spec_from_file_location("r", ju+"/scripts/harness-hooks-register.py"); r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
M={('printf "%s" "bash /x/hooks/agent-budget.sh"',"agent-budget.sh"):False,('bash -lc "bash /x/hooks/watch.sh pre"',"watch.sh pre"):True,('bash -c "bash /x/hooks/watch.sh pre"',"watch.sh pre"):True,
("bash '/a b/hooks/watch.sh' pre","watch.sh pre"):True,("python3 /x/hooks/korean-guard.py","korean-guard.py"):True,("echo /x/hooks/agent-budget.sh","agent-budget.sh"):False,
('grep -qs korean-lock.sh "$HOME/.claude/settings.json" || bash x',"korean-lock.sh"):False,("bash -x /x/hooks/gate-enforce.sh","gate-enforce.sh"):True,("/x/hooks/watch.sh pre","watch.sh pre"):True,("bash /x/hooks/watch.sh post","watch.sh pre"):False,("timeout 5s /x/hooks/watch.sh pre","watch.sh pre"):True,("env A=b /x/hooks/watch.sh pre","watch.sh pre"):True}
bad=[t for t,e in C.items() if j.classify_return(t)!=e]+[k for k,v in M.items() if r.matches(*k)!=v]
print(bad) if bad else None; sys.exit(1 if bad else 0)
PY2
# 지표 자동 집계: 위 트레이스로 반환 분류·토큰·경량 임무가 잡히는지
MJ=$(python3 "$JU/scripts/harness-metrics.py" --json)
[ "$(printf '%s' "$MJ" | J 'd["returns"].get("ack",0)>=1 and d["tokens"]["total"]>=1165 and d["missions"]["lite"]>=1')" = True ] && ok "지표: 반환 분류·토큰·경량 임무 집계" || ng "지표: ${MJ:0:300}"
python3 "$JU/scripts/harness-metrics.py" | grep -q "^| 경량 M 비율" && ok "지표: markdown 표 출력" || ng "지표 md"

echo "== 17. 클라우드 중첩 소환 깊이 자가 복구: 스냅숏 settings 에 env 없음 → 배너 훅이 매 세션 다시 건다 =="
_CH="${CODEX_HOME-}"; unset CODEX_HOME   # 아래 CODEX_HOME 기본값 시험은 프로세스 값 없이 — 절 끝에서 되돌림
CS="$T/cs/.claude/settings.json"; mkdir -p "$(dirname "$CS")"; echo '{"hooks":{}}' > "$CS"
[ "$(JU_CLAUDE_SETTINGS="$CS" python3 "$JU/scripts/cloud-spawn-depth.py")" = changed ] && [ "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["env"]["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"])' "$CS")" = 3 ] && [ -f "$CS.bak-spawn" ] && ok "깊이 env 3 기록 + 백업" || ng "깊이 env 기록"
[ "$(JU_CLAUDE_SETTINGS="$CS" python3 "$JU/scripts/cloud-spawn-depth.py")" = ok ] && ok "두 번째는 그대로(ok)" || ng "멱등"
JU_CLAUDE_SETTINGS="$CS" CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1 python3 "$JU/scripts/cloud-spawn-depth.py" --check | grep -q "^ok settings=3 process=1" && ok "--check: 설정이 프로세스 값(1)보다 우선" || ng "--check"
JU_CLAUDE_SETTINGS="$CS" JU_SPAWN_DEPTH=1 python3 "$JU/scripts/cloud-spawn-depth.py" >/dev/null; ! grep -q SPAWN_DEPTH "$CS" && ok "JU_SPAWN_DEPTH=1 → 키 제거(끄기)" || ng "끄기"
grep -q '"CODEX_HOME": "'"$HOME"'/.codex-ju"' "$CS" && ok "CODEX_HOME 없으면 ~/.codex-ju 기록" || ng "CODEX_HOME 기록: $(cat "$CS")"
echo '{"env":{"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"3","CODEX_HOME":"/x"}}' > "$CS"; [ "$(JU_CLAUDE_SETTINGS="$CS" python3 "$JU/scripts/cloud-spawn-depth.py")" = ok ] && grep -q '"CODEX_HOME":"/x"' "$CS" && ok "CODEX_HOME 이미 있으면 그대로" || ng "CODEX_HOME 덮어씀: $(cat "$CS")"
echo '{"env":{"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"3"}}' > "$CS"; JU_CODEX_HOME_ENV=0 JU_CLAUDE_SETTINGS="$CS" python3 "$JU/scripts/cloud-spawn-depth.py" >/dev/null; ! grep -q CODEX_HOME "$CS" && ok "JU_CODEX_HOME_ENV=0 → CODEX_HOME 안 씀" || ng "CODEX_HOME 끄기"
echo '{"env":{"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"3"}}' > "$CS"; CODEX_HOME=/u JU_CLAUDE_SETTINGS="$CS" python3 "$JU/scripts/cloud-spawn-depth.py" >/dev/null; ! grep -q CODEX_HOME "$CS" && ok "프로세스에 CODEX_HOME 있으면 설정에 안 씀(Codex M)" || ng "프로세스 CODEX_HOME 무시"
[ -n "$_CH" ] && export CODEX_HOME="$_CH"
B="$T/cs2"; mkdir -p "$B/.claude"; printf '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"bash %s/hooks/session-brief.sh"}]}]}}' "$JU" > "$B/.claude/settings.json"
O=$(echo '{"source":"startup"}' | HOME="$B" CLAUDE_CODE_REMOTE=true JU_AUTO_PULL=0 bash "$JU/hooks/harness-banner.sh")
grep -q '"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "3"' "$B/.claude/settings.json" && printf '%s' "$O" | grep -q "중첩 소환 깊이" && ok "배너 훅(클라우드): env 기록 + 안내" || ng "배너 훅 클라우드: $O"
echo '{"hooks":{}}' > "$B/.claude/settings.json"; echo '{}' | env -u CLAUDE_CODE_REMOTE HOME="$B" JU_AUTO_PULL=0 bash "$JU/hooks/harness-banner.sh" >/dev/null
! grep -q SPAWN_DEPTH "$B/.claude/settings.json" && ok "배너 훅(맥·로컬): 건드리지 않음" || ng "배너 훅 로컬이 env 기록"
python3 - "$JU" <<'PY3' && ok "반환 판정: 소환 대행 요청·미수거 크루 → input(⏸)" || ng "대행 요청 판정"
import sys; sys.path.insert(0, sys.argv[1] + "/libs"); import ju_enforce as j
sys.exit(0 if j.classify_return("⏸ 크루 소환 대행 요청: webdev-backend(sonnet) — _workspace/brief-backend.md") == "input"
         and j.classify_return("통합 일부 완료. 미수거 크루: webdev-frontend · a12 · _workspace/crew-frontend.md") == "input" else 1)
PY3

echo "== 18. 동시 임무·close 인자 순서 =="
M_="$JU/scripts/mission.sh"; export JU_LEDGER_DISABLED=1
bash "$M_" clear all >/dev/null 2>&1
bash "$M_" open "$W/docs/harness/ops/c1" M ops-team >/dev/null; sleep 1
R=$(bash "$M_" open "$W/docs/harness/cost/c2" M cost-team)
printf '%s' "$R" | grep -q "동시 임무 2개" && ok "두 번째 open → 앞 임무 보류(덮어쓰기 아님)" || ng "동시 open: $R"
[ "$(bash "$M_" list | wc -l)" = 2 ] && ok "list: 활성 1 + 보류 1" || ng "list: $(bash "$M_" list)"
bash "$M_" close "$W/docs/harness/ops/c1" APPROVE >/dev/null && bash "$M_" list | grep -q "cost-team" && [ "$(bash "$M_" list | wc -l)" = 1 ] && ok "close <D> <판정>(순서 뒤집기) → 보류 임무만 닫힘" || ng "close D 먼저"
bash "$M_" close c2 NA >/dev/null 2>&1; bash "$M_" open "$W/docs/harness/ops/c3" M ops-team >/dev/null; sleep 1; bash "$M_" open "$W/docs/harness/ops/c4" M ops-team >/dev/null
R=$(bash "$M_" close APPROVE "끝"); printf '%s' "$R" | grep -q "보류 임무를 활성으로" && bash "$M_" status | grep -q "c3" && ok "활성 close → 보류 승격" || ng "승격: $R"
bash "$M_" close foo bar >/dev/null 2>&1; [ $? = 2 ] && ok "판정 없는 close → 사용법 안내·rc 2" || ng "판정 없음 rc"
R=$(bash "$M_" close APPROVE c4 2>&1); bash "$M_" status | grep -q '"note": "c4"' && ok "close <판정> <사유>: 사유가 임무 이름과 같아도 사유로 남김" || ng "close 사유 오인: $R"
bash "$M_" clear all >/dev/null 2>&1
for x in a b c; do bash "$M_" open "$W/docs/harness/ops/s$x" M ops-team >/dev/null; done
[ "$(bash "$M_" list | wc -l)" = 3 ] && ok "같은 초에 연 임무 3개 모두 남음(ID 충돌 없음, Codex 회차2 H2)" || ng "same-second: $(bash "$M_" list)"
bash "$M_" switch sa >/dev/null && [ "$(bash "$M_" list | wc -l)" = 3 ] && ok "switch 뒤에도 3개 유지" || ng "switch 유실: $(bash "$M_" list)"
bash "$M_" clear all >/dev/null 2>&1; [ "$(bash "$M_" list | grep -c ID)" = 0 ] && ok "clear all 뒤 보류 임무가 되살아나지 않음" || ng "clear all: $(bash "$M_" list)"
unset JU_LEDGER_DISABLED
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"or1","agent_type":"cost-analyst"}' "$SID" "$W" | H mission-trace.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","source":"resume"}' "$SID" "$W" | python3 "$JU/libs/ju_enforce.py" banner)
! printf '%s' "$R" | grep -q "끊긴 백그라운드" && ok "방금 시작한 팀원(활동 20분 안)은 끊긴 것으로 안 봄" || ng "orphan fresh: $R"
R=$(printf '{"session_id":"other-sess","cwd":"%s","source":"resume"}' "$W" | JU_ORPHAN_STALE_MIN=0 python3 "$JU/libs/ju_enforce.py" banner)
! printf '%s' "$R" | grep -q "끊긴 백그라운드" && ok "재개 배너: 다른 세션 팀원은 제외" || ng "orphan other session: $R"
R=$(printf '{"session_id":"new-sess","cwd":"%s","source":"startup"}' "$W" | JU_ORPHAN_STALE_MIN=0 python3 "$JU/libs/ju_enforce.py" banner)
! printf '%s' "$R" | grep -q "끊긴 백그라운드" && printf '%s' "$R" | grep -q "참고 — 다른 세션" && ok "새 세션 배너: 다른 세션 팀원은 '참고'로만, 재소환 지시 없음(Codex 회차2 재검증 M7)" || ng "orphan startup other: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","source":"resume"}' "$SID" "$W" | JU_ORPHAN_STALE_MIN=0 python3 "$JU/libs/ju_enforce.py" banner)
printf '%s' "$R" | grep -q "끊긴 백그라운드 의심" && printf '%s' "$R" | grep -q "cost-analyst" && ok "재개 배너: 종료 기록 없는 팀원 안내" || ng "orphan banner: $R"
R=$(printf '{"session_id":"%s","cwd":"%s","source":"compact"}' "$SID" "$W" | JU_ORPHAN_STALE_MIN=0 python3 "$JU/libs/ju_enforce.py" banner)
! printf '%s' "$R" | grep -q "끊긴 백그라운드" && ok "압축 배너에는 안내 안 함" || ng "orphan compact: $R"
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStop","agent_id":"or1","agent_type":"cost-analyst"}' "$SID" "$W" | H mission-trace.sh >/dev/null

python3 - "$JU" <<'PYKG' && ok "언어 훅: 원문 표지 아래 인용·원문 열·식별자는 통과, 직접 쓴 영어(인용 블록·결과 칸 포함)는 위반" || ng "언어 훅 인용 판정"
import sys, importlib.util as u
sp = u.spec_from_file_location("kg", sys.argv[1] + "/hooks/korean-guard.py"); m = u.module_from_spec(sp); sp.loader.exec_module(m)
t = "Let me check the hook configuration before proceeding further.\n오류 원문:\n> Error: Cannot find module foo while resolving the tree\n| 항목 | 원문 |\n|---|---|\n| 차단 | Subagents should return findings as text, not write report files |\n/opt/claude-code/bin/claude/very/long/path/without/spaces\n"
r = m.english_lines(t)
bad = "> The implementation is complete and all tests have passed.\n\n| 항목 | 결과 |\n|---|---|\n| 결과 | The implementation is complete and all tests have passed. |\n"
one = "| The implementation is complete and all tests have passed. |\n"
sys.exit(0 if len(r) == 1 and r[0].startswith("Let me") and len(m.english_lines(bad)) == 2 and len(m.english_lines(one)) == 1 else 1)
PYKG

echo "== 19. 팀장 병렬 기본값 안내 =="
bash "$JU/scripts/mission.sh" clear all >/dev/null 2>&1; bash "$JU/scripts/mission.sh" open "$W/docs/harness/webdev/par" L webdev-pipeline >/dev/null
SIDP="par-$$"
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"pl1","agent_type":"webdev-lead"}' "$SIDP" "$W" | H mission-trace.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"cost-lead","model":"opus","prompt":"x"}}' "$SIDP" "$W" | H agent-budget.sh)
printf '%s' "$R" | grep -q "팀장 병렬" && [ "$(printf '%s' "$R" | J 'd["hookSpecificOutput"]["permissionDecision"]')" = allow ] && ok "활동 중 팀장 있으면 병렬 기본값 안내(허용)" || ng "lead parallel: $R"
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"pl2","agent_type":"cost-lead"}' "$SIDP" "$W" | H mission-trace.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"design-lead","model":"opus","prompt":"x"}}' "$SIDP" "$W" | H agent-budget.sh)
printf '%s' "$R" | grep -q "3명째" && ok "팀장 2명 활동 중 → 3명째 경고" || ng "lead 3rd: $R"
bash "$JU/scripts/mission.sh" clear all >/dev/null 2>&1

echo; echo "결과: PASS $pass · FAIL $fail"; rm -rf "$T"; [ $fail -eq 0 ]
