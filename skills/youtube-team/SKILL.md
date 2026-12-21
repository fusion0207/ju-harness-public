---
name: youtube-team
description: "유튜브 콘텐츠 오케스트레이터(감독자 패턴) — 트렌드 조사·대본·제목/태그 SEO·썸네일 컨셉을 producer가 배정·조율, 정책·사실·정합 검토 → content.md. '유튜브 영상 기획', '대본 써줘', '영상 스크립트', '콘텐츠 아이디어', '트렌드 조사', '제목 추천', '태그·SEO', '썸네일 기획', '쇼츠 대본', '다음 영상 뭐 찍지'와 후속('대본만 다시', '쇼츠 추가')에 사용. 'MP4로 렌더해줘'·'인트로 영상 만들어줘'는 선택 렌더 레인(Phase 5-2). 썸네일 실제 시안은 design-team, 유료 광고는 campaign-team. 직접 호출이 아니면 chief 경유. 호칭: 지미(Jimmy)."
---

# YouTube Team — 유튜브 콘텐츠 제작 오케스트레이터 (감독자 패턴)

감독자 `youtube-producer`가 작업 대장을 소유하고 워커 4명(트렌드·대본·SEO·썸네일)에게 작업을 **동적으로** 배정·재배정한다. 결과는 검토자(`youtube-reviewer`)의 정책·사실·정합 판정을 거쳐 하나의 콘텐츠 패키지(`content.md`)로 나온다.

## 실행 주체

이 문서는 팀장 **지미**(`youtube-lead`)의 실행 지침이다. 실장은 브리프를 넘기고 결과를 받아 최종 점검·머지·보고한다. 문서 안의 "리더·오케스트레이터·실장 effort" 표기는 팀장을 뜻한다.
- 크루를 부르기 전에 **편성 판단**(`~/ju-harness-public/skills/chief/references/lead-staffing.md`) — 단독·소편성·정편성·대량, 근거를 `_workspace/00_staffing.md` 에. 아래 에이전트 구성표는 **정편성 기준의 상한**이다.
- "품질 검증(정밀·최종)"·"자문(전략실장·Codex)" 절은 팀장이 실행하지 않고 반환 메시지에 권고로 넘긴다 — 실장이 실행한다.
- 직접 호출(`/youtube-team`)이면 메인 세션이 이 문서로 팀장 역할을 겸한다(편성 판단·품질 검증 판단 포함). 임무는 `mission.sh open <D> <등급> youtube-team direct` 로 연다(팀장 소환 요구 면제).

## 조직 내 위치

- **상위: 실장**(메인 세션, `~/.claude/skills/chief`). 사용자가 이 스킬을 직접 호출하지 않았다면 chief가 요청을 받아 브리프(목적·산출물·범위·민감도·게이트 여부·이전 산출물)와 함께 이 팀을 배정한 것이다. 브리프가 있으면 Phase 1에서 그대로 쓴다.
- **팀 운영 규범: chief 조직 모델**(`~/.claude/skills/chief/references/org-model.md`). 팀원 model은 역할 파일 값(팀장급 opus · 크루 sonnet · 검증 fable), 소환 시점 고정, 크루 중첩 소환 금지, 검증자 읽기 전용, Fable 동시 상주 ≤3, effort 단계를 따른다. 이 팀에서 **감독자 producer가 팀장 자리**이고 워커가 크루 자리다.
- **자문·품질 검증 호출 판단은 chief의 권한**이다. 아래 "자문 훅"·"품질 검증"는 chief가 그 지점에서 필요 여부를 정하는 자리다. Fable 한도 소진 시에는 chief의 임시 운영(Opus 5.5) 지시를 따르고 보고에 표기한다.

## 실행 모드: 에이전트 팀 (감독자 패턴)

