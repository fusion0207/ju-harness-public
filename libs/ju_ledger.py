#!/usr/bin/env python3
"""ju_ledger.py — 임무 원장(실제로 일하고 얼마 썼나) · 합동 검토 비용.

임무를 `mission.sh close` 로 닫을 때 한 줄을 원장에 남긴다. 기록 항목:
  ① 팀별 토큰 합계 — 세션 기록(~/.claude/projects/**/<세션>.jsonl · <세션>/subagents/agent-*.jsonl, 메시지 id 중복 제거,
     임무 open~close 시각 안)을 역할 파일 접두어(research-* → research)로 팀 단위 합산. 메인 세션은 '실장'.
     세션 기록이 없으면 트레이스 stop 토큰(팀원별 최댓값 — 재개된 팀원의 누적 중복 방지)으로 대신하고 tokens_src 에 적는다.
  ② 커밋 수 ③ 코드 줄 수(추가·삭제) — 대상 저장소(mission open 의 repo=, 없으면 D 의 git 저장소)의 open HEAD..close HEAD, 병합 커밋 제외.
  ④ 합동 검토 비용 — 의견서 표지 `[합동 검토 의견서]` 로 시작한 팀원(세션 기록 첫 입력 또는 트레이스 spawn 의 jr 표시)·
     샘(call-codex 기록의 jr) 별 토큰·소요, 합의(mission.sh jr) 뒤 방향 변경 여부(mission.sh jr change).

  python3 ~/ju-harness-public/libs/ju_ledger.py show [--days 7] [--json]     원장 표(주간 점검 1-2절)
  python3 ~/ju-harness-public/libs/ju_ledger.py show --repo <저장소> [--days N | --since <ISO>] [--table|--json] [--sync]
        저장소 원장(docs/harness/ledger/*.jsonl, 커밋되는 요약) 표. --table 은 인계 기록의 '임무 표'. --sync 면 먼저 컨테이너 원장을 옮긴다
  python3 ~/ju-harness-public/libs/ju_ledger.py sync --repo <저장소>           컨테이너 원장 → 저장소 원장(이미 있는 임무는 건너뜀)
원장 파일: JU_LEDGER (기본 ~/.claude/work-log/ledger.jsonl, 0600). 세션 기록 위치: JU_TRANSCRIPT_DIR(기본 ~/.claude/projects).
이 모듈은 실패해도 임무 닫기를 막지 않는다(호출부가 예외를 삼킨다).
"""
import collections
import datetime as _dt
import glob
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
LEDGER = os.environ.get("JU_LEDGER") or os.path.join(HOME, ".claude", "work-log", "ledger.jsonl")
try:   # 실장 이름 설정
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ju_persona import P as _PERSONA
except Exception:
    _PERSONA = {"lead_name_ko": "실장"}
LN = _PERSONA.get("lead_name_ko", "실장")

PROJ = os.environ.get("JU_TRANSCRIPT_DIR") or os.path.join(HOME, ".claude", "projects")
CODEX_LOG = os.environ.get("JU_CODEX_USAGE") or os.path.join(HOME, ".claude", "work-log", "codex-usage.jsonl")
JR_MARK = "[합동 검토 의견서]"
KNOWN_TEAMS = ("research", "webdev", "audit", "datapipe", "campaign", "strategy", "design", "youtube", "cost", "ops", "lib")
NICK = {"research": "가트너", "webdev": "에반", "audit": "밥", "datapipe": "랄프", "campaign": "데이비드", "strategy": "마이클",
        "design": "조니", "youtube": "지미", "cost": "월튼", "ops": "토니", "lib": "듀이",
        "main": LN, "squad": f"{LN} 편성", "strategist": "찰리", "gate": "게이트(V①V②)", "codex": "샘", "other": "기타"}


# ---------- 공통 ----------
def parse_teams(s):
    """팀 칸('research,strategy' · 'research-team→strategy-team' · 'webdev-pipeline')에서 실제 팀 이름만 순서대로. chief·squad 는 팀이 아니다."""
    out = []
    for w in re.findall(r"[a-z]+", (s or "").lower()):
        if w in KNOWN_TEAMS and w not in out:
            out.append(w)
    return out


