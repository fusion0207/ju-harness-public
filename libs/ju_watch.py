#!/usr/bin/env python3
"""ju_watch.py — 시간 예산·같은 실패 반복 감시 (ju-harness-public 집행 훅).

  pre   PreToolUse(*):  ① 팀원(서브에이전트) 시간 예산 — 80% 경고, 초과 시 정리용 도구(Read·Write·Edit·SendMessage + 정리용 git add·commit 등)만 허용,
                          2배 초과 시 새 작업 거부(지금까지 결과로 반환하게)
                       ② 같은 Bash 명령이 같은 방식으로 5회 연속 실패했으면 그 명령을 거부
  post  PostToolUse(Bash): 실패 연속 횟수 기록 — 3회째 경고

  예산(분, 임무 등급별):
      크루 20/25 · 검증·QA·리뷰 30/38 · 팀장 60/75 (S·M·L / XL). 등급 = 열린 임무 mission.json(없으면 M).
      기본값은 JU_TIME_CREW·JU_TIME_REVIEW·JU_TIME_LEAD 로 바꿀 수 있고 XL 은 그 1.25배.
  초과 처리: 예산 도달 → 50% 자동 연장 1회(체크포인트 파일 요구) → 1.5배 정리 단계(정리 도구만) → 2배 새 작업 거부(정리 도구는 허용, 커밋·반환까지 막지 않음).
            정리용 Bash 판정은 따옴표를 인식하고 touch·mkdir 를 허용한다.
  반복: JU_FAIL_WARN=3 · JU_FAIL_BLOCK=5      끄기: JU_WATCH_DISABLED=1 (전체) · JU_ENFORCE_DISABLED=1
  상태: ~/.claude/cache/chief/watch/<session>.json (0600). 훅 오류는 허용 쪽으로 넘어간다.
  메인 세션(실장)은 시간 예산 대상이 아니다(사용자가 보고 있다) — 반복 실패 감시만 받는다.
"""
import datetime as _dt
import fcntl
import hashlib
import json
import os
import re
import shlex
import sys

try:   # 호칭·실장 이름 설정
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ju_persona import P as _PERSONA
except Exception:
    _PERSONA = {"user_title": "사용자님", "lead_name_ko": "실장"}
UT, LN = _PERSONA.get("user_title", "사용자님"), _PERSONA.get("lead_name_ko", "실장")


WRAPUP_TOOLS = {"Read", "Write", "Edit", "MultiEdit", "SendMessage", "Grep", "Glob", "TaskUpdate"}
# 반환(보고) 도구는 시간 초과·정리 단계·2배 초과와 무관하게 늘 허용한다.
#  보고를 막으면 결과가 사라지고 재소환 비용이 더 크다. 새 작업이 아니므로 시간 예산 대상이 아니다.
RETURN_TOOLS = {"SubagentHandback"}
# 정리용 git 명령.
#  끝난 일을 커밋해 남기는 것까지는 허용한다. 푸시·리셋·리베이스 같은 되돌리기 어려운 명령은 포함하지 않는다.
#  판정: `&&` 로 이은 단순 명령만 — 각 조각을 shlex 로 끊어 `cd <경로>` 또는 `git [-C <경로>] <허용 하위 명령> …`.
#  개행·; | & < > ` $( 는 거부. 이 훅은 보안 격리가 아니라 시간 예산 장치다(저장소 git 훅 실행은 막지 않음, 이유 CHANGELOG)
_GIT_SUBS = {"add", "commit", "status", "diff", "log", "show"}
_GIT_BAD_OPT = ("--ext-diff", "--textconv", "--exec", "--upload-pack", "--receive-pack", "--output")
def _wrapup_piece(toks):
    if len(toks) == 2 and toks[0] == "cd":
        return "cd"
    # 크루 완료 표지·체크포인트 폴더: touch <경로…> · mkdir [-p] <경로…> — `.done` 을 못 만들어 팀장이 대기에서 못 빠진 경우 대비
    if toks and toks[0] in ("touch", "mkdir") and len(toks) >= 2 and all(not t.startswith("-") or t == "-p" for t in toks[1:]):
        return "mark"
    if not toks or toks[0] != "git":
        return None
    i = 1
    if len(toks) > 2 and toks[1] == "-C":
        i = 3
    if i >= len(toks):
        return None
    sub = toks[i]
    if any(t.startswith(_GIT_BAD_OPT) for t in toks[i + 1:]):
        return None
    if sub in _GIT_SUBS or (sub == "stash" and toks[i + 1:i + 2] == ["push"]):
        return "git"
    return None
