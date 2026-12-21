#!/usr/bin/env bash
# harness-banner.sh — SessionStart: 하네스 베이스 한 줄 알림 (ju-harness-public 집행 훅). 로직은 libs/ju_enforce.py. 끄기: JU_ENFORCE_DISABLED=1
#  자가 복구: 이 훅은 맥·클라우드 모두 이미 등록돼 있으므로 여기서
#   ① 하루 한 번 하네스 main 을 빨리감기로 받아오고(main·미커밋 없음일 때만, 기본 꺼짐, 켜기 JU_AUTO_PULL=1)
#   ② 세션 시작 점검 훅(session-brief.sh)이 설정에 없으면 등록하고 이번 세션에도 바로 띄운다.
set -u
JU="${JU_HARNESS_DIR:-$HOME/ju-harness-public}"
[ -d "$JU/libs" ] || JU="$(cd "$(dirname "$0")/.." && pwd)"
LIB="$JU/libs/ju_enforce.py"
[ -f "$LIB" ] || exit 0          # 라이브러리가 없으면 조용히 허용
IN="$(cat 2>/dev/null || true)"
LN="$(python3 "$JU/libs/ju_persona.py" get lead_name_ko 2>/dev/null)"; LN="${LN:-실장}"; LNS="$(python3 "$JU/libs/ju_persona.py" josa lead_name_ko 이/가 2>/dev/null)"; LNS="${LNS:-${LN}가}"   # 실장 이름 설정(config/persona.json)
# 맥에는 timeout 이 기본으로 없다 — 있으면 쓰고(timeout·gtimeout) 없으면 그냥 실행
TO=""; command -v timeout >/dev/null 2>&1 && TO="timeout"; [ -z "$TO" ] && command -v gtimeout >/dev/null 2>&1 && TO="gtimeout"
lim() { local s="$1"; shift; if [ -n "$TO" ]; then "$TO" "$s" "$@"; else "$@"; fi; }

if [ "${JU_AUTO_PULL:-0}" = "1" ] && [ -d "$JU/.git" ]; then
  STAMP="$HOME/.claude/work-log/.harness-pull-$(TZ=Asia/Seoul date +%Y%m%d)"
  if [ ! -f "$STAMP" ] && [ "$(git -C "$JU" branch --show-current 2>/dev/null)" = "main" ] && [ -z "$(git -C "$JU" status --porcelain 2>/dev/null)" ]; then
    mkdir -p "$(dirname "$STAMP")"; : > "$STAMP"
    lim 3 git -C "$JU" pull -q --ff-only origin main >/dev/null 2>&1 || true   # 배너 훅 제한 5초 안
  fi
fi

SET="$HOME/.claude/settings.json"
if [ -f "$JU/scripts/session-brief.py" ] && ! grep -qs 'session-brief.sh' "$SET"; then
  # 배너 훅은 제한 5초 — 여기서는 등록(빠름)만 하고, 이번 세션 점검은 실장이 바로 돌리게 안내한다(전체 점검은 네트워크로 5초를 넘길 수 있음)
  lim 3 python3 "$JU/scripts/harness-hooks-register.py" >/dev/null 2>&1 || true
  case "$IN" in *'"source":"resume"'*|*'"source": "resume"'*|*'"source":"compact"'*|*'"source": "compact"'*) ;;
    *) BRIEF="[세션 시작 점검 — 훅을 방금 등록했다(다음 세션부터 자동). 이번 세션은 ${LNS} 첫 응답 전에 \`python3 ~/ju-harness-public/scripts/session-brief.py\` 를 실행해 그 지시(⑥)를 따른다]" ;; esac
fi

# ③ 클라우드 중첩 소환 깊이: Setup script 결과는 컨테이너 스냅숏으로 재사용되므로 새 설정이 빠질 수 있다.
#    이 훅은 스냅숏에 이미 등록돼 있으므로 매 세션 여기서 settings.json env 를 다시 건다. 대화형 세션은 설정 변경 감지로 env 를 다시
#    적용한다. 비대화(-p)는 다음 실행부터. 끄기 JU_SPAWN_DEPTH=1 · 클라우드 판별 CLAUDE_CODE_REMOTE=true
if [ "${CLAUDE_CODE_REMOTE:-}" = "true" ] && [ -f "$JU/scripts/cloud-spawn-depth.py" ]; then
  DR="$(lim 3 python3 "$JU/scripts/cloud-spawn-depth.py" 2>/dev/null || true)"
  [ "$DR" = "changed" ] && BRIEF="${BRIEF:+$BRIEF }[클라우드] 중첩 소환 깊이 env(${JU_SPAWN_DEPTH:-3})를 방금 걸었다 — 팀장 첫 소환 뒤 팀장 도구에 Agent 가 없으면 execution-modes.md '클라우드 실행기 제약' 대체 경로(${LNS} 크루 직접 병렬·팀장은 편성·통합)로 간다"
fi

# ④ 호칭을 아직 정하지 않았으면 첫 응답에서 한 번 묻게 한다(끄기 JU_PERSONA_ASK=0). 저장하면 다시 묻지 않는다
if [ "${JU_PERSONA_ASK:-1}" = "1" ] && [ -f "$JU/libs/ju_persona.py" ] && ! python3 "$JU/libs/ju_persona.py" is-set 2>/dev/null; then
  BRIEF="${BRIEF:+$BRIEF }[호칭 설정 전] 첫 응답 전에 질문 카드(AskUserQuestion, 없으면 번호 목록)로 두 가지를 묻는다 — ① 사용자를 부를 호칭(예: 사용자님·대표자 직함·이름+님) ② 요청을 받는 실장(비서)의 이름(예: 실장·비서·원하는 이름). 답을 받으면 \`python3 $JU/libs/ju_persona.py set user_title=\"…\" lead_name_ko=\"…\"\` 로 저장한다. 묻지 못하는 실행(비대화형)이면 기본값으로 진행하고 저장하지 않는다."
fi

OUT="$(printf '%s' "$IN" | python3 "$LIB" banner "$@")"
if [ -z "${BRIEF:-}" ]; then printf '%s' "$OUT"; exit 0; fi
# 배너는 JSON(additionalContext) 이라 점검문을 그 안에 합친다. 배너가 JSON 이 아니면 둘을 이어 글로 낸다
BRIEF="$BRIEF" OUT="$OUT" python3 -c '
import json, os
b, o = os.environ["BRIEF"], os.environ["OUT"]
try:
    j = json.loads(o); h = j.setdefault("hookSpecificOutput", {"hookEventName": "SessionStart"})
    h["additionalContext"] = (h.get("additionalContext", "") + "\n\n" + b).strip(); print(json.dumps(j, ensure_ascii=False))
except Exception:
    print((o + "\n\n" + b).strip())'
