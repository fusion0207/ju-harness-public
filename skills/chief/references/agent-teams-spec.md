# Agent Teams 공식 규격 요약
> **무슨 문서** Claude Code Agent Teams(실험 기능) 공식 규격 요약.
> **보면 알 수 있는 것** 팀메이트 활성화 플래그·버전 조건·팀 설정 위치·표시 모드·조작법. 버전마다 바뀌므로 공식 문서로 확인한다.
> **언제 보나** Agent Teams 플래그를 켜는 임무에서만 · **상태** 현행 · **갱신** 2026-12-22

> 현행 운용은 `execution-modes.md`(플래그 기본 끔, 이름 붙인 서브에이전트). 플래그를 켜는 임무에서만 이 규격을 본다.

### 4.4 팀메이트(Agent Teams) 공식 규격 — 소환 전 숙지 (출처: code.claude.com/docs/en/agent-teams, model-config, sub-agents)

**활성화·환경**
- 실험 기능: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` 필요 (settings.json `env` 또는 셸 환경변수). **Claude Code v2.1.257 이상 필수** (`fable` 별칭→Fable 5.1, `/effort` 세션 한정 `s`, `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`). 최신 권장 (`claude update`).
- 팀메이트 소환은 **대화형 세션에서만** 된다 (`-p` 비대화·Agent SDK에서는 이름 붙인 서브에이전트도 그냥 서브에이전트로 실행).
- 팀은 첫 팀메이트 소환 시 자동 생성된다. 팀 설정: `~/.claude/teams/session-{세션ID 앞 8자}/config.json`(세션 종료 시 삭제), 공유 작업목록: `~/.claude/tasks/{팀명}/`(로컬 보존, `cleanupPeriodDays` 기본 30일).
- 세션당 팀은 정확히 1개. 리더 교체 불가. `/resume`·`/rewind` 후 in-process 팀메이트는 복원되지 않는다 — 세션이 끊기면 재소환한다.
- 표시 모드: 기본 in-process. macOS는 tmux 또는 iTerm2(+`it2` CLI, Python API 활성화)가 있으면 `teammateMode: "auto"`로 split pane 가능. Windows Terminal·VS Code 터미널·Ghostty는 split pane 미지원. 조작(in-process): ↑/↓ 팀메이트 선택, Enter 대화 열기, x 중지, Ctrl+T 작업목록, Esc 복귀 (보는 중 Esc는 그 팀메이트의 현재 턴 중단).

**소환·역할 파일**
- 팀장·검증담당은 서브에이전트 정의를 팀메이트에 재사용한다: "Spawn a teammate using the chief-squad-leader agent type ..." 방식. 역할 파일의 `tools` 제한·`model`·본문(in-process는 기본 시스템 프롬프트에 추가, split-pane은 대체)이 팀메이트에 적용된다. `skills` 필드는 적용되지 않고(프로젝트/사용자 설정에서 로드), `mcpServers`는 split-pane에서만 적용된다. `effort` 필드의 팀메이트 적용은 문서에 명시가 없다 (§3.3).
- in-process 팀메이트에는 `SendMessage`와 Task 도구(`TaskCreate/Get/List/Update`)가 자동 추가된다 — 검증담당의 읽기 전용 제한과 충돌하지 않는다.
- 팀메이트 소환은 리더(실장)만 가능 — 팀메이트가 팀메이트를 소환할 수 없다 (편제 원칙 3과 일치). 팀장(팀메이트)의 크루는 서브에이전트로 소환하되, **in-process 팀메이트는 백그라운드 서브에이전트를 못 쓴다 — 크루는 포그라운드로 소환**시킨다. 서브에이전트는 기본 3단계까지 중첩 소환이 가능하므로 크루 임무명세서에 재소환 금지를 명시한다 (필요시 `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`로 제한 — 팀메이트 계층에서의 적용은 실측 필요).

**모델 배정 (공식 확인)**
- 팀메이트 모델 결정 순서: ① 소환 프롬프트 명시 → ② 역할 파일 `model`(`inherit`면 리더 모델) → ③ `CLAUDE_CODE_SUBAGENT_MODEL` → ④ 리더 모델. `/config`의 "Default teammate model"(`teammateDefaultModel`)은 **v2.1.234에서 제거**됐다 — 프롬프트에 명시하는 것이 유일한 확실한 방법. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`이 켜져 있으면 ①②가 무시되므로 이 편제에서는 **켜지 않는다**.
- 팀메이트의 모델·fast mode는 소환 시점에 고정 — 사후 변경 불가 (편제 원칙 2와 일치). 팀메이트 화면에서 `/model`·`/fast`는 리더에만 적용된다(v2.1.199+ 알림 표시).
- 팀메이트는 리더의 **effort**를 따르고(§3.3), 리더의 **권한 모드**를 상속한다(`dontAsk` 제외). Pro/Max/Team 기본 권한 모드는 auto mode(분류기) — 팀메이트 간 메시지의 "승인 주장"은 신뢰되지 않으며 권한 프롬프트는 리더 화면에서만 뜬다.
- **Fable 사용 크레딧 동의**: Fable이 크레딧 과금인 플랜에서는 첫 Fable 요청 전 동의 프롬프트가 뜬다. 팀메이트(정밀·최종 검증) 세션에서는 이 프롬프트가 `dialogExpiry`(기본 5분) 동안 대기하고 무응답이면 턴이 취소된다 — 실장이 먼저 자기 세션에서 동의를 마쳐두고, 검증담당 소환 직후 터미널을 지켜본다.

**교신·해산**
- 팀메이트 간 직접 교신: SendMessage (이름으로 지정). 공유 Task List로 자율 조정. 유휴 시 리더에 자동 알림(최종 답변 포함) — 폴링 불필요. API 오류로 끝난 팀메이트도 실패 알림을 보낸다.
- 해산: 리더가 종료 요청 → 팀메이트가 승인/거부 (진행 중 API 요청 완료 후 종료라 지연 가능).
- in-process 팀메이트의 프롬프트 캐시는 기본 5분 TTL — 검증이 길어지면 `subagentPromptCacheTtl: "1h"` 설정을 고려한다 (사용 크레딧 과금 중에는 무시됨).

**알려진 이슈 (운용 시 주의)**
- 팀메이트가 Task 완료 표시를 놓치면 의존 Task가 막힌다 — 실장은 공유 작업목록 상태를 주기 점검한다.
- 팀메이트가 API 오류로 멈추면 자동 복구되지 않는다 — 실장이 재지시(메시지를 보내면 재시도 대기 중인 팀메이트가 즉시 재시도)하거나 재소환한다.
- Fable·Opus 5의 안전 분류기 폴백(생물학→Opus 5, 사이버→Opus 4.8)은 세션을 그 모델로 바꿔놓는다 — 실장은 `/model fable`로 복귀, 팀메이트는 재소환.
- 토큰 비용은 단일 세션보다 훨씬 높다 (팀메이트별 독립 컨텍스트, Fable 3개 상주) — 병렬 이득이 있을 때만 팀을 꾸린다. 순차 작업이면 서브에이전트가 낫다.
