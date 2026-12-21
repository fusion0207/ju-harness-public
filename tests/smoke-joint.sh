#!/usr/bin/env bash
# smoke-joint.sh — 합동 검토(가등급→의견서→합의→확정 등급)·차단 판정·임무 원장(팀별 토큰·커밋·줄 수·합동 검토 비용) 계약 확인.
#   bash tests/smoke-joint.sh [ju-harness-public 루트]
set -u
KIT="$(cd "$(dirname "$0")/.." && pwd)"
JU="$(cd "${1:-$KIT}" && pwd)"
export JU_HARNESS_DIR="$JU"
export JU_GATE_REQUIRE_ORACLE=0 JU_GATE_REQUIRE_LOOPSTATE=0 JU_REQUIRE_RETURN=0 JU_INTAKE_BACKOFF=0 JU_PROGRESS_MSG=0
unset CLAUDE_CODE_SESSION_ID JU_SESSION_ID JU_LEDGER JU_TRANSCRIPT_DIR JU_CODEX_USAGE
T="$(mktemp -d)"; export JU_STATE_DIR="$T/state" JU_TRACE_DIR="$T/trace"
export HOME="$T/home"; mkdir -p "$HOME/.claude/agents" "$HOME/.claude/skills/chief"
for a in research-lead:opus strategy-lead:opus cost-lead:opus strategy-analyst:sonnet research-analyst:sonnet chief-strategist:fable chief-verifier-detail:fable chief-verifier-final:fable; do
  printf -- '---\nname: %s\nmodel: %s\n---\n' "${a%%:*}" "${a##*:}" > "$HOME/.claude/agents/${a%%:*}.md"
done
W="$T/work"; D="$W/docs/harness/chief/jr"; mkdir -p "$D/_workspace"
pass=0; fail=0
ok(){ echo "  [OK] $1"; pass=$((pass+1)); }
ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
H(){ bash "$JU/hooks/$1"; }
MS(){ bash "$JU/scripts/mission.sh" "$@"; }
J(){ python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$1"; }
MJ(){ python3 -c 'import json,sys,glob; d=json.load(open(glob.glob(sys.argv[2]+"/*/mission.json")[0])); print(eval(sys.argv[1]))' "$1" "$JU_STATE_DIR"; }
FINAL='- 배정: research → strategy\n- 등급: L\n- 편성표: …\n- 검증: …'
STOP(){ printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"%s"}' "$1" "$W" "$FINAL" | H gate-enforce.sh; }
SPAWN(){ printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"%s","model":"opus","prompt":"%s"}}' "$1" "$W" "$2" "$3" | H agent-budget.sh; }
cd "$W"

echo "== 1. 여는 조건: L+두 팀 → 차단 대상 · L 한 팀 → 차단 대상(11-03) · M 한 팀 → 해당 없음 · direct → 면제 =="
O=$(MS open "$D" L research,strategy)
printf '%s' "$O" | grep -q "합동 검토\] 여는 조건 충족" && printf '%s' "$O" | grep -q "1회 막힌다" && ok "L+두 팀: 안내 + 차단 예고" || ng "L+두 팀: $O"
[ "$(MJ 'd["jr_required"], d["jr_due"], d["teams"], d["grade_provisional"]')" = "(True, True, ['research', 'strategy'], 'L')" ] && ok "임무 파일: jr_required·teams·가등급" || ng "임무 파일: $(MJ 'd')"
MS clear >/dev/null; O=$(MS open "$D" L research-team)
[ "$(MJ 'd["jr_required"], d["jr_due"]')" = "(True, True)" ] && printf '%s' "$O" | grep -q "1회 막힌다" && ok "L 한 팀: 차단 대상" || ng "L 한 팀: $O"
MS clear >/dev/null; O=$(MS open "$D" M ops)
[ "$(MJ 'd["jr_due"]')" = False ] && ! printf '%s' "$O" | grep -q "합동 검토" && ok "M 한 팀: 지금 흐름 그대로" || ng "M 한 팀: $O"
MS clear >/dev/null; MS open "$D" M cost,ops >/dev/null
[ "$(MJ 'd["jr_due"], d["jr_required"]')" = "(True, False)" ] && ok "M 두 팀: 조건 충족(두 영역)·차단 없음" || ng "M 두 팀"
MS clear >/dev/null; MS open "$D" M ops jr >/dev/null
[ "$(MJ 'd["jr_required"]')" = True ] && ok "jr 선언(방향 갈림·되돌리기 어려움): 차단 대상" || ng "jr 선언"
MS clear >/dev/null; MS open "$D" XL research,strategy direct >/dev/null
[ "$(MJ 'd["jr_required"], d["jr_due"]')" = "(False, False)" ] && ok "직접 호출(direct): 면제" || ng "direct"

