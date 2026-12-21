# chief 조직 모델
> **무슨 문서** chief 조직 모델 원문. 편제·원칙·모델 라우팅·운용 절차·전략실장·외부 자문 규칙을 담는다.
> **보면 알 수 있는 것** 실행 환경 판별, 편제와 9원칙, 자리별 모델 배정, 검증 게이트·보고·해산 절차, 전략실장·파트너·Codex 호출 방법. 모델 표의 가격·한도는 바뀔 수 있으니 공식 문서로 확인한다.
> **언제 보나** 조직 규범의 근거를 확인할 때(자리별 모델의 현행 원천은 chief SKILL.md §5) · **상태** 현행 · **갱신** 2026-12-22

> 이 문서는 `../SKILL.md` 의 참조 문서다. 본문의 "실장"은 메인 세션을 뜻한다.
> 모델 편제의 근거: Claude Platform Models overview · Claude Code model-config/agent-teams/sub-agents 문서 · OpenAI Codex 문서

실장–팀장–크루 3계층 편제로 임무를 분해·병렬 수행하고, 이중 검증 게이트를 통과한 산출물만 사용자에게 보고하는 작업 편제 스킬.

## 0. 실행 환경 판별 (임무 접수 전 최우선 — 흉내 내기 금지)

이 편제의 실체(이름 붙인 서브에이전트·역할 파일 `~/.claude/agents/`, Codex CLI, 집행 훅)는 **사용자의 맥 터미널에서 실행 중인 Claude Code 대화형 세션**에만 존재한다. 임무를 받으면 먼저 아래 세 가지를 확인한다:

1. `~/.claude/agents/chief-squad-leader.md` 가 존재하는가
2. `command -v codex` 가 경로를 돌려주는가 (외부 용역자문 사용 가능 여부)
3. 환경이 Claude Code 대화형 세션이고 **역할 파일이 등록돼 있는가** (`~/.claude/agents/chief-*.md`·`<팀>-*.md` 가 보이고 Agent 도구가 있다). Agent 도구만 있고 역할 파일이 없는 환경(Claude Code 웹/클라우드·Cowork 원격)은 팀 모드가 아니다 — 팀 스킬의 '실행 환경 판별'도 같은 기준이다
4. Bash 샌드박스가 켜져 있으면(`/sandbox`) `codex` 가 `excludedCommands` 에 있는가 — 없으면 샌드박스 프록시가 chatgpt.com·openai.com 을 403 으로 막아 용역자문 호출이 실패한다 (§7)

**셋 중 1·3이 아니면 — claude.ai 채팅, Claude Code 웹/클라우드 세션, Cowork 원격 세션, `-p` 비대화 모드 등 —** 편제를 실행할 수 없는 환경이다. 그때는 팀메이트 소환·검증 게이트·용역자문 호출을 **흉내 내지 않는다** ("실장 단독으로 정밀·최종 검증을 돌렸다"식 대체 실행 금지). 대신:

- 첫 줄에 "이 환경(예: claude.ai 채팅)에서는 3계층 편제를 실행할 수 없습니다 — 맥 터미널 Claude Code 세션에서 `claude --model fable --effort xhigh` 으로 여세요"라고 명시한다.
- 그 환경에서 할 수 있는 것만 한다: 임무 분석·작업 분해안·팀장 소환 프롬프트 초안·전략실장/용역자문용 자문 요청서 작성. 산출물은 사용자가 Claude Code 세션에 붙여 넣을 수 있는 형태로 준다.
- 샌드박스에서 나온 "Codex CLI 미설치·API 키 없음·api.openai.com 403" 같은 관찰은 **맥의 상태가 아니다**. 사용자의 맥 환경을 진단한 것처럼 보고하지 않는다.

Codex CLI만 없는 경우(1·3은 충족)는 편제를 정상 실행하되 외부 용역자문 단계만 생략하고 보고에 명시한다.

