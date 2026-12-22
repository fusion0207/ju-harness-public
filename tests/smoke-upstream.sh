#!/usr/bin/env bash
# smoke-upstream.sh — 외부 저장소 점검(upstream-check.py)·인수인계 요청 목록(handoff-collect.py --asks) 계약 확인, 네트워크 없음
set -u
JU="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"
pass=0; fail=0; ok(){ echo "  [OK] $1"; pass=$((pass+1)); }; ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
R=$(python3 "$JU/scripts/upstream-check.py" --offline); printf '%s' "$R" | grep -q "bats-core(참고)" && printf '%s' "$R" | grep -q "harness-100(사본)" && ! printf '%s' "$R" | grep -qE "\((보류|금지)\)" && ok "목록 원천 파싱(상태 칸 포함, 쓰지 않는 저장소 없음)" || ng "파싱: $R"
R=$(python3 - "$JU/scripts/upstream-check.py" <<'PY'
import importlib.util, datetime as dt, sys
s = importlib.util.spec_from_file_location("u", sys.argv[1]); u = importlib.util.module_from_spec(s); s.loader.exec_module(u)
f = lambda x: u.month_end_check(dt.date.fromisoformat(x))
print(f("2026-12-25")[0], f("2026-12-18"), f("2026-12-26")[1], f("2027-02-26")[0])
PY
)
[ "$R" = "True (False, datetime.date(2026, 12, 25)) 2027-01-29 True" ] && ok "그달 마지막 금요일 판정·다음 점검일(연말 넘김 포함)" || ng "월말 판정: $R"
cat > "$T/s.jsonl" <<'J'
{"type":"user","timestamp":"2026-12-16T02:00:00Z","message":{"content":"급여 화면 고쳐줘"}}
{"type":"user","timestamp":"2026-12-16T02:01:00Z","message":{"content":"Stop hook feedback: x"}}
{"type":"user","timestamp":"2026-12-16T02:02:00Z","isMeta":true,"message":{"content":"메타"}}
{"type":"user","timestamp":"2026-12-16T02:03:00Z","message":{"content":[{"type":"text","text":"<task-notification>x"}]},"toolUseResult":{"answers":{"어느 쪽?":"A안 (권장)"}}}
J
R=$(python3 "$JU/scripts/handoff-collect.py" --asks --transcript "$T/s.jsonl")
printf '%s' "$R" | grep -q "11:00 요청: 급여 화면 고쳐줘" && printf '%s' "$R" | grep -q "카드 답: 「어느 쪽?」 → A안" && ! printf '%s' "$R" | grep -qE "Stop hook|메타|task-notification" && ok "사용자님 메시지·카드 답만 KST 시각순으로(훅·메타·알림 제외)" || ng "요청 목록: $R"
rm -rf "$T"; echo; echo "결과: PASS $pass · FAIL $fail"; [ "$fail" = 0 ]
