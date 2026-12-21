# campaign-team — 테스트 시나리오
> **무슨 문서** 캠페인팀(campaign-team)의 테스트 시나리오.
> **보면 알 수 있는 것** 정상·에러·부분 재실행 흐름에서 Phase 별 산출물과 리뷰·게이트 결과가 어떻게 나와야 하는지.
> **언제 보나** 캠페인팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-22

### 정상 흐름
1. 사용자: "봄 신제품 '수제 떡갈비' 런칭 캠페인 만들어줘. 타겟은 30대 맞벌이, 채널은 인스타·네이버, 4월 한 달, 예산 300만원."
2. Phase 0: `docs/harness/campaign/tteokgalbi-spring-launch/_workspace/` 없음 → 초기 실행
3. Phase 1: brief.md·00_tasks.md 생성
4. Phase 2: researcher → 페르소나 2개·경쟁 4곳·업종 규제 표(예: 식품 표시광고)·인스타/네이버 규격
5. Phase 3: 3명 병렬, copywriter가 메시지를 visual에 전달, visual이 배치 제약을 회신, 변형안 3개가 abtest로
6. Phase 4: 라운드 1 — A2(근거 없는 "국내 최초") FIX, D2(헤드라인 22자 > 18자) FIX → 재제출 → 라운드 2 전항목 PASS → 종료
7. Phase 5: `campaign.md` 생성, 리뷰 이력 2라운드 기록
8. Phase 5-1: 식품 표시광고 항목이 7절에 남아 품질 검증 실행 — 정밀 검증 통과 → 최종 검증 "최상급 표현 근거 첨부" 반려 1건 → copywriter 수정 → 재통합 → 정밀·최종 검증 통과
9. Phase 6: 편성표(researcher sonnet / 제작자 3명 opus / reviewer·정밀·최종 검증 fable), 검증 결과(리뷰 2라운드, 게이트 반려 1→통과), 자문 0회 보고
10. 예상 결과: `docs/harness/campaign/tteokgalbi-spring-launch/campaign.md`

### 에러 흐름
1. Phase 3에서 visual이 실패로 종료(반환 없음)
2. 리더가 같은 name으로 1회 재호출 → 재실패
3. Phase 4 리뷰어가 비주얼 "미제출"로 기록, 카피·A/B만 판정(D1·D2·D4·D7은 "검증 불가")
4. Phase 5 패키지 5절에 "비주얼 컨셉 미생성 — 재실행 필요" 명시
5. 사용자 보고 후 "비주얼만 다시" 요청 시 부분 재실행 경로로 visual만 재호출 → 리뷰 1라운드 → 재통합

### 부분 재실행 흐름
1. 사용자: "카피 B안 너무 딱딱해, 카피만 다시"
2. Phase 0: `_workspace/` 존재 + 부분 수정 → copywriter만 재호출(피드백·기존 파일 경로 포함)
3. reviewer 1라운드(A 항목 + D1·D2·D3만) → PASS
4. campaign.md 4절·8절 갱신
