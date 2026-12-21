---
name: webdev-pipeline
description: "풀스택 웹개발 오케스트레이터 — 화면 스펙(승인 게이트) → 백엔드·프론트 병렬 구현 + 모듈 QA → 릴리스 준비. 대상 저장소의 규약(CLAUDE.md·package.json)대로 동작. '기능 만들어줘', '화면/페이지 추가', 'API 추가', '풀스택으로', '설계부터 배포까지', 'QA까지', '새 메뉴 구현'과 후속('프론트만 다시', '스펙 업데이트', '릴리스 준비 다시')에 사용. 한 파일 버그 수정은 직접, 감사만은 audit-team. 직접 호출이 아니면 chief 경유. 호칭: 에반(Evan)."
---

# Webdev Pipeline — 풀스택 웹개발 파이프라인 오케스트레이터

한 저장소에서 기능 하나를 **설계 → 구현 → QA → 릴리스 준비**로 끌고 가는 통합 스킬. 아키텍처는 파이프라인 + 생성-검증(incremental QA). 운영 중인 서비스를 전제로 두 개의 사람 승인 게이트(스펙 승인, 배포 승인)를 반드시 거친다. 프로젝트별 구체값(스택·명령·인증·DB 규칙·배포)은 본문에 두지 않고 Phase 1에서 읽어 `_workspace/00_project.md`와 대상 저장소 `.harness/team-refs/webdev-pipeline.md`로 전달한다.

## 실행 주체

