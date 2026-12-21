#!/usr/bin/env python3
"""harness-hooks-register.py — 사용자 전역 ~/.claude/settings.json 에 하네스 훅을 한 곳에서 등록한다.
맥(harness-mac-setup.sh)과 클라우드(cloud-setup.sh)가 이 스크립트를 함께 쓴다.

  python3 ~/ju-harness-public/scripts/harness-hooks-register.py           등록(백업 후 빠진 훅만 추가 — 이미 있으면 건드리지 않음)
  python3 ~/ju-harness-public/scripts/harness-hooks-register.py --check   빠진 훅 목록만(빠진 게 있으면 exit 1)
  python3 ~/ju-harness-public/scripts/harness-hooks-register.py --lang-only   언어 훅만(집행 훅 없이)
  python3 ~/ju-harness-public/scripts/harness-hooks-register.py --no-onfailure   DB 가드의 '실패하면 막기'를 뗀다(되돌리기용)
  python3 ~/ju-harness-public/scripts/harness-hooks-register.py --cloud   클라우드 실행(cloud-setup.sh 가 붙임) — '실패하면 막기'를 붙이지 않고, 붙어 있으면 뗀다
환경: JU_SETTINGS_PATH 로 대상 파일을 바꿀 수 있다(테스트용). JU_CC_VERSION 으로 Claude Code 버전 확인을 대신한다(테스트용).
      JU_DBGUARD_ONFAIL=0 은 늘 뗌, =1 은 클라우드에서도 버전 조건만 보고 붙임(기본은 비움).

실패하면 막기: DB 가드 훅에만 "onFailure": "block" 을 붙인다(Claude Code 2.1.295+).
  막는 범위는 훅이 시작 못 함·시간 초과·0/2 이외 종료 코드·해석 못 하는 출력이다. 훅 안에서 삼킨 오류(0 으로 끝남)는 그대로 통과한다 —
  "훅 오류는 세션을 막지 않는다"는 db-guard.sh·libs/ju_dbguard.py 설계는 유지. 2.1.294 이하는 이 키를 어떻게 다루는지 확인하지 못해
  버전을 확인할 수 있고 2.1.295 이상일 때만 넣고, 2.1.294 이하로 확인되면 이미 붙은 키를 뗀다. 버전을 모르면 그대로 둔다.
  훅 파일 확인: 명령 속 db-guard.sh 경로가 실제로 있을 때만 붙인다. 없으면(옛 경로·폴더 이동) 붙이지 않고, 이미 붙어 있으면 떼고 경고한다.
  클라우드: --cloud 또는 CLAUDE_CODE_REMOTE=true 이면 붙이지 않는다(붙어 있으면 뗀다). ju-harness-public을 고르지 않은 세션·스냅숏 재사용으로
  훅 경로가 사라질 수 있고, 없는 경로 + onFailure 는 Bash 를 전부 막는다(exit 127 →
  "blocking because onFailure is \"block\"").

  주의: 이 키가 붙은 PC 에서 하네스 폴더를 옮기거나 지우면 bash 가 127 로 끝나 Claude Code 의 Bash 명령이 전부 막힌다.
  복구(하네스 폴더가 있으면): python3 ~/ju-harness-public/scripts/harness-hooks-register.py --no-onfailure (한 번 뗌 — 다음 설정 실행 때
    훅 파일이 있으면 다시 붙는다. 계속 떼 두려면 JU_DBGUARD_ONFAIL=0)
  복구(하네스 폴더가 없으면 — 위 스크립트도 없다): Claude Code 밖 터미널에서 아래 중 하나. Claude Code 안이라면 Edit 도구는
    막히지 않으므로(막는 대상은 Bash·SQL MCP 뿐) Claude 에게 settings.json 의 그 줄을 지우게 해도 된다.
    ① 키만 지우기(python3 만 있으면 됨):
       cp ~/.claude/settings.json ~/.claude/settings.json.bak-manual && python3 -c "import json,os;p=os.path.expanduser('~/.claude/settings.json');d=json.load(open(p,encoding='utf-8'));[h.pop('onFailure',None) for gs in d.get('hooks',{}).values() for g in gs for h in g.get('hooks',[]) if 'db-guard' in h.get('command','')];json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)"
    ② 편집기로: ~/.claude/settings.json 에서 command 가 …/db-guard.sh 인 항목의 "onFailure": "block" 줄을 지운다(앞 줄 끝 쉼표도 정리).
    ③ 백업 복원: ~/.claude/settings.json.bak-* 중 "onFailure" 가 없는 가장 최근 것을 골라 cp 로 덮어쓴다(붙은 뒤 한 번 더 쓰였으면
       최신 백업에도 그 키가 있다. 그 뒤 바뀐 설정은 사라진다). README 11-1 에 고르는 명령이 있다.
"""
import datetime, json, os, re, shlex, shutil, sys

JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.environ.get("JU_SETTINGS_PATH") or os.path.expanduser("~/.claude/settings.json")
Q = shlex.quote   # 공백·한글 경로에서도 명령이 갈라지지 않게

# (이벤트, matcher 또는 None, 명령, 제한 초, 식별 문자열)
LANG = [
    ("UserPromptSubmit", None, f"bash {Q(JU + '/hooks/korean-lock.sh')}", 5, "korean-lock.sh"),
    ("SessionStart", "startup|resume|clear|compact", f"bash {Q(JU + '/hooks/korean-lock.sh')}", 5, "korean-lock.sh"),
    ("Stop", None, f"python3 {Q(JU + '/hooks/korean-guard.py')}", 10, "korean-guard.py"),
]
ENFORCE = [
    ("PreToolUse", "Agent|Task", f"bash {Q(JU + '/hooks/agent-budget.sh')}", 10, "agent-budget.sh"),
    ("SubagentStart", None, f"bash {Q(JU + '/hooks/mission-trace.sh')}", 10, "mission-trace.sh"),
    ("SubagentStop", None, f"bash {Q(JU + '/hooks/mission-trace.sh')}", 10, "mission-trace.sh"),
    ("Stop", None, f"bash {Q(JU + '/hooks/gate-enforce.sh')}", 10, "gate-enforce.sh"),
    ("UserPromptSubmit", None, f"bash {Q(JU + '/hooks/chief-intake.sh')}", 5, "chief-intake.sh"),
    ("SessionStart", "startup|resume|clear|compact", f"bash {Q(JU + '/hooks/harness-banner.sh')}", 5, "harness-banner.sh"),
    ("SessionStart", "startup|clear", f"bash {Q(JU + '/hooks/session-brief.sh')}", 90, "session-brief.sh"),  # 세션 시작 점검
    ("PreToolUse", "*", f"bash {Q(JU + '/hooks/watch.sh')} pre", 10, "watch.sh pre"),
    ("PostToolUse", "Bash", f"bash {Q(JU + '/hooks/watch.sh')} post", 10, "watch.sh post"),
    ("PreToolUse", "Bash|mcp__.*(sql|migration|postgres|supabase|mysql).*", f"bash {Q(JU + '/hooks/db-guard.sh')}", 10, "db-guard.sh"),
    # Codex 구독 인증 세션 간 보관함 — codex 호출 앞에서 최신본 받기·뒤와 턴 끝에서 갱신분 올리기
    ("PreToolUse", "Bash", f"bash {Q(JU + '/scripts/codex-vault.sh')} hook pre", 40, "codex-vault.sh hook pre"),
    ("PostToolUse", "Bash", f"bash {Q(JU + '/scripts/codex-vault.sh')} hook post", 40, "codex-vault.sh hook post"),
    ("Stop", None, f"bash {Q(JU + '/scripts/codex-vault.sh')} hook stop", 40, "codex-vault.sh hook stop"),
]


# 실패하면 막기를 붙이는 훅(식별 문자열)과 필요한 Claude Code 버전 — 다른 훅(시간 감시·소환 예산 등)에는 넣지 않는다
BLOCK_ON_FAIL = {"db-guard.sh"}
ONFAIL_MIN = (2, 1, 295)


def cc_version():
    """Claude Code 버전 (주, 부, 수) — 확인 못 하면 None. JU_CC_VERSION 이 있으면 그 값을 쓴다."""
    import subprocess
    raw = os.environ.get("JU_CC_VERSION")
    if raw is None:
        try:
            raw = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=10).stdout
        except Exception:
            return None
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", raw or "")
    return tuple(int(x) for x in m.groups()) if m else None


def is_cloud():
    """클라우드 실행인가 — cloud-setup.sh 의 --cloud 또는 원격 표지 CLAUDE_CODE_REMOTE=true."""
    return "--cloud" in sys.argv or os.environ.get("CLAUDE_CODE_REMOTE", "").lower() == "true"