| Phase | 모드 | effort(참고) | 이유 |
|-------|------|------------|------|
| 1 준비 | 리더(오케스트레이터) | `xhigh` | 브리프·채널 정보 해석, 편성 |
| 2 팀 가동 | 에이전트 팀 5명(producer + 워커 4) | `high` | producer가 동적 배정, 워커 간 정보 교환에 실시간 통신 필요 |
| 2-G 주제 선택 게이트 | 리더 ↔ 사용자 | `xhigh` | 주제는 채널 방향을 정하는 결정이라 사용자가 고른다 |
| 3 패키지 정합·수정 루프 | 에이전트 팀(producer 주도, ≤2라운드) | `high` | 제목·썸네일·훅 약속 일치 점검과 재작업 |
| 4 검토 | 서브 에이전트(reviewer) | `xhigh` | 정책·사실·정합 독립 판정 |
| 5 통합 | 리더 | `xhigh` | content.md 작성 |
| 5-1 품질 검증(선택) | 서브 에이전트 정밀 검증→최종 검증 | `xhigh` | chief 검증 게이트. 조건부 |
| 6 정리·보고 | 리더 | `xhigh` | 보고·피드백 |

**effort:** 세션 `xhigh` 고정 — `/effort` 는 사용자 명령이라 실장(모델)이 전환하지 않는다. 단계별 차이는 역할 파일 `effort:` 로 난다(chief §5). 위 표의 effort 열은 참고값이다.

**소환 규격(모드 B, v2):** 팀 = 한 메시지에서 `Agent` 를 이름 붙여 병렬 호출(`name`·`subagent_type`=역할 파일명·`model`=역할 파일 값 명시·`run_in_background: true`), 팀원 간 `SendMessage({to})`, 공유 대장 `_workspace/00_tasks.md`, 해산 = 전원 완료 알림. `TeamCreate` 류 도구는 없다(v1 폐기). 원문: `~/ju-harness-public/skills/chief/references/execution-modes.md` §모드 B.

## 실행 환경 판별

`Agent` 도구가 있고 이 팀의 역할 파일이 등록돼 있으면(`~/.claude/agents/youtube-*.md`) **팀 모드** — 아래 정의대로 소환한다. 없으면(일반 채팅·단독 모드) **한 모델이 역할을 순서대로 바꿔가며** 같은 절차를 수행한다:

