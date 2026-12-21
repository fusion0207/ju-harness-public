---
name: audit-team
description: "종합 코드 감사 오케스트레이터 — 아키텍처·보안·성능·스타일 4 감사 병렬(+개발 DB 있으면 EXPLAIN 실측 db 레인) → audit-report.md, 완료 후 Codex 교차검증 기본. '코드 감사', '종합 리뷰', '아키텍처/보안/성능/스타일 점검', '이 브랜치·모듈 감사', '배포 전 감사'와 후속('보안만 다시', '감사 리포트 보완')에 사용. 현재 diff 정확성만은 /code-review. 직접 호출이 아니면 chief 경유. 호칭: 밥(Bob)."
---

# Audit Team — 종합 코드 감사 오케스트레이터

4개 관점(아키텍처·보안·성능·스타일)의 감사자가 같은 범위를 병렬로 감사하고(개발 DB가 있으면 DB 실측 레인을 하나 더 붙인다), 서로 발견을 통보한 뒤, 병합자가 단일 리포트로 만든다. 감사자는 코드를 수정하지 않는다. 프로젝트마다 레이어·게이트·불변·도구가 다르므로 감사 기준은 Phase 1에서 대상 프로젝트의 규약을 읽어 정한다.

## 실행 주체

이 문서는 팀장 **밥**(`audit-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/audit-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> audit-team direct` 로 연다(팀장 소환 요구 면제).

## 위험도별 검증 (T0·T1·T2·T2c)

Phase 1 에서 `python3 ~/ju-harness-public/scripts/risk-tier.py --repo <ROOT> --range <마지막 검증 지점>..HEAD` 로 위험도를 판정해 `00_staffing.md`·브리프에 적고(출력 마지막 줄의 `mission.sh open …` 그대로 — 직접 호출이면 `--direct` 를 붙여 돌려 `direct` 가 들어간 줄을 쓴다), 검증 강도·Codex 회차 상한·통과 기준(H0 M0, Low 백로그)·수정 diff 재검증·e2e 범위·검증 단위(배포 묶음)는 `~/ju-harness-public/rules/verification-tiers.md` 를 따른다. 아래 본문의 Codex·품질 검증 문장과 다르면 그 규칙이 우선한다.

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

## 실행 모드: 하이브리드

| Phase | 모드 | 이유 |
|-------|------|------|
| Phase 2 감사 | 에이전트 팀 (4명 병렬) | 교차 영역 이슈(주입+N+1, 레이어 위반+권한 분산)를 감사자끼리 직접 통보해야 놓치지 않는다 |
| Phase 3 병합 | 서브 에이전트 (1명) | 병합은 파일 읽기와 정렬뿐이라 통신이 필요 없다 |
| Phase 3.5 외부 교차검증(기본)·품질 검증(선택) | Codex CLI 호출 + 서브 에이전트 (정밀 검증→최종 검증 순차) | 외부 모델(Codex)의 독립 2차 판정은 기본 단계. chief 검증 게이트는 조건부 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

시작할 때 사용 가능한 도구를 확인하고 두 모드 중 하나로 진행한다.

| 환경 | 판별 | 진행 |
|------|------|------|
| **팀 모드** | `Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있다(`~/.claude/agents/audit-*.md`; 맥 Claude Code 세션) | 아래 워크플로우 그대로 |
| **단독 모드** | `Agent` 도구가 없다(일반 채팅 등) | 한 모델이 아키텍처 → 보안 → 성능 → 스타일 → 통합 순으로 역할을 바꿔가며 수행 |

단독 모드 규칙:
- 각 역할 착수 전 해당 스킬 문서를 읽는다. 같은 패키지에 `references/roles/<skill>.md`가 번들되어 있으면 그것을, 없으면 `.claude/skills/<skill>/SKILL.md`를 읽는다. 역할 순서: audit-architecture-review → audit-security-review → audit-performance-review → audit-style-review → audit-report-merge.
- SendMessage 교차 통보는 각 발견 절 끝의 "교차 통보" 절로 대체하고, 다음 역할이 그 절을 먼저 읽는다.
- 저장소가 없으면(붙여 넣은 파일·diff) 산출물을 응답 본문의 마크다운 블록으로 낸다. 파일 경로 대신 절 제목(`00_project`, `02_audit-architecture_findings`, …, `audit-report`)을 쓴다. 도구 실행(lint·타입체크)은 "미실행"으로 표시하고 정적 검토만 한다.
- 코드 입력은 사용자가 붙여 넣은 파일·diff. 범위는 그 입력 전체.
- 산출물(`audit-report` 절) 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행` 을 적는다. 팀 병렬 감사·교차 통보·품질 검증(정밀·최종)을 실행한 것처럼 보고하지 않는다.

## 에이전트 구성

| 팀원 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| arch | audit-architecture | opus | 레이어·의존·중복·도메인 불변 | audit-architecture-review | `_workspace/02_audit-architecture_findings.md` |
| sec | audit-security | opus | 게이트·IDOR·입력검증·비밀값·감사로그 | audit-security-review | `_workspace/02_audit-security_findings.md` |
| perf | audit-performance | opus | N+1·재계산·트랜잭션·인덱스·번들 | audit-performance-review | `_workspace/02_audit-performance_findings.md` |
| style | audit-style | opus | lint/타입체크·명명·문구·구조·복잡성 | audit-style-review | `_workspace/02_audit-style_findings.md` |
| db (선택) | audit-db | opus | 개발·테스트 DB 읽기 전용 접속 → EXPLAIN 실측·인덱스 대조로 perf의 '추정' 확정/기각 | audit-db-review | `_workspace/02_audit-db_findings.md` |
| synth | audit-synthesizer | fable | 병합·재조정·단일 리포트 | audit-report-merge | `audit-report.md` |
| (선택) 정밀 검증 | chief-verifier-detail | fable | 품질 검증 1단계 — 형식·기준·명백한 오류 전수 | org-model §4.2 | `_workspace/04_gate_detail.md` |
| (선택) 최종 검증 | chief-verifier-final | fable | 품질 검증 2단계 — 판단 품질, 통과/반려 | org-model §4.2 | `_workspace/04_gate_final.md` |
| (선택) 전략실장 | chief-strategist (이름 없음) | fable·max | "결정 필요" 항목 자문 | org-model §5 | `_workspace/04_advice.md` |

`model` 값은 `agents/<subagent_type>.md`의 `model:`과 같다. Agent 호출 시 이 값을 `model` 매개변수에 그대로 명시한다(소환 시점 고정). Fable은 실장 + 동시 상주 2까지이므로 synth가 끝난 뒤에 정밀·최종 검증을 소환한다.

## 워크플로우

### Phase 0: 컨텍스트 확인

실행 디렉토리 `D = {저장소 루트}/docs/harness/audit/{slug}/`. slug는 브랜치명 또는 사용자가 지정한 모듈명(kebab-case), 없으면 `YYYYMMDD`. 저장소가 없는 단독 모드에서는 이 Phase를 건너뛴다(항상 초기 실행).

1. `D/_workspace/` 존재 여부 확인.
2. 분기:
   - **없음** → 초기 실행. Phase 1로.
   - **있음 + 부분 수정 요청**("보안만 다시", "성능 항목 보완") → **부분 재실행**. 해당 감사자만 재호출(프롬프트에 이전 발견 파일 경로와 사용자 피드백 포함) → Phase 3 병합 재실행.
   - **있음 + 새 범위/새 diff** → **새 실행**. `D/_workspace/`를 `D/_workspace_{YYYYMMDD_HHMMSS}/`로 이동하고 Phase 1로.
3. 부분 재실행 시 재호출하지 않는 감사자의 발견 파일은 그대로 둔다. `00_project.md`는 재사용한다.

### Phase 1: 준비 (실장 effort `xhigh`)
**실행 모드:** 리더 단독

1. **프로젝트 규약 로드.** 저장소 루트의 `CLAUDE.md`, `AGENTS.md`, `package.json`(name·scripts), `README`를 읽어 다음을 `D/_workspace/00_project.md`에 요약한다: 스택, lint·타입체크·테스트 명령, 레이어 구성(진입/도메인/데이터 디렉토리), 인증 게이트 구조와 역할·소유권 키, 도메인 불변(합산 산출·고정 저장·마감 차단·감사 기록 등), 공용 헬퍼 목록, 명명 규칙 문서 위치, UI 언어, 외부 리뷰 체인·배포 규율. 문서가 없는 항목은 "미확인(코드에서 추정)"으로 적는다.
   - 대상 저장소에 `.harness/team-refs/audit-team.md` 가 있으면 그 경로를 `00_project.md` 상단에 적고 각 감사자 프롬프트에 전달한다. 새 프로젝트를 반복 감사하게 되면 그 저장소에 같은 형식으로 `.harness/team-refs/audit-team.md` 를 만들자고 제안한다.
2. 범위 결정. 기본 `git diff --name-only origin/main...HEAD`(기본 브랜치 이름은 `git symbolic-ref refs/remotes/origin/HEAD`로 확인; 변경 파일 0개면 사용자에게 묻지 말고 최근 커밋 `HEAD~5..HEAD`로 대체하고 그 사실을 기록). 사용자가 경로·모듈·파일을 지정하면 그것. 범위는 **커밋 범위**(`<base> HEAD`)로 잡아 작업 트리의 미커밋 변경이 섞이지 않게 하고, 미커밋 변경이 있으면 `00_input.md`에 별도 표기한다.
3. `D/_workspace/` 생성. `00_input.md` 작성: 범위 유형, base 커밋, 대상 파일 목록, 규모 가정(성능), 사용자 관심사, 제외 사항.
4. `00_tasks.md` 작성:
   ```
   | 작업 | 담당 | 상태 | 의존 |
   | 아키텍처 감사 | arch | todo | - |
   | 보안 감사 | sec | todo | - |
   | 성능 감사 | perf | todo | - |
   | 스타일 감사 | style | todo | - |
   | 병합 리포트 | synth | todo | arch,sec,perf,style |
   ```

### Phase 2: 병렬 감사 (실장 effort `high`)
**실행 모드:** 에이전트 팀

단일 메시지에서 4개 `Agent` 호출. 각 프롬프트에 포함할 것: `D` 절대 경로, `00_input.md`·`00_project.md` 읽기 지시와 프로젝트 참조 파일 경로(있으면), 자기 스킬을 Skill 도구로 로드할 것, 출력 파일 경로, 동료 이름(arch/sec/perf/style)과 교차 통보 규칙, 완료 시 `00_tasks.md` 갱신 후 한 줄 보고. 부분 재실행이면 이전 발견 파일 경로와 피드백을 추가.

```
Agent(name: "arch",  subagent_type: "audit-architecture", model: "opus", run_in_background: true, prompt: …)
Agent(name: "sec",   subagent_type: "audit-security",     model: "opus", run_in_background: true, prompt: …)
Agent(name: "perf",  subagent_type: "audit-performance",  model: "opus", run_in_background: true, prompt: …)
Agent(name: "style", subagent_type: "audit-style",        model: "opus", run_in_background: true, prompt: …)
```
(`model` 값 = 각 역할 파일의 `model:`. 감사자 4명은 판단이 섞인 팀장급 작업이라 opus.)

**DB 레인(선택).** 조건 두 가지가 모두 맞을 때만 perf와 **같은 메시지에서** 소환한다: ① 범위에 DB 접근 코드(ORM 호출·raw 쿼리·스키마 변경)가 있다 ② `00_project.md`에 개발·테스트 DB 접속 정보 위치(`DATABASE_URL_DEV`/`_TEST` 등)가 있다. 운영 DB 접속 문자열만 있으면 소환하지 않고 `00_input.md`에 "DB 레인 미실행(운영 DB만 존재)"을 적는다.
```
Agent(name: "db",    subagent_type: "audit-db",           model: "opus", run_in_background: true, prompt: "D 경로, 00_input/00_project 읽기, audit-db-review 스킬 로드, 읽기 전용 세션 확인 후 범위 쿼리 EXPLAIN 실측, perf의 확인 요청 우선, 출력 02_audit-db_findings.md, 동료 arch/sec/perf/style")
```
db는 perf의 "확인 요청 쿼리 목록"을 받아 PERF-NN을 확정/기각/조건부로 회신한다. 운영 DB 접속·DDL/DML·ANALYZE/VACUUM 금지, 접속 문자열을 산출에 쓰지 않는다. `00_tasks.md`에 `| DB 실측(선택) | db | todo | perf |` 행을 추가한다.

**팀원 간 통신 규칙:**
- sec → perf: 주입 가능·전량 raw 쿼리 / perf → sec: 권한 필터 없는 전량 조회
- arch ↔ perf: 헬퍼 미사용 재계산, 트랜잭션 원자성
- style → arch: 데이터 경계의 `as any` / arch → style: 죽은 export
- (db 레인 가동 시) perf → db: 확인 요청 쿼리 목록(PERF-NN) / db → perf: 실측 판정(확정·기각·조건부)+계획 요약 / db → sec: 권한 필터 없는 전량 조회 실측 / db → arch: 복합 인덱스·FK 설계
- 통보받은 쪽은 확인 후 자기 발견에 반영하고 출처를 적는다. 상충은 삭제하지 않는다.

**리더 모니터링:** 완료 알림을 기다린다. 한 감사자가 완료 후 다른 감사자의 통보를 받아야 하면 SendMessage로 재개 지시를 보낸다. 4명 완료(또는 실패 확정) 후 Phase 3.

### Phase 3: 병합 (실장 effort `high`)
**실행 모드:** 서브 에이전트

```
Agent(name: "synth", subagent_type: "audit-synthesizer", model: "fable", prompt: "D 경로, 4~5개 발견 파일 경로(없는 것 명시; `02_audit-db_findings.md`는 db 레인 가동 시에만, perf 항목의 확정/기각을 병합에 반영), 00_project.md 경로, audit-report-merge 스킬 로드, 출력 D/audit-report.md")
```
반환값에서 심각도별 수·미수집 영역을 받는다. synth(fable)는 반환 즉시 해산된 것으로 본다(Fable 상주 수 확보).

### Phase 3.5: 외부 교차검증(기본) · 품질 검증·자문(선택) (실장 effort `xhigh`)
**실행 모드:** Codex CLI 호출(리더 직접) + 서브 에이전트 (순차)

**A. 외부 교차검증 — 기본 단계(통합 리포트 완성 직후 항상 실행).** Claude 계열이 아닌 모델의 독립 시각으로 Critical/High 항목을 2차 판정받는다(org-model §7).
1. 프로젝트에 자체 Codex 절차가 있으면 그것을 우선한다(예: 프로젝트 참조 파일에 적힌 검증 패킷 스크립트 → Codex 리뷰 스크립트; 리포트를 패킷의 참고 자료로 첨부).
2. 없으면 `python ~/.claude/skills/chief/scripts/call-codex.py --file D/audit-report.md`. 프롬프트는 자문 요청서 형식(배경 1문단 → 검토 대상: 리포트의 Critical/High 항목과 근거 → 판정 요청: 항목별 동의/반대/조건부 + 근거 3개 이내 → 결론 먼저). 결과를 `D/_workspace/04_codex.md`에 저장(stderr 마지막 줄의 토큰·과금 경로 포함).
3. 종료코드 2(CLI 미설치·미로그인)면 생략하고 보고에 "외부 교차검증 미실행(사유)"을 명시한다. 종료코드 1이면 1회 재시도 후 동일 처리.
4. Codex 판정이 리포트와 갈리는 항목은 synth를 재호출(`model: "fable"`, 프롬프트에 `04_codex.md` 경로)해 근거를 비교하고 리포트에 **병기**한다(Codex 판정을 그대로 채택하거나 삭제하지 않는다). 심각도 변경은 근거가 더 강한 쪽으로, 판단이 안 서면 "결정 필요"로.

**B. 품질 검증 — 조건부.** 사용자가 게이트를 요청했거나, 배포 전 감사이거나, 리포트에 보안 Critical/High가 1건 이상 포함될 때 실행한다. 아니면 건너뛰고 보고에 "품질 검증 미실행(조건 미충족)"이라 적는다. A가 끝난 뒤(병기 반영된 리포트 기준)에 돈다.

1. Fable 동시 상주 확인: 실장 외에 fable 팀원이 남아 있지 않아야 한다(synth 완료 확인).
2. 정밀 검증 소환 — `Agent(subagent_type: "chief-verifier-detail", model: "fable", prompt: "검토 대상: D/audit-report.md (경로만 전달, 4개 발견 파일은 근거 확인용으로 열람 가능). 형식·심각도 기준 준수·명백한 오류(위치 불일치, 근거 없는 단정, 중복 미제거)를 전수 점검해 통과/반려 목록을 D/_workspace/04_gate_detail.md에 쓴다. 수정 금지.")`.
3. 정밀 검증 통과분만 최종 검증 소환 — `Agent(subagent_type: "chief-verifier-final", model: "fable", prompt: "검토 대상: D/audit-report.md 중 정밀 검증 통과 항목 목록(04_gate_detail.md의 통과 목록만 전달, 정밀 검증의 판정 근거는 전달하지 않음). 판단 품질(심각도 적정성, 수정 권장 순서, 결정 필요의 타당성)을 보고 최종 통과/반려를 D/_workspace/04_gate_final.md에 쓴다. 수정 금지.")`. 정밀·최종 검증은 서로의 판정을 보지 못한다.
4. 반려분: 해당 항목의 원 감사자(또는 synth)를 1회 재호출해 수정(발견 파일 → 리포트 재병합) → 정밀 검증부터 재검증 1회. 재반려는 리포트에 "게이트 반려(사유)"로 남기고 진행 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).
5. **자문 훅(선택):** 리포트의 "결정 필요" 항목 중 심각도·수정 순서 판단이 갈리는 것이 있으면 `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`, 역할 파일 effort max)로 1회 호출한다. 자문 요청서(배경·잠정 판단·갈림점·판정 요청 형식)만 주고 결과를 `D/_workspace/04_advice.md`에 받아 리포트 "결정 필요" 절에 병기한다.

