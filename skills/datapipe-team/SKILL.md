---
name: datapipe-team
description: "데이터 파이프라인 설계 오케스트레이터 — 스키마·ETL·검증 규칙·모니터링을 구축·품질 두 팀장에게 위임해 design.md로 통합(설계만, DB·서버에 적용하지 않음). '파이프라인 설계', 'ETL 설계', '스키마 설계', '집계/스냅샷 테이블', '검증 규칙', '모니터링 설계', '외부 데이터 적재 설계'와 후속('검증 규칙만 다시', '설계 보완')에 사용. 구현은 webdev-pipeline, 단일 컬럼 추가는 프로젝트 마이그레이션 절차로 직접. 직접 호출이 아니면 chief 경유. 호칭: 랄프(Ralph)."
---

# datapipe-team — 데이터 파이프라인 설계 총괄

스키마·ETL·검증·모니터링 네 영역을 **계층적 위임**으로 설계해 `design.md` 하나로 통합한다. 총괄(이 스킬을 실행하는 메인)은 요구를 구역으로 나눠 팀장 2명에게 배정하고, 팀장은 실무자 4명을 호출하며, 총괄은 두 구역 설계서를 교차 점검해 병합한다.

**이 팀은 설계만 한다.** 마이그레이션 적용·DB 접속·운영 데이터 변경·cron/알림 생성은 하지 않는다. 적용은 사용자 승인 후 프로젝트의 마이그레이션 절차(additive) 또는 webdev-pipeline으로 넘긴다.

## 실행 주체

