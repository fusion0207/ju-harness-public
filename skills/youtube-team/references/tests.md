# youtube-team — 테스트 시나리오
> **무슨 문서** 유튜브팀(youtube-team)의 테스트 시나리오.
> **보면 알 수 있는 것** 요리 채널 기획 정상 흐름, 에러 흐름, 단독 모드에서 무엇이 나와야 하는지.
> **언제 보나** 유튜브팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-22

### 정상 흐름
1. 사용자: "요리 채널(구독 3만) 다음 영상 기획해줘. 10분 롱폼 + 쇼츠, 자취생 타겟."
2. Phase 0: `docs/harness/youtube/cooking-ep-next/_workspace/` 없음 → 초기 실행
3. Phase 1: brief·channel(정보 없음) 작성, 주제 미지정
4. Phase 2: 5명 병렬 소환 → producer가 대장 작성, trend에 T1 배정 → 주제 후보 7개
5. Phase 2-G: 사용자가 "전자레인지 한 그릇 요리 5가지" 선택
6. producer가 S1·E1 병렬 배정 → S2·H1 → E2. seo가 주 키워드 "자취 요리"를 script·thumbnail에 전달
7. Phase 3: 정합 1라운드 — 썸네일 텍스트가 제목과 중복 → thumbnail 재작업 → 2라운드 통과
8. Phase 4: reviewer — BGM 저작권 확인 FIX 1건 → script가 "무료 음원 라이브러리 명시"로 수정 → PASS
9. Phase 5: content.md 생성, Phase 5-1 생략(민감 주제 아님)
10. Phase 6: 편성표(producer·script·thumbnail opus / trend·seo sonnet / reviewer fable), 재배정 1회, 검토 FIX 1 → PASS 보고

### 에러 흐름
1. Phase 2에서 thumbnail이 실패 종료
2. producer가 1회 재지시 → 재실패 → producer가 script에게 "썸네일 텍스트 후보 3개" 축소 배정, 리더에게 `BLOCKED(thumbnail)` 보고
3. 리더가 같은 name으로 thumbnail 재소환 → 성공하면 H1 재배정, 실패하면 텍스트만 반영
4. content.md 5절에 "썸네일 구도·프롬프트 미생성 — '썸네일만 다시' 권장" 명시

### 단독 모드 흐름
1. claude.ai 채팅(Agent 없음)에서 "헬스 채널 쇼츠 대본이랑 제목 뽑아줘"
2. 첫 줄 `단독 모드 — 팀 병렬·독립 검증 게이트 미실행`
3. 한 모델이 producer(대장 표) → 트렌드(도구 없으면 '미검증') → 주제 확인 질문 → 대본 → SEO → 썸네일 → 정합 점검 → 검토자 역할 순으로 응답 본문에 절별 산출
4. 건강 주장은 '사실 확인 필요' 태그, 최종 게이트·Codex는 "미실행"으로 표기
