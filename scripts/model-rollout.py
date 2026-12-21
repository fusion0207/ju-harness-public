#!/usr/bin/env python3
"""model-rollout.py — 자리별 모델 전환 절차
현황 → 가능 점검 → 미리보기 → 승인 적용(디스크 백업·잠금·자동 원복) → 기록 → 복원. 역할 파일(agents/*.md) 머리말의 `model:` 한 줄만 바꾼다.

  python3 scripts/model-rollout.py inventory [--all]            자리 × 모델 표(모델별 개수)
  python3 scripts/model-rollout.py check [모델…]                 모델별 1회 호출로 응답 확인 + 별칭이 가리키는 실제 모델 ID 기록
                                                                 (기본: 역할 파일에 쓰인 모델 전부. claude CLI 필요, 호출당 소량 토큰)
  python3 scripts/model-rollout.py plan <현재> <새 모델> [--only <glob>]    바뀔 자리 미리보기(파일은 그대로)
  python3 scripts/model-rollout.py apply <현재> <새 모델> [--only <glob>] --yes [--temp] [--tag <이름>] [--note "사유"]
                                                                 적용. 백업·진행 상태를 먼저 디스크에 쓰고, 어디서든 실패하면 백업으로 전부 원복
  python3 scripts/model-rollout.py restore [--tag <이름>]       직전 적용 되돌리기. 그 사이 사람이 바꾼 자리는 덮어쓰지 않고 보고(기록 유지)
  python3 scripts/model-rollout.py confirm [--tag <이름>]       적용 확정(역할 파일 그대로, 되돌리기 기록만 지움) — 새 모델 정식 도입 뒤 커밋
  python3 scripts/model-rollout.py status                       임시 운영 여부·직전 적용·최근 점검 결과
기록: 적용·복원·점검 이력은 docs/model-map.md(커밋 대상)에 한 줄씩, 되돌리기 상태·백업은 .model-rollout/(git 제외).
"""
import argparse, datetime as dt, fcntl, fnmatch, glob, json, os, re, shutil, subprocess, sys

ROOT = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS = os.path.join(ROOT, "agents")
STATE = os.path.join(ROOT, ".model-rollout")
LAST = os.path.join(STATE, "last-apply.json")
BACKUP = os.path.join(STATE, "backup")
MAP = os.path.join(ROOT, "docs", "model-map.md")
MODEL_LINE = re.compile(r"^model:[ \t]*([A-Za-z0-9._\[\]-]+)[ \t]*\r?$", re.M)
SAFE_MODEL = re.compile(r"[A-Za-z0-9._\[\]-]{2,64}")       # fullmatch 로만 쓴다 — '$' 는 끝 개행도 허용해서


class Fail(Exception):
    pass


def kst():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")


def read(p):
    with open(p, encoding="utf-8", newline="") as f:      # 줄바꿈 변환 없이 — CRLF 파일을 그대로 둔다
        return f.read()


def write(p, text):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, p)


def front_end(text):
    """머리말이 첫 줄 '---' 와 다음 '---' 단독 줄 사이일 때 그 끝 위치. 아니면 None(본문 model: 은 건드리지 않는다)"""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return None
    pos = len(lines[0])
    for l in lines[1:]:
        if l.rstrip("\r\n") == "---":
            return pos
        pos += len(l)
    return None


def model_of(text):
    end = front_end(text)
    m = MODEL_LINE.search(text, 0, end) if end else None
    return m


def roles():
    out = {}
    for p in sorted(glob.glob(os.path.join(AGENTS, "*.md"))):
        m = model_of(read(p))
        out[os.path.basename(p)[:-3]] = {"path": p, "model": m.group(1) if m else None}
    return out


def targets(cur, only):
    return {n: r for n, r in roles().items() if r["model"] == cur and (not only or fnmatch.fnmatch(n, only))}


