# strategy-team — 테스트 시나리오
> **무슨 문서** 전략팀(strategy-team)의 테스트 시나리오.
> **보면 알 수 있는 것** B2B 진출 전략+재무+IR 정상 흐름과 분석 크루 실패 에러 흐름에서 무엇이 나와야 하는지.
> **언제 보나** 전략팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-25

### 정상 흐름
1. 입력: "내년 B2B 외부 납품 진출 전략과 3개년 재무계획, 투자자용 IR 덱까지 만들어줘."
2. Phase 1: slug `b2b-expansion`, brief(결정=진출 여부·규모, 독자=경영진+투자자, 기간 3년).
3. Phase 2: research-team 호출 → 시장·경쟁·규제 보고서.
4. Phase 3: analyst 카드(예: 고객 등급별 매출·원가율) → planner 옵션 3개 → finance 제약("옵션 C는 8개월 차 현금 부족") → planner 로드맵 조정.
5. Phase 4: reviewer FIX 2건(정합성: 목표 거점 수 불일치) → planner·finance 재수정 → R2 PASS.
6. Phase 5: `strategy.md`, `ir-deck.md`(14슬라이드) 생성.
7. Phase 5-1: 정밀 검증 통과 → 최종 검증 "옵션 B 조달 가정의 근거 부족" 반려 1건 → finance 수정 → ir 재문서화 → 정밀·최종 검증 통과.
8. Phase 6: 편성표(analyst·planner·finance·ir opus / reviewer·정밀·최종 검증 fable), 검증 결과(R2 PASS, 게이트 반려 1→통과), 자문 0회, 결정 필요 3건 보고.

### 에러 흐름
1. Phase 3에서 finance가 DB 기초 수치 없이 시작, analyst 카드가 오지 않음(analyst 실패).
2. 리더가 analyst 재호출 1회 → 재실패.
3. finance는 벤치마크 가정으로 as-is 추정 완성, 가정표 신뢰도 "하" 표기.
4. reviewer가 "분석 미수집" 상태에서 전략·재무만 검토, 리포트에 "미검토: 분석" 명시.
5. ir가 최종 문서 상단에 "내부 데이터 집계 미수행 — 벤치마크 기반" 경고 삽입.
6. 사용자 보고에 누락 영역과 재실행 방법("분석만 다시") 안내.
