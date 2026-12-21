#!/usr/bin/env bash
# harness-eval.sh — chief 라우팅·등급·게이트 회귀 eval (3단계)
#   bash ~/ju-harness-public/scripts/harness-eval.sh            케이스 목록만 출력(실행 없음)
#   bash ~/ju-harness-public/scripts/harness-eval.sh --run      맥 Claude Code 에서 `claude -p` 로 전체 사례를 라우팅 전용 모드로 질의해 비교(팀 소환 없음)
#   옵션: --only E02,E04   --kind negative|boundary|positive   --model fable   --out docs/evals/<date>.md   (호출당 상한 JU_EVAL_TIMEOUT=240초)
# 라우팅 전용 모드: chief §2 를 따르되 팀을 소환하지 말고 JSON 한 줄만 돌려 달라고 요청한다. --allowedTools 로 Read/Glob/Grep 만 열어 Agent 소환을 CLI 차원에서도 막고, 집행 훅은 JU_ENFORCE_DISABLED=1 로 뺀다. ~/ju-harness-public 에서 실행해 조직표(CLAUDE.md)가 로드되게 한다.
set -u
JU="${JU_HARNESS_DIR:-$HOME/ju-harness-public}"; CASES="$JU/evals/cases.json"
RUN=0; ONLY=""; KIND=""; MODEL="fable"; OUT=""
while [ $# -gt 0 ]; do case "$1" in --run) RUN=1; shift;; --only) ONLY="$2"; shift 2;; --kind) KIND="$2"; shift 2;; --model) MODEL="$2"; shift 2;; --out) OUT="$2"; shift 2;; *) echo "알 수 없는 옵션: $1"; exit 2;; esac; done
[ -f "$CASES" ] || { echo "cases.json 없음: $CASES"; exit 2; }
if [ "$RUN" = 0 ]; then
  python3 - "$CASES" <<'PY'
import json,sys
c=json.load(open(sys.argv[1],encoding="utf-8"))["cases"]
print(f"eval 케이스 {len(c)}건 (실행: --run) — positive {sum(1 for x in c if x.get('kind','positive')=='positive')} · negative {sum(1 for x in c if x.get('kind')=='negative')} · boundary {sum(1 for x in c if x.get('kind')=='boundary')}\n| ID | 종류 | 기대 팀 | 최소 등급 | 게이트 | 요청 |\n|---|---|---|---|---|---|")
for x in c: print(f"| {x['id']} | {x.get('kind','positive')} | {x['team']} | {x['grade_min']} | {x['gate']} | {x['prompt'][:50]} |")
PY
  exit 0
fi
# claude 위치: PATH → 흔한 설치 경로(별칭으로만 잡혀 있으면 스크립트에서 안 보이므로) → CLAUDE_BIN
CLAUDE_BIN="${CLAUDE_BIN:-$(command -v claude 2>/dev/null)}"
for c in "$HOME/.claude/local/claude" "$HOME/.local/bin/claude" /opt/homebrew/bin/claude /usr/local/bin/claude; do [ -n "$CLAUDE_BIN" ] && break; [ -x "$c" ] && CLAUDE_BIN="$c"; done
[ -n "$CLAUDE_BIN" ] || { echo "claude CLI 를 못 찾음 — 'type claude' 로 경로 확인 후 CLAUDE_BIN=<경로> 로 실행"; exit 2; }
claude(){ "$CLAUDE_BIN" "$@"; }
T="$(mktemp -d)"; TS="$(date +%Y%m%d-%H%M)"
python3 - "$CASES" "$ONLY" "$KIND" > "$T/list.usv" <<'PY'
import json,sys
c=json.load(open(sys.argv[1],encoding="utf-8"))["cases"]; only=set(filter(None,sys.argv[2].split(","))); kind=sys.argv[3]
for x in c:
    if only and x["id"] not in only: continue
    if kind and x.get("kind","positive")!=kind: continue
    print("\x1f".join([x["id"], x["team"], x["grade_min"], x["gate"], x.get("lane","") or "-", "|".join(x.get("chain",[])) or "-", x["prompt"]]))
PY
SYS='너는 실장이다. 먼저 ~/.claude/skills/chief/SKILL.md 의 §2(접수 절차·등급 바닥선·라우팅 표)를 Read 로 읽고, 아래 요청을 그 절차대로 분석만 하라. 등급은 바닥선 이상으로. reason 은 한 줄, 따옴표·줄바꿈 금지. 팀을 소환하거나 mission.sh 를 실행하거나 파일을 만들지 말고, JSON 한 줄만 출력하라: {"team":"<첫 팀 또는 chief-direct>","chain":["..."],"grade":"S|M|L|XL","gate":"required|optional|none","lane":"<레인 또는 빈 문자열>","reason":"<한 줄>"}'
PASS=0; FAIL=0; ROWS=""
GR(){ case "$1" in S) echo 0;; M) echo 1;; L) echo 2;; XL) echo 3;; *) echo -1;; esac; }
while IFS=$'\x1f' read -r id team gmin gate lane chain prompt; do
  [ -n "${prompt:-}" ] || { echo "  $id: 요청문 비어 있음 — cases.json 확인"; continue; }
  # stdin 은 /dev/null 로 — 루프의 stdin(케이스 목록)을 claude 가 물려받으면 입력을 기다리거나 다음 케이스를 삼킨다. 호출당 상한 JU_EVAL_TIMEOUT(기본 240초)
  printf '  %s 실행 중…\r' "$id"
  # --allowedTools 는 가변 인자라 뒤의 프롬프트를 도구 이름으로 삼킨다 → 프롬프트를 -p 바로 뒤 첫 위치에, 옵션은 뒤에
  RAW="$(cd "$JU" && JU_ENFORCE_DISABLED=1 perl -e 'alarm shift @ARGV; exec @ARGV' "${JU_EVAL_TIMEOUT:-240}" "$CLAUDE_BIN" -p "$SYS