def onfail_mode():
    """'add'(붙임) · 'remove'(뗌) · 'keep'(그대로) — --no-onfailure·클라우드(JU_DBGUARD_ONFAIL=1 이 아니면)·2.1.294 이하 확인이면 뗀다."""
    flag = os.environ.get("JU_DBGUARD_ONFAIL")
    if "--no-onfailure" in sys.argv or flag == "0":
        return "remove"
    if is_cloud() and flag != "1":
        return "remove"
    v = cc_version()
    if v is None:
        return "keep"
    return "add" if v >= ONFAIL_MIN else "remove"


def hook_file_ok(cmd, key):
    """명령 속 훅 파일(key 의 파일명이 실행되는 자리의 토큰)이 실제로 있는가 — 절대 경로(~·$VAR 풀어서)일 때만 확인 가능."""
    t = matched_token(cmd, key)
    if not t:
        return False
    p = os.path.expanduser(os.path.expandvars(t))
    return os.path.isabs(p) and os.path.isfile(p)


def onfail_fixes(hooks, specs, mode):
    """이미 등록된 훅 중 onFailure 를 붙이거나 떼야 하는 것 [(이벤트, 식별, 훅 dict, 'add'|'remove')] — 기존 PC settings 갱신 분기.
    훅 파일이 없는 명령(옛 경로)에는 붙이지 않고, 이미 붙어 있으면 뗀다 — 없는 파일 + block 은 Bash 전부를 막는다."""
    out = []
    for ev, _, _, _, key in specs:
        if key not in BLOCK_ON_FAIL:
            continue
        for g in hooks.get(ev, []):
            for h in (g.get("hooks") or []):
                if not matches(h.get("command"), key):
                    continue
                if mode == "add" and not hook_file_ok(h.get("command"), key):
                    print(f"경고: 훅 파일이 없어 '실패하면 막기'를 붙이지 않음 — {h.get('command')}"
                          + (" (붙어 있던 것을 뗌)" if "onFailure" in h else ""), file=sys.stderr)
                    if "onFailure" in h:
                        out.append((ev, key, h, "remove"))
                elif mode == "add" and h.get("onFailure") != "block":
                    out.append((ev, key, h, "add"))
                elif mode == "remove" and "onFailure" in h:
                    out.append((ev, key, h, "remove"))
    return out


SHELLS = {"bash", "sh", "zsh", "dash"}
RUNNERS = SHELLS | {"python3", "python", "exec", "env", "nice", "timeout"}
RUNNER_ARG = re.compile(r"\d+(\.\d+)?[smhd]?|[A-Za-z_][A-Za-z0-9_]*=.*")   # timeout 의 시간, env 의 변수=값


def matches(cmd, key):
    return matched_token(cmd, key) is not None


def matched_token(cmd, key):
    """명령을 셸 토큰으로 나눠 '<파일명> [인자]' 로 식별한다 — 인용된 경로(공백·한글)도 같게 본다.
    훅 파일이 실행되는 자리(명령 첫 단어 또는 실행기 바로 뒤)에 있을 때만 인정한다 — printf·echo 의 문자열은 실행이 아니다.
    셸의 '-c'·'-lc'·'-ec' 처럼 c 가 든 옵션 뒤 명령 문자열은 한 번 더 풀어 본다."""
    def toks(c):
        try:
            return shlex.split(c or "")
        except ValueError:
            return (c or "").split()
    tok = toks(cmd)
    for i, t in enumerate(tok[:-1]):
        if os.path.basename(t) in SHELLS:
            j = i + 1
            while j < len(tok) and tok[j].startswith("-"):
                if "c" in tok[j][1:] and j + 1 < len(tok):
                    tok = tok[:i] + toks(tok[j + 1]) + tok[j + 2:]
                    break
                j += 1
            break
    name, *args = key.split()
    for i, t in enumerate(tok):
        if os.path.basename(t) != name:
            continue
        k = i - 1
        while k >= 0 and (tok[k].startswith("-") or RUNNER_ARG.fullmatch(tok[k])):   # 옵션·'timeout 5s'·'env A=b' 인자는 건너뛰고 그 앞이 실행기일 때만
            k -= 1
        if i > 0 and (k < 0 or os.path.basename(tok[k]) not in RUNNERS):
            continue
        if tok[i + 1:i + 1 + len(args)] == args:
            return t
    return None


def has(groups, key):
    return any(matches(h.get("command"), key) for g in groups for h in (g.get("hooks") or []))