이 문서는 팀장 **랄프**(`datapipe-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/datapipe-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> datapipe-team direct` 로 연다(팀장 소환 요구 면제).
- 이 문서의 "총괄"(이전: 이 스킬을 실행하는 메인 fable 실장)도 팀장 랄프(`datapipe-lead`, opus)를 뜻한다. 하위 리드(build·quality)는 팀장이 소환하고, 독립 검증은 교차 검토 + oracle-sql, L/XL 은 실장의 정밀 검증.

## 위험도별 검증 (T0·T1·T2·T2c)

Phase 1 에서 `python3 ~/ju-harness-public/scripts/risk-tier.py --repo <ROOT> --range <마지막 검증 지점>..HEAD` 로 위험도를 판정해 `00_staffing.md`·브리프에 적고(출력 마지막 줄의 `mission.sh open …` 그대로 — 직접 호출이면 `--direct` 를 붙여 돌려 `direct` 가 들어간 줄을 쓴다), 검증 강도·Codex 회차 상한·통과 기준(H0 M0, Low 백로그)·수정 diff 재검증·e2e 범위·검증 단위(배포 묶음)는 `~/ju-harness-public/rules/verification-tiers.md` 를 따른다. 아래 본문의 Codex·품질 검증 문장과 다르면 그 규칙이 우선한다.

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

**참고 서가:** `references/h100/`(마이그레이션·BI).

## 실행 모드: 하이브리드 (계층적 위임 2단계)

| Phase | 모드 | 이유 |
|-------|------|------|
| Phase 2 팀장 병렬 | 에이전트 팀(이름 붙인 병렬 Agent + SendMessage) | 두 팀장이 테이블·컬럼·규칙 ID 계약을 실시간 조율해야 한다 |
| Phase 3 실무자 호출 | 서브 에이전트(팀장이 Agent 도구로 호출) | 팀은 중첩 불가. 실무자는 결과만 파일+반환값으로 팀장에게 전달 |
| Phase 4 통합 | 총괄 직접 | 교차 점검·병합은 한 시점의 한 판단이어야 한다 |
| Phase 4.5 외부 교차검증(기본)·품질 검증(선택) | Codex CLI 호출 + 서브 에이전트(정밀 검증→최종 검증 순차) | 마이그레이션·불변 설계는 외부 모델(Codex)의 독립 시각이 유용해 기본 단계. chief 검증 게이트는 조건부 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

| 환경 | 판별 | 동작 |
|------|------|------|
| 계층 위임 모드 | `Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있다(`~/.claude/agents/datapipe-*.md`; 맥 Claude Code 세션) | 이 문서의 Phase 2~4 그대로: 팀장 2명 병렬 소환, 팀장이 실무자 호출 |
| 단독 모드 | `Agent` 도구가 없다(일반 채팅 등) | 한 모델이 역할을 바꿔가며 순서대로 수행한다: 총괄 분해(Phase 1) → 구축 팀장 분해 → 스키마 → ETL → 품질 팀장 분해 → 검증 → 모니터링 → 구역 통합 2건 → 총괄 교차 점검(Phase 4) |

단독 모드 규칙:
- 각 역할 착수 전 해당 스킬 문서를 읽는다 — 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`(datapipe-lead, datapipe-schema-design, datapipe-etl-design, datapipe-validation-rules, datapipe-monitoring-setup).
- 팀장 간 SendMessage 계약 조율은 각 구역 설계서의 "계약 표" 절에 양쪽 이름을 적는 것으로 대체한다. 총괄이 두 표를 대조하는 Phase 4는 동일하다.
- 저장소(작업 디렉토리)가 없으면 `_workspace/` 파일 대신 응답 본문에 절 제목(`00_input`, `01_assignment`, `02_schema` …)을 붙여 순서대로 쓰고, 마지막에 `design.md` 내용을 낸다. 저장소가 있으면 파일 경로는 그대로다.
- 실행 환경이 어느 쪽인지 시작 시 사용자에게 한 줄로 알린다.
- 단독 모드 산출물(`design.md` 절) 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행` 을 적는다. 팀장 병렬·계약 조율·품질 검증(정밀·최종)을 실행한 것처럼 보고하지 않는다.

## 에이전트 구성

| 계층 | 이름 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|------|---------------|-------|------|------|------|
| 총괄 | (메인) | — | fable(실장) | 분해·배정·통합 | datapipe-team | design.md |
| 팀장 | datapipe-lead-build | datapipe-lead-build | opus | 스키마+ETL 구역 | datapipe-lead | 03_lead-build_design.md |
| 팀장 | datapipe-lead-quality | datapipe-lead-quality | opus | 검증+모니터링 구역 | datapipe-lead | 03_lead-quality_design.md |
| 실무 | datapipe-schema | datapipe-schema | opus | 스키마 설계 | datapipe-schema-design | 02_schema.md |
| 실무 | datapipe-etl | datapipe-etl | opus | ETL 사양 | datapipe-etl-design | 02_etl.md |
| 실무 | datapipe-validation | datapipe-validation | opus | 검증 규칙 | datapipe-validation-rules | 02_validation.md |
| 실무 | datapipe-monitoring | datapipe-monitoring | opus | 모니터링 설정 | datapipe-monitoring-setup | 02_monitoring.md |
| (선택) 정밀 검증 | — | chief-verifier-detail | fable | 품질 검증 1단계 — 형식·기준·명백한 오류 전수 | org-model §4.2 | 04_gate_detail.md |
| (선택) 최종 검증 | — | chief-verifier-final | fable | 품질 검증 2단계 — 판단 품질, 통과/반려 | org-model §4.2 | 04_gate_final.md |
| (선택) 전략실장 | (이름 없음) | chief-strategist | fable·max | 설계 판단 갈림 자문 | org-model §5 | 04_advice.md |

`model` 값은 `agents/<subagent_type>.md`의 `model:`과 같다(실무자는 스키마·ETL·검증·모니터링 모두 판단이 섞인 설계라 opus). 호출 시 이 값을 `model` 매개변수에 그대로 명시한다. Fable은 실장 + 동시 상주 2까지이므로 정밀·최종 검증은 Phase 4 이후에만 소환한다.

## 산출물 경로

실행 디렉토리 `R = <저장소 루트>/docs/harness/datapipe/{slug}/` (slug = 주제 kebab-case, 예: `daily-stock-snapshot`). 저장소가 없는 단독 모드면 응답 본문으로 대체한다.

| 파일 | 작성자 |
|------|--------|
| `R/_workspace/00_input.md` | 총괄 — 요구 원문·전제 |
| `R/_workspace/00_project.md` | 총괄 — 프로젝트 규약 요약(ORM·명명·불변·마이그레이션 절차·산출 로직 파일·알림 역할) + 로드한 프로젝트 참조 파일 경로 |
| `R/_workspace/00_tasks.md` | 총괄 생성, 팀장 갱신 — 작업 대장(제목·담당·상태·의존) |
| `R/_workspace/01_assignment.md` | 총괄 — 구역별 배정서 |
| `R/_workspace/02_schema.md` `02_etl.md` | 실무자(구축 구역) |
| `R/_workspace/02_validation.md` `02_monitoring.md` | 실무자(품질 구역) |
| `R/_workspace/03_lead-build_design.md` `03_lead-quality_design.md` | 팀장 |
| `R/_workspace/04_codex.md` | 총괄 — 외부 교차검증(기본; 프로젝트 절차 사용 시 그 산출물 경로) |
| `R/_workspace/04_gate_detail.md` `04_gate_final.md` `04_advice.md` | (선택) 정밀·최종 검증·전략실장 |
| `R/design.md` | 총괄 — 최종 통합 설계서 |

## 워크플로우

### Phase 0: 컨텍스트 확인 (후속 작업 판별)
1. 요청에서 slug를 정하고 `R/_workspace/` 존재 여부를 본다.
2. 분기:
   - **미존재** → 초기 실행. Phase 1로.
   - **존재 + 부분 수정 요청**("검증 규칙만 다시", "ETL 증분 기준 바꿔") → 부분 재실행. 해당 구역 팀장만 재소환하고 프롬프트에 기존 산출물 경로·수정 범위·사용자 피드백을 넣는다. 다른 구역 설계서는 그대로 두고 Phase 4 통합만 다시 한다.
   - **존재 + 새 요구(다른 소스·다른 목표)** → 새 실행. 기존 `_workspace/`를 `_workspace_{YYYYMMDD_HHMMSS}/`로 이동한 뒤 Phase 1.
3. 어느 모드인지 사용자에게 한 줄로 알린다.

### Phase 1: 준비·분해 (총괄, effort `xhigh`)
1. 요구를 읽고 `00_input.md`에 원문·목표·소비자(누가 결과를 쓰는가)·요구 지연·전제를 적는다.
2. **프로젝트 규약 로드** → `00_project.md`:
   - 저장소 루트의 `CLAUDE.md`/`AGENTS.md`/`README`, 스키마 파일(`prisma/schema.prisma`, `migrations/`, `models/`, `*.sql` 등), `package.json`을 읽어 ORM·명명 규칙(문서 경로)·도메인 불변(합산 산출값, 고정 저장값, 마감 개념, 이력 불변)·마이그레이션 절차와 금지 명령·산출 로직 파일 위치·스크립트 관례·관리자 역할·알림 채널을 요약한다. 없는 항목은 "미확인 — 기본값 제안"으로 적는다.
   - 대상 저장소에 `.harness/team-refs/datapipe-team.md` 가 있으면 로드해 요약에 반영하고 `00_project.md` 상단과 배정서에 그 경로를 적는다. 팀장·실무자는 이 경로로 프로젝트 규칙을 읽는다.
   - 저장소가 없으면(단독 모드) 사용자가 준 정보만으로 요약하고 나머지는 "가정"으로 표기한다.
3. 구역 배정서 `01_assignment.md` 작성:
   - 구축 구역(스키마+ETL): 소스, 타깃 후보, 주기, 재활용 검토 대상 모델
   - 품질 구역(검증+모니터링): 지켜야 할 도메인 불변, 알림 대상 역할, 응답 시간 목표
   - 공통 계약 항목: 테이블·컬럼·배치 ID·상태 enum·규칙 ID (누가 제공·누가 소비)
   - 프로젝트 규약: `00_project.md` 경로 + 로드한 프로젝트 참조 파일 경로
   - 완료 기준: 각 팀장 설계서에 계약 표·미결·근거 절이 있을 것
4. `00_tasks.md` 작업 대장 생성:
   ```
   | # | 작업 | 담당 | 상태 | 의존 |
   | 1 | 스키마 설계 | datapipe-lead-build | todo | - |
   | 2 | ETL 사양 | datapipe-lead-build | todo | 1 |
   | 3 | 검증 규칙 | datapipe-lead-quality | todo | 1(계약) |
   | 4 | 모니터링 | datapipe-lead-quality | todo | 3 |
   | 5 | 통합 | 총괄 | todo | 2,4 |
   ```

### Phase 2: 팀장 소환 (에이전트 팀, 총괄 effort `high`)
**실행 모드:** 이름 붙인 병렬 Agent + SendMessage(모드 B). effort 는 세션 고정(chief §5).

단일 메시지에서 두 팀장을 동시에 호출한다:
```
Agent(name: "datapipe-lead-build",   subagent_type: "datapipe-lead-build",   model: "opus", run_in_background: true,
      prompt: "스킬 datapipe-lead를 읽고 따르라. 실행 디렉토리 R=... 배정서 R/_workspace/01_assignment.md의 구축 구역을 맡는다. 실무자 datapipe-schema → datapipe-etl 순으로 호출. 스키마 확정 즉시 SendMessage로 datapipe-lead-quality에 계약(테이블·컬럼·배치 ID·상태 enum)을 보내라. 출력 R/_workspace/03_lead-build_design.md. 설계만, 적용 금지.")
Agent(name: "datapipe-lead-quality", subagent_type: "datapipe-lead-quality", model: "opus", run_in_background: true,
      prompt: "스킬 datapipe-lead를 읽고 따르라. 실행 디렉토리 R=... 배정서의 품질 구역을 맡는다. datapipe-lead-build의 계약 메시지를 받은 뒤 datapipe-validation → datapipe-monitoring 순으로 호출. 필요한 컬럼은 SendMessage로 구축 팀장에게 요청. 출력 R/_workspace/03_lead-quality_design.md. 설계만, 적용 금지.")
```
(`model: "opus"` = 두 팀장 역할 파일의 값.) 부분 재실행이면 해당 팀장만 호출하고 프롬프트에 "기존 설계서 경로 + 수정 범위 + 피드백"을 넣는다.

### Phase 3: 실무자 호출 (팀장 내부, 총괄 effort `high`)
**실행 모드:** 서브 에이전트(팀장이 호출, `model`은 실무자 역할 파일 값 = opus)

총괄은 개입하지 않는다. 팀장이 `datapipe-lead` 절차대로 실무자를 순차 호출하고 계약을 조율한다. 총괄은 완료 알림을 기다리며, 한 팀장이 상대 응답 대기로 멈춘 징후(장시간 무진행)가 있으면 `SendMessage`로 "파일 기준 가정 계약으로 진행"을 지시한다.

### Phase 4: 통합·교차 점검 (총괄, effort `xhigh`)
**실행 모드:** 총괄 직접

1. 두 팀장 설계서와 실무 산출물 4개를 읽는다.
2. 교차 점검(불일치는 삭제하지 않고 병기 + "결정 필요"):
   - 스키마 컬럼명 ↔ ETL 매핑 표 타깃명 (글자 단위)
   - ETL 배치 ID·상태값 ↔ 검증 규칙 조건식 ↔ 모니터링 지표 원천
   - 검증 규칙 ID ↔ 모니터링 실패율 지표·알림
   - 품질 팀장의 "스키마 추가 요청"이 스키마에 반영되었는가
   - 두 계약 표가 동일한가
   - 프로젝트 제약(`00_project.md` 기준): additive만, 이력 불변, 합산 산출 원칙, 마감 기간 보호, 명명 규칙
3. `R/design.md` 작성:
   ```markdown
   # 데이터 파이프라인 설계 — {slug}
   ## 0. 요약 (한 문단 + 적용 전 결정 필요 목록)
   ## 1. 목표·범위·전제
   ## 2. 스키마 (요약 + 02_schema.md 링크)
   ## 3. ETL (요약 + 02_etl.md 링크)
   ## 4. 검증 규칙 (요약 표 + 02_validation.md 링크)
   ## 5. 모니터링 (요약 표 + 02_monitoring.md 링크)
   ## 6. 계약 표 (최종 합의 이름·값)
   ## 7. 교차 점검 결과 (불일치·병기·결정 필요)
   ## 8. 적용 계획 (순서: 마이그레이션 → ETL 구현 → 검증 → 모니터링, 각각 승인 지점) — 적용은 별도 작업
   ## 9. 미결·가정 / 10. 결정 근거 / 11. 변경 이력
   ```
4. **자문 훅(선택):** 두 팀장의 계약이 갈리거나(같은 항목 다른 값) 교차 점검에서 설계 판단이 갈리면(예: 파티셔닝·스냅샷 vs 뷰·증분 기준) `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`, 역할 파일 effort max)로 1회 호출한다. 자문 요청서(배경·잠정 판단·갈림점·판정 요청 형식)만 주고 결과를 `04_advice.md`에 받아 7절 "결정 필요"에 병기한다. 임무당 1회.
5. `00_tasks.md`의 통합 행을 `done`으로.

### Phase 4.5: 외부 교차검증(기본) · 품질 검증(선택) (총괄 effort `xhigh`)
**실행 모드:** Codex CLI 호출(총괄 직접) + 서브 에이전트 (정밀 검증→최종 검증 순차)

**A. 외부 교차검증 — 기본 단계(design.md 완성 직후 항상 실행).** 마이그레이션·불변 설계는 Claude 계열이 아닌 모델의 독립 시각이 유용하다(org-model §7).
1. 프로젝트에 자체 Codex 절차가 있으면 그것을 우선한다(예: 프로젝트 참조 파일에 적힌 검증 패킷 → Codex 리뷰 스크립트; design.md를 패킷 참고 자료로 첨부).
2. 없으면 `python ~/.claude/skills/chief/scripts/call-codex.py --file R/design.md`. 프롬프트는 자문 요청서 형식(배경 → 검토 대상: 0절 요약·2절 스키마 DDL·4절 검증 규칙·8절 적용 계획 → 판정 요청: additive 위반·불변 훼손·멱등성·재처리 누락 여부를 항목별 동의/반대/조건부 + 근거 3개 이내 → 결론 먼저). 결과를 `R/_workspace/04_codex.md`에 저장(토큰·과금 경로 포함).
3. 종료코드 2(CLI 미설치·미로그인)면 생략하고 보고에 "외부 교차검증 미실행(사유)"을 명시한다. 종료코드 1이면 1회 재시도 후 동일 처리.
4. Codex 판정이 설계와 갈리는 항목은 총괄이 근거를 비교해 design.md 7절에 **병기**한다(채택·삭제하지 않음). 설계 변경이 필요하다고 판단되면 해당 구역 팀장을 부분 재실행으로 1회 재소환한다.

**B. 품질 검증 — 조건부.** 사용자가 게이트를 요청했거나, 설계가 마이그레이션(DDL)·정산/재고 같은 합산 산출·고정 저장 불변에 닿을 때 실행한다. 아니면 건너뛰고 보고에 "품질 검증 미실행(조건 미충족)"이라 적는다. A가 끝난 뒤(병기 반영된 design.md 기준)에 돈다.

1. Fable 동시 상주 확인: 총괄 외에 fable 팀원이 없어야 한다(팀장·실무자는 opus라 무관).
2. 정밀 검증 소환 — `Agent(subagent_type: "chief-verifier-detail", model: "fable", prompt: "검토 대상: R/design.md (경로만 전달, 02_*·03_* 파일은 근거 확인용 열람 가능). 형식(0~11절)·additive 원칙·이력 불변·계약 표 일치·명백한 오류(컬럼명 불일치, 규칙 ID 누락)를 전수 점검해 통과/반려 목록을 R/_workspace/04_gate_detail.md에 쓴다. 수정 금지.")`.
3. 정밀 검증 통과분만 최종 검증 소환 — `Agent(subagent_type: "chief-verifier-final", model: "fable", prompt: "검토 대상: R/design.md 중 정밀 검증 통과 절 목록(04_gate_detail.md의 통과 목록만 전달, 정밀 검증의 판정 근거는 전달하지 않음). 설계 판단 품질(재활용 여부, 증분·멱등 설계, 검증·모니터링의 불변 커버리지, 적용 계획의 승인 지점)을 보고 최종 통과/반려를 R/_workspace/04_gate_final.md에 쓴다. 수정 금지.")`. 정밀·최종 검증은 서로의 판정을 보지 못한다.
4. 반려분: 해당 구역 팀장을 1회 재소환해 수정(부분 재실행 규칙) → 총괄 재통합 → 정밀 검증부터 재검증 1회. 재반려는 design.md 7절에 "게이트 반려(사유)"로 남기고 진행 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).

### Phase 5: 정리·보고 (총괄, effort `xhigh`)
1. 팀장에게 종료를 알린다(팀 도구가 있으면 팀 정리). 검증자(정밀·최종 검증)는 판정 즉시 해산됐는지 확인.
2. `_workspace/`는 보존한다.
3. 사용자 보고: design.md 경로, 결정 필요 항목, 미완 구역(있으면), 다음 단계(적용은 승인 후). 보고에 포함: **편성표**(팀장·실무자·model·총괄 effort·구역), **검증 결과**(총괄 교차 점검 결과 + 품질 검증 실행 여부·통과/반려/재검증 횟수·Fable 안전 분류기 폴백 발생 여부), **Codex 판정 결과**(실행 경로: 프로젝트 절차/call-codex/미실행, 모델·과금 경로, 항목별 동의/반대/조건부 수, 병기·재설계 항목), **전략실장 자문** 호출 건수.
4. 피드백 요청: "설계에서 보완할 부분이 있나요? 팀 구성(구역 분할·실무자 범위)이나 순서를 바꾸고 싶은 점이 있나요?"

## 데이터 흐름

```
[총괄] ─01_assignment.md─┬─▶ [lead-build] ─Agent─▶ [schema] ─02_schema.md─▶ [etl] ─02_etl.md
                         │        │  ▲                                          │
                         │  계약  │  │ 컬럼 추가 요청 (SendMessage)              ▼
                         │        ▼  │                                  03_lead-build_design.md
                         └─▶ [lead-quality] ─Agent─▶ [validation] ─02_validation.md─▶ [monitoring] ─02_monitoring.md
                                                                                          │
                                                                                          ▼
                                                                                03_lead-quality_design.md
                     [총괄: 교차 점검·병합] ◀── 03_* 2개 + 02_* 4개 ──┘
                                │  (선택) 전략실장 자문 → 04_advice.md
                                ▼
                            design.md
                                │  (기본) call-codex / 프로젝트 Codex 절차 → 04_codex.md → 상충 시 7절 병기
                                │  (선택) 정밀 검증(fable) → 최종 검증(fable) → 04_gate_*.md
                                ▼
                     [총괄: 편성표·검증 결과·자문 건수 포함 보고]
```

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — SQL/DDL 정적 검사**: `bash ~/ju-harness-public/scripts/oracles/oracle-sql.sh D/design.md --out D/_workspace/03_oracle_sql.md`. 실패 시: 파괴적 DDL·비-additive 변경은 롤백 절이 있어야 검증으로 넘긴다. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 팀장 1명 실패/중단 | 1회 재소환(기존 부분 산출물 경로 전달). 재실패 시 그 구역을 총괄이 실무자 직접 호출로 대체하거나 "미완(사유)"으로 명시하고 통합 |
| 실무자 실패 | 팀장이 1회 재시도. 재실패 시 해당 절 "미완" 표시 후 진행 |
| 팀장 간 계약 교착(서로 대기) | 총괄이 SendMessage로 "02_schema.md 파일 기준 가정 계약 진행" 지시. 가정은 설계서에 표시 |
| 계약 상충(같은 항목 다른 값) | 삭제하지 않고 병기, design.md 7절 "결정 필요"로 사용자에게 |
| 두 팀장 모두 실패 | 사용자에게 알리고 진행 여부 확인 |
| Codex 호출 실패(종료코드 1) / 미설치·미로그인(2) | 1은 1회 재시도, 2는 생략. 둘 다 보고에 "외부 교차검증 미실행(사유)" 명시. 샌드박스 403이면 `sandbox.excludedCommands`에 codex 등록 안내(org-model §7) |
| Codex 판정이 설계와 전면 상충 | 총괄이 항목별 근거 비교 후 7절 병기. 재설계 필요 시 해당 팀장 부분 재실행 1회, 합의 불가는 "결정 필요" |
| 정밀·최종 검증 소환 시 Fable 상주 초과·크레딧 동의 대기 | fable 팀원 해산을 확인하고 재소환. 동의 프롬프트는 총괄이 먼저 자기 세션에서 처리(org-model §4.4). 게이트를 못 돌리면 "미실행(사유)" 명시 |
| 검증자가 안전 분류기 폴백(Opus로 전환) | 게이트 보고에 실사용 모델을 적게 하고, 폴백됐으면 판정 가중치를 낮춰 총괄이 재검토 |
| 산출물이 적용 행위 포함(마이그레이션 실행·DB 변경) | 즉시 중단·사용자 보고. 이 팀은 설계 전용 |
| 타임아웃 | 현재까지 파일로 통합, 누락 절 명시 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. eval 케이스: E06, E20 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E06,E20`). 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

## 실행 후
결과 보고 뒤 반드시 피드백 기회를 준다. 같은 유형의 피드백이 2회 반복되면 해당 스킬·에이전트 수정을 제안하고 CLAUDE.md 변경 이력에 기록한다.
