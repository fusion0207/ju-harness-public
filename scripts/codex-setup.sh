#!/usr/bin/env bash
# codex-setup.sh — Codex CLI(외주실장 샘) 연결 준비: 설치 · 한국어 고정 · 네트워크 점검 · 로그인.
#   쓰는 곳: cloud-setup.sh ⑤ 가 자동 호출(Setup script 한 줄이면 됨). 세션 안에서 직접 실행해도 된다.
#   사용:  bash scripts/codex-setup.sh            # 설치·한국어 고정·점검(비대화형, 실패해도 exit 0)
#          bash scripts/codex-setup.sh --login    # ChatGPT 구독 로그인(기기 코드) — 표시된 주소·코드를 브라우저에서 승인
#          bash scripts/codex-setup.sh --status   # 설치·네트워크·로그인 상태만 출력
#   맞춤: 버전·인증 폴더는 프로젝트의 codex-review 스크립트와 같게 둔다 — 로그인 한 번으로 양쪽에서 쓴다.
#         CODEX_VERSION(기본 0.156.1) · CODEX_HOME(기본 ~/.codex-ju)
#   인증(둘 중 하나):
#    · ChatGPT 구독 — --login. 네트워크 허용 auth.openai.com · chatgpt.com. 컨테이너가 새로 뜨면 다시 로그인.
#    · API 키 — 환경 변수 OPENAI_API_KEY(환경 설정에 넣으면 새 세션부터 자동 로그인). 네트워크 허용 api.openai.com.
#   보장: 키는 표준입력으로만 넘기고 출력·파일에 남기지 않는다. 인증 파일은 저장소 밖 CODEX_HOME(권한 700).
{ set +x; } 2>/dev/null   # 비밀값 보호 — bash -x 로 실행해도 추적을 끈다
set -u
VER="${CODEX_VERSION:-0.156.1}"
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex-ju}"
MODE="setup"; case "${1:-}" in --login) MODE=login;; --status) MODE=status;; --restore) MODE=restore;; "") ;; *) echo "✗ 알 수 없는 인자: $1"; exit 2;; esac
say() { echo "[codex-setup] $*"; }
# 연결 판정은 프록시 터널(CONNECT) 응답으로 한다 — 사이트 자체의 403(Cloudflare 봇 차단)을 정책 차단으로 오인하던 문제
reach() { local r; r=$(curl -s -o /dev/null -w '%{http_connect} %{http_code}' --max-time 10 "https://$1/" 2>/dev/null || true); set -- $r; [ "${1:-}" = "200" ] || { [ "${1:-000}" = "000" ] && [ "${2:-000}" != "000" ]; }; }

# ① 설치 — 고정 버전이 아니면 전역 설치(npx 캐시도 같은 버전으로 데움)
if [ "$MODE" != "status" ]; then
  if [ "$(codex --version 2>/dev/null | awk '{print $NF}')" != "$VER" ]; then
    timeout 180 npm i -g "@openai/codex@$VER" >/dev/null 2>&1 && say "Codex CLI $VER 설치" || say "Codex CLI 설치 실패 — registry.npmjs.org 허용 확인"
  fi
  timeout 120 npx -y "@openai/codex@$VER" --version >/dev/null 2>&1 || true
fi
command -v codex >/dev/null 2>&1 && say "CLI: $(codex --version 2>/dev/null)" || say "CLI: 없음"

# ② 한국어 고정 — 인증 폴더·전역 지시. 셸에서 codex 를 바로 불러도 같은 폴더를 쓰도록 ~/.bashrc 에 한 줄
mkdir -p "$CODEX_HOME"; chmod 700 "$CODEX_HOME"
[ -f "$CODEX_HOME/AGENTS.md" ] || printf '%s\n' "# 전역 지시" "- 모든 출력(진행 메시지·답변·리포트·커밋 메시지·PR 제목/본문·코드 주석)은 한국어로 쓴다. 중간에 영어로 바꾸지 않는다." "- 예외: 코드 식별자·명령어·파일 경로·브랜치명·원문 인용." > "$CODEX_HOME/AGENTS.md"
grep -qs 'CODEX_HOME=' "$HOME/.bashrc" || echo "export CODEX_HOME=\"$CODEX_HOME\"  # ju-harness-public codex-setup.sh" >> "$HOME/.bashrc"

# ③ 네트워크 — 막힌 호스트는 Codex 가 재시도만 반복하므로 먼저 알린다
BLOCKED=""; for h in auth.openai.com chatgpt.com api.openai.com; do reach "$h" || BLOCKED="$BLOCKED $h"; done
[ -z "$BLOCKED" ] && say "네트워크: OpenAI 호스트 연결 가능" || say "네트워크 차단:$BLOCKED — 환경 설정 › Network access › Allowed domains 에 추가"

# ④ 로그인
if [ "$MODE" = "login" ]; then
  case "$BLOCKED" in *auth.openai.com*|*chatgpt.com*) say "✗ auth.openai.com · chatgpt.com 허용 후 다시 실행"; exit 1;; esac
  say "아래 주소를 브라우저에서 열고 코드를 입력해 ChatGPT 계정으로 승인하세요(대기 중)…"
  codex login --device-auth; codex login status; RC=$?
  # 새 토큰 사슬을 암호화 보관함에 올려 다음 세션부터 재로그인 없이 쓴다
  [ $RC -eq 0 ] && FORCE=1 bash "$(dirname "$0")/codex-vault.sh" push
  exit $RC
fi
# 세션 간 보관함 — 다른 세션이 갱신한 최신 토큰을 먼저 받는다(환경 변수 고정 사본은 갱신 한 번에 죽음)
[ "$MODE" != "status" ] && bash "$(dirname "$0")/codex-vault.sh" pull
# 구독 인증 복원 — 환경 설정의 변수 CODEX_AUTH_JSON_B64(맥 ~/.codex-ju/auth.json 을 base64 한 값)를
#  로그인이 없을 때만 auth.json 으로 풀어 둔다. 값은 화면·로그에 내지 않는다. 토큰이 갱신돼 옛 값이 무효가 되면 --login 으로 다시(기기 코드)
if ! codex login status >/dev/null 2>&1 && printenv CODEX_AUTH_JSON_B64 >/dev/null 2>&1 && [ "$MODE" != "status" ]; then
  (umask 077; printenv CODEX_AUTH_JSON_B64 | base64 -d > "$CODEX_HOME/auth.json" 2>/dev/null) && say "구독 인증 복원 시도(환경 변수)" || say "구독 인증 복원 실패 — 값 확인"
fi
[ "$MODE" = "restore" ] && { codex login status >/dev/null 2>&1 && say "로그인: 복원됨" || say "로그인: 복원 안 됨 — --login"; exit 0; }
if codex login status >/dev/null 2>&1; then say "로그인: $(codex login status 2>&1 | head -1)"
elif printenv OPENAI_API_KEY >/dev/null 2>&1 && [ "$MODE" = "setup" ] && [[ "$BLOCKED" != *api.openai.com* ]]; then
  printenv OPENAI_API_KEY | codex login --with-api-key >/dev/null 2>&1 && say "로그인: API 키" || say "로그인: API 키 실패 — 키 확인"
else say "로그인: 없음 — bash ~/ju-harness-public/scripts/codex-setup.sh --login (또는 환경 변수 OPENAI_API_KEY)"
fi
exit 0
