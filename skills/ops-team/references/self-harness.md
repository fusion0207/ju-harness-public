# 프로젝트 참조 — ju-harness-public (에이전트 하네스 자체 문서) · 운영 지원용
> **무슨 문서** 운영팀이 ju-harness-public 자체 문서를 점검할 때 쓰는 참조.
> **보면 알 수 있는 것** 하네스 문서의 독자, 실제 목록(역할 파일·스킬·훅) 뽑는 명령, 문서와 실제의 차이를 볼 점검 포인트, 금지 사항.
> **언제 보나** ops-team 이 하네스 문서 점검을 맡았을 때 · **상태** 현행 · **갱신** 2026-12-25

`ops-team` Phase 1이 대상을 `~/ju-harness-public`(또는 `~/.claude` 링크)로 판별했을 때 docs 레인에 넘기는 참조. 이 경우 "고객"은 사용자와 미래의 실장 세션이다. faq·support 레인은 보통 미가동(브리프에 "문서 점검만")이고, docs 레인이 하네스 문서가 **지금 조직과 같은지**를 본다.

## 0. 독자

| 독자 | 문서 | 기준 |
|---|---|---|
| 사용자(운영자) | `CLAUDE.md`(조직표·변경 이력), `README.md`, `docs/` | 200행 예산(`harness-diet`), 조직표 = 실제 `skills/`·`agents/` |
| 실장 세션(chief) | `skills/chief/SKILL.md`, `references/org-model.md`, `rules/*.md` | 라우팅 표 = 실제 팀 목록, 규칙 파일 경로 유효 |
| 팀 오케스트레이터 | 각 `skills/<team>/SKILL.md` | 에이전트 구성 표 = `agents/*.md` 실제 model·이름, 스킬 참조 = 실제 `skills/` 디렉터리 |

## 1. 실제 목록 뽑기 (D-2·D-3 차집합용)

```bash
ls ~/ju-harness-public/skills | sort                       # 스킬 실제 목록
ls ~/ju-harness-public/agents | sed 's/\.md$//' | sort      # 에이전트 실제 목록
grep -h "^model:" ~/ju-harness-public/agents/*.md | sort | uniq -c   # model 분포
grep -n "subagent_type\|^| [a-z]* | [a-z-]* | \(opus\|sonnet\|fable\)" ~/ju-harness-public/skills/*/SKILL.md   # 구성 표의 model
grep -o "~/ju-harness-public/[a-zA-Z0-9_./-]*" -r ~/ju-harness-public/skills ~/ju-harness-public/rules ~/ju-harness-public/CLAUDE.md | sort -u   # 참조 경로 → 존재 확인
bash ~/ju-harness-public/scripts/harness-verify.sh         # 구조 검사(필수 섹션·model·행 수)
python3 ~/ju-harness-public/skills/harness-diet/scripts/harness_diet_audit.py   # 상시 로드 예산
```

## 2. 점검 포인트

- **조직표 ↔ 실제**: `CLAUDE.md` 조직표와 chief §1 조직도·§2 라우팅 표에 팀이 빠지거나 남아 있지 않은가(D-2·D-3). 새 팀 추가 뒤 가장 자주 어긋나는 곳.
- **model 표기**: 오케스트레이터 구성 표의 model이 `agents/*.md`의 `model:`과 같은가(D-1).
- **경로**: `~/ju-harness-public/rules/…`, `scripts/…`, `references/…` 경로가 존재하는가(D-7).
- **첫 성공 경로(D-5)**: 새 맥에서 `git clone` → `bash scripts/harness-link-user.sh` → `claude --model fable --effort xhigh` → 첫 임무 "조사해줘"까지 README만 보고 도달하는가. 막힘(Agent Teams env·Codex 로그인·플러그인 설치·sandbox 제외 명령)이 README에 있는가.
- **변경 이력**: 최근 커밋이 `CLAUDE.md` 변경 이력에 반영됐는가(`git log --since` 대조).
- **harness-diet 예산**: CLAUDE.md 200행·규칙 8KB·총 100KB 초과 여부 — 초과면 블록 이동 제안(문장 압축 아님).

## 3. 금지

하네스 문서도 제자리 수정 금지 — `docs_patch/`에 diff 초안, 반영은 리더가 `~/ju-harness-public`에서 커밋(`git --no-optional-locks status`로 확인, `.git/index.lock` 남기지 않기). 파일 삭제는 사용자 승인 전 금지(이름 변경·보관 절 이동으로 대체).