이 문서는 팀장 **에반**(`webdev-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/webdev-pipeline`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> webdev-pipeline direct` 로 연다(팀장 소환 요구 면제).

## 위험도별 검증 (T0·T1·T2·T2c)

Phase 1 에서 `python3 ~/ju-harness-public/scripts/risk-tier.py --repo <ROOT> --range <마지막 검증 지점>..HEAD` 로 위험도를 판정해 `00_staffing.md`·브리프에 적고(출력 마지막 줄의 `mission.sh open …` 그대로 — 직접 호출이면 `--direct` 를 붙여 돌려 `direct` 가 들어간 줄을 쓴다), 검증 강도·Codex 회차 상한·통과 기준(H0 M0, Low 백로그)·수정 diff 재검증·e2e 범위·검증 단위(배포 묶음)는 `~/ju-harness-public/rules/verification-tiers.md` 를 따른다. 아래 본문의 Codex·품질 검증 문장과 다르면 그 규칙이 우선한다.

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

**참고 서가:** 장애 회고 `references/h100/25-incident-postmortem/`.

## 실행 모드: 하이브리드

| Phase | 모드 | effort(참고) | 이유 |
|-------|------|------------|------|
| Phase 1 준비 | 오케스트레이터 단독 | `xhigh` | 규약 로드·편성 오류가 가장 비싸다 |
| Phase 2 설계 | 서브 에이전트 (designer 1명) | `high` (승인 판단 시 `xhigh`) | 단독 산출물, 승인 게이트 앞 |
| Phase 3 구현+QA | 에이전트 팀 (backend·frontend·qa) | `high` | 계약 합의·수정 요청·재검증이 실시간 왕복 |
| Phase 4 릴리스 준비 | 서브 에이전트 (releaser 1명) | `high` | 객관 검증, 통신 불필요 |
| Phase 4-1 품질 검증(선택) | 서브 에이전트 (정밀 검증 → 최종 검증 순차) | `xhigh` | chief 이중 게이트. 배포 전 코드·마이그레이션 변경 |
| Phase 5 정리·보고 | 오케스트레이터 단독 | `xhigh` | 최종 판단 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별 (팀 모드 / 단독 모드)

| 환경 | 판별 | 동작 |
|------|------|------|
| **팀 모드** | `Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있다(`~/.claude/agents/webdev-*.md`; 맥 Claude Code 세션) | 아래 Phase 정의대로 에이전트를 호출한다 |
| **단독 모드** | `Agent` 도구가 없음(일반 채팅·claude.ai) | 한 모델이 설계(승인 대기) → 백엔드 → 프론트 → QA 교차검증 → 릴리스 준비 순으로 **역할을 바꿔가며** 수행한다 |

단독 모드 규칙:
- 각 역할 착수 전 해당 스킬 문서를 읽는다: 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`. 에이전트 정의(`.claude/agents/webdev-*.md`)의 작업 원칙도 그 역할을 맡는 동안 적용한다.
- `SendMessage` 계약 합의·완료 알림·수정 요청은 `_workspace/02_contract.md`와 각 로그(또는 응답 내 "계약"·"QA 수정 요청" 절)에 적는 것으로 대체한다. QA 수정 요청은 같은 모델이 담당 역할로 전환해 반영하고 재검증한다.
- 승인 게이트는 그대로다: 스펙을 제시하고 사용자의 승인 답변을 받은 뒤에만 구현 단계로 간다.
- 저장소(파일 시스템)가 없으면 `_workspace/` 파일 대신 응답 본문에 같은 제목의 절을 두고, 코드는 파일별 코드 블록으로 낸다. 명령 검증(타입체크·빌드)은 "사용자가 실행할 명령"으로 안내한다.
- 산출물(스펙·release 절) 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행`을 적는다. QA 교차검증·품질 검증을 팀이 실행한 것처럼 보고하지 않는다(org-model §0 "흉내 내기 금지"와 같은 취지).

## 에이전트 구성

| 팀원 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| designer | webdev-designer | `opus` | 화면 스펙·와이어프레임·계약 초안·비교안 | webdev-design-spec | `_workspace/01_designer_spec.md` |
| backend | webdev-backend | `opus` | 서버 액션/API·스키마·권한·불변 원칙 | webdev-backend-impl | 앱 코드, `_workspace/03_backend_log.md`, `02_contract.md` |
| frontend | webdev-frontend | `opus` | 페이지·컴포넌트·액션 연결 | webdev-frontend-impl | 앱 코드, `_workspace/03_frontend_log.md` |
| qa | webdev-qa | `opus` | 경계면 교차검증·명령·렌더 검증·수정 요청 | webdev-qa-integration | `_workspace/04_qa_report.md` |
| releaser | webdev-releaser | `sonnet` | 완료 기준·리뷰 자료·배포 체크리스트 | webdev-release | `_workspace/05_releaser_checklist.md`, `review-packet.md`, `release.md` |
| runner | webdev-runner | `sonnet` | 검증 명령 실행(tsc·lint·test·e2e·캡처) 후 요약만 반환 — 판정·수정 없음 | — | `_workspace/run_<회차>.md` |
| (선택) 정밀·최종 검증 | chief-verifier-detail / -final | `fable` | 품질 검증: 전수 1차 / 최종 판정 | org-model §4.2 | `_workspace/06_gate_detail.md`, `06_gate_final.md` |
| (선택) 전략실장 | chief-strategist (이름 없음) | `fable` (effort max) | 설계 승인 전 아키텍처 자문 1회 | org-model §5 | `_workspace/01_strategist_advice.md` |
| (기본) 외부 용역자문 | Codex CLI (프로젝트 절차 또는 `call-codex.py`) | GPT (org-model §7) | 구현 완료 후 독립 2차 검토 | org-model §7 | `_workspace/05_codex_report.md` 또는 프로젝트 리포트 |

model 값은 `agents/<subagent_type>.md`의 `model:`과 같다. Fable 동시 상주는 실장 포함 최대 3(정밀·최종 검증). qa 는 opus 다.

## 산출물 경로

실행 디렉토리 `ROOT = {저장소 루트}/docs/harness/webdev/{feature-slug}/` (slug = 기능명 kebab-case, 예: `store-order-memo`).

| 파일 | 내용 |
|------|------|
| `ROOT/_workspace/00_input.md` | 요구·대상 영역·역할·제약·데이터 모델 영향 |
| `ROOT/_workspace/00_project.md` | 프로젝트 규약 요약(Phase 1) + 로드한 참조 파일 경로 |
| `ROOT/_workspace/00_tasks.md` | 작업 대장 |
| `ROOT/_workspace/01_designer_spec.md` | 화면 스펙(승인본에 "승인: {일시}" 표기) |
| `ROOT/_workspace/02_contract.md` | API·액션 계약(공동 소유) |
| `ROOT/_workspace/03_backend_log.md`, `03_frontend_log.md` | 변경 로그 |
| `ROOT/_workspace/04_qa_report.md` | QA 리포트 |
| `ROOT/_workspace/05_releaser_checklist.md` | 완료 기준 원문 |
| `ROOT/_workspace/05_codex_report.md` | Codex 교차검증 결과(프로젝트 절차 사용 시 그 리포트 경로 기재) |
| `ROOT/spec.md` | 승인된 스펙 사본(최종) |
| `ROOT/review-packet.md`, `ROOT/release.md` | 최종 릴리스 자료 |

## 워크플로우

### Phase 0: 컨텍스트 확인 (후속 작업 지원)
1. 요청에서 feature-slug를 정하고 `ROOT/_workspace/` 존재를 확인한다.
2. 분기:
   - **미존재** → 초기 실행. Phase 1로.
   - **존재 + 부분 수정 요청**("프론트만 다시", "QA만", "스펙 보완", "릴리스 다시") → 해당 Phase의 에이전트만 재호출. 프롬프트에 기존 산출물 경로와 피드백을 넣어 그 부분만 수정하게 한다. 스펙 변경이 승인본에 영향을 주면 재승인 게이트를 다시 거친다.
   - **존재 + 새 요구** → 새 실행. `_workspace/`를 `_workspace_{YYYYMMDD_HHMMSS}/`로 이동 후 Phase 1로.
3. 실행 모드(팀/단독)와 대상 Phase를 사용자에게 한 줄로 알린다.

### Phase 1: 준비 (오케스트레이터 직접)
1. **프로젝트 규약 로드**: 저장소 루트의 `CLAUDE.md`·`AGENTS.md`·`package.json`(scripts·의존성)·README·설치된 프레임워크 문서 위치(예: `node_modules/<fw>/docs`)를 읽어 다음을 `ROOT/_workspace/00_project.md`에 요약한다 — 스택·버전, 완료 기준 명령(타입체크/lint/테스트/빌드), 인증·권한 구조(미들웨어/proxy·레이아웃 게이트·세션 헬퍼·역할 목록), DB·마이그레이션 규칙, 도메인 불변 원칙, UI 언어·스타일 체계, 재사용 컴포넌트 위치, 배포·리뷰 절차, 수정 규율. 그다음 대상 저장소에 `.harness/team-refs/webdev-pipeline.md` 가 있으면 그 경로를 `00_project.md`에 적고 **모든 에이전트 프롬프트에 전달**한다. 맞는 파일이 없으면 `00_project.md` 요약만으로 진행하고, 반복 사용되는 프로젝트라면 실행 후 그 저장소에 `.harness/team-refs/webdev-pipeline.md` 작성을 제안한다.
2. 요구 분석: 기능 목적, 대상 영역과 접근 역할, 기존 화면 변경 여부, 데이터 모델 영향(새 필드/테이블), 민감 영역 여부(인증·결제/정산·재고·마이그레이션 등 프로젝트가 민감으로 정한 것).
3. `ROOT/_workspace/` 생성, `00_input.md` 작성.
4. `00_tasks.md` 초기화:
   ```
   | # | 작업 | 담당 | 상태 | 의존 |
   | 1 | 화면 스펙·계약 초안 | designer | 대기 | - |
   | 2 | 스펙 승인 | 사용자 | 대기 | 1 |
   | 3 | 백엔드 C-* 구현 | backend | 대기 | 2 |
   | 4 | 프론트 화면 구현 | frontend | 대기 | 2 |
   | 5 | 모듈별 QA·수정 루프 | qa | 대기 | 3,4(단위별) |
   | 6 | 릴리스 준비 | releaser | 대기 | 5 |
   | 6-1 | Codex 교차검증·결함 수정 | 리더→담당→qa | 대기 | 6 |
   | 7 | 배포 승인 | 사용자 | 대기 | 6-1 |
   ```

### Phase 2: 설계 — **실행 모드: 서브 에이전트**
1. `Agent(name: "designer", subagent_type: "webdev-designer", model: "opus", prompt: "ROOT 경로, 00_input.md 요약, 00_project.md와 프로젝트 참조 파일 경로, 스킬 webdev-design-spec 적용, 산출 01_designer_spec.md")`.
2. **자문 훅(선택):** 스펙의 "결정 필요" 항목 중 아키텍처 판단(데이터 모델 분할, 계약 shape, 상태 전이 설계 등)이 갈리면 승인 요청 전에 `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`, 역할 파일 effort max)로 **1회** 호출한다. 프롬프트는 자문 요청서 — ① 배경(00_project.md 요약) ② 실장의 잠정 판단과 갈림점 ③ 판정 요청·답변 형식. 결과를 `01_strategist_advice.md`에 저장하고 승인 요청에 첨부한다.
3. 반환 후 스펙의 요약·비교안·결정 필요·승인 대기 절을 사용자에게 제시한다.
4. **승인 게이트**: 사용자가 승인(또는 수정 후 승인)하기 전에는 Phase 3로 넘어가지 않는다. 수정 요청이 오면 designer를 재호출(재호출 지침)한다. 승인되면 스펙 상단에 "승인: {일시}"를 적고 `ROOT/spec.md`로 복사, `02_contract.md`를 스펙 4절에서 생성한다.
   - 이유: 운영 서비스의 화면 변경은 사용자 검토 없이 반영하지 않는다. 프로젝트에 별도 승인 규율 문서가 있으면 그것을 따른다(참조 파일에 기재).

