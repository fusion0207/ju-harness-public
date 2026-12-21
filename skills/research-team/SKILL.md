---
name: research-team
description: "다각도 리서치 오케스트레이터 — 웹·학술·커뮤니티 3명 병렬 조사 → 교차 검증(신뢰도 등급) → research-report.md. '조사해줘', '리서치', '여러 각도로', '학술 자료 포함', '커뮤니티 반응', '팩트체크', '종합 보고서'에 사용. 외부 독자용 기술 서술('릴리스 노트', '변경 이력', '공지문', '테크블로그')도 techwriter 레인으로. 후속('다시 조사', '보고서 보완·갱신')도 이 스킬. 검색 한 번으로 끝나는 확인은 WebSearch 직접. 직접 호출이 아니면 chief 경유. 호칭: 가트너(Gartner)."
---

# Research Team — 다각도 조사·교차 검증·종합 보고서 오케스트레이터

주제 하나를 **세 관점(공식·학술·현장 반응)에서 동시에 조사**하고, 교차 검증으로 신뢰도 등급을 매긴 뒤, 등급에 묶인 보고서를 낸다. 한 에이전트가 혼자 검색하면 관점이 한쪽으로 쏠리고, 검증 없이 쓰면 2차 보도가 사실로 둔갑한다. 이 두 실패를 막는 것이 이 팀의 존재 이유다.

## 실행 주체

