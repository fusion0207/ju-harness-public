# THIRD_PARTY_NOTICES
> **무슨 문서** 이 저장소에 담긴 외부 저장소 사본·흡수분의 출처와 라이선스 고지.
> **보면 알 수 있는 것** 외부 저장소별 관계·기준 커밋·위치, 사본 파일 목록과 라이선스 원문 위치.
> **언제 보나** 사본을 고치거나 재배포하기 전 · **상태** 현행 · **갱신** 2026-12-25

이 저장소는 아래 외부 저장소의 파일 일부를 사본으로 담거나, 설계·규칙을 참고했다. 사본에는 원 라이선스 조건이 계속 적용된다.

## 1. 외부 저장소 목록

| 저장소 | 관계 | 기준 | 위치 |
|---|---|---|---|
| https://github.com/revfactory/harness | 흡수 | 3d02ed3 | `skills/chief/references/execution-modes.md`·`harness` 메타 스킬 절차 · `rules/verification-verdicts.md` 1절·`lead-staffing.md` 반환 판정 |
| https://github.com/gd452/b3rys-team-os | 흡수 | main(2026-07-25) | `skills/chief/references/lead-staffing.md`(비용 관문·브리프 상한·수집 마감) · `libs/ju_enforce.py` · `scripts/{kb-search,model-rollout,harness-metrics}.py` · `scripts/harness-weekly.sh` |
| https://github.com/sangrokjung/claude-forge | 흡수 | 34d881d | `libs/hook-guard.sh`·`skills/harness-diet/` |
| https://github.com/epoko77-ai/im-not-ai | 플러그인 | 2b38e63 | `rules/korean-prose-quality.md`(쓰는 시점 6패턴 처방) |
| https://github.com/revfactory/harness-100 | 사본 | 8e8d35c6a19166614d1af1df85512266d51121ae | `skills/lib-team/shelf/h100/` |
| https://github.com/NomaDamas/k-skill | 사본 | 50d7bb30f9e2d6b8b09da1055d497fe616820e30 | `skills/lib-team/shelf/k-skill/` |
| https://github.com/jkf87/hwpx-skill | 설치형 | ba90fc5ae15f4aead8dab4f9d69d4830b9569859 | `vendor/hwpx-skill`(gitignore, `harness-vendor.sh hwpx`) |
| https://github.com/anthropics/skills | 사본 | 683bc88e56f3e09ba94f7055977f3d3aa499f202 | `skills/webdev-qa-integration/references/webapp-testing/` |
| https://github.com/coreyhaines31/marketingskills | 링크고정 | 2bf95edb4ebd37198ab7fd18b99ba95c2145ec64 | `skills/lib-team/references/catalog.md` F1 |
| https://github.com/nextlevelbuilder/ui-ux-pro-max-skill | 링크고정 | 220148514edcea428b28176f25f9b5e47c702db2 | `skills/lib-team/references/catalog.md` F2 |
| https://github.com/mattpocock/skills | 흡수 | 4cf254e | `skills/chief/references/interview-mode.md`·webdev 크루 |
| https://github.com/DietrichGebert/ponytail | 흡수 | v5.4.0 | webdev 크루 「범위와 크기」 |
| https://github.com/heygen-com/hyperframes | 설치형 | 1cb750bbae3ab2aaecc19f300d8cc2a55adab08b | `skills/youtube-team/references/render-lane.md` |

## 2. 사본·개작 파일

| 출처 | 라이선스 | 파일 |
|---|---|---|
| https://github.com/sangrokjung/claude-forge | MIT | `hooks/loop-detection.sh` · `hooks/post-compact-restore.sh` · `hooks/pre-compact-snapshot.sh` · `hooks/session-time-report.sh` · `libs/hook-guard.sh` · `rules/task-grade-routing.md` · `rules/verification-verdicts.md` · `skills/chief/references/tools.md` · `skills/harness-diet/SKILL.md` · `skills/harness-diet/hooks/rules-budget-guard.sh` · `skills/harness-diet/references/methodology.md` · `skills/harness-diet/scripts/harness_diet_audit.py` · `skills/harness-diet/scripts/preservation_check.py` · `skills/relay/SKILL.md` · `skills/relay/references/next-prompt-spec.md` · `skills/relay/scripts/relay-build-focus.sh` · `skills/relay/scripts/relay-collect.sh` · `skills/relay/scripts/relay-lib.sh` · `skills/relay/scripts/relay-write-baton.sh` |

폴더째 담은 사본(바꾼 것은 파일·폴더 이름뿐, 상세 `skills/lib-team/shelf/SOURCE.md`)

| 폴더 | 출처 | 라이선스 |
|---|---|---|
| `skills/datapipe-team/references/h100/` | https://github.com/revfactory/harness-100 | Apache-2.0 |
| `skills/lib-team/shelf/h100/` | https://github.com/revfactory/harness-100 | Apache-2.0 |
| `skills/lib-team/shelf/k-skill/` | https://github.com/NomaDamas/k-skill | MIT |
| `skills/ops-team/references/h100/` | https://github.com/revfactory/harness-100 | Apache-2.0 |
| `skills/strategy-team/references/h100/` | https://github.com/revfactory/harness-100 | Apache-2.0 |
| `skills/webdev-pipeline/references/h100/` | https://github.com/revfactory/harness-100 | Apache-2.0 |
| `skills/webdev-qa-integration/references/webapp-testing/` | https://github.com/anthropics/skills | Apache-2.0 |

## 3. 라이선스 원문

- `LICENSES/claude-forge-MIT.txt`
- `skills/datapipe-team/references/h100/LICENSE`
- `skills/lib-team/shelf/h100/LICENSE`
- `skills/lib-team/shelf/k-skill/LICENSE`
- `skills/ops-team/references/h100/LICENSE`
- `skills/strategy-team/references/h100/LICENSE`
- `skills/webdev-pipeline/references/h100/LICENSE`
- `skills/webdev-qa-integration/references/webapp-testing/LICENSE.txt`

설치형(`vendor/`, 내려받아 쓰는 것)과 플러그인은 이 저장소에 들어 있지 않다 — 각 원 저장소의 라이선스를 따른다.
