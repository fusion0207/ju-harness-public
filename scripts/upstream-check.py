#!/usr/bin/env python3
"""upstream-check.py — 참고 외부 저장소의 새 커밋·새 릴리스를 기록해 둔 기준과 비교한다.

목록 원천: docs/upstream-sources.md '3. 목록' 표(첫 칸이 `소유자/저장소` 인 행). 알림만 하고 아무것도 바꾸지 않는다.
조회 순서: ① gh api(인증, 커밋 수·릴리스 날짜까지) → ② 공개 API(urllib) → ③ git ls-remote(머리 커밋·태그만).
클라우드 세션은 외부 저장소 API 가 막혀 있어도 ③ 으로 '머리가 기준과 다름'까지는 본다.

  python3 ~/ju-harness-public/scripts/upstream-check.py              표 출력
  python3 ~/ju-harness-public/scripts/upstream-check.py --changed    검토 필요·조회 불가만
  python3 ~/ju-harness-public/scripts/upstream-check.py --json
  python3 ~/ju-harness-public/scripts/upstream-check.py --offline    목록 파싱만(네트워크 없음 — 스모크용)
  python3 ~/ju-harness-public/scripts/upstream-check.py --is-month-end   오늘(KST)이 그달 마지막 금요일이면 종료 코드 0, 아니면 1(다음 점검일 출력)
"""
import datetime as dt, json, os, re, subprocess, sys, urllib.request
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")
JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(JU, "docs", "upstream-sources.md")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
VER = re.compile(r"^v?\d+(\.\d+)*$")
WATCH_ONLY = {"참고": "참고", "보류": "참고", "금지": "금지(기록)"}


def last_friday(y, m):
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
    d = nxt - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - 4) % 7)


def month_end_check(today=None):
    today = today or dt.datetime.now(KST).date()
    lf = last_friday(today.year, today.month)
    if today == lf:
        return True, lf
    if today > lf:
        y, m = today.year + (today.month == 12), today.month % 12 + 1
        lf = last_friday(y, m)
    return False, lf


def parse(path=SRC):
    rows = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\|\s*`([\w.-]+/[\w.-]+)`\s*\|(.*)\|\s*$", line)
        if not m:
            continue
        c = [x.strip() for x in m.group(2).split("|")]
        c += [""] * (5 - len(c))
        base = c[1].strip("`")
        rows.append({"repo": m.group(1), "state": c[0], "base": "" if base in ("—", "-", "") else base,
                     "since": c[2] if re.match(r"\d{4}-\d{2}-\d{2}$", c[2]) else "", "where": c[3], "note": c[4]})
    return rows


def run(args, t=25):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=t)
        return r.returncode, r.stdout
    except Exception:
        return 1, ""


