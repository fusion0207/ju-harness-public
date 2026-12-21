---
name: cost-team
description: "원가 감시 오케스트레이터(활성) — 운영 중인 사업(수수료·유통 마진·지점/품목 원가·정산, PG 수수료·환불·구독 등)의 지금 숫자를 코드·장부·규칙 3층에서 보고, 새는 돈을 금액 추정·재현 스크립트와 함께 cost-report.md로. '원가 점검', '마진 왜 떨어졌어', '원가율', '수수료 계산 맞는지', '환불 손익', '정산 대조', '새는 돈', '단위경제', '가격/수수료 바꾸면', '월간 원가 감시'와 후속('이번 달 수치로', '매장별로')에 사용. 3개년 추정·조달은 strategy-team, 코드 결함 전반은 audit-team. 직접 호출이 아니면 chief 경유. 호칭: 월튼(Walton)."
---

# Cost Team — 원가 감시 오케스트레이터

사업의 숫자는 세 곳에 따로 산다. **코드**(요금·수수료·마진 계산 로직), **장부**(정산서·PG 정산·회계 집계), **규칙**(계약서·정책 문서의 요율). 셋이 어긋나는 지점이 곧 새는 돈이다. 이 팀은 세 층을 각자 맡은 전문가가 동시에 보고, 검산자가 숫자를 다시 돌려 확인한 뒤 한 리포트로 합친다. 계획 수준의 추정(3개년 손익·투자)은 strategy-team의 일이고, 이 팀은 **지금 돌아가는 사업에서 실제로 새는 금액**을 찾는다.

## 실행 주체

