#!/usr/bin/env bash
# korean-lock.sh — UserPromptSubmit·SessionStart: 언어 고정·진행 표시 규칙을 컨텍스트에 주입한다(rules/korean-only.md·progress-display.md).
#  출력(stdout)이 그대로 모델 컨텍스트에 붙는다. 끄기: JU_KOREAN_LOCK_DISABLED=1
#  세션 시작(압축 후 포함)에만 전문 2줄, 매 턴(UserPromptSubmit)은 한 줄 요약(약 1/3).
set -u
[ "${JU_KOREAN_LOCK_DISABLED:-}" = "1" ] && exit 0
IN="$(cat 2>/dev/null || true)"
# 호칭·실장 이름은 설정 파일에서 읽는다. 매 턴 돌므로 파이썬 없이 sed 로.
JU="${JU_HARNESS_DIR:-$HOME/ju-harness-public}"; [ -d "$JU/config" ] || JU="$(cd "$(dirname "$0")/.." && pwd)"
# 찾는 순서는 libs/ju_persona.py 와 같다: JU_PERSONA_FILE(있는 파일일 때) > persona.json > persona.example.json
PF=""; for f in "${JU_PERSONA_FILE:-}" "$JU/config/persona.json" "$JU/config/persona.example.json"; do [ -n "$f" ] && [ -f "$f" ] && { PF="$f"; break; }; done
pget(){ sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*/\1/p" "$PF" 2>/dev/null | head -1; }
UT="${JU_USER_TITLE:-$(pget user_title)}"; UT="${UT:-사용자}"
case "$IN" in
  *'"UserPromptSubmit"'*)
    echo "[언어·진행] 모든 출력 한국어(예외: 식별자·명령어·경로·브랜치명·원문 인용, 영문 로그 뒤에도 유지) · 작업은 '▶ <호칭>(<자리>) · <단계> · <할 일>' 한 줄 표시 · 사용자 호칭은 '${UT}'."
    exit 0;;
esac
# 금지 호칭은 세션 시작에만 쓴다 — 여러 줄 배열도 깨지지 않게 JSON 으로 읽는다
PP(){ JU_PERSONA_FILE="$PF" python3 "$JU/libs/ju_persona.py" "$@" 2>/dev/null | head -1; }
BAN="$(PP get banned_titles)"; UTR="$(PP josa user_title 으로/로)"; UTR="${UTR#"$UT"}"; LN="$(PP get lead_name_ko)"; LN="${LN:-실장}"
LNS="$(PP josa lead_name_ko 이/가)"; LNS="${LNS:-${LN}이}"; ROLE="실장 "; NAME=" 문서의 '실장' = '${LN}'."; [ "$LN" = "실장" ] && { ROLE=""; NAME=""; }
echo "[언어 고정] 모든 출력은 한국어 — 답변·진행 안내·도구 description·커밋·PR·주석·문서·서브에이전트 브리프·Codex 프롬프트 모두. 영문 로그를 읽은 뒤에도 영어로 바꾸지 않는다(예외: 코드 식별자·명령어·경로·브랜치명·원문 인용). 사용자는 '${UT}'${UTR:-으로} 부른다${BAN:+(${BAN} 금지)}.${NAME}"
echo "[진행 표시] 작업 요청은 ${ROLE}${LNS} 접수·등급·배정하고, 누가 무엇을 하는지 한 줄로 알린다: '▶ <호칭>(<자리>) · <단계> · <할 일>' — 배정·팀장 브리프·크루 투입·완료(✓)·검증·대기(⏸)·종료(■). 하네스(${LN}·팀 스킬)가 연결되지 않은 세션이면 첫 응답에 '▶ 단독 모드(하네스 미연결)'를 밝힌다(rules/progress-display.md)."
exit 0