def team_of(agent_type):
    """역할 파일 이름 → 팀 단위 키. main=메인 세션(실장)."""
    t = (agent_type or "").strip()
    if t in ("", "main"):
        return "main"
    if t == "chief-strategist":
        return "strategist"
    if t.startswith("chief-verifier"):
        return "gate"
    if t == "chief-squad-leader":
        return "squad"
    p = t.split("-")[0]
    return p if p in KNOWN_TEAMS else "other"


def label(k):
    return f"{NICK[k]}({k})" if k in NICK and k not in ("main", "other") else NICK.get(k, k)


def _ts(s):
    try:
        d = _dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.astimezone()
    except Exception:
        return None


def _under(p, root):
    return p == root or p.startswith(root.rstrip(os.sep) + os.sep)


def _now():
    return _dt.datetime.now().astimezone()


def tok_sum(u):
    return sum(int(u.get(k) or 0) for k in ("in", "cache_read", "cache_write", "out")) if u else 0


# ---------- 저장소 ----------
def _git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=30)
    return r.stdout.strip() if r.returncode == 0 else None


def repo_root(path):
    try:
        return _git(path, "rev-parse", "--show-toplevel")
    except Exception:
        return None


def repo_head(repo):
    try:
        return _git(repo, "rev-parse", "HEAD")
    except Exception:
        return None


def resolve_repos(spec, D, cwd):
    """open 의 repo= 값(쉼표로 여럿) → [{path, head}]. 없으면 D(없으면 cwd)가 속한 git 저장소 하나."""
    paths = [os.path.abspath(os.path.expanduser(x)) for x in (spec or "").split(",") if x.strip()]
    if not paths:
        r = repo_root(D) if os.path.isdir(D) else None
        r = r or repo_root(cwd)
        paths = [r] if r else []
    out = []
    for p in paths:
        root = repo_root(p) or p
        out.append({"path": root, "head": repo_head(root)})
    return out


def git_stats(repo, base, since=None):
    """base..HEAD 병합 제외 커밋 수·추가·삭제 줄·바뀐 파일 수. base 가 없으면(구버전 open) since 이후 HEAD 커밋으로 대신. 못 세면 None."""
    if not repo or not (base or since):
        return None
    try:
        head = repo_head(repo)
        if head is None:
            return None
        rng = [f"{base}..HEAD"] if base else [f"--since={since}", "HEAD"]
        n = _git(repo, "rev-list", "--no-merges", "--count", *rng)
        ns = _git(repo, "log", "--no-merges", "--numstat", "--format=", *rng)
        if n is None or ns is None:
            return None
        add = dele = 0
        files = set()
        for line in ns.splitlines():
            parts = line.split("\t")
            if len(parts) == 3:
                a, b, f = parts
                if f.startswith(REPO_DIR + "/"):   # 저장소 원장 자체(docs/harness/ledger)는 일한 줄 수에 넣지 않는다
                    continue
                add += int(a) if a.isdigit() else 0
                dele += int(b) if b.isdigit() else 0
                files.add(f)
        return {"path": repo, "base": base[:12] if base else f"since {since}", "head": head[:12], "commits": int(n), "add": add, "del": dele, "files": len(files)}
    except Exception:
        return None


