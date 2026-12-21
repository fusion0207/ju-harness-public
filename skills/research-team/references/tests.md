# research-team — 테스트 시나리오
> **무슨 문서** 리서치팀(research-team)의 테스트 시나리오.
> **보면 알 수 있는 것** 밀키트 시장 조사 정상 흐름, 수집 레인 타임아웃 에러 흐름, 부분 재실행에서 무엇이 나와야 하는지.
> **언제 보나** 리서치팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-22

### 정상 흐름
1. 사용자: "국내 밀키트 시장 현황을 여러 각도로 조사해서 경영진용 보고서로 정리해줘"
2. Phase 1: 주제=국내 밀키트 시장, 목적=의사결정, 독자=경영진, 기간=기본 12개월 → `docs/harness/research/domestic-meal-kit-market/_workspace/00_input.md`
3. Phase 2: web/academic/community 병렬. web이 공공 통계 URL(예: 주무부처 보고서)을 academic에 전달, community가 "가격 대비 양 적다" 같은 반응 속 사실 주장을 web에 확인 요청
4. Phase 3: verifier가 claim 24개 매트릭스, A 6 / B 9 / C 7 / D 2, 상충 1건(시장 규모 수치 — 조사기관 정의 차이). 보강 요청 없음
5. Phase 4: writer가 `research-report.md` 작성, 경영진 요약 5문장
6. Phase 5: verifier FIX 2건(C 등급을 "확인됨"으로 쓴 문장) → writer 수정 → 2차 PASS
6-1. Phase 5-1: 목적=의사결정이므로 품질 검증 실행. verifier 해산 확인 → 정밀 검증 통과 → 최종 검증 반려 1건(시장 규모 상충을 요약에서 단정) → writer 수정 → 정밀 검증 재검증 PASS
7. Phase 6: 경로·등급 분포·상충 1건·편성표(web/academic/community=sonnet, verifier=fable, writer=opus, 정밀·최종 검증=fable)·게이트 결과(반려 1→통과)·자문 0회 보고 + 피드백 요청

### 에러 흐름
1. 같은 요청. Phase 2에서 community가 사이트 차단으로 타임아웃
2. 리더가 1회 재호출 → 재실패
3. Phase 3: verifier에 "커뮤니티 누락" 전달 → 등급 상한 B, 매트릭스 상단 명시
4. Phase 4: writer가 5절 "조사 미수행(커뮤니티 접근 차단)", 1절·9절에 명시
5. Phase 6 보고에 "커뮤니티 관점 누락 — 재조사 시 '커뮤니티 부분만 다시'로 요청 가능" 안내

### 부분 재실행
1. 사용자: "커뮤니티 반응 부분만 최근 3개월로 다시 봐줘"
2. Phase 0: `_workspace/` 존재 + 부분 수정 → community만 재호출(기존 파일 경로 + "최근 3개월 보강") → verifier 증분 재검증("갱신:" 항목만) → writer 5·6·1절 업데이트 → 재검토 1회
