#!/usr/bin/env python3
"""harness-qa-usage.py — 검증(QA)에 드는 자원을 따로 떼어 집계한다.

harness-metrics.py 는 자리별 토큰만 합산해, 팀장이 직접 돌린 검증(테스트·e2e·캡처)이 '구현'에 섞여 보이지 않는다.
이 스크립트는 세션 기록(~/.claude/projects/**/*.jsonl, 메시지 id 로 중복 제거)을 직접 읽어
  ① 자리별 토큰(검증 전담 / 검증 실행 / 구현·판단 / 메인) ② 검증 명령 실행 횟수와 그 출력량(문맥에 쌓이는 양)
  ③ 화면 캡처 이미지 열람 수 ④ Codex 실행(~/.claude/work-log/codex-usage.jsonl) ⑤ CI 분(--ci-minutes 로 받음)
을 한 표로 낸다. 트레이스(stop 이벤트) 토큰은 누적값이 겹쳐 실제보다 크게 잡히므로 쓰지 않는다.

  python3 ~/ju-harness-public/scripts/harness-qa-usage.py                  최근 7일 표(markdown)
  python3 ~/ju-harness-public/scripts/harness-qa-usage.py --days 14
  python3 ~/ju-harness-public/scripts/harness-qa-usage.py --json           기계 판독(주간 점검·기준선 비교)
  python3 ~/ju-harness-public/scripts/harness-qa-usage.py --ci-minutes 1840  이번 달 Actions 사용 분(GitHub 결제 화면의 사용 분)
  python3 ~/ju-harness-public/scripts/harness-qa-usage.py --repo ~/my-project   ⑥ 검증 관련 커밋 비중(과거 46~48% 지표와 같은 축)
  python3 ~/ju-harness-public/scripts/harness-qa-usage.py --ci <owner>/<repo>   ⑦ CI 실행·취소·실패·운영 승인(GitHub API)
"""
import collections, datetime as dt, glob, json, os, re, subprocess, sys, urllib.request

HOME = os.path.expanduser("~")
PROJ = os.environ.get("JU_TRANSCRIPT_DIR") or os.path.join(HOME, ".claude", "projects")
CODEX_LOG = os.environ.get("JU_CODEX_USAGE") or os.path.join(HOME, ".claude", "work-log", "codex-usage.jsonl")
KST = dt.timezone(dt.timedelta(hours=9))

# 자리 분류 — 검증 전담(판정) · 검증 실행(명령만 돌리고 요약) · 그 밖(구현·판단)
QA_SEATS = re.compile(r"(-qa$|-critic$|-reviewer$|-verifier|^chief-verifier|^audit-(?!lead))")
RUN_SEATS = re.compile(r"-runner$")
# 검증 명령 종류 — 위에서부터 먼저 맞는 것 하나
CMD_KINDS = [
    ("e2e·캡처", r"scripts/e2e/|cap/run|playwright|chromium|screenshot"),
    ("빌드", r"npm run build|next build"),
    ("회귀 테스트", r"npm test\b|node --test|bun test|vitest|jest"),
    ("타입체크", r"tsc --noEmit|npm run typecheck"),
    ("lint", r"npm run lint|eslint|expo lint"),
    ("Codex", r"codex-review\.sh|call-codex\.py"),
    ("dev 서버", r"next dev|npm run dev|expo start"),
]
IMG = re.compile(r"\.(png|jpe?g|webp|gif)$", re.I)


def seat_class(t):
    if t == "main":
        return "메인(실장)"
    if RUN_SEATS.search(t):
        return "검증 실행"
    if QA_SEATS.search(t):
        return "검증 전담"
    return "구현·판단"


def kind_of(cmd):
    for k, pat in CMD_KINDS:
        if re.search(pat, cmd):
            return k
    return None


def result_chars(c):
    v = c.get("content")
    if isinstance(v, str):
        return len(v)
    if isinstance(v, list):
        return sum(len(x.get("text") or "") for x in v if isinstance(x, dict))
    return 0


