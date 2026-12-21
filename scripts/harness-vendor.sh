#!/usr/bin/env bash
# harness-vendor.sh — 서가의 외부 원천을 고정 커밋으로 설치·점검한다. 삭제 없음.
#   bash ~/ju-harness-public/scripts/harness-vendor.sh hwpx      jkf87/hwpx-skill@고정 → ~/ju-harness-public/vendor/hwpx-skill (gitignore, 재배포 안 함)
#   bash ~/ju-harness-public/scripts/harness-vendor.sh --check   원천들의 최신 커밋과 고정 커밋 차이만 보여준다(갱신은 사람이 결정)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; V="$ROOT/vendor"
# 이름|저장소|고정 커밋|들여온 경로(정보)
LOCK="h100|https://github.com/revfactory/harness-100|8e8d35c6a19166614d1af1df85512266d51121ae|skills/lib-team/shelf/h100 · skills/*/references/h100
k-skill|https://github.com/NomaDamas/k-skill|50d7bb30f9e2d6b8b09da1055d497fe616820e30|skills/lib-team/shelf/k-skill (kamis·kosis instruction.md 2개는 4e3bb06)
hwpx|https://github.com/jkf87/hwpx-skill|ba90fc5ae15f4aead8dab4f9d69d4830b9569859|vendor/hwpx-skill (설치형)
anthropic-skills|https://github.com/anthropics/skills|683bc88e56f3e09ba94f7055977f3d3aa499f202|skills/webdev-qa-integration/references/webapp-testing"
case "${1:-}" in
  hwpx)
    mkdir -p "$V"; grep -qx 'vendor/' "$ROOT/.gitignore" 2>/dev/null || echo 'vendor/' >> "$ROOT/.gitignore"
    C="$(echo "$LOCK" | awk -F'|' '$1=="hwpx"{print $3}')"
    if [ -d "$V/hwpx-skill/.git" ]; then git -C "$V/hwpx-skill" fetch -q origin && git -C "$V/hwpx-skill" -c advice.detachedHead=false checkout -q "$C"
    else git clone -q https://github.com/jkf87/hwpx-skill "$V/hwpx-skill" && git -C "$V/hwpx-skill" -c advice.detachedHead=false checkout -q "$C"; fi
    echo "[vendor] hwpx-skill @ $(git -C "$V/hwpx-skill" rev-parse --short HEAD) → $V/hwpx-skill"
    echo "  의존성(필요할 때): python3 -m pip install -r $V/hwpx-skill/requirements-one-shot.txt" ;;
  --check)
    echo "$LOCK" | while IFS='|' read -r n repo pin where; do
      head="$(git ls-remote "$repo" HEAD 2>/dev/null | cut -c1-40)"
      [ -z "$head" ] && { echo "  [??] $n — 원격 조회 실패"; continue; }
      [ "$head" = "$pin" ] && echo "  [OK] $n 최신과 같음 (${pin:0:7})" || echo "  [!!] $n 고정 ${pin:0:7} · 최신 ${head:0:7} — 변경 확인: ${repo}/compare/${pin:0:7}...${head:0:7}  (들여온 곳: $where)"
    done ;;
  *) sed -n 2,4p "$0"; exit 2 ;;
esac
