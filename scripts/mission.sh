#!/usr/bin/env bash
# mission.sh — chief 임무 기록 (집행 훅이 읽는 계약 파일).
#   open  <D(실행 디렉터리)> <S|M|L|XL(가등급)> [팀[,팀…]] [gate=required|optional|none|detail(정밀 검증까지)] [repo=<경로>[,<경로>]] [jr] [direct] [lite]
#         가등급을 정한 직후(§2 3단계). repo= 는 원장이 커밋·줄 수를 셀 대상 저장소(없으면 D 의 git 저장소) · jr = 합동 검토 필요 선언
#   jr    <확정 등급> <주관 팀> [협업 팀,…] | jr skip "사유" | jr require "사유"(제안→차단 대상) | jr change "무엇이 왜" | jr status   합동 검토 기록(skills/chief/references/joint-review.md)
#   ledger [--days N] [--json] [--repo <저장소> [--table] [--sync]]           임무 원장 표(close 때 자동 한 줄, open/close 때 저장소 docs/harness/ledger 에도)
#   close [<임무ID|D>] <APPROVE|REQUEST_CHANGES|UNVERIFIED|NA|HOLD> [사유] [--mission <ID|D>]   보고 직전(§6). 판정 뒤 인자는 사유. L/XL 비승인·HOLD(보류)는 사유 필수
#   agent-done <agent_id> [사유]   끊긴 팀원 종료 수동 기록(확인한 뒤에만 — Fable 동시 상주 수 정리)
#   list | switch <임무ID|D>      동시 임무: 새 open 은 앞 임무를 보류 목록으로 — 훅은 활성 임무 하나만 본다
#   status | reset(차단 카운터 0) | clear [all](활성 보관 → 보류 승격, all 은 보류까지)
set -u
LIB="${JU_HARNESS_DIR:-$HOME/ju-harness-public}/libs/ju_enforce.py"
[ -f "$LIB" ] || LIB="$(cd "$(dirname "$0")/.." && pwd)/libs/ju_enforce.py"
exec python3 "$LIB" mission "$@"
