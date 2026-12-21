#!/bin/bash
# loop-detection.sh — PostToolUse hook (Edit|Write|MultiEdit)
# 같은 파일을 한 세션에서 반복 수정하면(5회·10회) 접근을 재고하라고 컨텍스트에 알린다.
#   변경: ① 상태 파일을 /tmp 고정 경로 → ~/.claude/cache/loop-detect/<session>.jsonl (0600, 심볼릭 링크 거부)
#         ② 경로를 셸 문자열로 JSON에 끼워 넣던 것(원본 :55/:60)을 python json 처리로 교체 (따옴표·백슬래시 경로 안전)
#         ③ MultiEdit 포함, 임계값 env로 조정 (JU_LOOP_WARN=5 JU_LOOP_ALERT=10), 끄기 JU_LOOP_DETECT_DISABLED=1
# 항상 exit 0 (fail-open).
set -uo pipefail
[ "${JU_LOOP_DETECT_DISABLED:-}" = "1" ] && exit 0

INPUT="$(cat 2>/dev/null || true)"
[ -n "$INPUT" ] || exit 0

STATE_DIR="${JU_LOOP_STATE_DIR:-$HOME/.claude/cache/loop-detect}"
WARN="${JU_LOOP_WARN:-5}"
ALERT="${JU_LOOP_ALERT:-10}"

JU_LOOP_STATE_DIR="$STATE_DIR" JU_LOOP_WARN="$WARN" JU_LOOP_ALERT="$ALERT" \
python3 - "$INPUT" <<'PY' 2>/dev/null || true
import json, os, re, sys, datetime

raw = sys.argv[1]
try:
    d = json.loads(raw)
except Exception:
    sys.exit(0)

tool = d.get("tool_name") or ""
if tool not in ("Edit", "Write", "MultiEdit"):
    sys.exit(0)
fp = (d.get("tool_input") or {}).get("file_path") or ""
if not fp:
    sys.exit(0)

sid = d.get("session_id") or os.environ.get("CLAUDE_SESSION_ID") or datetime.date.today().strftime("%Y%m%d")
sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(sid))[:80]

state_dir = os.environ["JU_LOOP_STATE_DIR"]
try:
    os.makedirs(state_dir, mode=0o700, exist_ok=True)
except OSError:
    sys.exit(0)
track = os.path.join(state_dir, f"{sid}.jsonl")
if os.path.islink(track):
    sys.exit(0)

count = 0
try:
    with open(track, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                if json.loads(line).get("file") == fp:
                    count += 1
            except Exception:
                continue
except FileNotFoundError:
    pass
except OSError:
    sys.exit(0)

try:
    fd = os.open(track, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps({"file": fp, "ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "tool": tool}, ensure_ascii=False) + "\n")
except OSError:
    sys.exit(0)
count += 1

warn = int(os.environ.get("JU_LOOP_WARN", "5"))
alert = int(os.environ.get("JU_LOOP_ALERT", "10"))
base = os.path.basename(fp)
msg = ""
if count >= alert:
    msg = (f"[Loop Detection] '{base}' 파일을 이 세션에서 {count}회 수정했다 — 둠 루프 가능성. "
           "권장: (1) git diff로 실제 변경을 확인 (2) 원인이 다른 파일에 있는지 본다 (3) 접근 자체를 다시 설계한다. "
           "chief 편제라면 팀장이 실장에게 보고하고 지시를 받는다.")
elif count >= warn:
    msg = f"[Loop Detection] '{base}' 파일을 {count}회 수정 중이다. 같은 파일을 반복 고치고 있다 — 다른 접근을 고려하라."
if msg:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}, ensure_ascii=False))
PY
exit 0