### Phase 4: 정리·보고 (실장 effort `xhigh`)
**실행 모드:** 리더 단독

1. `D/audit-report.md`를 읽어 요약 절을 사용자에게 전달(Critical/High 항목은 위치와 한 줄 요지).
2. `_workspace/` 보존. 코드는 수정하지 않았음을 명시. 검증 팀원(synth·정밀·최종 검증)이 해산됐는지 확인.
3. 보고에 포함: **편성표**(팀원·model·실장 effort·담당 범위), **검증 결과**(도메인 병합 결과 + 품질 검증 실행 여부·통과/반려/재검증 횟수·Fable 안전 분류기 폴백 발생 여부), **Codex 판정 결과**(실행 경로: 프로젝트 절차/call-codex/미실행, 모델·과금 경로, Critical/High 항목별 동의/반대/조건부 수, 병기 항목), **전략실장 자문** 호출 건수, 산출물 목록.
4. 피드백 요청: "결과에서 보완할 부분이나, 감사 관점(에이전트 구성)·리포트 형식에서 바꾸고 싶은 점이 있나요?"

## 데이터 흐름

```
[리더] → 00_project.md, 00_input.md, 00_tasks.md
   ├─ Agent(arch)  ─┐  ←SendMessage→  ┌─ Agent(sec)
   │                 │  교차 통보        │
   ├─ Agent(perf)  ─┤  ←SendMessage→  ├─ Agent(style)
   │                 ↓                  ↓
   │        02_audit-*_findings.md ×4 (일부 누락 가능)
   │                 ↓ Read
   └─ Agent(synth, fable) → D/audit-report.md
            ↓ (기본) call-codex / 프로젝트 Codex 절차 → 04_codex.md → 상충 시 synth 재호출·병기
            ↓ (선택) Agent(정밀 검증, fable) → Agent(최종 검증, fable) → 04_gate_*.md · (선택) 전략실장 → 04_advice.md
            ↓
       [리더: 편성표·검증 결과·자문 건수 포함 보고]
```