def log_map(line):
    os.makedirs(os.path.dirname(MAP), exist_ok=True)
    if not os.path.exists(MAP):
        with open(MAP, "w", encoding="utf-8") as f:
            # 머리말(rules/doc-header.md) — 갱신 날짜는 기록부를 만든 날
            f.write("# 모델 매핑 기록 — 자리별 모델 전환·점검 이력 (scripts/model-rollout.py 가 한 줄씩 쓴다)\n"
                    "> **무슨 문서** 자리별 모델 전환·점검 이력 기록부. `scripts/model-rollout.py` 가 한 줄씩 덧붙인다.\n"
                    "> **보면 알 수 있는 것** 언제 어떤 모델 별칭(opus·sonnet·fable)을 점검·적용·복원했고 실제 모델 ID 가 무엇이었는지.\n"
                    f"> **언제 보나** 모델 교체 전후, 모델 별칭이 실제로 무엇을 가리키는지 확인할 때 · **상태** 현행 · **갱신** {kst()[:10]}\n\n"
                    "| 시각 | 동작 | 내용 | 사유 |\n|---|---|---|---|\n")
    with open(MAP, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def set_model(path, old, new):
    t = read(path)
    m = model_of(t)
    if not m or m.group(1) != old:
        raise Fail(f"{os.path.basename(path)}: 머리말 model 이 {old} 아님")
    t2 = t[:m.start(1)] + new + t[m.end(1):]
    write(path, t2)
    chk = model_of(read(path))
    if not chk or chk.group(1) != new:            # 바꾼 뒤 다시 읽어 확인
        raise Fail(f"{os.path.basename(path)}: 적용 확인 실패")


class Lock:
    """apply·restore 공통 배타 잠금 — 조회부터 상태 저장까지 한 번에 하나만"""
    def __enter__(self):
        os.makedirs(STATE, exist_ok=True)
        self.f = open(os.path.join(STATE, "lock"), "w")
        try:
            fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.f.close()
            raise Fail("다른 전환이 진행 중이다(.model-rollout/lock) — 끝난 뒤 다시")
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()


def load_state():
    """상태 파일 읽기 — 손상이면 Fail(백업 폴더 위치를 알려 수동 복구하게)"""
    if not os.path.exists(LAST):
        return None
    try:
        s = json.load(open(LAST, encoding="utf-8"))
        assert isinstance(s, dict) and isinstance(s.get("roles"), list) and s.get("cur") and s.get("new")
        return s
    except Exception:
        raise Fail(f"상태 파일 손상: {LAST} — 백업은 {BACKUP}/<자리>.md 에 원본 그대로 있다. 확인 후 상태 파일을 지우고 다시")


def save_state(s):
    tmp = LAST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LAST)


def cmd_inventory(a):
    rs = roles()
    cnt = {}
    for r in rs.values():
        cnt[r["model"] or "(없음)"] = cnt.get(r["model"] or "(없음)", 0) + 1
    print("모델별: " + " · ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])))
    if getattr(a, "all", False):
        print("| 자리 | 모델 |\n|---|---|")
        for n, r in rs.items():
            print(f"| {n} | {r['model'] or '-'} |")
    return 0


def probe(model, timeout):
    """claude -p 1회 호출 — works / not_supported / unknown 과 실제 응답 모델 ID. 응답 형식을 검증한다"""
    if not shutil.which("claude"):
        return "unknown", None, "claude CLI 없음"
    try:
        r = subprocess.run(["claude", "-p", "--model", model, "--output-format", "json", "--max-turns", "1", "한 단어로만 답: 확인"],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "unknown", None, f"{timeout}초 초과"
    try:
        d = json.loads(r.stdout or "")
    except Exception:
        d = None
    if not isinstance(d, dict):
        return "unknown", None, "응답 형식 오류(JSON 객체 아님)"
    usage = d.get("modelUsage") if isinstance(d.get("modelUsage"), dict) else {}
    ids = ",".join(sorted(usage.keys())) or None
    if r.returncode == 0 and d.get("is_error") is False and isinstance(d.get("result"), str) and d["result"].strip():
        return "works", ids, "" if ids else "실제 모델 ID 미확인"
    msg = str(d.get("result") or r.stderr or "").strip().replace("\n", " ")[:160]
    return ("not_supported" if re.search(r"(not.?found|invalid model|not available|지원하지|없는 모델|does not exist)", msg, re.I) else "unknown"), None, msg


def cmd_check(a):
    models = a.models or sorted({r["model"] for r in roles().values() if r["model"]})
    res = {}
    for m in models:
        if not SAFE_MODEL.fullmatch(m):
            print(f"- {m!r}: 형식 오류(영문·숫자·.-_[] 2~64자)"); res[m] = "unknown"; continue
        st, ids, why = probe(m, a.timeout)
        res[m] = st
        print(f"- {m}: {st}" + (f" → 실제 {ids}" if ids else "") + (f" ({why})" if why else ""))
        log_map(f"| {kst()} | check | {m} → {st}{(' · 실제 ' + ids) if ids else ''} | {why or '-'} |")
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, "last-check.json"), "w", encoding="utf-8") as f:
        json.dump({"at": kst(), "result": res}, f, ensure_ascii=False, indent=2)
    return 0 if all(v == "works" for v in res.values()) else 1


