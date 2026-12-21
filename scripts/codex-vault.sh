#!/usr/bin/env bash
# codex-vault.sh — Codex 구독(ChatGPT) 인증을 세션 사이에 이어 쓰는 암호화 보관함.
#   원인: ChatGPT refresh token 은 한 번 쓰면 폐기된다(회전). 환경 변수에 넣은 고정 사본(CODEX_AUTH_JSON_B64)은
#         어느 세션이든 첫 갱신 때 죽는다('refresh token was revoked' 401).
#   해법: 갱신된 auth.json 을 암호화해 ju-harness-public 의 고아 브랜치(main 과 이력 없음) claude/vault-codex 에 올리고,
#         다음 세션·다음 호출이 그 최신본을 받아 쓴다. 토큰 사슬이 하나로 이어지므로 재로그인이 필요 없다.
#   사용:  bash scripts/codex-vault.sh pull     # 보관함이 더 새것이면 로컬 auth.json 으로 설치
#          bash scripts/codex-vault.sh push     # 로컬이 더 새것이면 암호화해 보관함에 올림
#          bash scripts/codex-vault.sh sync     # pull 후 push
#          bash scripts/codex-vault.sh status   # 로컬·보관함 갱신 시각만 출력(토큰 값은 내지 않음)
#          bash scripts/codex-vault.sh hook pre|post|stop   # 훅용(표준입력 JSON) — codex 를 부르는 Bash 앞뒤·턴 끝
#   열쇠: 환경 변수 CODEX_VAULT_KEY, 없으면 CODEX_AUTH_JSON_B64 값을 열쇠 재료로 쓴다(SHA-256 → AES-256-CBC·PBKDF2 20만 회).
#         → 환경 설정의 CODEX_AUTH_JSON_B64 는 인증으로는 죽었지만 '보관함 열쇠'이므로 지우지 않는다.
#         열쇠가 바뀌면 옛 보관함은 못 열어 '없음'으로 보고, 다음 로그인 때 새 열쇠로 다시 올린다(자동 복구).
#   켜는 조건: config/codex-vault.enabled 파일을 만들거나 JU_CODEX_VAULT=1 일 때만 돈다.
#         올리기 전에 origin 이 비공개로 확인되지 않으면(공개·조회 실패) 거부한다 — 암호화본이라도 로그인 토큰을 공개 저장소에 올리지 않는다.
#   보장: 토큰·열쇠는 화면·로그·저장소 평문에 남기지 않는다(openssl -pass env:, umask 077). 비교는 auth.json 의 last_refresh.
#   주의: 맥의 ~/.codex-ju 와 같은 사슬을 쓰지 않는다 — 클라우드는 클라우드 전용 기기 코드 로그인 1회로 사슬을 시작한다
#         (맥이 갱신하면 클라우드 사본이 죽는다). 실패해도 exit 0 — 세션을 막지 않는다.
{ set +x; } 2>/dev/null
set -u
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex-ju}"
AUTH="$CODEX_HOME/auth.json"; MARK="$CODEX_HOME/.vault-synced"
BR="${CODEX_VAULT_BRANCH:-claude/vault-codex}"; FILE="codex-auth.enc"
REPO="${CODEX_VAULT_REPO:-$(cd "$(dirname "$0")/.." && pwd)}"
[ "${1:-}" = "hook" ] && QUIET=1
say() { [ "${QUIET:-0}" = "1" ] || echo "[codex-vault] $*"; }
if [ "${JU_CODEX_VAULT:-}" != "1" ] && [ ! -f "$(cd "$(dirname "$0")/.." && pwd)/config/codex-vault.enabled" ]; then
  say "꺼짐 — 비공개 저장소에서만 JU_CODEX_VAULT=1 로 켠다"; exit 0
fi

