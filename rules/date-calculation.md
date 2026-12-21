# 날짜·시간 계산 (상시 규칙, ~/.claude/rules 링크)

- 날짜·요일·기간·D-day·말일·영업일·나이·만기·정산 주기는 **머리로 계산하지 않는다.** 반드시 도구로 계산하고 결과를 인용한다.
- 기준 시간대는 **한국시간(Asia/Seoul, KST)**. 시스템 개발·스케줄·로그·보고서 날짜 모두 같다.
- 현재: `TZ=Asia/Seoul date '+%Y-%m-%d %a %H:%M %Z'`
- 계산: `python3 -c "from datetime import date,timedelta; from zoneinfo import ZoneInfo; ..."` (macOS·Linux 공통 — `date -d`/`date -v` 차이를 피한다)
- 영업일·공휴일: 한국 공휴일(대체공휴일 포함)은 추정 금지 — 공공데이터(특일 정보 API) 또는 사용자 확인. 확인 못 하면 "공휴일 미반영" 표기.
- 코드: 타임존 없는 datetime 금지(`datetime.now(ZoneInfo("Asia/Seoul"))`, JS 는 `Intl`/`date-fns-tz`), DB 저장은 timestamptz.
- DB: 시각 칸은 `timestamptz`(Prisma `@db.Timestamptz(3)`)·날짜만 의미 있는 칸은 `date`(`@db.Date`), DB 기본 시간대 `ALTER DATABASE … SET timezone='Asia/Seoul'`. 칸 타입 변경은 `prisma migrate diff` 가 만든 SQL(USING 절이 없으면 세션 시간대만큼 어긋난다)을 쓰지 않고 손으로 `USING <칸> AT TIME ZONE '<저장 기준>'` 을 적는다. 새 표·칸도 `timestamp without time zone` 금지.
- 상대 표현("지난주", "이번 분기", "다음 달 말")은 절대 날짜로 바꿔 함께 적는다. 예: 다음 달 말.