### Phase 3: 구현 + incremental QA — **실행 모드: 에이전트 팀**
1. 단일 메시지에서 3명을 병렬 호출(모두 `run_in_background: true`, `model`은 역할 파일 값 — backend·frontend·qa `"opus"`, 프롬프트에 `00_project.md`·참조 파일 경로 포함):
   - `Agent(name: "backend", subagent_type: "webdev-backend", model: "opus", prompt: ROOT, 승인 스펙·계약 경로, 담당 계약 항목 C-*, 스킬 webdev-backend-impl, 완료 시 frontend·qa에 SendMessage)`
   - `Agent(name: "frontend", subagent_type: "webdev-frontend", model: "opus", prompt: ROOT, 담당 화면 목록, 스킬 webdev-frontend-impl, 완료 시 qa에 SendMessage)`
   - `Agent(name: "qa", subagent_type: "webdev-qa", model: "opus", prompt: ROOT, 스킬 webdev-qa-integration, 팀원 완료 메시지마다 즉시 그 단위 검증, 수정 요청 최대 2회 루프, 완료 시 리더에게 통과/실패/미검증 보고)`
2. 팀원 간 통신 규칙:
   - backend → frontend: 계약 확정/변경(항목, shape, 이유). frontend → backend: 필드 추가 요청. 합의 결과는 `02_contract.md`에 반영.
   - backend/frontend → qa: 단위 완료 알림. qa → 담당자(경계면은 양쪽): 수정 요청(파일:라인+수정 방법). 담당자 → qa: 수정 완료 회신.
   - 모두 `00_tasks.md` 자기 행 갱신.