KEYMAT="${CODEX_VAULT_KEY:-${CODEX_AUTH_JSON_B64:-}}"
if [ -z "$KEYMAT" ]; then say "열쇠 없음(CODEX_VAULT_KEY 또는 CODEX_AUTH_JSON_B64) — 건너뜀"; exit 0; fi
VAULT_PASS=$(printf '%s' "$KEYMAT" | sha256sum | awk '{print $1}'); export VAULT_PASS; unset KEYMAT
git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1 || { say "저장소 없음: $REPO"; exit 0; }
mkdir -p "$CODEX_HOME"; chmod 700 "$CODEX_HOME"; umask 077
TMPD=$(mktemp -d "$CODEX_HOME/.vault.XXXXXX"); trap 'rm -rf "$TMPD"' EXIT

lr() { python3 -c 'import json,sys
try: print(json.load(open(sys.argv[1])).get("last_refresh") or "")
except Exception: print("")' "$1" 2>/dev/null; }
valid() { python3 -c 'import json,sys
d=json.load(open(sys.argv[1])); sys.exit(0 if (d.get("tokens") or {}).get("refresh_token") else 1)' "$1" 2>/dev/null; }
h() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }

# 보관함 최신본을 $TMPD/vault.json 으로(없거나 못 열면 실패). REMOTE_TIP 에 원격 커밋(없으면 빈 값)
fetch_vault() {
  REMOTE_TIP=""; rm -f "$TMPD/vault.enc" "$TMPD/vault.json"
  timeout 30 git -C "$REPO" fetch -q origin "+refs/heads/$BR:refs/remotes/origin/$BR" 2>/dev/null || return 1
  REMOTE_TIP=$(git -C "$REPO" rev-parse -q --verify "refs/remotes/origin/$BR" 2>/dev/null) || return 1
  git -C "$REPO" show "$REMOTE_TIP:$FILE" > "$TMPD/vault.enc" 2>/dev/null || return 1
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:VAULT_PASS -in "$TMPD/vault.enc" -out "$TMPD/vault.json" 2>/dev/null || return 1
  valid "$TMPD/vault.json"
}

# origin 이 비공개로 확인되는가 — API 가 "private": true 라고 답하거나 404(익명으로 안 보임)일 때만 참. 호출 제한·접속 실패·공개는 거짓(올리지 않음). 시험용 주입: JU_VAULT_API
origin_private() {
  local r code
  local slug; slug=$(git -C "$REPO" config --get remote.origin.url 2>/dev/null | sed -E 's#\.git/?$##; s#^.*[:/]([^/:]+/[^/]+)$#\1#')
  [ -n "$slug" ] || return 1
  # GitHub 가 아니면 404 가 비공개를 뜻하지 않는다. 클라우드 세션의 git 프록시(127.0.0.1·localhost …/git/)는 GitHub 로 본다
  git -C "$REPO" config --get remote.origin.url 2>/dev/null | grep -qE '^(https://([^/@]+@)?github\.com/|(ssh://)?git@github\.com[:/]|http://([^/@]+@)?(127\.0\.0\.1|localhost)(:[0-9]+)?/git/)' || return 1
  r=$(curl -sL --max-time 10 -w '\n%{http_code}' "${JU_VAULT_API:-https://api.github.com/repos}/$slug" 2>/dev/null) || return 1
  code=${r##*$'\n'}
  printf '%s' "$r" | grep -qE '"private": *false' && return 1
  [ "$code" = 404 ] || printf '%s' "$r" | grep -qE '"private": *true'
}

do_pull() {
  if ! fetch_vault; then say "보관함: 없음 또는 열 수 없음"; return 0; fi
  local v l; v=$(lr "$TMPD/vault.json"); l=$( [ -f "$AUTH" ] && lr "$AUTH" )
  if [ ! -f "$AUTH" ] || ! valid "$AUTH" || [[ "$v" > "$l" ]]; then
    cp "$TMPD/vault.json" "$AUTH"; chmod 600 "$AUTH"; h "$AUTH" > "$MARK"; say "보관함 → 로컬 설치(갱신 $v)"
  else say "로컬이 최신(로컬 $l · 보관함 $v)"; fi
}

do_push() {
  [ -f "$AUTH" ] && valid "$AUTH" || { say "로컬 인증 없음 — 올릴 것 없음"; return 0; }
  [ "$(h "$AUTH")" = "$(cat "$MARK" 2>/dev/null)" ] && [ "${FORCE:-0}" != "1" ] && return 0   # 마지막 동기화 이후 변화 없음(네트워크 생략)
  origin_private || { say "origin 이 비공개인지 확인 못 함(공개이거나 조회 실패) — 올리지 않음(비공개 저장소를 CODEX_VAULT_REPO 로 지정)"; return 0; }
  local try v l
  for try in 1 2 3; do
    # 고정 사본 하나로 비교·암호화·해시 기록 — 올리는 도중 로컬이 또 갱신되면 그 갱신분은 다음 push 대상으로 남는다(Codex 리뷰 P2)
    cp "$AUTH" "$TMPD/snap.json"
    fetch_vault; v=$( [ -f "$TMPD/vault.json" ] && lr "$TMPD/vault.json" ); l=$(lr "$TMPD/snap.json")
    if [ -n "$v" ] && ! [[ "$l" > "$v" ]]; then
      [ "$l" = "$v" ] && h "$TMPD/snap.json" > "$MARK"
      say "보관함이 같거나 더 새것(로컬 $l · 보관함 $v) — 올리지 않음"; return 0
    fi
    openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:VAULT_PASS -in "$TMPD/snap.json" -out "$TMPD/new.enc" 2>/dev/null || { say "암호화 실패"; return 0; }
    local blob tree commit; blob=$(git -C "$REPO" hash-object -w "$TMPD/new.enc")
    tree=$(printf '100644 blob %s\t%s\n' "$blob" "$FILE" | git -C "$REPO" mktree)
    commit=$(GIT_AUTHOR_NAME=codex-vault GIT_AUTHOR_EMAIL=noreply@anthropic.com GIT_COMMITTER_NAME=codex-vault GIT_COMMITTER_EMAIL=noreply@anthropic.com \
      git -C "$REPO" commit-tree "$tree" ${REMOTE_TIP:+-p "$REMOTE_TIP"} -m "chore(vault): Codex 구독 인증 암호화본 갱신 — last_refresh $l (scripts/codex-vault.sh)")
    if timeout 30 git -C "$REPO" push -q origin "$commit:refs/heads/$BR" 2>/dev/null; then
      h "$TMPD/snap.json" > "$MARK"; say "로컬 → 보관함 올림(갱신 $l)"; return 0
    fi
    sleep $((try * 2))   # 다른 세션과 동시 갱신 — 다시 받아 비교
  done
  say "올리기 실패(네트워크·권한) — 다음 턴에 재시도"
}

do_status() {
  local l v; l=$( [ -f "$AUTH" ] && lr "$AUTH" ); fetch_vault && v=$(lr "$TMPD/vault.json") || v="(없음/열 수 없음)"
  say "로컬 last_refresh: ${l:-(없음)} · 보관함: $v · 브랜치 $BR"
}

case "${1:-}" in
  pull) do_pull;; push) do_push;; sync) do_pull; do_push;; status) do_status;;
  hook)
    # 훅 입력(JSON)에서 Bash 명령을 읽어 codex 호출일 때만 동작. stop 은 변화가 있을 때만(해시 비교) 올린다.
    IN=$(cat 2>/dev/null || true); QUIET=1
    CMD=$(printf '%s' "$IN" | python3 -c 'import json,sys
try: print((json.load(sys.stdin).get("tool_input") or {}).get("command",""))
except Exception: print("")' 2>/dev/null)
    case "${2:-}" in
      pre)  printf '%s' "$CMD" | grep -qiE '(^|[^a-z_-])codex([^a-z_-]|$)|codex-review|call-codex' && ! printf '%s' "$CMD" | grep -q 'codex-vault' && do_pull ;;
      post) printf '%s' "$CMD" | grep -qiE '(^|[^a-z_-])codex([^a-z_-]|$)|codex-review|call-codex' && ! printf '%s' "$CMD" | grep -q 'codex-vault' && do_push ;;
      stop) do_push ;;
    esac;;
  *) echo "사용: $0 pull|push|sync|status|hook pre|post|stop"; exit 2;;
esac
exit 0
