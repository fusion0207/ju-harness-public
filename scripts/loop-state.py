#!/usr/bin/env python3
"""loop-state.py — 검증 루프의 수렴·진동을 판정한다.

루프는 "몇 번 돌았나"가 아니라 "나아지고 있나"로 끝나야 한다. 라운드마다 발견 ID 와 잔여 수를 기록하고 두 규칙을 본다:
  ① 잔여 수가 줄지 않으면(≥ 직전) → STALL: 멈추고 사용자 에스컬레이션
  ② 같은 발견 ID 가 두 라운드 연속 → OSCILLATION(진동): 전략실장 자문으로 넘긴다 (verification-verdicts §4 "같은 발견 두 번 반려 → 사람에게" 와 같은 뜻)

용법 (팀 실행 디렉터리 D 에서, 또는 --dir D):
  loop-state.py add <verifier> <APPROVE|REQUEST_CHANGES|UNVERIFIED|PASS|FIX|REDO> [ID ...]   라운드 기록(ID = 반려·FIX 발견 ID; APPROVE/PASS 면 생략)
  loop-state.py check                                                                      현재 판정: CONVERGING | STALL | OSCILLATION | DONE
  loop-state.py show                                                                       라운드 표(markdown) — 보고 §6 '검증' 줄 옆에 붙인다
파일: D/_workspace/loop_state.json  { "rounds": [ {ts, verifier, verdict, findings:[...], remaining:n} ] }
종료코드: check → 0 CONVERGING/DONE, 3 STALL, 4 OSCILLATION (오케스트레이터가 분기에 쓴다)
"""
import datetime as _dt
import json
import os
import sys

PASS_WORDS = {"APPROVE", "PASS"}


def path(d):
    return os.path.join(d, "_workspace", "loop_state.json")


def load(d):
    p = path(d)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            pass
    return {"rounds": []}


def save(d, st):
    p = path(d)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(st, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def judge(rounds):
    """(상태, 사유). 마지막 두 라운드로 판정."""
    if not rounds:
        return "CONVERGING", "기록 없음"
    last = rounds[-1]
    if last["verdict"].upper() in PASS_WORDS and not last["findings"]:
        return "DONE", f"라운드 {len(rounds)} {last['verdict']}"
    if len(rounds) < 2:
        return "CONVERGING", f"라운드 1 · 잔여 {last['remaining']}"
    prev = rounds[-2]
    repeat = sorted(set(prev["findings"]) & set(last["findings"]))
    if repeat:
        return "OSCILLATION", f"같은 발견이 두 라운드 연속: {', '.join(repeat)} → 진단이 틀렸을 가능성. 전략실장 자문 또는 사용자 결정"
    if last["remaining"] >= prev["remaining"] and last["remaining"] > 0:
        return "STALL", f"잔여 {prev['remaining']} → {last['remaining']} (줄지 않음) → 멈추고 사용자 에스컬레이션"
    return "CONVERGING", f"잔여 {prev['remaining']} → {last['remaining']}"


def main(argv):
    d = os.getcwd()
    if "--dir" in argv:
        i = argv.index("--dir"); d = os.path.abspath(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    if not argv:
        print(__doc__); return 2
    cmd, rest = argv[0], argv[1:]
    st = load(d)
    if cmd == "add":
        if len(rest) < 2:
            print("usage: add <verifier> <verdict> [ID ...]", file=sys.stderr); return 2
        verifier, verdict, ids = rest[0], rest[1].upper(), [x.strip(",") for x in rest[2:] if x.strip(",")]
        st["rounds"].append({"ts": _dt.datetime.now().astimezone().isoformat(timespec="seconds"), "verifier": verifier,
                             "verdict": verdict, "findings": ids, "remaining": len(ids)})
        save(d, st)
        state, why = judge(st["rounds"])
        print(f"[loop] 라운드 {len(st['rounds'])} 기록 · {verifier} {verdict} · 잔여 {len(ids)} → {state}: {why}")
        return 0
    if cmd == "check":
        state, why = judge(st["rounds"])
        print(f"{state}: {why}")
        return {"STALL": 3, "OSCILLATION": 4}.get(state, 0)
    if cmd == "show":
        if not st["rounds"]:
            print("(loop_state 없음)"); return 0
        print("| R | 시각 | 검증자 | 판정 | 잔여 | 발견 ID |\n|---|---|---|---|---|---|")
        for i, r in enumerate(st["rounds"], 1):
            print(f"| {i} | {r['ts'][11:16]} | {r['verifier']} | {r['verdict']} | {r['remaining']} | {', '.join(r['findings']) or '-'} |")
        state, why = judge(st["rounds"])
        print(f"\n수렴 판정: **{state}** — {why}")
        return 0
    print(f"unknown: {cmd}", file=sys.stderr); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