def collect(days):
    since = dt.datetime.now(KST) - dt.timedelta(days=days)
    seats = collections.defaultdict(collections.Counter)
    cmds = collections.defaultdict(collections.Counter)   # (class, kind) → n, chars
    imgs = collections.Counter()
    seen = set()
    for p in glob.glob(os.path.join(PROJ, "**", "*.jsonl"), recursive=True):
        seat = "main"
        if "subagents" in p:
            meta = p[:-6] + ".meta.json"
            try:
                seat = json.load(open(meta, encoding="utf-8")).get("agentType") or "?"
            except Exception:
                seat = "?"
        pending = {}  # tool_use_id → kind
        try:
            fh = open(p, encoding="utf-8", errors="ignore")
        except OSError:
            continue
        with fh:
            for line in fh:
                try:
                    r = json.loads(line)
                    ts = dt.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
                except Exception:
                    continue
                if ts < since:
                    continue
                msg = r.get("message") or {}
                content = msg.get("content") if isinstance(msg.get("content"), list) else []
                if r.get("type") == "assistant":
                    for c in content:
                        if not isinstance(c, dict) or c.get("type") != "tool_use":
                            continue
                        inp = c.get("input") or {}
                        if c.get("name") == "Bash":
                            k = kind_of(inp.get("command") or "")
                            if k:
                                cmds[(seat_class(seat), k)]["n"] += 1
                                pending[c.get("id")] = k
                        elif c.get("name") == "Read" and IMG.search(inp.get("file_path") or ""):
                            imgs[seat_class(seat)] += 1
                    u, mid = msg.get("usage"), msg.get("id")
                    if u and mid not in seen:
                        seen.add(mid)
                        s = seats[seat]
                        s["calls"] += 1
                        s["in"] += u.get("input_tokens", 0)
                        s["cache_read"] += u.get("cache_read_input_tokens", 0)
                        s["cache_write"] += u.get("cache_creation_input_tokens", 0)
                        s["out"] += u.get("output_tokens", 0)
                elif r.get("type") == "user":
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in pending:
                            cmds[(seat_class(seat), pending.pop(c["tool_use_id"]))]["chars"] += result_chars(c)
    return seats, cmds, imgs


