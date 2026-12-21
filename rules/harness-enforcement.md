---
name: harness-enforcement
description: 주요 집행 훅(소환 예산·역할 파일 없는 소환 거부·트레이스·게이트 강제·접수 리마인드)와 임무 파일(mission.json) 계약. chief·팀장·검증자가 훅 메시지를 받았을 때 할 일. 하네스는 모든 프로젝트의 베이스다.
---

# 집행 계약 (CRITICAL)

> 규약은 지켜졌을 때만 가치가 있고, 지켜졌는지는 사람이 아니라 파일이 말해야 한다. 이 훅들은 세 가지만 묻는다 — 누가(어떤 모델로) 소환됐나, 게이트가 실제로 돌았나, 예산 안인가.

## 임무 파일 — 등급을 정하면 바로 기록

`bash ~/ju-harness-public/scripts/mission.sh open <실행 디렉터리 D> <S|M|L|XL> <팀>` → `~/.claude/cache/chief/<cwd 해시>/mission.json`. L/XL은 게이트 `required`. 보고 직전 `mission.sh close <APPROVE|REQUEST_CHANGES|UNVERIFIED|NA|HOLD> [사유]`(L/XL 비승인은 사유 필수, `HOLD` = 보류: 설계만 끝나고 구현 대기 등, 사유에 남은 일과 대장 위치 필수). 24시간 지난 open 임무는 훅이 무시한다 — `close` 또는 `clear`. **동시 임무**: 같은 cwd 에서 다른 D 로 `open` 하면 앞 임무는 보류 목록(`parked/`)으로 옮겨지고 새 임무가 활성이 된다 — 훅(게이트·팀장 확인)은 활성 하나만 본다. `mission.sh list`·`switch <ID|D>`·`close <ID|D> <판정> [사유]` 또는 `close <판정> [사유] --mission <ID|D>`(판정 뒤 인자는 모두 사유, 여러 임무가 맞으면 ID 로), 활성을 닫으면 최근 보류가 활성으로 오른다. 사용 한도·재시작으로 끊겨 종료 기록이 없는 팀원(Fable 동시 상주 수에 남음)은 완료 알림·결과 파일이 없음을 확인한 뒤 `mission.sh agent-done <agent_id> [사유]` 로 종료를 기록한다 — 훅은 활동이 없다고 자동으로 빼지 않는다(긴 명령·추론 중일 수 있음). 보류 임무를 닫기 전에는 `switch` 로 활성으로 올려 게이트 훅을 거치게 한다.

## 훅이 막았을 때