3. 리더 모니터링: 팀원 완료 알림을 받으면 로그 파일을 읽고, 막힌 팀원(두 번 연속 타입체크 실패, 계약 불일치 미합의)에게 SendMessage로 결정을 내려준다. 스펙 변경이 필요해지면 사용자에게 재승인을 받는다.
4. 종료 조건: qa 리포트 실패 0(또는 사용자가 수용한 미해결만) + 세 팀원 모두 완료. qa 는 완료 즉시 해산한다.

### Phase 4: 릴리스 준비 — **실행 모드: 서브 에이전트**
1. `Agent(name: "releaser", subagent_type: "webdev-releaser", model: "sonnet", prompt: ROOT, 스킬 webdev-release, 04_qa_report.md 경로, 00_project.md·참조 파일 경로)`.
2. 완료 기준 실패가 반환되면 실패 항목 담당(backend/frontend)을 재호출 → qa 재검증 → releaser 재실행(최대 1회).
3. **Codex 교차검증(기본 단계 — 구현 완료 후 항상 실행)**: 완료 기준이 통과하면 외부 용역자문(ChatGPT/Codex, org-model §7)에게 변경분의 독립 2차 검토를 받는다. 순서:
   1. **프로젝트 자체 절차가 있으면 그것을 우선** — `00_project.md`/참조 파일에 기재된 절차를 실행한다(예: 프로젝트 참조 파일에 적힌 `bash scripts/review-packet.sh` → `bash scripts/codex-review.sh` → `docs/review/REPORT.md` 수신).
   2. 없으면 `python ~/.claude/skills/chief/scripts/call-codex.py --file ROOT/review-packet.md`(diff 또는 변경 요약)로 **자문 요청서**를 보낸다 — ① 배경(기능 목적·스택 요약) ② 검토 대상(스펙·계약·변경 요약·diff) ③ 판정 요청(통과/반려/조건부 + 확실한 결함만, 근거 3개 이내) ④ 답변 형식(결론 먼저, `[심각도] 파일:줄 — 문제 → 근거 → 제안`). 결과는 `ROOT/_workspace/05_codex_report.md`에 저장한다.
   3. Codex CLI 미설치·미로그인(종료코드 2)이면 생략하고 `release.md`와 보고에 "Codex 교차검증 생략(미설치/미로그인)"을 명시한다.
   4. 리포트의 **확실한 결함**(재현 가능·근거 명확)은 담당(backend/frontend)이 수정 → qa 재검증 → releaser 재실행. 정책 판단·취향은 고치지 않고 "결정 필요"로 `release.md`에 남긴다. 수정 루프는 1회, 잔여는 보고에 명시.
   5. Codex 판정과 QA 판정이 갈리면 삭제하지 않고 양쪽 근거를 병기, 리더가 스펙 기준으로 결정한다.
