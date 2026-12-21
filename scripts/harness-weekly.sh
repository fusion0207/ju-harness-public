#!/usr/bin/env bash
# harness-weekly.sh — 주간 학습 루프. 매주 금 10:00 KST 권장. 매월 마지막 금요일엔 8절 외부 저장소 점검(upstream-check.py)도 돈다.
#   지표·상시 예산·피드백·평가 노후·규칙 증가를 모아 '개선 후보'를 보고한다. 규칙·훅은 바꾸지 않는다(그림자 모드 —
#   후보는 사용자 승인 뒤에만 반영, rules/harness-enforcement.md '규칙 수명').
#   bash ~/ju-harness-public/scripts/harness-weekly.sh                 보고 출력 + ~/.claude/work-log/weekly/<날짜>.md 저장
#   bash ~/ju-harness-public/scripts/harness-weekly.sh --install-launchd   맥: 매주 금 10:00 자동 실행 등록(LaunchAgent)
set -u
JU="${JU_HARNESS_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
if [ "${1:-}" = "--install-launchd" ]; then
  [ "$(uname)" = Darwin ] || { echo "launchd 는 macOS 전용 — 클라우드는 예약 작업으로 돌린다"; exit 1; }
  P="$HOME/Library/LaunchAgents/com.juharness.weekly.plist"; mkdir -p "$(dirname "$P")" "$HOME/.claude/work-log/weekly"
  cat > "$P" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.juharness.weekly</string>
<key>ProgramArguments</key><array><string>/bin/bash</string><string>$JU/scripts/harness-weekly.sh</string></array>
<key>StartCalendarInterval</key><dict><key>Weekday</key><integer>5</integer><key>Hour</key><integer>10</integer><key>Minute</key><integer>0</integer></dict>
<key>StandardOutPath</key><string>$HOME/.claude/work-log/weekly/launchd.log</string>
<key>StandardErrorPath</key><string>$HOME/.claude/work-log/weekly/launchd.log</string>
</dict></plist>
PL
  launchctl unload "$P" 2>/dev/null; launchctl load "$P" && echo "등록: $P (매주 금 10:00, 맥 현지 시각)"; exit 0
fi
D="$(TZ=Asia/Seoul date +%Y-%m-%d)"; OUT_DIR="$HOME/.claude/work-log/weekly"; mkdir -p "$OUT_DIR"; OUT="$OUT_DIR/$D.md"
{
  echo "# 하네스 주간 점검 — $D (KST)"
  echo "> **무슨 문서** 하네스 주간 학습 루프 보고(운영 지표·상시 예산·피드백·평가·문서 감시·개선 후보). \`harness-weekly.sh\` 가 만든다."
  echo "> **보면 알 수 있는 것** 이번 주 하네스가 실제로 어떻게 돌았고 무엇을 고칠 후보로 올렸는지."
  echo "> **언제 보나** 주간 점검(금 10:00 KST) 뒤 개선 후보를 승인할 때 · **상태** 기록 · **갱신** $D"; echo
  echo "## 1. 운영 지표(최근 7일, 훅 트레이스)"; echo
  python3 "$JU/scripts/harness-metrics.py" --days 7 | sed 1,2d
  echo; echo "### 1-1. 검증(QA) 자원(세션 기록·Codex 실행 기록)"; echo
  python3 "$JU/scripts/harness-qa-usage.py" --days 7 | sed 1,2d || echo "(측정 실패)"
  echo; echo "### 1-2. 임무 원장 — 실제로 일하고 얼마 썼나(팀별 토큰·커밋·줄 수·합동 검토 비용)"; echo
  python3 "$JU/libs/ju_ledger.py" show --days 7 | sed 1,2d || echo "(측정 실패)"
  # 저장소 원장 — 클라우드 세션의 임무는 컨테이너 원장에 없고 저장소 docs/harness/ledger 에만 남는다(git pull 뒤 집계)
  while IFS= read -r R; do   # 프로젝트 목록은 drift 자동 탐색과 같다. 공백 있는 경로도 한 줄 단위로
    [ -n "$R" ] && [ -d "$R/docs/harness/ledger" ] || continue
    echo; echo "#### 저장소 원장 — $(basename "$R")(커밋된 임무 요약)"; echo
    python3 "$JU/libs/ju_ledger.py" show --repo "$R" --days 7 | sed 1,2d || echo "(측정 실패)"
  done < <(printf '%s\n' "$JU"; python3 "$JU/scripts/harness-drift.py" --list 2>/dev/null)
  echo; echo "## 2. 상시 컨텍스트 예산"; echo
  python3 "$JU/scripts/harness-budget.py" 2>&1 | grep -E '^\| 상시|^\s*\[!!\]|^판정' || echo "(측정 실패)"
  echo; echo "## 3. 피드백(같은 팀·유형 2회↑ = 스킬 수정 후보)"; echo
  python3 "$JU/libs/ju_enforce.py" feedback summary 2>&1 | head -20
  echo; echo "## 4. 평가·규칙 변화"; echo
  LAST_EVAL="$(ls "$JU/docs/evals" 2>/dev/null | grep -E '^[0-9]{4}-[0-9]{2}-[0-9]{2}' | sort | tail -1 | cut -c1-10)"
  echo "- 마지막 평가 결과: ${LAST_EVAL:-없음}"
  echo "- 규칙 파일: $(ls "$JU"/rules/*.md | wc -l | tr -d ' ')개 · $(cat "$JU"/rules/*.md | wc -c | tr -d ' ')B"
  echo "- 최근 7일 CHANGELOG 행: $(python3 - "$JU/docs/CHANGELOG.md" <<'PY'
import datetime as dt, re, sys
since = dt.date.today() - dt.timedelta(days=7)
n = 0
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"\|\s*(\d{4}-\d{2}-\d{2})", l)
    if m and dt.date.fromisoformat(m.group(1)) >= since: n += 1
