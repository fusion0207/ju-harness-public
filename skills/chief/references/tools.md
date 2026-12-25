# chief 보조 도구 — 원문
> **무슨 문서** chief 보조 도구 설명.
> **보면 알 수 있는 것** relay·loop-detection·session-time-report·harness-diet·등급·판정·한국어 산문 도구를 언제 쓰고 어떻게 끄는지.
> **언제 보나** 긴 임무 중 컨텍스트 관리나 보조 도구 사용법이 필요할 때 · **상태** 현행 · **갱신** 2026-12-25

## 9. 보조 도구

- **relay(세션 릴레이).** 긴 임무에서 컨텍스트가 70%를 넘으면 진행 중인 팀장 보고를 받은 뒤 `relay` 스킬로 배턴을 쓰고 `/compact`한다. `/compact` 직후 `~/ju-harness-public/hooks/post-compact-restore.sh`가 다음 임무·배턴 경로를 1회 복원한다. 새 세션이면 배턴 전체를 붙여 넣는다. 배턴 §2 KEEP에 편성표(누가·어떤 모델·어떤 구역)를 직접 적는다.
- **loop-detection.** 같은 파일을 5회/10회 수정하면 컨텍스트에 경고가 들어온다. 팀장이 이 경고를 받으면 실장에게 보고하고 접근을 바꾼다. 끄기: `JU_LOOP_DETECT_DISABLED=1`.
- **session-time-report.** 세션 종료 시각·소요·프롬프트/도구/변경 파일 수를 다음 세션 시작 때 한 줄로 알린다(`~/.claude/work-log/`, 0600). 끄기: `FORGE_SESSION_TIME_REPORT=0`.
- **harness-diet.** 분기마다 `python3 ~/ju-harness-public/skills/harness-diet/scripts/harness_diet_audit.py` 로 상시 로드량(CLAUDE.md + paths 없는 rules)을 재고 예산(파일 8KB·총 100KB·CLAUDE.md 200행) 안으로 유지한다. 규칙 편집 시 `rules-budget-guard.sh`가 초과를 알린다. 감량은 문장 압축이 아니라 블록 이동으로 하고 `preservation_check.py`로 손실을 확인한다.
- **등급·판정.** `~/ju-harness-public/rules/task-grade-routing.md`(S/M/L/XL → 게이트 강도), `~/ju-harness-public/rules/verification-verdicts.md`(APPROVE/REQUEST_CHANGES/UNVERIFIED, 검증자 사망≠승인, 독립성 4조건).
- **한국어 산문 품질 (im-not-ai 플러그인).** 사람이 읽을 한국어 산출물(카피·대본·보고서 서술부·모집·홍보 자료)은 오케스트레이터 통합 직후, 게이트 전에 `/humanize-scan`(정찰, 파일·서브에이전트 0) → 손볼 게 많으면 `/humanize`(route_hint 1~3콜). 기준은 `~/ju-harness-public/rules/korean-prose-quality.md`의 실측 6패턴이고, "~를 통해 금지" 같은 기각된 속설은 지시하지 않는다. 사실·수치·고유명사는 바이트 단위로 보존. 민감 텍스트는 외부 모델로 보내지 않는다. 플러그인은 `/plugin install humanize-korean@im-not-ai`로 설치한다(훅·settings 변경 없음).