def cmd_plan(a):
    t = targets(a.cur, a.only)
    print(f"미리보기: {a.cur} → {a.new} · {len(t)}자리" + (f" (--only {a.only})" if a.only else ""))
    for n in t:
        print(f"  - {n}")
    return 0 if t else 1


def cmd_apply(a):
    for m in (a.cur, a.new):
        if not SAFE_MODEL.fullmatch(m):
            print(f"모델 이름 형식 오류: {m!r}"); return 2
    if a.cur == a.new:
        print("현재와 새 모델이 같다"); return 2
    if not a.yes:
        cmd_plan(a); print("적용하려면 --yes (미리보기만 했다)"); return 3
    with Lock():
        if load_state():
            print("직전 적용이 아직 복원되지 않았다 — 먼저 restore(또는 status 로 확인)"); return 2
        t = targets(a.cur, a.only)
        if not t:
            print(f"{a.cur} 인 자리가 없다(--only 확인)"); return 1
        # ① 변경 전에 원본 백업과 '진행 중' 상태를 디스크에 쓴다 — 중간에 죽어도 백업으로 되돌릴 수 있게
        shutil.rmtree(BACKUP, ignore_errors=True); os.makedirs(BACKUP)
        for n, r in t.items():
            shutil.copy2(r["path"], os.path.join(BACKUP, n + ".md"))
        s = {"at": kst(), "cur": a.cur, "new": a.new, "temp": a.temp, "tag": a.tag, "note": a.note,
             "roles": sorted(t), "status": "applying"}
        save_state(s)
        done = []
        try:
            for n, r in t.items():
                set_model(r["path"], a.cur, a.new); done.append(n)
            s["status"] = "applied"; save_state(s)
            if a.temp:
                with open(os.path.join(STATE, "TEMP"), "w") as f:
                    f.write(f"{a.cur}->{a.new}\n")
            log_map(f"| {kst()} | apply{' (임시)' if a.temp else ''}{(' ' + a.tag) if a.tag else ''} | {a.cur} → {a.new} · {len(done)}자리 | {a.note or '-'} |")
        except Exception as e:           # 역할 파일·상태·기록 어디서 실패해도 원본 바이트로 되돌린다
            for n in t:
                b = os.path.join(BACKUP, n + ".md")
                if os.path.exists(b):
                    shutil.copy2(b, t[n]["path"])
            for x in (LAST, os.path.join(STATE, "TEMP")):
                if os.path.exists(x):
                    os.remove(x)
            print(f"적용 실패 → 전부 원복({len(t)}자리 백업에서): {e}")
            try:
                log_map(f"| {kst()} | apply 실패·원복 | {a.cur}→{a.new} {len(done)}/{len(t)} | {e} |")
            except Exception:
                pass
            return 1
    print(f"적용: {a.cur} → {a.new} · {len(done)}자리" + (" · 임시 운영 — 역할 파일을 커밋하지 않는다, 복귀는 restore" if a.temp else "")
          + "\n확인: python3 scripts/model-rollout.py check " + a.new)
    return 0


def cmd_restore(a):
    with Lock():
        s = load_state()
        if not s:
            print("되돌릴 적용 기록 없음"); return 1
        if a.tag and s.get("tag") != a.tag:
            print(f"직전 적용은 '{s.get('tag') or '일반'}' 이다 — '{a.tag}' 복원 대상 아님(다른 전환을 되돌리지 않는다)"); return 2
        rs, restored, already, conflict = roles(), [], [], []
        for n in s["roles"]:
            r = rs.get(n)
            if not r:
                conflict.append(f"{n}(역할 파일 없음)"); continue
            if r["model"] == s["new"]:
                try:
                    set_model(r["path"], s["new"], s["cur"]); restored.append(n)
                except Exception as e:
                    conflict.append(f"{n}({e})")
            elif r["model"] == s["cur"]:
                already.append(n)
            else:                          # 그 사이 사람이 제3의 값으로 바꿨다 — 덮어쓰지 않고 보고
                conflict.append(f"{n}(현재 {r['model']})")
        if conflict:
            s["roles"] = [n for n in s["roles"] if n not in restored and n not in already]
            save_state(s)
            print(f"복원 {len(restored)} · 이미 원래 값 {len(already)} · 충돌 {len(conflict)} — 충돌 자리는 직접 확인: {', '.join(conflict)} (기록 유지)")
            return 1
        os.remove(LAST)
        shutil.rmtree(BACKUP, ignore_errors=True)
        tp = os.path.join(STATE, "TEMP")
        if os.path.exists(tp):
            os.remove(tp)
        log_map(f"| {kst()} | restore{(' ' + s['tag']) if s.get('tag') else ''} | {s['new']} → {s['cur']} · 복원 {len(restored)} · 이미 원래 {len(already)} | {s.get('note') or '-'} |")
    print(f"복원: {s['new']} → {s['cur']} · {len(restored)}자리" + (f" (이미 원래 값 {len(already)})" if already else ""))
    return 0