def codex(days):
    since = dt.datetime.now(KST) - dt.timedelta(days=days)
    rows = []
    try:
        with open(CODEX_LOG, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                    if dt.datetime.fromisoformat(r["ts"]) >= since:
                        rows.append(r)
                except Exception:
                    pass
    except OSError:
        pass
    tok = [r["tokens"] for r in rows if isinstance(r.get("tokens"), int)]
    return {"runs": len(rows), "ok": sum(1 for r in rows if r.get("ok")), "sec": sum(int(r.get("sec") or 0) for r in rows),
            "tokens": sum(tok), "tokens_measured": len(tok)}


# ⑥ 커밋 비중 — 기준선과 같은 정의. 넓은 기준 = 제목에 검증 단어 또는 기록 파일만 바꾼 커밋, 좁은 기준 = Codex·리뷰·지적·재검증 류만
WIDE = re.compile(r"codex|V①|V②|리처드|그레이스|검증|리뷰|review|지적|판정|패킷|리포트|low-backlog|Low |H\d ?M\d|재검증", re.I)
STRICT = re.compile(r"codex|V①|V②|리뷰|review|지적|재검증|패킷|리포트|판정", re.I)
REC = re.compile(r"^(docs/review/|docs/knowledge/review-log\.md|docs/knowledge/low-backlog\.md|\.review/)")


def commit_share(repo, days, ref="origin/main"):
    since = (dt.datetime.now(KST) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M%z")
    out = subprocess.run(["git", "-C", repo, "log", ref, "--no-merges", f"--since={since}", "--format=@@%s", "--numstat"],
                         capture_output=True, text=True).stdout
    cs, cur = [], None
    for l in out.splitlines():
        if l.startswith("@@"):
            cur = {"s": l[2:], "f": []}; cs.append(cur)
        elif l.strip() and cur is not None and "\t" in l:
            a, b, f = l.split("\t", 2)
            cur["f"].append((f, int(a) if a.isdigit() else 0, int(b) if b.isdigit() else 0))
    n = len(cs) or 1
    rec = [c for c in cs if c["f"] and all(REC.match(f) for f, _, _ in c["f"])]
    wide = sum(1 for c in cs if c in rec or WIDE.search(c["s"]))
    strict = sum(1 for c in cs if STRICT.search(c["s"]))
    lines = lambda pre: sum(a + b for c in cs for f, a, b in c["f"] if f.startswith(pre))
    src = lines("src/")
    return {"repo": repo, "commits": len(cs), "wide": wide, "wide_pct": round(wide / n * 100, 1), "strict": strict,
            "strict_pct": round(strict / n * 100, 1), "record_only": len(rec), "review_lines": lines("docs/review/"),
            "src_lines": src, "wide_per_ksrc": round(wide / max(src, 1) * 1000, 1)}


# ⑦ CI — GitHub API(세션 프록시가 인증). ci-main 결과·분, 운영 승인(deploy-approve 성공) 횟수
CI_WORKFLOW = os.environ.get("JU_CI_WORKFLOW", "ci-main")        # 저장소의 검사 워크플로 이름
APPROVE_WORKFLOW = os.environ.get("JU_APPROVE_WORKFLOW", "deploy-approve")   # 운영 승인 워크플로 이름
def ci_stats(slug, days):
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    runs, page = [], 1
    try:
        while page <= 30:
            u = f"https://api.github.com/repos/{slug}/actions/runs?per_page=100&page={page}&created=%3E%3D{since}"
            rs = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Accept": "application/vnd.github+json"}), timeout=60)).get("workflow_runs", [])
            runs += rs
            if len(rs) < 100:
                break
            page += 1
    except Exception as e:
        return {"slug": slug, "error": str(e)[:120]}
    ts = lambda x: dt.datetime.fromisoformat(x.replace("Z", "+00:00"))
    am = [r for r in runs if r.get("name") == CI_WORKFLOW]
    res = collections.Counter(r.get("conclusion") or r.get("status") for r in am)
    mins = sum(max(0, (ts(r["updated_at"]) - ts(r["run_started_at"])).total_seconds()) / 60 for r in am if r.get("run_started_at"))
    return {"slug": slug, "runs": len(am), "result": dict(res), "minutes": round(mins),
            "avg_min": round(mins / max(len(am), 1), 1), "prod_approvals": sum(1 for r in runs if r.get("name") == APPROVE_WORKFLOW and r.get("conclusion") == "success"),
            "per_day": round(len(am) / days, 1)}


def compute(days, ci_minutes=None, repo=None, slug=None):
    seats, cmds, imgs = collect(days)
    tot = lambda s: s["in"] + s["cache_read"] + s["cache_write"] + s["out"]
    all_tok = sum(tot(s) for s in seats.values()) or 1
    by_class = collections.Counter()
    for t, s in seats.items():
        by_class[seat_class(t)] += tot(s)
    return {
        "days": days,
        "total_tokens": all_tok,
        "by_class": {k: {"tokens": v, "pct": round(v / all_tok * 100, 1)} for k, v in by_class.most_common()},
        "seats": {t: {"class": seat_class(t), "calls": s["calls"], "tokens": tot(s), "out": s["out"], "pct": round(tot(s) / all_tok * 100, 1)}
                  for t, s in sorted(seats.items(), key=lambda kv: -tot(kv[1]))},
        "commands": [{"class": c, "kind": k, "n": v["n"], "chars": v["chars"], "est_tokens": v["chars"] // 3}
                     for (c, k), v in sorted(cmds.items(), key=lambda kv: -kv[1]["chars"])],
        "image_reads": dict(imgs),
        "codex": codex(days),
        "ci_minutes": ci_minutes,
        "commit_share": commit_share(repo, days) if repo else None,
        "ci": ci_stats(slug, days) if slug else None,
    }


def md(m):
    L = [f"# 검증(QA) 자원 — 최근 {m['days']}일 ({dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')})", "",
         f"전체 Claude 토큰 {m['total_tokens'] / 1e6:,.1f}M (캐시 읽기 포함, 메시지 id 중복 제거)", "",
         "| 자리 분류 | 토큰 | 비중 |", "|---|---|---|"]
    for k, v in m["by_class"].items():
        L.append(f"| {k} | {v['tokens'] / 1e6:,.1f}M | {v['pct']}% |")
    L += ["", "## 자리별", "", "| 자리 | 분류 | 호출 | 토큰 | 비중 | 출력 |", "|---|---|---|---|---|---|"]
    for t, s in list(m["seats"].items())[:15]:
        L.append(f"| {t} | {s['class']} | {s['calls']} | {s['tokens'] / 1e6:,.1f}M | {s['pct']}% | {s['out'] / 1e6:.2f}M |")
    L += ["", "## 검증 명령 — 누가 몇 번, 문맥에 얼마나 쌓였나", "",
          "| 실행한 자리 | 종류 | 횟수 | 출력 글자 | ≈토큰(글자÷3, 추정) |", "|---|---|---|---|---|"]
    for c in m["commands"]:
        L.append(f"| {c['class']} | {c['kind']} | {c['n']} | {c['chars']:,} | {c['est_tokens']:,} |")
    ir = m["image_reads"]
    L += ["", f"화면 캡처 이미지 열람: {', '.join(f'{k} {v}' for k, v in ir.items()) or '0'}"]
    cx = m["codex"]
    L.append(f"Codex 실행: {cx['runs']}회(성공 {cx['ok']}) · {cx['sec'] // 60}분 · 토큰 {cx['tokens']:,}(측정 {cx['tokens_measured']}회)"
             + ("" if cx["runs"] else " — 기록 없음"))
    L.append(f"CI(Actions) 이번 달: {m['ci_minutes']}분 / 3,000분" if m["ci_minutes"] is not None
             else "CI(Actions) 분: 미입력 — GitHub 결제 화면의 사용 분을 --ci-minutes 로")
    c = m.get("commit_share")
    if c:
        L += ["", f"## 커밋 비중 — {c['repo']}", "", "| 커밋 | 검증 관련(넓은) | 검증 관련(좁은) | 기록만 커밋 | docs/review 변경 | src 변경 | src 1천 줄당 검증 커밋 |",
              "|---|---|---|---|---|---|---|",
              f"| {c['commits']} | {c['wide']} ({c['wide_pct']}%) | {c['strict']} ({c['strict_pct']}%) | {c['record_only']} | {c['review_lines']:,}줄 | {c['src_lines']:,}줄 | {c['wide_per_ksrc']} |"]
    ci = m.get("ci")
    if ci:
        if ci.get("error"):
            L += ["", f"CI 조회 실패({ci['slug']}): {ci['error']}"]
        else:
            r = ci["result"]
            L += ["", f"## CI — {ci['slug']}", "", "| 실행 | 하루 평균 | 성공 | 취소 | 실패 | 실행 시간 합 | 회당 평균 | 운영 승인 |", "|---|---|---|---|---|---|---|---|",
                  f"| {ci['runs']} | {ci['per_day']} | {r.get('success', 0)} | {r.get('cancelled', 0)} | {r.get('failure', 0)} | {ci['minutes']:,}분 | {ci['avg_min']}분 | {ci['prod_approvals']} |"]
    return "\n".join(L) + "\n"


def main():
    a = sys.argv
    days = int(a[a.index("--days") + 1]) if "--days" in a else 7
    ci = int(a[a.index("--ci-minutes") + 1]) if "--ci-minutes" in a else None
    repo = os.path.expanduser(a[a.index("--repo") + 1]) if "--repo" in a else None
    slug = a[a.index("--ci") + 1] if "--ci" in a else None
    m = compute(days, ci, repo, slug)
    print(json.dumps(m, ensure_ascii=False, indent=2) if "--json" in a else md(m), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
