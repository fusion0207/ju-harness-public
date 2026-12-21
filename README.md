# ju-harness-public
> **무슨 문서** ju-harness-public을 처음 보는 사람을 위한 소개서. 조직 구조와 일의 흐름, 루프·토큰 최적화, 훅·검증, 설치·운영 명령을 한 문서에 담았다.
> **보면 알 수 있는 것** 하네스가 왜 이렇게 생겼는지, 요청이 실장→팀장→크루→게이트로 어떻게 흐르는지, 어떤 명령으로 설치·점검하는지.
> **언제 보나** 하네스를 처음 소개하거나 전체 그림을 다시 잡을 때 · **상태** 현행 · **갱신** 2026-12-22

Claude Code 위에서 돌아가는 **에이전트 조직**이다. 요청은 **실장**(메인 세션) 한 명이 먼저 받는다. 실장은 일의 크기와 위험을 보고 등급(S·M·L·XL)을 매긴 뒤 **팀장 11명** 중 알맞은 사람에게 맡기고, 팀장은 일의 난이도에 맞춰 **크루**를 편성해 처리한다. 규칙은 문서로만 두지 않고 **집행 훅**이 강제한다. 위험한 산출물은 다른 회사 모델(Codex)의 교차검증과 최종 게이트를 거친 뒤에야 보고된다.

> 하네스는 모든 프로젝트의 베이스다. `~/.claude` 에 링크되어 어느 폴더에서 Claude Code 를 열어도 같은 조직·규칙·훅이 뜬다. 세부 규범은 [`CLAUDE.md`](CLAUDE.md), 조직표는 [`docs/ORG.md`](docs/ORG.md)(자동 생성)에 있다.

**규모:** 팀 11 · 역할 파일 75 · 스킬 70 · 훅 14 · 스크립트 35 · 스모크 테스트 327건 · 라우팅 평가 28건

## 목차

