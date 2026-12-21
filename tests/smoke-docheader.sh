#!/usr/bin/env bash
# smoke-docheader.sh — doc-header-check.py(문서 제목 아래 머리말 검사) 계약
set -u
JU="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; export JU_HARNESS_DIR="$JU"
pass=0; fail=0; ok(){ echo "  [OK] $1"; pass=$((pass+1)); }; ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
C(){ python3 "$JU/scripts/doc-header-check.py" "$@"; }
HD='> **무슨 문서** 시험 문서.
> **보면 알 수 있는 것** 시험 결과.
> **언제 보나** 시험할 때 · **상태** 현행 · **갱신** 2026-10-27'
R="$T/repo"; mkdir -p "$R/docs" "$R/rules" "$R/scripts" "$R/x/_workspace" "$R/vendor" "$R/.github" "$R/shelf"
git -C "$R" init -q
printf '# 좋은 문서\n%s\n\n본문\n' "$HD" > "$R/docs/good.md"
printf -- '---\npaths:\n  - "**/*.md"\n---\n# 경로 규칙\n%s\n' "$HD" > "$R/rules/cond.md"
C "$R" >/dev/null && ok "머리말 갖춘 문서·frontmatter 뒤 머리말 통과" || ng "깨끗한 저장소 오탐: $(C "$R")"

printf -- '---\nname: s\ndescription: 설명이 머리말 역할\n---\n# 스킬\n' > "$R/docs/SKILLISH.md"
printf '# 지시\n본문\n' > "$R/CLAUDE.md"; printf '# 지시\n' > "$R/AGENTS.md"
printf '<!-- Source: github.com/x (MIT) -->\n# Vendored\n' > "$R/docs/vendored.md"
printf '# 작업\n' > "$R/x/_workspace/a.md"; printf '# 외부\n' > "$R/vendor/a.md"; printf '# 서식\n' > "$R/.github/PULL_REQUEST_TEMPLATE.md"
printf '# 서가\n' > "$R/shelf/a.md"; printf 'shelf/   # 외부 원문\n' > "$R/.doc-header-ignore"
printf 'ignored.md\n' > "$R/.gitignore"; printf '# 무시\n' > "$R/ignored.md"
printf '# 상시 규칙\n- 행동\n' > "$R/rules/always.md"
printf 'for r in always cond; do ln -sfn "$H/rules/$r.md" "$HOME/.claude/rules/$r.md"; done\n' > "$R/scripts/cloud-setup.sh"
OUT=$(C "$R"); rc=$?
[ $rc -eq 0 ] && ok "예외 9종(description·CLAUDE/AGENTS·Source 표기·_workspace·vendor·.github·무시 목록·gitignore·상시 규칙) 건너뜀" || ng "예외 오탐 rc=$rc: $OUT"
printf '%s' "$OUT" | grep -q '상시 로드 규칙 1' && ok "상시 규칙은 paths: 있는 것(cond)을 빼고 1건" || ng "상시 규칙 판정: $OUT"

printf '# 머리말 없음\n\n본문\n' > "$R/docs/none.md"
printf '# 항목 빠짐\n> **무슨 문서** a\n> **상태** 현행 · **갱신** 2026-10-27\n' > "$R/docs/part.md"
printf '# 상태 이상\n%s\n' "$(printf '%s' "$HD" | sed 's/현행/진행중/')" > "$R/docs/state.md"
printf '# 보관 원천 없음\n%s\n' "$(printf '%s' "$HD" | sed 's/현행/보관/')" > "$R/docs/arch.md"
printf '# 날짜 이상\n%s\n' "$(printf '%s' "$HD" | sed 's/2026-10-27/10월 27일/')" > "$R/docs/date.md"
printf '본문만\n' > "$R/docs/notitle.md"
printf '# 빈 줄 뒤\n\n%s\n' "$HD" > "$R/docs/gap.md"
OUT=$(C "$R"); rc=$?
[ $rc -eq 1 ] && ok "누락 있으면 종료 코드 1" || ng "rc=$rc"
for k in "none.md — 머리말 없음" "part.md — 항목 누락: 보면 알 수 있는 것·언제 보나" "state.md — 상태 값" "arch.md — 보관인데" "date.md — 갱신 날짜" "notitle.md — 제목" "gap.md — 머리말 없음"; do
  printf '%s' "$OUT" | grep -q "$k" && ok "검출: $k" || ng "미검출: $k — $OUT"; done
printf '# 보관 원천 있음\n%s\n> **지금 원천** `docs/good.md`\n' "$(printf '%s' "$HD" | sed 's/현행/보관/')" > "$R/docs/arch.md"
C "$R" | grep -q 'arch.md' && ng "보관+지금 원천 오탐" || ok "보관 + 지금 원천이면 통과"
N=$(C "$R" --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["missing_total"], len(d["results"][0]["missing"]))')
[ "$N" = "6 6" ] && ok "--json: missing_total·목록 일치(6)" || ng "--json: $N"
C "$R" "$R" --summary | grep -q '저장소 2곳' && ok "여러 저장소 인자·--summary" || ng "여러 저장소"
NG=$(cd "$T" && mkdir -p plain && printf '# 깃 아님\n' > plain/a.md && C plain | grep -c '머리말 없음')
[ "$NG" = 1 ] && ok "git 저장소가 아니어도 폴더 순회로 검사" || ng "비 git: $NG"
K="$T/kr"; mkdir -p "$K" && git -C "$K" init -q && printf '# 머리말 없는 한글 문서\n본문\n' > "$K/문서.md" && git -C "$K" add -A
KN=$(C "$K" --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["missing_total"])')
[ "$KN" = 1 ] && ok "한글 파일 이름(git core.quotePath)도 검사 — 누락 1" || ng "한글 파일 이름 누락 검출 실패: $KN"
C "$JU" >/dev/null && ok "ju-harness-public 자체 누락 0(회귀)" || ng "ju-harness-public 누락: $(C "$JU" | grep '\[누락\]' | head -5)"
mkdir -p "$T/gen"; python3 - "$JU" "$T/gen/ORG.md" <<'PY'
import importlib.util, sys
s = importlib.util.spec_from_file_location("org", sys.argv[1] + "/scripts/harness-org.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
open(sys.argv[2], "w", encoding="utf-8").write(m.build("2026-10-27"))
PY
C "$T/gen" >/dev/null && ok "조직표 생성기(harness-org.py) 출력이 머리말 검사 통과" || ng "생성기 머리말: $(C "$T/gen")"
echo; echo "결과: PASS $pass · FAIL $fail"; rm -rf "$T"; [ $fail -eq 0 ]