이 문서는 팀장 **가트너**(`research-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/research-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> research-team direct` 로 연다(팀장 소환 요구 면제).

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

**외부 참고 서가:** 공공 데이터는 `~/ju-harness-public/skills/lib-team/shelf/k-skill/<도구>/instruction.md`(공개 조회 전용 — 우리 데이터 질의 금지, 공식 키 우선, npx 금지; 목록 `lib-team/references/catalog.md` E) — KOSIS·DART·ECOS·LOCALDATA. 조사 수치에 값·기준 시점·출처·확인일을 함께 남긴다.

## 실행 모드: 하이브리드

| Phase | 모드 | effort(참고) | 이유 |
|-------|------|------------|------|
| 1. 준비 | 오케스트레이터 단독 | `xhigh` | 편성 오류가 가장 비싸다 |
| 2. 조사 | 에이전트 팀 (3명 병렬) | `high` | 발견·상충을 실시간 공유해야 관점 간 괴리가 조사 중에 잡힌다 |
| 3. 교차 검증 | 서브 에이전트 (1명) | `xhigh` | 독립 검증. 조사자와 소통하면 판정이 오염된다 |
| 4. 보고서 | 서브 에이전트 (1명) | `high` | 단독 집필 |
| 5. 재검토 | 서브 에이전트 (검증자 → 작성자 1회) | `xhigh` | 생성-검증 루프, 최대 1회 |
| 5-1. 품질 검증(선택) | 서브 에이전트 (정밀 검증 → 최종 검증 순차) | `xhigh` | chief 이중 게이트. 민감 보고서만 |
| 6. 정리·보고 | 오케스트레이터 단독 | `xhigh` | 최종 판단 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

`Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있으면(`~/.claude/agents/research-*.md`) **팀 모드** — 아래 정의대로 팀원을 소환한다. 없으면(일반 채팅·단독 모드) **한 모델이 역할을 순서대로 바꿔가며** 같은 절차를 수행한다:

- 역할 순서: 웹 조사 → 학술 조사 → 커뮤니티 조사 → 교차 검증 → 보고서 → (선택) 기술 서술 → 재검토(FIX 1회)
- 각 역할 착수 전 해당 스킬 문서를 읽는다: 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`.
- SendMessage 공유·조율은 산출물의 '공유 대상'/'계약' 절에 적는 것으로 대체한다.
- 저장소가 없으면 `_workspace/` 파일 대신 응답 본문의 절(같은 제목)로 산출하고, 긴 산출물은 단계별로 나눠 응답한다.
- WebSearch/WebFetch가 없으면 사용자 제공 자료와 모델 지식으로 진행하되 그 주장에 '미검증' 태그를 붙인다.
- 산출물(보고서) 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행`을 적는다. 팀 검증·품질 검증을 실행한 것처럼 보고하지 않는다(org-model §0 "흉내 내기 금지"와 같은 취지).

## 에이전트 구성

| 이름 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| web | research-web | `sonnet` | 뉴스·공식 발표·기관 보고서 | research-web-search | `_workspace/02_web_findings.md` |
| academic | research-academic | `sonnet` | 논문·연구 보고서(근거 위계) | research-academic-search | `_workspace/02_academic_findings.md` |
| community | research-community | `sonnet` | 커뮤니티 반응(정서·빈도·편향) | research-community-scan | `_workspace/02_community_findings.md` |
| verifier | research-verifier | `fable` | claim 매트릭스·등급·보고서 검토 | research-cross-verify | `_workspace/03_verifier_matrix.md`, `05_verifier_review.md` |
| writer | research-writer | `opus` | 종합 보고서 | research-report-writing | `research-report.md`, `_workspace/06_writer_fixlog.md` |
| techwriter (선택) | research-techwriter | `opus` | 검증된 사실·저장소 증거 → 릴리스 노트·변경 이력·공지·테크블로그 | research-techwriting | `techdoc.md`, `_workspace/06_techwriter_fixlog.md` |
| (선택) 정밀·최종 검증 | chief-verifier-detail / -final | `fable` | 품질 검증: 전수 1차 / 최종 판정 | org-model §4.2 | `_workspace/07_gate_detail.md`, `07_gate_final.md` |
| (선택) 전략실장 | chief-strategist (이름 없음) | `fable` (effort max) | 상충 claim 판단 자문 1회 | org-model §5 | `_workspace/03_strategist_advice.md` |

모든 `Agent` 호출은 **역할 파일의 `model` 값을 `model` 매개변수에 명시**한다(소환 시점 고정, 사후 변경 불가). 조사 크루가 판단이 섞이는 주제면 실장 재량으로 `sonnet`→`opus` 승격 가능. Fable 동시 상주는 실장 포함 최대 3 — verifier(fable)가 끝난 뒤에만 정밀·최종 검증을 소환한다.

## 산출물 경로
실행 디렉토리 `R = {저장소 루트}/docs/harness/research/{slug}/` (slug = 주제 kebab-case, 같은 주제 재조사면 `-YYYYMMDD` 접미).

| 파일 | 작성자 |
|------|--------|
| `R/_workspace/00_input.md` | 오케스트레이터 (주제·목적·독자·기간·언어) |
| `R/_workspace/00_tasks.md` | 오케스트레이터 생성, 팀원 갱신 |
| `R/_workspace/02_{web,academic,community}_findings.md` | 조사자 |
| `R/_workspace/03_verifier_matrix.md` | verifier |
| `R/research-report.md` | writer |
| `R/techdoc.md`, `R/_workspace/06_techwriter_fixlog.md` | techwriter (선택) |
| `R/_workspace/05_verifier_review.md`, `06_writer_fixlog.md` | verifier / writer |

`_workspace/`는 삭제하지 않는다(사후 검증·감사 추적).

## 워크플로우

### Phase 0: 컨텍스트 확인
1. 사용자 요청에서 slug를 정하고 `R/_workspace/` 존재 여부를 본다.
2. 분기:
   - **미존재** → 초기 실행. Phase 1.
   - **존재 + 부분 수정 요청**("커뮤니티만 다시", "요약 짧게", "최신 자료 보강") → **부분 재실행**. 해당 에이전트만 재호출하고 프롬프트에 기존 파일 경로와 피드백을 넣는다. 조사자를 재호출했으면 verifier 증분 재검증 → writer 부분 업데이트 순으로 이어간다. 작성자만 재호출하면 verifier 재검토는 생략 가능(등급 변경 없음).
   - **존재 + 새 입력**(다른 주제·다른 기간) → **새 실행**. 기존 `_workspace/`를 `_workspace_{YYYYMMDD_HHMMSS}/`로 이동, `research-report.md`도 `report_{동일타임스탬프}.md`로 이동 후 Phase 1.

### Phase 1: 준비
**실행 모드:** 오케스트레이터 단독
1. 사용자 입력에서 **주제 / 목적(의사결정·배경 이해·비교) / 독자(경영진·실무자·일반) / 기간 / 언어**를 파악한다. 빠진 항목은 묻지 않고 기본값(목적=배경 이해, 독자=실무자, 기간=최근 12개월, 언어=한/영 병행)을 적용하고 `00_input.md`에 "기본값 적용" 표기.
2. `R/_workspace/` 생성, `00_input.md` 저장.
3. `00_tasks.md` 작성:
   ```
   | 작업 | 담당 | 상태 | 의존 |
   | 웹·공식 조사 | web | 대기 | - |
   | 학술 조사 | academic | 대기 | - |
   | 커뮤니티 조사 | community | 대기 | - |
   | 교차 검증 | verifier | 대기 | 위 3개 |
   | 보고서 | writer | 대기 | 교차 검증 |
   | 재검토·FIX | verifier→writer | 대기 | 보고서 |
   ```

### Phase 2: 병렬 조사
**실행 모드:** 에이전트 팀
단일 메시지에서 3개 `Agent` 호출:
```
Agent(name: "web",       subagent_type: "research-web",       model: "sonnet", run_in_background: true,
      prompt: "주제·목적·독자·기간·언어 + R 경로 + 'research-web-search 스킬 절차대로 조사, 동료 web/academic/community, 완료 시 00_tasks.md 갱신'")
Agent(name: "academic",  subagent_type: "research-academic",  ... 동일 구조, research-academic-search)
Agent(name: "community", subagent_type: "research-community", ... 동일 구조, research-community-scan)
```
프롬프트에 반드시 넣을 것: R 절대 경로, 동료 세 이름, 출력 파일명, "상충은 삭제하지 말고 양쪽 태그", "다른 담당 요청은 우선 처리".

팀원 간 통신(팀원이 자체 수행):
- web → academic: 논문·기관 보고서 URL / web → community: 사건 날짜
- academic → community: 학술 결론과 대중 인식 괴리 지점 / academic → web: 논문이 인용한 통계 원문
- community → web: 반복 제기 사실 주장 확인 요청 / community → academic: 체감 효과 근거 질의

리더(오케스트레이터)는 완료 알림을 기다린다. 한 팀원이 완료된 뒤 다른 팀원이 오래 걸리면 `SendMessage`로 진행 상황을 묻고, 필요 시 "현재까지로 마감"을 지시한다.

### Phase 3: 교차 검증
**실행 모드:** 서브 에이전트
3개 조사 파일 확인(누락 시 에러 핸들링 표) 후:
```
Agent(name: "verifier", subagent_type: "research-verifier", model: "fable",
      prompt: "R 경로 + 'research-cross-verify 스킬대로 03_verifier_matrix.md 작성. 보강 요청 있으면 반환 메시지에 담당·내용'")
```
반환 메시지에 **보강 요청**이 있으면 해당 조사자를 **1회만** 재호출(기존 파일 경로 + 보강 내용) → verifier를 재검증 모드로 1회 재호출. 두 번째 보강 요청은 무시하고 매트릭스의 D 등급으로 남긴다.

**자문 훅(선택):** 상충 claim 중 어느 쪽을 채택할지 실장 판단이 갈리면 `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`, 역할 파일 effort max)로 **1회** 호출한다. 프롬프트는 자문 요청서 형식 — ① 배경 ② 실장의 잠정 판단과 갈림점 ③ 판정 요청·답변 형식. 세션 맥락을 모르므로 매트릭스 해당 행과 양쪽 근거를 본문에 넣는다. 결과를 `03_strategist_advice.md`에 저장하고 verifier 재검증 시 전달한다(등급 결정은 여전히 verifier).

### Phase 4: 보고서 작성
**실행 모드:** 서브 에이전트
```
Agent(name: "writer", subagent_type: "research-writer", model: "opus",   # 역할 파일 model 값
      prompt: "R 경로 + 독자·목적 + 'research-report-writing 스킬대로 R/research-report.md 작성 후 재검토 요청'")
```

### Phase 4-1: 기술 서술 (선택, techwriter 레인)
**실행 모드:** 서브 에이전트
**조건:** 브리프의 산출물 유형이 릴리스 노트 / 변경 이력 / 공지문 / 테크블로그 / 기술 소개(외부 독자용 서술)일 때. 두 가지 입구가 있다.
- **리서치 후 서술**: Phase 3까지 돈 뒤 `research-report.md`·`03_verifier_matrix.md`의 A/B 등급 사실만 재료로.
- **저장소 증거만으로 서술**(리서치 생략): 브리프가 "릴리스 노트 써줘"처럼 조사 없이 저장소 변경을 설명하는 일이면 Phase 2~4를 건너뛰고 Phase 1 → 4-1로 간다. 재료는 `git log/diff`·PR·테스트 결과(`[G]` 근거). `00_input.md`에 "리서치 생략(저장소 증거 모드)" 표기.
```
Agent(name: "techwriter", subagent_type: "research-techwriter", model: "opus",
      prompt: "R 경로 + 유형·독자·톤·공개 범위 + (있으면) research-report.md·매트릭스 경로, 대상 저장소 경로·이전 릴리스 태그 + 'research-techwriting 스킬대로 R/techdoc.md 작성, 사실 문장마다 근거 ID, 민감 정보 제외, 부록 B 불변 자료'")
```
완료 후 Phase 5 재검토를 **techdoc.md 대상으로도** 돈다(verifier가 사실 문장 ↔ 매트릭스/저장소 대조, 근거 없는 문장 FIX, 1회). 외부 독자용이면 verifier PASS 뒤 `/humanize-scan` → 필요 시 `/humanize`(`~/ju-harness-public/rules/korean-prose-quality.md`), 윤문 뒤 부록 B(버전·명령·수치·고유명사)가 바이트 단위로 보존됐는지 diff로 확인한다. 사용자 매뉴얼·FAQ 갱신은 이 레인이 아니라 ops-team이다.

### Phase 5: 재검토·FIX (최대 1회)
**실행 모드:** 서브 에이전트 순차
1. `Agent(name: "verifier", …, prompt: "재검토 모드: R/research-report.md를 03 매트릭스와 대조해 05_verifier_review.md 작성")`
2. PASS → Phase 6. FIX → `Agent(name: "writer", …, prompt: "05_verifier_review.md의 FIX 항목만 수정, 06_writer_fixlog.md 기록")`
3. FIX 반영 후 verifier 2차 검토 1회. 남는 문제는 "잔여 이슈"로 PASS 처리. **더 이상 루프하지 않는다.**

### Phase 5-1: 품질 검증 (선택 — chief 이중 검증)
**실행 모드:** 서브 에이전트 순차 (정밀 검증 → 최종 검증)
**조건:** 사용자가 요청했거나, 보고서가 **의사결정·투자·법규 판단**에 쓰일 때(`00_input.md` 목적=의사결정). 그 외는 생략하고 보고에 "품질 검증 생략"을 적는다.
1. verifier(fable)가 해산됐는지 확인한다(Fable 동시 상주 ≤3: 실장 + 정밀 검증 + 최종 검증).
2. `Agent(subagent_type: "chief-verifier-detail", model: "fable", prompt: "검증 대상: R/research-report.md, R/_workspace/03_verifier_matrix.md. 전수 1차 검증(형식·기준 충족·명백한 오류) 후 통과/반려 목록을 R/_workspace/07_gate_detail.md에 작성")` — 대상 경로만 준다.
3. 정밀 검증 통과분만 `Agent(subagent_type: "chief-verifier-final", model: "fable", prompt: "검증 대상: R/research-report.md(정밀 검증 통과 항목 목록 동봉, 정밀 검증 판정 근거는 미동봉). 판단 품질 품질 검증, 통과/반려를 R/_workspace/07_gate_final.md에 작성")`. 정밀·최종 검증은 서로의 판정을 보지 못한다.
4. 반려 → writer 재호출(반려 항목만 수정, `06_writer_fixlog.md` 추가) → 정밀 검증부터 재검증 **1회**. 재반려는 "게이트 잔여 이슈"로 보고서 상단에 명시하고 진행한다 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).
5. (선택) 외부 교차검증: 전략·수치 판단이 핵심이면 `python ~/.claude/skills/chief/scripts/call-codex.py --file R/research-report.md`(Codex CLI 있을 때). 종료코드 2면 생략하고 보고에 명시. 판정이 갈리면 근거를 비교해 실장이 결정하고 보고에 병기한다.
6. 정밀·최종 검증은 완료 즉시 해산한다(Fable 상주 시간 최소화).

### Phase 6: 정리·보고
1. `00_tasks.md` 전 항목 완료 확인.
2. 사용자에게 보고: `R/research-report.md` 경로, 등급 분포(A/B/C/D), 상충·미검증 수, 조사 누락 영역, 잔여 이슈.
   보고에 반드시 포함(chief 보고 항목): **편성표**(이름·model·effort·구역), **검증 결과**(교차 검증 등급 분포 + 재검토 PASS/FIX 횟수 + 품질 검증 실행 여부·통과/반려/재검증 횟수, Fable 안전 분류기 폴백 발생 여부), **자문·외부 교차검증 호출 건수**(전략실장 n회, Codex n회), 산출물 목록.
3. 피드백 요청: "결과에서 보강하거나 고칠 부분이 있나요? 팀 구성·조사 범위에 바꾸고 싶은 점이 있나요?" — 피드백이 오면 Phase 0 부분 재실행으로 처리한다.

## 데이터 흐름
```
사용자 → [오케스트레이터] → 00_input.md, 00_tasks.md
                │  Phase 2 (팀)
     ┌──────────┼──────────┐
   [web] ⇄ [academic] ⇄ [community]     ← SendMessage로 발견·상충 공유
     │          │           │
 02_web     02_academic  02_community
     └──────────┼──────────┘
                ↓  Phase 3 (서브)
           [verifier] → 03_verifier_matrix.md ──(보강 요청 1회)──→ 조사자 재호출
                ↓  Phase 4 (서브)
            [writer] → research-report.md
                ↓  Phase 5 (서브, 1회)
           [verifier] → 05_review (PASS/FIX) → [writer] FIX → 06_fixlog
                ↓  Phase 5-1 (선택, 서브 순차 — verifier 해산 후)
           [정밀 검증 chief-verifier-detail] → 07_gate_detail → [최종 검증 -final] → 07_gate_final → (반려) [writer] → 정밀 검증 재검증 1회
                ↓
        사용자 보고(편성표·검증 결과·자문 건수) + 피드백 요청
```

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 출처 URL 실재**: `python3 ~/ju-harness-public/scripts/oracles/oracle-urls.py R/research-report.md R/_workspace/02_*_findings.md --out R/_workspace/03_oracle_urls.md`. 실패 시: 죽은 URL 을 근거로 쓴 문장은 verifier 재검토 전에 writer 가 고친다. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 조사자 1명 실패/타임아웃 | 1회 재호출. 재실패 시 그 영역 없이 진행, verifier에 "누락" 전달(등급 상한 B), 보고서 해당 절 "조사 미수행" 명시 |
| 조사자 2명 이상 실패 | 사용자에게 알리고 진행 여부 확인 |
| 조사자 파일이 형식 미준수 | verifier가 자유 서술에서 claim 추출("추출 claim" 표기). 재호출하지 않는다 |
| 조사자 간 상충 | 삭제하지 않음. 양쪽 태그 → verifier 병기 → 보고서 7절 |
| verifier 실패 | 1회 재호출. 재실패 시 writer에게 "매트릭스 없음" 예외 모드 지시(자체 신뢰도 임시 등급 + 경고) |
| writer 실패 | 1회 재호출. 재실패 시 매트릭스와 조사 파일 경로를 사용자에게 전달하고 종료 |
| 웹 접근 차단(검색·페이월) | 조사자가 "간접 수집/원문 미확인" 표기 후 등급 하향. 오케스트레이터 개입 없음 |
| 보강 요청이 2회째 | 무시. D 등급으로 남김 |
| FIX 루프 2회째 | 잔여 이슈로 PASS 처리 |
| 주제가 너무 넓음(조사자가 상한 도달) | 보고서 9절에 미탐색 축 명시. 후속 실행에서 하위 주제로 slug 분리 제안 |
| 품질 검증 재반려(2회째) | 등급 L/XL이면 **멈추고 사용자 결정**(`~/ju-harness-public/rules/verification-verdicts.md` §4, 산출물 상단에 '품질 검증 미승인' 표기). S/M만 게이트 잔여 이슈로 보고서 상단 명시, 더 루프하지 않음 |
| 정밀·최종 검증 소환 실패 또는 Fable 폴백(Opus로 전환 알림) | 1회 재소환. 재실패·폴백 시 "실사용 모델"을 보고에 적고 게이트 판정 가중치를 낮춰 실장이 재검토 |
| 전략실장 자문 실패 | 자문 없이 verifier 판정으로 진행, 보고에 명시 |
| techwriter가 근거 없는 사실 문장을 씀 | verifier 재검토에서 FIX(1회). 근거를 못 대면 문장 삭제 또는 "확인 필요"로 낮춤. 외부 공개 전 민감 항목(비밀값·내부 호스트·미공개 수치) 제외 여부를 리더가 확인 |
| 저장소 증거 모드에서 git 이력이 얕음·PR 접근 불가 | 확인 가능한 범위만 쓰고 "범위 밖" 절 명시, 보고에 표기 |
| Codex CLI 없음(종료코드 2) | 외부 교차검증 생략, 보고에 명시 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. eval 케이스: E01, E05, E13 (`bash ~/ju-harness-public/scripts/harness-eval.sh --only E01,E05,E13`). 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

## 실행 후 피드백
매 실행 종료 시 반드시 묻는다: "결과에서 개선할 부분이 있나요? 에이전트 팀 구성이나 조사 범위·워크플로우에 바꾸고 싶은 점이 있나요?" 피드백 유형에 따라 스킬(결과 품질) / 에이전트 정의(역할) / 이 오케스트레이터(순서·팀 구성) / description(트리거 누락)을 수정하고 CLAUDE.md 변경 이력에 기록한다.
