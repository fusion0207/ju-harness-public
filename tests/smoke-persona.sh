#!/usr/bin/env bash
# smoke-persona.sh — 호칭 설정(config/persona*.json·JU_PERSONA_FILE)과 인증 보관함 안전장치 회귀 시험
#   bash tests/smoke-persona.sh [하네스 폴더]
set -u
KIT="$(cd "$(dirname "$0")/.." && pwd)"
JU="$(cd "${1:-$KIT}" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
P=0; F=0
ok(){ printf '  [OK] %s\n' "$1"; P=$((P+1)); }
ng(){ printf '  [NG] %s\n' "$1"; F=$((F+1)); }

echo "== 1. 호칭 설정 읽기 =="
printf '{\n "user_title": "팀장님",\n "banned_titles": [\n  "사장님",\n  "마스터"\n ],\n "lead_name_ko": "앨리스"\n}\n' > "$T/p.json"
[ "$(JU_PERSONA_FILE="$T/p.json" python3 "$JU/libs/ju_persona.py" get user_title)" = "팀장님" ] && ok "JU_PERSONA_FILE 값이 가장 먼저" || ng "JU_PERSONA_FILE 우선순위"
[ "$(JU_PERSONA_FILE="$T/p.json" python3 "$JU/libs/ju_persona.py" get banned_titles)" = "사장님·마스터" ] && ok "금지 호칭 여러 줄 배열" || ng "금지 호칭 배열"
mkdir -p "$T/kit/libs" "$T/kit/config"; cp "$JU/libs/ju_persona.py" "$T/kit/libs/"; cp "$JU/config/persona.example.json" "$T/kit/config/"
EX="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["user_title"])' "$JU/config/persona.example.json")"
[ "$(python3 "$T/kit/libs/ju_persona.py" get user_title)" = "$EX" ] && ok "persona.json 없으면 예시 파일 값($EX)" || ng "예시 파일 대체"
rm "$T/kit/config/persona.example.json"
[ "$(python3 "$T/kit/libs/ju_persona.py" get user_title)" = "$EX" ] && ok "설정 파일이 다 없으면 내장 기본값 = 예시 값" || ng "내장 기본값과 예시 값 불일치"
L="$(printf '{"hook_event_name":"SessionStart"}' | JU_PERSONA_FILE="$T/p.json" bash "$JU/hooks/korean-lock.sh")"
printf '%s' "$L" | grep -q "'팀장님'으로 부른다(사장님·마스터 금지)" && printf '%s' "$L" | grep -q "실장 앨리스가" && ok "언어 훅: 설정 호칭·금지 호칭·실장 이름" || ng "언어 훅 설정 반영: $(printf '%s' "$L" | head -c 200)"
L="$(printf '{"hook_event_name":"UserPromptSubmit"}' | JU_PERSONA_FILE="$T/p.json" bash "$JU/hooks/korean-lock.sh")"
printf '%s' "$L" | grep -q "'팀장님'" && ok "언어 훅 매 턴 한 줄에도 설정 호칭" || ng "매 턴 호칭"
# 찾는 순서 일치: JU_PERSONA_FILE 이 없는 파일이면 훅과 파이썬이 같은 다음 후보(persona.json → 예시)를 쓴다
LH="$(printf '{"hook_event_name":"UserPromptSubmit"}' | JU_HARNESS_DIR="$JU" JU_PERSONA_FILE="$T/없는파일.json" bash "$JU/hooks/korean-lock.sh" | sed -n "s/.*사용자 호칭은 '\([^']*\)'.*/\1/p")"
[ -n "$LH" ] && [ "$LH" = "$(JU_PERSONA_FILE="$T/없는파일.json" python3 "$JU/libs/ju_persona.py" get user_title)" ] && ok "없는 JU_PERSONA_FILE: 훅·파이썬 같은 값($LH)" || ng "대체 순서 불일치: 훅=$LH"

mkdir -p "$T/set/libs" "$T/set/config" "$T/set/hooks"; cp "$JU/libs/ju_persona.py" "$T/set/libs/"; cp "$JU/config/persona.example.json" "$T/set/config/"; cp "$JU/hooks/korean-lock.sh" "$T/set/hooks/"
ps(){ env -u JU_PERSONA_FILE -u JU_USER_TITLE -u JU_LEAD_NAME "$@"; }
ps python3 "$T/set/libs/ju_persona.py" is-set && ng "정하기 전인데 is-set 통과" || ok "정하기 전 is-set → exit 1"
L="$(printf '{"hook_event_name":"SessionStart"}' | ps JU_HARNESS_DIR="$T/set" bash "$T/set/hooks/korean-lock.sh")"
printf '%s' "$L" | grep -q "작업 요청은 실장이 접수" && ! printf '%s' "$L" | grep -q "실장 실장" && ok "이름을 안 정하면 '실장이'(겹침 없음)" || ng "기본 이름 문구: $L"
ps python3 "$T/set/libs/ju_persona.py" set user_title=대표 lead_name_ko=민준 >/dev/null && ps python3 "$T/set/libs/ju_persona.py" is-set && [ "$(ps python3 "$T/set/libs/ju_persona.py" get lead_name_ko)" = "민준" ] && ok "set 저장 → 읽기·is-set" || ng "set 저장"
L="$(printf '{"hook_event_name":"SessionStart"}' | ps JU_HARNESS_DIR="$T/set" bash "$T/set/hooks/korean-lock.sh")"
printf '%s' "$L" | grep -q "'대표'로 부른다" && printf '%s' "$L" | grep -q "실장 민준이 접수" && ok "받침에 맞는 조사(대표로·민준이)" || ng "조사: $L"
ps python3 "$T/set/libs/ju_persona.py" set 'user_title=a"b' 2>/dev/null && ng "따옴표 든 값 저장" || ok "따옴표 든 값은 거부"
L="$(printf '{"hook_event_name":"UserPromptSubmit"}' | JU_USER_TITLE=선생님 bash "$JU/hooks/korean-lock.sh")"
printf '%s' "$L" | grep -q "'선생님'" && [ "$(JU_USER_TITLE=선생님 python3 "$JU/libs/ju_persona.py" get user_title)" = "선생님" ] && ok "환경 변수 JU_USER_TITLE 이 우선(클라우드용)" || ng "환경 변수"

