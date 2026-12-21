#!/usr/bin/env python3
"""stage-time.py — 검증 단계별 소요 시간 기록 (rules/verification-tiers.md §7). 다음 검토를 추정이 아니라 실측으로 하기 위해.

  python3 ~/ju-harness-public/scripts/stage-time.py --dir D start <단계> [메모]     예) start codex-2  /  start detail  /  start e2e
  python3 ~/ju-harness-public/scripts/stage-time.py --dir D end   <단계> [결과]     예) end codex-2 "H0 M1 L3"
  python3 ~/ju-harness-public/scripts/stage-time.py --dir D show                    단계별 표(markdown) — 보고 '검증' 줄에 붙인다
  python3 ~/ju-harness-public/scripts/stage-time.py --sum <저장소 루트>              docs/harness/**/_workspace 전체 합산(단계 종류별 평균·합계)
파일: D/_workspace/stage_times.jsonl  {ts, stage, event:start|end, note}  (KST, 추가만 — 지우지 않는다)
단계 이름 관례: impl · qa · e2e · codex-<회차> · detail · final · fix-<회차>
"""
import datetime as _dt
import glob
import json
import os
import sys

KST = _dt.timezone(_dt.timedelta(hours=9))


def fpath(d):
    p = os.path.join(d, "_workspace", "stage_times.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def rows(p):
    out = []
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def pairs(rs):
    open_, done = {}, []
    for r in rs:
        if r.get("event") == "start":
            open_[r["stage"]] = r
        elif r.get("event") == "end" and r["stage"] in open_:
            s = open_.pop(r["stage"])
            sec = (_dt.datetime.fromisoformat(r["ts"]) - _dt.datetime.fromisoformat(s["ts"])).total_seconds()
            done.append((r["stage"], s["ts"][:16], sec, r.get("note", "")))
    return done, open_


def fmt(sec):
    m = int(sec // 60)
    return f"{m // 60}시간 {m % 60}분" if m >= 60 else f"{m}분 {int(sec % 60)}초"


def main(argv):
    d = "."
    if argv[:1] == ["--dir"]:
        d, argv = argv[1], argv[2:]
    if not argv:
        sys.stdout.write(__doc__); return 2
    cmd = argv[0]
    if cmd in ("start", "end") and len(argv) >= 2:
        rec = {"ts": _dt.datetime.now(KST).isoformat(timespec="seconds"), "stage": argv[1], "event": cmd, "note": " ".join(argv[2:])}
        with open(fpath(d), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        os.chmod(fpath(d), 0o600)
        print(f"[stage] {cmd} {argv[1]} {rec['ts']}")
        return 0
    if cmd == "show":
        done, open_ = pairs(rows(fpath(d)))
        print("| 단계 | 시작(KST) | 소요 | 결과 |\n|---|---|---|---|")
        for st, t, sec, note in done:
            print(f"| {st} | {t} | {fmt(sec)} | {note} |")
        for st, r in open_.items():
            print(f"| {st} | {r['ts'][:16]} | (진행 중) | |")
        print(f"\n합계 {fmt(sum(x[2] for x in done))} · 단계 {len(done)}개")
        return 0
    if cmd == "--sum" or argv[0] == "sum":
        root = argv[1] if len(argv) > 1 else "."
        agg = {}
        for p in glob.glob(os.path.join(root, "docs", "harness", "**", "_workspace", "stage_times.jsonl"), recursive=True):
            for st, _, sec, _ in pairs(rows(p))[0]:
                k = st.split("-")[0]
                agg.setdefault(k, []).append(sec)
        print("| 단계 종류 | 횟수 | 평균 | 합계 |\n|---|---|---|---|")
        for k, v in sorted(agg.items(), key=lambda x: -sum(x[1])):
            print(f"| {k} | {len(v)} | {fmt(sum(v) / len(v))} | {fmt(sum(v))} |")
        return 0
    sys.stdout.write(__doc__); return 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--sum":
        sys.exit(main(["sum"] + sys.argv[2:]))
    sys.exit(main(sys.argv[1:]))