1. [한눈에 보기](#1-한눈에-보기)
2. [왜 이런 구조인가](#2-왜-이런-구조인가)
3. [조직 트리와 팀](#3-조직-트리와-팀)
4. [호칭과 그 이유](#4-호칭과-그-이유)
5. [일이 흐르는 방식](#5-일이-흐르는-방식)
6. [루프 엔지니어링](#6-루프-엔지니어링)
7. [토큰 최적화](#7-토큰-최적화)
8. [업무 분장·관리 효과](#8-업무-분장관리-효과)
9. [하네스 규칙과 프로젝트 규칙](#9-하네스-규칙과-프로젝트-규칙)
10. [집행 훅과 위험도별 검증](#10-집행-훅과-위험도별-검증)
11. [설치와 운영 명령](#11-설치와-운영-명령)
12. [디렉터리와 라이선스](#12-디렉터리와-라이선스)

---

## 1. 한눈에 보기

```
                         사용자
                              │  요청
                              ▼
 ┌──────────────────────── 실장 (메인 세션, Fable) ────────────────────────┐
 │  접수 → 등급(S/M/L/XL) → 비용 관문 → 팀장 브리프 → 최종 점검·머지 → 보고          │
 └───┬──────────────┬──────────────────┬───────────────────────┬────────────────┘
     │ 자문          │ 교차검증           │ 일 맡김                 │ 최종 게이트
     ▼              ▼                  ▼                       ▼
  찰리           샘                 팀장 11명 (opus)          리처드 V① → 그레이스 V②
  전략실장       외주실장           편성 판단 · 크루 소환      (fable · 읽기 전용)
  (fable)        (Codex)            · 통합 · 오라클 · 도메인 검증
                                       │
                                       ▼
                                    크루 (자리마다 모델이 다름)
                                    실제 작업 — 더 아래로 소환하지 않음

  ───────────── 모든 단계 아래에 깔린 장치 ─────────────
  집행 훅 14개  : 소환 예산 · 게이트 강제 · 시간 예산 · DB 보호 · 한국어 고정 · 진행 표시
  결정적 오라클 : URL 실재 · 숫자 정합 · SQL 검사 · 대비비 · 링크 · 요건 반영
  학습 루프     : 트레이스 → 지표 → 주간 점검 → 개선 후보 → 승인 뒤 반영
```

한 문장으로 줄이면 이렇다. **창구는 하나(실장), 일은 팀장이 쪼개고, 모델은 자리마다 다르게, 검증 강도는 위험도로 정하고, 규칙은 훅이 지키게 한다.**

---

## 2. 왜 이런 구조인가

| # | 원칙 | 무엇을 막으려는가 | 어떻게 구현했나 |
|---|---|---|---|
| 1 | **실장 단일 창구** | 요청마다 다른 팀이 제멋대로 움직이는 것, 검증 없이 끝나는 것 | 모든 요청은 실장이 먼저 받는다. M 이상은 실장이 직접 쓰지 않고 팀장에게 맡긴다(팀장 소환 없이 끝내면 훅이 1회 막는다) |
| 2 | **모델은 팀이 아니라 자리로 차등** | 비싼 모델을 수집 같은 단순 작업에 쓰는 낭비, 위험한 판정을 싼 모델에 맡기는 위험 | 판단·설계 opus · 수집·채우기 sonnet · 대량 반복 haiku · 되돌리기 어려운 판정 fable. 소환할 때 모델을 명시해 고정한다 |
| 3 | **위험도로 검증 강도를 정한다** | 문구 수정과 정산 로직을 같은 강도로 검증해 검증이 일의 절반을 먹는 것 | 코드 변경은 `risk-tier.py` 가 T0·T1·T2·T2c 로 판정하고, 그 등급이 Codex 회차와 게이트를 정한다 |
| 4 | **규칙은 훅으로 집행** | "지키기로 했다"가 실제로 지켜졌는지 아무도 모르는 것 | 소환 예산·게이트·시간·DB 명령을 훅이 막고, 누가 어떤 모델로 불렸는지는 트레이스 파일이 말한다 |
| 5 | **정본 1곳** | 같은 규칙이 여러 문서에 복제되어 한쪽만 고쳐지는 것 | 운영 방식은 이 저장소가 원천이고, 프로젝트 문서는 한 줄로 가리키기만 한다. `harness-drift.py` 가 복제·옛 문장을 감시한다 |
| 6 | **한국어 고정** | 영문 로그를 읽은 뒤 답변·커밋이 영어로 바뀌는 것 | `korean-lock` 훅이 매 턴 한 줄로 다시 알리고, `korean-guard` 훅이 영어 문장이 섞인 답변의 종료를 막는다 |
| 7 | **실측으로 개선** | 느낌으로 규칙을 늘리는 것 | 훅 트레이스 → `harness-metrics.py` 지표 → 주간 점검의 개선 후보 → 사용자 승인 뒤 반영. 새 차단 장치는 경고만 하는 모드로 먼저 돌린다 |

---

## 3. 조직 트리와 팀

### 3-1. 지휘 계층

```
실장 (실장, 메인 세션 · Fable)        니즈 파악 · 등급 S/M/L/XL · 팀장 브리프 · 최종 점검·머지 · 보고
 ├─ 찰리  전략실장 (chief-strategist, fable)       판단이 갈릴 때 자문 1~2회
 ├─ 샘    외주실장 (Codex CLI, GPT 계열)           다른 모델 교차검증
 ├─ 리처드 V① (chief-verifier-v1) → 그레이스 V② (chief-verifier-v2)   최종 게이트 · 읽기 전용
 ├─ (팀 밖 임무) chief-squad-leader (opus)          도메인에 맞는 팀이 없을 때 임시 편성
 └─ 팀장 11명 (<팀>-lead, opus)                     편성 판단 · 크루 소환·통합 · 오라클 · 도메인 검증
      └─ 크루 (자리 단위 모델)                       실제 작업 — 더 아래로 소환하지 않음
      └─ (데이터팀만) 하위 리드(구축·품질) → 크루
```

옆 자리(찰리·샘·리처드·그레이스)는 **실장만 부른다.** 팀장이 자기 결과를 스스로 최종 판정하지 않게 하려는 장치다.

### 3-2. 팀 표

| 팀 | 팀장 | 스킬 | 하는 일 | 크루·검증 |
|---|---|---|---|---|
| 리서치 | 가트너 | `research-team` | 다각도 조사·교차검증 보고서, 기술 서술(릴리스 노트·공지·기술 소개) | 웹·학술·커뮤니티·작성·테크라이터 / research-verifier |
| 웹개발 | 에반 | `webdev-pipeline` | 설계→백·프론트→QA(브라우저 E2E)→릴리스 | designer·backend·frontend·releaser / webdev-qa |
| 감사 | 밥 | `audit-team` | 보안·구조·성능·스타일·DB 실측 코드 감사 | 5관점 / audit-synthesizer |
| 데이터 | 랄프 | `datapipe-team` | 스키마·ETL·검증 규칙·모니터링 설계 | 구축·품질 하위 리드 → 실무자 |
| 캠페인 | 데이비드 | `campaign-team` | 시장 조사·카피·비주얼·A/B | 4레인 / campaign-reviewer |
| 전략 | 마이클 | `strategy-team` | 사업·재무 계획·IR·레드팀 | 분석·기획·재무·IR / strategy-reviewer |
| 디자인 | 조니 | `design-team` | 방향·UX·웹/앱 UI·출력물·패키지·프로모션 | 8레인 / design-critic |
| 유튜브 | 지미 | `youtube-team` | 트렌드·대본·SEO·썸네일 기획 | 5레인 / youtube-reviewer |
| 원가 | 월튼 | `cost-team` | 원가·마진·정산 대조·누수 감시 | 분석·누수·대조 / cost-verifier |
| 운영 | 토니 | `ops-team` | 고객·거래처 문의, FAQ, 매뉴얼 점검 | 대응·FAQ·문서 / ops-kb-synthesizer |
| 서가 | 듀이 | `lib-team` | 정부과제·제안서·계약·약관·인허가 등 제출·법무 문서(설계도 14칸 서가) | 분석·작성·검토 |

여러 영역이 섞인 일은 합동 검토 합의안대로 **주관 팀 1곳**이 책임지고 협업 팀은 병렬 레인으로 돌린다(5절 ①-1). 앞 산출물이 뒤 입력일 때만 **체인**으로 잇고, 앞 팀 산출물 경로를 다음 팀 브리프에 넣는다. 예: 리서치 → 전략, 디자인 → 웹개발, 원가 누수 발견 → 웹개발 수정, 웹개발 릴리스 → 리서치(릴리스 노트) → 운영(매뉴얼·FAQ 갱신). 전체 사례와, 화면 기능 한 건이 접수·인터뷰 → 스펙 → 최소 구현 → QA → 문구 윤문 → (선택) 영상 렌더로 이어지는 단계별 원천 표는 [`skills/chief/references/chains.md`](skills/chief/references/chains.md).

---

## 4. 호칭과 그 이유

시스템 이름(스킬·역할 파일·훅·트레이스)은 영어 그대로 두고, 사람이 부르고 읽기 쉽게 **호칭**을 얹었다. 호칭은 자리의 성격을 한 번에 떠올리게 하려고 그 분야를 대표하는 인물·기업에서 따왔다. 원문 표는 [`docs/NAMES.md`](docs/NAMES.md).

| 자리 | 호칭 | 모티프 | 이 자리와 이어지는 지점 |
|---|---|---|---|
| 실장 | **사용자가 정한다** | — | 사용자를 대신해 요청을 받고 팀을 움직이는 단일 창구. 정하지 않으면 '실장'으로 부른다(11-0절) |
| 전략실장 | **찰리** | 찰리 멍거 | 반대편에서 짚는 조언자. 실장의 잠정 판단에 반론을 거는 자문 자리 |
| 외주실장 | **샘** | 샘 올트먼 | OpenAI. 다른 회사 모델(Codex)로 교차검증하는 자리 |
| 리서치팀 | **가트너** | 조사·리서치 기업 가트너 | 여러 출처를 모아 교차검증한 보고서를 만든다 |
| 웹개발팀 | **에반** | 에반 유(Vue·Vite) | 웹 프레임워크와 빌드 도구를 만든 개발자. 설계부터 릴리스까지 |
| 감사팀 | **밥** | 로버트 C. 마틴("엉클 밥") | 클린 코드. 구조·스타일·보안 감사 |
| 데이터팀 | **랄프** | 랄프 킴볼 | 데이터 웨어하우스 설계. 스키마·ETL 설계 |
| 캠페인팀 | **데이비드** | 데이비드 오길비 | 광고. 카피·비주얼·A/B |
| 전략팀 | **마이클** | 마이클 포터 | 경쟁전략. 사업·재무 계획 |
| 디자인팀 | **조니** | 조너선 아이브 | 제품 디자인. UX·UI·패키지 |
| 유튜브팀 | **지미** | 지미 도널드슨(MrBeast) | 유튜브. 트렌드·대본·썸네일 |
| 원가팀 | **월튼** | 샘 월튼 | 원가 집착. 원가·마진·누수 감시 |
| 운영팀 | **토니** | 토니 셰이 | 고객 응대. 문의·FAQ·매뉴얼 |
| 서가팀 | **듀이** | 멜빌 듀이 | 도서 분류법. 서가에서 맞는 문서 설계도를 꺼낸다 |
| V① 1차 검증 | **리처드** | 리처드 파인만 | 원리부터 검증. 발견을 직접 재현하고 근거를 확인 |
| V② 최종 게이트 | **그레이스** | 그레이스 호퍼 | 버그를 처음 기록한 사람. "지금 내보내도 되나"의 위험 판단 |

호칭 원칙:

- 호칭은 **실장·전략실장·외주실장·팀장·V①·V②** 까지만 붙인다. 크루는 따로 호칭 없이 `<팀장 호칭> 팀 크루(역할)` 로 부른다. 예: `조니 팀 크루(design-print)`.
- 호칭은 **내부 별명**이다. 산출물을 그 인물의 말투로 쓰거나, 그 사람·기업이 보증·관여한 것처럼 쓰지 않는다.
- 사용자가 호칭으로 부르면("데이비드한테 맡겨", "월튼, 원가 봐줘") 그 팀으로 배정한다. 등급·게이트 규칙은 똑같다.
- 보고서·편성표에는 `호칭(시스템 이름)` 으로 함께 적는다. 예: `데이비드(campaign-team)`.
- 모든 팀은 같은 격이다. 모델 차이는 팀의 격이 아니라 **자리의 난이도·위험도**에서 나온다.

---

## 5. 일이 흐르는 방식

```text
접수 ─▶ 가등급 ─▶ (합동 검토) ─▶ 확정 등급 ─▶ 비용 관문 ─▶ 편성 ─▶ 작업·오라클 ─▶ 도메인 검증 ─▶ (게이트) ─▶ 최종 점검·보고
실장     실장      팀장 2~4·찰리·샘   실장         실장·팀장      팀장     크루·팀장        팀장           실장         실장
```

S 와 단일 영역 M 은 합동 검토 없이 가등급이 곧 확정 등급이다.

### ① 접수와 등급 (실장)

| 등급 | 전형 | 처리 | 검증 게이트 |
|---|---|---|---|
| **S** | 한 줄 사실 질문, 단순 조회, 파일 하나 몇 줄 수정 | 실장이 직접 | 행동 변경(코드·훅·설정)이면 도메인 검증자 1명 |
| **M** | 단일 팀 임무(보고서 1건, 화면 1개, 캠페인 1건) | 팀장에게(또는 경량 M) | 팀 도메인 검증자 |
| **L** | 팀 체인 2개 이상, 배포·마이그레이션·외부 공개 산출물 | 팀장 + 최소 소편성 | 도메인 검증 + V①→V② |
| **XL** | 재무·투자·IR, 인증·결제·개인정보·되돌릴 수 없는 배포 | 팀장 + 독립 레인 2개 이상 | 도메인 검증 + V①→V② + Codex 교차검증 기본 |

등급은 **올리기만 하고 내리지 않는다.** 재무 수치·정산·급여·IR·계약은 크기와 무관하게 XL 이다(다만 표지 폰트만 바꾸는 식의 몇 줄 수정은 S). 접수 때 매긴 등급은 **가등급**이고, 정하면 바로 `mission.sh open <D> <가등급> <팀[,팀…]> repo=<대상 저장소>` 로 임무 파일을 기록한다. 훅이 이 파일을 읽어 게이트 실행 여부를 확인하고, 임무를 닫을 때 원장 한 줄(아래 ①-2)을 남긴다.

### ①-1. 앞단 합동 검토 (배정 전에 팀장들이 먼저 본다)

가등급 L·XL, 두 영역 이상, 방향이 둘 이상으로 갈림, 되돌리기 어려움(외부 제출·운영 데이터·급여·정산) 중 하나라도 맞으면 실장은 일을 맡기기 전에 합동 검토를 연다. 기록만 하는 시범 운영이 아니라 첫날부터 실제로 돌린다([`joint-review.md`](skills/chief/references/joint-review.md)).

| 순서 | 누가 | 무엇을 |
|---|---|---|
| 의견서 | 관련 팀장 2~4명 + 찰리(상시) + 샘(코드·아키텍처 건만) | 서로 보지 않고 병렬로, 1인 1,500자 이내 — ① 이해한 목표 ② 우리 팀이 맡을 몫·안 맡을 몫 ③ 위험·다른 팀과 겹치는 곳 ④ 필요한 입력 ⑤ 예상 비용. 브리프 첫 줄 `[합동 검토 의견서]` 로 트레이스에서 구분된다 |
| 합의안 | 실장 | 방향·범위·확정 등급·**주관 팀 1 + 협업 팀 n**·팀 간 경계(`_workspace/00_joint_review.md`) → `mission.sh jr <확정 등급> <주관> <협업,…>`. 이견은 찰리 판정, 그래도 남으면 사용자에게 선택지 2~3개. XL·외부 제출은 사용자 승인 후 착수 |
| 분산 배정 | 실장 → 주관·협업 팀장 | 책임은 주관 팀 1곳, 협업 팀은 병렬 레인. 순서가 필요한 부분만 체인. 팀별 산출물 경로·형식·경계·인계 시점은 계약 파일 `00_contract.md` 로 겹치지 않게 |

가등급 L·XL 임무(단일 팀 포함)와 실장이 `jr`·`jr require` 로 필요를 선언한 임무가 합의 기록 없이 최종 보고하려 하면 1회 막는다. 급여·정산·운영 데이터·외부 제출·개인정보 영역은 M 이라도 open 이 합동 검토를 제안한다(막지는 않음). 막지 않는 조건 충족 임무는 원장에 '미실시'로 남겨, 2주 뒤 '여는 조건'을 조정할 근거로 쓴다.

### ①-2. 임무 원장 (실제로 일하고 얼마 썼나)

`mission.sh close` 가 임무마다 한 줄을 `~/.claude/work-log/ledger.jsonl` 에 남긴다. 팀별 토큰 합계와 캐시 읽기 제외 값(세션 기록을 역할 파일 접두어로 팀 단위 합산, 메인은 실장. 과금 환산은 하지 않는다), 커밋 수, 코드 추가·삭제 줄(대상 저장소의 임무 시작~종료 범위, 병합 커밋 제외), 합동 검토 비용(참석자별 토큰·소요, 합의 뒤 방향 변경 여부)이다. 표는 `mission.sh ledger`, 주간 점검 1-2절에 같은 표가 실린다. 클라우드 컨테이너의 원장은 세션이 끝나면 사라지므로 open·close 때 대상 저장소 `docs/harness/ledger/<YYYY-MM>.jsonl` 에도 요약 한 줄(상대 경로·숫자·80자 사유)을 남기고, 인계 커밋에 함께 올린다 — 인계 기록의 '임무 표'와 2주 점검(`ju_ledger.py show --repo <저장소> --days 14`)이 이 파일을 읽는다.

### ② 비용 관문 Q1~Q4 (사람을 늘리기 전에)

| | 질문 | '예'의 기준 |
|---|---|---|
| Q1 | 독립적으로 쪼개지는가 | 레인끼리 중간 결과를 주고받지 않아도 각자 끝낼 수 있다 |
| Q2 | 레인마다 실제 소스가 다른가 | 웹·학술·내부 DB·코드처럼 출처가 갈린다 |
| Q3 | 이득이 비용보다 큰가 | 크루 1명의 브리프·통합 비용보다 품질·속도 이득이 크다고 말할 수 있다 |
| Q4 | 인원·예산·검증을 먼저 정했는가 | 크루 수 = 관점 수, 2~3명에서 시작. 예상 비용과 검증 방법을 편성표 첫 줄에 적었다 |

하나라도 '아니오'면 사람을 늘리지 않는다. M 이면 **경량 M**(`mission.sh open <D> M <팀> lite`)으로 팀장을 생략하고 크루 1~2명을 직접 부른다. L/XL 과 민감 산출물은 경량 M 을 쓸 수 없다.

### ③ 편성 (팀장)

팀장은 크루를 부르기 전에 6요소(등급·레인 수·산출물 수·상호 의존·분량·민감도)를 0~2점으로 매기고 근거를 `_workspace/00_staffing.md` 에 남긴다([`lead-staffing.md`](skills/chief/references/lead-staffing.md)).

| 합계 | 편성 | 크루 |
|---|---|---|
| 0~2 | 단독 | 팀장이 직접 |
| 3~5 | 소편성 | 1~2명 |
| 6~9 | 정편성 | 레인 전체(보통 3~5명) |
| 10~12 | 정편성 + 단계 분할 | 앞 단계 결과를 보고 다음 인원 재판정 |
| 별도 | 대량 | 같은 작업 N개를 나눠 반복(sonnet 또는 haiku) |

**바닥선**은 점수보다 앞선다. L/XL 은 최소 소편성 + 도메인 검증자, 재무·법률·외부 제출·운영 데이터는 도메인 검증자 필수·판단 자리 opus. **상한**도 있다. 한 임무 크루 동시 5명, 세션 소환 80회(fable 25회), 실장 외 Fable 동시 2.

### ④ 작업·오라클·검증

크루가 작업하면 팀장이 통합하고, LLM 검증자를 부르기 **전에** 결정적 오라클을 돌린다. 코드로 셀 수 있는 것은 모델에게 묻지 않는다는 원칙이다([`rules/oracles.md`](rules/oracles.md)).

| 팀 | 오라클 |
|---|---|
| 리서치 | 출처 URL 이 실제로 살아 있는가 |
| 전략·원가 | 표 합계·비율·같은 지표의 값이 맞는가 |
| 데이터 | SQL·DDL 정적 검사(파괴적 변경 탐지) |
| 디자인 | 색 대비비(WCAG) |
| 운영·하네스 문서 | 내부 링크·앵커가 실재하는가 |
| 웹개발·감사 | `tsc`·lint·test, DB 실행 계획 실측, 브라우저 E2E |
| 서가 | 요건 ID 반영·출처·확인일·90일 지난 자료 |

검증자는 오라클이 잡은 항목을 다시 판단하지 않고 **반영됐는지만** 본다. 판정 어휘는 `APPROVE / REQUEST_CHANGES / UNVERIFIED` 셋뿐이고, 검증자가 죽거나 빈 출력을 내면 통과가 아니라 `UNVERIFIED` 다([`rules/verification-verdicts.md`](rules/verification-verdicts.md)).

### ⑤ 최종 점검·보고 (실장)

실장은 편성표가 바닥선을 지켰는지, 반환하지 않은 팀원이 없는지 본 뒤 등급에 따라 Codex·V①·V② 를 부르고 머지·보고한다. 보고의 편성표는 자기신고가 아니라 훅 트레이스에서 뽑은 `harness-roster.py` 출력을 그대로 붙인다.

### 진행 표시

작업 중에는 누가 무엇을 하는지 메시지 창에 한 줄씩 뜬다([`rules/progress-display.md`](rules/progress-display.md)).

```
▶ 실장 → 데이비드 팀장(campaign-lead) 브리프 · 등급 L
▶ 데이비드 팀 크루 3명 투입 · Phase 2 병렬 — copywriter(opus)·visual(sonnet)·ab(sonnet)
✓ 데이비드 팀 크루(copywriter) 완료 · 4분
⏱ 에반 팀 크루(webdev-qa) 24분 경과 — 예산 30분의 80%
▶ 리처드(V①) 검증 중
■ 완료 · 판정 APPROVE · 산출물 D/plan.md
```

팀원이 돌아올 때 훅이 반환을 셋으로 나눈다. `✓ 완료`(실질 산출) · `⏸ 입력·결정 필요` · `△ 실질 산출 없음`. `△`·`⏸` 는 완료로 치지 않는다.

---

## 6. 루프 엔지니어링

검증 루프는 **"몇 번 돌았나"가 아니라 "나아지고 있나"로 끝낸다.** 루프가 무한히 돌거나, 같은 지적을 두고 진동하거나, 늦은 팀원을 끝없이 기다리는 일을 장치로 막는다.

```
        ┌──────── 안쪽 루프: 한 임무 안 ────────┐
        │                                     │
  작업 ─▶ 오라클 ─▶ 검증 ─▶ loop-state check ──┼─ DONE ─▶ 보고
   ▲                          │               │
   │                CONVERGING│ STALL / OSCILLATION
   └────── 수정(FIX) ◀────────┘       │
        │                            ▼
        │                  멈춤 → 사용자 · 찰리 자문
        └─────────────────────────────────────┘

        ┌──────── 바깥 루프: 주 단위 학습 ───────┐
  훅 트레이스 ─▶ 지표 ─▶ 주간 점검 ─▶ 개선 후보 ─▶ 사용자 승인 ─▶ 규칙·훅 반영
        └─────────────────────────────────────┘
```

### 6-1. 수렴 판정 — `scripts/loop-state.py`

검증 라운드마다 검증자, 판정, 발견 ID 를 기록하고 두 규칙을 본다.

| 판정 | 조건 | 다음 행동 |
|---|---|---|
| `CONVERGING` / `DONE` | 잔여 발견이 줄고 있음 / 통과 | 계속 / 보고 |
| `STALL` (exit 3) | 잔여 수가 직전보다 줄지 않음 | 더 돌지 않고 사용자에게 올린다. L/XL 은 산출물 상단에 "최종 게이트 미승인" |
| `OSCILLATION` (exit 4) | 같은 발견 ID 가 두 라운드 연속 | 진단이 틀렸다는 신호. 세 번째 수정을 하지 않고 찰리 자문 1회 또는 사용자 결정 |

재검증은 두 층이다. 반려 항목이 반영됐는지 정밀하게 보고, 수정 diff 전체가 새 결함을 만들지 않았는지 가볍게 훑는다.

### 6-2. 회차·시간 상한

| 장치 | 값 | 넘으면 |
|---|---|---|
| Codex 회차 상한 | T1·T2·T2c 모두 2 | 사용자 보고 |
| 최종 게이트 재반려 | 1회 재검증 | M 은 "잔여 이슈 n" 라벨, L/XL 은 멈춤 |
| 팀원 시간 예산 | 크루 20분 · 검증·QA 30분 · 팀장 60분 | 80% 경고 → 예산 도달 시 50% 자동 연장 1회 → 1.5배면 정리 도구만 → 2배면 새 작업 거부 |
| 같은 명령 같은 실패 | 3회 경고 · 5회 거부 | 원인 분석·접근 변경이 먼저 |

시간 예산을 넘긴 크루의 미완료분은 같은 크루를 다시 부르지 않고 **쪼개서 재편성**한다.

### 6-3. 수집 마감

병렬 크루 중 늦는 사람을 기다리지 않는다. 시간 예산에 닿으면 그 시점 결과로 통합하고, 보고에 `반환 N/M · 미반환·무산출 K명(누구·무엇)` 을 적는다. 이 줄 없이 최종 보고하면 훅이 1회 막는다(조용한 누락 금지).

### 6-4. 바깥 학습 루프

| 단계 | 도구 | 하는 일 |
|---|---|---|
| 기록 | 집행 훅 트레이스 | 누가 어떤 모델로 불렸나, 소요·토큰·거부·차단 |
| 집계 | `scripts/harness-metrics.py` | 임무 등급 분포·경량 비율·판정·반환·팀원 토큰·차단 지표 |
| 피드백 | `scripts/harness-feedback.sh` | 임무가 끝날 때 사용자 개선점 적재. 같은 팀·유형 2회면 세션 배너가 알린다 |
| 평가 | `scripts/harness-eval.sh` + `evals/cases.json` | 대표 요청 28건의 기대 라우팅·등급·게이트 회귀 확인 |
| 원장 | `libs/ju_ledger.py` (`mission.sh ledger`) | 임무별 팀 토큰·커밋·줄 수·합동 검토 비용 |
| 주간 점검 | `scripts/harness-weekly.sh` (금 10:00 KST) | ① 운영 지표(+ 임무 원장) ② 상시 컨텍스트 예산 ③ 피드백 ④ 평가·규칙 변화 ⑤ 정본 1곳 감시 ⑥ 개선 후보 |

운영 지표는 맥의 훅 트레이스에서 집계하며, 수치는 주간 점검에서 실측한다.

### 6-5. 규칙 수명 — 늘리기 전에 재고 확인

1. **그림자 → 승인 → 강제.** 새 차단 장치는 먼저 경고·기록만 하는 모드로 1~2주 돌려 오판율을 본다. 강제 전환은 주간 점검 후보에 올라 사용자가 승인한 뒤에만 한다. 브리프 6,000자 상한이 지금 이 단계다.
2. **같은 지적 2회 = 장치화.** 같은 피드백·검증 지적이 두 번 나오면 문구를 더하지 않고 스크립트·훅·테스트로 바꾼다. 기준선은 조이기만 하고 풀지 않는다.
3. **상시 예산 8KB.** 항상 로드되는 규칙 합계는 8KB 이내. 새 상시 규칙이 필요하면 기존 것을 줄이거나 경로 조건부로 돌린다.
4. **정본 1곳.** 같은 규칙을 프로젝트 문서에 복제하지 않는다. 동작을 바꿔 옛 설명이 틀리게 되면 `harness-drift.py` 의 옛 문장 표에 한 줄 추가한다.

---

## 7. 토큰 최적화

토큰은 두 곳에서 샌다. **매 세션 항상 실리는 것(상시)** 과 **임무마다 실리는 것(임무)**. 둘을 나눠 재고(`scripts/harness-budget.py`), 각각 줄였다.

| 장치 | 무엇을 줄이나 | 효과·확인 방법 |
|---|---|---|
| 상시·임무 분리 | 팀 지침 본문은 그 팀이 불릴 때만 읽힌다. 상시에는 설명 한 줄만 | `harness-budget.py` 가 두 층을 따로 잰다 |
| 이름만 노출 | 하위 스킬 55개는 이름만 목록에 올리고, 설명은 오케스트레이터 14개에만 | 설명 비용 약 1만 토큰 감소(`harness-skill-listing.py`) |
| 경로 조건부 규칙 | 브랜치·한국어 산문·CI 규칙은 해당 파일을 다룰 때만 읽힌다 | 상시 규칙이 작게 유지된다 |
| 한국어 고정 경량화 | 세션 시작·압축 후에만 전문, 매 턴은 한 줄 | 매 턴 주입량이 한 줄로 준다 |
| 알림 백오프 | 접수·진행 중 임무 알림을 세션 안 1·2·4·8…번째 입력에만 | 매 턴 반복 주입 제거 |
| 브리프 3중 상한 | ① 앞 산출물은 경로로 참조 ② 인용 건당 800자 ③ 재소환 때 "이미 넘긴 것 N건" 한 줄 | 6,000자 넘으면 훅 경고 |
| 지식 문서 검색 | 문서를 통째로 붙이지 않고 `kb-search.py` 상위 3건의 `경로:줄` 만 | 업무 문서 전체 대신 검색 결과 몇 줄만 싣는다 |
| 비용 관문·경량 M | 쪼갤 이유가 없으면 팀장·크루를 늘리지 않는다 | 팀장 브리프·통합 단계 생략 |
| CLAUDE.md 포인터화 | 조직표·변경 이력은 별도 문서로, CLAUDE.md 는 최근 3행과 포인터만 | 조직표는 `harness-org.py` 로 생성 |
| 상시 8KB 래칫 | 상시 규칙이 다시 불어나지 않게 예산을 조이기만 | 주간 점검 2절에서 확인 |

`kb-search.py` 는 외부 모델·설치 없이 Python 기본 sqlite3 전문 검색에 한글 2글자 단위 분해를 더했고(3글자 단위는 '이월'·'잠금' 같은 2글자 낱말을 못 찾는다), 바뀐 파일만 다시 색인한다.

---

## 8. 업무 분장·관리 효과

아래는 **어떤 장치가 어떤 결과를 내도록 설계됐는가**를 정리한 것이다.

| 장치 | 효과 |
|---|---|
| 실장 단일 창구 + 팀장 위임 | 사용자는 한 사람에게만 말하면 된다. 실장은 산출물을 직접 쓰지 않으므로 니즈 파악·점검·머지에 맥락을 쓴다 |
| 팀장 편성 판단(6요소·바닥선) | 같은 팀이라도 일의 크기에 맞춰 단독~정편성이 갈린다. 편성 근거가 `00_staffing.md` 에 남아 과잉·부족을 나중에 지적할 수 있다 |
| 비용 관문·경량 M | 쪼갤 이유가 없는 M 임무는 팀장 없이 크루 1명이 처리해 브리프·통합 비용이 빠진다 |
| 자리별 모델 | 비싼 모델은 판단·판정 자리에만 쓰이고, 반복 작업은 싼 모델이 맡는다 |
| 위험도별 검증 | 문구·문서(T0)는 배포 전 묶음 1회만 Codex 를 돌리고, 인증·정산(T2c)에만 V① 까지 붙인다. 검증 비용이 위험한 곳에 모인다 |
| 오라클 앞단 배치 | 숫자·링크·URL 처럼 코드로 판정할 것을 LLM 검증자가 다시 보지 않아 판정 흔들림이 줄어든다 |
| 옆 자리 분리(찰리·샘·V①·V②) | 팀장이 자기 결과를 최종 판정하지 않는다. V② 는 V① 판정을 보지 못한 채 받아 끌려가지 않는다 |
| 트레이스 기반 편성표 | "누가 무엇을 했나"를 자기신고가 아니라 훅 기록으로 확인한다. 보고 편성표가 트레이스와 다르면 V① 이 반려한다 |
| 시간 예산·반복 실패 차단 | 한 팀원이 50분씩 같은 일을 붙잡는 상황을 20~60분 예산과 3·5회 규칙으로 끊는다 |
| 반환 판정·수집 마감 | "확인했습니다"만 돌려준 팀원을 완료로 착각하지 않고, 빠진 몫이 보고에 드러난다 |
| 진행 표시 | 사용자가 화면만 보고 지금 누가 무엇을 하는지, 무엇을 기다리는지 안다 |

---

## 9. 하네스 규칙과 프로젝트 규칙

하네스 **운영 방식**(접수·등급·배정·검증 절차·훅·언어·진행 표시·CI 원칙·브랜치 형식)은 이 저장소가 원천이다. 각 프로젝트의 **고유 사항**(도메인 규칙·DB·배포 흐름·과제 코드·위험도 경로 배정·검증 스크립트)은 프로젝트 문서가 원천이며 하네스보다 우선한다.

---

## 10. 집행 훅과 위험도별 검증

### 10-1. 집행 훅 ([`rules/harness-enforcement.md`](rules/harness-enforcement.md))

| 훅 | 이벤트 | 하는 일 |
|---|---|---|
| `agent-budget` | PreToolUse(Agent) | 역할 파일 없는 소환·폐기 역할 거부, 세션 소환 예산(80·fable 25), Fable 동시 상주 ≤2, 브리프 6,000자 경고 |
| `mission-trace` | SubagentStart/Stop | 소환 트레이스(편성표의 원천) + 진행 표시(`▶/✓`) + 반환 판정(✓/⏸/△)·팀원 토큰 기록 |
| `gate-enforce` | Stop | M↑ 임무가 팀장 소환 없이 끝나면 1회 차단 · L/XL 은 게이트 판정·오라클·수렴 기록 없으면 차단 · 미반환·무산출 팀원 있으면 1회 차단 |
| `watch` | PreToolUse(*)·PostToolUse(Bash) | 팀원 시간 예산(크루 20·검증/QA 30·팀장 60분) · 같은 명령 같은 실패 3회 경고·5회 거부 |
| `db-guard` | PreToolUse(Bash·SQL MCP) | DROP/TRUNCATE/WHERE 없는 DELETE·UPDATE/DROP COLUMN/migrate reset — 로컬은 확인, 원격·불명은 거부 |
| `chief-intake` | UserPromptSubmit | 접수 절차·열린 임무 안내(알림 백오프 적용) |
| `harness-banner` | SessionStart | "하네스 베이스 활성" + 열린 임무 + 피드백 2회↑ 알림 |
| `session-brief` | SessionStart | 새 세션에 저장소별 작업 대장 `NOW.md` 의 이어서 할 일과 상태 요약 |
| `korean-lock` | UserPromptSubmit·SessionStart | 언어 고정·진행 표시 규칙 주입(매 턴 한 줄, 시작·압축 후 전문) |
| `korean-guard` | Stop | 이번 턴 답변에 영어 문장이 있으면 종료를 막고 한국어로 다시 정리 |
| 보조 | — | `loop-detection`(같은 파일 반복 수정 경고) · `pre-compact-snapshot`·`post-compact-restore`(문맥 압축 전후 보존) · `session-time-report`(세션 소요 한 줄) |

훅은 스스로 오류가 나면 **허용** 쪽으로 넘어가 세션을 막지 않는다. 맥·클라우드 모두 `scripts/harness-hooks-register.py` 하나로 등록한다.

### 10-2. 위험도별 검증 ([`rules/verification-tiers.md`](rules/verification-tiers.md))

코드 변경은 `scripts/risk-tier.py` 가 변경 경로(+마이그레이션 SQL 내용)로 위험도를 판정하고, 그 등급이 검증 강도를 정한다. 프로젝트 전용 경로는 `<repo>/.harness/risk-tiers.json`.

| 위험도 | 대상 | 검증 | Codex 상한 | 임무 |
|---|---|---|---|---|
| T0 | 문구·스타일·문서·테스트 | 빌드·테스트 + 해당 화면 e2e, Codex 는 배포 전 묶음 1회 | 묶음 1 | M |
| T1 | 일반 기능 | Codex 1회, H·M 있을 때만 수정 diff 재검증 | 2 | M |
| T2 | 재고·생산·원가·API·비파괴 스키마 | Codex + 수정 diff 재검증 | 2 | L · gate=none |
| T2c | 인증·권한·정산·급여·개인정보·파괴적 마이그레이션 | Codex + V① 1회 | 2 | XL · gate=v1 |

검증자 역할은 V① 리처드가 재현·근거, V② 그레이스가 운영 영향·롤백·데이터 손실 같은 위험 판단이다(V② 는 V① 판정을 보지 않고 받는다).

공통: Codex 통과 기준 **H0 M0**(Low 는 백로그로, 주 1회 정리) · 재검증은 **수정 diff 만** · e2e 는 영향 범위만(전체는 배포 직전 1회) · 검증 단위는 **배포 묶음** · 검증 기록(패킷·리포트·판정문)은 커밋하지 않음 · 단계 소요는 `scripts/stage-time.py` 로 실측. 코드 변경에는 V② 를 쓰지 않는다. 비코드 산출물(전략·재무·법무·제출 문서)은 Codex 레인이 없으므로 V①→V② 최종 게이트를 그대로 쓴다.

---

## 11. 설치와 운영 명령

### 11-0. 호칭 정하기

사용자를 부르는 호칭과 요청을 받는 실장(비서)의 이름은 쓰는 사람이 정한다. 터미널에서 설치하면 바로 묻고, 정하지 않았으면 첫 세션에서 한 번 묻는다. 직접 바꾸려면 아래 명령을 쓴다.

```bash
python3 ~/ju-harness-public/libs/ju_persona.py set user_title="팀장님" lead_name_ko="하루"
python3 ~/ju-harness-public/libs/ju_persona.py            # 지금 설정 보기
```

| 항목 | 기본값 | 쓰이는 곳 |
|---|---|---|
| `user_title` | `사용자님` | 답변·질문·보고에서 사용자를 부르는 말 |
| `lead_name_ko` | `실장` | 진행 표시·편성표·훅 안내에 나오는 실장(비서)의 이름 |

값은 `config/persona.json` 에 저장되고 git 에는 올라가지 않는다. 조사(이/가·으로/로)는 받침에 맞춰 붙는다. 컨테이너가 새로 만들어지는 클라우드에서는 환경 변수 `JU_USER_TITLE`·`JU_LEAD_NAME` 으로 정한다. 부르지 않았으면 하는 호칭은 그 파일의 `banned_titles` 목록에 적고, 첫 세션 질문은 `JU_PERSONA_ASK=0` 으로 끈다. 팀장·검증자의 호칭은 [`docs/NAMES.md`](docs/NAMES.md)에 있다.

### 11-1. 맥 (처음 한 번)

```bash
git clone https://github.com/fusion0207/ju-harness-public.git ~/ju-harness-public
bash ~/ju-harness-public/scripts/harness-link-user.sh
bash ~/ju-harness-public/scripts/harness-mac-setup.sh
```

- `harness-link-user.sh` — `~/.claude/skills`·`agents` 에 링크를 건다.
- 같은 이름의 스킬·역할 파일이 이미 있으면 지우지 않고 `~/.claude/backup-ju/<시각>/` 으로 옮긴다. 되돌리기는 `harness-link-user.sh --unlink`(하네스 링크만 지움).
- `harness-mac-setup.sh` — 훅 등록·상시 규칙 링크·버전 확인·구조 검사를 한 번에 한다. 비파괴이며 `settings.json` 은 백업한 뒤 키만 추가한다. `--check` 를 붙이면 바꾸지 않고 상태만 본다.

**DB 가드 '실패하면 막기' 주의:** Claude Code 2.1.295 이상 맥에서는 `db-guard.sh` 등록에 `"onFailure": "block"` 이 붙는다(훅이 시작 못 함·시간 초과·이상 종료면 명령을 막음). 훅 파일이 실제로 있을 때만 붙고, 클라우드에서는 붙이지 않는다. 이 키가 붙은 채로 `~/ju-harness-public`을 옮기거나 지우면 **Claude Code 의 Bash 명령이 전부 막힌다**(`blocking because onFailure is "block"`). 폴더를 옮기기 전에 먼저 `python3 ~/ju-harness-public/scripts/harness-hooks-register.py --no-onfailure` 를 돌린다. 이미 폴더가 없다면 그 스크립트도 없으니 Claude Code 밖 터미널에서 아래 중 하나를 한다(Claude Code 안이라면 Edit 도구는 막히지 않으므로 Claude 에게 그 줄을 지우게 해도 된다).

```bash
# ① 키만 지우기(python3 만 있으면 됨)
cp ~/.claude/settings.json ~/.claude/settings.json.bak-manual && python3 -c "import json,os;p=os.path.expanduser('~/.claude/settings.json');d=json.load(open(p,encoding='utf-8'));[h.pop('onFailure',None) for gs in d.get('hooks',{}).values() for g in gs for h in g.get('hooks',[]) if 'db-guard' in h.get('command','')];json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)"
# ② 편집기로 열어 command 가 …/db-guard.sh 인 항목의 "onFailure": "block" 줄을 지운다(앞 줄 끝 쉼표도 정리)
open -e ~/.claude/settings.json
# ③ onFailure 가 없는 백업 중 가장 최근 것으로 되돌리기(그 뒤 바뀐 설정은 사라진다).
#    붙은 뒤 설정이 한 번 더 쓰였으면 최신 백업에도 그 키가 있으므로 반드시 확인하고 고른다.
B=$(for f in $(ls -t ~/.claude/settings.json.bak-*); do grep -q '"onFailure"' "$f" || { echo "$f"; break; }; done); echo "$B"
[ -n "$B" ] && cp "$B" ~/.claude/settings.json
```

요구 사항: Claude Code v2.1.219 이상(팀장 → 크루 중첩 소환), Codex CLI(`codex login`, 없으면 교차검증을 생략하고 보고에 적는다). 저장소를 고치면 링크라서 바로 반영되지만, **훅·규칙은 새 세션부터** 적용된다. 다른 세션이 GitHub 에 올린 변경은 `git -C ~/ju-harness-public pull` 로 받아야 맥 훅에 반영된다.

### 11-2. 클라우드 (Claude Code 원격)

세션에 ju-harness-public 저장소를 함께 선택하고, 환경 설정의 Setup script 에 아래 한 줄을 넣는다. 작업 폴더와 무관하게 스킬·역할 링크, 규칙 링크, `language=korean`, 언어·집행 훅, 스킬 이름만 노출, 한국어 윤문 도구 설치까지 한다. 실패해도 세션은 계속된다.

```bash
bash /home/user/ju-harness-public/scripts/cloud-setup.sh || true
```

집행 훅 없이 언어 훅만 걸려면 `JU_CLOUD_LANG_ONLY=1` 을 준다. DB 가드의 '실패하면 막기'(11-1)는 클라우드에서 붙이지 않는다 — ju-harness-public을 고르지 않은 세션이나 스냅숏 재사용으로 훅 경로가 사라지면 Bash 가 전부 막히기 때문이다. 하네스가 연결되지 않은 세션이면 첫 응답에 `▶ 단독 모드(하네스 미연결)` 를 밝힌다.

**설치 전에 알아둘 점**

- 세션 시작 점검은 홈 폴더와 `/home/user` 바로 아래의 git 저장소를 `git fetch --prune` 하고 GitHub API 로 열린 PR 을 조회한다. 범위는 `JU_WORK_ROOTS`(콜론 구분)로 좁히고, 끄려면 `JU_SESSION_BRIEF=0` 을 준다.
- `JU_AUTO_PULL=1` 이면 하루 한 번 이 저장소의 `main` 을 자동으로 받는다. 기본은 꺼짐이다. 켜면 받은 내용이 훅으로 바로 실행된다.
- 클라우드 설치는 Codex CLI 전역 설치(`JU_SKIP_CODEX=1` 로 생략), `~/.bashrc` 에 `CODEX_HOME` 한 줄 추가, im-not-ai 플러그인 최신판 설치를 함께 한다.
- `codex-vault.sh` 는 ChatGPT 로그인 정보를 암호화해 git 브랜치에 보관하는 선택 기능이다. 기본은 꺼짐이고 `JU_CODEX_VAULT=1` 로 켠다. `origin` 이 비공개로 확인될 때만 올린다.

### 11-3. 운영 명령

**조직·검증**

```bash
python3 ~/ju-harness-public/scripts/harness-roster.py --global
python3 ~/ju-harness-public/scripts/risk-tier.py --repo . --range A..B
python3 ~/ju-harness-public/scripts/stage-time.py --sum .
python3 ~/ju-harness-public/scripts/loop-state.py --dir D check
```

차례로 편성표(훅 기록 · 현재 폴더만 보려면 `--global` 생략), 코드 변경 위험도와 임무 기록 명령, 검증 단계 소요 실측, 수렴 판정이다.

**지식 검색**

```bash
python3 ~/ju-harness-public/scripts/kb-search.py "환불 처리 기한"
python3 ~/ju-harness-public/scripts/kb-search.py --harness "브리프 상한"
```

현재 저장소 `docs/knowledge`(없으면 `docs/`)에서 상위 3건을 `경로:줄 + 발췌` 로 돌려준다. `--harness` 는 하네스 규칙·문서까지 함께 찾는다. `-n 5` 로 건수, `--json` 으로 기계 판독, `--stats` 로 색인 현황.

**모델 전환**

```bash
python3 ~/ju-harness-public/scripts/model-rollout.py inventory
python3 ~/ju-harness-public/scripts/model-rollout.py check
python3 ~/ju-harness-public/scripts/model-rollout.py plan opus <새 모델>
python3 ~/ju-harness-public/scripts/model-rollout.py apply opus <새 모델> --yes
python3 ~/ju-harness-public/scripts/model-rollout.py restore
bash    ~/ju-harness-public/scripts/harness-fallback.sh on
```

역할 파일의 `model:` 은 손으로 고치지 않고 이 도구로만 바꾼다. 순서는 현황(자리 × 모델) → 점검(별칭이 가리키는 실제 모델 ID 기록) → 미리보기 → 적용(디스크 백업·잠금, 하나라도 실패하면 전부 원복) → 문제가 있으면 복원, 정식 도입이면 `confirm` 뒤 커밋. 일부 자리부터 바꾸려면 `--only <glob>`. 이력은 `docs/model-map.md`(쓰면서 생기는 파일)에 남는다.

`harness-fallback.sh` 는 이 도구의 껍데기다. Fable 한도가 소진되면 `on` 으로 fable 자리(검증·게이트·전략실장)를 Opus 5.5 로 임시 전환하고, 복구되면 `off`, 상태는 `status`. 실장은 따로 `/model claude-opus-5-5` 로 바꾸고 보고 첫머리에 "임시 운영(Fable 한도)"을 적는다. `on` 상태에서는 역할 파일을 커밋하지 않는다.

**점검·학습**

```bash
bash    ~/ju-harness-public/scripts/harness-weekly.sh
bash    ~/ju-harness-public/scripts/harness-weekly.sh --install-launchd
python3 ~/ju-harness-public/scripts/harness-metrics.py --days 30
bash    ~/ju-harness-public/scripts/mission.sh ledger --days 14
python3 ~/ju-harness-public/scripts/harness-drift.py
python3 ~/ju-harness-public/scripts/doc-header-check.py --with-projects
python3 ~/ju-harness-public/scripts/harness-budget.py
python3 ~/ju-harness-public/scripts/harness-hooks-register.py --check
bash    ~/ju-harness-public/scripts/harness-eval.sh --run --model opus
bash    ~/ju-harness-public/scripts/harness-verify-v2.sh
```

- `harness-weekly.sh` — 주간 점검 보고를 출력하고 `~/.claude/work-log/weekly/<날짜>.md` 에 저장한다. 규칙·훅은 바꾸지 않는다. `--install-launchd` 는 맥에서 매주 금 10:00 자동 실행을 등록한다.
- `harness-metrics.py` — 훅 트레이스에서 운영 지표를 집계한다(기본 7일).
- `mission.sh ledger` — 임무 원장 표(팀별 토큰·커밋·줄 수·합동 검토 비용과 조건 충족·실시·미실시 합계).
- `harness-drift.py` — 프로젝트 문서의 ① 규칙 복제 ② 긴 요약 ③ 끊긴 참조 ④ 옛 문장 ⑤ 하네스 사본 폴더를 검사한다.
- `doc-header-check.py` — md 문서 제목 아래 머리말(무슨 문서·보면 알 수 있는 것·언제 보나·상태·갱신)이 빠진 곳을 저장소별로 센다. 규칙 원천은 [`rules/doc-header.md`](rules/doc-header.md)이고, 누락이 있으면 exit 1.
- `harness-budget.py` — 상시·임무 컨텍스트 예산 측정. 넘으면 exit 1.
- `harness-hooks-register.py --check` — 빠진 훅 목록만 본다(옵션 없이 돌리면 빠진 훅만 추가). `--no-onfailure` 는 DB 가드의 '실패하면 막기'를 뗀다(11-1 주의), `--cloud` 는 클라우드용(붙이지 않음).
- `harness-eval.sh` — 라우팅 평가. `harness-verify-v2.sh` — 구조·예산 정합 검사.

**테스트·배포**

```bash
bash ~/ju-harness-public/tests/smoke-enforce.sh
bash ~/ju-harness-public/tests/smoke-kb.sh
bash ~/ju-harness-public/tests/smoke-model.sh
bash ~/ju-harness-public/tests/smoke-drift.sh
bash ~/ju-harness-public/tests/smoke-joint.sh
bash ~/ju-harness-public/tests/smoke-docheader.sh
bash ~/ju-harness-public/tests/smoke-persona.sh
bash ~/ju-harness-public/tests/smoke-upstream.sh
python3 ~/ju-harness-public/scripts/harness-org.py
bash ~/ju-harness-public/scripts/harness-dist.sh <출력 폴더>
```

스모크 테스트는 집행 훅 174건 · 지식 검색 17건 · 모델 전환 26건 · 정본 감시 7건 · 합동 검토·원장 61건 · 문서 머리말 18건 · 호칭 설정·보관함·설치 보존 21건 · 외부 저장소 점검 3건, 합계 327건이다. `harness-org.py` 는 `docs/ORG.md` 를 다시 만들고, `harness-dist.sh` 는 claude.ai 업로드용 `.skill` 꾸러미를 만든다.

### 11-4. 일반 채팅(claude.ai)

`harness-dist.sh` 로 만든 `.skill` 12개를 설정 > 기능 > 스킬에 올린다(기존 것은 지운 뒤 업로드). 채팅에는 서브에이전트가 없어 한 모델이 역할을 차례로 맡는 **단독 모드**로 돌고, 산출물 첫 줄에 "독립 검토·최종 게이트 미실행"이 붙는다. 외부 제출·법무·배포 전 코드처럼 게이트가 필요한 일은 맥 Claude Code 에서 돌린다.

---

## 12. 디렉터리와 라이선스

```
agents/     역할 파일 75 — 팀장 11 · 크루·검증자 60 · chief-* 4 (팀 밖 편성 팀장·V①·V②·전략실장)
skills/     스킬 70 — chief · 팀 11 · 하위 역할 스킬 · relay · harness-diet
rules/      집행 계약 · 위험도별 검증 · 판정 어휘 · 등급 라우팅 · 오라클 · 진행 표시 · 날짜 · 한국어 · 브랜치 · CI · 문서 머리말
hooks/      집행 훅 14 (10-1 표)
libs/       ju_enforce.py · ju_watch.py · ju_dbguard.py · ju_ledger.py · ju_persona.py · hook-guard.sh
scripts/    설치·배포·검증·운영 도구 35 (+ oracles/ 결정적 오라클 6종)
workflows/  저장형 워크플로 파일럿(audit-fanout.js)
evals/      라우팅 평가 28건(cases.json)
tests/      스모크 테스트 8종(enforce·kb·model·drift·joint·docheader·persona·upstream)
docs/       ORG(자동 생성) · NAMES · upstream-sources · 언어 규칙 상세
LICENSES/   사본으로 담은 외부 자산의 라이선스 원문
config/     호칭·실장 이름 기본값(persona.example.json, 내 설정은 persona.json 에 저장)
```

**프로젝트 전용 규칙은 프로젝트 저장소에** — 하네스에는 특정 회사·사업용 문구를 두지 않는다. 팀이 프로젝트마다 알아야 할 것(완료 명령·도메인 불변·점검 grep·요율 위치)은 그 저장소의 `.harness/team-refs/<팀 스킬 이름>.md` 에 두고, 팀은 Phase 1 에서 이 파일이 있으면 읽는다. 위험도 경로 배정 `.harness/risk-tiers.json` 과 같은 폴더다.

**참고한 외부 자료** — 어디서 무엇을 참고했는지는 [`docs/upstream-sources.md`](docs/upstream-sources.md), 라이선스 고지는 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)에 모아 두었다.

**라이선스** — MIT(`LICENSE`). 사본으로 담은 외부 자산은 각 폴더의 `LICENSE`, `LICENSES/`, `THIRD_PARTY_NOTICES.md` 의 원 라이선스를 따른다.