def _nl_outside_quotes(cmd):
    """따옴표 밖 개행·주석은 거부한다 — shlex 는 개행을 공백으로 삼키고, bash 주석(# …) 속 따옴표를
    따옴표 시작으로 오인하면 다음 줄 명령이 통과한다(`git status # "` ↵ `printf …` ↵ `# "`).
    따옴표 밖 `#`(낱말 첫 글자)·백슬래시 줄 이음도 보수적으로 거부한다."""
    q, esc, prev = None, False, " "
    for ch in cmd:
        if esc:
            if ch in "\n\r" and q is None:
                return True
            esc = False; prev = ch; continue
        if ch == "\\" and q != "'":
            esc = True; continue
        if q:
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
        elif ch in "\n\r":
            return True
        elif ch == "#" and prev.isspace():
            return True
        prev = ch
    return q is not None   # 닫히지 않은 따옴표도 거부
_OPS = {"&&", ";", "|", "||", "&", ">", ">>", "<", "<<", "<<<", "(", ")", "|&", ">&", "<&", ";;"}
def _split_and(cmd):
    """따옴표를 존중해 토큰으로 끊고 `&&` 로만 이어진 조각 목록을 돌려준다. 다른 연산자가 따옴표 밖에 있으면 None.
   """
    lx = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lx.whitespace_split = True
    lx.commenters = ""
    pieces, cur = [], []
    for t in lx:
        if t == "&&":
            pieces.append(cur); cur = []
        elif t in _OPS or (t and set(t) <= set("&|;<>()")):
            return None
        else:
            cur.append(t)
    pieces.append(cur)
    return pieces
def wrapup_ok(tool, tin, tools=None):
    """정리 단계에서 쓸 수 있는 도구인가 — tools(기본 WRAPUP_TOOLS) + 정리용 git(add·commit·status·diff·log·show·stash push) + touch·mkdir"""
    if tool in (WRAPUP_TOOLS if tools is None else tools):
        return True
    if tool != "Bash":
        return False
    cmd = str((tin or {}).get("command") or "")
    # 명령 치환·백틱은 따옴표 안이어도 실행되므로 거부(커밋 메시지는 `git commit -F <파일>` — 파일은 Write 로)
    if not cmd.strip() or "`" in cmd or "$(" in cmd or _nl_outside_quotes(cmd):
        return False
    try:
        pieces = _split_and(cmd)
    except ValueError:
        return False
    if not pieces or any(not p for p in pieces):
        return False
    kinds = [_wrapup_piece(p) for p in pieces]
    return all(kinds) and ("git" in kinds or "mark" in kinds)
# 2배 초과 = 새 작업 거부, 정리(결과 쓰기·읽기·보고·커밋)만 — 검색(Grep·Glob)은 뺀다
HARD_TOOLS = {"Read", "Write", "Edit", "MultiEdit", "SendMessage", "TaskUpdate"}
REVIEW_RE = re.compile(r"(verifier|reviewer|critic|synthesizer|qa|strategist)", re.I)
LEAD_RE = re.compile(r"(-lead$|-lead-|squad-leader)")
FAIL_RE = re.compile(r"(\bFAIL(ED)?\b|(?<!\b0 )\bfailed\b|\b[1-9]\d* failing\b|Error:|ERR!|Traceback \(most recent|exit code [1-9]|Command failed|AssertionError|panicked at)")
VIEW_RE = re.compile(r"^\s*(grep|rg|cat|head|tail|less|ls|find|wc|sed -n|awk|jq|echo|printf|git (log|diff|show|status|grep)|python3 -c ['\"]print)\b")   # 출력에 'Error' 가 있어도 실패가 아닌 조회 명령
KST = _dt.timezone(_dt.timedelta(hours=9))