# ---------- 토큰 ----------
def _first_user_text(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if i > 40:
                    break
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if r.get("type") != "user":
                    continue
                c = (r.get("message") or {}).get("content")
                if isinstance(c, str):
                    return c
                if isinstance(c, list):
                    return " ".join(x.get("text") or "" for x in c if isinstance(x, dict))
    except OSError:
        pass
    return ""


def session_files(sid):
    fs = set(glob.glob(os.path.join(PROJ, "*", f"{sid}.jsonl")))
    fs.update(glob.glob(os.path.join(PROJ, "*", sid, "**", "agent-*.jsonl"), recursive=True))
    return sorted(fs)


def transcript_usage(sessions, t0, t1):
    """세션 기록에서 [t0, t1] 사이 assistant usage — 파일(팀원)별 [{seat, team, jr, tok, first, last}]. 메시지 id 로 전역 중복 제거."""
    seen, out = set(), []
    for sid in sessions:
        for p in session_files(sid):
            seat = "main"
            if "subagents" in p or os.path.basename(p).startswith("agent-"):
                try:
                    seat = json.load(open(p[:-6] + ".meta.json", encoding="utf-8")).get("agentType") or "other"
                except Exception:
                    seat = "other"
            jr = seat != "main" and JR_MARK in _first_user_text(p)[:400]
            tok, cr, first, last = 0, 0, None, None
            try:
                fh = open(p, encoding="utf-8", errors="ignore")
            except OSError:
                continue
            with fh:
                for line in fh:
                    if '"usage"' not in line:
                        continue
                    try:
                        r = json.loads(line)
                    except Exception:
                        continue
                    msg = r.get("message") if isinstance(r.get("message"), dict) else {}
                    u = msg.get("usage")
                    ts = _ts(r.get("timestamp"))
                    if not u or ts is None or ts < t0 or ts > t1:
                        continue
                    mid = msg.get("id") or r.get("uuid")
                    if mid in seen:
                        continue
                    seen.add(mid)
                    cr += int(u.get("cache_read_input_tokens") or 0)
                    tok += int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0) + \
                        int(u.get("cache_creation_input_tokens") or 0) + int(u.get("output_tokens") or 0)
                    first = ts if first is None or ts < first else first
                    last = ts if last is None or ts > last else last
            if tok:
                out.append({"seat": seat, "team": team_of(seat), "jr": jr, "tok": tok, "nc": tok - cr,
                            "sec": round((last - first).total_seconds()) if first and last else 0, "first": first})
    return out


def trace_usage(trace, sessions, t0, t1):
    """세션 기록이 없을 때: 트레이스 stop 토큰(팀원별 최댓값). 의견서 여부는 같은 종류 spawn(jr) 과 순서로 잇는다."""
    pend = collections.defaultdict(list)   # agent_type → [jr flag…] (spawn 순)
    jr_of, best, seat_of, sec_of, first_of, nc_of = {}, {}, {}, {}, {}, {}
    for r in trace:
        ts = _ts(r.get("ts"))
        if ts is None or ts < t0 or ts > t1 or (sessions and r.get("session_id") and r.get("session_id") not in sessions):
            continue
        ev = r.get("event")
        if ev == "spawn" and r.get("decision") == "allow":
            pend[r.get("subagent_type") or ""].append(bool(r.get("jr")))
        elif ev == "start":
            q = pend.get(r.get("agent_type") or "")
            jr_of[r.get("agent_id")] = q.pop(0) if q else False
            first_of[r.get("agent_id")] = ts
        elif ev == "stop" and r.get("tokens"):
            a = r.get("agent_id")
            t = tok_sum(r["tokens"])
            if t > best.get(a, -1):
                best[a] = t
                nc_of[a] = t - int(r["tokens"].get("cache_read") or 0)
                seat_of[a] = r.get("agent_type") or "other"
                sec_of[a] = r.get("duration_s") or 0
    return [{"seat": seat_of[a], "team": team_of(seat_of[a]), "jr": jr_of.get(a, False), "tok": t, "nc": nc_of.get(a, t), "sec": sec_of.get(a, 0),
             "first": first_of.get(a)} for a, t in best.items()]


