# ju-harness-public 조직표 (자동 생성 — `python3 scripts/harness-org.py`, 손으로 고치지 않는다)
> **무슨 문서** agents/·skills/ 머리말(frontmatter)에서 생성한 조직표. 스킬과 역할 파일 전체 목록이다.
> **보면 알 수 있는 것** 어떤 실장·팀·하위 스킬이 있고 역할 파일마다 model·effort·tools 가 무엇인지, 전체 합계와 model 분포.
> **언제 보나** 소환할 subagent_type 이나 자리별 모델을 확인할 때 · **상태** 현행 · **갱신** 2026-12-25

## 스킬 (실장 + 오케스트레이터 팀)

| 조직 | 스킬 | 한 줄 | SKILL.md | references |
|---|---|---|---|---|
| 실장 | `chief` | 실장 | 171행 / 28KB | 8 |
| 팀 | `research-team` | 다각도 리서치 오케스트레이터 | 232행 / 23KB | 1 |
| 팀 | `webdev-pipeline` | 풀스택 웹개발 오케스트레이터 | 228행 / 26KB | 4 |
| 팀 | `audit-team` | 종합 코드 감사 오케스트레이터 | 226행 / 25KB | 1 |
| 팀 | `datapipe-team` | 데이터 파이프라인 설계 오케스트레이터 | 244행 / 26KB | 7 |
| 팀 | `campaign-team` | 마케팅 캠페인 오케스트레이터 | 233행 / 20KB | 1 |
| 팀 | `strategy-team` | 사업전략 오케스트레이터 | 222행 / 23KB | 16 |
| 팀 | `design-team` | 디자인 UX·UI 오케스트레이터 | 244행 / 21KB | 1 |
| 팀 | `youtube-team` | 유튜브 콘텐츠 오케스트레이터(감독자 패턴) | 244행 / 24KB | 2 |
| 팀 | `cost-team` | 원가 감시 오케스트레이터(활성) | 215행 / 23KB | 1 |
| 팀 | `ops-team` | 운영 지원 오케스트레이터(활성) | 215행 / 23KB | 14 |
| 팀 | `lib-team` | 서가팀 | 148행 / 15KB | 2 |
| 하위 스킬 | `audit-architecture-review` | 대상 프로젝트 코드의 아키텍처 감사 절차 | 90행 / 6KB | 1 |
| 하위 스킬 | `audit-db-review` | 종합 코드 감사 팀의 DB 분석 절차(선택 레인) | 85행 / 5KB | 1 |
| 하위 스킬 | `audit-performance-review` | 대상 프로젝트 코드의 성능 감사 절차 | 80행 / 4KB | 1 |
| 하위 스킬 | `audit-report-merge` | 종합 코드 감사의 4개 발견 파일(아키텍처·보안·성능·스타일)을 하나의 audit-report.md로 병합하는 절차 | 85행 / 4KB | 0 |
| 하위 스킬 | `audit-security-review` | 대상 프로젝트 코드의 보안 감사 절차 | 109행 / 5KB | 1 |
| 하위 스킬 | `audit-style-review` | 대상 프로젝트 코드의 스타일·관례 감사 절차 | 92행 / 5KB | 1 |
| 하위 스킬 | `campaign-ab-test-plan` | 캠페인 A/B 테스트 계획 수립 절차 | 79행 / 3KB | 0 |
| 하위 스킬 | `campaign-copywriting` | 광고 카피 작성 절차 | 92행 / 5KB | 0 |
| 하위 스킬 | `campaign-market-research` | 마케팅 캠페인용 타겟 시장 조사 절차 | 84행 / 4KB | 0 |
| 하위 스킬 | `campaign-quality-review` | 캠페인 산출물(카피·비주얼 컨셉·A/B 테스트 계획)의 반복 품질 리뷰 절차 | 76행 / 4KB | 1 |
| 하위 스킬 | `campaign-visual-concept` | 캠페인 비주얼 컨셉 설계 절차 | 81행 / 4KB | 0 |
| 하위 스킬 | `cost-leak-audit` | 원가 감시 팀의 코드·규칙 층 누수 감사 절차 | 81행 / 5KB | 0 |
| 하위 스킬 | `cost-ledger-reconcile` | 원가 감시 팀의 장부 대조 절차 | 66행 / 4KB | 0 |
| 하위 스킬 | `cost-margin-analysis` | 원가 감시 팀의 마진 구조·단위경제·추세 분석 절차 | 67행 / 4KB | 0 |
| 하위 스킬 | `cost-report-merge` | 원가 감시 팀의 검산·병합 절차 | 72행 / 4KB | 0 |
| 하위 스킬 | `datapipe-etl-design` | 데이터 파이프라인 ETL(추출·변환·적재) 로직 설계 절차 | 76행 / 5KB | 0 |
| 하위 스킬 | `datapipe-lead` | 데이터 파이프라인 설계 팀장(datapipe-lead-build·datapipe-lead-quality) 공용 절차 | 98행 / 6KB | 0 |
| 하위 스킬 | `datapipe-monitoring-setup` | 데이터 파이프라인 모니터링 설정 설계 절차 | 75행 / 4KB | 0 |
| 하위 스킬 | `datapipe-schema-design` | 데이터 파이프라인 타깃/소스 스키마 설계 절차 | 72행 / 5KB | 0 |
| 하위 스킬 | `datapipe-validation-rules` | 데이터 파이프라인 검증 규칙 설계 절차 | 65행 / 4KB | 0 |
| 하위 스킬 | `design-critique` | 디자인 크리틱 절차 | 48행 / 2KB | 1 |
| 하위 스킬 | `design-direction` | 디자인 크리에이티브 디렉션 작성 절차 | 48행 / 4KB | 0 |
| 하위 스킬 | `design-mobile-ui` | 모바일 앱 UI 제작 절차 | 34행 / 2KB | 1 |
| 하위 스킬 | `design-print` | 출력물 디자인 절차 | 37행 / 2KB | 1 |
| 하위 스킬 | `design-product-package` | 상품·패키지 디자인 절차 | 39행 / 2KB | 0 |
| 하위 스킬 | `design-promo` | 게시물·프로모션 디자인 절차 | 35행 / 2KB | 1 |
| 하위 스킬 | `design-service-ux` | 서비스 디자인·UX 아키텍처 절차 | 38행 / 2KB | 0 |
| 하위 스킬 | `design-ux-research` | 디자인용 UX 리서치 절차 | 41행 / 2KB | 0 |
| 하위 스킬 | `design-web-ui` | 웹 UI·디자인 시스템 제작 절차 | 38행 / 2KB | 0 |
| 도구 | `handoff` | 세션 인수인계 | 94행 / 10KB | 0 |
| 도구 | `harness-diet` | Measure and shrink the always-loaded context of a Claude Code harness … | 125행 / 7KB | 1 |
| 하위 스킬 | `ops-docs-review` | 운영팀 문서 점검·갱신 절차 | 71행 / 5KB | 0 |
| 하위 스킬 | `ops-faq-analysis` | 운영팀 FAQ 분석 절차 | 66행 / 4KB | 0 |
| 하위 스킬 | `ops-kb-merge` | 운영팀 통합·검증 절차 | 72행 / 4KB | 0 |
| 하위 스킬 | `ops-support-response` | 운영팀 고객대응 절차 | 48행 / 4KB | 0 |
| 도구 | `relay` | 세션 릴레이 | 107행 / 6KB | 1 |
| 하위 스킬 | `research-academic-search` | 리서치 팀의 학술 자료 조사 절차 | 107행 / 6KB | 0 |
| 하위 스킬 | `research-community-scan` | 리서치 팀의 커뮤니티·대중 반응 조사 절차 | 98행 / 6KB | 0 |
| 하위 스킬 | `research-cross-verify` | 리서치 팀의 교차 검증 절차 | 113행 / 6KB | 0 |
| 하위 스킬 | `research-report-writing` | 리서치 팀의 종합 보고서 작성 절차 | 99행 / 5KB | 0 |
| 하위 스킬 | `research-techwriting` | 리서치 팀의 기술 서술 절차(선택 레인) | 76행 / 5KB | 0 |
| 하위 스킬 | `research-web-search` | 리서치 팀의 웹 조사 절차 | 101행 / 6KB | 0 |
| 하위 스킬 | `strategy-data-analysis` | 경영 데이터 분석 절차 | 96행 / 5KB | 0 |
| 하위 스킬 | `strategy-finance-plan` | 재무전략·투자계획 작성 절차 | 94행 / 5KB | 0 |
| 하위 스킬 | `strategy-ir-deck` | IR 자료·전략 보고서 문서화 절차 | 82행 / 4KB | 0 |
| 하위 스킬 | `strategy-planning` | 사업전략·전략기획·사업기획 작성 절차 | 98행 / 4KB | 0 |
| 하위 스킬 | `strategy-red-team` | 전략·재무·분석 산출물의 레드팀 검증 절차 | 100행 / 4KB | 0 |
| 하위 스킬 | `webdev-backend-impl` | 웹 프로젝트의 백엔드 구현 절차 | 60행 / 4KB | 0 |
| 하위 스킬 | `webdev-design-spec` | 웹 기능의 화면 설계 스펙 작성 | 76행 / 5KB | 0 |
| 하위 스킬 | `webdev-frontend-impl` | 웹 프로젝트의 프론트엔드 구현 절차 | 47행 / 4KB | 0 |
| 하위 스킬 | `webdev-qa-integration` | 웹 기능의 통합 정합성 QA | 78행 / 7KB | 2 |
| 하위 스킬 | `webdev-release` | 웹 기능 변경의 릴리스 준비 | 67행 / 4KB | 0 |
| 하위 스킬 | `youtube-content-review` | 유튜브 콘텐츠 패키지 검토 절차 | 31행 / 1KB | 1 |
| 하위 스킬 | `youtube-scriptwriting` | 유튜브 대본 작성 절차 | 47행 / 2KB | 3 |
| 하위 스킬 | `youtube-seo-optimization` | 유튜브 제목·설명·태그 SEO 최적화 절차 | 52행 / 2KB | 0 |
| 하위 스킬 | `youtube-supervision` | 유튜브 콘텐츠 제작팀 감독자 절차 | 86행 / 5KB | 0 |
| 하위 스킬 | `youtube-thumbnail-concept` | 유튜브 썸네일 컨셉 기획 절차 | 54행 / 2KB | 0 |
| 하위 스킬 | `youtube-trend-research` | 유튜브 트렌드·주제 조사 절차 | 52행 / 3KB | 0 |