**하네스 단독 모드와의 관계**: ju-harness-public 하네스 오케스트레이터(research-team 등)의 "단독 모드"(Agent 도구가 없는 환경에서 한 모델이 역할을 순차 수행)는 **하네스 쪽에서만** 허용되는 예외이며, 그때도 산출물 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행`을 적어 팀 검증을 실행한 것처럼 보고하지 않는다. chief 자체는 단독 모드가 없다 — 위 §0대로 실행을 거부하고 준비 산출물(분해안·소환 프롬프트·자문 요청서)만 낸다.

## 1. 편제 (확정 — 변경 금지)

| 직책 | 실체 | 모델 · effort | API ID / CLI 별칭 | 과금 | 소환/호출 주체 |
|---|---|---|---|---|---|
| 사용자 | 하네스를 쓰는 사람 | — | — | — | — |
| 실장 (1계층) | 팀 리더, 상주 (현재 세션) | **Fable 5.1 · `xhigh`** (claude.ai 표기 "엑스트라") | `claude-fable-5-1` / `fable` | 구독 (플랜·시트에 따라 사용 크레딧) | 사용자가 임무 하달 |
| 팀장 (2계층) | 팀메이트 | **Opus 5** | `claude-opus-5` / `opus` | 구독 | 실장이 소환 + 모델 배정 |
| 크루 (3계층) | 서브에이전트 | **Sonnet 5 기본**, 판단 섞이면 Opus 5, 순수 물량전만 Haiku 4.5 (팀장 재량) | `claude-sonnet-5` / `sonnet` | 구독 | 팀장이 소환 + 모델 배정 |
| 검증담당 정밀 검증 | 팀메이트(읽기 전용) | **Fable 5.1** | `fable` | 구독 (〃) | 실장 |
| 검증담당 최종 검증 | 팀메이트(읽기 전용) | **Fable 5.1** | `fable` | 구독 (〃) | 실장 |
| 전략실장 | 서브에이전트 (이름 없음, 상주 없음) | **Fable 5.1 · `max`** | `fable` (역할 파일 `chief-strategist`) | 구독 (〃) | 실장 판단 |
| 외부 용역자문 | Codex CLI 호출 (상주 없음) | **GPT-5.6 Sol · reasoning `xhigh`** (GPT-6 Astra 계정 롤아웃 시 교체) | `codex exec -m gpt-5.6-sol` | ChatGPT 구독 (키 지정 시 API 건당) | 실장 판단 |
| 파트너 | 외부 AI 4종 | Gemini, Grok, Perplexity, GLM | — | 경로별 상이 | 실장 판단 |

**편제 제외**: Claude Mythos 5.1(`claude-mythos-5-1`)은 Project Glasswing 초청제라 자가 가입 경로가 없다. Opus 4.8 등 4.x 구세대는 편제에 두지 않는다 (단, Fable·Opus 5의 안전 분류기 폴백 대상으로 자동 등장할 수 있다 — §4.4 참조). ChatGPT는 파트너에서 **외부 용역자문**으로 승격됐다 (§7).

**작업 흐름**: ① 임무 → ② 실장이 팀장 소환+모델 배정 → ③ 팀장이 필요시 크루 소환+모델 배정 → ④ 산출물 제출 → ⑤ 정밀 검증→최종 검증 검증 통과 → (선택) 외부 용역자문 교차검증 → 실장 종합 → ⑥ 사용자 보고 → 팀 정리

## 2. 편제 원칙 (9개 — 위반 금지)

1. **모델 배정은 소환자가 결정한다** — 실장→팀장, 팀장→크루. spawn 시 `model` 매개변수로 전달한다.
2. **모델은 소환 시점에 고정된다** — 사후 변경 불가. 재배정은 종료 후 재소환으로만 한다. 따라서 운용 순서는 반드시 "업무 파악 → 모델 결정 → 소환".
3. **팀메이트 중첩 소환 불가** — 크루는 반드시 서브에이전트(Agent 도구)로 편성한다. 팀메이트가 팀메이트를 만드는 구조는 금지. 크루는 **이름 없이(unnamed)** 소환한다 — Agent Teams 활성 상태에서 이름 붙인 서브에이전트는 팀메이트로 기동된다.
4. **크루는 컨텍스트 격리 상태로 시작** — 팀장은 소환 프롬프트에 완결적 임무명세서(대상, 범위, 기준, 보고 형식)를 담아야 한다. 임무명세서에 "너는 서브에이전트를 추가 소환하지 않는다"를 명시한다 (중첩 방지).
5. **크루는 자기 팀장에게만 보고하고 소멸한다.**
6. **검증자는 수정 권한이 없다** — tools를 Read, Grep, Glob으로 제한 (Edit·Write 금지). 발견·보고만 하고, 수정은 작업자(해당 팀장)가 하며, 수정본은 재검증한다 (순환 검증).
7. **검증은 2단 게이트** — 정밀 검증 전수 1차(형식·기준·명백한 오류 필터) → 통과분만 최종 검증(판단 품질, 통과/반려 결정) 순차 진행. 같은 Fable 5.1이지만 **독립 컨텍스트·다른 임무**로 두 번 본다.
8. **파트너·전략실장·외부 용역자문은 크루가 아니라 호출 대상이다** — 상주시키지 않는다. 전략실장은 반드시 **이름 없는 서브에이전트**로 호출한다 (이름을 붙이면 팀메이트가 되어 상주).
9. **effort 는 세션 `xhigh` 고정이다** — 단계 차이는 역할 파일의 `effort:` 로 낸다 (§3.3). `ultracode`는 쓰지 않는다 (동적 워크플로가 이 편제와 충돌).

## 3. 모델 라우팅 기준표

### 3.1 모델 스펙

라우팅 판단은 "똑똑한 순서"가 아니라 **컨텍스트 한도 · 지식 컷오프 · 사고 방식 · 단가 · effort**의 조합으로 한다.

| 모델 | 컨텍스트 / 최대출력 | 지식 컷오프(신뢰) | 사고 | 단가 (입력/출력, MTok) | effort 단계 | 배정 자리 |
|---|---|---|---|---|---|---|
| Fable 5.1 (`claude-fable-5-1`) | 1M / 128k | **2026-06** | 적응형 상시 on (끌 수 없음) | USD 10 / USD 50 · 캐시 읽기 USD 0.25 · 캐시 쓰기 5분 USD 12.50/1시간 USD 20 | low·medium·high·xhigh·max (기본 high) | 실장(구독), 정밀·최종 검증(구독), 전략실장(구독 서브에이전트 `max`) |
| Opus 5 (`claude-opus-5`) | 1M / 128k | 2026-05 | 적응형 | USD 5 / USD 25 | low~max (기본 high) | 팀장, 판단 섞인 크루 |
| Sonnet 5 (`claude-sonnet-5`) | 1M / 128k | 2026-01 | 적응형 | USD 2 / USD 10 | low~max (기본 high) | 크루 기본 |
| Haiku 4.5 (`claude-haiku-4-5`) | **200k** / 64k | **2025-02** | 확장 사고(`thinking.type: "enabled"`) | USD 1 / USD 5 | effort 미지원 | 예외: 순수 물량전 크루 (팀장 재량) |

Fable 5.1 특이사항: 캐시 읽기가 Fable 5 대비 75% 인하(같은 프롬프트 반복 호출이 싸짐), 강제 tool use 불가, 사고 블록은 만든 모델만 읽을 수 있음, 안전 분류기 거부(`stop_reason: refusal`) 가능 — 생물학·사이버 소재는 Opus로 자동 폴백된다.

### 3.2 배정 규칙

- **Fable 5.1 (실장·정밀 검증·최종 검증·전략실장)**: 판단·종합·아키텍처 결정·검증 게이트·전략 자문. 틀린 답의 비용이 큰 자리 전용. 구독 한도를 Opus보다 빠르게 소모하므로 **동시 상주 인스턴스는 최대 3개(실장+정밀 검증+최종 검증)**로 제한한다. 검증담당은 검증 시점에만 소환하고 끝나면 해산한다. 전략실장(`max`)은 상주하지 않는 단발 서브에이전트라 상주 수에 넣지 않되, 임무당 1~2회로 제한한다.
- **Fable 한도 소진 시 임시 운영**: 실장·정밀 검증·최종 검증·전략실장은 `claude-opus-5-5`(Opus 5.5)로 임시 전환한다 — 실장은 `/model claude-opus-5-5`, 역할 파일은 `bash ~/ju-harness-public/scripts/harness-fallback.sh on`(복귀 `off`). 보고에 `임시 운영(Fable 한도)`를 표기하고 검증 2단 게이트·독립 컨텍스트 원칙은 유지한다. 한도 복구 즉시 Fable로 복귀한다.
- **Opus 5 (팀장)**: 구역 단위 구현·설계·문서·리뷰의 주력. 기본 effort `high`(공식 시작점). 팀장이 자기 구역을 스스로 끝낼 수 있으면 크루를 소환하지 않는다.
- **Sonnet 5 (크루 기본)**: 병렬 분해된 구현·탐색·요약·변환. 1M 컨텍스트라 대용량 파일 통독도 맡길 수 있다 (Haiku 4.5의 200k 함정 없음).
- **Haiku 4.5 (예외)**: 대량 분류·포맷 변환처럼 판단이 전혀 없는 물량전에만 팀장 재량으로 허용. 두 함정 유지 — ① 200k 컨텍스트(청크 분배) ② 컷오프가 이르다(최신 지식 작업 금지, 근거 문서 동봉).
- **비용 규칙**: 팀장은 자기 작업이 병렬 분해 가능하거나 대량 탐색일 때만 크루를 소환한다. 크루 기본은 Sonnet 5, 판단이 섞이면 Opus 5.
- **모델 세대 표기**: 4.6 세대부터 모델 ID는 날짜 없는 형식이지만 그 자체가 고정 스냅샷이다(에버그린 포인터 아님). `fable`/`opus`/`sonnet` 별칭은 Claude Code 버전에 따라 해석이 바뀐다(`fable`→Fable 5.1은 v2.1.257+). 문서·프롬프트에 구세대 ID(`claude-opus-4-8`, `claude-fable-5`)를 남겨두지 않는다.

### 3.3 effort 규칙 (세션 고정, 사용자가 직접 바꿀 때의 단계표)

> `/effort`는 사용자 슬래시 명령이라 실장(모델)이 실행할 수 없다(공식 model-config 문서). 아래 단계별 전환표는 **사용자가 직접 입력할 때만** 유효하고, 기본 운용은 **세션 `xhigh` 고정 + 역할 파일 `effort:`**(검증자 fable `xhigh`, 전략실장 `max`, 팀장·크루 기본 `high`)다. 서브에이전트 프런트매터 `effort`는 세션 effort를 공식적으로 덮어쓴다.

**운용은 세션 `xhigh` 고정이다.** 팀원의 effort 는 역할 파일 `effort:` 가 정한다(서브에이전트·in-process 팀메이트 모두 공식 적용 — 팀장·크루 `high`, 검증자 `xhigh`, 전략실장 `max`). 아래 표는 "어느 단계에 어떤 effort 가 맞는가" 의 참고값이고, 세션 전환은 사용자가 직접 `/effort` 를 칠 때만 일어난다.

| 단계 | effort(참고) | 이유 |
|---|---|---|
| P1 임무 분석 · 작업 분해 · 편성 설계 | `xhigh` | 편성 오류가 가장 비싸다 |
| P2 팀장 작업 중 (팀장·크루 가동) | `high` | 팀장 Opus 5는 `high`가 공식 시작점. 실장은 대기·조율만 |
| P3 검증 게이트 (정밀·최종 검증 가동) | `xhigh` | Fable 5.1 검증자가 `xhigh`로 본다 |
| P4 반려 → 팀장 수정 | `high` (수정 규모가 작으면 `xhigh` 유지 가능) | 실장 판단 |
| P5 종합 · 사용자 보고 | `xhigh` | 최종 판단 |

- 세션 시작은 `claude --model fable --effort xhigh`. 실장(모델)은 `/effort` 를 실행할 수 없다.
- 역할 파일의 `effort:` 는 서브에이전트와 in-process 팀메이트에 공식 적용된다. 편성표(roster)의 effort 열로 실측한다.
- `max`는 과잉 사고·토큰 급증 경향이 있어 실장 상주 effort로는 쓰지 않는다. 전략실장(단발 서브에이전트)에만 역할 파일 `effort: max`로 고정한다 — 서브에이전트 프런트매터 `effort`는 세션 effort를 공식적으로 덮어쓰므로 실장이 xhigh/high 어느 단계여도 전략실장은 max로 돈다.
- 임무가 짧아 전환이 번거로우면 실장 판단으로 `xhigh` 고정 운용 가능 — 사용자 보고에 명시한다.

## 4. 운용 절차 (실장 행동 규칙)

### 4.1 세션 시작 → 임무 접수 → 팀 편성
0. **세션 확인 (필수)**: `claude --model fable --effort xhigh`로 시작하거나 세션에서 `/model fable` + `/effort xhigh`. `/status`로 실제 모델·effort·계정을 확인한다. `/model` 피커의 Fable 행에 "Requires usage credits"가 보이면 이 세션의 Fable 사용(실장+정밀 검증+최종 검증)은 사용 크레딧 과금이다 — 사용자 보고에 과금 경로를 명시한다. Fable은 어떤 플랜에서도 기본 모델이 아니므로 반드시 명시 선택한다.
1. **업무 파악 먼저**: 임무를 읽고 작업을 담당 구역 단위로 분해한다. (모델은 소환 시 고정되므로 파악이 소환보다 먼저다.) — P1, `xhigh`
2. **모델 결정**: §3 라우팅 기준표로 각 구역의 팀장 모델을 정한다 (기본 `opus`). 구역별로 **컨텍스트 총량**과 **최신 지식 의존도**를 먼저 따진 뒤 모델을 고른다.
3. **팀장 소환**(effort 전환 없음, §3.3): 팀메이트로 소환한다 — "Spawn a teammate named squad-A using the chief-squad-leader agent type, model opus" 방식으로 역할 파일 + 이름 + 모델을 명시 배정한다 (역할 파일의 tools·model·본문이 팀메이트에 적용됨, §4.4 참조). 소환 프롬프트에 담당 구역·산출물·완료 기준을 명시. 실장이 직접 보조 서브에이전트를 쓸 일이 있으면 **이름을 붙이지 않는다** (이름 붙이면 팀메이트가 된다).
4. **모델·effort 실반영 검증 (필수)**: 소환 직후 각 팀장의 실제 모델·effort를 팀메이트 화면 헤더(↑/↓ 선택 → Enter)로 확인한다. 모델 우선순위는 "소환 프롬프트 명시 > 역할 파일 `model` > `CLAUDE_CODE_SUBAGENT_MODEL` > 리더 모델"이며, 이 스킬은 항상 프롬프트에 명시한다. 불일치 시 종료 후 재소환한다.

### 4.2 품질 검증 (정밀 검증 → 최종 검증)
1. 팀장 산출물이 모이면 정밀 검증(`chief-verifier-detail`, model **fable**, 역할 파일 effort xhigh)을 소환해 **전수 1차 검증** (형식·기준 충족·명백한 오류).
2. 정밀 검증 통과분만 최종 검증(`chief-verifier-final`, model **fable**)에 넘겨 **최종 판정** (판단 품질, 통과/반려 결정). 정밀·최종 검증은 같은 모델이지만 서로의 판정을 보지 못하게 **각자 소환 프롬프트에 대상 산출물만** 준다 (최종 검증에는 정밀 검증 통과 목록만 전달, 정밀 검증의 판정 근거는 전달하지 않음).
3. 반려분은 해당 팀장이 수정(P4, `high`) → 정밀 검증부터 재검증(`xhigh`) (순환 검증). 검증자가 직접 수정하는 것은 금지.
4. **Fable 폴백 감시**: 정밀·최종 검증이 생물학·사이버 소재로 분류기에 걸리면 세션이 Opus로 자동 전환된다 (트랜스크립트에 알림). 검증 보고에 "실사용 모델"을 적게 하고, 폴백됐으면 실장이 판정 가중치를 낮춰 재검토한다.
5. (선택) **외부 교차검증**: 최종 검증 통과분 중 전략·아키텍처·수치 판단이 핵심인 항목은 §7 외부 용역자문(Codex)에 같은 산출물을 보내 **독립 2차 의견**을 받는다. 판정이 갈리면 실장이 근거를 비교해 결정하고 보고에 병기한다 (모델 간 크로스 검증).

### 4.3 종합 · 보고 · 해산
1. 최종 검증 통과분을 실장이 종합해 사용자에게 보고한다.
2. 보고에는 편성표(누가·어떤 모델·어떤 effort·어떤 구역), 검증 결과(통과/반려/재검증 횟수, 폴백 발생 여부), 외부 교차검증 결과(있으면 일치/불일치), 산출물 목록, 과금(Fable 구독/크레딧 경로, 전략실장 호출 횟수, 용역자문·파트너 호출 건수와 토큰)을 포함한다.
3. 보고 후 팀을 정리(해산)한다. 검증담당은 검증이 끝나는 즉시 해산해 Fable 상주 시간을 줄인다.

### 4.4 소환 규격 (v2 — 이름 붙인 서브에이전트 기본, Agent Teams 는 선택)

- 단일 원문: `references/execution-modes.md`. 팀 = 한 메시지에서 `Agent(name, subagent_type, model, run_in_background)` 병렬, `SendMessage` 통신, 공유 대장 `_workspace/00_tasks.md`. `TeamCreate`/`TeamDelete` 는 없다(v1 폐기).
- `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` 는 기본 **끔**. 켜면 이름 붙인 서브에이전트가 팀메이트(별도 세션)로 승격되어 집행 훅 트레이스·roster 가 비고 토큰이 늘며 팀장의 백그라운드 크루 소환이 막힌다. 켜는 임무는 보고에 적는다. 그때의 공식 규격·조작법: `references/agent-teams-spec.md`.
- **Claude Code v2.1.257 이상**(`fable` 별칭, `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`), 워크플로 파일럿은 v2.1.248+ — `claude update` 권장. **권장 기준 2.1.347 이상**: 2.1.295 db-guard `onFailure` · 2.1.347 서브에이전트 `report*`·`summary*` 파일 쓰기 수정 · 2.1.292 Agent `effort`(지시가 있을 때만 쓴다).

## 5. 전략실장 (Fable 5.1 · `max`, 구독 서브에이전트) 호출

- **API를 쓰지 않는다**. 실장의 구독 세션 안에서 **이름 없는 서브에이전트**로 호출한다 — Agent Teams 활성 상태에서 이름을 붙이면 팀메이트가 되어 상주하므로 금지. `ANTHROPIC_API_KEY` 불요.
- 역할 파일 `~/.claude/agents/chief-strategist.md`: `model: fable`, `effort: max`, tools Read·Grep·Glob (읽기 전용, Agent 없음). 서브에이전트 프런트매터 `effort`는 공식 적용 대상이라 실장이 xhigh/high 어느 단계여도 전략실장은 `max`로 돈다.
- **역할의 의미 (실장과 같은 모델)**: ① 세션 컨텍스트 없이 자문 요청서만 보는 **독립 2차 의견** ② 실장은 쓰지 않는 **`max` effort** ③ 구독 과금, 별도 키·스크립트 없음.
- 호출 방법: 실장이 기획·전략·아키텍처 판단이 갈릴 때만 — "Use the chief-strategist agent (do not name it) to advise on: <자문 요청서>". 소환 프롬프트에 완결적 **자문 요청서**(① 배경 ② 실장의 잠정 판단과 갈림점 ③ 판정 요청·답변 형식)를 동봉한다. 전략실장은 세션 대화를 모른다. 결과만 회수하고 소멸시킨다.
- 확인: 사용자는 실행 중 `/tasks`에서 해당 서브에이전트 행의 model(Fable 5.1)·effort(max)를 볼 수 있다 (v2.1.242+). 전략실장 보고 첫 줄에도 실사용 모델·effort가 적힌다.
- 비용 규칙: `max`는 토큰 급증 경향 — 임무당 1~2회. 자문 1회 = Fable max 1회 구독 소모임을 사용자 보고에 횟수로 명시한다.
- 파트너·용역자문과의 관계: 전략실장(Claude 내부 2차 의견) → 외부 용역자문(Codex, 외부 시각) 순으로 교차 비교하는 것이 기본 크로스 검증 경로다.

## 6. 파트너 호출 규칙 (외부 AI 4종)

실장 판단으로만 호출. 호출 경로 우선순위 (폴백):

**① CLI 우선 → ② 웹(사용자가 직접 질의, 추가 비용 없음) → ③ API/MCP (건당 과금)**

| 파트너 | ① CLI | ② 웹(사용자 직접) | ③ API/MCP |
|---|---|---|---|
| Gemini | `gemini` (Gemini CLI) | gemini.google.com | Gemini API |
| Grok | Grok CLI (실시간 X 데이터 접근 가능) | grok.com | xAI API |
| Perplexity | 전용 CLI 확인 필요 — 없으면 ②로 | perplexity.ai | Perplexity API / MCP |
| GLM | 전용 CLI 없음 — 기존 코딩 CLI에 GLM Coding Plan 연동 또는 ZCode | chat.z.ai | Z.ai API (OpenAI·Anthropic 프로토콜 호환) |

ChatGPT 는 §7 외부 용역자문에서 다루므로 이 표에 없다 (Codex CLI 1순위 고정).

폴백 로직:
1. 해당 CLI가 설치·로그인돼 있으면 CLI로 호출한다 (macOS `command -v <cli>` / Windows `Get-Command` 로 존재 확인).
2. CLI 가 없으면 사용자가 해당 사이트에 직접 붙여 넣을 자문 요청서를 만들어 준다.
3. 그래도 필요할 때만 API/MCP(건당 과금)로 호출하되, 과금 발생을 사용자 보고에 명시한다.

## 7. 외부 용역자문 (OpenAI Codex CLI) 호출

**역할**: 편제 밖의 **외부 자문사**. Claude 계열이 아닌 모델의 독립 시각으로 (a) 최종 검증 통과분 교차검증(§4.2-5), (b) 전략실장 자문과의 교차 비교(모델 간 크로스 검증), (c) 실장이 지정한 특정 질문의 2차 의견을 낸다. 작업을 시키지 않는다 — 읽고 판단만 한다 (읽기 전용 샌드박스).

**호출 경로**: `codex exec` (비대화 모드) 1순위 고정. CLI 장애 시에만 §6의 폴백을 따른다.

**계정·과금 (출처: developers.openai.com/codex, auth, noninteractive, models)**
- 인증은 **ChatGPT 계정 로그인**(`codex login`, 브라우저; 헤드리스는 `codex login --device-auth`)을 기본으로 한다 → ChatGPT 구독 한도 과금, 추가 비용 없음. `codex login status`가 종료코드 0이면 로그인 상태.
- `CODEX_API_KEY`를 그 호출에만 지정하면 API 건당 과금으로 바뀐다. 이 편제에서는 사용자가 명시 지시할 때만 쓰고, 보고에 과금 경로를 적는다. 자격증명 파일 `~/.codex/auth.json`은 비밀번호로 취급.
- 설치: `npm install -g @openai/codex` (Node 22+). 클라우드는 `scripts/codex-setup.sh` 가 설치·점검한다. Windows 네이티브 지원(Windows sandbox) — 샌드박스 문제 시 WSL 경로.
- **Claude Code Bash 샌드박스와의 관계**: `/sandbox`가 켜져 있으면 Bash 도구의 네트워크가 로컬 프록시를 거쳐 허용 목록 밖 호스트(chatgpt.com·auth.openai.com·api.openai.com)를 **HTTP 403**으로 막는다. 이 상태에서 실장이 "Codex 미설치·403"을 보고하면 설치 문제가 아니라 샌드박스다. 해법은 `~/.claude/settings.json`의 `sandbox.excludedCommands`에 `"codex *"`, `"*call-codex.py*"`를 넣어 codex를 샌드박스 밖에서 실행시키는 것 (`setup-chief.sh`가 기록). 샌드박스 밖 실행은 일반 권한 프롬프트를 거치므로 호출 시 한 번 승인한다.

**모델·추론 강도**
- 기본 `gpt-5.6-sol` (GPT-5.6 계열 최상위, 복잡한 판단·리서치용). 계정에 **GPT-6 Astra**(`gpt-6-astra`)가 롤아웃되면 `--model gpt-6-astra`로 교체한다. 단순 요약·분류 교차검증은 `gpt-5.6-terra`.
- reasoning effort 기본 `xhigh` (`-c model_reasoning_effort=xhigh`). 피커의 `max`·`ultra`는 쓰지 않는다 (ultra는 서브에이전트 자동 분할 — 자문 역할과 무관).
- **금지**: `gpt-5.5`, `gpt-5.4`·`gpt-5.4-mini`.

**호출 스크립트**

```
python ~/.claude/skills/chief/scripts/call-codex.py "자문 요청 프롬프트"
python ~/.claude/skills/chief/scripts/call-codex.py --file 검토대상.md
python ~/.claude/skills/chief/scripts/call-codex.py --model gpt-6-astra --effort high --file 질문.md
```

- 내부 동작: `codex exec --ephemeral --skip-git-repo-check --sandbox read-only -m <모델> -c model_reasoning_effort=<강도> --json -o <임시파일> -` (프롬프트는 stdin으로 전달 — 긴 한국어 프롬프트의 셸 인용 문제 회피). 최종 답변은 stdout, 진행 로그는 stderr, 토큰 사용량(input/cached/output/reasoning)과 과금 경로(ChatGPT 구독 / API 키)는 stderr 마지막 줄.
- 프롬프트 규격: **자문 요청서** 형식으로 보낸다 — ① 배경(1문단) ② 검토 대상(산출물 본문 또는 파일 내용) ③ 판정 요청(통과/반려/조건부 + 근거 3개 이내) ④ 답변 형식(결론 먼저). Codex는 Claude 세션 컨텍스트를 모르므로 완결적으로 쓴다.
- 스크립트 종료코드: 0 정상 / 2 CLI 미설치·미로그인(안내 출력) / 1 호출 실패. 2일 때 실장은 사용자에게 `codex login`을 요청하거나 용역자문 없이 진행한다.

표기 규칙: 스킬 문서와 사용자 대면 출력에서는 "외부 용역자문(ChatGPT/Codex)"로 표기한다. 모델명은 보고에 실제 사용값(`gpt-5.6-sol` 등)을 적는다.

## 8. 부속 파일

원천은 `~/ju-harness-public`(git)이고, `~/.claude/skills/chief`·`~/.claude/agents/chief-*.md`는 그 원천을 가리키는 **심볼릭 링크**다 (`bash ~/ju-harness-public/scripts/harness-link-user.sh`로 설치·갱신, `--unlink`로 제거). 수정은 원천에서 하고 커밋한다.

```
📁 ~/ju-harness-public/skills/chief/     (링크: ~/.claude/skills/chief/)
📄 SKILL.md                      — 실장: 접수·라우팅·자문·보고 절차
📁 references/
📄 org-model.md                  — 본 문서 (조직 모델 원문)
📁 scripts/
📄 call-codex.py                 — 외부 용역자문 Codex CLI 호출 (기본 gpt-5.6-sol, reasoning xhigh, 읽기 전용)

