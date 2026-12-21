---
name: audit-performance-review
description: "대상 프로젝트 코드의 성능 감사 절차. ORM N+1(목록 루프 안 재조회), 루프 안 무거운 헬퍼 재호출, 트랜잭션 범위, 인덱스 누락 추정, 상한 없는 전량 조회, 서버 렌더 중복 fetch, 클라이언트 번들 부풀림을 코드 패턴으로 추론해 발견 파일을 만든다. audit-performance 에이전트가 사용. '성능 병목', 'N+1 찾아줘', '이 페이지 왜 느린지', '인덱스 빠진 데' 요청 시에도 사용."
---

# 성능 감사 절차

프로파일러 없이 코드 패턴으로 병목을 추론한다. 모든 발견에 **호출 횟수 × 단위 비용** 추정과 데이터 규모 가정을 적는다. 이유: 같은 N+1이라도 관리 화면의 10건 루프와 전체 사용자 대상 조회의 1만 건 루프는 심각도가 다르다.

## 1. 범위와 데이터 규모 가정

착수 전 `_workspace/00_project.md`와 프로젝트 참조 파일에서 규모 가정과 "무거운 헬퍼"(전량 집계·재귀 계산) 목록, 정확성 원칙(저장값 캐시 금지 대상)을 읽는다. 범위 파일은 `audit-architecture-review` 1절과 같은 방법으로 얻는다. 규모 가정은 `00_input.md` > 프로젝트 참조 > 코드 추정 순으로 쓰고 출처를 적는다.

## 2. 근거 수집

```bash
# N+1 후보: 루프 안 ORM 호출
grep -n "for (\|\.map(\|forEach(" <파일> -A6 | grep -n "<ORM>\.\|await "
# 무거운 헬퍼를 루프 안에서
grep -rn "<무거운헬퍼1>\|<무거운헬퍼2>" <파일> -B4 | grep "for (\|\.map("
# 전량 조회
grep -n "findMany(" <파일> -A8 | grep -L "take:" ; grep -n "findMany({ *})\|findMany()" <파일>
# 트랜잭션 안 외부 호출
grep -n "transaction" <파일> -A30 | grep "fetch(\|<외부 API 함수>"
# 인덱스 대조: where에 쓰는 컬럼 vs 스키마
grep -n "where: {" <파일> -A3 | grep -o "[a-zA-Z]*Id\|date\|status" | sort | uniq -c
grep -n "@@index\|@@unique\|CREATE INDEX" <스키마 파일>
# 무거운 클라이언트 import
grep -rln "\"use client\"" <범위> | xargs grep -n "from \"<무거운 라이브러리>\""
# 서버 렌더 중복 fetch
grep -n "await <ORM>\.\|await get" <페이지 파일> | sort | uniq -d
```

체크리스트 상세는 `references/checklist.md`. 프로젝트 전용 헬퍼·라이브러리 이름은 프로젝트 참조 파일.

## 3. 발견 항목 형식

`_workspace/02_audit-performance_findings.md`:

```markdown
# 성능 감사 발견 — {slug} ({YYYY-MM-DD})
범위: … / 규모 가정: {출처}

## PERF-01 [High] 주문 목록이 라인마다 전 품목 원가를 재계산
- 위치: src/app/admin/orders/page.tsx:64-79
- 유형: n+1 | recompute | transaction | index | pagination | render | bundle
- 설명: 주문 200건 × 라인 5개 루프 안에서 전량 재귀 계산 헬퍼를 호출.
- 추정 비용: 1,000회 × (전 품목 재귀 산정 ≈ 수백 쿼리) → 요청당 수만 쿼리
- 근거: 64행 `for (const line of lines) { const cost = await computeAllCosts(); … }`. 헬퍼는 전 품목 맵을 한 번에 반환(…:12).
- 수정 제안: 루프 밖에서 1회 호출 후 맵 조회.
- 정확성 영향: 없음(같은 값)
- 확신도: 확인 | 추정
- 교차: ARC-03(헬퍼 미사용) 통보함

## 교차 통보
(단독 모드: 대상 영역·위치·요지)
```

심각도: 사용자 요청 경로에서 쿼리 수가 데이터 크기에 비례해 증가 = High, 관리 화면·저빈도 = Medium, 코드 정리 수준 = Low. 트랜잭션 원자성 누락은 성능이 아니라 정확성이므로 심각도를 올리고 audit-architecture에 통보한다.

## 4. 오탐 억제

- 프로젝트가 "합산으로 산출"하도록 정한 값에 "저장값 캐시" 제안은 금지. 대신 기간 필터·집계 쿼리·배치 조회를 제안한다.
- 관계 포함(include/join)이 있으면 N+1이 아니다. 루프 안 `await`가 실제 DB 호출인지(단순 계산 함수일 수 있음) 함수 정의를 열어 확인한다.
- 인덱스 누락은 실행 계획 없이 확정할 수 없다. "where 빈도 높은데 인덱스 없음"은 항상 확신도 "추정".

## 5. 교차 통보

| 발견 | 통보 대상 |
|------|----------|
| 헬퍼 미사용에서 온 재계산, 트랜잭션 원자성 누락 | audit-architecture |
| 권한 필터 없는 전량 조회, raw 쿼리 | audit-security |
| 미사용 무거운 import | audit-style |

SendMessage가 없는 환경에서는 발견 파일 "교차 통보" 절에 적는다.

## 6. 완료

`_workspace/00_tasks.md` 자기 행 `done`(대장이 없으면 생략) + 오케스트레이터에게 심각도별 수 보고.
