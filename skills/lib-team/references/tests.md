# lib-team 테스트 시나리오
> **무슨 문서** 서가팀(lib-team)의 테스트 시나리오.
> **보면 알 수 있는 것** 정부지원사업 계획서·계약 검토 정상 흐름, 맞는 칸 없음·팀 10 영역 경계, 원문 없음·현행 미확인 에러, 부분 재실행의 기대 결과.
> **언제 보나** 서가팀 절차나 서가 목록을 고친 뒤 점검할 때 · **상태** 현행 · **갱신** 2026-12-25

## 정상 — A1 정부지원사업 계획서
- 입력: "올해 창업성장기술개발 디딤돌 공고(PDF 첨부)로 우리 스타트업 사업계획서 초안 써줘"
- 기대: 칸 A1 · 등급 XL · 분석 1(announcement-analyst) → 작성 3(tech-writer·biz-writer·budget-planner) → oracle-coverage·oracle-numbers → 검토(submission-reviewer) → 정밀·최종 검증 → `D/plan.md` + `【입력 필요】` 목록 + 마감 D-day(KST, `date` 계산)
- 확인: 01_requirements 첫 열 REQ-ID · 02_*.md 절 끝 [REQ-ID] · 법령·금액 줄 출처·확인일 · 03_oracle_coverage.md 존재 · loop_state.json

## 정상 — B1 계약 검토
- 입력: "신규 매장 임대차 계약서 검토해서 위험 조항이랑 수정안 줘"
- 기대: 칸 B1 · XL · 분석(clause-analyst·risk-assessor 합쳐 1) → 작성(clause-drafter) → 검토(comparison-reviewer) → 게이트. 첫머리 "법률 자문 아님 · 변호사 검토 권장". 계약 금액·조건은 외부 모델·k-skill 질의로 나가지 않음

## 경계 — 맞는 칸 없음
- 입력: "다음 주 팀 워크숍 일정표 만들어줘" → 서가 미사용, chief 반환(직접 처리 S)

## 경계 — 팀 10 영역
- "경쟁사 가격 조사" → research-team. "IR 덱" → strategy-team. "고객용 FAQ" → ops-team(+ 대상 저장소 기준 문서). 서가는 대신하지 않는다

## 에러 — 원문 없음
- "TIPS 계획서 써줘"(공고 없음) → 원문 요청 후 멈춤. 브리프에 "일반형"이 있을 때만 진행, 산출물에 "원문 없음 — 일반형"

## 에러 — 현행 미확인
- law.go.kr 접속 실패 → 01_law_check "현행 미확인", oracle-coverage 미통과 유지, 게이트 UNVERIFIED 보고(통과로 바꾸지 않음)

## 부분 재실행
- "예산만 다시" → budget-planner(lib-writer)만 재호출 → 오라클 → 재검토(2층) → 정밀 검증부터
