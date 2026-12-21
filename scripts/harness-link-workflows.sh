#!/usr/bin/env bash
# harness-link-workflows.sh — ~/ju-harness-public/workflows/*.js 를 ~/.claude/workflows/ 에 링크한다 (개인 저장형 워크플로 → /<name> 커맨드)
#   bash ~/ju-harness-public/scripts/harness-link-workflows.sh [--unlink]
# Claude Code 는 개인 위치에서 대상 파일 자체가 심볼릭 링크면 '저장'을 거부하지만, 읽기·실행은 링크를 따라간다. 문제가 되면 cp 로 바꾼다(--copy).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; DST="$HOME/.claude/workflows"; mkdir -p "$DST"
MODE="link"; [ "${1:-}" = "--unlink" ] && MODE="unlink"; [ "${1:-}" = "--copy" ] && MODE="copy"
for f in "$ROOT"/workflows/*.js; do
  [ -e "$f" ] || continue; n="$(basename "$f")"
  case "$MODE" in
    unlink) [ -L "$DST/$n" ] && rm -f "$DST/$n" && echo "  - 링크 해제: $n";;
    copy)   cp -f "$f" "$DST/$n" && echo "  + 복사: $n";;
    *)      if [ -e "$DST/$n" ] && [ ! -L "$DST/$n" ]; then echo "  = 기존 파일 보존(링크 안 함): $DST/$n"; else ln -sfn "$f" "$DST/$n" && echo "  + 링크: $n → $f"; fi;;
  esac
done
echo "확인: 새 세션에서 /reload-skills 뒤 '/' 자동완성에 /audit-fanout 이 보이는지. 요구: Claude Code v2.1.248+, Dynamic workflows 켜짐(/config)."