def env_i(k, d):
    try:
        return int(os.environ.get(k, d))
    except ValueError:
        return d


def now():
    return _dt.datetime.now(KST)


def state_path(session):
    base = os.environ.get("JU_WATCH_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "cache", "chief", "watch")
    os.makedirs(base, mode=0o700, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session or "nosession")[:80]
    return os.path.join(base, f"{safe}.json")


class State:
    """세션 상태 파일을 잠그고 읽고 쓴다(병렬 팀원 동시 호출 대비)."""
    def __init__(self, session):
        self.p = state_path(session)
        fd = os.open(self.p, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
        self.f = os.fdopen(fd, "r+")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        try:
            self.d = json.loads(self.f.read() or "{}")
        except ValueError:
            self.d = {}
        self.d.setdefault("agents", {}); self.d.setdefault("fails", {})

    def save(self):
        self.f.seek(0); self.f.truncate(); self.f.write(json.dumps(self.d, ensure_ascii=False)); self.f.flush()

    def close(self):
        fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()


def who(agent_type):
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ju_enforce as E   # 호칭(NICK)만 빌린다
        n = E.nick(agent_type)
        return f"{n}({agent_type})" if n else agent_type
    except Exception:
        return agent_type


GRADE_SCALE = {"crew": {"XL": 1.25}, "review": {"XL": 1.25}, "lead": {"XL": 1.25}}   # S·M·L 은 기본 그대로, XL 만 25%


def grade_of(d):
    """열린 임무의 등급(S·M·L·XL). 없거나 24시간 지난 임무면 M. JU_WATCH_GRADE 로 고정 가능(시험용)."""
    g = (os.environ.get("JU_WATCH_GRADE") or "").upper()
    if g in ("S", "M", "L", "XL"):
        return g
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ju_enforce as E
        m = E.mission_load(d.get("cwd") or os.getcwd())
        if m and m.get("status") == "open" and not m.get("_stale") and m.get("grade") in ("S", "M", "L", "XL"):
            return m["grade"]
    except Exception:
        pass
    return "M"


def budget_min(agent_type, grade="M"):
    t = agent_type or ""
    if LEAD_RE.search(t):
        role, base = "lead", env_i("JU_TIME_LEAD", 60)
    elif REVIEW_RE.search(t):
        role, base = "review", env_i("JU_TIME_REVIEW", 30)
    else:
        role, base = "crew", env_i("JU_TIME_CREW", 20)
    return int(round(base * GRADE_SCALE[role].get(grade, 1.0)))


def cmd_key(cmd):
    c = re.sub(r"\s+", " ", (cmd or "").strip())
    return hashlib.sha1(c.encode()).hexdigest()[:16], c[:120]


def emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False)); sys.stdout.flush()


