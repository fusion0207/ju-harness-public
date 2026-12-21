#!/usr/bin/env python3
"""harness-metrics.py — 집행 훅 트레이스(~/.claude/work-log/trace/*.jsonl)에서 운영 지표를 자동 집계한다.
수동 기록(stage-time·loop-state) 없이 훅이 이미 남긴 사건만 쓴다 — 개선이 됐는지 수치로 말하기 위한 기준선.

  python3 ~/ju-harness-public/scripts/harness-metrics.py                 최근 7일 표(markdown)
  python3 ~/ju-harness-public/scripts/harness-metrics.py --days 30       기간 변경
  python3 ~/ju-harness-public/scripts/harness-metrics.py --json          기계 판독(주간 보고·비교용)

지표: 임무(등급별·경량 비율·판정 분포·소요) · 소환(역할·모델·거부·브리프 초과) · 반환(완료/입력 필요/무산출) ·
      팀원 토큰(자리별 합계·평균, SubagentStop 기록 기준) · 차단(팀장·게이트·수집 마감)과 우회 · 자리별 소요(자동 stage-time)
"""
import collections, datetime as dt, glob, json, os, sys

TRACE_DIR = os.environ.get("JU_TRACE_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "work-log", "trace")


def load(days):
    since = dt.datetime.now().astimezone() - dt.timedelta(days=days)
    rows = []
    for p in glob.glob(os.path.join(TRACE_DIR, "*.jsonl")):
        key = os.path.basename(p)[:-6]
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                    if dt.datetime.fromisoformat(r["ts"]) >= since:
                        r["_k"] = key
                        rows.append(r)
                except Exception:
                    pass
    rows.sort(key=lambda r: r["ts"])
    return rows


def tok_sum(t):
    return sum(int(t.get(k) or 0) for k in ("in", "cache_read", "cache_write", "out")) if t else 0


def compute(rows):
    ev = collections.Counter(r.get("event") for r in rows)
    opens = [r for r in rows if r.get("event") == "mission_open"]
    closes = [r for r in rows if r.get("event") == "mission_close"]
    spawns = [r for r in rows if r.get("event") == "spawn"]
    stops = [r for r in rows if r.get("event") == "stop"]
    starts = {r.get("agent_id"): r for r in rows if r.get("event") == "start"}
    # 임무 소요: 같은 디렉터리 키에서 open → 다음 close
    durs, last_open = [], {}
    for r in rows:
        if r.get("event") == "mission_open":
            last_open[r["_k"]] = r
        elif r.get("event") == "mission_close" and r["_k"] in last_open:
            o = last_open.pop(r["_k"])
            durs.append((o.get("grade"), (dt.datetime.fromisoformat(r["ts"]) - dt.datetime.fromisoformat(o["ts"])).total_seconds()))
    by_role = collections.defaultdict(lambda: {"n": 0, "tok": 0, "tok_n": 0, "sec": 0, "sec_n": 0, "ret": collections.Counter()})
    for r in stops:
        b = by_role[r.get("agent_type") or "?"]
        b["n"] += 1
        b["ret"][r.get("ret") or "?"] += 1
        if r.get("tokens"):
            b["tok"] += tok_sum(r["tokens"]); b["tok_n"] += 1
        if r.get("duration_s") is not None:
            b["sec"] += r["duration_s"]; b["sec_n"] += 1
    return {
        "missions": {"open": len(opens), "close": len(closes),
                     "by_grade": dict(collections.Counter(r.get("grade") for r in opens)),
                     "lite": sum(1 for r in opens if r.get("lite")),
                     "verdicts": dict(collections.Counter(r.get("gate_result") for r in closes)),
                     "avg_min_by_grade": {g: round(sum(s for gg, s in durs if gg == g) / 60 / max(1, sum(1 for gg, _ in durs if gg == g)), 1)
                                          for g in sorted({g for g, _ in durs if g})}},
        "spawns": {"total": len(spawns), "deny": sum(1 for r in spawns if r.get("decision") == "deny"),
                   "untyped": sum(1 for r in spawns if not r.get("registered")),
                   "brief_over": sum(1 for r in spawns if r.get("brief_over")),
                   "brief_avg_chars": round(sum(r.get("brief_chars") or 0 for r in spawns) / max(1, sum(1 for r in spawns if "brief_chars" in r))),
                   "by_model": dict(collections.Counter(r.get("model_resolved") for r in spawns))},
        "returns": dict(collections.Counter(r.get("ret") or "?" for r in stops)),
        "unreturned": sum(1 for a in starts if a not in {r.get("agent_id") for r in stops}),
        "tokens": {"total": sum(b["tok"] for b in by_role.values()), "measured_stops": sum(b["tok_n"] for b in by_role.values())},
        "blocks": {k: ev.get(k, 0) for k in ("lead_block", "lead_bypass_after_block", "gate_block", "gate_bypass_after_blocks", "gate_ok", "return_block", "jr_block", "jr_bypass_after_block")},
        "roles": {k: {"n": v["n"], "avg_tok": round(v["tok"] / v["tok_n"]) if v["tok_n"] else None,
                      "avg_min": round(v["sec"] / v["sec_n"] / 60, 1) if v["sec_n"] else None, "ret": dict(v["ret"])}
                  for k, v in sorted(by_role.items(), key=lambda kv: -kv[1]["tok"])},
    }


def md(m, days):
    L = [f"# 하네스 운영 지표 — 최근 {days}일 ({dt.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')})", ""]
    mi, sp, bl = m["missions"], m["spawns"], m["blocks"]
    L += ["| 구분 | 값 |", "|---|---|",
          f"| 임무 open / close | {mi['open']} / {mi['close']} |",
          f"| 등급 분포 | {', '.join(f'{k}:{v}' for k, v in sorted(mi['by_grade'].items(), key=lambda kv: str(kv[0]))) or '-'} |",
          f"| 경량 M 비율 | {mi['lite']}/{mi['by_grade'].get('M', 0)} |",
          f"| 판정 분포 | {', '.join(f'{k}:{v}' for k, v in mi['verdicts'].items()) or '-'} |",
          f"| 평균 소요(분, 등급별) | {', '.join(f'{k}:{v}' for k, v in mi['avg_min_by_grade'].items()) or '-'} |",
          f"| 소환 / 거부 / 역할 파일 없음 | {sp['total']} / {sp['deny']} / {sp['untyped']} |",
          f"| 브리프 평균 글자 · 상한 초과 | {sp['brief_avg_chars']} · {sp['brief_over']} |",
          f"| 모델 분포 | {', '.join(f'{k}:{v}' for k, v in sp['by_model'].items()) or '-'} |",
          f"| 반환 분류 | {', '.join(f'{k}:{v}' for k, v in m['returns'].items()) or '-'} · 미반환 {m['unreturned']} |",
          f"| 팀원 토큰 합계(측정 {m['tokens']['measured_stops']}건) | {m['tokens']['total']:,} |",
          f"| 차단: 팀장 / 게이트 / 수집 마감 / 합동 검토 | {bl['lead_block']} / {bl['gate_block']} / {bl['return_block']} / {bl['jr_block']} |",
          f"| 우회: 팀장 / 게이트 / 합동 검토 | {bl['lead_bypass_after_block']} / {bl['gate_bypass_after_blocks']} / {bl['jr_bypass_after_block']} |", ""]
    if m["roles"]:
        L += ["## 자리별", "", "| 자리 | 반환 | 평균 토큰 | 평균 분 | 분류 |", "|---|---|---|---|---|"]
        for k, v in list(m["roles"].items())[:20]:
            L.append(f"| {k} | {v['n']} | {v['avg_tok'] if v['avg_tok'] is not None else '-'} | {v['avg_min'] if v['avg_min'] is not None else '-'} | {', '.join(f'{a}:{b}' for a, b in v['ret'].items())} |")
    return "\n".join(L) + "\n"


def main():
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 7
    m = compute(load(days))
    if "--json" in sys.argv:
        print(json.dumps(m, ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(md(m, days))
    return 0


if __name__ == "__main__":
    sys.exit(main())