- 역할 순서: producer(대장 설계) → 트렌드 조사 → (주제 선택 게이트) → 대본 → SEO → 썸네일 → producer(정합 점검·수정 ≤2라운드) → 검토자
- 각 역할 착수 전 해당 스킬 문서를 읽는다: 같은 패키지에 `references/roles/<skill>.md`가 있으면 그것, 없으면 `.claude/skills/<skill>/SKILL.md`.
- SendMessage 교환은 산출물의 '공유 대상' 절에 적는 것으로 대체하고, 작업 대장은 응답 안의 표로 유지한다.
- 저장소가 없으면 `_workspace/` 파일 대신 응답 본문의 절(같은 제목)로 산출하고, 긴 산출물은 단계별로 나눠 응답한다.
- WebSearch/WebFetch가 없으면 트렌드·경쟁 수치를 모델 지식과 사용자 제공 자료로 대체하고 '미검증' 태그를 붙인다.
- 산출물 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행` 을 적는다. 동적 배정·검토를 팀으로 실행한 것처럼 보고하지 않는다(org-model §0과 같은 취지).

## 에이전트 구성

| 팀원 | subagent_type | model | 역할 | 스킬 | 출력 |
|------|--------------|-------|------|------|------|
| producer | youtube-producer | opus | 감독자: 대장 소유·동적 배정·재배정·정합 점검 | youtube-supervision | `_workspace/00_tasks.md`, `04_producer_package.md` |
| trend | youtube-trend-researcher | sonnet | 트렌드·검색 수요·경쟁 영상·주제 후보 | youtube-trend-research | `_workspace/02_trend_report.md` |
| script | youtube-scriptwriter | opus | 구성안·대본·쇼츠 파생 대본 | youtube-scriptwriting | `_workspace/03_script.md` |
| seo | youtube-seo | sonnet | 제목·설명·태그·키워드 맵·업로드 시간 | youtube-seo-optimization | `_workspace/03_seo.md` |
| thumbnail | youtube-thumbnail | opus | 썸네일 컨셉 3안·생성 프롬프트·A/B 조합 | youtube-thumbnail-concept | `_workspace/03_thumbnail.md` |
| reviewer | youtube-reviewer | fable | 정책·저작권·광고 적합성·사실·정합 판정(도메인 검증) | youtube-content-review | `_workspace/05_reviewer_report.md` |
| (정밀·최종 검증, 선택) | chief-verifier-detail / -final | fable | 품질 검증 | org-model §4.2 | `_workspace/06_gate_detail.md`, `06_gate_final.md` |
| (전략실장, 선택) | chief-strategist(이름 없음) | fable(`effort: max`) | 채널 전략 방향 갈림 자문 1회 | org-model §5 | `_workspace/02_strategist_advice.md` |
| (리더) | — | 실장 세션(fable xhigh) | 게이트·통합·보고 | 이 스킬 | `content.md` |

model 값은 `agents/<name>.md`의 `model:`과 같아야 하며 Agent 호출 시 그대로 `model` 매개변수에 넣는다. Fable 동시 상주는 최대 3(실장 + 2) — reviewer가 상주 중이면 정밀·최종 검증을 띄우지 않는다.

## 산출물 경로

실행 디렉토리 `{저장소 루트}/docs/harness/youtube/{slug}/` (slug = 채널 또는 주제 kebab-case + 필요 시 날짜). 저장소가 없으면 현재 작업 디렉토리 기준.

| 파일 | 내용 |
|------|------|
| `_workspace/00_input/brief.md` | 브리프: 채널·니치·타겟 시청자·영상 길이/형식·톤·목표 지표·금지 사항·지정 주제(있으면) |
| `_workspace/00_input/channel.md` | 채널 정보: 기존 인기 영상·구독자 규모·업로드 주기·브랜드 요소(사용자 제공 또는 조사) |
| `_workspace/00_tasks.md` | 작업 대장(producer 소유) |
| `_workspace/01_topic_decision.md` | 주제 선택 게이트 결과 |
| `_workspace/02_trend_report.md` | 트렌드 보고서·주제 후보 |
| `_workspace/03_script.md` · `03_seo.md` · `03_thumbnail.md` | 워커 산출물 |
| `_workspace/04_producer_package.md` | producer 정합 점검표 + 통합 초안 |
| `_workspace/05_reviewer_report.md` | 검토 판정 |
| `_workspace/06_gate_detail.md` · `06_gate_final.md` | 품질 검증(선택) |
| `content.md` | 최종 콘텐츠 패키지 |
| `_workspace/07_render_brief.md` | 렌더 장면표·쓴 자산 목록(선택 렌더 레인, Phase 5-2) |

## 워크플로우

### Phase 0: 컨텍스트 확인
1. slug를 정하고 `{실행디렉토리}/_workspace/` 존재 여부를 본다.
2. 분기:
   - 미존재 → **초기 실행**, Phase 1로
   - 존재 + 부분 수정("대본만 다시", "제목만 다시", "썸네일 수정", "쇼츠 추가") → **부분 재실행**: producer만 재소환하고 대장에 해당 워커의 재작업 한 줄을 추가하게 한다 → producer가 그 워커만 배정·소환(이미 종료됐으면 리더가 같은 name으로 재소환) → Phase 3 정합 점검(변경 항목과 연동 항목만) → Phase 4 검토(변경분) → Phase 5 재통합
   - 존재 + 새 주제/새 편 → **새 실행**: 기존 `_workspace/`를 `_workspace_{YYYYMMDD_HHMMSS}/`로 이동 후 Phase 1
3. "이전 영상 기반으로 다음 편"이면 이전 `content.md`를 `00_input/previous_content.md`로 복사해 시리즈 연속성(오프닝 형식·썸네일 톤)을 입력에 넣는다.

### Phase 1: 준비 (리더) — effort `xhigh`
1. **규약·채널 정보 로드:** 저장소가 있으면 `CLAUDE.md`·README를 읽어 브랜드·금기 사항이 있는지 본다. 사용자가 채널 URL·기존 영상·분석 캡처를 주면 `00_input/channel.md`에 정리한다. 없으면 "채널 정보 없음 — 니치 기준 조사"로 둔다.
2. 브리프(`00_input/brief.md`) 작성: 채널·니치·타겟 시청자·형식(롱폼/쇼츠/둘 다)·목표 길이·톤·목표 지표(조회·CTR·시청 지속)·금지 사항·지정 주제. 빠진 항목은 "미정"으로 두고 워커가 가정하게 한다(사용자에게 되묻지 않는다).
3. 주제가 이미 지정됐으면 `01_topic_decision.md`에 "사용자 지정"으로 기록 — Phase 2-G를 건너뛴다.

### Phase 2: 팀 가동 (감독자 동적 배정) — 실행 모드: 에이전트 팀, effort `high`

단일 메시지에서 5개 Agent를 병렬 호출(`run_in_background: true`):

```
Agent(name: "producer",  subagent_type: "youtube-producer",          model: "opus",   prompt: P)
Agent(name: "trend",     subagent_type: "youtube-trend-researcher",  model: "sonnet", prompt: W)
Agent(name: "script",    subagent_type: "youtube-scriptwriter",      model: "opus",   prompt: W)
Agent(name: "seo",       subagent_type: "youtube-seo",               model: "sonnet", prompt: W)
Agent(name: "thumbnail", subagent_type: "youtube-thumbnail",         model: "opus",   prompt: W)
```
- **P(producer 프롬프트):** 실행 디렉토리, brief·channel 경로, 주제 지정 여부, 팀원 이름 목록, "youtube-supervision 스킬 절차로 00_tasks.md를 설계·소유하고 워커에게 SendMessage로 배정하라. 주제 후보가 나오면 리더에게 `TOPIC_GATE` 메시지로 후보 표를 보내고 선택을 기다려라. 패키지 초안이 되면 `PACKAGE_READY`를 리더에게 보내라."
- **W(워커 공통):** 실행 디렉토리, 자기 스킬명·출력 경로, "producer의 배정 메시지를 받기 전에는 착수하지 말고 스킬 문서와 입력만 읽어 둔다. 완료·막힘은 producer에게 SendMessage로 보고하고 00_tasks.md 자기 행 상태를 갱신한다. 동료 간 정보는 스킬의 공유 규칙대로 직접 보낸다."

**producer의 기본 배정 순서(대장 초기값, 상황에 따라 producer가 바꾼다):**

| # | 작업 | 담당 | 의존 |
|---|------|------|------|
| T1 | 트렌드·경쟁 분석, 주제 후보 5~10 | trend | — |
| G | 주제 선택 게이트 | 리더↔사용자 | T1 (지정 주제면 생략) |
| S1 | 구성안(챕터·훅 후보 3) | script | G |
| E1 | 키워드 맵·제목 후보 10 초안 | seo | G |
| S2 | 대본 본문·쇼츠 파생 | script | S1, E1(주 키워드) |
| H1 | 썸네일 컨셉 3안 | thumbnail | S1(훅), E1(제목 후보) |
| E2 | 설명란·타임스탬프·태그·고정 댓글 | seo | S2(챕터) |
| P1 | 패키지 정합 점검 | producer | S2, E2, H1 |

**동적 배정 예:** trend가 주제 후보를 빨리 끝내면 producer가 곧바로 게이트를 요청한다. script가 막히면 seo의 키워드 맵을 먼저 넘겨 재개시킨다. thumbnail이 실패하면 1회 재지시 후 script에게 "썸네일 텍스트 후보만" 임시 배정한다. 규칙 전문은 `youtube-supervision` 스킬.

**리더 모니터링:** 리더는 producer의 `TOPIC_GATE` / `PACKAGE_READY` / `BLOCKED` 메시지만 처리한다. 워커 유휴 알림이 와도 producer가 배정하지 않은 작업을 리더가 직접 시키지 않는다(배정 권한 일원화).

### Phase 2-G: 주제 선택 게이트 — effort `xhigh`
1. producer가 보낸 후보 표(주제·근거 점수·검색 수요·경쟁 강도·채널 적합·제작 난이도)를 사용자에게 제시하고 선택을 받는다.
2. 선택 결과를 `01_topic_decision.md`에 기록하고 producer에게 SendMessage로 전달한다.
3. **전략실장 자문 훅(선택, 1회):** 후보 간 채널 전략 방향(니치 확장 vs 핵심 유지, 시리즈화 여부)이 갈리고 사용자가 판단 근거를 원하면 chief가 `chief-strategist`를 **이름 없는** 서브에이전트(`model: "fable"`)로 1회 호출한다. 자문 요청서(배경 · 잠정 판단과 갈림점 · 판정 요청·답변 형식)만 주고 결과를 `02_strategist_advice.md`에 저장, 게이트 제시표에 첨부한다.
4. 사용자가 응답하지 않는 비대화 실행이면 producer 추천 1순위로 진행하고 보고에 "주제 자동 선택"을 적는다.

### Phase 3: 패키지 정합·수정 루프 — 실행 모드: 에이전트 팀, effort `high`
producer가 `youtube-supervision`의 정합 점검표로 `04_producer_package.md`를 작성한다. 핵심 점검:
- 제목 약속 ↔ 오프닝 15초가 약속을 이행하는가
- 썸네일 텍스트 ↔ 제목이 중복 없이 역할 분담하는가(썸네일은 제목에 없는 정보·감정)
- 주 키워드가 제목 앞부분·설명 첫 2줄·대본 초반 발화에 있는가
- 챕터(타임스탬프) ↔ 대본 구조 일치
- 과장·낚시 요소(내용이 이행하지 않는 약속) 없음

불일치는 해당 워커에게 재작업 지시(최대 **2라운드**). 2라운드 후 잔여는 "미해결"로 패키지에 남긴다. 완료되면 producer가 리더에게 `PACKAGE_READY`를 보내고, 리더는 워커 4명과 producer에게 종료를 요청한다.

### Phase 4: 검토 — 실행 모드: 서브 에이전트, effort `xhigh`
```
Agent(name: "reviewer", subagent_type: "youtube-reviewer", model: "fable",
      prompt: "실행 디렉토리 {path}. youtube-content-review 스킬로 04_producer_package.md와 03_* 세 파일을 판정,
               _workspace/05_reviewer_report.md 작성. 반환: PASS/FIX 개수, 차단급(정책·저작권) 항목, 사실 확인 실패 항목.")
```
- FIX가 있으면 리더가 해당 워커를 같은 name으로 재소환(리포트 경로 + "자기 몫만 수정")하고, 변경분만 reviewer가 1회 재판정한다. 끝나면 reviewer를 해산한다.
- 차단급(커뮤니티 가이드 위반 소지·저작권 미해결)은 해소 전 content.md의 "업로드 가능" 표기를 하지 않는다.
- **외부 교차검증(선택):** 대본의 사실 주장(수치·건강·금융·법률)이 핵심인 영상이면 chief 판단으로 `python ~/.claude/skills/chief/scripts/call-codex.py --file _workspace/03_script.md`에 사실 2차 확인을 요청한다(종료코드 2면 생략하고 보고에 명시). 판정이 갈리면 병기.

### Phase 5: 통합 (리더) — effort `xhigh`
`content.md` 작성:
```
# 콘텐츠 패키지: {영상 가제}
## 1. 개요 (채널·타겟·형식·목표 지표, 주제 선정 근거와 대안 주제)
## 2. 대본 (챕터 구조 + 본문, 화면·B-roll·자막 지시 열, 예상 러닝타임)
## 3. 쇼츠 파생 대본 (1~3개)
## 4. 제목 (추천 1 + 후보 표) · 설명란 · 태그 · 해시태그 · 고정 댓글
## 5. 썸네일 (3안: 텍스트·구도 스케치·컬러·생성 프롬프트, A/B 조합안)
## 6. 업로드 체크리스트 (업로드 시간 제안·챕터·카드/최종 화면·자막·저작권 확인·공개 설정)
## 7. 검토 결과 (정책·저작권·광고 적합성·사실 확인·정합 — PASS/FIX 표)
## 8. 미해결·가정·다음 단계 (시리즈 다음 편 후보)
## 부록: 트렌드 근거·출처
```
상충하는 내용(예: SEO 추천 제목과 producer 추천이 다름)은 삭제하지 않고 병기한다.

### Phase 5-1: 품질 검증 (선택) — 실행 모드: 서브 에이전트, effort `xhigh`
**조건:** 사용자가 요청했거나, 사실 주장이 민감한 영상(건강·금융·법률·시사)이거나, 브랜드 협찬·광고 영상이면 실행한다. 그 외에는 생략하고 보고에 "품질 검증 생략"을 적는다.
1. reviewer 해산 확인(Fable 동시 상주 ≤3).
2. `Agent(subagent_type: "chief-verifier-detail", model: "fable")` — `content.md` 경로와 판정 기준(형식·브리프 충족·명백한 오류)만 준다 → `06_gate_detail.md`.
3. 정밀 검증 통과분만 `Agent(subagent_type: "chief-verifier-final", model: "fable")` — 정밀 검증 통과 목록만 전달(판정 근거 미동봉) → `06_gate_final.md`.
4. 반려는 해당 워커가 수정 → 재통합 → 정밀 검증부터 재검증 **1회**. 재반려는 경고와 함께 8절에 노출 — **단, 등급 L/XL이면 진행·통과하지 않고 멈춰 사용자 결정**(`~/ju-harness-public/rules/task-grade-routing.md` 루프 정책).
5. 정밀·최종 검증이 안전 분류기 폴백으로 모델이 바뀌면 판정 파일에 실사용 모델을 적게 하고 리더가 가중치를 낮춰 재검토한다.

### Phase 5-2(선택): 렌더 레인 — HyperFrames, effort `high`
사용자가 영상 렌더·인트로·쇼츠 MP4 제작을 요청할 때만 켠다. 기획·대본만 요청이면 생략하고 보고에도 적지 않는다. 고정 버전·명령·시범 수치·재설치는 `references/render-lane.md`.
1. **장면표:** `content.md` 2절 대본의 화면·B-roll·자막 열과 5절 썸네일 컬러를 장면표(초·화면·자막·색)로 바꿔 `_workspace/07_render_brief.md` 에 둔다.
2. **작업 위치:** `/home/user/video-lab`(클라우드) 또는 맥의 별도 영상 폴더. 어떤 git 저장소에도 넣지 않는다.
3. **설치·실행 조건:** 텔레메트리 끔(`HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1`) · `events`·`feedback`·`usage`·`memory` 금지(render-lane 3절) · 스킬은 고정 커밋 복사 · 스킬은 `hyperframes`·`hyperframes-cli` 만(`media-use` 제외) · HeyGen 로그인·share·클라우드 렌더 금지 · CLI 버전 고정 · 폰트는 로컬 `@font-face`(generic 만 쓰면 Google Fonts 다운로드).
4. **검토:** 렌더 결과물(MP4·쓴 폰트·BGM·이미지 목록)을 youtube-reviewer 가 저작권 기준으로 1회 판정한다. 차단급이면 "업로드 가능" 표기 금지.

### Phase 6: 정리·보고 — effort `xhigh`
1. `_workspace/` 보존(삭제 금지).
2. 보고: `content.md` 경로 · **편성표**(팀원·model·effort·구역) · **동적 배정 이력**(재배정·재작업 횟수) · **검증 결과**(정합 루프 라운드, reviewer PASS/FIX·차단급, 품질 검증 실행 여부와 통과/반려/재검증, Fable 폴백 여부) · **자문·외부 교차검증 호출 건수** · 주제 선택 방식(사용자/자동) · 다음 단계.
3. 피드백 요청: "대본 톤·제목 방향·썸네일 컨셉 중 손볼 부분이 있나요? 팀 구성이나 배정 방식을 바꾸고 싶은 점이 있나요?" (없으면 넘어간다)

## 데이터 흐름

```
brief.md · channel.md
        ↓
   [producer] ── 00_tasks.md(소유) ── 배정/재배정 SendMessage ──┐
        │                                                        │
        ├─→ [trend] ─→ 02_trend_report.md ─→ TOPIC_GATE ─→ [리더↔사용자] ─→ 01_topic_decision.md
        │                                                        │
        ├─→ [script] ─→ 03_script.md ──훅/챕터──→ [thumbnail] · [seo]
        ├─→ [seo] ───→ 03_seo.md ────키워드/제목──→ [script] · [thumbnail]
        └─→ [thumbnail] ─→ 03_thumbnail.md
                     ↓ (정합 점검 ≤2라운드)
          04_producer_package.md ─→ PACKAGE_READY ─→ [리더]
                     ↓
          [reviewer fable] ─→ 05_reviewer_report.md ─(FIX)→ 워커 수정 → 재판정 1회
                     ↓
          [리더 통합] ─→ content.md ─(선택)→ [정밀 검증] ─→ [최종 검증] ─→ 06_gate_*.md
                     ↓ (선택 · 렌더 요청 때만)
          07_render_brief.md ─→ [HyperFrames 렌더] ─→ MP4 ─→ [reviewer 저작권 1회]
```

## 결정적 오라클 · 수렴 판정 (`~/ju-harness-public/rules/oracles.md`)

코드로 셀 수 있는 것은 모델에게 묻지 않는다. 검증자(도메인 검증자·정밀 검증)를 소환하기 **전에** 오케스트레이터가 오라클을 돌리고 결과 경로를 검증자 프롬프트에 넘긴다. 검증자는 오라클이 잡은 항목의 **반영 여부만** 본다.

- **이 팀의 오라클 — 한국어 산문 정찰 + 제목 글자 수·태그 형식 체크**: `/humanize-scan  (통합 직후, 게이트 전)`. 실패 시: —. "확인 불가"만 나오면 미실행으로 보고(통과 아님).
- **수렴 판정**: 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <실행 디렉터리> add <검증자> <판정> [발견 ID …]` 로 기록하고 `check` 로 본다. `STALL`(잔여가 줄지 않음)이면 더 돌지 않고 사용자 에스컬레이션, `OSCILLATION`(같은 ID 두 라운드 연속)이면 전략실장 자문 1회 또는 사용자 결정. 보고의 '검증' 줄에 `show` 표를 붙인다.
- **재검증 2층**: 반려 뒤 재검증 프롬프트에 ① 반려 항목 정밀(반영·재현) ② 변경 diff 전체의 가벼운 회귀(새 결함은 **새 ID**)를 함께 넣는다. 등급 L/XL 에서 상한 도달 시 출구는 `rules/task-grade-routing.md` 루프 정책.
- **결과 파일**: 오라클 결과(빌드·테스트·humanize 로그 포함)는 `D/_workspace/03_oracle_<이름>.md` 로 저장한다. L/XL 임무의 Stop 훅은 이 파일과 `loop_state.json` 이 없으면 종료를 막는다(`JU_GATE_REQUIRE_ORACLE`).

## 에러 핸들링

| 상황 | 전략 |
|------|------|
| 워커 1명 실패·무응답 | producer가 1회 재지시. 재실패 시 producer가 다른 워커에 축소 배정(예: 썸네일 텍스트만 script에게)하거나 리더에게 `BLOCKED` → 리더가 같은 name으로 재소환 |
| producer 실패 | 리더가 같은 name으로 1회 재소환(대장 파일로 상태 복구). 재실패 시 리더가 대장을 이어받아 감독자 역할 수행, 보고에 명시 |
| 워커 과반 실패 | 사용자에게 알리고 진행 여부 확인 |
| 트렌드 도구 없음·자료 부족 | 브리프·채널 정보·모델 지식으로 후보 도출, 수치에 '미검증' 태그 |
| 사용자 주제 미선택(비대화) | producer 추천 1순위로 진행, 보고에 "자동 선택" |
| 정합 2라운드 후 잔여 | 미해결로 패키지 8절에 노출 |
| reviewer 차단급(정책·저작권) | 해소 전 "업로드 가능" 표기 금지, 수정안 제시 후 사용자 판단 |
| 품질 검증 재반려 | 등급 L/XL이면 **멈추고 사용자 결정**(`~/ju-harness-public/rules/verification-verdicts.md` §4, 산출물 상단에 '품질 검증 미승인' 표기). S/M만 경고와 함께 통과, 사유를 8절에 노출 |
| 정밀·최종 검증 Fable 폴백 | 판정 파일에 실사용 모델 기록, 가중치 낮춰 재검토 |
| 워커 산출물 상충 | 삭제하지 않고 병기, producer가 추천안 표기 |
| 타임아웃 | 현재까지 산출물로 통합, 미완 항목 표시 |

## 테스트 시나리오

정상 흐름·에러 흐름·부분 재실행 시나리오 전문: `references/tests.md`. 스킬·라우팅을 고친 뒤 eval 을 돌리고, 새 시나리오는 references 에 추가한다.