def codex_rows(t0, t1):
    rows = []
    try:
        with open(CODEX_LOG, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                ts = _ts(r.get("ts"))
                if ts and t0 <= ts <= t1:
                    rows.append(r)
    except OSError:
        pass
    return rows


# ---------- 원장 한 줄 ----------
def build_row(m, trace):
    t0 = _ts(m.get("opened_at")) or _now()
    t1 = (_ts(m.get("closed_at")) or _now()) + _dt.timedelta(seconds=1)   # 시각이 초 단위로 잘려 기록되므로 끝을 1초 연다
    sessions = set(x for x in (m.get("session_ids") or []) if x)
    for r in trace:
        ts = _ts(r.get("ts"))
        if ts and t0 <= ts <= t1 and r.get("session_id") and r.get("event") in ("spawn", "start", "stop"):
            sessions.add(r["session_id"])
    seats = transcript_usage(sorted(sessions), t0, t1) if sessions else []
    src = "transcript" if seats else "none"
    if not seats:
        seats = trace_usage(trace, sessions, t0, t1)
        src = "trace" if seats else "none"
    by_team, by_team_nc = collections.Counter(), collections.Counter()   # nc = 캐시 읽기 제외
    for s in seats:
        by_team[s["team"]] += s["tok"]
        by_team_nc[s["team"]] += s.get("nc", s["tok"])
    roots = [os.path.realpath(x) for x in [m.get("cwd"), m.get("D")] + [g.get("path") for g in (m.get("repos") or [])] if x]
    cx = [r for r in codex_rows(t0, t1) if any(_under(os.path.realpath(r.get("cwd") or "/"), x) for x in roots)]
    cx_tok = sum(int(r.get("tokens") or 0) for r in cx)
    if cx_tok:
        by_team["codex"] += cx_tok
        by_team_nc["codex"] += cx_tok - sum(int(r.get("cached") or 0) for r in cx)   # Codex input_tokens 는 캐시 입력을 포함한다
    specs = m.get("repos")
    if specs is None:     # repo 기록이 없는 임무(이 기능 이전에 연 임무) — D 의 저장소에서 open 시각 이후 커밋으로 센다
        specs = [{"path": x["path"], "head": None} for x in resolve_repos("", m.get("D") or "", m.get("cwd") or os.getcwd())]
    repos = [g for g in (git_stats(x.get("path"), x.get("head"), since=m.get("opened_at")) for x in specs) if g]
    jr = m.get("jr") or {}
    jr_seats = [s for s in seats if s["jr"]]
    jr_cx = [r for r in cx if r.get("jr")]
    jr_out = None
    if jr or jr_seats or jr_cx or m.get("jr_skip"):
        part = collections.defaultdict(lambda: {"tok": 0, "nc": 0, "sec": 0, "n": 0})
        for s in jr_seats:
            p = part[s["seat"]]
            p["tok"] += s["tok"]; p["nc"] += s.get("nc", s["tok"]); p["sec"] += s["sec"]; p["n"] += 1
        for r in jr_cx:
            p = part["codex(샘)"]
            p["tok"] += int(r.get("tokens") or 0); p["nc"] += int(r.get("tokens") or 0) - int(r.get("cached") or 0)
            p["sec"] += int(r.get("sec") or 0); p["n"] += 1
        starts = [s["first"] for s in jr_seats if s.get("first")]
        at = _ts(jr.get("at"))
        jr_out = {"held": bool(jr), "skip": (m.get("jr_skip") or {}).get("reason"), "opinions": len(jr_seats) + len(jr_cx),
                  "tok": sum(p["tok"] for p in part.values()), "tok_nc": sum(p["nc"] for p in part.values()), "by_seat": dict(part),
                  "minutes": round((at - min(starts)).total_seconds() / 60, 1) if at and starts else None,
                  "grade_final": jr.get("grade_final"), "lead": jr.get("lead"), "collab": jr.get("collab") or [],
                  "contract": jr.get("contract"), "changed": len(jr.get("changes") or []) > 0 if jr else None,
                  "changes": [c.get("note") for c in (jr.get("changes") or [])]}
    total = sum(by_team.values())
    return {"ts": _now().isoformat(timespec="seconds"), "D": m.get("D"), "team": m.get("team"),
            "grade": m.get("grade"), "grade_provisional": m.get("grade_provisional") or m.get("grade"),
            "verdict": m.get("gate_result"), "note": m.get("note"), "opened_at": m.get("opened_at"), "closed_at": m.get("closed_at"),
            "minutes": round((t1 - t0).total_seconds() / 60, 1),
            "tokens": {"total": total, "total_nc": sum(by_team_nc.values()), "by_team": dict(by_team.most_common()),
                       "by_team_nc": {k: by_team_nc[k] for k, _ in by_team.most_common()}, "src": src, "sessions": len(sessions)},
            "repos": repos, "commits": sum(g["commits"] for g in repos) if repos else None,
            "lines_add": sum(g["add"] for g in repos) if repos else None, "lines_del": sum(g["del"] for g in repos) if repos else None,
            "jr_due": bool(m.get("jr_due")), "jr_required": bool(m.get("jr_required")), "jr": jr_out,
            "teams": m.get("teams") or parse_teams(m.get("team") or ""), "lite": bool(m.get("lite")), "direct": bool(m.get("direct")),
            "jr_suggest": m.get("jr_suggest") or None}


def append(row):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    try:
        os.chmod(LEDGER, 0o600)
    except OSError:
        pass


def fmt_tok(n):
    if n is None:
        return "-"
    return f"{n / 1e6:.2f}M" if n >= 1e6 else (f"{n / 1e3:.0f}k" if n >= 1e3 else str(n))


def one_line(row):
    t = row["tokens"]
    s = f"[원장] 토큰 {fmt_tok(t['total'])} · 캐시 읽기 제외 {fmt_tok(t.get('total_nc'))}({t['src']}, 팀 {len(t['by_team'])})"
    if row.get("commits") is not None:
        s += f" · 커밋 {row['commits']} · +{row['lines_add']}/−{row['lines_del']}줄"
    else:
        s += " · 커밋 -(저장소 미식별)"
    j = row.get("jr")
    if j and j.get("held"):
        s += f" · 합동 검토 의견서 {j['opinions']}건 {fmt_tok(j['tok'])}(캐시 제외 {fmt_tok(j.get('tok_nc'))})" + (f"·{j['minutes']}분" if j.get("minutes") is not None else "") + \
             f" · 합의 뒤 방향 변경 {'있음' if j.get('changed') else '없음'}"
    elif j and j.get("skip"):
        s += f" · 합동 검토 생략({j['skip']})"
    elif row.get("jr_due"):
        s += " · 합동 검토 조건 충족·미실시"
    return s


# ---------- 저장소 원장 ----------
# 클라우드 컨테이너의 ~/.claude/work-log 는 세션이 끝나거나 컨테이너가 재시작되면 사라진다(스냅숏 복원). 2주 효과 점검이 되도록
# 임무 요약을 대상 저장소 docs/harness/ledger/<YYYY-MM>.jsonl 에도 남긴다 — open 때 'open' 행, close 때 'closed' 행(같은 id, 뒤가 이긴다).
# 개인정보·비밀값이 들어갈 수 있는 자유 서술은 싣지 않는다: 경로는 저장소 기준 상대 경로, 사유는 80자, 방향 변경 내용은 건수만.
# 커밋은 하지 않는다 — 다음 코드 커밋이나 인계 커밋(skills/handoff)에 묶인다(문서만 바뀐 단독 푸시로 CI 분을 쓰지 않게). 끄기 JU_LEDGER_REPO=0
REPO_DIR = os.path.join("docs", "harness", "ledger")


def mission_id(src):
    import hashlib
    return hashlib.sha1(f"{src.get('opened_at')}|{src.get('D')}".encode()).hexdigest()[:10]


def _rel(path, repo):
    try:
        rp, rr = os.path.realpath(path or ""), os.path.realpath(repo)
        return os.path.relpath(rp, rr) if _under(rp, rr) else os.path.basename(rp.rstrip(os.sep))
    except Exception:
        return ""


def _cut(t, n=80):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n - 1] + "…"


