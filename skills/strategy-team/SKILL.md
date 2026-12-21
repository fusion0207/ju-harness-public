---
name: strategy-team
description: "사업전략 오케스트레이터 — 리서치(research-team 재사용) → 데이터 분석·사업전략·재무전략 병렬 → 레드팀 → strategy.md + ir-deck.md. '사업전략', '전략기획', '사업기획서', '신사업 검토', '시장 진입·가격 전략', '투자계획', '자금조달', 'IR·피치덱', '재무전략·손익 추정', '경영 분석'과 후속('재무만 다시', 'IR 덱 수정', '시나리오 재계산')에 사용. 지금 숫자의 원가·마진은 cost-team, 캠페인은 campaign-team. 직접 호출이 아니면 chief 경유. 호칭: 마이클(Michael)."
---

# Strategy Team — 사업전략 오케스트레이터

경영 과제 하나를 받아 리서치 → 분석·전략·재무 → 레드팀 검증 → 독자별 문서까지 한 흐름으로 만든다. 팀 산출물은 모두 `docs/harness/strategy/{slug}/`에 남는다.

## 실행 주체

이 문서는 팀장 **마이클**(`strategy-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/strategy-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> strategy-team direct` 로 연다(팀장 소환 요구 면제).

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

**외부 참고 서가:** 설계도 `references/h100/`(harness-100: 43 창업 런칭·51 투자자 보고·52 시나리오·53 재무 모델 — 하위 스킬 지식만 참고, 편성은 이 문서가 우선). 공공 데이터는 `~/ju-harness-public/skills/lib-team/shelf/k-skill/<도구>/instruction.md`(공개 조회 전용 — 우리 데이터 질의 금지, 공식 키 우선, npx 금지; 목록 `lib-team/references/catalog.md` E) — KOSIS·ECOS·DART·LOCALDATA·점포 생존 레이더. 정부과제 계획서·제안서·계약 검토는 lib-team(듀이).

## 실행 모드: 하이브리드

| Phase | 모드 | effort(참고) | 이유 |
|-------|------|------------|------|
| 1 준비 | 오케스트레이터 | `xhigh` | 편성 오류가 가장 비싸다 |
| 2 리서치 | 스킬 재사용(research-team) | research-team 규칙 | 리서치 하네스가 이미 다각도 조사+교차 검증을 제공 |
| 3 분석·전략·재무 | 에이전트 팀(3명 병렬 + SendMessage) | `high` | 수치↔전략↔재무가 서로의 입력. 실시간 조율이 품질을 결정 |
| 4 레드팀(+자문 훅) | 서브 1명 (+전략실장·Codex 선택) | `xhigh`(판정) / `high`(팀원 재수정) | 독립 검증. 팀과 분리되어야 객관성 유지 |
| 5 문서화 | 서브 1명 | `high` | 편집 작업. 통신 불필요 |
| 5-1 품질 검증(기본 실행) | 서브 정밀 검증→최종 검증 순차 | `xhigh` | 투자·재무 판단 산출물은 민감 산출물 |
| 6 정리·보고 | 오케스트레이터 | `xhigh` | 최종 판단·보고 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

`Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있으면(`~/.claude/agents/strategy-*.md`) **팀 모드** — 아래 정의대로 팀원을 소환한다. 없으면(일반 채팅·단독 모드) **한 모델이 역할을 순서대로 바꿔가며** 같은 절차를 수행한다:

- 역할 순서: brief → 리서치(`research-team` 스킬이 있으면 호출, 없으면 축약 조사) → 데이터 분석 → 전략 → 재무 → 레드팀 → IR 문서화
- 각 역할 착수 전 해당 스킬 문서를 읽는다: 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`.
- SendMessage 공유·조율은 산출물의 '공유 대상'/'계약' 절에 적는 것으로 대체한다.
- 저장소가 없으면 `_workspace/` 파일 대신 응답 본문의 절(같은 제목)로 산출하고, 긴 산출물은 단계별로 나눠 응답한다.
- WebSearch/WebFetch가 없으면 사용자 제공 자료와 모델 지식으로 진행하되 그 주장에 '미검증' 태그를 붙인다.
- 산출물 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행` 을 적는다. 레드팀·품질 검증·전략실장 자문을 팀으로 실행한 것처럼 보고하지 않는다(org-model §0과 같은 취지).

## 에이전트 구성

| 팀원 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| (research-team) | 스킬 호출 | research-team 규칙 | 시장·경쟁·고객·규제 조사+교차 검증 | research-team | `docs/harness/research/{slug}/research-report.md` |
| analyst | strategy-analyst | opus | 내부 데이터 읽기 전용 집계·시나리오 수치 | strategy-data-analysis | `_workspace/03_analyst_analysis.md` |
| planner | strategy-planner | opus | 전략 옵션·로드맵·KPI·사업기획 | strategy-planning | `_workspace/03_planner_strategy.md` |
| finance | strategy-finance | opus | 3개년 추정·민감도·자금조달·투자계획 | strategy-finance-plan | `_workspace/03_finance_plan.md` |
| reviewer | strategy-reviewer | fable | 레드팀 검증·정합성·판정(도메인 검증) | strategy-red-team | `_workspace/04_reviewer_report.md` |
| (전략실장, 선택) | chief-strategist(이름 없음) | fable(`effort: max`) | 전략 옵션·재무 가정 갈림 자문 1회 | org-model §5 | `_workspace/04_strategist_advice.md` |
| (외부 용역자문, 선택) | Codex CLI(`call-codex.py`) | gpt-5.6-sol xhigh | 모델 간 교차검증 | org-model §7 | `_workspace/04_codex_review.md` |
| ir | strategy-ir | opus | 전략 보고서·IR 덱·기관 요약 | strategy-ir-deck | `strategy.md`, `ir-deck.md` |
| 정밀·최종 검증(기본 실행) | chief-verifier-detail / -final | fable | 품질 검증(형식·기준 → 판단 품질) | org-model §4.2 | `_workspace/05_gate_detail.md`, `05_gate_final.md` |
| (리더) | — | 실장 세션(fable xhigh) | 편성·통합·보고 | 이 스킬 | — |

model 값은 `agents/<name>.md`의 `model:`과 같아야 하며, Agent 호출 시 그대로 `model` 매개변수에 넣는다. Fable 동시 상주는 최대 3(실장 + 2) — reviewer·전략실장은 반환 후 소멸하므로 정밀·최종 검증 소환 전 남아 있는 Fable 팀원이 없는지 확인한다.

## 워크플로우

### Phase 0: 컨텍스트 확인

1. slug 결정(과제 kebab-case, 예: `b2b-expansion-2027`). 실행 디렉토리 `R = {저장소 루트}/docs/harness/strategy/{slug}/`.
2. `R/_workspace/` 존재 여부로 분기:
   - **미존재** → 초기 실행. Phase 1로.
   - **존재 + 부분 수정 요청**("재무만 다시", "IR 덱 수정", "시나리오 바꿔서") → 부분 재실행. 해당 Phase의 에이전트만 재호출하고 이전 산출물 경로와 피드백을 프롬프트에 넣는다. 재무·분석이 바뀌면 Phase 4(reviewer 라운드 추가)와 Phase 5는 다시 돈다.
   - **존재 + 새 과제/새 데이터** → 새 실행. 기존을 `R/_workspace_{YYYYMMDD_HHMMSS}/`로 이동 후 Phase 1.

### Phase 1: 준비 (오케스트레이터)

1. 사용자 입력에서 파악: 경영 질문, 내려야 할 결정, 기간(1년/3년), 독자(경영진/투자자/은행/내부), 산출 형식(md/pptx/xlsx), 제공 데이터(파일 경로·DB·붙여넣기), 사업 맥락(사용자 설명 또는 저장소 문서에서 파악). 불명확한 항목은 둘 중 하나로 채운다.
   - 평소: 합리적 가정으로 채우고 brief 에 "가정"으로 표기한다.
   - 스타트업 자문 착수에서 사용자가 바로 답할 수 없는 결정(상대 회사의 수치·계약·운영 사실에 달린 것): 가정으로 메우지 않고 상대 회사(예: 자문 대상 스타트업)가 채울 질문지 `R/_workspace/01_questionnaire.md`(번호 질문 · 왜 묻는지 한 줄 · 답 형식 · 기한)로 만들어 사용자에게 전달을 요청한다. 회신 전 항목은 brief 에 "질문지 대기"로 두고, 그 항목에 기대는 분석은 시나리오로만 쓴다. 실장 인터뷰 모드(`skills/chief/references/interview-mode.md`)를 거쳤으면 그 확정 답을 먼저 반영한다.
2. **프로젝트 규약·데이터 소스 파악**: 저장소가 있으면 `CLAUDE.md`/`README`를 읽어 사업 맥락과 데이터 소스(DB·헬퍼·주의 사항)를 파악한다. 대상 저장소에 `.harness/team-refs/strategy-team.md` 가 있으면 로드한다. 저장소가 없으면 사용자 제공 데이터(엑셀·CSV·붙여넣기)만 원천으로 삼는다.
3. `R/_workspace/` 생성, `01_brief.md` 작성(위 항목 + 데이터 소스 + 분석 질문 초안 + 리서치 주제).
4. `00_tasks.md` 작성:
   ```
   | 작업 | 담당 | 상태 | 의존 |
   | 리서치 | research-team | 대기 | - |
   | 데이터 분석 | analyst | 대기 | 리서치 |
   | 전략 수립 | planner | 대기 | 리서치 |
   | 재무 추정 | finance | 대기 | 분석 카드 |
   | 레드팀 | reviewer | 대기 | 분석·전략·재무 |
   | 문서화 | ir | 대기 | 레드팀 |
   ```

### Phase 2: 리서치 — **실행 모드: 스킬 재사용**

1. 사용자가 기존 리서치 경로를 줬으면 그것을 쓴다.
2. 아니면 `Skill` 도구로 `research-team`을 호출한다. 인자: 주제 = brief의 리서치 주제(시장 규모·추세, 경쟁사 전략·가격, 고객 니즈, 규제·정책), 목적 = 사업전략 수립, 독자 = 전략팀.
3. 결과 경로를 `R/_workspace/02_research/README.md`에 링크로 기록(`docs/harness/research/{slug}/research-report.md`, `_workspace/03_verifier_matrix.md`).
4. **폴백:** `research-team` 스킬이 없거나 실패하면 Phase 3의 analyst 프롬프트에 "WebSearch로 축약 조사(출처 2개 이상/주장) 후 `02_research/fallback_findings.md`에 저장"을 추가하고 진행한다. 보고서에 "축약 조사 사용"을 명시한다.

### Phase 3: 분석·전략·재무 — **실행 모드: 에이전트 팀**

단일 메시지에서 3개 Agent를 병렬 호출한다.

| name | subagent_type | model | run_in_background | 프롬프트 핵심 |
|------|--------------|-------|-------------------|--------------|
| analyst | strategy-analyst | opus | true | R 경로, brief, 리서치 경로, 제공 데이터 경로. "핵심 수치 카드 완성 즉시 planner·finance에 SendMessage". DB는 읽기 전용 |
| planner | strategy-planner | opus | true | R 경로, brief, 리서치 경로. "옵션 초안 즉시 finance에 전달, analyst 수치 요청" |
| finance | strategy-finance | opus | true | R 경로, brief. "analyst 카드·planner 옵션 수신 후 제약 통보". 계산은 스크립트 |

각 프롬프트에 공통으로: 동료 이름(analyst/planner/finance), `00_tasks.md` 갱신 의무, 산출 경로, 부분 재실행이면 이전 산출물 경로+피드백.

**팀원 간 통신 규칙**
- analyst → planner·finance: 핵심 수치 카드(파일 경로 + 5줄)
- planner → finance: 옵션 초안(옵션·가정·투자 규모) / planner → analyst: 옵션별 필요 수치
- finance → planner: 실행가능성 제약(현금 부족 시점·조달 필요) / finance → analyst: 기초 수치 요청
- 리더(오케스트레이터)는 완료 알림을 기다리며 개입하지 않는다. 30분 이상 한 팀원이 멈추면 SendMessage로 상태를 묻는다.

**완료 조건:** 세 산출물 존재 + `00_tasks.md` 세 행 완료.

### Phase 4: 레드팀 검증 — **실행 모드: 서브 에이전트**

1. `Agent(name: "reviewer", subagent_type: "strategy-reviewer", model: "fable")` — 입력: `03_*.md` 세 파일, brief, 리서치 경로. 출력 `04_reviewer_report.md`.
2. 판정 처리:
   - 모두 PASS → Phase 5.
   - FIX/REDO → 해당 에이전트를 서브로 1회 재호출(이전 산출물 경로 + 지적 목록 ID). 수정 후 reviewer를 재호출해 "라운드 R2" 절 추가.
   - R2에도 REDO → **멈추고 사용자 결정**(재무·투자 = XL, `~/ju-harness-public/rules/task-grade-routing.md` 루프 정책). 산출물 상단에 '레드팀 미통과'를 적고 통과처럼 보고하지 않는다.
3. 루프 상한 1회(R2까지).
4. **자문 훅(선택):** reviewer 판정 뒤에도 전략 옵션 선택이나 재무 핵심 가정(성장률·마진·조달 구조)이 planner↔finance↔reviewer 사이에서 갈리면 —
   - `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`, 역할 파일 `effort: max`)로 **1회** 호출한다. 자문 요청서(배경 1문단 · 잠정 판단과 갈림점 · 판정 요청·답변 형식)만 주고 세션 맥락은 주지 않는다. 결과 `_workspace/04_strategist_advice.md`.
   - 이어서 외부 교차검증: `python ~/.claude/skills/chief/scripts/call-codex.py --file _workspace/04_reviewer_report.md`(대상 산출물 본문과 같은 자문 요청서를 담은 파일). 종료코드 2(Codex CLI 미설치·미로그인)면 생략하고 보고에 명시. 결과 `_workspace/04_codex_review.md`.
   - 전략실장과 Codex의 판정이 갈리면 리더가 근거를 비교해 결정하고 두 의견을 최종 문서 "결정 필요"에 병기한다. 호출 건수는 보고에 적는다.

### Phase 5: 문서화 — **실행 모드: 서브 에이전트**

`Agent(name: "ir", subagent_type: "strategy-ir", model: "opus")` — 입력: `03_*.md`, `04_reviewer_report.md`, (있으면) `04_strategist_advice.md`·`04_codex_review.md`, brief(독자·형식). 출력 `R/strategy.md`, `R/ir-deck.md`, 필요 시 `R/bank-summary.md`. pptx/xlsx 요청이면 해당 스킬이 있을 때만 변환 지시.

### Phase 5-1: 품질 검증 (기본 실행) — **실행 모드: 서브 에이전트, effort `xhigh`**

투자·재무 판단이 담긴 `strategy.md`·`ir-deck.md`는 민감 산출물이므로 **사용자가 생략을 말하지 않는 한 실행**한다.

1. Fable 팀원 잔존 확인(reviewer·전략실장은 소멸 상태여야 함, 동시 상주 ≤3).
2. `Agent(subagent_type: "chief-verifier-detail", model: "fable")` — 프롬프트에는 `strategy.md`·`ir-deck.md` 경로와 판정 기준(형식·brief 기준 충족·수치 표기 오류·출처 누락 같은 명백한 오류)만 준다. 출력 `_workspace/05_gate_detail.md`(항목별 통과/반려).
3. 정밀 검증 통과분만 `Agent(subagent_type: "chief-verifier-final", model: "fable")` — 정밀 검증 통과 목록만 전달하고 정밀 검증의 판정 근거는 주지 않는다. 판단 품질(가정의 타당성·결론과 근거의 연결·독자 적합)을 보고 통과/반려를 결정, 출력 `_workspace/05_gate_final.md`.
4. 반려 항목은 원인 에이전트(planner/finance/analyst/ir)를 서브로 재호출해 수정 → ir 재문서화 → 정밀 검증부터 재검증 **1회**. 재반려는 경고와 함께 통과시키고 최종 문서 "미해결 리스크"에 노출 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).
5. 정밀·최종 검증이 안전 분류기 폴백으로 Opus로 바뀌었으면 판정 파일에 "실사용 모델"을 적게 하고, 리더가 가중치를 낮춰 재검토한다.

### Phase 6: 정리·보고

1. `_workspace/` 보존.
2. 사용자에게 보고: 최종 파일 경로 · **편성표**(팀원·model·effort·구역) · **검증 결과**(레드팀 R1/R2 판정, 품질 검증 통과/반려/재검증 횟수 또는 생략 사유, Fable 폴백 발생 여부) · **자문·외부 교차검증 호출 건수**(전략실장 0~1회, Codex 0~1회와 일치/불일치) · 결정 필요 사항 · 미해결 리스크 · 누락(리서치 폴백·DB 미집계 등).
3. 피드백 요청: "결과에서 개선할 부분이 있나요? 팀 구성이나 흐름에서 바꾸고 싶은 점이 있나요?"

## 데이터 흐름

```
사용자 → [Phase 1 brief] → [Phase 2 research-team] → research-report.md
                                      │
        ┌─────────────────────────────┴───────────────────┐
   [analyst] ──카드──→ [planner] ──옵션──→ [finance]
        ↑                  ↑                  │
        └──수치 요청────────┘←──제약 통보──────┘
        ↓                  ↓                  ↓
 03_analyst_analysis  03_planner_strategy  03_finance_plan
        └──────────────────┼──────────────────┘
                     [reviewer fable] → 04_reviewer_report (FIX → 1회 재수정)
                           ↓ (선택: 갈림) [전략실장 fable max] → [Codex] → 04_*_advice/review
                        [ir] → strategy.md · ir-deck.md
                           ↓ (기본 실행)
             [정밀 검증 fable] → 05_gate_detail → [최종 검증 fable] → 05_gate_final (반려 → 수정 → 재검증 1회)
```

## 산출물 경로

| 산출물 | 경로 |
|--------|------|
| 브리프·작업 대장 | `R/_workspace/01_brief.md`, `00_tasks.md` |
| 리서치 링크 | `R/_workspace/02_research/README.md` |
| 분석·전략·재무 | `R/_workspace/03_analyst_analysis.md`, `03_planner_strategy.md`, `03_finance_plan.md` |
| 레드팀 | `R/_workspace/04_reviewer_report.md` |
| 자문(선택) | `R/_workspace/04_strategist_advice.md`, `04_codex_review.md` |
| 품질 검증 | `R/_workspace/05_gate_detail.md`, `05_gate_final.md` |
| 최종 | `R/strategy.md`, `R/ir-deck.md`, (선택) `R/bank-summary.md` |

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 숫자 정합(표 합계·비율·합산 식·같은 지표 다른 값)**: `python3 ~/ju-harness-public/scripts/oracles/oracle-numbers.py R/strategy.md R/ir-deck.md R/_workspace/03_finance_plan.md --out R/_workspace/03_oracle_numbers.md`. 실패 시: T1~T3 불일치는 finance/analyst 가 고친 뒤 reviewer 소환. T4 는 시점·정의를 문장에 명시. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| research-team 없음/실패 | analyst 축약 조사 폴백, 보고서에 명시 |
| DB 접속 실패 | analyst가 제공 파일·벤치마크로 대체, "DB 집계 미수행" 명시 |
| 팀원 1명 실패 | 1회 재호출(이전 부분 산출물 경로 포함). 재실패 시 해당 산출물 없이 진행, reviewer·ir에 "미수집: {영역}" 전달 |
| 팀원 과반(2명 이상) 실패 | 사용자에게 알리고 진행 여부 확인 |
| 산출물 간 수치 상충 | 삭제하지 않고 reviewer가 판정, 판단 불가는 "결정 필요"로 최종 문서에 병기 |
| reviewer R2에도 REDO | 멈추고 사용자 결정(XL fail-closed). 산출물 상단 '레드팀 미통과' 표기, 미해결 리스크 절에 사유 |
| 전략 옵션·재무 가정 갈림 | 전략실장 1회 → Codex 교차검증 → 리더 판정, 병기 |
| Codex CLI 미설치·미로그인(종료코드 2) | 외부 교차검증 생략, 보고에 명시 |
| 품질 검증 재반려 | 등급 L/XL이면 **멈추고 사용자 결정**(`~/ju-harness-public/rules/verification-verdicts.md` §4, 산출물 상단에 '품질 검증 미승인' 표기). S/M만 경고와 함께 통과, 사유를 미해결 리스크에 노출 |
| 정밀·최종 검증 Fable 폴백(Opus 전환) | 판정 파일에 실사용 모델 기록, 리더가 가중치 낮춰 재검토 |
| 타임아웃(팀원 무응답) | SendMessage로 상태 확인 → 무응답 시 부분 산출물로 진행 |
| pptx/xlsx 스킬 없음 | 마크다운으로 마치고 변환 미수행 보고 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. eval 케이스: E08, E13 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E08,E13`). 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

## 부분 재실행 예시

- "재무 부분만 다시, 거점 수 가정 30개로" → Phase 0 부분 재실행 → finance 재호출(이전 `03_finance_plan.md` + 가정 F1=30) → reviewer R{n+1} → ir 갱신.
- "IR 덱만 투자자용 말고 은행용으로" → ir만 재호출(`bank-summary.md` 생성).