echo "== 2. 의견서 표지 → 트레이스 jr · 팀장 소환으로 세지 않음 =="
MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null
S1="jr1-$$"
SPAWN "$S1" research-lead "[합동 검토 의견서] 모든 출력은 한국어. 목표…" >/dev/null
SPAWN "$S1" strategy-lead "[합동 검토 의견서] 모든 출력은 한국어. 목표…" >/dev/null
[ "$(grep -c '"jr": true' "$JU_TRACE_DIR"/*.jsonl)" = 2 ] && ok "의견서 소환 2건 jr 표시" || ng "jr 표시: $(grep -c '"jr": true' "$JU_TRACE_DIR"/*.jsonl)"
R=$(STOP "$S1"); printf '%s' "$R" | grep -q "lead-enforce" && ok "의견서만 받고 끝내면 팀장 미소환으로 막힘" || ng "의견서=팀장 오인: $R"

echo "== 3. 합의 기록 없이 최종 보고 → 1회 차단 → 다음은 허용(기록) =="
MS reset >/dev/null
SPAWN "$S1" research-lead "모든 출력은 한국어. 주관 레인" >/dev/null; SPAWN "$S1" strategy-lead "모든 출력은 한국어. 협업 레인" >/dev/null
R=$(STOP "$S1"); printf '%s' "$R" | grep -q "\[합동 검토\]" && [ "$(printf '%s' "$R" | J 'd["decision"]')" = block ] && ok "jr 차단(1회)" || ng "jr 차단: $R"
R=$(STOP "$S1"); ! printf '%s' "$R" | grep -q "\[합동 검토\]" && grep -q jr_bypass_after_block "$JU_TRACE_DIR"/*.jsonl && ok "2회째 허용 + jr_bypass_after_block" || ng "jr 우회: $R"
MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null
SPAWN "$S1" research-lead "x" >/dev/null; SPAWN "$S1" strategy-lead "x" >/dev/null
R2=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"%s"}' "$S1" "$W" "$FINAL" | JU_REQUIRE_JR=0 H gate-enforce.sh | grep -c "합동 검토")
[ "$R2" = 0 ] && ok "JU_REQUIRE_JR=0 끄기" || ng "끄기: $R2"

echo "== 4. mission.sh jr: 합의안 파일 필수 · 하향 거부 · 상향 반영 · 계약 파일 안내 · skip·change =="
MS clear >/dev/null; MS open "$D" M research,strategy >/dev/null
MS jr L research strategy >/dev/null 2>&1; [ $? -eq 2 ] && ok "합의안 없음 → 거부" || ng "합의안 없음 통과"
printf '# 합의안\n- 확정 등급: L\n- 주관 팀: research\n' > "$D/_workspace/00_joint_review.md"
MS jr S research >/dev/null 2>&1; [ $? -eq 2 ] && ok "확정 등급 하향(M→S) 거부" || ng "하향 허용됨"
O=$(MS jr L research strategy)
[ "$(MJ 'd["grade"], d["gate"], d["jr"]["lead"], d["jr"]["collab"], d["jr"]["contract"]')" = "('L', 'required', 'research', ['strategy'], False)" ] && printf '%s' "$O" | grep -q "00_contract.md" && ok "상향 M→L·게이트 required·주관/협업·계약 파일 안내" || ng "jr 기록: $O / $(MJ 'd')"
MS jr change >/dev/null 2>&1; [ $? -eq 2 ] && ok "change 사유 필수" || ng "change 사유 없이 통과"
MS jr change "범위에 앱 저장소 추가 — 웹 UA 형식 짝" >/dev/null && [ "$(MJ 'len(d["jr"]["changes"])')" = 1 ] && ok "합의 뒤 방향 변경 기록" || ng "change"
A0=$(MJ 'd["jr"]["at"]'); MS jr XL research strategy >/dev/null; [ "$(MJ 'len(d["jr"]["changes"]), d["jr"]["at"]')" = "(1, '$A0')" ] && ok "합의 재기록(L→XL)에도 변경 이력·첫 합의 시각 유지" || ng "합의 재기록: $(MJ 'd["jr"]')"
MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null
MS jr skip >/dev/null 2>&1; [ $? -eq 2 ] && ok "skip 사유 필수" || ng "skip 사유 없이 통과"
MS jr skip "앞 임무 합의안 재사용: docs/harness/chief/x/_workspace/00_joint_review.md" >/dev/null
SPAWN "$S1" research-lead "x" >/dev/null; SPAWN "$S1" strategy-lead "x" >/dev/null
R=$(STOP "$S1"); ! printf '%s' "$R" | grep -q "\[합동 검토\]" && ok "skip 기록이면 차단 없음" || ng "skip 후 차단: $R"
printf '# 계약\n' > "$D/_workspace/00_contract.md"
MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null
UT_P="$(python3 "$JU/libs/ju_persona.py" get user_title)"   # 호칭은 설정값
O=$(MS jr XL research strategy); printf '%s' "$O" | grep -q "${UT_P}께 올려 승인" && ! printf '%s' "$O" | grep -q "계약 파일" && ok "XL 승인 안내 · 계약 파일 있으면 안내 없음" || ng "XL: $O"

echo "== 4b. 정밀 검증 반영: 합의 뒤 팀장 확인 · 팀 칸 경고 · lite 해제 · 거부 소환 제외 · 합의안 경로 =="
S4="jr4-$$"; JW="$D/_workspace/00_joint_review.md"
MS clear >/dev/null; MS open "$D" L research,strategy,cost >/dev/null; MS jr L research strategy >/dev/null
[ "$(MJ 'd["teams"]')" = "['research', 'strategy']" ] && ok "jr 가 teams 를 [주관]+협업 으로 갱신" || ng "teams 갱신: $(MJ 'd["teams"]')"
SPAWN "$S4" research-lead "x" >/dev/null; SPAWN "$S4" strategy-lead "x" >/dev/null
R=$(STOP "$S4"); ! printf '%s' "$R" | grep -q "lead-enforce" && ok "open a,b,c → jr a b → a·b 팀장만으로 통과(c 팀장 요구 안 함)" || ng "좁혀진 팀: $R"
S4b="jr4b-$$"; MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null; MS jr L research strategy >/dev/null
SPAWN "$S4b" research-lead "x" >/dev/null; SPAWN "$S4b" strategy-analyst "x" >/dev/null
R=$(STOP "$S4b"); ! printf '%s' "$R" | grep -q "lead-enforce" && ok "협업 팀은 그 팀 크루 하나로 충족(a-lead + b 크루)" || ng "협업 크루: $R"
S4c="jr4c-$$"; MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null; MS jr L research strategy >/dev/null
SPAWN "$S4c" strategy-lead "x" >/dev/null
R=$(STOP "$S4c"); printf '%s' "$R" | grep -q "research-lead(주관)" && ok "주관 팀장 없으면 막힘" || ng "주관 필수: $R"
MS clear >/dev/null; O=$(MS open "$D" L repo=/tmp research)
printf '%s' "$O" | grep -q "팀 칸이 비었다" && ok "팀 칸이 플래그 뒤에 오면 경고" || ng "팀 칸 경고: $O"
MS clear >/dev/null; MS open "$D" M research lite >/dev/null; MS jr L research >/dev/null
[ "$(MJ 'd["lite"], d["grade"]')" = "(False, 'L')" ] && ok "lite M → jr L 이면 lite 해제" || ng "lite 해제: $(MJ 'd')"
MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null
printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"fork","prompt":"[합동 검토 의견서] 모든 출력은 한국어."}}' "$S4" "$W" | H agent-budget.sh >/dev/null
SPAWN "$S4" research-lead "[합동 검토 의견서] 모든 출력은 한국어." >/dev/null
MS jr L research strategy >/dev/null; [ "$(MJ 'd["jr"]["opinions_traced"]')" = 1 ] && ok "거부된 의견서 소환은 opinions_traced 에서 제외" || ng "deny 제외: $(MJ 'd["jr"]["opinions_traced"]')"
MS clear all >/dev/null; MS open "$D" L research,strategy >/dev/null
SPAWN "$S4" research-lead "[합동 검토 의견서] 모든 출력은 한국어." >/dev/null
MS open "$W/docs/harness/chief/jr2" L cost >/dev/null; SPAWN "$S4" cost-lead "[합동 검토 의견서] 모든 출력은 한국어." >/dev/null
MS switch "$D" >/dev/null; MS jr L research strategy >/dev/null; [ "$(MJ 'd["jr"]["opinions_traced"]')" = 1 ] && ok "의견서 집계는 임무 ID 기준 — 보류·전환한 다른 임무 것 제외" || ng "임무 필터: $(MJ 'd["jr"]["opinions_traced"]')"
MS clear all >/dev/null
mv "$JW" "$JW.bak"; mkdir -p "$D/sub/_workspace"; cp "$JW.bak" "$D/sub/_workspace/00_joint_review.md"
MS clear >/dev/null; MS open "$D" L research,strategy >/dev/null
MS jr L research strategy >/dev/null 2>&1; [ $? -eq 2 ] && ok "다른 폴더(하위 임무)의 옛 합의안으로는 통과 안 함" || ng "하위 폴더 합의안 통과"
RD="$T/rootrepo"; mkdir -p "$RD/docs/harness/chief/x/_workspace"; git -C "$RD" init -q; cp "$JW.bak" "$RD/docs/harness/chief/x/_workspace/00_joint_review.md"
MS clear >/dev/null; MS open "$RD" L research,strategy >/dev/null
MS jr L research strategy >/dev/null 2>&1; [ $? -eq 2 ] && ok "D=저장소 루트는 file= 없으면 거부" || ng "루트 D 통과"
MS jr L research strategy "file=$RD/docs/harness/chief/x/_workspace/00_joint_review.md" >/dev/null && ok "D=저장소 루트 + file= 지정 → 기록" || ng "file= 지정 실패"
mv "$JW.bak" "$JW"; rm -rf "$D/sub"
python3 - "$JU" <<'PY2' && ok "지표: 합동 검토 차단·우회 집계" || ng "지표 jr 집계"
import sys, subprocess, json
m = json.loads(subprocess.run(["python3", sys.argv[1] + "/scripts/harness-metrics.py", "--json"], capture_output=True, text=True).stdout)
md = subprocess.run(["python3", sys.argv[1] + "/scripts/harness-metrics.py"], capture_output=True, text=True).stdout
sys.exit(0 if m["blocks"]["jr_block"] >= 1 and m["blocks"]["jr_bypass_after_block"] >= 1 and "합동 검토" in md else 1)
PY2

echo "== 5. 원장: 세션 기록에서 팀별 토큰 · 의견서 비용 · 대상 저장소 커밋·줄 수 · 방향 변경 =="
REPO="$T/repo"; mkdir -p "$REPO"; git -C "$REPO" init -q; git -C "$REPO" config user.email t@t; git -C "$REPO" config user.name t
printf 'a\n' > "$REPO/a.txt"; git -C "$REPO" add -A; git -C "$REPO" commit -qm 시작
SID="sess-$$"; export CLAUDE_CODE_SESSION_ID="$SID"
MS clear >/dev/null; O=$(MS open "$D" L research,strategy "repo=$REPO")
printf '%s' "$O" | grep -q "원장 저장소: $REPO@" && ok "open repo= 지정 → HEAD 기록" || ng "repo=: $O"
printf 'b\nc\nd\n' >> "$REPO/a.txt"; git -C "$REPO" commit -qam 하나; printf 'x\n' > "$REPO/b.txt"; git -C "$REPO" add -A; git -C "$REPO" commit -qm 둘
P="$HOME/.claude/projects/-w"; mkdir -p "$P/$SID/subagents"
python3 - "$P" "$SID" <<'PY'
import json, sys, datetime as dt
P, sid = sys.argv[1:]
ts = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
old = "2020-01-01T00:00:00Z"
def a(mid, n, t=ts, cr=0): return json.dumps({"type": "assistant", "timestamp": t, "message": {"id": mid, "usage": {"input_tokens": n, "output_tokens": n, "cache_read_input_tokens": cr, "cache_creation_input_tokens": 0}}})
def u(text): return json.dumps({"type": "user", "timestamp": ts, "message": {"role": "user", "content": text}})
open(f"{P}/{sid}.jsonl", "w").write("\n".join([u("요청"), a("m1", 500, cr=1000), a("m1", 500, cr=1000), a("old", 9999, old)]) + "\n")   # 중복 id·창 밖 제외 → 2000(캐시 읽기 제외 1000)
for aid, typ, text, n in [("a1", "research-lead", "[합동 검토 의견서] 목표…", 100), ("a2", "chief-strategist", "[합동 검토 의견서] 판정…", 200),
                          ("a3", "research-analyst", "모든 출력은 한국어. 조사", 300), ("a4", "research-lead", "모든 출력은 한국어. 주관", 400)]:
    open(f"{P}/{sid}/subagents/agent-{aid}.jsonl", "w").write("\n".join([u(text), a(aid + "x", n)]) + "\n")
    json.dump({"agentType": typ}, open(f"{P}/{sid}/subagents/agent-{aid}.meta.json", "w"))
PY
mkdir -p "$HOME/.claude/work-log"
printf '{"ts":"%s","src":"call-codex","cwd":"%s","ok":true,"sec":60,"tokens":5000,"cached":1000,"jr":true}\n{"ts":"%s","src":"call-codex","cwd":"/elsewhere","ok":true,"sec":60,"tokens":7777}\n' "$(date -Iseconds)" "$W" "$(date -Iseconds)" > "$HOME/.claude/work-log/codex-usage.jsonl"
MS jr L research strategy >/dev/null; MS jr change "협업 팀에 ops 추가" >/dev/null
O=$(MS close APPROVE)
printf '%s' "$O" | grep -q "\[원장\] 토큰 [0-9.k]* · 캐시 읽기 제외 " && printf '%s' "$O" | grep -q "커밋 2" && printf '%s' "$O" | grep -q "+4/−0줄" && printf '%s' "$O" | grep -q "방향 변경 있음" && ok "close 한 줄: 커밋 2 · +4/−0 · 방향 변경 있음" || ng "close 한 줄: $O"
L="$HOME/.claude/work-log/ledger.jsonl"
N1=$(wc -l < "$L"); O2=$(MS close APPROVE); [ "$(wc -l < "$L")" = "$N1" ] && printf '%s' "$O2" | grep -q "이미 닫힌 임무" && ok "닫힌 임무 다시 close → 원장 줄 추가 없음" || ng "중복 close: $O2"
R=$(python3 -c 'import json,sys; r=[json.loads(l) for l in open(sys.argv[1])][-1]; t=r["tokens"]["by_team"]; j=r["jr"]
nc=r["tokens"]["by_team_nc"]
print(r["tokens"]["src"], t.get("main"), t.get("research"), t.get("strategist"), t.get("codex"), j["opinions"], j["tok"], sorted(j["by_seat"]), j["changed"], r["commits"], r["lines_add"], r["lines_del"], r["grade_provisional"], r["grade"], nc.get("main"), nc.get("codex"), r["tokens"]["total"], r["tokens"]["total_nc"], j["tok_nc"])' "$L")
[ "$R" = "transcript 2000 1600 400 5000 3 5600 ['chief-strategist', 'codex(샘)', 'research-lead'] True 2 4 0 L L 1000 4000 9000 7000 4600" ] && ok "원장 행: 메인 2000(중복·창 밖 제외)·research 1600(팀 합산)·찰리 400·샘 5000(다른 폴더 제외)·의견서 3건 5600 · 캐시 읽기 제외 메인 1000·샘 4000·합계 7000·의견서 4600" || ng "원장 행: $R"
S=$(python3 "$JU/libs/ju_ledger.py" show --days 7)
printf '%s' "$S" | grep -q "^| 닫은 시각 | 임무 | 등급(가→확정) | 판정 | 소요 | 팀별 토큰(합계/캐시 제외)" && printf '%s' "$S" | grep -q "캐시 읽기 제외 7k" && printf '%s' "$S" | grep -q "합동 검토: 조건 충족 1 · 실시 1" && printf '%s' "$S" | grep -q "chief-strategist" && ok "원장 표(show): 행·합계·참석자별" || ng "show: $S"
MS ledger --days 7 | grep -q "임무 원장" && ok "mission.sh ledger" || ng "mission.sh ledger"

echo "== 6. 원장: 세션 기록이 없으면 트레이스 stop 토큰(팀원별 최댓값) · 저장소 없으면 '-' =="
unset CLAUDE_CODE_SESSION_ID
S6="tr-$$"; W6="$T/w6"; mkdir -p "$W6"; cd "$W6"
MS open "$W6" M ops >/dev/null
printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"research-analyst","model":"sonnet","prompt":"x"}}' "$S6" "$W6" | H agent-budget.sh >/dev/null
printf '{"session_id":"%s","cwd":"%s","hook_event_name":"SubagentStart","agent_id":"z1","agent_type":"research-analyst"}' "$S6" "$W6" | H mission-trace.sh >/dev/null
for n in 100 300; do
  python3 - "$JU_TRACE_DIR" "$W6" "$S6" "$n" <<'PY'
import sys, os, json; sys.path.insert(0, os.environ["JU_HARNESS_DIR"] + "/libs"); import ju_enforce as j
_, _, w, s, n = sys.argv; n = int(n)
j.append_trace(w, {"event": "stop", "session_id": s, "agent_id": "z1", "agent_type": "research-analyst", "tokens": {"in": n, "out": 0, "cache_read": 0, "cache_write": 0}})
PY
done
O=$(MS close NA "S급 재분류: 시험"); R=$(python3 -c 'import json,sys; r=[json.loads(l) for l in open(sys.argv[1])][-1]; print(r["tokens"]["src"], r["tokens"]["by_team"], r["tokens"]["by_team_nc"], r["commits"])' "$L")
[ "$R" = "trace {'research': 300} {'research': 300} None" ] && printf '%s' "$O" | grep -q "저장소 미식별" && ok "트레이스 대체(최댓값 300, 누적 400 아님) · 저장소 미식별" || ng "트레이스 대체: $R / $O"
cd "$W"

echo "== 7. 주간 점검에 원장 절 · 의견서 Codex 기록 표지 =="
grep -q "ju_ledger.py\" show --days 7" "$JU/scripts/harness-weekly.sh" && grep -q "임무 원장" "$JU/scripts/harness-weekly.sh" && ok "harness-weekly.sh 1-2절 원장 표" || ng "weekly 원장 절 없음"
grep -q 'jr=JR_MARK in prompt' "$JU/skills/chief/scripts/call-codex.py" && ok "call-codex: 의견서 표지 → 기록 jr" || ng "call-codex jr"
[ -f "$JU/skills/chief/references/joint-review.md" ] && grep -q "00_contract.md" "$JU/skills/chief/references/joint-review.md" && grep -q "\[합동 검토 의견서\]" "$JU/skills/chief/references/execution-modes.md" && ok "절차 문서·소환 규격 표지" || ng "절차 문서"

echo "== 8. 되돌리기 어려운 영역 제안 · jr require · 저장소 원장(커밋되는 요약) · 인계 임무 표 =="
unset CLAUDE_CODE_SESSION_ID; export JU_STATE_DIR="$T/state8"   # 임무 파일을 이 절만 따로(MJ 가 첫 mission.json 을 읽는다)
W8="$T/w8"; R8="$T/r8"; mkdir -p "$W8" "$R8"; git -C "$R8" init -q; git -C "$R8" config user.email t@t; git -C "$R8" config user.name t
printf 'a\n' > "$R8/a.txt"; git -C "$R8" add -A; git -C "$R8" commit -qm 시작; cd "$W8"
S8="hint-$$"; D8="$R8/docs/harness/webdev/261103-fix-x"; mkdir -p "$D8/_workspace"
printf '{"session_id":"%s","cwd":"%s","prompt":"매장 직원 급여 지급 액션에서 공제 항목 계산이 틀린 것 같아 고쳐줘"}' "$S8" "$W8" | H chief-intake.sh >/dev/null
O=$(CLAUDE_CODE_SESSION_ID="$S8" MS open "$D8" M webdev "repo=$R8")
[ "$(MJ 'd["jr_due"], d["jr_required"], d["jr_suggest"]')" = "(True, False, ['급여'])" ] && printf '%s' "$O" | grep -q "합동 검토 제안\] 되돌리기 어려운 영역(급여)" && ok "M 단일 팀 + 접수 문장 '급여' → 제안(조건 충족·차단 아님)" || ng "민감 영역 제안: $O / $(MJ 'd')"
! grep -rq "공제 항목" "$JU_STATE_DIR" && ok "접수 문장 원문은 저장하지 않음(분류만)" || ng "접수 원문 저장됨"
LF=$(ls "$R8"/docs/harness/ledger/*.jsonl 2>/dev/null | head -1)
[ -n "$LF" ] && [ "$(python3 -c 'import json,sys; r=[json.loads(l) for l in open(sys.argv[1])][-1]; print(r["status"], r["slug"], r["grade"], r["teams"], r["jr_suggest"])' "$LF")" = "open docs/harness/webdev/261103-fix-x M ['webdev'] ['급여']" ] && ok "open → 저장소 원장 'open' 행(상대 경로)" || ng "저장소 open 행: $LF"
! grep -q "$T" "$LF" && ok "저장소 원장에 절대 경로 없음" || ng "절대 경로 들어감"
MS jr require >/dev/null 2>&1; [ $? -eq 2 ] && ok "jr require 이유 필수" || ng "require 이유 없이 통과"
MS jr require "급여 지급 액션 변경" >/dev/null && [ "$(MJ 'd["jr_required"]')" = True ] && ok "jr require → 차단 대상" || ng "jr require"
printf -- '---\nname: webdev-lead\nmodel: opus\n---\n' > "$HOME/.claude/agents/webdev-lead.md"
printf '{"session_id":"%s","cwd":"%s","tool_name":"Agent","tool_input":{"subagent_type":"webdev-lead","model":"opus","prompt":"모든 출력은 한국어. 구현"}}' "$S8" "$W8" | H agent-budget.sh >/dev/null
R=$(printf '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop","last_assistant_message":"%s"}' "$S8" "$W8" "$FINAL" | H gate-enforce.sh)
printf '%s' "$R" | grep -q "\[합동 검토\]" && ok "require 뒤 합의 없이 최종 보고 → 1회 차단" || ng "require 차단: $R"
printf 'b\n' >> "$R8/a.txt"; git -C "$R8" add -A; git -C "$R8" commit -qm 일
O=$(MS close NA "S급 재분류: 시험")
[ "$(python3 -c 'import json,sys,glob; rows=[json.loads(l) for f in sorted(glob.glob(sys.argv[1]+"/docs/harness/ledger/*.jsonl")) for l in open(f)]; print(len(rows), rows[-1]["status"], rows[-1]["commits"], rows[-1]["lines_add"], rows[0]["id"]==rows[-1]["id"])' "$R8")" = "2 closed 1 1 True" ] && printf '%s' "$O" | grep -q "저장소 원장에도 기록" && ok "close → 같은 id 'closed' 행 · 원장 파일 줄은 줄 수에서 제외(+1)" || ng "저장소 closed 행: $O"
TB=$(python3 "$JU/libs/ju_ledger.py" show --repo "$R8" --days 3 --table)
printf '%s' "$TB" | grep -q "^| 연 시각(KST) | 임무 | 등급(가→확정) | 팀 | 판정 | 합동 검토 |" && printf '%s' "$TB" | grep -q "261103-fix-x | M | webdev | NA | \*\*미실시\*\*(조건 충족) · 차단 대상 · 민감 영역 제안(급여)" && [ "$(printf '%s\n' "$TB" | grep -c '261103-fix-x')" = 1 ] && ok "인계 임무 표: open·closed 한 행으로·미실시·제안 표시" || ng "임무 표: $TB"
D9="$R8/docs/harness/chief/261103-pay-bundle"; mkdir -p "$D9"; O=$(JU_JR_HINT=0 MS open "$D9" M webdev "repo=$R8")
[ "$(MJ 'd["jr_due"]')" = False ] && ok "JU_JR_HINT=0 → 제안 끔" || ng "힌트 끄기"
MS clear >/dev/null; O=$(MS open "$D9" M webdev "repo=$R8"); [ "$(MJ 'd.get("jr_suggest")')" = "['임무 이름']" ] && ok "임무 폴더 이름(pay) → 제안" || ng "폴더 이름 제안: $(MJ 'd')"
MS clear >/dev/null; N0=$(cat "$R8"/docs/harness/ledger/*.jsonl | wc -l); JU_LEDGER_REPO=0 MS open "$D9" S webdev "repo=$R8" >/dev/null
[ "$(cat "$R8"/docs/harness/ledger/*.jsonl | wc -l)" = "$N0" ] && ok "JU_LEDGER_REPO=0 → 저장소 기록 끔" || ng "저장소 기록 끄기"
MS clear >/dev/null
# git worktree 에서 연 임무 → 원래 저장소 원장에 기록(worktree 쪽 원장 파일에는 쓰지 않음)
WT8="$T/wt8"; git -C "$R8" worktree add -q "$WT8" -b wt-ledger-test 2>/dev/null
DW="$WT8/docs/harness/webdev/261213-wt-x"; mkdir -p "$DW"; N0=$(cat "$R8"/docs/harness/ledger/*.jsonl | wc -l)
MS open "$DW" S webdev "repo=$WT8" >/dev/null
[ "$(cat "$R8"/docs/harness/ledger/*.jsonl | wc -l)" = "$((N0 + 1))" ] && grep -q "261213-wt-x" "$R8"/docs/harness/ledger/*.jsonl && ! grep -q "261213-wt-x" "$WT8"/docs/harness/ledger/*.jsonl 2>/dev/null && ok "worktree 임무 → 원래 저장소 원장에 기록" || ng "worktree 원장: $(ls "$WT8"/docs/harness/ledger 2>&1)"
# HOLD(보류) 판정 — 사유 없으면 거절, 사유 있으면 닫히고 저장소 원장에 'closed'·HOLD
MS close HOLD >/dev/null 2>&1; [ $? -eq 2 ] && ok "사유 없는 HOLD close 거절" || ng "HOLD 사유 없이 통과"
MS close HOLD "   " >/dev/null 2>&1; [ $? -eq 2 ] && ok "공백 사유 HOLD close 거절(Codex M)" || ng "HOLD 공백 사유 통과"
O=$(MS close HOLD "설계 끝·구현 대기 — NOW.md 시험"); printf '%s' "$O" | grep -q "보류" && grep "261213-wt-x" "$R8"/docs/harness/ledger/*.jsonl | grep -q '"status": "closed".*"verdict": "HOLD"' && ok "HOLD close → 닫힘·원장 HOLD" || ng "HOLD close: $O"
MS clear >/dev/null
R9="$T/r9"; mkdir -p "$R9"; git -C "$R9" init -q
python3 - "$L" "$R9" <<'PY8'
import json, sys
L, repo = sys.argv[1:]
open(L, "a").write(json.dumps({"ts": "2026-11-03T08:00:00+09:00", "D": repo + "/docs/harness/x/s1", "team": "research", "grade": "L", "grade_provisional": "L",
    "verdict": "APPROVE", "opened_at": "2026-11-03T07:00:00+09:00", "closed_at": "2026-11-03T08:00:00+09:00", "minutes": 60,
    "tokens": {"total": 10, "total_nc": 5, "by_team": {"research": 10}, "by_team_nc": {"research": 5}, "src": "trace"},
    "repos": [{"path": repo}], "commits": 0, "lines_add": 0, "lines_del": 0, "jr_due": True, "jr_required": True,
    "jr": {"held": False, "skip": "앞 임무 합의안 재사용: docs/x/00_joint_review.md 와 같은 범위라 생략"}}, ensure_ascii=False) + "\n")
PY8
O=$(python3 "$JU/libs/ju_ledger.py" sync --repo "$R9"); O2=$(python3 "$JU/libs/ju_ledger.py" sync --repo "$R9")
printf '%s' "$O" | grep -q "옮긴 임무 1건" && printf '%s' "$O2" | grep -q "옮긴 임무 0건" && python3 "$JU/libs/ju_ledger.py" show --repo "$R9" --since 2026-11-01T00:00+09:00 --table | grep -q "생략 — 앞 임무 합의안 재사용" && ok "sync: 컨테이너 원장 → 저장소(한 번만) · 생략 사유 표시" || ng "sync: $O / $O2"
grep -q "임무 표" "$JU/skills/handoff/SKILL.md" && grep -q "show --repo" "$JU/skills/handoff/SKILL.md" && grep -q "임무 표" "$JU/scripts/handoff-collect.py" && ok "handoff: 임무 표 절·수집 스크립트" || ng "handoff 임무 표"
cd "$W"

echo; echo "결과: PASS $pass · FAIL $fail"; rm -rf "$T"; [ $fail -eq 0 ]