echo "== 1-2. 인증 보관함 안전장치 =="
V="$JU/scripts/codex-vault.sh"; mkdir -p "$T/v/scripts" "$T/v/home" "$T/api/o"; cp "$V" "$T/v/scripts/"
git init -q --bare "$T/bare/o/r.git" 2>/dev/null; git init -q "$T/v/repo"; git -C "$T/v/repo" remote add origin https://github.com/o/r.git; git -C "$T/v/repo" config "url.$T/bare/.insteadOf" https://github.com/
printf '{"last_refresh":"2026-01-01","tokens":{"refresh_token":"x"}}' > "$T/v/home/auth.json"
vault(){ env -u JU_CODEX_VAULT CODEX_HOME="$T/v/home" CODEX_VAULT_KEY=k CODEX_VAULT_REPO="$T/v/repo" JU_VAULT_API="file://$T/api" "$@" bash "$T/v/scripts/codex-vault.sh" push; }
refs(){ git -C "$T/bare/o/r.git" for-each-ref | wc -l | tr -d ' '; }
vault >/dev/null; [ "$(refs)" = 0 ] && ok "표지·환경 변수 없으면 꺼짐(올리지 않음)" || ng "보관함이 기본으로 켜짐"
printf '{"private": false}' > "$T/api/o/r"; vault JU_CODEX_VAULT=1 >/dev/null; [ "$(refs)" = 0 ] && ok "origin 이 공개 저장소면 올리지 않음" || ng "공개 저장소에 올림"
printf '{"message": "API rate limit exceeded"}' > "$T/api/o/r"; vault JU_CODEX_VAULT=1 >/dev/null; [ "$(refs)" = 0 ] && ok "호출 제한 응답이면 올리지 않음" || ng "호출 제한에 올림"
vault JU_CODEX_VAULT=1 JU_VAULT_API=http://127.0.0.1:9 >/dev/null; [ "$(refs)" = 0 ] && ok "조회 실패면 올리지 않음" || ng "조회 실패에 올림"
git -C "$T/v/repo" remote set-url origin https://gitlab.com/o/r.git; git -C "$T/v/repo" config --add "url.$T/bare/.insteadOf" https://gitlab.com/; printf '{"private": true}' > "$T/api/o/r"; vault JU_CODEX_VAULT=1 >/dev/null; [ "$(refs)" = 0 ] && ok "GitHub 가 아닌 origin 이면 올리지 않음" || ng "GitHub 아닌 곳에 올림"
git -C "$T/v/repo" remote set-url origin https://github.com/o/r.git; printf '{"private": true}' > "$T/api/o/r"; vault JU_CODEX_VAULT=1 >/dev/null; [ "$(refs)" = 1 ] && ok "비공개 저장소면 올림" || ng "비공개 저장소 올리기 실패"

echo "== 3. 설치가 기존 파일을 지우지 않음 =="
mkdir -p "$T/h/.claude/skills/handoff"; echo mine > "$T/h/.claude/skills/handoff/SKILL.md"
HOME="$T/h" bash "$JU/scripts/harness-link-user.sh" >/dev/null
[ -L "$T/h/.claude/skills/handoff" ] && grep -qx mine "$T"/h/.claude/backup-ju/*/skills/handoff/SKILL.md && ok "같은 이름 스킬은 backup-ju 로 옮김" || ng "기존 스킬 보존"
rm "$T/h/.claude/skills/handoff"; mkdir "$T/h/.claude/skills/handoff"; echo mine2 > "$T/h/.claude/skills/handoff/SKILL.md"
HOME="$T/h" bash "$JU/scripts/harness-link-user.sh" --unlink >/dev/null
grep -qx mine2 "$T/h/.claude/skills/handoff/SKILL.md" && [ ! -e "$T/h/.claude/skills/chief" ] && ok "--unlink 는 하네스 링크만 지움" || ng "--unlink 범위"

echo "결과: PASS $P · FAIL $F"
[ "$F" = 0 ]
