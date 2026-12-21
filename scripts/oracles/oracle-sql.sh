#!/usr/bin/env bash
# oracle-sql.sh — SQL/DDL 정적 검사 (datapipe-team 결정적 오라클).
#   설계 문서(design.md)의 ```sql 블록과 *.sql 파일을 뽑아 sqlfluff(있으면) 로 lint 하고, 없으면 최소 규칙(파괴적 DDL·비-additive 변경·세미콜론)만 본다.
#   bash oracle-sql.sh <design.md|*.sql|디렉터리>... [--dialect postgres] [--out _workspace/03_oracle_sql.md]
#   종료코드: 0 문제 없음 · 1 문제 있음 · 2 입력 오류
set -u
DIALECT=postgres; OUT=""; IN=()
while [ $# -gt 0 ]; do case "$1" in --dialect) DIALECT="$2"; shift 2;; --out) OUT="$2"; shift 2;; *) IN+=("$1"); shift;; esac; done
[ ${#IN[@]} -gt 0 ] || { sed -n 2,6p "$0"; exit 2; }
T="$(mktemp -d)"
python3 - "$T" "${IN[@]}" <<'PY'
import re, sys, os
T, ins = sys.argv[1], sys.argv[2:]
n = 0
def put(name, text):
    global n; n += 1
    open(os.path.join(T, f"{n:03d}_{name}"), "w", encoding="utf-8").write(text)
for p in ins:
    if os.path.isdir(p):
        for root, _, fs in os.walk(p):
            for f in fs:
                if f.endswith(".sql"): put(f, open(os.path.join(root, f), encoding="utf-8", errors="ignore").read())
    elif p.endswith(".sql"): put(os.path.basename(p), open(p, encoding="utf-8", errors="ignore").read())
    elif p.endswith(".md"):
        s = open(p, encoding="utf-8", errors="ignore").read()
        for i, m in enumerate(re.finditer(r"```(?:sql|postgresql|psql)\s*\n(.*?)```", s, re.S | re.I), 1):
            put(f"{os.path.basename(p)}.block{i}.sql", m.group(1))
PY
n=$(ls "$T" | wc -l | tr -d ' ')
if command -v sqlfluff >/dev/null 2>&1 && [ "$n" != 0 ]; then
  LINT="$(sqlfluff lint --dialect "$DIALECT" "$T" 2>&1)"; LRC=$?
  REPORT="$(printf '# SQL 정적 검사 — 입력 %s개 (dialect %s)\n\n도구: sqlfluff\n\n```\n%s\n```\n' "$n" "$DIALECT" "$LINT")"; ISSUES=$([ $LRC -ne 0 ] && echo 1 || echo 0)
else
  REPORT="$(python3 - "$T" "$n" "$DIALECT" <<'PY'
import os, re, sys
T, n, d = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for f in sorted(os.listdir(T)):
    s = open(os.path.join(T, f), encoding="utf-8", errors="ignore").read(); low = s.lower()
    for m in re.finditer(r"\b(drop\s+(?:table|database|schema)|truncate)\b[^\n;]*", low): rows.append((f, "파괴적 DDL", m.group(0).strip()[:80]))
    for m in re.finditer(r"alter\s+table[^\n;]*?(drop\s+column|alter\s+column[^\n;]*?type)[^\n;]*", low): rows.append((f, "비-additive 변경", m.group(0).strip()[:80] + " — 롤백 계획 필수"))
    if re.search(r"\b(create|alter|insert|update|delete|select)\b", low) and ";" not in s: rows.append((f, "세미콜론 없음", "문장 종결자 누락"))
    for m in re.finditer(r"\bcreate\s+table\s+(\w+)\s*\(([^;]*?)\)", low, re.S):
        body = m.group(2)
        if "primary key" not in body and " id " not in body and "_id" not in body: rows.append((f, "PK 없음", f"테이블 {m.group(1)}: primary key 미지정"))
print(f"# SQL 정적 검사 — 입력 {n}개 (dialect {d})\n")
print("도구: sqlfluff 미설치(`pip install sqlfluff` 권장) — 최소 규칙만 적용\n" if n != "0" else "SQL 블록/파일을 찾지 못했다 — design.md 에 ```sql 블록으로 DDL 을 적으면 측정된다.\n")
print(f"문제 {len(rows)}건\n")
if rows:
    print("| 파일 | 규칙 | 내용 |\n|---|---|---|")
    for r in rows: print(f"| {r[0]} | {r[1]} | {r[2].replace('|','/')} |")
print("\n규칙: 파괴적 DDL·비-additive 변경은 설계 문서에 롤백 절이 있어야 하고(XL), lint 오류는 LLM 검증 전에 설계자가 고친다.")
sys.exit(1 if rows else 0)
PY
)"; ISSUES=$?
fi
if [ -n "$OUT" ]; then mkdir -p "$(dirname "$OUT")"; printf '%s\n' "$REPORT" > "$OUT"; echo "[oracle-sql] $OUT · 입력 $n · 문제 $ISSUES"; else printf '%s\n' "$REPORT"; fi
rm -rf "$T"; exit $ISSUES