def pre(d):
    tool = d.get("tool_name") or ""
    agent_id, agent_type = d.get("agent_id") or "", d.get("agent_type") or ""
    session = d.get("session_id") or ""
    if not agent_id and tool != "Bash":
        return 0                                  # 메인 세션의 Bash 외 도구 — 볼 것 없음(빠른 경로)
    st = State(session)
    try:
        # ② 같은 실패 반복(Bash)
        if tool == "Bash":
            k, short = cmd_key((d.get("tool_input") or {}).get("command"))
            n = int(st.d["fails"].get(f"{agent_id}:{k}", {}).get("n", 0))
            if n >= env_i("JU_FAIL_BLOCK", 5):
                emit({"systemMessage": f"⛔ 같은 명령 {n}회 연속 실패 — 거부: {short}",
                      "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                       "permissionDecisionReason": f"[watch] 이 명령은 같은 방식으로 {n}회 연속 실패했다: `{short}`. 같은 명령을 다시 돌리지 말고 "
                       f"① 실패 원인(로그·환경·데이터)을 먼저 분석해 접근을 바꾸거나 ② 지금까지 결과와 실패 내용을 정리해 상위(팀장·{LN})에 반환한다. (JU_FAIL_BLOCK)"}})
                return 0
        # ① 팀원 시간 예산
        if not agent_id:
            return 0
        if tool in RETURN_TOOLS:
            return 0                              # 반환은 늘 허용(위 RETURN_TOOLS 주석)
        a = st.d["agents"].setdefault(agent_id, {"type": agent_type, "first": now().isoformat(), "warned": False})
        a["last"] = now().isoformat()   # 하트비트 — 끊긴 팀원 판정은 경과 시간이 아니라 마지막 활동으로
        if not a.get("grade"):
            a["grade"] = grade_of(d)               # 소환 때 등급으로 고정
        elapsed = (now() - _dt.datetime.fromisoformat(a["first"])).total_seconds() / 60
        b = budget_min(agent_type, a["grade"])
        label = who(agent_type)
        if elapsed >= b and not a.get("extended"):
            # 자동 연장 1회(50%) — 끊고 다시 처음부터 도는 비용이 더 크다. 대신 체크포인트를 먼저 남긴다
            a["extended"] = True; st.save()
            emit({"systemMessage": f"⏱ {label} 예산 {b}분 도달({elapsed:.0f}분) — {round(b * 0.5)}분 자동 연장 1회",
                  "hookSpecificOutput": {"hookEventName": "PreToolUse",
                   "additionalContext": f"[watch] 시간 예산 {b}분(등급 {a['grade']})에 도달해 {round(b * 0.5)}분을 한 번 연장했다. 다음 도구를 쓰기 전에 "
                   f"작업 폴더(_workspace/ 또는 scratchpad)에 checkpoint-<역할>.md 로 ① 끝난 일 ② 남은 일 ③ 이어서 시작할 명령·파일을 적어라 — "
                   f"끊겨도 다음 소환이 처음부터가 아니라 여기서 이어간다. 연장분 안에 끝나지 않으면 정리 단계로 넘어간다."}})
            return 0
        b_eff = b * 1.5 if a.get("extended") else b
        tin = d.get("tool_input") or {}
        if elapsed >= b * 2 and not wrapup_ok(tool, tin, HARD_TOOLS):
            st.save()
            emit({"systemMessage": f"⛔ {label} 시간 예산 2배 초과({elapsed:.0f}분/{b}분, 연장 포함) — 새 작업 중지",
                  "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                   "permissionDecisionReason": f"[watch] 시간 예산의 2배({elapsed:.0f}분/{b}분, 자동 연장 포함)를 넘겼다. 새 작업은 멈추고 지금까지 결과·미완료 항목·막힌 원인을 "
                   f"반환 메시지로 정리해 즉시 종료한다(상위가 재편성한다). 결과 파일 쓰기·보고·정리용 git(add·commit -F <파일>)·touch(.done)는 계속 쓸 수 있다. (JU_TIME_*)"}})
            return 0
        if elapsed >= b_eff:
            if not a.get("over"):
                a["over"] = True
            st.save()
            if not wrapup_ok(tool, tin):
                emit({"systemMessage": f"⏱ {label} 시간 예산 초과({elapsed:.0f}분/{b}분) — 정리 단계",
                      "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                       "permissionDecisionReason": f"[watch] 시간 예산 초과({elapsed:.0f}분/{b}분, 자동 연장 1회 사용). 새 작업(명령 실행·검색·소환)은 멈추고 정리만 한다 — 결과 파일 쓰기(Write/Edit)·읽기·정리용 git(add·commit·status·diff·log)·touch·mkdir 만 허용 — 커밋 메시지에 명령 치환($(…)·heredoc)을 쓰지 말고 Write 로 파일에 써서 `git commit -F <파일>`. "
                       f"지금까지 결과와 '미완료 항목·이유'를 남기고 반환하라. 정말 더 필요하면 반환 메시지에 추가 시간과 근거를 요청한다. (JU_TIME_*)"}})
            return 0
        if elapsed >= b * 0.8 and not a.get("warned"):
            a["warned"] = True; st.save()
            emit({"systemMessage": f"⏱ {label} {elapsed:.0f}분 경과 — 예산 {b}분의 80%",
                  "hookSpecificOutput": {"hookEventName": "PreToolUse",
                   "additionalContext": f"[watch] 시간 예산 {b}분 중 {elapsed:.0f}분 사용(80%). 지금 체크포인트를 남겨라 — ① 끝난 변경을 커밋(`git add … && git commit -F <메시지 파일>`) "
                   f"② _workspace/checkpoint-<역할>.md 에 끝난 일·남은 일·이어서 시작할 명령 ③ 크루면 결과 파일 + `.done`. 예산을 넘겨도 결과 쓰기·커밋·touch·반환은 막히지 않는다 — "
                   f"막히는 것은 새 명령 실행·검색·소환이다. 끝나지 않을 부분은 미완료로 적어 반환한다."}})
            return 0
        st.save()
        return 0
    finally:
        st.close()


