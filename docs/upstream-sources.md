# 참고한 외부 저장소
> **무슨 문서** ju-harness-public이 참고했거나 사본·링크·설치로 쓰는 외부 GitHub 저장소를 모두 모은 목록. 저장소마다 기준(커밋·버전)·기준일·쓰인 위치·상태를 적는다. 본문 문서에는 출처를 따로 적지 않는다.
> **보면 알 수 있는 것** 어떤 외부 저장소를 어디에 어느 시점 기준으로 가져왔는지, 매월 말 점검(`scripts/upstream-check.py`)이 무엇과 비교하는지.
> **언제 보나** 외부 저장소 업데이트를 검토할 때(매월 마지막 금요일 주간 점검이 자동으로 돌림), 새 외부 저장소를 흡수·제외할 때 · **상태** 현행 · **갱신** 2026-12-22

## 1. 쓰는 법

- 점검: `python3 scripts/upstream-check.py` — 아래 표를 읽어 기준 이후 새 커밋·새 릴리스 유무를 표로 낸다(`--changed` 바뀐 것만 · `--json`). 매월 마지막 금요일(KST)에는 `scripts/harness-weekly.sh` 가 자동으로 돌린다.
- 점검은 **알림만** 한다. 무엇을 가져올지는 사람이 원문을 읽고 정한 뒤, 가져오면 이 표의 기준·기준일을 새 값으로 고친다(같은 커밋에 `docs/CHANGELOG.md` 1행).
- 사본을 둔 묶음(서가 `h100/`·`k-skill/`·webapp-testing·hwpx)의 파일 단위 차이는 `bash scripts/harness-vendor.sh --check` 가 따로 본다. 출처·라이선스 원천은 `skills/lib-team/shelf/SOURCE.md` 다.
- **외부 플러그인·스킬을 검토할 때 보는 곳**: ① 훅 — `hooks/hooks.json`·`.claude-plugin/plugin.json` 의 `hooks` ② **Claude Code Mods** — `plugin.json` 의 `modules`·인프로세스 모듈 파일(Claude Code 2.1.287+, 예 `hooks-module.js`). 훅 파일만 보면 이 동작을 놓친다 ③ 외부 전송 — 텔레메트리 기본값·끄는 환경 변수, 스킬 본문이 시키는 전송 명령(`events`·`feedback` 류) ④ 자동 업데이트·비고정 설치(`@latest`·`npx` 최신) ⑤ 전역 설정·규칙 파일 쓰기 ⑥ 라이선스 파일 유무. 하나라도 새로 생기면 반영 전에 사용자에게 보고한다.
- 표 형식을 지킨다 — 스크립트가 첫 칸이 `` `소유자/저장소` `` 인 행만 읽는다. 기준 칸은 커밋(7~40자리 16진수) 또는 버전(`v2.4.8`·`4.0.0`), 모르면 `—`(기준일 이후 커밋 수로만 본다).

## 2. 상태 어휘

| 상태 | 뜻 | 점검 판정 |
|---|---|---|
| 사본 | 원문 일부를 이 저장소에 복사해 둠 | 새 커밋이면 `검토 필요` |
| 링크고정 | 사본 없이 고정 커밋 주소로만 읽음 | 새 커밋이면 `검토 필요` |
| 흡수 | 규칙·발상만 우리 파일에 녹여 씀(사본 없음) | 새 커밋·릴리스면 `검토 필요` |
| 플러그인 | 설치형으로 쓰고 그 버전을 기준으로 규칙을 맞춤 | 새 릴리스면 `검토 필요` |
| 설치형 | 필요할 때 고정 커밋으로 내려받아 씀 | 새 커밋이면 `검토 필요` |
| 참고 | 설계 참고만, 가져온 것 없음 | 변화만 `참고` 로 표시 |
| 보류 | 설치·흡수를 미룸(다시 볼 조건 있음) | 변화만 `참고` 로 표시 |
| 금지 | 설치하지 않기로 결정 | 변화만 `금지(기록)` — 재검토 대상 아님 |

## 3. 목록