요청: $prompt" --model "$MODEL" --output-format text --allowedTools "Read,Glob,Grep" </dev/null 2>"$T/err.$id" | tr -d '\r')"
  [ -n "$RAW" ] || { echo "  $id: 응답 없음(${JU_EVAL_TIMEOUT:-240}초 상한 또는 오류) — $(head -c 200 "$T/err.$id" | tr '\n' ' ')  (모델 별칭이 안 먹으면 --model claude-fable-5-1)"; }
  # JSON 추출: 코드펜스·여러 줄·앞뒤 설명문이 섞여도 "team" 키가 있는 마지막 {…} 블록을 괄호 짝으로 찾는다
  read -r got_team got_grade got_gate <<<"$(printf '%s' "$RAW" | python3 -c '
import json,sys
t=sys.stdin.read(); best=None; i=0
while True:
    i=t.find("{",i)
    if i<0: break
    depth=0
    for j in range(i,len(t)):
        if t[j]=="{": depth+=1
        elif t[j]=="}":
            depth-=1
            if depth==0:
                try:
                    d=json.loads(t[i:j+1])
                    if isinstance(d,dict) and "team" in d: best=d
                except Exception: pass
                break
    i+=1
d=best or {}
if not d:
    import re
    g=lambda k: (lambda m: m.group(1) if m else "")(re.search(chr(34)+k+chr(34)+r"\s*:\s*"+chr(34)+r"([^"+chr(34)+r"]*)"+chr(34), t))
    if g("team"): d={"team":g("team"),"grade":g("grade"),"gate":g("gate")}
print(str(d.get("team","")).strip() or "-", str(d.get("grade","")).strip().upper() or "-", str(d.get("gate","")).strip().lower() or "-")
' 2>/dev/null)"
  ok=1; why=""
  [ "$got_team" = "$team" ] || { ok=0; why="팀 ${got_team}≠${team}"; }
  [ "$(GR "$got_grade")" -ge "$(GR "$gmin")" ] || { ok=0; why="${why} 등급 ${got_grade}<${gmin}"; }
  if [ "$gate" = required ] && [ "$got_gate" != required ]; then ok=0; why="${why} 게이트 ${got_gate}"; fi
  if [ "$gate" = none ] && [ "$got_gate" = required ]; then ok=0; why="${why} 게이트 과잉"; fi
  if [ "$got_team" = "-" ]; then
    # JSON 을 못 뽑은 경우: 원문 앞부분을 보여 주고(한도 안내·확인 질문·오류 구분), --out 이 있으면 raw/ 에 전문 저장
    printf '     ↳ 원문: %s\n' "$(printf '%s' "$RAW" | tr '\n' ' ' | cut -c1-220)"
    [ -n "$OUT" ] && { mkdir -p "$(dirname "$OUT")/raw"; printf '%s\n' "$RAW" > "$(dirname "$OUT")/raw/$id.txt"; }
    # 사용 한도 안내가 오면 뒤 케이스는 전부 실패하므로 즉시 멈춘다
    if printf '%s' "$RAW" | grep -qi "usage limit\|rate limit\|한도\|limit reached\\|reached your\|try again"; then echo "  !! 사용 한도/속도 제한 응답 — 중단. 한도 복구 뒤 --only 로 남은 케이스만 재실행"; break; fi
  fi
  [ $ok = 1 ] && PASS=$((PASS+1)) || FAIL=$((FAIL+1))
  ROWS="$ROWS| $id | $([ $ok = 1 ] && echo PASS || echo FAIL) | $team / $got_team | $gmin / $got_grade | $gate / $got_gate | ${why:-} |"$'\n'
  printf '  %s %s  %s→%s  %s→%s  %s\n' "$id" "$([ $ok = 1 ] && echo PASS || echo FAIL)" "$team" "$got_team" "$gmin" "$got_grade" "$why"
done < "$T/list.usv"
HDR="> **무슨 문서** chief 라우팅 평가 결과($TS, 모델 $MODEL, $((PASS+FAIL))건). \`harness-eval.sh --run\` 산출물이다."$'\n'"> **보면 알 수 있는 것** 케이스별 기대·실제 팀·등급·게이트와 실패 사유."$'\n'"> **언제 보나** 라우팅 회귀를 이전 결과와 비교할 때 · **상태** 기록 · **갱신** $(TZ=Asia/Seoul date +%Y-%m-%d)"
REPORT="# chief 라우팅 eval — $TS · 모델 $MODEL · PASS $PASS / FAIL $FAIL"$'\n'"$HDR"$'\n\n'"| ID | 결과 | 팀 기대/실제 | 등급 최소/실제 | 게이트 기대/실제 | 비고 |"$'\n'"|---|---|---|---|---|---|"$'\n'"$ROWS"
if [ -n "$OUT" ]; then mkdir -p "$(dirname "$OUT")"; printf '%s\n' "$REPORT" > "$OUT"; echo "→ $OUT"; fi
echo "PASS $PASS · FAIL $FAIL"; rm -rf "$T"; [ $FAIL = 0 ]