def repo_row(src, repo, status):
    """임무 파일(open) 또는 원장 행(closed)을 저장소에 남길 요약 한 줄로. 토큰·줄 수는 숫자만."""
    j = src.get("jr") or {}
    if status == "open":   # 임무 파일 모양
        jr = {"held": False, "skip": None}
        teams = src.get("teams") or parse_teams(src.get("team") or "")
    else:
        jr = {k: j.get(k) for k in ("held", "opinions", "tok", "tok_nc", "minutes", "changed", "grade_final", "lead", "collab")} if j else {"held": False}
        jr["skip"] = _cut(j.get("skip")) if j.get("skip") else None
        jr["changes"] = len(j.get("changes") or []) if j else 0
        teams = src.get("teams") or parse_teams(src.get("team") or "")
    tk = src.get("tokens") or {}
    return {"id": mission_id(src), "status": status, "opened_at": src.get("opened_at"), "closed_at": src.get("closed_at"),
            "slug": _rel(src.get("D"), repo), "grade_provisional": src.get("grade_provisional") or src.get("grade"), "grade": src.get("grade"),
            "teams": teams, "lite": bool(src.get("lite")), "direct": bool(src.get("direct")),
            "verdict": src.get("verdict") or src.get("gate_result"), "note": _cut(src.get("note")) if src.get("note") else None,
            "minutes": src.get("minutes"),
            "tokens": {k: tk.get(k) for k in ("total", "total_nc", "by_team", "by_team_nc", "src")} if tk else None,
            "commits": src.get("commits"), "lines_add": src.get("lines_add"), "lines_del": src.get("lines_del"),
            "jr_due": bool(src.get("jr_due")), "jr_required": bool(src.get("jr_required")), "jr_suggest": src.get("jr_suggest") or None, "jr": jr}


