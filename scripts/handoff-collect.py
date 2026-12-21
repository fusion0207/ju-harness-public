#!/usr/bin/env python3
"""handoff-collect.py — 인수인계에 쓸 사실을 자동으로 모은다.

handoff 스킬(skills/handoff/SKILL.md)의 1단계. 추측 없이 git·GitHub·파일에서 확인되는 것만 낸다.
  ① 저장소별 이번 구간 커밋(main 기준)  ② 운영 배포 승인(`/운영배포 <sha>` 코멘트, 저장소에 승인 이슈가 있으면)
  ③ 작업 브랜치 병합/미병합  ④ 열린 PR  ⑤ 커밋 안 된 작업 폴더 산출물(_workspace·.review 밖 설계·보고서) — 보존 후보
  ⑥ 각 저장소 docs/handoff/NOW.md 의 현재 할 일(갱신 기준)
  ⑦ 임무 표 — 등급·팀·판정·합동 검토 실시/생략 사유/미실시(저장소 원장 docs/harness/ledger)
  ⑧ 사용자 요청 목록 — 이 세션 대화 기록에서 사용자 메시지·질문 카드 답을 시각순으로(누락 점검 재료)

  python3 ~/ju-harness-public/scripts/handoff-collect.py                  기본: 각 NOW.md 의 '마지막 인계' 시각 이후(없으면 24시간)
  python3 ~/ju-harness-public/scripts/handoff-collect.py --since <YYYY-MM-DD>T00:00+09:00
  python3 ~/ju-harness-public/scripts/handoff-collect.py --asks [--transcript <jsonl>]   ⑧ 만(대화 기록 기본: ~/.claude/projects/*/ 의 가장 최근 세션)
"""
import datetime as dt, glob, json, os, re, subprocess, sys, urllib.parse, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HOME = os.path.expanduser("~")
ROOTS = [p for p in (os.environ.get("JU_WORK_ROOTS") or f"/home/user:{HOME}").split(":") if os.path.isdir(p)]
# 저장소 주인(GitHub 계정)·운영 배포 승인 이슈는 고정값을 두지 않는다:
#   주인 = JU_GH_OWNER > 저장소 origin 주소에서 읽음
#   승인 이슈 = <저장소>/.harness/project.json 의 "approval_issue" > JU_APPROVAL_ISSUES("저장소=번호,…") > 열린 이슈 중 라벨 '운영배포대기' 첫 건
APPROVAL_LABEL = os.environ.get("JU_APPROVAL_LABEL", "운영배포대기")


def owner_of(repo):
    if os.environ.get("JU_GH_OWNER"):
        return os.environ["JU_GH_OWNER"]
    m = re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?/?$", sh(["git", "remote", "get-url", "origin"], repo)[1] or "")
    return m.group(1) if m else ""


def approval_issue(repo, owner, name):
    try:
        v = json.load(open(os.path.join(repo, ".harness", "project.json"), encoding="utf-8")).get("approval_issue")
        if v:
            return int(v)
    except Exception:
        pass
    for kv in (os.environ.get("JU_APPROVAL_ISSUES") or "").split(","):
        k, _, v = kv.partition("=")
        if k.strip() == name and v.strip().isdigit():
            return int(v)
    if not owner:
        return None
    rs = gh(f"repos/{owner}/{name}/issues?state=open&per_page=1&labels={urllib.parse.quote(APPROVAL_LABEL)}") or []
    return rs[0]["number"] if rs and isinstance(rs, list) else None


def sh(args, cwd=None, t=30, env=None):
    """셸 없이 인자 목록으로 실행(저장소 경로·브랜치 이름을 명령 문자열에 넣지 않음, Codex 보안 P1). (종료 코드, 출력)"""
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=t, env=env)
        return r.returncode, (r.stdout or "").strip()
    except Exception:
        return 1, ""


def gh(path):
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json"}), timeout=15))
    except Exception:
        return None


def repos():
    seen, out = set(), []
    for root in ROOTS:
        for g in sorted(glob.glob(os.path.join(root, "*", ".git"))):
            d = os.path.realpath(os.path.dirname(g))
            if os.path.isdir(g) and d not in seen:
                seen.add(d); out.append(d)
    return out


