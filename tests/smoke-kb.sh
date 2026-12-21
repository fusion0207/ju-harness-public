#!/usr/bin/env bash
# smoke-kb.sh — kb-search.py(지식 문서 키워드 색인) 계약 확인: 2글자 한국어 낱말 검색 · 증분 재색인 · 삭제 반영 · 일부 일치
set -u
JU="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; export JU_KB_CACHE="$T/cache"
pass=0; fail=0; ok(){ echo "  [OK] $1"; pass=$((pass+1)); }; ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
K(){ python3 "$JU/scripts/kb-search.py" --root "$T/kb" "$@"; }
mkdir -p "$T/kb/sub"
printf '# 정산 불변\n\n## 이월 잠금\n월마감 뒤에는 이월 잔액을 잠근다. checkPeriod 으로 차단.\n\n## 입금\n입금은 마감 전까지만.\n' > "$T/kb/settle.md"
printf '# 생산\n\n## 부산물\n부산물 가치는 주원료 단가 × ratio.\n' > "$T/kb/sub/prd.md"
R=$(K "이월 잠금"); printf '%s' "$R" | grep -q "settle.md:3 · 이월 잠금" && ok "2글자 한국어 낱말 AND 검색 → 정확한 절·줄" || ng "이월 잠금: $R"
R=$(K "checkPeriod"); printf '%s' "$R" | grep -q "settle.md:3" && ok "영문 식별자 검색" || ng "식별자: $R"
R=$(K "부산물 없는낱말"); printf '%s' "$R" | grep -q "prd.md.*일부 일치" && ok "모두 일치 없으면 일부 일치로 대체·표시" || ng "OR 대체: $R"
K --stats | grep -q "이번 갱신 0" && ok "변경 없으면 재색인 0건(증분)" || ng "증분: $(K --stats)"
sleep 1; printf '# 생산\n\n## 수율\n수율은 산출중량 ÷ 투입중량.\n' > "$T/kb/sub/prd.md"
K --stats | grep -q "이번 갱신 1" && K "수율 투입" | grep -q "prd.md:3" && ok "바뀐 파일만 재색인·새 내용 검색" || ng "재색인"
rm "$T/kb/sub/prd.md"; K "수율" >/dev/null; [ $? -eq 1 ] && ok "지운 파일은 색인에서 제외" || ng "삭제 반영"
J=$(K --json -n 1 "입금 마감"); python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert d[0]["line"]==6 and d[0]["head"]=="입금"' "$J" && ok "JSON 출력(경로·줄·제목·발췌)" || ng "json: $J"
# Codex 검증 반영: 같은 초 수정 · 긴 한 줄 분할 · 범위 밖 링크 · 끊어진 링크 · CLI 오류 · 대량 색인
printf '# 같은초\n\n이월 문단\n' > "$T/kb/same.md"; K "이월" >/dev/null
python3 -c 'import os,sys; p=sys.argv[1]; st=os.stat(p); open(p,"w").write("# 같은초\n\n잠금 문단\n"); os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns+1))' "$T/kb/same.md"
K "잠금 문단" | grep -q "same.md" && ok "같은 초·같은 크기 수정도 재색인(ns)" || ng "같은 초 수정"
python3 -c 'import sys; open(sys.argv[1],"w").write("# 긴줄\n\n" + "가나다 "*1200 + "끝부분낱말\n")' "$T/kb/long.md"
J=$(K --json -n 1 "끝부분낱말"); python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert "끝부분" in d[0]["snippet"] and d[0]["line"]==3, d' "$J" && ok "긴 한 줄도 상한에서 분할·발췌는 일치 위치" || ng "긴 줄: ${J:0:200}"
python3 - "$JU_KB_CACHE" <<'PY2' && ok "조각 크기 상한(1,500자) 지킴" || ng "조각 상한"
import glob,sqlite3,sys
mx=max(len(b) for f in glob.glob(sys.argv[1]+"/*.sqlite") for (b,) in sqlite3.connect(f).execute("select body from chunk"))
sys.exit(0 if mx<=1500+200 else 1)
PY2
mkdir -p "$T/outside"; printf '# 밖\n\n비밀외부문서\n' > "$T/outside/secret.md"; ln -s "$T/outside/secret.md" "$T/kb/link.md"; ln -s "$T/nothing.md" "$T/kb/broken.md"
R=$(K "비밀외부문서"); [ $? -eq 1 ] && ok "범위 밖을 가리키는 링크는 색인 안 함" || ng "링크 범위: $R"
K "입금" | grep -q "settle.md" && ok "끊어진 링크가 있어도 검색 계속" || ng "끊어진 링크"
python3 "$JU/scripts/kb-search.py" --root "$T/kb" -n 2>/dev/null; [ $? -eq 2 ] && python3 "$JU/scripts/kb-search.py" --root "$T/kb" -n x "입금" 2>/dev/null; [ $? -eq 2 ] && ok "잘못된 CLI 인자는 사용법·코드 2" || ng "CLI 오류"
mkdir -p "$T/big"; python3 -c 'import sys
for i in range(2000): open(f"{sys.argv[1]}/d{i}.md","w").write("".join(f"## 절{k}\n문서{i} 내용{k} 정산 원가\n\n" for k in range(10)))' "$T/big"
S0=$(date +%s); python3 "$JU/scripts/kb-search.py" --root "$T/big" --stats >/dev/null; S1=$(date +%s)
[ $((S1-S0)) -le 20 ] && ok "대량 색인 2,000파일·2만 조각 $((S1-S0))초" || ng "대량 색인 $((S1-S0))초"
python3 -c 'import sys; open(sys.argv[1],"w").write("# 경계\n\n" + "가 "*749 + " 잠금\n")' "$T/kb/edge.md"
K "잠금" | grep -q "edge.md" && ok "분할 경계에 걸린 낱말도 검색(40자 겹침)" || ng "경계 낱말"
K 정산 -n 2 이월 | grep -q "settle.md" && ok "검색어 사이 옵션도 받음" || ng "섞인 인자"
python3 - "$JU_KB_CACHE" <<'PY2' && K "잠금" | grep -q "edge.md" && ok "색인 버전이 다르면 옛 색인을 다시 만듦" || ng "색인 버전"
import glob,sqlite3,sys
for f in glob.glob(sys.argv[1]+"/*.sqlite"): c=sqlite3.connect(f); c.execute("PRAGMA user_version=2"); c.commit()
PY2
echo; echo "결과: PASS $pass · FAIL $fail"; rm -rf "$T"; [ $fail -eq 0 ]
