#!/bin/bash
# 하네스 구조 검증: frontmatter · 이름 일치 · 모델 · 크기 · 교차 참조 · commands 부재
cd "$(dirname "$0")/.." || exit 1
fail=0
echo "== agents =="
for f in agents/*.md; do
  n=$(basename "$f" .md)
  fm_name=$(awk '/^---$/{c++; next} c==1 && /^name:/{sub(/^name:[ ]*/,""); gsub(/"/,""); print; exit}' "$f")
  desc=$(awk '/^---$/{c++; next} c==1 && /^description:/{print "y"; exit}' "$f")
  model=$(awk '/^---$/{c++; next} c==1 && /^model:/{sub(/^model:[ ]*/,""); print; exit}' "$f")
  lines=$(wc -l < "$f")
  st="OK"
  [ "$fm_name" != "$n" ] && { st="NAME_MISMATCH($fm_name)"; fail=1; }
  [ -z "$desc" ] && { st="$st NO_DESC"; fail=1; }
  case "$model" in fable|opus|sonnet) ;; *) st="$st MODEL=$model"; fail=1;; esac
  case "$n" in chief-*) ;; *) for sec in "핵심 역할" "작업 원칙" "에러 핸들링" "재호출"; do
    grep -q "$sec" "$f" || { st="$st MISSING[$sec]"; fail=1; }
  done;; esac
  printf "%-26s %4d lines  %s\n" "$n" "$lines" "$st"
done
echo "== skills =="
for d in skills/*/; do
  n=$(basename "$d"); f="$d/SKILL.md"
  [ -f "$f" ] || { echo "$n: NO SKILL.md"; fail=1; continue; }
  fm_name=$(awk '/^---$/{c++; next} c==1 && /^name:/{sub(/^name:[ ]*/,""); gsub(/"/,""); print; exit}' "$f")
  desc=$(awk '/^---$/{c++; next} c==1 && /^description:/{print "y"; exit}' "$f")
  lines=$(wc -l < "$f")
  st="OK"
  [ "$fm_name" != "$n" ] && { st="NAME_MISMATCH($fm_name)"; fail=1; }
  [ -z "$desc" ] && { st="$st NO_DESC"; fail=1; }
  [ "$lines" -gt 500 ] && { st="$st OVER_500"; fail=1; }
  refs=$(ls "$d/references" 2>/dev/null | tr '\n' ' ')
  printf "%-30s %4d lines  %s  %s\n" "$n" "$lines" "$st" "${refs:+refs: $refs}"
done
echo "== orchestrator cross-refs =="
for o in research-team webdev-pipeline audit-team datapipe-team campaign-team strategy-team design-team youtube-team cost-team ops-team lib-team; do
  grep -q "## 조직 내 위치" "skills/$o/SKILL.md" || { echo "$o: missing 조직 내 위치"; fail=1; }
  f="skills/$o/SKILL.md"; [ -f "$f" ] || { echo "$o: MISSING"; fail=1; continue; }
  for sec in "Phase 0" "실행 모드" "실행 환경 판별" "최종 게이트" "에러 핸들링" "테스트 시나리오" "피드백"; do
    grep -q "$sec" "$f" || { echo "$o: missing section [$sec]"; fail=1; }
  done
  grep -q 'model: "\(fable\|opus\|sonnet\)"' "$f" || { echo "$o: no model in Agent calls"; fail=1; }
  for kw in 다시 수정 보완 업데이트; do
    awk '/^---$/{c++; next} c==1' "$f" | grep -q "$kw" || echo "$o: description lacks follow-up keyword [$kw]"
  done
  # 참조 에이전트 존재 확인
  for a in $(grep -oE 'subagent_type: *"[a-z-]+"' "$f" | grep -oE '"[a-z-]+"' | tr -d '"' | sort -u); do
    [ -f "agents/$a.md" ] || { echo "$o: references missing agent $a"; fail=1; }
  done
done
echo "== 서브에이전트 산출 파일명(본체 차단 규칙) =="
# Claude Code 본체는 서브에이전트의 Write 대상 파일명이 ^(REPORT|SUMMARY|FINDINGS|ANALYSIS).*\.md$ 이면 막는다
bad=$(grep -rniE '(^|[^A-Za-z0-9_-])(report|summary|findings|analysis)[A-Za-z0-9_.-]*\.md' agents skills 2>/dev/null \
  | grep -vE 'references/description-|이전 실행은|codex-review|harness-verify' \
  | sed -E 's/(report|summary|findings|analysis)-(writer|analyst|automator|writing)//Ig' \
  | grep -iE '(^|[^A-Za-z0-9_-])(report|summary|findings|analysis)[A-Za-z0-9_.-]*\.md' | cut -c1-160)
[ -n "$bad" ] && { echo "$bad" | sed 's/^/BLOCKED_NAME: /'; fail=1; } || echo "OK"
echo "== commands dir =="; [ -d .claude/commands ] && { echo "EXISTS (should not)"; fail=1; } || echo "absent OK"
echo "== agent name uniqueness =="; ls agents | sed 's/.md$//' | sort | uniq -d | sed 's/^/DUP: /'
echo "RESULT: $([ $fail -eq 0 ] && echo PASS || echo FAIL)"