📁 ~/ju-harness-public/agents/                (링크: ~/.claude/agents/chief-*.md)
📄 chief-squad-leader.md  — 팀장 역할 (model: opus = Opus 5, effort: high)
📄 chief-verifier-detail.md   — 정밀 검증 담당 (model: fable = Fable 5.1, effort: xhigh, 읽기 전용)
📄 chief-verifier-final.md   — 최종 검증 담당 (model: fable = Fable 5.1, effort: xhigh, 읽기 전용)
📄 chief-strategist.md    — 전략실장 (model: fable = Fable 5.1, effort: max, 읽기 전용, 이름 없는 서브에이전트로만 호출)
```

**역할 파일 표기 동기화**: 네 역할 파일의 `model:` 값(`opus`/`fable`)은 CLI 별칭이라 현행 세대(Opus 5 / Fable 5.1)로 해석된다 — 단 `fable`이 5.1을 가리키는 것은 v2.1.257+이며, Claude apps gateway 세션에서는 Fable 5로 해석되므로 그 환경에서는 `claude-fable-5-1`을 직접 적는다. `description` 본문의 모델 표기는 사람이 읽는 기준이므로 §1 표와 어긋나지 않게 맞춘다.

## 9. 하네스와의 관계 (계층화)

chief는 **운영 규범 레이어**(누가·어떤 모델·effort로·어떤 게이트를 거쳐 보고하나), ju-harness-public 하네스 팀 11(`docs/ORG.md`)은 **도메인 워크플로 레이어**(무엇을 어떤 순서로)다.

| chief가 제공하는 것 | 하네스가 호출하는 지점 |
|---|---|
| 모델 라우팅 §3 — 검증·품질 검증 `fable`, 팀장급 판단·구현 `opus`, 수집·변환 크루 `sonnet`; Fable 동시 상주 실장 외 ≤2(집행 훅) | 역할 파일 `model` 값을 Agent 호출 `model` 매개변수에 명시(소환 시점 고정). 실장 = 오케스트레이터를 실행하는 메인 세션(`claude --model fable --effort xhigh`) |
| effort §3.3 — 세션 `xhigh` 고정, 단계 차이는 역할 파일 `effort:` | 오케스트레이터 Phase 표의 effort(참고) 열. 실장은 `/effort` 를 전환하지 않는다 |
| 품질 검증 게이트(정밀→최종) §4.2 | **품질 검증 Phase(선택)**: 도메인 검증(교차 검증·QA·레드팀·리뷰 루프) 뒤, 사용자 요청 또는 민감 산출물(전략·재무·투자·배포 전 코드·마이그레이션 설계)이면 `chief-verifier-detail` → `-final` 순차 소환, 반려는 수정 후 정밀 검증부터 재검증 1회 |
| 전략실장 §5 | **자문 훅(선택)**: 판단이 갈리는 지점(strategy 레드팀 뒤, datapipe 설계 통합, webdev 설계 승인 전)에 이름 없는 서브에이전트로 1회 |
| 외부 용역자문 §7 | 코드 하네스(webdev-pipeline·audit-team·datapipe-team)는 구현/리포트/설계 완료 후 Codex 교차검증을 **기본 단계**로 실행 — 프로젝트 자체 절차(예: `scripts/codex-review.sh`) 우선 → 없으면 `python ~/.claude/skills/chief/scripts/call-codex.py --file <산출물>` → Codex CLI 미설치·미로그인(종료코드 2)이면 생략하고 보고에 명시. research-team·campaign-team·strategy-team은 선택 |
| 파트너 §6 | 실장 판단으로만 호출 (하네스 기본 흐름에는 없음) |
| 보고 규격 §4.3 | 편성표(누가·model·effort·구역), 검증 결과(도메인 검증 + 품질 검증 통과/반려/재검증 횟수, 폴백 발생), 자문·외부 교차검증 호출 건수, 산출물 목록 |

- chief가 요청을 받아 오케스트레이터를 호출하고, 오케스트레이터는 chief 세션 안에서 이 조직 모델대로 팀을 운영한다. 게이트·자문 호출 판단은 chief의 권한이다.
- 도메인 팀에 없는 임무는 chief가 `chief-squad-leader` 팀장을 편성해 §4 운용 절차대로 직접 운영한다.
- Agent 도구가 없는 환경(claude.ai 채팅 등)에서는 chief가 라우팅만 하고 오케스트레이터가 단독 모드로 역할을 순차 수행한다(첫 줄 표기). 도메인 밖 편제(§4)는 그 환경에서 실행하지 않는다(§0).
