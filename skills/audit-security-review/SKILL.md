---
name: audit-security-review
description: "대상 프로젝트 코드의 보안 감사 절차. 프로젝트의 인증 게이트 구조(미들웨어/proxy·레이아웃 게이트·세션 헬퍼)를 먼저 파악해 진입점 게이트 표를 만들고, 게이트를 거치지 않는 진입점, 소유권(IDOR), 입력 검증, 비밀값·개인정보 노출, raw 쿼리 결합, SSRF/XSS, 감사로그 누락을 점검해 발견 파일을 만든다. audit-security 에이전트가 사용. '보안 취약점 점검', '권한 게이트 확인', '이 액션을 다른 사용자가 호출 가능한지' 요청 시에도 사용. 범용 취약점 스캔은 security-review 스킬(있을 때)."
---

# 보안 감사 절차

원칙은 하나다: **페이지 경로를 막는 게이트는 페이지 요청만 막는다.** 그 게이트를 거치지 않는 진입점(서버 함수 직접 호출, API 핸들러, 매처 밖 경로, 공개 페이지)이 뚫리는 지점이다. 감사는 진입점 목록을 만들고 하나씩 게이트를 확인하는 방식으로 한다.

## 0. 게이트 구조 파악

착수 전 `_workspace/00_project.md`와 프로젝트 참조 파일에서 다음을 읽는다. 없으면 코드에서 찾아 발견 파일 상단 "게이트 구조" 절에 적는다(이후 감사의 기준이 되므로 생략하지 않는다).

| 항목 | 찾는 법 |
|------|--------|
| 전역 게이트(미들웨어/proxy)와 matcher | `middleware.*`, `proxy.*`, 프레임워크 라우터 가드 |
| 영역·레이아웃 게이트 | 영역별 `layout.*`, 라우트 그룹 가드, 데코레이터 |
| 세션·역할 헬퍼 시그니처 | `auth`/`session`/`rbac`/`permission` 모듈 |
| 역할 모델과 소유권 키 | 역할 enum, 세션에 실리는 소유 id(테넌트·매장·거래처 등) |
| 대리 로그인·관리 기능 | `impersonate`/`sudo`/`switch` 검색 |

## 1. 범위와 진입점 목록

범위 파일(diff/경로/목록, `audit-architecture-review` 1절과 동일)에서 진입점을 추린다.

```bash
# 서버 함수 (React 서버 액션 계열)
grep -rln "\"use server\"" <범위파일들>; grep -rn "^export async function" <서버함수 파일들>
# API 핸들러
git ls-files '<api 디렉토리>/**/route.*' '<api 디렉토리>/**/*.controller.*'
# 게이트 헬퍼 시그니처
grep -n "export" <인증 모듈> <권한 모듈>
```

각 진입점에 대해 표를 만든다: `진입점 | 세션 확인 | 역할 확인 | 소유권 확인 | 입력 검증 | 감사로그`.

## 2. 근거 수집

```bash
# 게이트 호출 유무 (헬퍼명은 0절에서 확인한 것)
grep -n "<세션헬퍼>\|<역할헬퍼>\|<권한헬퍼>" <파일>
# IDOR 후보: id를 받아 소유권 필터 없이 조회/변경
grep -n "findUnique\|findFirst\|update(\|delete(" <파일> | grep -v "<소유권키>\|session"
# raw 쿼리 문자열 결합
grep -rn "queryRawUnsafe\|executeRawUnsafe\|queryRaw\`.*\${\|\.raw(\`.*\${" src
# 클라이언트 번들의 환경변수·비밀
grep -rn "process\.env\." src --include='*.tsx' --include='*.jsx' | grep -v "<공개 접두사>"
# 위험 HTML·외부 URL
grep -rn "dangerouslySetInnerHTML\|innerHTML =" src
grep -rn "fetch(\s*[a-zA-Z_]*[uU]rl\|fetch(\`" <서버 코드>
# 감사로그
grep -n "<감사로그 헬퍼>" <마스터·정산·권한 변경 파일>
```

체크리스트 상세는 `references/checklist.md`. 프로젝트 전용 grep 모음은 프로젝트 참조 파일.

## 3. 발견 항목 형식

`_workspace/02_audit-security_findings.md`:

```markdown
# 보안 감사 발견 — {slug} ({YYYY-MM-DD})
범위: … / 진입점 N개 (서버 함수 a, 핸들러 b, 페이지 c)

## 게이트 구조
(0절 결과: 전역 게이트·영역 게이트·헬퍼·역할·소유권 키)

## 진입점 게이트 표
| 진입점 | 세션 | 역할 | 소유권 | 입력검증 | 감사로그 |
|---|---|---|---|---|---|
| <영역>/orders/actions.ts:submitOrder | ✓ | <역할> | ✗ | 부분 | - |

## SEC-01 [Critical] 주문 취소 액션이 다른 소유자의 주문을 id만으로 취소
- 위치: src/app/<영역>/orders/actions.ts:88-104
- 유형: gate | idor | input | secret | query | ssrf-xss | audit-log
- 설명: `cancelOrder(orderId)`가 세션의 소유권 키와 대상의 소유권 키를 대조하지 않는다.
- 근거: 88행 `update({ where: { id } })`. 상위 게이트는 역할만 확인(…layout.tsx:12), 소유권은 확인하지 않음. 서버 함수는 직접 호출 가능.
- 도달 가능성: 로그인한 임의 계정 → 외부 도달 가능
- 수정 제안: where에 소유권 키 추가 또는 조회 후 대조 + 403.
- 확신도: 확인
- 교차: PERF/ARC 통보 여부

## 교차 통보
(단독 모드: 대상 영역·위치·요지)
```

심각도: 인증 없이 도달 = Critical, 로그인 후 타 소유자·타 역할 데이터 = High, 검증 누락으로 잘못된 데이터 저장 = Medium, 로그·정보성 = Low. **도달 가능성**을 반드시 적는다. 병합자가 이 값으로 재조정한다.

## 4. 오탐 억제

- 상위 게이트를 통과한 **페이지 렌더**는 안전하다. 그러나 같은 파일의 **서버 함수**는 별개 진입점이다. 둘을 구분해서 쓴다.
- 대리 로그인·관리자 우회는 의도된 기능일 수 있다. 권한 제한과 감사로그 여부만 본다.
- 공개 접두사 환경변수는 공개가 의도다. 비밀값이 그 접두사로 들어간 경우만 지적한다.
- 운영 서버·DB에 요청을 보내 검증하지 않는다. 코드 근거로만 판단하고 재현 절차는 "로컬 개발 환경 기준"으로 적는다.

## 5. 교차 통보

| 발견 | 통보 대상 |
|------|----------|
| raw 쿼리·전량 조회(권한 필터 없음) | audit-performance |
| 권한 검사가 공용 모듈 없이 페이지마다 복붙 | audit-architecture |
| 미사용 권한 함수·오래된 역할 문자열 | audit-style |

SendMessage가 없는 환경에서는 발견 파일 "교차 통보" 절에 적는다.

## 6. 완료

`_workspace/00_tasks.md` 자기 행 `done`(대장이 없으면 생략) + 오케스트레이터에게 심각도별 수와 진입점 표 요약 보고.
