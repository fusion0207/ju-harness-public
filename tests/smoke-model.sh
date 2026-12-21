#!/usr/bin/env bash
# smoke-model.sh — model-rollout.py(자리별 모델 전환) 계약: 현황·미리보기·승인 없으면 미적용·적용·중복 적용 차단·실패 시 전부 원복·복원·점검(가짜 claude)·폴백 껍데기
set -u
SRC="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; J="$T/ju"; mkdir -p "$J/agents" "$J/scripts" "$J/docs"
cp "$SRC/scripts/model-rollout.py" "$SRC/scripts/harness-fallback.sh" "$J/scripts/"
export JU_HARNESS_DIR="$J"
pass=0; fail=0; ok(){ echo "  [OK] $1"; pass=$((pass+1)); }; ng(){ echo "  [NG] $1"; fail=$((fail+1)); }
for n in a-lead b-crew c-crew; do printf -- '---\nname: %s\nmodel: opus\n---\n본문 model: opus 는 바꾸지 않는다\n' "$n" > "$J/agents/$n.md"; done
for n in v1 v2; do printf -- '---\nname: %s\nmodel: fable\n---\nmodel: fable\n본문\n' "$n" > "$J/agents/$n.md"; done
cp "$J/agents/v1.md" "$T/v1.orig"
M(){ python3 "$J/scripts/model-rollout.py" "$@"; }
M inventory | grep -q "opus 3 · fable 2" && ok "현황: 모델별 개수" || ng "현황: $(M inventory)"
M plan fable claude-opus-5-5 | grep -q "2자리" && ok "미리보기: 대상 2자리(파일 그대로)" || ng "미리보기"
M apply fable claude-opus-5-5 >/dev/null; [ $? -eq 3 ] && grep -q "^model: fable" "$J/agents/v1.md" && ok "--yes 없으면 미적용" || ng "승인 없이 적용됨"
M apply fable claude-opus-5-5 --yes --temp --note "시험" >/dev/null && grep -q "^model: claude-opus-5-5" "$J/agents/v1.md" && grep -q "^model: claude-opus-5-5" "$J/agents/v2.md" && ok "적용: 머리말 model 만 변경" || ng "적용"
[ "$(sed -n 5p "$J/agents/v1.md")" = "model: fable" ] && ok "변경 대상의 본문 model: 줄은 그대로" || ng "본문 변경"
M status | grep -q "임시 운영 중" && ok "상태: 임시 운영 표시" || ng "상태"
M apply opus sonnet --yes >/dev/null; [ $? -eq 2 ] && ok "복원 전 다른 적용은 막음" || ng "중복 적용"
M restore >/dev/null && cmp -s "$J/agents/v1.md" "$T/v1.orig" && M status | grep -q "상태: 정상" && ok "복원: 원본과 바이트 동일·정상 상태" || ng "복원"
mkdir "$J/agents/c-crew.md.tmp"      # c-crew 쓰기 실패를 만든다 → 앞서 바꾼 자리도 원복돼야 함
M apply opus sonnet --yes >/dev/null; rc=$?
[ $rc -eq 1 ] && [ "$(grep -l '^model: opus' "$J"/agents/*.md | wc -l)" = 3 ] && [ ! -e "$J/.model-rollout/last-apply.json" ] && ok "중간 실패 시 전부 원복" || ng "원복 실패 rc=$rc"
rmdir "$J/agents/c-crew.md.tmp"
mkdir -p "$T/bin"; cat > "$T/bin/claude" <<'C'
#!/bin/bash
for a in "$@"; do [ "$p" = "--model" ] && m="$a"; p="$a"; done
if [ "$m" = "nope" ]; then echo '{"is_error":true,"result":"model not found"}'; exit 1; fi
echo "{\"is_error\":false,\"result\":\"확인\",\"modelUsage\":{\"real-$m-id\":{}}}"
C
chmod +x "$T/bin/claude"
R=$(PATH="$T/bin:$PATH" M check opus nope); echo "$R" | grep -q "opus: works → 실제 real-opus-id" && echo "$R" | grep -q "nope: not_supported" && ok "점검: 응답·실제 모델 ID·미지원 판정" || ng "점검: $R"
grep -q "| check | opus → works · 실제 real-opus-id" "$J/docs/model-map.md" && grep -q "| apply (임시) | fable → claude-opus-5-5" "$J/docs/model-map.md" && grep -q "| restore |" "$J/docs/model-map.md" && ok "기록: docs/model-map.md 에 적용·복원·점검" || ng "기록"
bash "$J/scripts/harness-fallback.sh" on >/dev/null && grep -q "^model: claude-opus-5-5" "$J/agents/v1.md" && bash "$J/scripts/harness-fallback.sh" off >/dev/null && grep -q "^model: fable" "$J/agents/v1.md" && ok "폴백 껍데기 on/off(리눅스에서도 동작)" || ng "폴백"
M apply 'opus;rm' sonnet --yes >/dev/null 2>&1; [ $? -eq 2 ] && ok "모델 이름 형식 검사" || ng "형식 검사"
# Codex 검증 반영
printf -- '---\r\nname: crlf\r\nmodel: haiku\r\n---\r\n본문\r\n' > "$J/agents/crlf.md"; cp "$J/agents/crlf.md" "$T/crlf.orig"
M apply haiku sonnet --yes >/dev/null && grep -q $'^model: sonnet\r$' "$J/agents/crlf.md" && M restore >/dev/null && cmp -s "$J/agents/crlf.md" "$T/crlf.orig" && ok "CRLF 파일: 줄바꿈 유지·복원 바이트 동일" || ng "CRLF"
printf -- '---본문\nmodel: opus\n---\n' > "$J/agents/fake.md"
M plan opus x-model | grep -q "fake" && ng "가짜 머리말 오인" || ok "'---본문' 은 머리말로 보지 않음"
rm "$J/agents/fake.md" "$J/agents/crlf.md"
cp "$J/agents/v1.md" "$T/v1.b"; mv "$J/docs/model-map.md" "$T/map.bak"; mkdir "$J/docs/model-map.md"
M apply fable x-model --yes >/dev/null; rc=$?
[ $rc -eq 1 ] && cmp -s "$J/agents/v1.md" "$T/v1.b" && [ ! -e "$J/.model-rollout/last-apply.json" ] && ok "기록 쓰기 실패도 원복 범위(바이트 동일)" || ng "기록 실패 원복 rc=$rc"
rmdir "$J/docs/model-map.md"; mv "$T/map.bak" "$J/docs/model-map.md"
M apply fable x-model --yes >/dev/null; sed -i 's/^model: x-model$/model: someone-else/' "$J/agents/v2.md"
M restore >/dev/null; rc=$?
[ $rc -eq 1 ] && grep -q "^model: fable" "$J/agents/v1.md" && grep -q "^model: someone-else" "$J/agents/v2.md" && [ -e "$J/.model-rollout/last-apply.json" ] && ok "복원 충돌: 덮어쓰지 않고 보고·기록 유지" || ng "복원 충돌 rc=$rc"
sed -i 's/^model: someone-else$/model: fable/' "$J/agents/v2.md"; M restore >/dev/null && [ ! -e "$J/.model-rollout/last-apply.json" ] && ok "충돌 해소 뒤 복원 마무리" || ng "충돌 뒤 복원"
python3 -c 'import fcntl,sys,time; f=open(sys.argv[1],"w"); fcntl.flock(f,fcntl.LOCK_EX); time.sleep(3)' "$J/.model-rollout/lock" & sleep 0.5
M apply fable x-model --yes >/dev/null; rc=$?; wait
[ $rc -eq 2 ] && grep -q "^model: fable" "$J/agents/v1.md" && ok "동시 실행: 잠금으로 거부" || ng "잠금 rc=$rc"
M apply opus sonnet --only 'b-*' --yes >/dev/null
bash "$J/scripts/harness-fallback.sh" off >/dev/null 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "^model: sonnet" "$J/agents/b-crew.md" && ok "폴백 off 는 다른 전환을 되돌리지 않음" || ng "폴백 off 범위 rc=$rc"
M restore >/dev/null
sed -i 's/^model: fable$/model: claude-opus-5-5/' "$J/agents/v1.md" "$J/agents/v2.md"; touch "$J/.fallback-on"
bash "$J/scripts/harness-fallback.sh" status | grep -q "예전 폴백 표시" && bash "$J/scripts/harness-fallback.sh" off >/dev/null && grep -q "^model: fable" "$J/agents/v1.md" && [ ! -e "$J/.fallback-on" ] && [ ! -e "$J/.model-rollout/last-apply.json" ] && ok "예전 폴백 표시(.fallback-on) 이관: off 로 fable 복귀·정리" || ng "예전 폴백 이관"
cat > "$T/bin/claude" <<'C'
#!/bin/bash
for a in "$@"; do [ "$p" = "--model" ] && m="$a"; p="$a"; done
case "$m" in empty) exit 0;; arr) echo '[]';; noid) echo '{"is_error":false,"result":"확인"}';; esac
C
R=$(PATH="$T/bin:$PATH" M check empty arr noid); echo "$R" | grep -q "empty: unknown" && echo "$R" | grep -q "arr: unknown" && echo "$R" | grep -q "noid: works (실제 모델 ID 미확인)" && ok "점검: 빈 출력·배열은 unknown, ID 없으면 '미확인' 명시" || ng "점검 검증: $R"
M apply fable $'opus\n' --yes >/dev/null 2>&1; [ $? -eq 2 ] && ok "끝 개행 모델 이름 거부(fullmatch)" || ng "개행 이름"
M apply opus claude-opus-5-5 --only 'a-*' --yes >/dev/null && M confirm >/dev/null && grep -q "^model: claude-opus-5-5" "$J/agents/a-lead.md" && [ ! -e "$J/.model-rollout/last-apply.json" ] && grep -q "| confirm |" "$J/docs/model-map.md" && ok "confirm: 확정(파일 유지·기록 정리·이력)" || ng "confirm"
# 예전 폴백 복귀가 실패하면 표시 유지·실패 코드
sed -i 's/^model: fable$/model: claude-opus-5-5/' "$J/agents/v1.md" "$J/agents/v2.md"; touch "$J/.fallback-on"
python3 -c 'import fcntl,sys,time; f=open(sys.argv[1],"w"); fcntl.flock(f,fcntl.LOCK_EX); time.sleep(3)' "$J/.model-rollout/lock" & sleep 0.5
bash "$J/scripts/harness-fallback.sh" off >/dev/null 2>&1; rc=$?; wait
[ $rc -ne 0 ] && [ -e "$J/.fallback-on" ] && grep -q "^model: claude-opus-5-5" "$J/agents/v1.md" && ok "예전 폴백 복귀 실패: 표시 유지·실패 코드" || ng "예전 폴백 실패 처리 rc=$rc"
bash "$J/scripts/harness-fallback.sh" off >/dev/null && [ ! -e "$J/.fallback-on" ] && grep -q "^model: fable" "$J/agents/v1.md" && ok "잠금 풀린 뒤 off 재시도 성공" || ng "재시도"
echo; echo "결과: PASS $pass · FAIL $fail"; rm -rf "$T"; [ $fail -eq 0 ]