## 산출물 경로

| 산출물 | 경로 |
|--------|------|
| 프로젝트 규약 요약 | `D/_workspace/00_project.md` |
| 입력·작업 대장 | `D/_workspace/00_input.md`, `D/_workspace/00_tasks.md` |
| 감사 발견 ×4 | `D/_workspace/02_audit-{architecture,security,performance,style}_findings.md` |
| DB 실측(선택) | `D/_workspace/02_audit-db_findings.md`, 계획 원문 `D/_workspace/db_plans/*.txt` |
| 이전 리포트 보존 | `D/_workspace/03_audit-report_prev.md` |
| 외부 교차검증(기본) | `D/_workspace/04_codex.md` (프로젝트 절차 사용 시 그 산출물 경로) |
| 품질 검증·자문(선택) | `D/_workspace/04_gate_detail.md`, `04_gate_final.md`, `04_advice.md` |
| 최종 | `D/audit-report.md` |
| 프로젝트 참조 | 대상 저장소 `.harness/team-refs/audit-team.md` (없으면 생략) |

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 빌드·타입·테스트 + DB 실측(기존)**: `npx tsc --noEmit · npm run lint · npm test · (db 레인) EXPLAIN 실측`. 실패 시: 도구 결과는 style·perf 발견 파일에 원문으로. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 프로젝트 규약 문서 없음 | package.json·디렉토리 구조·코드에서 추정해 `00_project.md`를 채우고 "추정" 표기. 감사자는 확신도를 한 단계 보수적으로 |
| 감사자 1명 실패 | 1회 재호출(같은 프롬프트). 재실패 시 그 영역 없이 병합, 리포트 요약에 "미수집 영역" 명시 |
| 감사자 과반(3명↑) 실패 | 중단하고 사용자에게 상황과 진행 여부 확인 |
| lint/타입체크 실행 실패 | 스타일 감사자가 정적 검토로 대체, 부록에 오류 원문 |
| 범위 파일 0개 | 최근 5커밋으로 대체하고 00_input.md에 기록 |
| DB 레인: 접속 실패·권한 부족·운영 DB만 존재·개발 데이터 부족 | 소환하지 않거나 즉시 종료. perf 인덱스 항목은 "추정" 유지, 보고에 "DB 레인 미실행/부분 실측(사유)" |
| DB 레인이 쓰기·DDL을 시도하려 함 | 금지. audit-db는 SELECT/EXPLAIN만, 읽기 전용 세션. 위반 징후면 즉시 해산하고 보고 |
| 감사자 간 상충 제안 | 병합자가 병기 + "결정 필요". 삭제 금지 |
| 병합자 실패 | 1회 재호출. 재실패 시 리더가 4개 파일을 그대로 이어 붙인 임시 리포트를 만들고 "미병합"이라 표시 |
| 통보 메시지 유실 | 감사자는 통보 없이도 자기 영역을 완결하므로 진행. 병합 단계에서 같은 위치 항목이 자동으로 교차 표기됨 |
| Codex 호출 실패(종료코드 1) / 미설치·미로그인(2) | 1은 1회 재시도, 2는 생략. 둘 다 보고에 "외부 교차검증 미실행(사유)" 명시. 샌드박스 403이면 `sandbox.excludedCommands`에 codex 등록 안내(org-model §7) |
| Codex 판정이 리포트와 전면 상충 | synth가 항목별 근거 비교 후 병기. 합의 불가 항목은 "결정 필요"로 사용자에게 |
| 정밀·최종 검증 소환 시 Fable 상주 초과·크레딧 동의 대기 | synth 해산을 확인하고 재소환. 동의 프롬프트는 실장이 먼저 자기 세션에서 처리(org-model §4.4). 게이트를 못 돌리면 "미실행(사유)" 명시 |
| 검증자가 안전 분류기 폴백(Opus로 전환) | 게이트 보고에 실사용 모델을 적게 하고, 폴백됐으면 판정 가중치를 낮춰 실장이 재검토 |
| 단독 모드에서 입력이 너무 큼 | 사용자에게 파일 단위로 나눠 달라고 요청하고, 받은 부분만 감사해 "부분 감사"로 표기 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. eval 케이스: E04 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E04`). 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