이 문서는 팀장 **월튼**(`cost-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/cost-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> cost-team direct` 로 연다(팀장 소환 요구 면제).

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 단, 이 팀의 산출물은 재무 숫자이므로 등급이 **XL에서 시작**하고(`~/ju-harness-public/rules/task-grade-routing.md`) 품질 검증(정밀 검증 → 최종 검증)이 기본 실행이다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.
- **인접 팀 경계.** 계획 재무(추정·조달) → strategy-team. 코드 결함 전반 → audit-team. 집계 테이블·파이프라인 설계 → datapipe-team. 이 팀이 찾은 누수를 고치는 일은 webdev-pipeline(코드) 또는 사용자(정책·계약)에게 넘긴다. 이 팀은 코드와 장부를 **수정하지 않는다**.

## 민감 데이터 규칙 (이 팀의 불변)

- 거래 금액·고객명·매장별 실적·정산서 원본은 **외부 모델 표면(Codex·파트너)으로 보내지 않는다**. Codex 교차검증은 숫자를 지운 로직 발견(코드 패턴·계산식)에 한해, 마스킹 파일(`04_codex_input.md`)을 만든 뒤에만 한다.
- 원본 데이터(export·정산서)는 `D/_workspace/01_data/`에만 두고, 저장소의 `.gitignore`에 `_workspace/`가 있는지 Phase 1에서 확인한다. 없으면 **추가를 제안**한다(삭제·강제 커밋 금지).
- 최종 리포트에는 집계 수치와 식만 남긴다. 개인 식별 정보는 쓰지 않고, 매장·고객은 코드(S01, C-17)로 쓴다.
- DB는 읽기 전용 접속만 쓴다. 운영 DB 접속 문자열만 있으면 **읽기 전용 복제본·export가 있는지 먼저 묻고**, 없으면 export 요청으로 대체한다. 쓰기 쿼리·마이그레이션은 어떤 경우에도 하지 않는다.

**외부 참고 서가:** 공공 데이터는 `~/ju-harness-public/skills/lib-team/shelf/k-skill/<도구>/instruction.md`(공개 조회 전용 — 우리 데이터 질의 금지, 공식 키 우선, npx 금지; 목록 `lib-team/references/catalog.md` E) — 원재료 시세 KAMIS, 물가 ECOS. 우리 원가·매입 데이터는 어떤 외부 질의에도 넣지 않는다.

## 실행 모드: 하이브리드

| Phase | 모드 | effort(참고) | 이유 |
|-------|------|------------|------|
| 1. 준비 | 리더 단독 | `xhigh` | 데이터 소스·기간·요율 기준을 잘못 잡으면 전부 다시 |
| 2. 3층 분석 | 에이전트 팀 (3명 병렬) | `high` | 코드 요율 ≠ 장부 요율 같은 교차 발견은 분석 중에 서로 통보해야 잡힌다 |
| 3. 검산·병합 | 서브 에이전트 (1명, fable) | `xhigh` | 숫자를 독립적으로 다시 돌리는 사람은 분석자와 말을 섞지 않는다 |
| 3.5 품질 검증(기본)·자문·외부 교차검증(마스킹 후 선택) | 서브 에이전트 순차 | `xhigh` | 재무 산출물 = XL |
| 4. 보고 | 리더 단독 | `xhigh` | 금액·확신도·결정 필요를 사용자에게 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

| 환경 | 판별 | 진행 |
|------|------|------|
| **팀 모드** | `Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있다(`~/.claude/agents/cost-*.md`; 맥 Claude Code 세션) | 아래 워크플로우 그대로 |
| **단독 모드** | `Agent` 도구가 없다(일반 채팅 등) | 한 모델이 마진 분석 → 누수 감사 → 장부 대조 → 검산·병합 순으로 역할을 바꿔 수행 |

단독 모드 규칙:
- 각 역할 착수 전 해당 스킬 문서를 읽는다. 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`. 역할 순서: cost-margin-analysis → cost-leak-audit → cost-ledger-reconcile → cost-report-merge.
- SendMessage 교차 통보는 각 발견 절 끝의 "교차 통보" 절로 대체한다.
- 저장소·DB가 없으면(붙여 넣은 수치·엑셀) 산출물을 응답 본문의 절로 낸다. 계산은 가능하면 코드 실행으로, 불가하면 식을 적고 "검산 필요" 표기.
- 산출물 첫 줄에 `단독 모드 — 팀 병렬·독립 검산·품질 검증 미실행`을 적는다. 검산·게이트를 실행한 것처럼 보고하지 않는다.

## 에이전트 구성

| 팀원 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| analyst | cost-analyst | opus | 마진 구조·단위경제·추세·이상치(품목/매장/채널/상품) | cost-margin-analysis | `_workspace/02_margin_findings.md` |
| leak | cost-leak-auditor | opus | 코드·규칙 층 누수: 요율 하드코딩 불일치, 수수료 미반영, 환불·할인 중복, 반올림·세금 처리, 무료 제공 경로, 자원 누수 | cost-leak-audit | `_workspace/02_leak_findings.md` |
| recon | cost-reconciler | sonnet | 장부 층: 시스템 집계 vs 정산서·PG 정산·회계 수치 대조, 차이 목록 | cost-ledger-reconcile | `_workspace/02_recon_findings.md` |
| verifier | cost-verifier | fable | 검산(스크립트 재실행)·판정·단일 리포트 병합 | cost-report-merge | `cost-report.md` |
| 정밀·최종 검증 (기본) | chief-verifier-detail / -final | fable | 품질 검증: 전수 1차 / 최종 판정 | org-model §4.2 | `_workspace/04_gate_detail.md`, `04_gate_final.md` |
| (선택) 전략실장 | chief-strategist (이름 없음) | fable·max | 가격·요율 정책 판단이 갈릴 때 1회 | org-model §5 | `_workspace/04_advice.md` |

`model` 값은 `agents/<subagent_type>.md`의 `model:`과 같다. analyst·leak는 판단이 섞인 팀장급 작업이라 opus, recon은 대조·집계 크루라 sonnet. Fable은 실장 + 동시 상주 2까지이므로 verifier가 끝난 뒤 정밀·최종 검증을 소환한다.

## 산출물 경로

실행 디렉토리 `D = {저장소 루트}/docs/harness/cost/{slug}/`. slug = `{사업}-{주제}-{YYYYMM}` (예: `acme-margin-202610`, `acme-fee-refund`). 저장소가 없으면 사용자가 지정한 폴더, 없으면 응답 본문.

| 산출물 | 경로 |
|--------|------|
| 입력·요율 기준·작업 대장 | `D/_workspace/00_input.md`, `00_rates.md`, `00_tasks.md` |
| 원본 데이터(커밋 금지) | `D/_workspace/01_data/` |
| 발견 ×3 | `D/_workspace/02_{margin,leak,recon}_findings.md` |
| 재현 스크립트 | `D/_workspace/scripts/*.{py,ts,sql}` (읽기 전용 쿼리만) |
| 검산 로그 | `D/_workspace/03_verify.md` |
| 외부 교차검증(마스킹, 선택) | `D/_workspace/04_codex_input.md`, `04_codex.md` |
| 품질 검증·자문 | `D/_workspace/04_gate_detail.md`, `04_gate_final.md`, `04_advice.md` |
| 이전 리포트 보존 | `D/_workspace/03_cost-report_prev.md` |
| **최종** | `D/cost-report.md` |
| 프로젝트 참조 | 대상 저장소 `.harness/team-refs/cost-team.md` (없으면 생략) |

## 워크플로우

### Phase 0: 컨텍스트 확인

1. slug를 정하고 `D/_workspace/` 존재 여부를 본다.
2. 분기:
   - **없음** → 초기 실행. Phase 1.
   - **있음 + 부분 수정**("누수 항목만 다시", "매장별로 쪼개서", "이번 달 수치로 갱신") → **부분 재실행**. 해당 팀원만 재호출(이전 파일 경로 + 피드백) → verifier 재검산·재병합.
   - **있음 + 새 기간/새 범위** → **새 실행**. `_workspace/` → `_workspace_{YYYYMMDD_HHMMSS}/`, `cost-report.md` → `03_cost-report_prev.md`로 보존 후 Phase 1.
3. **정기 감시 모드**("월간 원가 점검"): 이전 slug의 `cost-report.md`를 `00_input.md`에 "전월 기준선"으로 연결해 추세 비교를 지시한다.

### Phase 1: 준비 (실장 effort `xhigh`)
**실행 모드:** 리더 단독

1. **사업·프로젝트 판별.** 저장소 `CLAUDE.md`/`package.json`/`README`를 읽어 사업을 파악하고, 대상 저장소에 `.harness/team-refs/cost-team.md`(사업 전용 요율 위치·grep 모음)가 있으면 로드한다. 없으면 참조 없이 코드에서 추정하고 "추정" 표기. 새 사업을 반복 감시하게 되면 그 저장소에 같은 형식으로 `.harness/team-refs/cost-team.md` 를 만들자고 제안한다.
2. **요율 기준표 `00_rates.md`.** 세 층의 "정답"을 한 표에 모은다: 항목(수수료·유통 마진·PG 수수료·환불 수수료·구독 요금·양도 수수료…), 규칙 층 값(계약서·정책 문서의 요율과 출처), 코드 층 값(상수·설정 테이블 위치), 장부 층 값(정산서·회계의 실적 요율). 모르는 칸은 비워 두고 팀원이 채운다. **이 표가 세 팀원의 공통 기준이다.**
3. **데이터 소스·기간.** 읽기 전용 DB 접속(개발·복제본) 또는 export 파일(CSV/xlsx) 경로, 분석 기간(기본: 최근 완결 3개월), 비교 기준(전월·전년 동월·예산). 운영 DB 접속만 있으면 민감 데이터 규칙에 따라 멈추고 묻는다. 원본은 `01_data/`로, `.gitignore`에 `_workspace/`가 있는지 확인(없으면 제안).
4. `00_input.md` 작성: 사업·목적(정기 감시/단건 분석/정책 변경 영향/코드 변경 리뷰)·범위·기간·데이터 소스·민감도·이전 기준선·사용자 관심 질문.
5. `00_tasks.md`:
   ```
   | 작업 | 담당 | 상태 | 의존 |
   | 마진 구조·추세 분석 | analyst | todo | 00_rates |
   | 코드·규칙 누수 감사 | leak | todo | 00_rates |
   | 장부 대조 | recon | todo | 00_rates |
   | 검산·병합 | verifier | todo | analyst,leak,recon |
   ```

### Phase 2: 3층 병렬 분석 (실장 effort `high`)
**실행 모드:** 에이전트 팀

단일 메시지에서 3개 `Agent` 호출. 프롬프트에 넣을 것: `D` 절대 경로, `00_input.md`·`00_rates.md` 읽기, 프로젝트 참조 경로(있으면), 자기 스킬 Skill 로드, 출력 파일 경로, 동료 이름(analyst/leak/recon)과 교차 통보 규칙, "모든 수치는 `_workspace/scripts/`에 재현 스크립트를 남기고 결과만 적는다", "원본 데이터는 01_data/ 밖으로 복사하지 않는다", 완료 시 `00_tasks.md` 갱신.

```
Agent(name: "analyst", subagent_type: "cost-analyst",        model: "opus",   run_in_background: true, prompt: …)
Agent(name: "leak",    subagent_type: "cost-leak-auditor",   model: "opus",   run_in_background: true, prompt: …)
Agent(name: "recon",   subagent_type: "cost-reconciler",     model: "sonnet", run_in_background: true, prompt: …)
```

**팀원 간 통신 규칙:**
- leak → analyst: 코드 요율이 `00_rates.md` 규칙 층과 다른 항목(예: 수수료 상수 2% vs 계약 2.5%) → analyst가 그 차이의 금액 영향을 기간 전체로 계산
- analyst → leak: 마진율이 갑자기 꺾인 품목·채널·시점 → leak가 그 시점의 코드 변경(git log)·설정 변경을 추적
- recon → leak/analyst: 장부와 시스템 집계의 차이 항목 → 원인이 코드(leak)인지 집계 정의(analyst)인지 판정 요청
- analyst → recon: 집계 정의(세금 포함 여부·환불 반영 시점·기간 경계) → recon이 같은 정의로 대조
- 통보받은 쪽은 반영하고 출처를 적는다. 상충은 삭제하지 않고 병기한다.

**리더 모니터링:** 완료 알림을 기다린다. 한 팀원이 다른 팀원의 통보를 받아야 끝나면 SendMessage로 재개 지시. 3명 완료(또는 실패 확정) 후 Phase 3.

### Phase 3: 검산·병합 (실장 effort `xhigh`)
**실행 모드:** 서브 에이전트

```
Agent(name: "verifier", subagent_type: "cost-verifier", model: "fable",
      prompt: "D 경로, 3개 발견 파일 경로(없는 것 명시), 00_rates.md, scripts/ 경로. cost-report-merge 스킬 로드. 스크립트를 직접 재실행해 수치를 검산하고(03_verify.md), 금액 영향 상위 항목부터 D/cost-report.md 로 병합. 수정 금지, 읽기 전용 쿼리만.")
```
반환값에서 검산 불일치 수·누수 추정 합계·확신도 분포를 받는다. verifier(fable)는 반환 즉시 해산된 것으로 본다.

### Phase 3.5: 품질 검증(기본) · 자문 · 외부 교차검증(선택) (실장 effort `xhigh`)
**실행 모드:** 서브 에이전트 순차

**A. 품질 검증 — 기본 실행(XL).** 생략은 사용자가 명시적으로 "게이트 없이"라고 했을 때만, 보고에 "품질 검증 미실행".
1. verifier 해산 확인(Fable 상주 ≤3).
2. 정밀 검증 — `Agent(subagent_type: "chief-verifier-detail", model: "fable", prompt: "검토 대상: D/cost-report.md (근거 확인용으로 _workspace/02_*·03_verify.md 열람 가능). 형식·00_rates 기준 준수·명백한 오류(식과 결과 불일치, 기간 경계, 단위·세금 포함 여부 혼용, 근거 없는 금액)를 전수 점검해 판정을 D/_workspace/04_gate_detail.md 에. 수정 금지.")`.
3. 정밀 검증 통과분만 최종 검증 — `Agent(subagent_type: "chief-verifier-final", model: "fable", prompt: "검토 대상: D/cost-report.md 중 정밀 검증 통과 항목(04_gate_detail.md의 통과 목록만, 판정 근거 미동봉). 판단 품질(심각도·금액 추정 보수성·권장 조치 순서·결정 필요의 타당성) 최종 판정을 04_gate_final.md 에. 수정 금지.")`. 둘은 서로의 판정을 보지 못한다.
4. 판정 어휘는 `APPROVE / REQUEST_CHANGES / UNVERIFIED`(`~/ju-harness-public/rules/verification-verdicts.md`). 반려분은 원 분석자 1회 재호출 → verifier 재병합 → 정밀 검증부터 1회 재검증. 같은 발견 2회 반려면 멈추고 사용자에게.
5. **자문 훅(선택):** 요율·가격·환불 정책을 바꾸라는 권장이 갈리면 `chief-strategist`를 이름 없는 서브에이전트(`model: "fable"`, effort max)로 1회. 자문 요청서(배경·잠정 판단·갈림점·판정 형식)에는 **집계 수치만** 넣는다. 결과 `04_advice.md`, 리포트 "결정 필요" 절에 병기.

**B. 외부 교차검증 — 선택, 마스킹 후.** 코드 층 발견(계산식·분기 로직)에 다른 모델의 시각이 필요할 때만. verifier(또는 리더)가 금액·고객·매장 식별자를 모두 지운 `04_codex_input.md`를 만들고 리더가 눈으로 확인한 뒤 `python ~/.claude/skills/chief/scripts/call-codex.py --file D/_workspace/04_codex_input.md`. 종료코드 2면 생략. 결과는 `04_codex.md`에, 갈리는 항목은 병기. **마스킹을 확인하지 않았으면 호출하지 않는다.**

### Phase 4: 보고 (실장 effort `xhigh`)
**실행 모드:** 리더 단독

1. `D/cost-report.md`의 결론 절을 전달: 누수 추정 합계(월 환산, 확신도 구간), 상위 3개 항목(위치·금액·조치), 장부 대조 차이 합계, 결정 필요 사항.
2. 보고에 포함: **편성표**(팀원·model·effort·담당 층), **등급**(XL, 근거: 재무), **검증**(검산 불일치 수, 품질 검증 판정 APPROVE/REQUEST_CHANGES/UNVERIFIED·재검증 횟수, Fable 폴백 여부), **자문·외부**(전략실장 n회, Codex 호출 여부와 마스킹 확인), 산출물 목록, **코드·장부·DB를 수정하지 않았음**.
3. 누수를 고치는 다음 단계를 체인으로 제안한다: 코드 수정 → webdev-pipeline(발견 항목을 요구사항으로), 정책·계약 → 사용자 결정 후 strategy-team, 집계 정의 → datapipe-team.
4. 피드백: "금액 추정의 가정이나 범위에서 고칠 부분이 있나요? 정기 감시(월간)로 돌릴까요?"

## 데이터 흐름

```
[리더] → 00_input.md, 00_rates.md(규칙·코드·장부 요율 한 표), 00_tasks.md, 01_data/
   ├─ Agent(analyst, opus)  ─┐ ←SendMessage→ ┌─ Agent(leak, opus)
   │    02_margin_findings    │  교차 통보      │   02_leak_findings
   └─ Agent(recon, sonnet) ──┘               ─┘
        02_recon_findings
                 ↓ Read + scripts 재실행
   Agent(verifier, fable) → 03_verify.md → D/cost-report.md
                 ↓ (기본) 정밀 검증(fable) → 최종 검증(fable) → 04_gate_*.md · (선택) 전략실장 → 04_advice.md
                 ↓ (선택, 마스킹 후) call-codex → 04_codex.md
        [리더: 누수 합계·상위 항목·판정·편성표 보고 → 체인 제안]
```

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 숫자 정합 + 스크립트 재실행 검산(기존)**: `python3 ~/ju-harness-public/scripts/oracles/oracle-numbers.py D/cost-report.md --out D/_workspace/03_oracle_numbers.md  (verifier 재실행 검산은 cost-report-merge 절차)`. 실패 시: 불일치는 분석자 값 폐기·재계산. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 요율의 규칙 층 출처 없음(계약서·정책 문서 못 찾음) | `00_rates.md`에 "미확인" 표기, 코드 층 값을 임시 기준으로 쓰되 모든 관련 발견의 확신도를 한 단계 낮춤. 보고에 "규칙 출처 필요" |
| 운영 DB 접속 문자열만 있음 | 접속하지 않는다. 읽기 전용 복제본·export를 요청하고 그동안 코드 층(leak)만 진행 |
| export 데이터에 개인정보 포함 | `01_data/`에만 두고 팀원 출력에는 코드(S01, C-17)로만. 리포트에 이름·연락처 금지 |
| 팀원 1명 실패 | 1회 재호출. 재실패 시 그 층 없이 병합, 리포트 요약에 "미수집 층" 명시(장부 층 누락이면 누수 추정은 "미대조") |
| 팀원 2명 이상 실패 | 중단하고 사용자에게 상황·진행 여부 확인 |
| 분석자 간 상충(원인이 코드 vs 집계 정의) | verifier가 병기 + "결정 필요". 삭제 금지 |
| 검산 불일치(verifier 재실행 결과 ≠ 분석자 결과) | 분석자 수치를 버리고 verifier 수치로 바꾸되 둘을 03_verify.md에 기록. 차이 원인 미상이면 "검산 불일치" 태그로 리포트에 남김 |
| verifier 실패 | 1회 재호출. 재실패 시 리더가 3개 파일을 이어 붙인 임시 리포트 + "미검산·미병합" 표기, 품질 검증은 UNVERIFIED |
| 스크립트 실행 불가(런타임 없음) | 식과 입력값을 적고 "검산 필요". 암산 수치는 쓰지 않는다 |
| 정밀·최종 검증 소환 시 Fable 상주 초과·크레딧 동의 대기 | verifier 해산 확인 후 재소환. 못 돌리면 판정 UNVERIFIED로 보고(통과 아님) |
| 검증자 폴백(Opus 전환) | 실사용 모델 기록, 판정 UNVERIFIED, 실장이 재검토 후 보고에 명시 |
| Codex 마스킹 미확인 | 호출하지 않음. "외부 교차검증 미실행(마스킹 미확인)" |
| 단독 모드에서 데이터가 너무 큼 | 기간·대상을 나눠 달라고 요청, 받은 부분만 "부분 분석"으로 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. eval 케이스: E02 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E02`). 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

## 실행 후 피드백

매 실행 종료 시 묻는다: "금액 추정의 가정·범위·형식에서 고칠 부분이 있나요? 팀 구성(3층)이나 정기 감시 주기에 바꾸고 싶은 점이 있나요?" 피드백 유형에 따라 역할 스킬(계산·형식) / 에이전트 정의(역할) / 이 오케스트레이터(순서·구성) / description(트리거 누락) / 대상 저장소 `.harness/team-refs/cost-team.md`(사업별 요율·헬퍼)를 수정하고 `~/ju-harness-public/CLAUDE.md` 변경 이력에 기록한다.