def _repo_file(repo, when):
    d = _ts(when) or _now()
    return os.path.join(repo, REPO_DIR, d.astimezone(_dt.timezone(_dt.timedelta(hours=9))).strftime("%Y-%m") + ".jsonl")


def repo_ids(repo):
    ids = {}
    for f in sorted(glob.glob(os.path.join(repo, REPO_DIR, "*.jsonl"))):
        try:
            for line in open(f, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if r.get("id"):
                    ids[r["id"]] = r.get("status")
        except OSError:
            pass
    return ids


def _ledger_repo(repo):
    """원장을 쓸 저장소 — 일반 저장소는 그대로, git worktree(.git 이 파일)는 원래 저장소(공통 git 폴더의 부모)."""
    g = os.path.join(repo, ".git")
    if os.path.isdir(g):
        return repo
    if os.path.isfile(g):
        common = _git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if common and os.path.isdir(common):
            main = os.path.dirname(os.path.realpath(common))
            if os.path.isdir(os.path.join(main, ".git")):
                return main
    return None


def export(src, status, repos=None):
    """임무 요약을 대상 저장소 원장 파일에 한 줄 추가. 이미 같은 id·같은 상태 행이 있으면 건너뛴다. 쓴 저장소 목록을 돌려준다."""
    if os.environ.get("JU_LEDGER_REPO") == "0":
        return []
    paths = [g.get("path") for g in (repos if repos is not None else (src.get("repos") or [])) if g and g.get("path")]
    done = []
    for repo in dict.fromkeys(paths):
        target = _ledger_repo(repo)
        if not target:
            continue
        row = repo_row(src, repo, status)
        if repo_ids(target).get(row["id"]) == status:
            continue
        f = _repo_file(target, row.get("opened_at"))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        done.append(target)
    return done


def sync_repo(repo):
    """컨테이너 원장(~/.claude/work-log/ledger.jsonl)에만 있고 저장소에 'closed' 로 없는 이 저장소 임무를 옮긴다(인계 때). 옮긴 건수."""
    rr = os.path.realpath(repo)
    have, n = repo_ids(repo), 0
    for r in load(3650):
        if not any(os.path.realpath(g.get("path") or "") == rr for g in (r.get("repos") or [])) and not _under(os.path.realpath(r.get("D") or "/"), rr):
            continue
        if have.get(mission_id(r)) == "closed":
            continue
        if export(r, "closed", [{"path": repo}]):
            n += 1
    return n


def load_repo(repo, since=None):
    """저장소 원장 행 — 같은 id 는 마지막 행(closed 가 open 을 덮는다). since(aware datetime) 이후 연 임무만."""
    rows = collections.OrderedDict()
    for f in sorted(glob.glob(os.path.join(repo, REPO_DIR, "*.jsonl"))):
        try:
            for line in open(f, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if r.get("id"):
                    rows.pop(r["id"], None)
                    rows[r["id"]] = r
        except OSError:
            pass
    out = list(rows.values())
    if since:
        out = [r for r in out if (_ts(r.get("opened_at")) or since) >= since]
    return out


def mission_table(rows):
    """인계 기록(archive)에 붙일 임무 표 — 등급·팀·합동 검토 실시/생략 사유/미실시."""
    L = ["| 연 시각(KST) | 임무 | 등급(가→확정) | 팀 | 판정 | 합동 검토 |", "|---|---|---|---|---|---|"]
    kst = _dt.timezone(_dt.timedelta(hours=9))
    for r in rows:
        j = r.get("jr") or {}
        if j.get("held"):
            jr = f"실시 · 의견서 {j.get('opinions') or 0}건" + (f" · 주관 {j['lead']}" if j.get("lead") else "") + (" · 방향 변경 있음" if j.get("changed") else "")
        elif j.get("skip"):
            jr = f"생략 — {j['skip']}"
        elif r.get("status") == "open":
            jr = "진행 중" + (" · 조건 충족" if r.get("jr_due") else "")
        elif r.get("jr_due"):
            jr = "**미실시**(조건 충족)" + (" · 차단 대상" if r.get("jr_required") else "")
        else:
            jr = "해당 없음"
        if r.get("jr_suggest"):
            jr += " · 민감 영역 제안(" + ",".join(r["jr_suggest"]) + ")"
        g = r.get("grade_provisional") or r.get("grade")
        grade = g if g == r.get("grade") else f"{g}→{r.get('grade')}"
        t = _ts(r.get("opened_at"))
        teams = ",".join(r.get("teams") or []) + (" (경량)" if r.get("lite") else "") + (" (직접)" if r.get("direct") else "")
        verdict = "미종료" if r.get("status") == "open" else (r.get("verdict") or "-")
        L.append(f"| {t.astimezone(kst).strftime('%m-%d %H:%M') if t else '-'} | {r.get('slug') or '-'} | {grade} | {teams or '-'} | {verdict} | {jr} |")
    if len(L) == 2:
        L.append("| - | 기록 없음 | - | - | - | - |")
    return "\n".join(L) + "\n"


# ---------- show ----------
def load(days):
    since = _now() - _dt.timedelta(days=days)
    rows = []
    try:
        with open(LEDGER, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                ts = _ts(r.get("ts"))
                if ts and ts >= since:
                    rows.append(r)
    except OSError:
        pass
    return rows


def summary(rows):
    due = [r for r in rows if r.get("jr_due")]
    held = [r for r in rows if (r.get("jr") or {}).get("held")]
    skip = [r for r in rows if (r.get("jr") or {}).get("skip")]
    tot = sum((r.get("tokens") or {}).get("total") or 0 for r in rows)
    tot_nc = sum((r.get("tokens") or {}).get("total_nc") or 0 for r in rows)
    jr_nc = sum((r.get("jr") or {}).get("tok_nc") or 0 for r in rows if (r.get("jr") or {}).get("held"))
    jr_tok = sum((r.get("jr") or {}).get("tok") or 0 for r in held)
    held_tok = sum((r.get("tokens") or {}).get("total") or 0 for r in held)
    team, team_nc = collections.Counter(), collections.Counter()
    for r in rows:
        tk = r.get("tokens") or {}
        for k, v in (tk.get("by_team") or {}).items():
            team[k] += v
            team_nc[k] += (tk.get("by_team_nc") or {}).get(k, 0)
    return {"missions": len(rows), "tokens": tot, "tokens_nc": tot_nc, "by_team": dict(team.most_common()),
            "by_team_nc": {k: team_nc[k] for k, _ in team.most_common()},
            "commits": sum(r.get("commits") or 0 for r in rows), "lines_add": sum(r.get("lines_add") or 0 for r in rows),
            "lines_del": sum(r.get("lines_del") or 0 for r in rows),
            "jr": {"due": len(due), "held": len(held), "skip": len(skip), "missed": sum(1 for r in due if r not in held and r not in skip),
                   "tok": jr_tok, "tok_nc": jr_nc, "pct_of_held": round(jr_tok / held_tok * 100, 1) if held_tok else None,
                   "changed": sum(1 for r in held if (r.get("jr") or {}).get("changed")),
                   "grade_up": sum(1 for r in held if r.get("grade") != r.get("grade_provisional"))}}


def md(rows, days):
    s = summary(rows)
    L = [f"# 임무 원장 — 최근 {days}일 ({_now().strftime('%Y-%m-%d %H:%M %Z')})", ""]
    if not rows:
        return "\n".join(L + [f"- 기록 없음({LEDGER}) — `mission.sh close` 때 자동으로 한 줄씩 쌓인다"]) + "\n"
    L += ["토큰은 `합계/캐시 읽기 제외` 로 적는다(과금 환산 아님).", "",
          "| 닫은 시각 | 임무 | 등급(가→확정) | 판정 | 소요 | 팀별 토큰(합계/캐시 제외) | 커밋 | +줄/−줄 | 합동 검토 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows[-30:]:
        t = r.get("tokens") or {}
        nc = t.get("by_team_nc") or {}
        teams = " · ".join(f"{label(k)} {fmt_tok(v)}/{fmt_tok(nc.get(k))}" for k, v in list((t.get("by_team") or {}).items())[:5]) or "-"
        j = r.get("jr") or {}
        if j.get("held"):
            jr = f"{j.get('opinions', 0)}건 {fmt_tok(j.get('tok'))}/{fmt_tok(j.get('tok_nc'))}" + (f"·{j['minutes']}분" if j.get("minutes") is not None else "") + \
                 (" · 변경 있음" if j.get("changed") else " · 변경 없음")
        elif j.get("skip"):
            jr = "생략"
        else:
            jr = "미실시" if r.get("jr_due") else "-"
        g = r.get("grade_provisional") or r.get("grade")
        grade = g if g == r.get("grade") else f"{g}→{r.get('grade')}"
        name = r.get("slug") or "/".join((r.get("D") or "").rstrip("/").split("/")[-2:])
        lines = f"+{r['lines_add']}/−{r['lines_del']}" if r.get("lines_add") is not None else "-"
        L.append(f"| {str(r.get('closed_at') or r.get('ts'))[:16]} | {name} | {grade} | {'미종료' if r.get('status') == 'open' else (r.get('verdict') or '-')} | {r.get('minutes', '-')}분 | "
                 f"{teams} ({fmt_tok(t.get('total'))}/{fmt_tok(t.get('total_nc'))}, {t.get('src', '-')}) | {r.get('commits') if r.get('commits') is not None else '-'} | {lines} | {jr} |")
    jr = s["jr"]
    L += ["", f"합계: 임무 {s['missions']} · 토큰 {fmt_tok(s['tokens'])} · 캐시 읽기 제외 {fmt_tok(s['tokens_nc'])} · 커밋 {s['commits']} · +{s['lines_add']}/−{s['lines_del']}줄",
          "팀별 합계(합계/캐시 제외): " + (" · ".join(f"{label(k)} {fmt_tok(v)}/{fmt_tok(s['by_team_nc'].get(k))}" for k, v in s["by_team"].items()) or "-"),
          f"합동 검토: 조건 충족 {jr['due']} · 실시 {jr['held']} · 생략 {jr['skip']} · 미실시 {jr['missed']} · 의견서 비용 {fmt_tok(jr['tok'])}(캐시 제외 {fmt_tok(jr['tok_nc'])})"
          + (f"(실시 임무 토큰의 {jr['pct_of_held']}%)" if jr["pct_of_held"] is not None else "")
          + f" · 합의 뒤 방향 변경 {jr['changed']} · 확정 때 등급 상향 {jr['grade_up']}"]
    det = [r for r in rows if (r.get("jr") or {}).get("by_seat")]
    if det:
        L += ["", "합동 검토 참석자별(최근 5):", "", "| 임무 | 참석자 | 의견서 | 토큰(합계/캐시 제외) | 소요 |", "|---|---|---|---|---|"]
        for r in det[-5:]:
            name = "/".join((r.get("D") or "").rstrip("/").split("/")[-2:])
            for seat, p in r["jr"]["by_seat"].items():
                L.append(f"| {name} | {seat} | {p['n']} | {fmt_tok(p['tok'])}/{fmt_tok(p.get('nc'))} | {round(p['sec'] / 60, 1)}분 |")
    return "\n".join(L) + "\n"


def main(argv):
    if not argv or argv[0] not in ("show", "sync"):
        sys.stderr.write(__doc__)
        return 2
    days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 7
    repo = os.path.abspath(argv[argv.index("--repo") + 1]) if "--repo" in argv else None
    if argv[0] == "sync":
        if not repo:
            sys.stderr.write("usage: ju_ledger.py sync --repo <저장소>\n")
            return 2
        print(f"[원장] 저장소 원장으로 옮긴 임무 {sync_repo(repo)}건 — {os.path.join(repo, REPO_DIR)}")
        return 0
    if repo:   # 저장소 원장(커밋된 기록) — 클라우드에서도 2주 점검이 되는 쪽. --sync 면 컨테이너 원장을 먼저 옮긴다(인계 때)
        if "--sync" in argv:
            sync_repo(repo)
        since = _ts(argv[argv.index("--since") + 1]) if "--since" in argv else _now() - _dt.timedelta(days=days)
        rows = load_repo(repo, since)
        if "--table" in argv:
            sys.stdout.write(mission_table(rows))
            return 0
    else:
        rows = load(days)
    if "--json" in argv:
        print(json.dumps({"rows": rows, "summary": summary(rows)}, ensure_ascii=False, indent=2, default=str))
    else:
        sys.stdout.write(md(rows, days))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
