---
name: audit-style-review
description: "대상 프로젝트 코드의 스타일·관례 감사 절차. 프로젝트의 lint·타입체크 명령을 읽기 전용 실행해 범위로 필터·해석하고, any·캐스팅 남용, 명명 규칙·파일 배치 관례(프로젝트 문서 대조), UI 문구 일관성, 죽은 코드, 불필요한 복잡성을 점검해 발견 파일을 만든다. audit-style 에이전트가 사용. '코드 스타일 점검', 'lint 결과 정리', '문구 통일 안 된 곳', '명명 규칙 어긴 곳' 요청 시에도 사용. 단순화 적용은 /simplify(있을 때)."
---

# 스타일 감사 절차

취향으로 지적하지 않는다. **도구 출력 또는 프로젝트 문서**를 근거로 든다. 도구가 잡는 것은 도구 출력을 인용하고, 도구가 못 잡는 것(문구·명명·구조)만 사람 판단으로 적되 규칙 문서를 인용한다. 착수 전 `_workspace/00_project.md`와 프로젝트 참조 파일에서 도구 명령·명명 규칙 문서·UI 언어를 읽는다. 없으면 `package.json` scripts(`lint`, `typecheck`, `test`)와 저장소 문서에서 찾고 그 사실을 적는다.

## 1. 도구 실행 (읽기 전용)

범위 파일 목록은 `_workspace/tools/files.txt`(한 줄에 파일 하나)로 두고, 도구 출력도 `_workspace/tools/`에 남긴다(`/tmp`는 세션 간 유실되고 감사 추적이 안 된다). zsh는 따옴표 없는 변수를 단어 분리하지 않고 글롭 불일치를 오류로 내므로, 파일 목록은 `xargs`로 넘기고 글롭 패턴은 항상 따옴표로 감싼다.

```bash
T=_workspace/tools; mkdir -p "$T"
git diff --name-only "$BASE" HEAD -- '*.ts' '*.tsx' '*.js' '*.jsx' > "$T/files.txt"   # 커밋 범위만. 미커밋 변경은 00_input.md에 별도 표기
<타입체크 명령> > "$T/tsc.txt" 2>&1; grep -F -f "$T/files.txt" "$T/tsc.txt" || true
xargs <lint 명령> < "$T/files.txt" > "$T/lint.txt" 2>&1 || true      # --fix 금지
# 타입 우회
xargs grep -n ": any\|as any\|as unknown as\|@ts-ignore\|@ts-expect-error\|eslint-disable" < "$T/files.txt"
```

`--fix`를 쓰지 않는다. 파일을 수정하지 않는다. 이유: 감사자는 발견만 하고, 수정은 사용자가 요청한 범위에서 별도로 한다. 저장소가 없는 단독 모드에서는 이 절을 "미실행"으로 표시하고 정적 검토만 한다.

## 2. 규칙 문서 대조

| 항목 | 근거 |
|------|------|
| DB 물리명·컬럼 명명 | 프로젝트 명명 규칙 문서(있으면) + 스키마 파일의 매핑 grep |
| 파일 배치(진입점/액션/핸들러, 공용 로직 위치) | 프로젝트 아키텍처 문서 또는 코드베이스 다수 관례 |
| 공용 상수·포맷 헬퍼 | grep으로 하드코딩 대조 |
| UI 문구 | 같은 개념의 표현 목록을 grep으로 수집해 표로 비교 (프로젝트 UI 언어 기준) |

```bash
# 문구 일관성 예: 같은 개념 후보 표현 수집
grep -rhno ">[^<]*\(<표현1>\|<표현2>\|<표현3>\)[^<]*<" <UI 디렉토리> --include='*.tsx' | sort | uniq -c | sort -rn
# 프로젝트 UI 언어 외 문구 노출 (예: 한국어 UI에서 영어 4자 이상)
grep -rn ">[A-Za-z ]\{4,\}<" <UI 디렉토리> --include='*.tsx' | grep -v "className\|<허용 단위·약어>"
# 죽은 export
while read -r f; do for s in $(grep -o "^export \(function\|const\|type\|interface\) [a-zA-Z_]*" "$f" | awk '{print $3}'); do c=$(grep -rlw "$s" src | grep -v "^$f$" | wc -l); [ "$c" = 0 ] && echo "$f: $s 미사용"; done; done < _workspace/tools/files.txt
```

체크리스트 상세는 `references/checklist.md`. 프로젝트 전용 규칙(접두사·허용 약어·문구 예)은 프로젝트 참조 파일.

## 3. 발견 항목 형식

`_workspace/02_audit-style_findings.md`:

```markdown
# 스타일 감사 발견 — {slug} ({YYYY-MM-DD})
범위: … / 타입체크 오류 N / lint 오류 N 경고 M (범위 내) / 도구: 실행|미실행

## STY-01 [High] API 응답을 `as any`로 캐스팅해 필드명 불일치가 런타임까지 감춰짐
- 위치: src/app/admin/orders/OrderTable.tsx:31
- 유형: lint | tsc | typing | naming | i18n | structure | complexity | dead-code
- 설명: `const rows = data as any` 뒤에 `row.storeName` 접근. API는 `store.name`을 반환.
- 근거: 타입체크는 통과(캐스팅). lint 경고 `@typescript-eslint/no-explicit-any` _workspace/tools/lint.txt:12.
- 수정 제안: 응답 타입 정의 후 캐스팅 제거.
- 확신도: 확인
- 교차: ARC 통보함(경계 타입)

## 교차 통보
(단독 모드: 대상 영역·위치·요지)

## 부록: 도구 출력 요약
- 타입체크: (범위 내 오류 원문 N줄)
- lint: (범위 내 오류·경고 원문)
```

심각도: 타입 우회가 데이터 경계(API·폼·DB)에 있어 런타임 오류 가능 = High, lint 오류·규칙 문서 위반 = Medium, 경고·문구·복잡성 = Low.

## 4. 오탐 억제

- lint/타입체크 출력은 **범위 파일**로 필터한 것만 발견으로 쓴다. 범위 밖 오류는 "참고"에 건수만.
- `eslint-disable`는 사유 주석이 있으면 지적하지 않는다.
- 복잡성은 "한 번 쓰는 추상화", "옵션 5개 이상인데 호출부는 1가지"처럼 구체 기준을 적을 수 있을 때만 지적한다. 리팩터를 지시하지 않는다.
- UI 문구는 동일 개념 확인이 필요하다. 이름이 비슷해도 다른 개념(프로젝트 참조 파일의 예)은 통일 대상이 아니다.

## 5. 교차 통보

| 발견 | 통보 대상 |
|------|----------|
| 데이터 경계의 `as any`, 규칙과 다른 모듈 위치 | audit-architecture |
| 미사용 권한 함수, 오래된 역할 문자열 | audit-security |
| 클라이언트 파일의 무거운 미사용 import | audit-performance |

SendMessage가 없는 환경에서는 발견 파일 "교차 통보" 절에 적는다.

## 6. 완료

`_workspace/00_tasks.md` 자기 행 `done`(대장이 없으면 생략) + 오케스트레이터에게 도구 오류 수와 심각도별 발견 수 보고.