def cmd_confirm(a):
    """적용을 확정한다 — 역할 파일은 그대로 두고 되돌리기 기록·백업만 지운다(새 모델 정식 도입·예전 폴백 정리). 확정 뒤 역할 파일을 커밋한다."""
    with Lock():
        s = load_state()
        if not s:
            print("확정할 적용 기록 없음"); return 1
        if a.tag and s.get("tag") != a.tag:
            print(f"직전 적용은 '{s.get('tag') or '일반'}' 이다 — '{a.tag}' 확정 대상 아님"); return 2
        if s.get("status") != "applied":
            print("적용이 끝나지 않은 기록이다 — restore 로 되돌린다"); return 2
        os.remove(LAST); shutil.rmtree(BACKUP, ignore_errors=True)
        tp = os.path.join(STATE, "TEMP")
        if os.path.exists(tp):
            os.remove(tp)
        log_map(f"| {kst()} | confirm{(' ' + s['tag']) if s.get('tag') else ''} | {s['cur']} → {s['new']} · {len(s['roles'])}자리 확정 | {s.get('note') or '-'} |")
    print(f"확정: {s['cur']} → {s['new']} · {len(s['roles'])}자리 — 역할 파일을 커밋한다")
    return 0


def cmd_status(a):
    tp, chk = os.path.join(STATE, "TEMP"), os.path.join(STATE, "last-check.json")
    print("상태: " + (f"임시 운영 중({open(tp).read().strip()})" if os.path.exists(tp) else "정상"))
    s = load_state()
    if s:
        print(f"직전 적용: {s['at']} · {s['cur']} → {s['new']} · {len(s['roles'])}자리 · {s.get('status')}" + (f" · {s['tag']}" if s.get("tag") else "") + " · 복원: restore")
    if os.path.exists(chk):
        try:
            c = json.load(open(chk)); print(f"최근 점검: {c['at']} · " + " · ".join(f"{k}={v}" for k, v in c["result"].items()))
        except Exception:
            print("최근 점검: 기록 손상")
    return cmd_inventory(a)


def main(argv):
    ap = argparse.ArgumentParser(prog="model-rollout.py", description="자리별 모델 전환 — 현황·점검·미리보기·적용·복원")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("inventory"); p.add_argument("--all", action="store_true"); p.set_defaults(f=cmd_inventory)
    p = sp.add_parser("check"); p.add_argument("models", nargs="*"); p.add_argument("--timeout", type=int, default=90); p.set_defaults(f=cmd_check)
    for name, f in (("plan", cmd_plan), ("apply", cmd_apply)):
        p = sp.add_parser(name); p.add_argument("cur"); p.add_argument("new"); p.add_argument("--only")
        if name == "apply":
            p.add_argument("--yes", action="store_true"); p.add_argument("--temp", action="store_true")
            p.add_argument("--tag", default=""); p.add_argument("--note", default="")
        p.set_defaults(f=f)
    p = sp.add_parser("restore"); p.add_argument("--tag", default=""); p.set_defaults(f=cmd_restore)
    p = sp.add_parser("confirm"); p.add_argument("--tag", default=""); p.set_defaults(f=cmd_confirm)
    p = sp.add_parser("status"); p.set_defaults(f=cmd_status, all=False)
    a = ap.parse_args(argv)
    try:
        return a.f(a)
    except Fail as e:
        print(f"[model-rollout] {e}"); return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:            # 파이프 상대가 먼저 닫힘(grep -q 등) — 조용히 끝낸다
        sys.exit(0)