4. `ROOT/release.md`를 읽어 사용자에게 완료 기준 결과·"수정 확인: N개"·Codex 판정(통과/반려·수정 건수)·배포 체크리스트를 제시한다.
5. **배포 승인 게이트**: 커밋·푸시·배포는 사용자가 요청·승인할 때만 진행한다.

### Phase 4-1: 품질 검증 (선택 — chief 이중 검증) — **실행 모드: 서브 에이전트 순차 (정밀 검증 → 최종 검증)**
**조건:** 사용자가 요청했거나, **배포 전 코드 변경에 마이그레이션·민감 영역(인증·결제/정산·재고 등 프로젝트가 정한 것)이 포함**될 때. 그 외는 생략하고 보고에 "품질 검증 생략"을 적는다. 배포 승인 요청 **전**에 실행한다.
1. qa 가 해산됐는지 확인한다(검증 중 산출물 고정 — Fable 동시 상주 ≤3: 실장 + 정밀 검증 + 최종 검증).
2. `Agent(subagent_type: "chief-verifier-detail", model: "fable", prompt: "검증 대상: ROOT/spec.md, ROOT/_workspace/02_contract.md, 04_qa_report.md, release.md, 변경 파일 목록(03_*_log.md). 전수 1차 검증(스펙 대비 형식·완료 기준 충족·명백한 오류) 후 통과/반려 목록을 ROOT/_workspace/06_gate_detail.md에 작성. 수정 금지")` — 대상 경로만 준다.
3. 정밀 검증 통과분만 `Agent(subagent_type: "chief-verifier-final", model: "fable", prompt: "검증 대상 동일(정밀 검증 통과 항목 목록 동봉, 정밀 검증 판정 근거는 미동봉). 판단 품질 품질 검증(설계 의도 부합·경계면·불변 원칙), 통과/반려를 06_gate_final.md에 작성")`. 정밀·최종 검증은 서로의 판정을 보지 못한다.
4. 반려 → 담당(backend/frontend) 재호출(반려 항목만) → qa 재검증 → releaser 재실행 → 정밀 검증부터 재검증 **1회**. 재반려는 "게이트 잔여 이슈"로 `release.md` 상단에 명시하고 사용자 판단에 넘긴다 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).
5. Codex 교차검증은 Phase 4-3에서 이미 실행됐다. 최종 검증과 Codex 판정이 갈리면 근거를 비교해 실장이 결정하고 보고에 병기한다(모델 간 크로스 검증).
6. 정밀·최종 검증은 완료 즉시 해산한다.

### Phase 5: 정리
1. `_workspace/` 보존(감사 추적).
2. 사용자에게 요약: 화면 수, 계약 수, 변경 파일 수, QA 통과/실패/미검증, 릴리스 상태, 다음 행동(승인·배포).
   보고에 반드시 포함(chief 보고 항목): **편성표**(팀원·model·effort·구역), **검증 결과**(QA 루프 횟수 + 완료 기준 결과 + 품질 검증 실행 여부·통과/반려/재검증 횟수, Fable 안전 분류기 폴백 발생 여부), **Codex 판정**(통과/반려, QA와 일치/불일치, 결함 수정 건수, 생략 시 사유), **자문 호출 건수**(전략실장 n회), 산출물 목록.
3. 피드백 요청: "결과에서 개선할 부분이 있나요? 팀 구성이나 워크플로우에서 바꾸고 싶은 점이 있나요?"

## 데이터 흐름