def last_activity(session, agent_id):
    """팀원의 마지막 도구 호출 시각(datetime) — 기록이 없으면 None. 잠그지 않고 읽기만 한다."""
    try:
        with open(state_path(session), encoding="utf-8") as f:
            a = (json.load(f).get("agents") or {}).get(agent_id) or {}
        return _dt.datetime.fromisoformat(a.get("last") or a.get("first"))
    except Exception:
        return None


def post(d):
    if (d.get("tool_name") or "") != "Bash":
        return 0
    ti, tr = d.get("tool_input") or {}, d.get("tool_response")
    k, short = cmd_key(ti.get("command"))
    if not short or VIEW_RE.match(short):
        return 0
    # 실패 판정: 종료 코드가 있으면 그걸로, 없으면 출력의 실패 표지
    failed = None
    if isinstance(tr, dict):
        for key in ("exit_code", "exitCode", "returncode", "code"):
            if isinstance(tr.get(key), int):
                failed = tr[key] != 0; break
        if failed is None:
            if tr.get("interrupted"):
                failed = True
            else:
                text = " ".join(str(tr.get(x, "")) for x in ("stdout", "stderr", "output", "error"))
                failed = bool(FAIL_RE.search(text))
    elif isinstance(tr, str):
        failed = bool(FAIL_RE.search(tr))
    if failed is None:
        return 0
    agent_id = d.get("agent_id") or ""
    st = State(d.get("session_id") or "")
    try:
        key = f"{agent_id}:{k}"
        if not failed:
            st.d["fails"].pop(key, None); st.save(); return 0
        rec = st.d["fails"].setdefault(key, {"n": 0, "cmd": short})
        rec["n"] = int(rec["n"]) + 1; rec["last"] = now().isoformat(); st.save()
        n, warn, block = rec["n"], env_i("JU_FAIL_WARN", 3), env_i("JU_FAIL_BLOCK", 5)
        if n >= warn:
            label = who(d.get("agent_type") or "") if agent_id else LN
            emit({"systemMessage": f"⚠ {label} 같은 명령 {n}회 연속 실패 — {short}",
                  "hookSpecificOutput": {"hookEventName": "PostToolUse",
                   "additionalContext": f"[watch] `{short}` 이(가) 같은 방식으로 {n}회 연속 실패했다({block}회째부터 거부). 다시 돌리기 전에 실패 원인을 분석하고 접근을 바꿔라 "
                   f"— 환경(서버·DB·의존성)·데이터·테스트 자체 문제인지 구분하고, 해결이 안 되면 결과를 정리해 반환한다."}})
        return 0
    finally:
        st.close()


def main(argv):
    if os.environ.get("JU_WATCH_DISABLED") == "1" or os.environ.get("JU_ENFORCE_DISABLED") == "1":
        return 0
    try:
        d = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(d, dict):
        return 0
    mode = argv[0] if argv else "pre"
    return pre(d) if mode == "pre" else post(d)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        sys.stderr.write(f"[ju_watch] 오류 — 허용으로 진행: {e}\n")
        sys.exit(0)