## 역할 파일 (agents/ — `~/.claude/agents/` 에 링크, 소환 가능한 subagent_type)

| 역할 파일 | model | effort | tools | 팀 |
|---|---|---|---|---|
| `audit-architecture` | opus | - |  | audit |
| `audit-db` | opus | - |  | audit |
| `audit-lead` | opus | high |  | audit |
| `audit-performance` | opus | - |  | audit |
| `audit-security` | opus | - |  | audit |
| `audit-style` | sonnet | - |  | audit |
| `audit-synthesizer` | opus | xhigh |  | audit |
| `campaign-abtest` | opus | - |  | campaign |
| `campaign-copywriter` | opus | - |  | campaign |
| `campaign-lead` | opus | high |  | campaign |
| `campaign-researcher` | sonnet | - |  | campaign |
| `campaign-reviewer` | opus | xhigh |  | campaign |
| `campaign-visual` | opus | - |  | campaign |
| `chief-squad-leader` | opus | high |  | chief |
| `chief-strategist` | fable | max |  | chief |
| `chief-verifier-detail` | fable | xhigh |  | chief |
| `chief-verifier-final` | fable | xhigh |  | chief |
| `cost-analyst` | opus | - |  | cost |
| `cost-lead` | opus | high |  | cost |
| `cost-leak-auditor` | opus | - |  | cost |
| `cost-reconciler` | sonnet | - |  | cost |
| `cost-verifier` | fable | xhigh |  | cost |
| `datapipe-etl` | opus | - |  | datapipe |
| `datapipe-lead-build` | opus | - |  | datapipe |
| `datapipe-lead-quality` | opus | - |  | datapipe |
| `datapipe-lead` | opus | high |  | datapipe |
| `datapipe-monitoring` | sonnet | - |  | datapipe |
| `datapipe-schema` | opus | - |  | datapipe |
| `datapipe-validation` | sonnet | - |  | datapipe |
| `design-critic` | opus | xhigh |  | design |
| `design-director` | opus | - |  | design |
| `design-lead` | opus | high |  | design |
| `design-mobile-ui` | opus | - |  | design |
| `design-print` | sonnet | - |  | design |
| `design-product` | sonnet | - |  | design |
| `design-promo` | sonnet | - |  | design |
| `design-service-ux` | opus | - |  | design |
| `design-ux-researcher` | sonnet | - |  | design |
| `design-web-ui` | opus | - |  | design |
| `lib-analyst` | sonnet | - |  | lib |
| `lib-lead` | opus | high |  | lib |
| `lib-reviewer` | fable | xhigh |  | lib |
| `lib-writer` | opus | - |  | lib |
| `ops-docs-editor` | sonnet | - |  | ops |
| `ops-faq-analyst` | sonnet | - |  | ops |
| `ops-kb-synthesizer` | fable | xhigh |  | ops |
| `ops-lead` | opus | high |  | ops |
| `ops-support` | opus | - |  | ops |
| `research-academic` | sonnet | - |  | research |
| `research-community` | sonnet | - |  | research |
| `research-lead` | opus | high |  | research |
| `research-techwriter` | opus | - |  | research |
| `research-verifier` | fable | xhigh |  | research |
| `research-web` | sonnet | - |  | research |
| `research-writer` | opus | - |  | research |
| `strategy-analyst` | opus | - |  | strategy |
| `strategy-finance` | opus | - |  | strategy |
| `strategy-ir` | opus | - |  | strategy |
| `strategy-lead` | opus | high |  | strategy |
| `strategy-planner` | opus | - |  | strategy |
| `strategy-reviewer` | fable | xhigh |  | strategy |
| `webdev-backend` | opus | - |  | webdev |
| `webdev-designer` | opus | - |  | webdev |
| `webdev-frontend` | opus | - |  | webdev |
| `webdev-lead` | opus | high |  | webdev |
| `webdev-qa` | opus | xhigh |  | webdev |
| `webdev-releaser` | sonnet | - |  | webdev |
| `webdev-runner` | sonnet | medium |  | webdev |
| `youtube-lead` | opus | high |  | youtube |
| `youtube-producer` | opus | - |  | youtube |
| `youtube-reviewer` | opus | xhigh |  | youtube |
| `youtube-scriptwriter` | opus | - |  | youtube |
| `youtube-seo` | sonnet | - |  | youtube |
| `youtube-thumbnail` | sonnet | - |  | youtube |
| `youtube-trend-researcher` | sonnet | - |  | youtube |

합계: 스킬 70 · 역할 파일 75 · model 분포 fable 8, opus 47, sonnet 20

규범: 모델 라우팅 `skills/chief/SKILL.md` §5 · 소환 규격 `skills/chief/references/execution-modes.md` · 집행 계약 `rules/harness-enforcement.md` · 변경 이력 `docs/CHANGELOG.md`