```
사용자 요구 → [리더] 00_input.md + 00_project.md(+ .harness/team-refs/webdev-pipeline.md)
                 │
                 ▼  (서브)
            [designer] ─→ 01_designer_spec.md ─→ ★스펙 승인★ ─→ spec.md + 02_contract.md
                 │
                 ▼  (팀, 병렬)
   [backend] ←SendMessage(계약)→ [frontend]
       │  완료 알림                  │  완료 알림
       └────────→ [qa] ←───────────┘
                    │ 수정 요청(파일:라인) ↔ 수정 완료 (≤2회)
                    ▼
              04_qa_report.md
                 │
                 ▼  (서브)
            [releaser] ─→ release.md + review-packet.md
                 │
                 ▼  (기본)
   [Codex 교차검증: 프로젝트 절차 or call-codex.py] → 05_codex_report → (확실한 결함) 담당 수정 → qa → releaser
                 │
                 ▼  (선택, 서브 순차 — qa 해산 후)
   [정밀 검증 chief-verifier-detail] → 06_gate_detail → [최종 검증 -final] → 06_gate_final → (반려) 담당 수정 → qa → releaser → 정밀 검증 1회
                 │
                 ▼
            ★배포 승인★ (사용자 절차)
```

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 빌드·타입·테스트(기존) + 브라우저 E2E**: `npx tsc --noEmit && npm run lint && npm test  (프로젝트 규약 명령)`. 명령 실행은 runner 가 돌려 요약만 넘긴다(팀장 문맥에 로그·이미지를 쌓지 않음). 화면 변경이 있고 dev 서버가 있으면 qa 가 webapp-testing(Playwright) 단언을 돌려 `03_oracle_e2e.md` 를 남긴다(`webdev-qa-integration` §4). 실패 시: 실패 로그를 qa 에 넘기고 통과 전에는 릴리스 단계로 가지 않는다. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 프로젝트 규약을 찾지 못함(CLAUDE.md·문서 없음) | package.json·디렉토리 구조로 최소 요약을 만들고 "규약 미확인" 항목을 사용자에게 확인 |
| designer 산출 실패 | 1회 재호출. 재실패 시 리더가 요구를 더 구체화해 사용자에게 질문 |
| 스펙 미승인·반려 | designer 재호출(피드백 반영). 3회 반려 시 방향 재정의를 사용자와 논의 |
| backend/frontend 타입체크 2회 연속 실패 | 리더가 로그 확인 → 원인이 계약 불일치면 계약 결정, 환경이면 빌드 캐시 삭제 후 재시도 |
| 계약 불일치 미합의 | 리더가 승인 스펙 기준으로 결정해 양쪽에 SendMessage |
| qa 2회 루프 후 미해결 | 리포트에 미해결·담당 명시 → 사용자에게 수용/추가 수정 선택 요청 |
| 팀원 1명 무응답 | SendMessage로 상태 확인 → 무응답 시 같은 타입으로 재호출(기존 로그 경로 전달) |
| 팀원 과반 실패 | 사용자에게 알리고 진행 여부 확인 |
| 완료 기준 실패 | 담당 재호출 → qa → releaser 1회 재실행. 재실패는 원문과 함께 보고, 배포 체크리스트 미발행 |
| 파괴적 마이그레이션 감지 | 실행 금지, backend가 대안 제시, 사용자 결정 |
| 상충 판단(QA vs 구현자) | 삭제하지 않고 양쪽 근거를 리포트에 병기, 리더가 스펙 기준으로 결정 |
| 품질 검증 재반려(2회째) | 등급 L/XL이면 **멈추고 사용자 결정**(`~/ju-harness-public/rules/verification-verdicts.md` §4, 산출물 상단에 '품질 검증 미승인' 표기). S/M만 게이트 잔여 이슈로 release.md 상단 명시, 배포 승인은 사용자 판단 |
| 정밀·최종 검증 소환 실패 또는 Fable 폴백(Opus로 전환 알림) | 1회 재소환. 재실패·폴백 시 "실사용 모델"을 보고에 적고 게이트 판정 가중치를 낮춰 실장이 재검토 |
| 전략실장 자문 실패 | 자문 없이 스펙의 "결정 필요"로 사용자에게 넘김 |
| Codex CLI 없음·미로그인(종료코드 2) | Codex 교차검증 생략, release.md·보고에 명시. 사용자에게 `codex login` 안내 |
| Codex 리포트가 결함과 취향을 섞어 냄 | 확실한 결함만 수정, 나머지는 "결정 필요"로 release.md에 남김 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

