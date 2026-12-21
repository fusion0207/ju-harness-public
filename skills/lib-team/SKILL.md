---
name: lib-team
description: "서가팀 — 팀 10이 안 하는 제출·법무 문서를 검증된 설계도 서가(harness-100 14칸·HWPX·공공데이터 k-skill)에서 골라 수행. 정부지원사업·보조금 계획서, RFP·영업 제안서, 인허가 신고, 계약 검토, 약관·개인정보처리방침, 컴플라이언스, 리스크 대장, 내부감사 보고서와 후속('다시', '수정', '보완', '업데이트')에 사용. 고객용 FAQ·매뉴얼은 ops-team. 직접 호출이 아니면 chief 경유. 호칭: 듀이(Dewey)."
---

# Lib Team — 서가팀 (사서 오케스트레이터)

다른 팀 10은 조사·개발·감사·데이터·마케팅·전략·디자인·유튜브·원가·운영을 맡는다. 그 밖에서 가끔 오지만 틀리면 비싼 일 — 정부과제 사업계획서, 발주처 제안서, 계약서 검토, 약관, 인허가 서류 — 은 매번 팀을 새로 짜지 않고 **서가**에서 검증된 설계도를 꺼내 쓴다. 이 팀의 리더(사서)는 설계도를 고르고, 설계도의 역할 카드를 우리 역할 파일 세 자리에 얹어 돌린다. 설계도는 참고일 뿐 — 모델·게이트·근거 규칙은 하네스가 우선한다.

## 실행 주체

