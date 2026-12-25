# datapipe-team — 테스트 시나리오
> **무슨 문서** 데이터팀(datapipe-team)의 테스트 시나리오.
> **보면 알 수 있는 것** 일별 재고 스냅샷 설계 정상 흐름과 품질 팀장 정지 에러 흐름에서 Phase 별로 무엇이 나와야 하는지.
> **언제 보나** 데이터팀 절차를 고친 뒤 흐름을 점검할 때 · **상태** 현행 · **갱신** 2026-12-25

### 정상 흐름 — "일별 매장 재고 스냅샷 파이프라인 설계"
1. Phase 0: `docs/harness/datapipe/daily-stock-snapshot/_workspace/` 없음 → 초기 실행.
2. Phase 1: `00_input.md`(소비자=재고 통계 화면, 요구 지연=익일 06시), `00_project.md`(판별 일치 시 프로젝트 참조 파일 로드), `01_assignment.md`, `00_tasks.md` 생성.
3. Phase 2: 두 팀장 병렬 소환.
4. Phase 3: lead-build가 schema(`inv_stock_snapshot` 초안, 운영 컬럼 포함) → 계약 송신 → etl(원천 이동 합산, 배치 ID `snap-YYYYMMDD-n`). lead-quality가 계약 수신 → validation(`V-DOM-01` 스냅샷=원천 합산 함수 결과) → monitoring(`A-FRESH-01` 신선도 26h/30h).
5. Phase 4: 교차 점검 통과, `design.md` 생성. 결정 필요: 파티셔닝 여부 → 전략실장 1회 자문(`04_advice.md`) 병기.
6. Phase 4.5-A: `call-codex.py --file design.md` → Codex가 증분 워터마크 기준에 조건부(타임존 경계) → 7절 병기.
7. Phase 4.5-B: DDL 포함 설계 → 조건 충족. 정밀 검증(fable) 전수 통과 → 최종 검증(fable) 최종 통과.
8. Phase 5: 편성표·검증 결과(게이트 통과, 폴백 없음)·Codex 판정(동의 3/조건부 1)·자문 1회를 포함해 보고 + 피드백 요청.
9. 예상 결과: `design.md` + `_workspace/` 12개 파일(04_* 4개 포함).

### 에러 흐름 — 품질 팀장이 계약 대기 중 정지
1. Phase 3에서 lead-build의 계약 메시지가 늦고 lead-quality가 무진행.
2. 총괄이 `02_schema.md` 존재를 확인하고 lead-quality에 "파일 기준 가정 계약으로 진행" 지시.
3. lead-quality가 가정 표시로 validation·monitoring 완료.
4. Phase 4에서 총괄이 가정 컬럼명과 최종 스키마를 대조, 불일치는 병기 + "결정 필요".
5. design.md 7절에 "품질 구역은 가정 계약 기반, 대조 결과 N건 불일치" 명시.