| 메시지 | 뜻 | 할 일 |
|---|---|---|
| `[집행] 역할 파일 없는 소환…` | `fork`·`general-purpose`·미등록 type은 모델 고정·읽기 전용·effort가 안 걸린다 | 팀 역할 파일(`~/.claude/agents/<팀>-*.md`)로 소환하고 `model` 명시. 임무 미기록이면 먼저 `mission.sh open`. 읽기 전용 탐색은 `Explore`/`Plan` |
| `[집행] … 예산 초과` | 세션 소환 80 / fable 25 초과(`JU_BUDGET_AGENTS`·`JU_BUDGET_FABLE`) | 멈추고 사용자에게 상황·계속 여부를 묻는다. 게이트가 남았으면 `UNVERIFIED` |
| `[집행] Fable 동시 상주 한도` | 실장 외 fable 2개 활동 중 | 앞 fable 팀원(검증자) 종료를 확인한 뒤 소환 |
| `[집행] … model 매개변수가 없다` | 등록 소환인데 model 미명시(경고) | 역할 파일 값을 `model:` 매개변수에 넣어 다시 소환하지는 않되, 다음 소환부터 명시 |
| `[lead-enforce] … 팀장 소환 없이` | M 이상 임무의 최종 보고인데 이 임무에서 팀장(`<팀>-lead`, 체인이면 팀마다) 소환이 없다(1회 차단 후 허용·트레이스 `lead_bypass_after_block`) | 팀장에게 브리프로 맡긴다. M 을 S 로 재분류할 때만 `close NA "S급 재분류: 사유"`, L/XL 은 `close UNVERIFIED`. 직접 호출 임무는 `mission.sh open … direct` |
| `[watch] 시간 예산 초과` / `⏱ … 80%` / `⏱ … 자동 연장` | 팀원(서브에이전트) 시간 예산 — **임무 등급별**: 크루 20/25분 · 검증/QA/리뷰 30/38분 · 팀장 60/75분(S·M·L / XL, 등급 = 열린 mission.json ). 80% 경고 → 예산 도달 시 **50% 자동 연장 1회** → 1.5배 정리 도구(Read·Write·Edit·SendMessage + 정리용 git add·commit·status·diff·log)만 → 2배 새 작업 거부(정리 도구는 계속 허용, 커밋·반환을 막지 않는다) · **반환 도구(SubagentHandback)는 시간 초과와 무관하게 늘 허용** · 정리용 판정은 따옴표 안을 인자로 본다(커밋 메시지 속 `;`·`|`·개행 허용) + `touch`·`mkdir`(.done·체크포인트 폴더) 허용, 명령 치환 `$(…)`·heredoc 은 거부 — 메시지는 Write 로 파일에 써 `git commit -F <파일>` | 연장 알림을 받으면 다음 도구 전에 작업 폴더에 `checkpoint-<역할>.md`(끝난 일·남은 일·이어서 시작할 명령)를 쓴다. 정리 단계면 결과·미완료·원인을 반환 — 상위(팀장·실장)는 체크포인트를 브리프에 붙여 **이어서** 재소환한다(처음부터 다시 돌리지 않는다) |
| `[watch] 같은 명령 N회 연속 실패` | 같은 Bash 명령이 같은 방식으로 3회 실패 → 경고, 5회 → 그 명령 거부(조회 명령 grep·cat·git diff 등은 제외) | 다시 돌리지 말고 원인(환경·데이터·테스트 자체)을 분석해 접근을 바꾸거나 정리해 반환 |
| `[db-guard] 파괴적 DB 명령…` | Bash(psql·mysql·sqlite3·prisma·supabase·dropdb…)·SQL MCP 에서 DROP/TRUNCATE/WHERE 없는 DELETE·UPDATE/DROP COLUMN/migrate reset. 로컬은 ask, 원격·불명·운영은 deny | 우회하지 않는다(따옴표 바꾸기·파일로 돌려 실행 금지). WHERE 를 좁히거나 로컬에서 재현, 운영은 SQL 원문 + 영향 행 수 SELECT + 백업·롤백 계획을 사용자에게 보고해 직접 실행받는다 |
| `[합동 검토] … 합동 검토 기록이 없습니다` | 가등급 L·XL(단일 팀 포함), 또는 open 에 `jr` 선언·`jr require` 한 임무를 합의 기록 없이 최종 보고(1회 차단 후 허용·`jr_bypass_after_block`). M 두 팀·민감 영역 제안(`[합동 검토 제안]`)은 막지 않고 원장에 '미실시' | 의견서 병렬(첫 줄 `[합동 검토 의견서]`) → `_workspace/00_joint_review.md` → `mission.sh jr <확정 등급> <주관> <협업,…>`. 후속 요청이면 `mission.sh jr skip "사유"`. 의견서 소환은 팀장 소환으로 세지 않는다(`skills/chief/references/joint-review.md`) |
| `[gate-enforce n/2] … 판정이 없음/REQUEST_CHANGES/UNVERIFIED` | L/XL 임무를 게이트 없이 **최종 보고**(§6 형식: 배정·등급·편성표·검증)로 끝내려 함. 중간 질문·승인 요청 턴은 막지 않음 | ① 정밀 검증→최종 검증을 돌려 `_workspace/*gate_final*.md`에 `판정: APPROVE` ② 불가하면 보고에 `판정: UNVERIFIED(사유)` + `mission.sh close UNVERIFIED "사유"`. **통과로 바꾸지 않는다** |

2회 차단 뒤에는 훅이 허용하되 트레이스에 `gate_bypass_after_blocks`를 남긴다 — 그 보고는 반드시 `UNVERIFIED`다.

## 진행 표시

작업 중에는 `rules/progress-display.md` 형식으로 누가 일하는지 메시지 창에 한 줄씩 띄운다. `mission-trace` 훅이 팀원 시작·종료를 시스템 메시지(`▶/✓ 호칭(역할 파일)`)로 보조 표시한다(끄기 `JU_PROGRESS_MSG=0`).

## 편성표는 트레이스에서

`python3 ~/ju-harness-public/scripts/harness-roster.py`(현재 디렉터리 최근 세션 · `--all`). agent_type·해석 model·model 명시 비율·소환/거부·소요·등록 여부. chief §6 편성표는 이 출력이고, 자기신고 편성표는 쓰지 않는다. 정밀 검증자도 보고의 편성표가 이 출력과 다르면 `REQUEST_CHANGES`.

## 기준선

`bash ~/ju-harness-public/scripts/harness-baseline.sh` — 세션 로그의 subagent_type·model 집계. 월 1회 재측정해 `docs/baselines/`에 둔다. 목표: fork < 10%, 역할 파일 > 80%, L/XL 임무 게이트 APPROVE 또는 UNVERIFIED 명시 100%.

## 환경 변수