def worktrees(repo):
    out, cur = [], {}
    for l in sh(["git", "worktree", "list", "--porcelain"], repo)[1].splitlines():
        if l.startswith("worktree "):
            cur = {"path": l[9:]}; out.append(cur)
        elif l.startswith("branch "):
            cur["branch"] = l[7:].replace("refs/heads/", "")
    return out


def last_handoff(repo):
    p = os.path.join(repo, "docs", "handoff", "NOW.md")
    if os.path.exists(p):
        m = re.search(r"마지막 인계[^0-9]*(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2})", open(p, encoding="utf-8").read())
        if m:
            return dt.datetime.fromisoformat(m.group(1).replace(" ", "T")).replace(tzinfo=KST)
    return None


SKIP = ("<", "Stop hook feedback", "Base directory for this skill", "This session's worker process", "Another Claude session sent",
        "[Request interrupted", "Caveat:", "This session is being continued")


def transcript_path(a):
    if "--transcript" in a:
        return a[a.index("--transcript") + 1]
    fs = glob.glob(os.path.join(HOME, ".claude", "projects", "*", "*.jsonl"))   # 바로 아래만 — 하위 에이전트 기록(subagents/) 제외
    return max(fs, key=os.path.getmtime) if fs else None


def asks(path, since=None):
    """사용자님 메시지와 질문 카드 답을 시각순으로. 시스템·훅·에이전트 메시지는 뺀다."""
    out = []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return None
    for l in lines:
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
            continue
        try:
            ts = dt.datetime.fromisoformat(d.get("timestamp", "").replace("Z", "+00:00")).astimezone(KST)
        except Exception:
            ts = None
        if since and ts and ts < since:
            continue
        when = f"{ts:%m-%d %H:%M}" if ts else "--"
        c = (d.get("message") or {}).get("content")
        texts = [c] if isinstance(c, str) else [b.get("text", "") for b in (c or []) if isinstance(b, dict) and b.get("type") == "text"]
        for t in texts:
            t = (t or "").strip()
            if t and not t.startswith(SKIP):
                out.append(f"- {when} 요청: " + re.sub(r"\s+", " ", t)[:300])
        r = d.get("toolUseResult")
        if isinstance(r, dict) and isinstance(r.get("answers"), dict):
            for q, ans in r["answers"].items():
                qq = re.sub(r"\s+", " ", q)[:120]
                out.append(f"- {when} 카드 답: 「{qq}」 → {str(ans)[:120]}")
    return out