def api(path):
    """gh api → 공개 API. 실패면 None."""
    rc, out = run(["gh", "api", path])
    if rc == 0 and out.strip():
        try:
            return json.loads(out)
        except Exception:
            pass
    try:
        req = urllib.request.Request(f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json", "User-Agent": "upstream-check"})
        return json.load(urllib.request.urlopen(req, timeout=15))
    except Exception:
        return None


def vkey(tag):
    return tuple(int(x) for x in re.findall(r"\d+", tag)[:4]) or (0,)


def check(r):
    o = {"repo": r["repo"], "state": r["state"], "base": r["base"] or "—", "head": "?", "new_commits": "?", "release": "?", "via": "", "verdict": ""}
    since = r["since"] or "2000-01-01"
    since_utc = dt.datetime.fromisoformat(since).replace(tzinfo=KST).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cm = api(f"repos/{r['repo']}/commits?per_page=1")
    if isinstance(cm, list) and cm:
        o["via"], o["head"] = "api", cm[0]["sha"][:7] + " " + cm[0]["commit"]["committer"]["date"][:10]
        if SHA.match(r["base"]):
            cmp_ = api(f"repos/{r['repo']}/compare/{r['base']}...{cm[0]['sha']}")
            o["new_commits"] = str(cmp_.get("ahead_by")) if isinstance(cmp_, dict) and "ahead_by" in cmp_ else "?"
        else:
            nc = api(f"repos/{r['repo']}/commits?per_page=100&since={since_utc}")
            o["new_commits"] = (f"{len(nc)}" + ("+" if len(nc) == 100 else "")) if isinstance(nc, list) else "?"
        rel = api(f"repos/{r['repo']}/releases?per_page=1")
        if isinstance(rel, list):
            o["release"] = f"{rel[0]['tag_name']} {rel[0]['published_at'][:10]}" if rel else "없음"
    else:
        rc, out = run(["git", "ls-remote", f"https://github.com/{r['repo']}", "HEAD"], 30)
        rc2, tags = run(["git", "ls-remote", "--tags", "--refs", f"https://github.com/{r['repo']}"], 30)
        if rc == 0 and out.strip():
            o["via"] = "ls-remote"
            head = out.split()[0]
            o["head"] = head[:7]
            if SHA.match(r["base"]):
                o["new_commits"] = "0" if head[:len(r["base"])] == r["base"] else "있음(수 미상)"
            else:
                o["new_commits"] = "미상(기준 커밋 없음)"
            tl = [l.split("refs/tags/")[1] for l in tags.splitlines() if "refs/tags/" in l] if rc2 == 0 else []
            tl = [t for t in tl if VER.match(t)]
            o["release"] = max(tl, key=vkey) + "(태그)" if tl else "없음"
        else:
            o["via"], o["verdict"] = "실패", "조회 불가"
            return o
    # 판정
    changed = o["new_commits"] not in ("0", "?", "미상(기준 커밋 없음)")
    if VER.match(r["base"]) and o["release"] not in ("?", "없음"):
        changed = changed or vkey(o["release"].split()[0].replace("(태그)", "")) > vkey(r["base"])
    elif not SHA.match(r["base"]) and o["new_commits"] == "미상(기준 커밋 없음)":
        changed = None   # 기준이 없고 커밋 수도 못 셈 — 사람 확인
    if r["state"] in WATCH_ONLY:
        o["verdict"] = (WATCH_ONLY[r["state"]] + " · 변화 있음") if changed else (WATCH_ONLY[r["state"]] + " · 변화 없음" if changed is False else WATCH_ONLY[r["state"]])
    else:
        o["verdict"] = "검토 필요" if changed else ("변경 없음" if changed is False else "확인 필요(기준 없음)")
    return o


def main():
    a = sys.argv[1:]
    if "--is-month-end" in a:
        ok, lf = month_end_check()
        print(f"오늘이 그달 마지막 금요일(KST) — 외부 저장소 점검 실행" if ok else f"다음 외부 저장소 점검: {lf} (그달 마지막 금요일, KST)")
        return 0 if ok else 1
    if not os.path.exists(SRC):
        print(f"목록 없음: {SRC}")
        return 2
    rows = parse()
    if "--offline" in a:
        print(f"목록 {len(rows)}개: " + ", ".join(f"{r['repo']}({r['state']})" for r in rows))
        return 0 if rows else 2
    res = [check(r) for r in rows]
    if "--changed" in a:
        res = [o for o in res if o["verdict"] in ("검토 필요", "조회 불가", "확인 필요(기준 없음)")]
    if "--json" in a:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    now = dt.datetime.now(KST)
    print(f"# 외부 저장소 점검 — {now:%Y-%m-%d %H:%M} KST (목록 docs/upstream-sources.md · 알림만, 반영은 사람이 결정)\n")
    print("| 저장소 | 상태 | 우리 기준 | 최신 머리 | 기준 이후 커밋 | 최신 릴리스 | 판정 | 조회 |")
    print("|---|---|---|---|---|---|---|---|")
    for o in res:
        print(f"| {o['repo']} | {o['state']} | {o['base'][:12]} | {o['head']} | {o['new_commits']} | {o['release']} | {o['verdict']} | {o['via']} |")
    n = sum(o["verdict"] == "검토 필요" for o in res)
    f = sum(o["verdict"] == "조회 불가" for o in res)
    print(f"\n요약: 검토 필요 {n} · 조회 불가 {f} · 전체 {len(res)} — 검토 필요는 원문 변경을 읽고 가져올지 정한 뒤 목록 기준·기준일을 고친다")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
