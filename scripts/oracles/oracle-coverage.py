#!/usr/bin/env python3
"""oracle-coverage.py — 요건 반영·출처 신선도 결정적 검사 (lib-team 결정적 오라클).
제출 문서(사업계획서·제안서·약관·신고서)에서 코드로 셀 수 있는 두 가지를 본다.
  ① 요건 반영: 요건표(_workspace/01_requirements.md)의 ID(REQ-01, R-3, Q12 …)가 최종 문서에 하나도 빠짐없이 나오는가
     (최종 문서에는 각 절 끝이나 대응표에 `[REQ-01]` 처럼 요건 ID 를 단다 — lib-team 작성 규칙)
  ② 출처·확인일: 법령 조문(제N조)·고시·공고번호·금액·비율이 나온 줄(또는 바로 다음 줄이 '출처…'로 시작할 때 그 줄)에 `출처`/`근거` 와 `확인일 YYYY-MM-DD` 가 있는가.
     확인일이 90일(JU_COVERAGE_STALE_DAYS)보다 오래되면 STALE
용법: oracle-coverage.py <최종 문서> --req <요건표.md> [--out _workspace/03_oracle_coverage.md] [--today YYYY-MM-DD]
종료코드: 0 통과 · 1 누락/근거 없음/STALE 있음 · 2 입력 오류
"""
import datetime as dt
import os
import re
import sys

ID_RE = re.compile(r"\b((?:REQ|R|Q|EV|C)-?\d{1,3}(?:\.\d+)?)\b")
CLAIM_RE = re.compile(r"(제\s?\d+\s?조(?:의\s?\d+)?|고시\s?제?\s?\d{4}-\d+|공고\s?제?\s?\d{4}-\d+|\d[\d,]*(?:\.\d+)?\s?(?:억|만)?\s?원\b|\d+(?:\.\d+)?\s?%)")
SRC_RE = re.compile(r"(출처|근거|source)", re.I)
DATE_RE = re.compile(r"확인(?:일)?\s*[:：]?\s*(20\d\d)[-./](\d{1,2})[-./](\d{1,2})")


def kst_today():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.stderr.write(__doc__); return 2
    doc, req, out, today = argv[0], None, None, kst_today()
    i = 1
    try:
        while i < len(argv):
            if argv[i] == "--req":
                req = argv[i + 1]; i += 2
            elif argv[i] == "--out":
                out = argv[i + 1]; i += 2
            elif argv[i] == "--today":
                today = dt.date.fromisoformat(argv[i + 1]); i += 2
            else:
                i += 1
    except (IndexError, ValueError) as e:
        sys.stderr.write(f"입력 오류: {e}\n{__doc__}"); return 2
    try:
        text = open(doc, encoding="utf-8").read()
    except OSError as e:
        sys.stderr.write(f"입력 오류: {e}\n"); return 2
    stale_days = int(os.environ.get("JU_COVERAGE_STALE_DAYS", "90"))
    rep = [f"# oracle-coverage — {os.path.basename(doc)} (기준일 {today} KST)", ""]
    bad = 0

    # ① 요건 반영
    if req and os.path.exists(req):
        ids = []
        for line in open(req, encoding="utf-8"):
            if line.lstrip().startswith("|"):
                m = ID_RE.search(line.split("|")[1] if line.count("|") > 2 else line)
                if m and m.group(1) not in ids:
                    ids.append(m.group(1))
        missing = [x for x in ids if not re.search(r"(?<![\w-])" + re.escape(x) + r"(?![\w.])", text)]
        rep += [f"## ① 요건 반영: {len(ids) - len(missing)}/{len(ids)}", ""]
        rep += [f"- 누락: `{x}`" for x in missing] or ["- 누락 없음"]
        bad += len(missing)
        if not ids:
            rep.append("- [!!] 요건표에서 ID 를 못 찾음(첫 열에 REQ-01 형식) — 미실행으로 본다(통과 아님)"); bad += 1
    else:
        rep += ["## ① 요건 반영: 요건표 없음 — 미실행(통과 아님)"]; bad += 1

    # ② 출처·확인일
    lines = text.split("\n")
    nosrc, stale, ok = [], [], 0
    for n, line in enumerate(lines):
        if line.lstrip().startswith(("#", "|---")) or not CLAIM_RE.search(line):
            continue
        nxt = lines[n + 1] if n + 1 < len(lines) else ""
        ctx = line + (" " + nxt if re.match(r"^\s*[(>*\-]*\s*(출처|근거|source)", nxt, re.I) else "")   # 다음 줄은 출처 줄일 때만
        d = DATE_RE.search(ctx)
        if not SRC_RE.search(ctx) or not d:
            nosrc.append((n + 1, line.strip()[:90]))
            continue
        try:
            age = (today - dt.date(int(d.group(1)), int(d.group(2)), int(d.group(3)))).days
        except ValueError:
            nosrc.append((n + 1, line.strip()[:90])); continue
        if age < 0:
            nosrc.append((n + 1, "확인일이 미래 — " + line.strip()[:80])); continue
        if age > stale_days:
            stale.append((n + 1, age, line.strip()[:90]))
        else:
            ok += 1
    rep += ["", f"## ② 출처·확인일: 근거 있음 {ok} · 근거/확인일 없음 {len(nosrc)} · {stale_days}일 초과 {len(stale)}", ""]
    rep += [f"- L{n}: 근거·확인일 없음 — {s}" for n, s in nosrc[:80]]
    rep += [f"- L{n}: 확인 {a}일 전(STALE) — {s}" for n, a, s in stale[:80]]
    bad += len(nosrc) + len(stale)
    rep += ["", f"판정: {'통과' if bad == 0 else f'미통과 {bad}건 — 작성자 수정 후 재실행'}"]
    body = "\n".join(rep) + "\n"
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        open(out, "w", encoding="utf-8").write(body)
    sys.stdout.write(body)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