`JU_ENFORCE_DISABLED=1`(전체 끄기) · `JU_ENFORCE_STRICT=0`(임무 미기록 fork 허용) · `JU_BUDGET_AGENTS=80` · `JU_BUDGET_FABLE=25` · `JU_FABLE_CONCURRENT=2` · `JU_GATE_BLOCK_MAX=2` · `JU_DBGUARD_DISABLED=1`(db-guard 만 끄기) · `JU_REQUIRE_LEAD=0`(팀장 소환 요구 끄기) · `JU_LEAD_BLOCK_MAX=1` · `JU_PROGRESS_MSG=0` · 시간 예산 `JU_TIME_CREW=20`·`JU_TIME_REVIEW=30`·`JU_TIME_LEAD=60`(분) · 반복 실패 `JU_FAIL_WARN=3`·`JU_FAIL_BLOCK=5` · `JU_WATCH_DISABLED=1` · `JU_BRIEF_MAX=6000`·`JU_BRIEF_MODE=shadow|enforce` · `JU_INTAKE_BACKOFF=0`(알림 매 턴) · `JU_REQUIRE_RETURN=0`(수집 마감 끄기) · `JU_REQUIRE_JR=0`(합동 검토 차단 끄기)·`JU_JR_BLOCK_MAX=1`·`JU_LEDGER`·`JU_LEDGER_DISABLED=1` · `JU_JR_HINT=0`(민감 영역 제안 끄기)·`JU_LEDGER_REPO=0`(저장소 원장 끄기)·`JU_SPAWN_DEPTH`(클라우드 중첩 깊이, 1=끄기). 상태: `~/.claude/cache/chief/`, 트레이스: `~/.claude/work-log/trace/`(0600). 훅은 오류 시 허용 쪽으로 넘어간다 — 예외: db-guard 등록에는 Claude Code 2.1.295 이상에서 `"onFailure": "block"` 을 붙여 훅이 시작 못 함·시간 초과·0/2 이외 종료면 명령을 막는다(클라우드(`cloud-setup.sh` 의 `--cloud`·`CLAUDE_CODE_REMOTE=true`)에서는 붙이지 않는다. 붙은 PC 에서 하네스 폴더를 옮기거나 지우면 Bash 가 전부 막힌다. 복구: 폴더가 있으면 `python3 ~/ju-harness-public/scripts/harness-hooks-register.py --no-onfailure`(계속 떼기 `JU_DBGUARD_ONFAIL=0`, 강제로 붙이기 `=1`). 폴더가 없으면 그 스크립트도 없으니 Claude Code 밖 터미널·편집기에서 `~/.claude/settings.json` 의 db-guard 항목 `"onFailure": "block"` 줄을 지우거나 `"onFailure"` 가 없는 가장 최근 `settings.json.bak-*` 를 복원한다(Claude Code 안이면 Edit 도구는 막히지 않는다). 명령 예시는 README 11-1·`scripts/harness-hooks-register.py` 머리말).

## 추가 계약

- **경량 M**: `mission.sh open <D> M <팀> lite` — 팀장 생략, 팀 크루 1명↑ 직접 소환. 크루 0명으로 끝내면 1회 막는다. L/XL 은 lite 로 열 수 없다.
- **반환 판정**: 팀원 종료 표시가 `✓ 완료` · `⏸ 입력·결정 필요` · `△ 실질 산출 없음` 셋으로 갈린다. `△`·`⏸` 를 완료로 통합하지 않는다. 팀원 토큰(기록의 usage 합계)이 트레이스에 남는다.
- **수집 마감**: 최종 보고 때 이 임무에서 미반환·무산출 팀원이 있으면 1회 막는다 — 기다리지 말고 그 시점 결과로 통합하고 보고에 '미반환·무산출 N명(누구)'을 적는다.
- **브리프 상한**: 소환 브리프 6,000자 초과는 경고(그림자 모드). 앞 산출물은 경로로 참조한다(`skills/chief/references/lead-staffing.md` §브리프).
- **알림 백오프**: 접수·진행 중 임무 알림은 세션 안 1·2·4·8…번째 입력에만 주입한다. 언어 고정은 세션 시작에 전문, 매 턴은 한 줄.
- **지식 검색**: `scripts/kb-search.py` — 문서 전문 대신 관련 조각 상위 3건(`경로:줄`+발췌). 한글 2글자 단위 색인, 바뀐 파일만 재색인, 외부 모델 없음.
- **지표·주간 점검**: `scripts/harness-metrics.py`(트레이스 자동 집계) · `scripts/harness-weekly.sh`(금 10:00 KST, 개선 후보 보고만).

## 추가 계약 — 합동 검토·임무 원장

