# audit-team — 테스트 시나리오
> **무슨 문서** 감사팀(audit-team)의 테스트 시나리오.
> **보면 알 수 있는 것** 정상·에러·부분 재실행·DB 레인·단독 모드 흐름에서 Phase 별로 무엇이 일어나야 하는지.
> **언제 보나** 감사팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-25

### 정상 흐름
1. 사용자: "현재 브랜치 종합 감사해줘"
2. Phase 0: `docs/harness/audit/ui-g2-shipping/_workspace/` 없음 → 초기 실행
3. Phase 1: 대상 저장소 `.harness/team-refs/audit-team.md` 연결, `00_project.md` 작성. diff 파일 12개 → `00_input.md`, `00_tasks.md`
4. Phase 2: arch/sec/perf/style 병렬. sec가 `actions.ts:88` IDOR를 perf에 통보, perf가 같은 줄 전량 조회를 확인해 반영
5. Phase 3: synth가 병합 → 같은 줄 두 항목을 교차로 연결, Critical 1·High 3·Medium 5·Low 7
6. Phase 3.5-A: 프로젝트 자체 절차 존재 → `review-packet.sh` → `codex-review.sh`로 Codex 재검증 판정(Critical 1 동의, High 3 중 1 조건부) → synth 재호출로 조건부 항목 병기
7. Phase 3.5-B: 보안 Critical 1건 → 조건 충족. synth 해산 확인 후 정밀 검증(fable) 전수 → 통과 15/16 → 최종 검증(fable) 최종 → 통과. 결정 필요 1건은 전략실장 1회 자문 → 병기
8. Phase 4: 편성표·검증 결과(게이트 통과, 폴백 없음)·Codex 판정(동의 3/조건부 1)·자문 1회를 포함해 요약 보고 + 피드백 요청. 예상 결과: `docs/harness/audit/ui-g2-shipping/audit-report.md`

### 에러 흐름
1. Phase 2에서 style 감사자가 lint 실행 중 의존성 오류로 실패
2. 리더가 1회 재호출 → 재실패
3. 3개 발견 파일로 Phase 3 진행. synth가 요약에 "미수집 영역: 스타일" 기록
4. 리더가 보고 시 스타일 영역 미수집과 원인(lint 실행 실패)을 명시하고, 의존성 설치 후 "스타일만 다시" 요청 가능함을 안내

### 부분 재실행
1. 사용자: "보안 부분만 다시 봐줘, IDOR 항목이 오탐 같아"
2. Phase 0: `_workspace/` 있음 + 부분 수정 → sec만 재호출(이전 파일 경로 + 피드백)
3. Phase 3: synth가 이전 리포트를 `03_audit-report_prev.md`로 옮기고 재병합

### DB 레인 가동
1. 사용자: "정산 모듈 감사, 쿼리 느린 것도 실측해줘" — `.env.example`에 `DATABASE_URL_DEV`, 범위에 Prisma 호출 다수
2. Phase 2: arch/sec/perf/style + db 5명 소환. perf가 PERF-03(Order 복합 인덱스 추정)을 db에 확인 요청 → db가 개발 DB(48k행) EXPLAIN으로 Seq Scan 실측 → "확정" 회신, 계획 원문 `db_plans/DB-01.txt`
3. Phase 3: synth가 PERF-03 확신도를 "추정"에서 "실측 확정(개발 DB)"으로 올려 병합. 운영 규모 가정은 00_project.md 기준으로 병기
4. Phase 4: 편성표에 db(opus) 포함, "DB 레인 실측 n건·확정 a·기각 b·조건부 c" 보고

### 단독 모드(일반 채팅)
1. 사용자가 채팅에 파일 2개를 붙여 넣고 "이 코드 감사해줘"
2. Agent 도구 없음 → 단독 모드. 규약 문서가 없으므로 코드에서 스택·게이트를 추정해 `00_project` 절 작성
3. 아키텍처 → 보안 → 성능 → 스타일 순으로 각 스킬 문서를 읽고 발견 절 작성(도구 실행은 "미실행")
4. `audit-report` 절로 병합해 응답. 첫 줄에 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행`. 교차 통보는 각 절의 "교차 통보"에서 이어받음
