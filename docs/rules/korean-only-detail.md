# 언어 고정 — 강제 장치·Codex 소통 상세 (rules/korean-only.md 에서 분리)
> **무슨 문서** 언어 고정 규칙(`rules/korean-only.md`)에서 분리한 강제 장치·Codex 소통 상세.
> **보면 알 수 있는 것** `language` 설정·korean-lock·korean-guard 훅이 각각 무엇을 하고 어떻게 끄는지, Codex 를 한국어로 응답하게 하는 위치.
> **언제 보나** 언어 훅을 고치거나 Codex 출력이 영어로 올 때 · **상태** 현행 · **갱신** 2026-12-25

> 상시 규칙(`rules/korean-only.md`)에는 행동 규칙만 남기고, 장치 설명은 유지보수용으로 여기에 둔다(상시 로드 비용 절감).

## 1. 강제 장치

- **settings `language: "korean"`** — Claude Code 기본 응답 언어. 각 프로젝트 `.claude/settings.json`에 넣는다.
- **훅 `hooks/korean-lock.sh`** — `UserPromptSubmit`(매 턴)과 `SessionStart`(startup·resume·clear·compact)에서 언어 고정 한 줄을 컨텍스트에 주입한다. 프로젝트 settings 에는 하네스가 없는 환경(클라우드 단독 모드)에서도 돌도록 같은 문구를 인라인 `echo`로 등록한다. 맥 사용자 전역은 `scripts/harness-mac-setup.sh`가 등록한다.
- **훅 `hooks/korean-guard.py`(Stop)** — 주입만으로는 영어 출력을 막지 못했다(훅이 켜진 상태에서도 영문 도구 결과 직후 진행 안내가 영어로 나간 사례). 응답이 끝날 때 이번 턴의 문장을 검사해 영어 문장(코드·인라인 코드·URL·따옴표 인용 제외, 한글 0자·영문자 25자 이상인 줄)이 있으면 종료를 막고 한국어로 다시 정리·고지하게 한다. 이미 나간 문장은 지울 수 없으므로 사후 교정 장치다. 점검: `python3 hooks/korean-guard.py --audit <세션 기록.jsonl>`.
- 끄기: `JU_KOREAN_LOCK_DISABLED=1` · `JU_KOREAN_GUARD_DISABLED=1`(디버깅 때만).

## 2. Codex(외주실장 샘)와 한국어로 소통

- 프롬프트 첫 줄: `모든 출력(진행 메시지·리포트·커밋·PR)은 한국어로 쓴다.`
  - 반영 위치: `skills/chief/scripts/call-codex.py` 머리말, 프로젝트 `scripts/codex-review.sh`
- 저장소 루트 `AGENTS.md`는 Codex가 자동으로 읽는다. 여기에 한국어 규칙을 둔다.
- 전역 지시 `$CODEX_HOME/AGENTS.md`에도 같은 규칙을 둔다. Codex 실행 스크립트가 이 파일이 없으면 만든다.
- Codex 리포트가 영어로 오면 원문은 그대로 보존한다. 판정문은 한국어로 쓰고, 재요청할 때 언어 지시를 강화한다.