- **가등급·확정 등급**: `mission.sh open <D> <가등급> <팀[,팀…]> [repo=<경로>[,<경로>]] [jr]` → 합의 뒤 `mission.sh jr <확정 등급> <주관 팀> [협업 팀,…]`(합의안 파일 없거나 하향이면 거부) · `jr skip "사유"` · `jr change "무엇이 왜"`(합의 뒤 방향 변경) · `jr status`.
- **임무 원장**: `mission.sh close` 가 `~/.claude/work-log/ledger.jsonl`(`JU_LEDGER`)에 한 줄 — 팀별 토큰(세션 기록 우선, 없으면 트레이스 stop 최댓값 — 합계와 캐시 읽기 제외 값을 함께) · 커밋 수 · 추가·삭제 줄(`repo=` 저장소의 open HEAD..HEAD, 병합 제외) · 합동 검토 비용(참석자별 토큰·소요·방향 변경). 커밋한 뒤 close 한다. 표 `mission.sh ledger`, 주간 점검 1-2절. 원장 실패는 닫기를 막지 않는다(`JU_LEDGER_DISABLED=1` 끄기).
- 2주마다 원장을 보고 **여는 조건만** 조정한다 — 조정은 주간 점검 후보 → 사용자 승인.
- **차단 대상**은 가등급 L·XL 전체(단일 팀 포함)다. 급여·정산·운영 데이터·외부 제출·개인정보 영역은 M 이라도 접수 문장(분류만 저장, 원문 저장 안 함)·임무 폴더 이름으로 `[합동 검토 제안]` 을 띄우고 원장 '조건 충족'으로 센다 — 열면 `mission.sh jr require "사유"`(차단 대상 전환), 안 열면 `jr skip "사유"`. open·close 는 대상 저장소 `docs/harness/ledger/<YYYY-MM>.jsonl` 에 요약 한 줄(상대 경로·숫자·80자 사유)을 남긴다 — 인계 커밋에 묶여 클라우드에서도 2주 점검이 된다(`ju_ledger.py show --repo <저장소> --days 14`).

## 규칙 수명 — 늘리기 전에 재고 확인

1. **그림자 → 승인 → 강제.** 새 차단 장치는 먼저 경고·기록만 하는 모드로 1~2주 돌려 트레이스로 오판율을 본다. 강제 전환은 주간 점검 후보 → 사용자 승인 뒤에만 한다.
2. **같은 지적 2회 = 장치화(래칫).** 같은 팀·유형 피드백이나 같은 검증 지적이 2회 나오면 문구 추가가 아니라 스크립트·훅·테스트로 바꾼다. 기준선은 조이기만 하고 풀지 않는다.
3. **상시 예산.** `~/.claude/rules` 의 상시 규칙(머리말 `paths:` 없는 것) 합계는 8KB 이내로 둔다. 새 상시 규칙이 필요하면 기존 것을 줄이거나 `paths:` 조건부로 돌린다. 상세 설명은 `docs/rules/` 로 보내고 규칙에는 행동만 남긴다.
4. **정본 1곳.** 같은 규칙을 프로젝트 CLAUDE.md·settings echo 에 복제하지 않는다 — 원천 파일을 한 줄로 가리킨다. 프로젝트 고유 사항(도메인·DB·배포·과제 코드·위험도 경로 배정·검증 스크립트)은 프로젝트 문서가 원천이고 하네스보다 우선한다 — 운영 방식은 하네스, 프로젝트 고유는 프로젝트. 감시: `scripts/harness-drift.py`(복제 문장·긴 요약·끊긴 참조·옛 문장·사본 폴더, 주간 점검 5절). 하네스 동작을 바꿔 옛 설명이 틀리게 되면 그 문장을 `STALE` 표에 한 줄 추가한다.

## 관련
- `~/ju-harness-public/rules/task-grade-routing.md` 루프 정책 · `verification-verdicts.md` 판정 어휘 · chief SKILL.md §10

## 오래 걸리는 작업
- 시험 서버·개발 서버처럼 계속 떠 있어야 하는 프로세스는 Bash `run_in_background` 에 최대 `timeout`(7200000)을 주고, 쓰고 나면 직접 끈다(기본값은 30분이라 긴 e2e 가 중간에 끊긴다).
- e2e 묶음·빌드·대량 수집처럼 단계가 여러 개인 작업은 단계마다 결과를 파일로 남긴다(체크포인트). 끊겨도 다음 소환은 남은 단계부터 한다.
- e2e 는 스크립트 머리 '사용:' 줄의 실행 방식(빌드 후 `next start`·환경변수)을 그대로 따른다 — 개발 서버로 돌린 실패는 판정에 쓰지 않는다.
- 같은 실패 반복 감시(3회 경고·5회 거부)는 그대로 둔다 — 시간을 늘린 만큼 헛도는 것은 이 장치가 막는다.