def main():
    a = sys.argv
    forced = dt.datetime.fromisoformat(a[a.index("--since") + 1]) if "--since" in a else None
    now = dt.datetime.now(KST)
    tp = transcript_path(a)
    ask_sec = ["## 사용자 요청 목록(대화 기록) — 항목마다 ① 완료(커밋·배포) ② 대장으로 넘김 ③ 미착수 중 하나로 대조해 archive '사용자님 요청 대조표'에. 압축 전 앞부분이 빠졌으면 세션 첫 메시지부터 다시 훑는다",
               f"- 기록: {tp or '없음'}"]
    got = asks(tp, forced) if tp else None
    ask_sec += (got or ["- 대화 기록을 못 읽음 — 세션 대화를 처음부터 직접 훑는다"]) + [""]
    if "--asks" in a:
        print("\n".join(ask_sec))
        return 0
    L = [f"# 인수인계 사실 수집 — {now:%Y-%m-%d %H:%M} KST", ""]
    for repo in repos():
        name = os.path.basename(repo)
        since = forced or last_handoff(repo) or (now - dt.timedelta(hours=24))
        sh(["git", "fetch", "-q", "origin"], repo, 60)
        L += [f"## {name}  (구간: {since:%Y-%m-%d %H:%M} 이후)", ""]
        log = sh(["git", "log", "origin/main", "--no-merges", f"--since={since.isoformat()}", "--date=format-local:%m-%d %H:%M", "--format=- %h %ad %s"],
                 repo, env=dict(os.environ, TZ="Asia/Seoul"))[1]
        L += ["### 커밋(main)", log or "- 없음", ""]
        OWNER = owner_of(repo)
        issue = approval_issue(repo, OWNER, name)
        if issue:
            cs = gh(f"repos/{OWNER}/{name}/issues/{issue}/comments?per_page=100&since={since.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}") or []
            ap = [f"- {dt.datetime.fromisoformat(c['created_at'].replace('Z', '+00:00')).astimezone(KST):%m-%d %H:%M} `{c['body'].split()[1][:7]}`"
                  for c in cs if re.match(r"\s*/운영배포\s+[0-9a-f]{7,40}", c.get("body") or "")]
            L += ["### 운영 배포 승인", "\n".join(ap) or "- 없음", ""]
        else:   # 조용히 빠지지 않게 — 승인 이슈가 없는 저장소인지 조회 실패인지 사람이 보게 남긴다
            L += ["### 운영 배포 승인", "- 승인 이슈를 찾지 못함(승인 이슈가 없는 저장소이거나 GitHub 조회 실패)", ""]
        wt = []
        for w in worktrees(repo):
            b = w.get("branch")
            if not b or b in ("main", "prod"):
                continue
            merged = sh(["git", "merge-base", "--is-ancestor", b, "origin/main"], repo)[0] == 0
            remote = bool(sh(["git", "ls-remote", "--heads", "origin", b], repo)[1])
            dirty = len([l for l in sh(["git", "status", "--porcelain"], w["path"])[1].splitlines() if l.strip()])
            wt.append(f"- `{b}` · {'병합됨' if merged else '**미병합**'} · 원격 {'있음' if remote else '없음'} · 미커밋 {dirty or 0} · {w['path']}")
        L += ["### 작업 브랜치(worktree)", "\n".join(wt) or "- 없음", ""]
        prs = gh(f"repos/{OWNER}/{name}/pulls?state=open&per_page=20") or []
        L += ["### 열린 PR", "\n".join(f"- #{p['number']} {p['title'][:70]}{' (초안)' if p.get('draft') else ''}" for p in prs) or "- 없음", ""]
        keep = []
        for w in [{"path": repo}] + worktrees(repo):
            for f in glob.glob(os.path.join(w["path"], "**", "_workspace", "*.md"), recursive=True):
                if os.path.getmtime(f) >= since.timestamp() and os.path.getsize(f) > 2000:
                    keep.append(f"- {f} ({os.path.getsize(f) // 1024}KB) — 커밋 안 됨. 설계·결정이 담겼으면 docs/design 등으로 옮겨 보존")
        L += ["### 보존 후보(커밋 안 되는 작업 폴더의 큰 문서)", "\n".join(keep[:30]) or "- 없음", ""]
        # 임무 표 — 컨테이너 원장을 저장소 원장(docs/harness/ledger)으로 옮기고 이 구간 임무를 표로
        led = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "libs", "ju_ledger.py")
        rc, tb = sh([sys.executable, led, "show", "--repo", repo, "--since", since.isoformat(), "--table", "--sync"], t=60)
        L += ["### 임무 표(원장) — archive '임무 표' 절에 그대로 붙이고, docs/harness/ledger/ 변경은 인계 커밋에 함께 올린다",
              tb if rc == 0 and tb else "- 조회 실패 — `python3 ~/ju-harness-public/libs/ju_ledger.py show --repo <저장소> --since <시각> --table`", ""]
        now_md = os.path.join(repo, "docs", "handoff", "NOW.md")
        L += ["### 현재 작업 대장(NOW.md)", f"- {now_md}" if os.path.exists(now_md) else "- 없음 — 이번 인계에서 새로 만든다", ""]
    # 브랜치 대장 재료 — 미병합 원격 브랜치 전부(기간 무관)와 대장 대조
    rc, br = sh([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-brief.py"), "--branches", "--all"], t=180)
    L += ["## 미병합 원격 브랜치(전부) — NOW.md '브랜치 대장'에 한 줄씩 옮겨 적는다", br if rc == 0 and br else "- 조회 실패 — 직접 `python3 ~/ju-harness-public/scripts/session-brief.py --branches --all`", ""]
    L += ask_sec
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