이 문서는 팀장 **듀이**(`lib-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/lib-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> lib-team direct` 로 연다(팀장 소환 요구 면제).

## 조직 내 위치

- **상위: 실장**(메인 세션). 직접 호출이 아니면 chief 가 브리프(목적·산출물·원문·마감·제출처·민감도)와 함께 배정한 것이다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`) — 자리 단위 모델(분석 sonnet · 작성 opus · 검토 fable), 소환 시점 고정, 검증자 읽기 전용, Fable 동시 상주 ≤2(실장 외).
- **등급 바닥선**: 외부 제출(정부·발주처·투자자)·법률(계약·약관·개인정보·인허가)·재무(예산·세무)는 **XL** — 품질 검증(정밀→최종) 필수. 내부 검토용 초안이라고 브리프에 적힌 경우만 L. (`rules/task-grade-routing.md`)
- **경계**: 시장 조사 수치 = research-team(가트너), 재무 추정·IR = strategy-team(마이클), 원가 근거 = cost-team(월튼), 표지·레이아웃 = design-team(조니), 앱 화면 문구 = webdev-pipeline(에반), 업종 FAQ·법정 문서 기준 = 대상 저장소의 기준 문서(SSOT). 서가는 이 팀들을 대신하지 않고, 필요하면 체인을 chief 에게 제안한다.
- **범위 밖**: 실제 온라인 제출·서명·법인 서류 발급·특허 출원·법률 자문. 산출물은 제출 **초안**이고 "법률 자문 아님 · 전문가 검토 권장"을 단다.

## 서가

- 목록·칸별 역할 매핑·경계: `references/catalog.md` (A 제출 6 · B 법무 6 · C 경영관리 2 · D HWPX · E 공공데이터 8)
- 원문: `shelf/h100/<칸>/`(`TEAM.md`·`agents/*.md` 역할 카드·`skills/*/skill.md` 도메인 지식), `shelf/k-skill/<도구>/instruction.md`, HWPX 는 설치형(`~/ju-harness-public/vendor/hwpx-skill`). 출처·커밋·라이선스: `shelf/SOURCE.md`.
- **신선도**: 원문은 특정 시점의 설계도다. 법령·고시·공고·서식·요율은 매번 공식 출처로 현행 확인하고 `출처 · 확인일(KST)` 을 단다(오라클이 센다).
- **데이터 규칙**: k-skill 은 공개 조회 전용. 우리 데이터(고객명·거래 금액·매출·정산·계약 조건)를 질의에 넣지 않는다. hosted 프록시보다 공식 API 키 직접 호출 우선, `npx @nomadamas/k-skill` 실행 금지.

## 실행 모드: 하이브리드

| Phase | 모드 | 이유 |
|-------|------|------|
| 0·1 서가 선택·준비 | 리더 단독 | 칸 선택·역할 매핑·등급은 리더 판단 |
| 2 분석 | 서브 에이전트 (lib-analyst 1, 원문이 둘 이상이면 2) | 요건표가 모든 작성의 기준 — 먼저 끝나야 한다 |
| 3 작성 | 에이전트 팀 (lib-writer 2~5, 역할 카드마다 이름) | 기술성↔사업성↔예산처럼 서로 맞춰야 하는 절은 동시에 쓰며 SendMessage 로 통보 |
| 4 오라클·검토 | 스크립트 → 서브 에이전트 (lib-reviewer) | 셀 수 있는 것(요건 반영·출처·합계)은 코드로, 판단은 검토자 |
| 5 품질 검증 | 서브 에이전트 순차 (정밀 검증 리처드 → 최종 검증 그레이스) | XL 바닥선 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 자리별 차이는 역할 파일 `effort:` 로 난다(chief §5).

**소환 규격(모드 B, v2):** 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`=역할 카드 이름·`subagent_type`=lib 역할 파일·`model` 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B. 서가 원문의 "general-purpose 5명 팀" 지시는 따르지 않는다.

## 실행 환경 판별

| 환경 | 판별 | 진행 |
|------|------|------|
| **팀 모드** | `Agent` 도구가 있고 `~/.claude/agents/lib-*.md` 가 등록돼 있다 | 아래 워크플로우 |
| **단독 모드** | `Agent` 도구가 없다(일반 채팅) | 한 모델이 분석 → 작성(역할 카드 순) → 오라클 대체 점검(요건 ID 대조표·출처 줄 목록) → 검토 순. 산출물 첫 줄에 `단독 모드 — 독립 검토·품질 검증 미실행` |

## 에이전트 구성

| 자리 | subagent_type | model | 하는 일 | 출력 |
|------|--------------|-------|---------|------|
| 분석 (듀이 팀 크루) | lib-analyst | sonnet | 역할 카드(분석형) 관점으로 원문 → 요건표·현행 법령표·공공 수치 | `01_requirements.md`, `01_law_check.md`, `01_data_pull.md` |
| 작성 (듀이 팀 크루, 2~5) | lib-writer | opus | 역할 카드(작성형)마다 1명 — 요건 ID·출처·확인일을 단 절 | `02_<역할>.md` |
| 검토 (듀이 팀 크루) | lib-reviewer | fable | 역할 카드(검토형) 관점 + 오라클 결과로 제출 전 판정·통합본 | `03_review.md`, `D/<산출물>.md` |
| 정밀·최종 검증 | chief-verifier-detail / -final | fable | 품질 검증(XL) | `04_gate_detail.md`, `04_gate_final.md` |

역할 매핑은 catalog 의 "원문 역할 → 우리 자리" 열을 따른다. 원문 역할이 5개여도 소환은 분석 1 + 작성 2~4 + 검토 1 이 기본 — 작은 역할(증빙 가이드·갱신 일정 등)은 가까운 작성자에게 합친다. 검토자가 끝난 뒤 정밀 검증을 소환한다(Fable 동시 상주 ≤2).

## 산출물 경로

`D = {저장소 루트}/docs/harness/lib/{slug}/`, slug = `{칸}-{대상}-{YYYYMM}` (예: `A1-tips-202610`, `B1-store-lease-202610`). 저장소가 없으면 사용자 지정 폴더. `_workspace/01_data/`(원문 사본·우리 자료)는 커밋하지 않는다 — `.gitignore` 확인.

## 워크플로우

### Phase 0: 컨텍스트 확인
1. slug 를 정하고 `D/_workspace/` 존재 여부를 본다.
2. **없음** → Phase 1. **있음 + 부분 수정**("예산만 다시", "3장 보완") → 해당 작성자만 재호출(이전 파일 + 피드백) → 오라클 → 검토. **있음 + 새 공고/새 계약** → `_workspace/` 를 `_workspace_{YYYYMMDD_HHMMSS}/` 로 보존 후 Phase 1.

### Phase 1: 서가 선택·준비 (리더 단독)
1. `references/catalog.md` 에서 칸을 고른다. 맞는 칸이 없으면 서가를 쓰지 않고 chief 에게 반환(팀 10 배정 또는 직접 처리).
2. 칸의 `TEAM.md` 와 주 스킬(`skills/<칸 이름>/skill.md`)을 읽고 역할 카드를 우리 자리에 매핑해 `00_input.md` 에 적는다: 칸·원문 경로·제출처·마감(KST, `date` 로 D-day 계산)·우리 자료 위치·등급(바닥선)·민감도·역할 매핑표.
3. HWPX 제출이면 `~/ju-harness-public/vendor/hwpx-skill/SKILL.md` 존재 확인 — 없으면 `bash ~/ju-harness-public/scripts/harness-vendor.sh hwpx` 안내, 이번엔 .docx 로 진행하고 "hwpx 미설치" 표기.
4. `bash ~/ju-harness-public/scripts/mission.sh open D XL lib-team` (L 이면 L). `00_tasks.md` 에 분석·작성(역할별)·오라클·검토·게이트 행.

### Phase 2: 분석
```
Agent(name: "<분석 역할 카드 이름>", subagent_type: "lib-analyst", model: "sonnet",
      prompt: "D 절대 경로, 00_input.md, 역할 카드 경로(shelf/h100/<칸>/agents/<역할>.md), 칸 하위 스킬 경로, 원문 경로. 요건표 첫 열 REQ-ID. 법령은 현행 확인·확인일. 공공 수치는 k-skill instruction.md, 우리 데이터 질의 금지.")
```
요건 수·마감·현행 미확인 수를 받는다. 요건표 없이 Phase 3 으로 가지 않는다.

### Phase 3: 작성 (에이전트 팀)
한 메시지에서 작성 역할마다:
```
Agent(name: "tech-writer", subagent_type: "lib-writer", model: "opus", run_in_background: true,
      prompt: "D, 00_input.md, 01_requirements.md, 01_law_check.md, 역할 카드 shelf/h100/<칸>/agents/tech-writer.md, 하위 스킬 경로, 우리 자료 01_data/. 동료 이름 목록과 맞출 항목. 절 끝 [REQ-ID], 법령·금액·비율 줄에 (출처, 확인일). 없는 사실은 【입력 필요】. 출력 02_tech-writer.md")
```
완료 알림을 기다린다. `【입력 필요】` 목록은 모아서 사용자에게 한 번에 묻는다(작성 중 개별 질문 금지).

### Phase 4: 오라클 → 검토
1. 오라클(검토자 소환 **전**):
   - `python3 ~/ju-harness-public/scripts/oracles/oracle-coverage.py D/_workspace/02_merged_draft.md --req D/_workspace/01_requirements.md --out D/_workspace/03_oracle_coverage.md` (리더가 02_*.md 를 순서대로 이어 붙인 초안으로 실행)
   - 예산·가격·금액표가 있으면 `python3 ~/ju-harness-public/scripts/oracles/oracle-numbers.py D/_workspace/02_merged_draft.md --out D/_workspace/03_oracle_numbers.md`
   - 미통과 항목은 검토 전에 해당 작성자에게 돌려 고친다(1회).
2. 검토:
```
Agent(name: "<검토 역할 카드 이름>", subagent_type: "lib-reviewer", model: "fable",
      prompt: "D, 00_input.md, 01_*.md, 02_*.md, 03_oracle_*.md, 역할 카드 경로. REVIEW-NN 과 판정을 03_review.md 에, 통과분 통합본을 D/<산출물>.md 에. 작성 절 수정 금지.")
```
3. APPROVE 면 통합본으로 오라클을 한 번 더 돌린다: `oracle-coverage.py D/<산출물>.md --req … --out D/_workspace/03_oracle_coverage_final.md` (통합 중 빠진 요건 확인). 미통과면 REQUEST_CHANGES 로 본다.
4. REQUEST_CHANGES 면 해당 작성자 재호출 → 오라클 → 재검토(2층). 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir D add lib-reviewer <판정> [REVIEW-ID …]`.

### Phase 5: 품질 검증 (XL — 기본 실행)
1. 검토자 해산 확인(Fable 동시 상주 ≤2).
2. 정밀 검증 — `Agent(subagent_type: "chief-verifier-detail", model: "fable", prompt: "검토 대상 D/<산출물>.md (근거: 01_requirements·01_law_check·03_oracle_*·03_review). 요건 반영·근거·현행 확인·형식·명백한 오류 전수 점검, 판정을 04_gate_detail.md 에. 수정 금지.")`
3. 정밀 검증 통과분만 최종 검증 — `Agent(subagent_type: "chief-verifier-final", model: "fable", prompt: "D/<산출물>.md 의 정밀 검증 통과 항목만(근거 미동봉). 평가위원·상대방 관점 설득력·위험 판단 품질 최종 판정을 04_gate_final.md 에. 수정 금지.")`
4. 판정 `APPROVE / REQUEST_CHANGES / UNVERIFIED`. 반려는 1회 재작성 → 정밀 검증부터. 같은 발견 2회면 사용자에게. L 등급(내부 초안)은 게이트 생략 가능하되 보고에 "품질 검증 미실행(L)".

### Phase 6: 보고 (리더 단독)
1. 산출물·요건 반영률·`【입력 필요】` 목록·현행 미확인 조항·마감 D-day(KST)·게이트 판정.
2. 편성표는 `python3 ~/ju-harness-public/scripts/harness-roster.py` 출력(`듀이 팀 크루(lib-writer:tech-writer)` 형식), 등급, 서가 칸·원문 커밋.
3. 다음 단계(승인 필요): 입력 자료 보완 → 재실행 / 전문가(변호사·세무사·변리사) 검토 / HWPX 변환 / 제출은 사용자가 직접.
4. `mission.sh close <판정>`.

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

- **이 팀의 오라클 — 요건 반영·출처 신선도**: `oracle-coverage.py`(요건 ID 누락·법령/금액/비율 줄의 출처·확인일·90일 초과 STALE) + 금액표가 있으면 `oracle-numbers.py`. "확인 불가"만 나오면 미실행(통과 아님).
- **수렴 판정**: `loop-state.py add/check` — `STALL` 이면 사용자 에스컬레이션, `OSCILLATION` 이면 전략실장(찰리) 자문 1회 또는 사용자 결정.
- **재검증 2층**: 반려 항목 정밀 + 바뀐 절 회귀(새 결함은 새 ID).
- **결과 파일**: 오라클 결과는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다.

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 맞는 칸이 없음 | 서가를 쓰지 않는다. chief 에게 반환(팀 10 또는 직접). 새 칸이 자주 필요하면 피드백으로 서가 추가 제안 |
| 원문(공고·계약서) 없음 | 분석하지 않고 사용자에게 원문 요청. 일반 템플릿 모드는 브리프에 명시된 경우만, 산출물에 "원문 없음 — 일반형" |
| 법령 현행 확인 불가 | 해당 조항 "현행 미확인" 유지, 게이트 UNVERIFIED 가능성 보고. 통과로 바꾸지 않는다 |
| 우리 자료 부족(`【입력 필요】` 다수) | 초안 + 필요 자료 목록으로 1차 보고하고 멈춘다. 지어내서 채우지 않는다 |
| 작성자 1명 실패 | 1회 재호출. 재실패 시 그 절 "미작성"으로 검토, REQUEST_CHANGES |
| 오라클 미통과가 2회 반복 | 그 항목을 03_review 에 넘기고 검토자가 판정 |
| k-skill 프록시 장애·키 없음 | 공식 사이트 수동 조회 경로를 산출물에 적고 "조회 실패" |
| HWPX 미설치 | .docx(또는 .md)로 산출, "hwpx 미설치 — harness-vendor.sh hwpx" |
| Fable 한도·상주 초과 | 검토자 해산 후 재시도. 못 돌리면 UNVERIFIED 보고 |

## 테스트 시나리오

정상·에러·부분 재실행 시나리오: `references/tests.md`. eval 케이스: E21~E24 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E21,E22,E23,E24`).

## 실행 후 피드백

매 실행 종료 시 묻는다: "칸 선택·역할 매핑·근거 표기 방식에서 고칠 부분이 있나요? 서가에 더할 설계도가 있나요?" 피드백에 따라 catalog(칸·경계) / 역할 파일 / 이 오케스트레이터 / description 을 고치고 `docs/CHANGELOG.md` 에 기록한다. 서가 원문 갱신은 `harness-vendor.sh --check` 로 차이를 본 뒤 사람이 결정한다.