print(n)
PY
)"
  echo; echo "## 5. 프로젝트 문서 복제·어긋남 감시(정본 1곳, harness-drift.py)"; echo
  python3 "$JU/scripts/harness-drift.py" 2>&1 | sed 's/^/    /' || true
  echo; echo "## 6. 개선 후보(그림자 — 사용자 승인 전 반영 금지)"; echo
  python3 - "$JU" "${LAST_EVAL:-}" <<'PY'
import json, subprocess, sys, datetime as dt
ju, last_eval = sys.argv[1], sys.argv[2]
m = json.loads(subprocess.run(["python3", f"{ju}/scripts/harness-metrics.py", "--json"], capture_output=True, text=True).stdout or "{}")
c = []
sp, bl, ret = m.get("spawns", {}), m.get("blocks", {}), m.get("returns", {})
if sp.get("brief_over"): c.append(f"브리프 상한 초과 {sp['brief_over']}건 — 2주 연속이면 JU_BRIEF_MODE=enforce 전환 검토")
if sp.get("untyped"): c.append(f"역할 파일 없는 소환 {sp['untyped']}건 — 클라우드 cloud-setup 실행 여부·팀 역할 파일 누락 점검")
if ret.get("ack"): c.append(f"실질 산출 없는 반환 {ret['ack']}건 — 해당 자리 역할 파일의 반환 형식 보강")
try:
    dr = subprocess.run(["python3", f"{ju}/scripts/harness-drift.py"], capture_output=True, text=True)
    if dr.returncode: c.append("프로젝트 문서에 하네스 규칙 복제·옛 문장·끊긴 참조 — 위 5절 목록을 원천 한 줄로 정리")
except Exception: pass
try:
    dh = subprocess.run(["python3", f"{ju}/scripts/doc-header-check.py", "--with-projects", "--summary"], capture_output=True, text=True)
    if dh.returncode: c.append("문서 머리말 누락 — 아래 7절 저장소별 건수. 새 문서는 바로, 예전 문서는 고칠 때 머리말을 단다(rules/doc-header.md)")
except Exception: pass
if m.get("unreturned"): c.append(f"미반환 {m['unreturned']}건 — 시간 예산·수집 마감 운용 점검")
if bl.get("lead_bypass_after_block") or bl.get("gate_bypass_after_blocks"): c.append("차단 후 우회 발생 — 원인(등급 과대·게이트 미실행) 확인")
if bl.get("jr_bypass_after_block"): c.append(f"합동 검토 차단 후 우회 {bl['jr_bypass_after_block']}건(차단 {bl.get('jr_block', 0)}) — 오판(팀 칸 과다 기재)인지 합의 누락인지 원장 행으로 확인")
try:
    jr = (json.loads(subprocess.run(["python3", f"{ju}/libs/ju_ledger.py", "show", "--days", "7", "--json"], capture_output=True, text=True).stdout or "{}").get("summary") or {}).get("jr") or {}
    if jr.get("missed"): c.append(f"합동 검토 조건 충족인데 미실시 {jr['missed']}건 — 여는 조건이 넓은지, 접수 때 놓쳤는지 원장 행으로 확인")
    if jr.get("held"): c.append(f"합동 검토 {jr['held']}건 · 의견서 비용 {jr.get('tok', 0):,} 토큰(실시 임무의 {jr.get('pct_of_held')}%) · 합의 뒤 방향 변경 {jr.get('changed', 0)}건 — 2주 누적 뒤 '여는 조건' 조정")
except Exception: pass
mi = m.get("missions", {})
if mi.get("by_grade", {}).get("M") and not mi.get("lite"): c.append("M 임무 중 경량 경로 0건 — 비용 관문 Q1~Q4 적용 여부 점검")
try:
    if not last_eval or (dt.date.today() - dt.date.fromisoformat(last_eval)).days > 14: c.append(f"평가 {last_eval or '기록 없음'} 이후 14일↑ — harness-eval.sh 재실행")
except Exception: pass
print("\n".join(f"- {x}" for x in c) if c else "- 없음(이번 주 변경 제안 없음 — 규칙을 늘리지 않는다)")
PY
  echo; echo "## 7. 문서 머리말(rules/doc-header.md — 제목 아래 무슨 문서·보면 알 수 있는 것)"; echo
  python3 "$JU/scripts/doc-header-check.py" --with-projects --summary 2>&1 | sed 's/^/    /' || true
  # 8. 외부 저장소 점검 — 그달 마지막 금요일(KST)에만. 강제 JU_UPSTREAM_FORCE=1
  echo; echo "## 8. 참고 외부 저장소 업데이트(매월 마지막 금요일 — docs/upstream-sources.md)"; echo
  if [ "${JU_UPSTREAM_FORCE:-0}" = 1 ] || python3 "$JU/scripts/upstream-check.py" --is-month-end >/dev/null 2>&1; then
    python3 "$JU/scripts/upstream-check.py" 2>&1 | sed 1,2d || echo "(점검 실패)"
    echo; echo "- 검토 필요 항목은 사용자에게 반영 여부를 묻는 개선 후보로 올린다(그림자 — 승인 전 반영 금지)."
  else
    echo "- 이번 주는 건너뜀 — $(python3 "$JU/scripts/upstream-check.py" --is-month-end 2>/dev/null)"
  fi
} > "$OUT"
cat "$OUT"; echo; echo "저장: $OUT"