def covers(matcher, tool):
    """Claude Code matcher 는 정규식이다 — 문자열 모양을 추정하지 않고 실제로 맞춰 본다('^(Task|Bash)$' 등).
    없음·빈 값·'*' 는 전부. 정규식이 깨졌으면 그 대상은 안 걸린 것으로 본다(넓게 허용으로 간주하지 않음)."""
    if not matcher or matcher.strip() == "*":
        return True
    try:
        return re.fullmatch(matcher, tool) is not None
    except re.error:
        return matcher == tool


def lacking(groups, key, matcher):
    """key 훅이 등록됐지만 필요한 대상(spec matcher 의 '|' 대안) 중 어느 그룹에도 걸리지 않은 것들.
    spec matcher 가 단순 대안이 아니면(DB 가드 정규식 등) 검사하지 않는다."""
    if not matcher or matcher == "*" or not re.fullmatch(r"[A-Za-z0-9_]+(\|[A-Za-z0-9_]+)*", matcher):
        return set()
    need = set(matcher.split("|"))
    ms = [g.get("matcher") for g in groups if any(matches(h.get("command"), key) for h in (g.get("hooks") or []))]
    return {t for t in need if not any(covers(m, t) for m in ms)}


def main():
    check = "--check" in sys.argv
    specs = LANG if "--lang-only" in sys.argv else LANG + ENFORCE
    d = json.load(open(S, encoding="utf-8")) if os.path.exists(S) else {}
    hooks = d.setdefault("hooks", {})
    missing = [(ev, key) for ev, _, _, _, key in specs if not has(hooks.get(ev, []), key)]
    narrowed = [(ev, cmd, timeout, key, lack) for ev, matcher, cmd, timeout, key in specs
                if has(hooks.get(ev, []), key) for lack in [lacking(hooks.get(ev, []), key, matcher)] if lack]
    missing += [(ev, f"{key}(matcher 부족: {'|'.join(sorted(lack))})") for ev, _, _, key, lack in narrowed]
    mode = onfail_mode()
    fixes = onfail_fixes(hooks, specs, mode)
    if check:
        print("빠진 훅:", ", ".join(f"{ev}:{k}" for ev, k in missing) if missing else "없음")
        if fixes:
            print("실패하면 막기 갱신 필요:", ", ".join(f"{ev}:{k}({'붙임' if a == 'add' else '뗌'})" for ev, k, _, a in fixes))
        return 1 if (missing or fixes) else 0
    if not missing and not fixes and d.get("language") == "korean":
        print(f"훅 등록: 추가 0건(변경 없음) · 대상 {S}")   # 매 세션 실행돼도 백업이 쌓이지 않게
        return 0
    if os.path.exists(S):
        shutil.copy2(S, S + ".bak-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    else:
        os.makedirs(os.path.dirname(S), exist_ok=True)
    d["language"] = "korean"

    def entry(cmd, timeout, key):
        e = {"type": "command", "command": cmd, "timeout": timeout}
        if key in BLOCK_ON_FAIL and mode == "add":
            if hook_file_ok(cmd, key):
                e["onFailure"] = "block"
            else:
                print(f"경고: 훅 파일이 없어 '실패하면 막기'를 붙이지 않음 — {cmd}", file=sys.stderr)
        return e
    for _, _, h, act in fixes:   # 기존 PC: 이미 등록된 DB 가드 훅에 붙이거나 뗀다(그 훅 항목만 바꾸고 그룹·다른 훅은 그대로)
        if act == "add":
            h["onFailure"] = "block"
        else:
            h.pop("onFailure", None)
    for ev, cmd, timeout, key, lack in narrowed:   # 빠진 대상만 받는 새 그룹에 이 훅 하나만 — 기존 그룹(다른 사용자 훅)은 건드리지 않는다
        hooks[ev].append({"matcher": "|".join(sorted(lack)), "hooks": [entry(cmd, timeout, key)]})
    for ev, matcher, cmd, timeout, key in specs:
        groups = hooks.setdefault(ev, [])
        if has(groups, key):
            continue
        g = {"hooks": [entry(cmd, timeout, key)]}
        if matcher:
            g = {"matcher": matcher, **g}
        groups.append(g)
    tmp = S + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, S)
    na = sum(1 for f in fixes if f[3] == "add")
    extra = (f" · 실패하면 막기 붙임 {na}건·뗌 {len(fixes) - na}건" if fixes else "") + (" · 클라우드: 실패하면 막기 안 붙임" if is_cloud() else "")
    print(f"훅 등록: 추가 {len(missing)}건{extra} · 대상 {S}" + (" (언어 훅만)" if "--lang-only" in sys.argv else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
