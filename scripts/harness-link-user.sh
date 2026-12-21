#!/bin/bash
# 하네스 스킬·에이전트를 사용자 레벨(~/.claude)에 노출한다. 원천은 이 저장소(ju-harness-public)의 skills/·agents/ (git 백업).
#   bash scripts/harness-link-user.sh           # 심볼릭 링크 설치/갱신 (기본 — 저장소 수정이 즉시 반영)
#   bash scripts/harness-link-user.sh --copy    # 링크 대신 실제 복사본 설치/갱신 (링크를 못 읽는 환경용, 수정 후 재실행해 동기화)
#   bash scripts/harness-link-user.sh --unlink  # 링크·복사본 제거
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODE="${1:-link}"
SKILL_PREFIXES="research webdev audit datapipe campaign strategy design youtube cost ops lib"
AGENT_PREFIXES="research webdev audit datapipe campaign strategy design youtube chief cost ops lib"
mkdir -p ~/.claude/skills ~/.claude/agents
# 이름이 바뀐 역할 파일의 옛 링크(이 저장소를 가리키는데 원본이 없어진 것)를 지운다
for l in ~/.claude/agents/*.md; do if [ -L "$l" ] && [ ! -e "$l" ]; then case "$(readlink "$l")" in "$ROOT"/*) rm "$l";; esac; fi; done
n=0
BK="$HOME/.claude/backup-ju/$(date +%Y%m%d-%H%M%S)"
# 사용자가 만든 같은 이름 파일·폴더는 지우지 않고 옮겨 둔다. 링크는 원본이 따로 있으므로 그대로 바꾼다
keep() { if [ -e "$1" ] && [ ! -L "$1" ]; then local d="$BK/$(basename "$(dirname "$1")")"; mkdir -p "$d"; mv "$1" "$d/"; echo "기존 $1 → $d/ 로 옮김"; fi; }
install() { # $1=src $2=dst
  case "$MODE" in
    --unlink) if [ -L "$2" ]; then case "$(readlink "$2")" in "$ROOT"/*) rm "$2"; n=$((n+1));; esac
              elif [ -e "$2" ] && diff -rq "$1" "$2" >/dev/null 2>&1; then rm -rf "$2"; n=$((n+1)); fi; return 0;;   # 이 저장소 링크·같은 내용의 복사본만
    --copy)   if [ -L "$2" ]; then rm "$2"; elif [ -e "$2" ] && diff -rq "$1" "$2" >/dev/null 2>&1; then rm -rf "$2"; else keep "$2"; fi; cp -R "$1" "$2"; n=$((n+1));;
    *)        keep "$2"; ln -sfn "$1" "$2"; n=$((n+1));;
  esac
}
install "$ROOT/skills/chief" ~/.claude/skills/chief   # 실장 (접두어 없는 단일 스킬)
install "$ROOT/skills/relay" ~/.claude/skills/relay                 # 세션 릴레이
install "$ROOT/skills/harness-diet" ~/.claude/skills/harness-diet   # 상시 로드 예산
install "$ROOT/skills/handoff" ~/.claude/skills/handoff             # 세션 인수인계·작업 대장
for p in $SKILL_PREFIXES; do for d in "$ROOT"/skills/${p}-*/; do install "${d%/}" ~/.claude/skills/"$(basename "$d")"; done; done
for p in $AGENT_PREFIXES; do for f in "$ROOT"/agents/${p}-*.md; do install "$f" ~/.claude/agents/"$(basename "$f")"; done; done
echo "$MODE 처리: ${n}개 (skills: $(ls ~/.claude/skills | grep -cE "^(research|webdev|audit|datapipe|campaign|strategy|design|youtube|cost|ops|lib)-|^(chief|relay|handoff|harness-diet)$"), agents: $(ls ~/.claude/agents | grep -cE "^(research|webdev|audit|datapipe|campaign|strategy|design|youtube|chief|cost|ops|lib)-"))"

# 호칭 설정 — 아직 정하지 않았으면 터미널에서는 바로 묻고, 아니면 방법만 알린다(첫 세션에서도 한 번 묻는다)
PS="$ROOT/libs/ju_persona.py"
if [ "$MODE" != "--unlink" ] && [ -f "$PS" ] && ! python3 "$PS" is-set; then
  if [ -t 0 ] && [ -t 1 ]; then
    read -r -p "사용자를 부를 호칭 [$(python3 "$PS" get user_title)]: " UT || UT=""
    read -r -p "요청을 받는 실장(비서)의 이름 [$(python3 "$PS" get lead_name_ko)]: " LN || LN=""
    python3 "$PS" set "user_title=${UT:-$(python3 "$PS" get user_title)}" "lead_name_ko=${LN:-$(python3 "$PS" get lead_name_ko)}" || true
  else
    echo "호칭 설정: python3 $PS set user_title=\"사용자님\" lead_name_ko=\"실장\"   (정하지 않으면 첫 세션에서 묻는다)"
  fi
fi
