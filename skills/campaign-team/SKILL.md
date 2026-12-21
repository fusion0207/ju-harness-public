---
name: campaign-team
description: "마케팅 캠페인 오케스트레이터 — 타겟 조사 → 카피·비주얼 컨셉·A/B 계획 병렬 → 품질 리뷰(≤3라운드) → campaign.md. '캠페인 만들어줘', '마케팅 기획', '광고 카피', '비주얼 컨셉', 'A/B 테스트 계획', '프로모션·런칭 기획', '신제품 홍보안'과 후속('카피만 다시', '캠페인 보완')에 사용. 실제 발행·집행은 small-business 플러그인, 시장 조사만은 research-team, 시안 제작은 design-team. 직접 호출이 아니면 chief 경유. 호칭: 데이비드(David)."
---

# Campaign Team — 마케팅 캠페인 제작 오케스트레이터

타겟 시장 조사 · 광고 카피 · 비주얼 컨셉 · A/B 테스트 계획을 반복 품질 리뷰와 함께 만들어 하나의 캠페인 패키지(`campaign.md`)로 통합한다.

## 실행 주체

이 문서는 팀장 **데이비드**(`campaign-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/campaign-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> campaign-team direct` 로 연다(팀장 소환 요구 면제).

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

## 실행 모드: 하이브리드

| Phase | 모드 | effort(참고) | 이유 |
|-------|------|------------|------|
| 1 준비 | 리더(오케스트레이터) | `xhigh` | 편성 오류가 가장 비싸다 |
| 2 시장 조사 | 서브 에이전트 1명 | `high` | 단독 조사, 팀 통신 불필요 |
| 3 제작 | 에이전트 팀 3명 | `high` | 카피↔비주얼 정합, 변형안→테스트 변수 전달에 실시간 통신 필요 |
| 4 품질 리뷰 루프 | 에이전트 팀 (리뷰어 + 제작자 3명 유지) | `xhigh`(리뷰 판정) / `high`(제작자 수정) | 리뷰어→제작자 수정 지시와 재제출이 SendMessage로 오감 |
| 5 통합 | 리더(오케스트레이터) 직접 | `xhigh` | 파일 병합 |
| 5-1 품질 검증(선택) | 서브 에이전트 정밀 검증→최종 검증 순차 | `xhigh` | chief 검증 게이트. 조건부 실행 |
| 6 정리·보고 | 리더 | `xhigh` | 최종 판단·보고 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

`Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있으면(`~/.claude/agents/campaign-*.md`) **팀 모드** — 아래 정의대로 팀원을 소환한다. 없으면(일반 채팅·단독 모드) **한 모델이 역할을 순서대로 바꿔가며** 같은 절차를 수행한다:

- 역할 순서: 시장 조사 → 카피 → 비주얼 → A/B 계획 → 리뷰 루프(≤3라운드: 라운드마다 리뷰어 역할로 판정 → 제작자 역할로 수정)
- 각 역할 착수 전 해당 스킬 문서를 읽는다: 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`.
- SendMessage 공유·조율은 산출물의 '공유 대상'/'계약' 절에 적는 것으로 대체한다.
- 저장소가 없으면 `_workspace/` 파일 대신 응답 본문의 절(같은 제목)로 산출하고, 긴 산출물은 단계별로 나눠 응답한다.
- WebSearch/WebFetch가 없으면 사용자 제공 자료와 모델 지식으로 진행하되 그 주장에 '미검증' 태그를 붙인다.
- 산출물 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행` 을 적는다. 리뷰 라운드·품질 검증을 팀으로 실행한 것처럼 보고하지 않는다(org-model §0과 같은 취지).

## 에이전트 구성

| 팀원 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| researcher | campaign-researcher | sonnet | 타겟 시장 조사(수집) | campaign-market-research | `_workspace/02_researcher_market.md` |
| copywriter | campaign-copywriter | opus | 광고 카피 | campaign-copywriting | `_workspace/03_copywriter_copy.md` |
| visual | campaign-visual | opus | 비주얼 컨셉 | campaign-visual-concept | `_workspace/03_visual_concept.md` |
| abtest | campaign-abtest | opus | A/B 테스트 계획 | campaign-ab-test-plan | `_workspace/03_abtest_plan.md` |
| reviewer | campaign-reviewer | fable | 반복 품질 리뷰(도메인 검증) | campaign-quality-review | `_workspace/04_reviewer_round{N}.md` |
| (정밀·최종 검증, 선택) | chief-verifier-detail / -final | fable | 품질 검증(형식·기준 → 판단 품질) | org-model §4.2 | `_workspace/05_gate_detail.md`, `05_gate_final.md` |
| (전략실장, 선택) | chief-strategist(이름 없음) | fable(`effort: max`) | 규제·REDO 갈림 자문 1회 | org-model §5 | `_workspace/04_strategist_advice.md` |
| (리더) | — | 실장 세션(fable xhigh) | 통합 | 이 스킬 | `campaign.md` |

model 값은 `agents/<name>.md`의 `model:`과 같아야 하며, Agent 호출 시 그대로 `model` 매개변수에 넣는다. Fable 동시 상주는 최대 3(실장 + 2) — reviewer가 상주 중이면 정밀·최종 검증을 띄우지 않는다.

## 산출물 경로

실행 디렉토리 `{저장소 루트}/docs/harness/campaign/{slug}/` (slug = 캠페인명 kebab-case, 예: `spring-launch-2026`).

| 파일 | 내용 |
|------|------|
| `_workspace/00_input/brief.md` | 사용자 브리프 정리본 |
| `_workspace/00_tasks.md` | 작업 대장 |
| `_workspace/02_*`, `03_*`, `04_*` | 팀원 산출물 |
| `_workspace/05_gate_detail.md`, `05_gate_final.md` | 품질 검증 판정(선택) |
| `campaign.md` | 최종 캠페인 패키지 |

## 워크플로우

### Phase 0: 컨텍스트 확인
1. 슬러그를 정하고 `{실행디렉토리}/_workspace/` 존재 여부를 본다.
2. 분기:
   - 미존재 → **초기 실행**, Phase 1로
   - 존재 + 사용자가 부분 수정 요청("카피만 다시", "비주얼 보완", "테스트 계획 수정") → **부분 재실행**: 해당 팀원만 재호출(이전 산출물 경로와 사용자 피드백을 프롬프트에 포함) → Phase 4 리뷰 1라운드(변경 항목 + 관련 정합만) → Phase 5 재통합
   - 존재 + 새 브리프/새 제품 → **새 실행**: 기존 `_workspace/`를 `_workspace_{YYYYMMDD_HHMMSS}/`로 이동 후 Phase 1
3. 사용자가 "이전 캠페인 기반으로"라고 하면 이전 실행 디렉토리의 `campaign.md`를 `00_input/previous_campaign.md`로 복사해 팀원 입력에 포함한다.

### Phase 1: 준비 (리더)
1. 사용자 요청에서 제품/서비스·목표·타겟 가설·채널·예산·기간·브랜드 톤·브랜드 자산을 추출해 `_workspace/00_input/brief.md`로 정리한다. 빠진 항목은 "미정"으로 두고 팀원이 가정하게 한다(사용자에게 되묻지 않는다).
2. `_workspace/00_tasks.md` 작업 대장 생성:

| # | 작업 | 담당 | 상태 | 의존 |
|---|------|------|------|------|
| 1 | 시장 조사 | researcher | 대기 | — |
| 2 | 카피 작성 | copywriter | 대기 | 1 |
| 3 | 비주얼 컨셉 | visual | 대기 | 1, 2(메시지) |
| 4 | A/B 계획 | abtest | 대기 | 1, 2·3(변형안) |
| 5 | 리뷰 라운드 1~3 | reviewer | 대기 | 2·3·4 |
| 6 | 패키지 통합 | 리더 | 대기 | 5 |

### Phase 2: 시장 조사
**실행 모드:** 서브 에이전트

```
Agent(name: "researcher", subagent_type: "campaign-researcher", model: "sonnet",
      prompt: "실행 디렉토리 {path}. campaign-market-research 스킬 절차로 brief.md를 조사해
               _workspace/02_researcher_market.md 작성. 반환: 핵심 인사이트 5줄 + 미확인 항목.")
```
반환값을 받으면 작업 대장 #1을 완료로 바꾼다. 조사가 "자료 부족"이면 그대로 진행하되 최종 패키지에 표기한다.

### Phase 3: 제작
**실행 모드:** 에이전트 팀 (단일 메시지에서 3개 Agent 병렬, `run_in_background: true`)

각 프롬프트에 공통으로: 실행 디렉토리, 읽을 입력 파일, 자기 스킬명, 출력 경로, 동료 이름(copywriter·visual·abtest·reviewer), "완료 시 리더에게 파일 경로와 요약을 반환하고 00_tasks.md 자기 행을 완료로 갱신".

**팀 통신 규칙:**
- copywriter → visual: 핵심 메시지·톤 키워드·헤드라인 후보(초안 즉시)
- visual → copywriter: 카피 배치 제약(규격별 글자 수)
- copywriter·visual → abtest: 변형안 목록과 차이 변수
- abtest → copywriter·visual: 단일 변수 확인 질의, 변형 추가 요청
- 팀원 → 리더: 완료 알림

리더는 세 팀원의 완료 반환을 기다린다. 한 팀원이 완료됐는데 다른 팀원이 그 결과를 아직 안 받았다는 신호(예: visual이 "카피 수신 전 가안")가 있으면 SendMessage로 해당 팀원에게 파일 경로를 전달한다.

### Phase 4: 품질 리뷰 루프
**실행 모드:** 에이전트 팀 (reviewer 추가, 제작자 3명은 유지)

```
라운드 N = 1
반복:
  Agent(name: "reviewer", subagent_type: "campaign-reviewer", model: "fable",
        prompt: "라운드 {N}. 실행 디렉토리 {path}. campaign-quality-review 스킬로 03_* 세 파일을 판정,
                 _workspace/04_reviewer_round{N}.md 작성. FIX/REDO는 담당 제작자에게 SendMessage.
                 반환: PASS/FIX/REDO 개수, 종료 판단(종료|계속|사용자 판단 요청), 미해결 항목.")
  종료 판단이 "종료" → 루프 탈출
  "사용자 판단 요청" → 선택지와 함께 사용자에게 보고하고 중단
  "계속" 이고 N < 3 →
      FIX/REDO를 받은 제작자가 재제출할 때까지 대기(제작자 반환 또는 SendMessage 수신)
      (제작자가 이미 종료된 경우: 같은 name으로 Agent 재호출, 프롬프트에 리뷰 리포트 경로와 "자기 몫만 수정" 명시)
      N += 1
  N == 3 이고 FIX 잔여 → 경고와 함께 통과(리뷰어가 미해결 항목 기록)
```
라운드마다 작업 대장 #5의 상태에 "라운드 N 완료 / 잔여 FIX n"을 적는다. 루프가 끝나면 reviewer를 해산한다(Fable 상주 해제).

**전략실장 자문(선택, 1회):** 3라운드 후에도 REDO가 남거나 규제 판단(예: 표시광고 표현 허용 여부)이 리뷰어·제작자 사이에서 갈리면, `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`, 역할 파일 `effort: max`)로 1회 호출한다. 자문 요청서(배경 1문단 · 잠정 판단과 갈림점 · 판정 요청·답변 형식)만 주고 세션 맥락은 주지 않는다. 결과를 `_workspace/04_strategist_advice.md`에 저장하고 리더가 판정한다. 호출 횟수는 보고에 적는다.
- 외부 교차검증(선택): 규제 리스크·주장 근거 판단이 갈리면 `python ~/.claude/skills/chief/scripts/call-codex.py --file <산출물>`로 2차 의견을 받는다(종료코드 2면 생략하고 보고에 명시). 판정이 갈리면 병기.

### Phase 5: 패키지 통합 (리더)
1. `02_*`, `03_*` 최종본, 마지막 `04_reviewer_round{N}.md`를 읽는다.
2. `campaign.md` 작성:

```
# 캠페인 패키지: {캠페인명}
## 1. 개요 (목표·타겟·채널·기간, 브리프 요약)
## 2. 시장 인사이트 (조사 요약 5줄 + 페르소나 요약)
## 3. 핵심 메시지·톤 가이드
## 4. 채널별 카피 (최종본 + 변형안 비교표)
## 5. 비주얼 컨셉 (추천안·팔레트·규격·제작 브리프)
## 6. A/B 테스트 계획 (실험 매트릭스·표본·판정 절차)
## 7. 규제·리스크 체크 결과
## 8. 품질 리뷰 이력 (라운드별 PASS/FIX/REDO 표)
## 9. 미해결 항목·가정·다음 단계 (커넥터 집행은 small-business 플러그인 안내)
## 부록: 출처 목록
```
3. 상충하는 내용(예: 조사 권고와 카피 선택이 다름)은 삭제하지 않고 출처를 병기한다.
4. 작업 대장 #6 완료.

### Phase 5-1: 품질 검증 (선택) — **실행 모드: 서브 에이전트, effort `xhigh`**

**조건:** 사용자가 요청했거나, 규제 리스크 항목(7절)이 미해결로 남았거나, 이 패키지가 대외 집행 직전이면 실행한다. 그 외에는 생략하고 보고에 "품질 검증 생략"을 적는다.

1. reviewer 해산 확인(Fable 동시 상주 ≤3).
2. `Agent(subagent_type: "chief-verifier-detail", model: "fable")` — 프롬프트에는 `campaign.md` 경로와 판정 기준(형식·브리프 기준 충족·명백한 오류)만 준다. 출력 `_workspace/05_gate_detail.md`(항목별 통과/반려).
3. 정밀 검증 통과분만 `Agent(subagent_type: "chief-verifier-final", model: "fable")` — 정밀 검증 통과 목록만 전달하고 정밀 검증의 판정 근거는 주지 않는다. 판단 품질을 보고 통과/반려를 결정, 출력 `_workspace/05_gate_final.md`.
4. 반려 항목은 해당 제작자(같은 name으로 재호출)가 수정 → `campaign.md` 재통합 → 정밀 검증부터 재검증 **1회**. 재반려는 경고와 함께 통과시키고 9절에 노출 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).
5. 정밀·최종 검증이 안전 분류기 폴백으로 Opus로 바뀌었으면 판정 파일에 "실사용 모델"을 적게 하고, 리더가 가중치를 낮춰 재검토한다.

### Phase 6: 정리·보고
1. `_workspace/` 보존(삭제 금지).
2. 사용자에게 보고: `campaign.md` 경로 · **편성표**(팀원·model·effort·구역) · **검증 결과**(리뷰 라운드 수와 PASS/FIX/REDO 잔여, 품질 검증 실행 여부와 통과/반려/재검증 횟수, Fable 폴백 발생 여부) · **자문·외부 교차검증 호출 건수**(전략실장 0~1회) · 조사 미확인 항목 · 다음 단계.
3. 피드백 요청: "카피·비주얼·테스트 계획 중 손볼 부분이 있나요? 팀 구성이나 리뷰 기준을 바꾸고 싶은 점이 있나요?" (없으면 넘어간다)

## 데이터 흐름

```
brief.md ─→ [researcher] ─→ 02_researcher_market.md
                                   │
              ┌────────────────────┼────────────────────┐
              ↓                    ↓                    ↓
        [copywriter] ←──메시지/제약──→ [visual]          [abtest]
              │  └──────변형안────────────┴──────변형안────┘ ↑
              ↓                    ↓                    ↓
     03_copywriter_copy.md  03_visual_concept.md  03_abtest_plan.md
              └────────────────────┼────────────────────┘
                                   ↓
                     [reviewer] ─→ 04_reviewer_round{N}.md
                        │ FIX/REDO → SendMessage → 제작자 재제출 (≤3라운드)
                                   ↓
                     [리더 통합] ─→ campaign.md
                                   ↓
                  [정밀 검증 fable] ─→ 05_gate_detail.md ─→ [최종 검증 fable] ─→ 05_gate_final.md
                        │ 반려 → 제작자 수정 → 재통합 → 정밀 검증부터 재검증 (1회)
```

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 한국어 산문 정찰 + 체크리스트(글자 수·금칙어)**: `/humanize-scan  (통합 직후, 게이트 전)`. 실패 시: 변경률 30% 경고·50% 중단 규칙 유지. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| researcher 실패 | 1회 재시도. 재실패 시 브리프만으로 제작 진행, 패키지에 "조사 미반영" 명시 |
| 제작자 1명 실패 | 1회 재시도(같은 name). 재실패 시 해당 산출물 없이 리뷰·통합, 패키지에 누락 명시 |
| 제작자 과반(2명+) 실패 | 사용자에게 알리고 진행 여부 확인 |
| 팀원 간 메시지 미도달(가안 표기 잔존) | 리더가 파일 경로를 SendMessage로 직접 전달 |
| 리뷰어 "사용자 판단 요청"(REDO/규제 잔여) | 선택지 제시 후 중단, 사용자 결정 후 부분 재실행 |
| 3라운드 후 FIX 잔여 | 경고 통과, 미해결 항목을 campaign.md 9절에 노출 |
| 3라운드 후 REDO·규제 판단 갈림 | 전략실장 자문 1회 → 리더 판정, 그래도 갈리면 사용자 판단 요청 |
| 품질 검증 재반려 | 등급 L/XL이면 **멈추고 사용자 결정**(`~/ju-harness-public/rules/verification-verdicts.md` §4, 산출물 상단에 '품질 검증 미승인' 표기). S/M만 경고와 함께 통과, 반려 사유를 9절에 노출 |
| 정밀·최종 검증 Fable 폴백(Opus 전환) | 판정 파일에 실사용 모델 기록, 리더가 가중치 낮춰 재검토 |
| 산출물 간 상충 | 삭제하지 않고 출처 병기 |
| 타임아웃 | 현재까지 산출물로 통합, 미완 팀원 표시 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. eval 케이스: E10 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E10`). 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

