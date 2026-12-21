---
name: audit-db-review
description: "종합 코드 감사 팀의 DB 분석 절차(선택 레인). 개발·테스트 DB에 읽기 전용으로 접속해 범위 코드의 쿼리를 EXPLAIN(ANALYZE, BUFFERS)로 실측하고, 스캔 방식·추정/실제 행수·인덱스 사용·스키마 인덱스 대조·통계 신선도를 근거로 성능 감사의 '추정' 인덱스 항목을 확정/기각하는 발견 파일을 만든다. audit-db 에이전트가 사용. 'EXPLAIN 돌려봐', '인덱스 진짜 필요한지', '쿼리 실행 계획 봐줘', 'DB 느린 이유' 요청 시에도 사용."
---

# DB 분석 절차

성능 감사는 코드 패턴으로 병목을 **추정**한다. 이 절차는 그 추정을 DB에 물어 **확정**한다. 대신 지켜야 할 선이 하나 더 있다 — 개발·테스트 DB에 읽기 전용으로만 들어간다. 운영 DB는 보지 않고, 어떤 것도 만들거나 바꾸지 않는다.

## 1. 안전 확인 (접속 전 — 하나라도 실패면 레인 종료)

```bash
# 접속 문자열 출처: 환경 변수 이름이 개발/테스트용인가
env | grep -i "DATABASE_URL" | sed 's/=.*//'        # 값은 출력하지 않는다
# 호스트·DB명에 운영 흔적(prod, live, main-db, 실제 서비스 도메인)이 없는가
python3 -c "import os,urllib.parse as u; p=u.urlparse(os.environ['DATABASE_URL_DEV']); print(p.hostname, p.path)"
# 읽기 전용 세션 (PostgreSQL)
psql "$DATABASE_URL_DEV" -c "SET default_transaction_read_only = on; SHOW default_transaction_read_only;"
```
읽기 전용 계정이 있으면 그 계정을 쓴다. `00_project.md`에 접속 정보 위치가 없으면 코드(`prisma/schema.prisma` datasource, `.env.example`)에서 변수 이름만 찾고, 값이 없으면 "미실측(접속 정보 없음)".

## 2. 쿼리 수집

1. perf가 보낸 확인 요청 목록(PERF-NN ↔ 쿼리 위치)을 먼저.
2. 범위 코드의 ORM 호출을 SQL로 옮긴다: Prisma면 `DEBUG="prisma:query"` 또는 `log: ['query']`로 개발 서버·테스트를 1회 돌려 로그를 얻는 게 가장 정확하고, 안 되면 `findMany({ where, orderBy, include, take })`를 손으로 변환해 "변환 쿼리(근사)" 표기.
3. raw 쿼리(`$queryRaw`, SQL 파일)는 원문 그대로. 파라미터는 대표값(존재하는 id)으로 채운다.

## 3. 실측

```sql
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) <SELECT …>;       -- 읽기 쿼리만 ANALYZE
EXPLAIN <UPDATE/DELETE …>;                                  -- 쓰기 쿼리는 실행 없이 계획만
SET enable_seqscan = off; EXPLAIN (ANALYZE) <…>; RESET enable_seqscan;   -- 데이터 적을 때 인덱스 사용 가능성 보조 확인
SELECT relname, n_live_tup, last_analyze, last_autoanalyze FROM pg_stat_user_tables WHERE relname IN (…);
SELECT indexrelname, idx_scan FROM pg_stat_user_indexes WHERE relname IN (…);   -- 미사용 인덱스(개발 DB라 참고용)
```
계획 원문은 `_workspace/db_plans/<DB-NN>.txt`에 저장하고 발견에는 요약(스캔 방식·추정/실제 행수·시간·버퍼)만.

## 4. 스키마 대조

- where·join·order by에 쓰인 컬럼 조합(perf 발견·코드 grep) vs `prisma/schema.prisma`의 `@@index/@@unique`, 또는 `\d <table>`.
- 복합 인덱스는 컬럼 순서(선택도 높은 것·등호 조건 먼저)까지 본다. 중복(접두사가 같은 인덱스)·미사용 후보도 적는다.
- 외래키 컬럼에 인덱스가 없는 경우(PostgreSQL은 자동 생성 안 함)를 따로 표시.

## 5. 발견 형식

`_workspace/02_audit-db_findings.md`:

```markdown
# DB 분석 발견 — {slug} ({YYYY-MM-DD})
접속: {호스트/DB명 — 개발} · 읽기 전용 세션 확인 · 데이터 규모: {주요 테이블 행수} · 통계: last_analyze {…}

## DB-01 [High · 확정] Order(storeId, date, status) 조회가 Seq Scan — PERF-03 확정
- 쿼리: src/app/admin/orders/page.tsx:41 (`findMany where storeId,date,status orderBy date`) → 변환 쿼리 db_plans/DB-01.txt
- 계획: Seq Scan on orders (actual rows 48,210, est 50,000) → Sort; 312ms, shared read 9,840
- 스키마: `Order`에 `@@index([storeId])`만 있음. 복합 (storeId, date, status) 없음
- 판정: PERF-03 확정. 개발 DB 48k행 실측이며 운영(월 수천 라인 누적) 가정에서도 같은 방향
- 제안(수정하지 않음): `@@index([storeId, date, status])` 추가 — additive 마이그레이션 조건
- 확신도: 확정(실측) | 조건부(데이터 부족)
- 교차: → perf(PERF-03), → arch(복합키 설계면)

## 인덱스 대조표
| 테이블 | 조회 컬럼 조합 | 기존 인덱스 | 판정 |
## 미실측 항목과 사유
## 교차 통보
```

판정 어휘: **확정**(실측으로 perf 추정 지지) / **기각**(실측에서 문제 없음 — 이유: 인덱스 이미 사용·행수 작음·조건 선택도) / **조건부**(개발 데이터 부족·통계 오래됨). 심각도는 perf 기준을 따르되 실측으로 한 단계 조정 가능.

## 6. 금지

운영 DB 접속 · DDL/DML 실행 · `ANALYZE`/`VACUUM` · 접속 문자열·비밀번호를 산출에 기록 · 범위 밖 테이블 탐색 · 개인정보 컬럼 값 출력(계획에 값이 찍히면 마스킹).

## 7. 교차 통보

| 발견 | 통보 대상 |
|------|----------|
| PERF-NN 판정(확정/기각/조건부) | audit-performance |
| 전량 조회·권한 필터 없는 쿼리 실측 | audit-security |
| 복합 인덱스 설계·외래키 누락(설계 문제) | audit-architecture |

## 8. 완료

`_workspace/00_tasks.md` 자기 행 `done` + 오케스트레이터에게 실측 수·확정/기각/조건부 수·인덱스 누락/중복/미사용 수·미실측 사유 보고. 세션의 읽기 전용 설정을 끄지 않고 그대로 종료한다.
