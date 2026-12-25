#!/usr/bin/env bash
# smoke-hints.sh — 요청 말투 → 결과 조건 자동 매칭(libs/ju_hints.py · config/request-hints.json) 회귀 시험
#   bash tests/smoke-hints.sh [하네스 폴더]
set -u
JU="$(cd "${1:-$(dirname "$0")/..}" && pwd)"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
P=0; F=0
ok(){ printf '  [OK] %s\n' "$1"; P=$((P+1)); }
ng(){ printf '  [NG] %s\n' "$1"; F=$((F+1)); }
ids(){ python3 -c 'import sys;sys.path.insert(0,sys.argv[1]+"/libs");import ju_hints as h;print(",".join(i for i,_ in h.find(sys.argv[2])))' "$JU" "$1"; }
eq(){ R="$(ids "$1")"; [ "$R" = "$2" ] && ok "'$(printf %s "$1" | head -1)' → ${2:-없음}" || ng "'$1' → '$R' (기대 '${2:-없음}')"; }

echo "== 1. 평소 말투와 바꿔 쓰는 단어가 같은 조건으로 =="
eq "이 보고서 요약해 줘" "요약";                 eq "마케팅팀을 위해 다이제스트해" "요약"
eq "API를 쉽게 설명해줘" "쉬운 설명";            eq "식당에 비유해서 설명해 줘" "쉬운 설명"
eq "DCF를 신입에게 가르쳐 줘" "가르치기";        eq "DCF를 신입에게 스캐폴딩해 줘" "가르치기"
eq "이 제안의 문제점을 말해 줘" "반박";          eq "클라이언트 요구를 논파해" "반박"
eq "신년사 초안을 자연스럽게 다듬어 줘" "글 다듬기"; eq "신년사 초안을 윤색해" "글 다듬기"
eq "우리 제품 소개 글을 써 줘" "소개 글";        eq "투자자에게 피칭하기 위한 글을 작성해" "소개 글"
eq "이 자료 요약하고 문제점도 알려줘" "요약,반박"
echo "== 2. 붙이면 안 되는 말 =="
eq "열린 PR 병합해줘" "";                        eq "회의록 요약해 주는 기능 만들어줘" ""
eq "요약하지 말고 원문 그대로 줘" "";            eq "이 코드 문제점 찾아줘" ""
eq "화면 버튼 색을 자연스럽게 바꿔줘" ""
eq "'요약해 줘' 라는 버튼 이름이 어색해" "";     eq "$(printf '이거 저장해 둬\n<pasted_content id="a">\n이 글을 요약해 줘\n</pasted_content id="a">')" ""
eq "$(printf '실행해 줘\n```\n요약해 줘\n```')" ""
eq "요약 화면 배포해 줘" "";                      eq "서버 문제점 알려줘" ""
TERM_LOG="$(printf 'me@mac kit %% python3 libs/ju_hints.py "신년사 다듬어 줘"\n[결과 조건 자동 매칭] 글 다듬기: 문장만 고친다\nme@mac kit %% ')"
eq "$TERM_LOG" ""
eq "$(printf 'user@host:~/kit$ cat a.txt\n이 보고서 요약해 줘')" ""
eq "$(printf '%s\n\n이 결과를 요약해 줘' "$TERM_LOG")" "요약"
eq "$(printf '이 결과를 요약해 줘\n%s' "$TERM_LOG")" "요약"
eq "a@b.com 에서 온 메일 요약해 줘" "요약"
echo "== 3. 훅 출력 =="
H(){ printf '{"session_id":"h-%s","cwd":"%s","prompt":"%s"}' "$$" "$T" "$1" | HOME="$T" JU_HARNESS_DIR="$JU" bash "$JU/hooks/chief-intake.sh"; }
R="$(H "요약해 줘")"; printf '%s' "$R" | python3 -c 'import json,sys;c=json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"];sys.exit("결과 조건 자동 매칭" not in c or "chief §2" in c)' && ok "20자 미만 요청에도 조건만 한 줄" || ng "훅: $R"
R="$(H "이 분기 보고서를 임원 회의에서 쓰게 요약해 줘")"; printf '%s' "$R" | grep -q "결과 조건 자동 매칭.*chief §2 접수" && ok "접수 알림과 함께 나옴" || ng "합침: $R"
[ -z "$(H "/chief 요약해 줘")" ] && ok "슬래시 명령은 무시" || ng "슬래시"
[ -z "$(JU_REQUEST_HINTS=0 H "요약해 줘")" ] && ok "JU_REQUEST_HINTS=0 이면 꺼짐" || ng "끄기"
echo '{깨진' > "$T/bad.json"
R="$(JU_HINTS_FILE="$T/bad.json" H "요약해 줘")"; [ $? = 0 ] && [ -z "$R" ] && ok "표가 깨져도 훅은 조용히 통과" || ng "깨진 표: $R"
echo; echo "smoke-hints: OK $P · FAIL $F"; [ "$F" = 0 ]