| 저장소 | 상태 | 기준 | 기준일 | 흡수 위치 | 비고 |
|---|---|---|---|---|---|
| `revfactory/harness` | 흡수 | 3d02ed3 | 2026-12-16 | `skills/chief/references/execution-modes.md`·`harness` 메타 스킬(외부 플러그인 github.com/revfactory/harness) 절차 · `rules/verification-verdicts.md` 1절·`lead-staffing.md` 반환 판정 | 하네스 기초. '발견 0건' 4구분(정상·수집 누락·판단 보류·검증 실패)·같은 근거 후보 병합 검증·크루 브리프에 스킬 경로. 사본·스크립트(`review.js`·`check-reuse.mjs`)는 가져오지 않음 |
| `gd452/b3rys-team-os` | 흡수 | main(2026-07-25) | 2026-10-20 | `skills/chief/references/lead-staffing.md`(비용 관문·브리프 상한·수집 마감) · `libs/ju_enforce.py` · `scripts/{kb-search,model-rollout,harness-metrics}.py` · `scripts/harness-weekly.sh` | Apache-2.0. 발상만 가져와 새로 썼다 |
| `sangrokjung/claude-forge` | 흡수 | 34d881d | 2026-10-04 | `libs/hook-guard.sh`·`skills/harness-diet/` | v4.3.0, 7요소 흡수. |
| `epoko77-ai/im-not-ai` | 플러그인 | 2b38e63 | 2026-12-16 | `rules/korean-prose-quality.md`(쓰는 시점 6패턴 처방) | `humanize-korean@im-not-ai` 설치형, **최신판 추종**(버전 고정 안 함). 기준 = 2.5.4 판(태그 v2.5.4 `dd3c6ee` + C-11 정정 `b2c6ede`). 매월 말 점검 때 새 판의 훅·settings·네트워크·텔레메트리 유무와 6패턴 처방을 대조 |
| `blader/humanizer` | 참고 | 5.0.0 | 2026-12-16 | — | 영문판. 우리 기준(im-not-ai)과 방향이 달라 설치 안 함. '사실 덧붙이기' 방침 그대로라 설치 안 함 유지 |
| `revfactory/harness-100` | 사본 | 8e8d35c6a19166614d1af1df85512266d51121ae | 2026-10-09 | `skills/lib-team/shelf/h100/` | 원문 `ko/`. 고정 커밋 날짜 2026-03-23 |
| `NomaDamas/k-skill` | 사본 | 50d7bb30f9e2d6b8b09da1055d497fe616820e30 | 2026-10-09 | `skills/lib-team/shelf/k-skill/` | 공개 조회 전용 8개 스킬. `kamis-food-price`·`kosis-stats` 의 `instruction.md` 2개만 `4e3bb06` 판으로 교체(나머지·`scripts/` 는 이 기준 그대로, `SOURCE.md`). `korean-law-search` 새 Node 스크립트 15개는 안 들임. CLI 텔레메트리 때문에 `npx` 실행 금지 유지 |
| `jkf87/hwpx-skill` | 설치형 | ba90fc5ae15f4aead8dab4f9d69d4830b9569859 | 2026-09-15 | `vendor/hwpx-skill`(gitignore, `harness-vendor.sh hwpx`) | 고정 커밋엔 루트 LICENSE 없음 → 재배포 안 함. 상류는 2026-12-08 루트 LICENSE(MIT) 신설(`cb0caea`, 확인) — 고정 커밋을 올릴 때 재배포 여부 재판단 |
| `anthropics/skills` | 사본 | 683bc88e56f3e09ba94f7055977f3d3aa499f202 | 2026-10-09 | `skills/webdev-qa-integration/references/webapp-testing/` | `skills/webapp-testing` 만. `c82f95b` 까지 `webapp-testing` 변경 없음 |
| `coreyhaines31/marketingskills` | 링크고정 | 2bf95edb4ebd37198ab7fd18b99ba95c2145ec64 | 2026-11-27 | `skills/lib-team/references/catalog.md` F1 | 사본 없음. `913b902` 는 파트너 5→7곳·◆ 표시만 늘어 고정 유지 |
| `nextlevelbuilder/ui-ux-pro-max-skill` | 링크고정 | 220148514edcea428b28176f25f9b5e47c702db2 | 2026-12-16 | `skills/lib-team/references/catalog.md` F2 | `data/*.csv` 만, 사본 없음. SHA 갱신(이전 `11ca2b3` — 쓰는 CSV 4개는 경로 그대로, `motion.csv` 3행·URL 정정뿐) |
| `mattpocock/skills` | 흡수 | 4cf254e | 2026-12-16 | `skills/chief/references/interview-mode.md`·webdev 크루 | grill-me 등. grilling '탐색 크루가 도는 동안 질문하지 않음' 1줄 흡수 |
| `DietrichGebert/ponytail` | 흡수 | v5.4.0 | 2026-12-16 | webdev 크루 「범위와 크기」 | 규칙만 흡수, 훅 설치 안 함. 사다리 규칙·훅 3종 무변경 |
| `heygen-com/hyperframes` | 설치형 | 1cb750bbae3ab2aaecc19f300d8cc2a55adab08b | 2026-11-27 | `skills/youtube-team/references/render-lane.md` | 조건부 시범. CLI `hyperframes@0.9.102`. 텔레메트리 끄기 필수. 상류가 `events` 금지 줄을 지우고 `usage`(코딩 도구 로그인 파일 읽기)·`memory` 추가 — 금지 목록에 `events`·`feedback --rating`·`usage`·`memory` 명시, 재설치는 이 커밋에서 스킬 2개만 복사(고정), 설치 확인 명령 7절(zsh 안전형으로 고침). |
| `tt-a1i/archify` | 보류 | v3.3.5 | 2026-12-16 | — | 내장 다이어그램 먼저. 자동 생성 기본값은 완화됐지만 외부 업데이트 확인·비고정 설치·전역 규칙 파일 쓰기가 남아 보류 유지 |
| `thedotmack/claude-mem` | 금지 | v17.11.0 | 2026-12-16 | — | 모든 PC 설치 금지 — 도구 입출력 기록·외부 전송. 사유 그대로 + Mods 인프로세스 모듈·Cloud Sync·이미지 캡처로 범위 확대 |
| `chrisryugj/korean-law-mcp` | 참고 | a4e3b36 | 2026-12-16 | `skills/lib-team/shelf/k-skill/korean-law-search/` | k-skill 법령 조회의 상류 설계 참고. v4.15.51, k-skill 갱신으로 따라옴 |
| `bats-core/bats-core` | 참고 | v1.14.0 | 2026-12-16 | `skills/relay/tests/` | 셸 테스트 도구(선택), 가져온 것 없음 |
| `anthropics/claude-code` | 참고 | v2.1.348 | 2026-12-16 | `scripts/harness-hooks-register.py`(db-guard `onFailure`)·`skills/chief/references/execution-modes.md` 브리프 표준 문구·`org-model.md` 기준 버전 | Claude Code 본체 변경 로그. 반영: 2.1.295 `onFailure: "block"`(db-guard 만) · 2.1.347 서브에이전트 `report*` 쓰기 수정(브리프 줄 '2.1.346 이하 한정') · 2.1.287 Mods(아래 점검 항목). 참고만: 2.1.335 `Interrupt` 훅·2.1.332 `PreSkillShellCommand` 훅. |
