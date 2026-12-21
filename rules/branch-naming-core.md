# 브랜치 명명 — 상시 요약 (원천 `rules/branch-naming.md`)

`<주체>/<과제코드>-<유형>-<주제>-<YYMMDD>[-<위험도>][-r<N>]` — 소문자·하이픈, 한글 금지, 60자 이내, 시작일 KST.
- 주체: `claude/`(저장소에 따라 CI 통과 시 main 자동 반영 — 저장소별 반영 방식은 원천 §0) · `codex/`(검사만) · `ui/`(검사만) · `ju/`. 다른 접두 금지.
- 유형: `feat fix hotfix ui refactor db perf docs test chore rel review lowfix`. 위험도 `t0~t2c`(선택).
- 클라우드 배정 브랜치(`claude/<임의어>`): 첫 지시에 브랜치명이 있으면 그 이름, 없으면 배정 브랜치 + PR 제목 앞 `[<과제코드>-<유형>-<YYMMDD>]`. `ccr-…` 배정은 CI 트리거 밖이라 첫 푸시 전에 규칙 이름 `claude/…` 로 만든다(§5).
- 과제 코드표·저장소별 보호 브랜치·정리 규칙은 브랜치를 만들거나 PR 을 열기 전에 `~/ju-harness-public/rules/branch-naming.md` 를 읽는다.
