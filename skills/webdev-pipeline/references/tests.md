# webdev-pipeline — 테스트 시나리오
> **무슨 문서** 웹개발팀(webdev-pipeline)의 테스트 시나리오.
> **보면 알 수 있는 것** 배송 메모 기능 정상 흐름, 계약에 없는 필드 에러 흐름, 단독 모드에서 무엇이 나와야 하는지.
> **언제 보나** 웹개발팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-22

### 정상 흐름
1. 사용자: "주문서 화면에 배송 메모 입력란을 추가하고 관리자 주문 화면에서 보이게 해줘."
2. Phase 1: 규약 로드(대상 저장소 `.harness/team-refs/webdev-pipeline.md` 있음 → 로드), 영역 store+admin, 스키마 영향(`Order.deliveryMemo` nullable 추가), 민감 영역 아님.
3. Phase 2: designer가 화면 2개·계약 2개(C-1 주문 저장 확장, C-2 주문 조회 필드 추가)·비교안 작성 → 사용자 승인.
4. Phase 3: backend가 additive 마이그레이션 + 액션 수정, frontend가 두 화면 수정, qa가 폼 name↔입력 키·응답 shape·캐시 갱신 경로 교차검증 → 수정 요청 1건 → 수정 완료 → 통과.
5. Phase 4: releaser가 완료 기준 4개 통과, "수정 확인: 6개", 리뷰 자료·체크리스트 생성. Codex 교차검증(프로젝트 절차: review-packet.sh → codex-review.sh) → M 1건(메모 길이 미검증) → backend 수정 → qa 재검증 → 통과.
5-1. Phase 4-1: 마이그레이션 포함 변경이므로 품질 검증 실행. qa 해산 확인 → 정밀 검증 통과 → 최종 검증 통과(반려 0) → 프로젝트 교차검증 절차(있으면) 안내.
6. 결과: `docs/harness/webdev/store-order-delivery-memo/release.md` 생성, 편성표(designer/backend/frontend/qa=opus, releaser=sonnet, 정밀·최종 검증=fable)·Codex 판정(반려 1→수정 1→통과, QA와 일치)·게이트 결과·자문 0회와 함께 사용자에게 배포 승인 요청.

### 에러 흐름
1. Phase 3에서 frontend가 계약에 없는 `memoUpdatedAt` 필드를 사용 → qa가 B1 실패로 frontend·backend 양쪽에 수정 요청.
2. backend는 필드 추가에 동의하지 않음(스펙에 없음) → 리더가 승인 스펙 기준으로 "필드 제거" 결정 → frontend 수정 → qa 재검증 통과.
3. Phase 4에서 빌드 실패(캐시) → releaser가 캐시 삭제 후 재시도 성공.
4. 최종 보고서에 루프 1회·재시도 1회를 명시.

### 단독 모드 흐름
1. 일반 채팅에서 "회원 프로필 편집 페이지를 풀스택으로 만들어줘"(저장소 없음).
2. 환경 판별 → 단독 모드. 규약은 사용자에게 스택(예: Next.js 15 + Prisma)을 확인해 "프로젝트 요약" 절로 정리.
3. 설계 역할로 스펙 절 작성 → 승인 요청 → 승인 후 백엔드·프론트 역할로 파일별 코드 블록 제시 → QA 역할로 계약↔호출부 교차표 → 릴리스 역할로 사용자가 실행할 검증 명령과 체크리스트.
