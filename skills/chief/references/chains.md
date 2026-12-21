# chief 체인 — 팀 간 사례와 기능 한 건의 단계 흐름
> **무슨 문서** chief 체인 사례 전체 표와 화면 기능 한 건이 접수부터 렌더까지 거치는 단계 흐름.
> **보면 알 수 있는 것** 임무 유형별로 어느 팀에서 어느 팀으로 넘기는지(리서치→전략, 디자인→웹개발 등)와 넘기는 산출물, 단계마다 따를 원천 파일.
> **언제 보나** 임무가 팀 둘 이상을 거쳐야 할 때 순서를 정할 때 · **상태** 현행 · **갱신** 2026-12-22

## 1. 팀 간 체인 사례

| 임무 예 | 체인 |
|---|---|
| 신사업 검토 후 전략 보고서 | research-team → strategy-team (strategy가 리서치를 재사용) |
| 집계 테이블 설계 후 구현 | datapipe-team → webdev-pipeline |
| 기능 구현 후 종합 감사 | webdev-pipeline → audit-team |
| 신제품 전략 후 런칭 캠페인 | strategy-team → campaign-team |
| 감사 결과 반영 수정 | audit-team → webdev-pipeline(발견 항목을 요구사항으로) |
| 신규 화면 디자인 후 구현 | design-team → webdev-pipeline(design.md를 설계 입력으로, webdev 설계 단계는 검토로 축소) |
| 캠페인 기획 후 실제 디자인 제작 | campaign-team → design-team(visual 컨셉을 디렉션 입력으로) |
| 영상 기획 후 썸네일 시안 | youtube-team → design-team(썸네일 컨셉 → 실제 시안) |
| 원가 누수 발견 후 코드 수정 | cost-team → webdev-pipeline(COST 항목을 요구사항으로, 수정 후 audit-team 선택) |
| 원가 누수가 요율·정책 문제일 때 | cost-team → 사용자 결정 → strategy-team(가격·요율 재설계) |
| 결제·정산 기능 변경 전 비용 영향 | webdev-pipeline(설계 승인 전) → cost-team(정책 변경 영향 모드) → webdev 계속 |
| 릴리스 후 운영 문서·FAQ 갱신 | webdev-pipeline → research-team(techwriter: 릴리스 노트) → ops-team(매뉴얼·FAQ 갱신) |
| 감사·운영 발견을 고객 안내로 | audit-team 또는 cost-team → ops-team(고객 공지·FAQ·오류 사전) |
| FAQ 상위 원인이 제품 결함일 때 | ops-team → webdev-pipeline(개선 티켓 T-nn을 요구사항으로) |

새 체인 사례는 여기에 추가하고 SKILL.md §3 에는 대표 예 한 줄만 둔다. 체인은 **앞 산출물이 뒤 입력일 때만** 쓴다 — 순서가 필요 없는 다팀 임무는 주관 1 + 협업 병렬 레인(계약 `00_contract.md`, `joint-review.md` §5).

## 2. 기능 한 건의 단계 흐름 (접수 → 렌더)

새 화면·기능을 만들 때 팀을 거치는 순서와 각 단계의 원천이다. 앞 단계 산출물 경로를 다음 브리프에 넣는다. 승인 게이트(스펙 승인·배포 승인)에서는 멈춘다.

| 단계 | 누가 | 하는 일 · 넘기는 것 | 원천 |
|---|---|---|---|
| ① 접수·인터뷰 | 실장 | 등급·배정. 신규 기능 기획(L 이상)이면 인터뷰 모드로 결정 나무를 확정 → `_workspace/00_interview.md` | [`SKILL.md`](../SKILL.md) §2 3번 · [`interview-mode.md`](interview-mode.md) |
| ② 화면 스펙 | 에반 팀 크루(webdev-designer) | 인터뷰 확정 답을 근거로 화면·상태·계약 초안, 기본 질문 다섯(빈 상태·권한·여러 앱 영역(예: 관리자/현장/직원 앱)·오류·모바일) → 사용자 승인 | [`webdev-design-spec`](../../webdev-design-spec/SKILL.md) 1단계 |
| ③ 최소 구현 | 에반 팀 크루(webdev-frontend·backend) | 요청한 부분만, 최소 구현 사다리 · 사다리를 이유로 빼지 않는 것 · `shortcut:` 주석 | [`webdev-frontend.md`](../../../agents/webdev-frontend.md)·[`webdev-backend.md`](../../../agents/webdev-backend.md) '작업 원칙' |
| ④ QA | 에반 팀 크루(webdev-qa) | 경계면 교차 검증 + 지름길 주석 → Low 백로그 후보(B6) · 새 의존성 사유(G5) | [`webdev-qa-integration`](../../webdev-qa-integration/SKILL.md) 2단계 · [`checklist.md`](../../webdev-qa-integration/references/checklist.md) |
| ⑤ 문구 윤문 | 통합한 팀장 | 화면·카피 문구를 쓰는 시점 6개로 쓰고, 게이트 전 `/humanize-scan` → 필요 시 `/humanize` | [`korean-prose-quality.md`](../../../rules/korean-prose-quality.md) |
| ⑥ 영상 렌더(선택) | 지미 팀(youtube-team) | 렌더 요청 때만 — 장면표 → MP4 → 저작권 판정 | [`youtube-team`](../../youtube-team/SKILL.md) Phase 5-2 · [`render-lane.md`](../../youtube-team/references/render-lane.md) |
