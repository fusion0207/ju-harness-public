#!/usr/bin/env bash
# cloud-setup.sh — 클라우드(Claude Code 원격) 컨테이너에서 하네스를 작업 폴더와 무관하게 연결한다.
#   배경: 세션이 저장소 상위(/home/user)에서 열리면 프로젝트 .claude/settings.json(SessionStart cloud-harness·언어 훅)이 로드되지 않아
#         하네스(실장·팀·역할·규칙)와 언어 고정 훅이 모두 빠진다. 사용자 전역(~/.claude)에 걸어 폴더와 상관없이 동작하게 한다.
#   쓰는 곳: 클라우드 환경 설정 › Setup script 에 한 줄 —  bash /home/user/ju-harness-public/scripts/cloud-setup.sh || true
#            (세션 안에서 직접 실행해도 된다. 훅·규칙은 다음 세션부터 확실히 적용)
#   한다:   ① 스킬·역할 링크(harness-link-user.sh) ② 규칙 링크(~/.claude/rules) ③ ~/.claude/settings.json 에 language=korean + 언어·집행 훅(harness-hooks-register.py) + 스킬 name-only
#           ④ 한국어 윤문 플러그인 im-not-ai(humanize-korean) 설치 — rules/korean-prose-quality.md
#           ⑤ Codex CLI 설치·한국어 고정·네트워크 점검(codex-setup.sh)
#   비파괴: settings.json 은 백업 후 키만 추가. 실패해도 exit 0.
set -u
H="${JU_HARNESS_DIR:-}"
for d in "$H" /home/user/ju-harness-public "$HOME/ju-harness-public"; do [ -n "$d" ] && [ -f "$d/scripts/harness-link-user.sh" ] && { H="$d"; break; }; done
[ -f "$H/scripts/harness-link-user.sh" ] || { echo "[cloud-setup] ju-harness-public 없음 — 단독 모드(세션에 ju-harness-public 저장소를 함께 선택)"; exit 0; }
[ "$H" = "$HOME/ju-harness-public" ] || ln -sfn "$H" "$HOME/ju-harness-public"
bash "$H/scripts/harness-link-user.sh" >/dev/null 2>&1 && echo "[cloud-setup] 스킬·역할 링크 완료" || echo "[cloud-setup] 스킬·역할 링크 실패"
mkdir -p "$HOME/.claude/rules"
# 상시: progress-display·korean-only·branch-naming-core·date-calculation / 경로 조건부(paths): branch-naming·korean-prose-quality·ci-actions-budget
for r in progress-display korean-only branch-naming-core branch-naming date-calculation korean-prose-quality ci-actions-budget; do [ -f "$H/rules/$r.md" ] && ln -sfn "$H/rules/$r.md" "$HOME/.claude/rules/$r.md"; done
# ③ 훅 — 언어(korean-lock·korean-guard) + 집행(소환 예산·트레이스·게이트·접수·배너·시간 감시·DB 가드). 맥과 같은 스크립트
#    클라우드에서도 팀 역할 파일 소환·게이트가 맥과 같게 돈다. 집행 없이 언어 훅만: JU_CLOUD_LANG_ONLY=1
#    --cloud: DB 가드 '실패하면 막기'(onFailure)를 붙이지 않는다(붙어 있으면 뗀다) — ju-harness-public을 고르지 않은 세션·스냅숏 재사용으로
#    훅 경로가 사라지면 Bash 가 전부 막힌다.
REG="$H/scripts/harness-hooks-register.py"; [ "${JU_CLOUD_LANG_ONLY:-}" = "1" ] && RA="--lang-only" || RA=""
python3 "$REG" $RA --cloud && echo "[cloud-setup] 사용자 설정: language=korean · 훅 등록(DB 가드 실패하면 막기는 클라우드에서 붙이지 않음)" || echo "[cloud-setup] 사용자 설정 실패"
# ③-b 스킬 목록 — 하위 스킬 55개는 이름만(설명 비용 약 −10k 토큰), 오케스트레이터 14개만 설명 유지
python3 "$H/scripts/harness-skill-listing.py" >/dev/null 2>&1 && echo "[cloud-setup] 스킬 목록 name-only 적용" || echo "[cloud-setup] 스킬 목록 적용 실패"
# ③-c 중첩 소환 깊이 — 클라우드 실행기가 CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1 을 넣어 팀장(1단)에게 Agent 도구가 빠진다.
#      사용자 설정 env 로 3(실장→팀장→크루→하위)을 건다.
#      끄기: JU_SPAWN_DEPTH=1 · 값 바꾸기: JU_SPAWN_DEPTH=<N>
#      이 Setup script 는 컨테이너를 만들 때 한 번만 돌고 결과가 스냅숏으로 재사용된다.
#      그래서 같은 스크립트를 SessionStart 배너 훅(harness-banner.sh)이 매 세션 다시 부른다.
#      환경 설정의 Setup script 문구를 바꾸면 스냅숏을 다시 만들 것으로 보인다(미검증) — 그러면 배너 훅 없이도 첫 세션부터 적용된다.
R=$(python3 "$H/scripts/cloud-spawn-depth.py" 2>/dev/null)
case "$R" in changed|ok) echo "[cloud-setup] 중첩 소환 깊이 env 설정(${JU_SPAWN_DEPTH:-3}, $R)" ;; *) echo "[cloud-setup] 중첩 소환 깊이 설정 실패 $R" ;; esac
# ④ im-not-ai — 이미 설치돼 있으면 건너뛴다. 네트워크가 막혀도 세션은 계속(보고에 'humanize 미실행')
#    버전은 고정하지 않는다 — 최신판 추종. 새 판의 훅·외부 전송·처방 변경은 매월 말 외부 저장소 점검에서 대조(rules/korean-prose-quality.md)
if command -v claude >/dev/null 2>&1; then
  if claude plugin list 2>/dev/null | grep -q 'humanize-korean@im-not-ai'; then echo "[cloud-setup] im-not-ai 플러그인 있음"
  else
    timeout 90 claude plugin marketplace add epoko77-ai/im-not-ai >/dev/null 2>&1
    timeout 120 claude plugin install humanize-korean@im-not-ai >/dev/null 2>&1 && echo "[cloud-setup] im-not-ai 플러그인 설치(다음 세션부터 /humanize-scan·/humanize)" || echo "[cloud-setup] im-not-ai 설치 실패 — 쓰는 시점 규칙만 적용"
  fi
fi
# ⑤ Codex CLI(외주실장 샘) — 설치·한국어 고정·네트워크 점검, OPENAI_API_KEY 가 있으면 자동 로그인. 건너뛰기: JU_SKIP_CODEX=1
[ "${JU_SKIP_CODEX:-}" = "1" ] || bash "$H/scripts/codex-setup.sh" || true
exit 0
