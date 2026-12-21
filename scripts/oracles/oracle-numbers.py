#!/usr/bin/env python3
"""oracle-numbers.py — 마크다운 보고서의 숫자 정합 검사 (strategy-team·cost-team 결정적 오라클).
LLM 이 쓴 표의 합계·비율이 실제로 맞는지 코드로 다시 센다. 재무 추정·원가 리포트에서 가장 흔한 오류(합계 불일치, 비율 계산 오류, 전후 수치 모순)를 판정 앞단에서 잡는다.

검사:
  T1 표 합계: 행 머리가 합계/총계/계/Total/소계 인 행의 각 숫자 열이 위 행들의 합과 맞는가(허용 오차 0.5% 또는 ±1)
  T2 비율: "a/b = x%", "a ÷ b = x%", "(a/b) x%" 패턴 재계산 (허용 ±0.5pt)
  T3 합산 식: "a + b + c = d" 패턴 재계산
  T4 같은 지표 다른 값: 같은 라벨(예: '누수 추정 합계')이 문서 안에서 서로 다른 값으로 두 번 이상 나오면 모순 후보로 보고
용법: oracle-numbers.py <report.md>... [--out _workspace/03_oracle_numbers.md]
종료코드: 0 불일치 없음 · 1 불일치 있음 · 2 입력 오류
"""
import os
import re
import sys

NUM = r"[-+]?\d[\d,]*(?:\.\d+)?"
TOTAL_WORDS = ("합계", "총계", "소계", "계", "total", "sum", "합")


def to_num(s):
    s = s.strip().replace(",", "").replace("원", "").replace("₩", "").replace("%", "").replace("pt", "")
    s = re.sub(r"[^\d.\-+]", "", s)
    try:
        return float(s) if s not in ("", "-", "+", ".") else None
    except ValueError:
        return None


def parse_tables(text):
    tables, cur = [], []
    for ln in text.split("\n"):
        if ln.strip().startswith("|") and ln.strip().endswith("|"):
            cur.append([c.strip() for c in ln.strip()[1:-1].split("|")])
        else:
            if len(cur) >= 3:
                tables.append(cur)
            cur = []
    if len(cur) >= 3:
        tables.append(cur)
    return tables


def check_tables(text, fname, issues):
    for ti, t in enumerate(parse_tables(text), 1):
        body = [r for r in t[1:] if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
        if not body:
            continue
        for ri, row in enumerate(body):
            head = (row[0] if row else "").lower()
            if not any(w in head for w in TOTAL_WORDS):
                continue
            above = body[:ri]
            for ci in range(1, len(row)):
                tv = to_num(row[ci]) if ci < len(row) else None
                if tv is None:
                    continue
                vals = [to_num(r[ci]) for r in above if ci < len(r)]
                vals = [v for v in vals if v is not None]
                if len(vals) < 2:
                    continue
                s = sum(vals)
                tol = max(1.0, abs(tv) * 0.005)
                if abs(s - tv) > tol:
                    issues.append(("T1 표 합계", fname, f"표 {ti} '{row[0]}' 열 {ci}: 적힌 {tv:g} vs 계산 {s:g} (차 {s - tv:+g})"))


def check_ratios(text, fname, issues):
    for m in re.finditer(rf"({NUM})\s*[/÷]\s*({NUM})\s*[=≈]\s*({NUM})\s*%", text):
        a, b, x = to_num(m.group(1)), to_num(m.group(2)), to_num(m.group(3))
        if a is None or not b or x is None:
            continue
        calc = a / b * 100
        if abs(calc - x) > 0.5:
            issues.append(("T2 비율", fname, f"'{m.group(0).strip()}' → 계산 {calc:.2f}%"))


def check_sums(text, fname, issues):
    for m in re.finditer(rf"((?:{NUM}\s*\+\s*){{1,6}}{NUM})\s*=\s*({NUM})", text):
        parts = [to_num(p) for p in re.split(r"\+", m.group(1))]
        tot = to_num(m.group(2))
        if None in parts or tot is None:
            continue
        s = sum(parts)
        if abs(s - tot) > max(1.0, abs(tot) * 0.005):
            issues.append(("T3 합산 식", fname, f"'{m.group(0).strip()}' → 계산 {s:g}"))


def check_same_label(text, fname, issues):
    seen = {}
    for m in re.finditer(rf"([가-힣A-Za-z][가-힣A-Za-z ·]{{2,30}}(?:합계|총계|추정|비율|율|금액|원가|마진|매출|이익))\s*[:：=]\s*(?:월\s*)?({NUM})\s*(원|%|pt|건)?", text):
        label, val = m.group(1).strip(), to_num(m.group(2))
        if val is None:
            continue
        seen.setdefault(label, set()).add(val)
    for label, vals in seen.items():
        if len(vals) > 1:
            issues.append(("T4 같은 지표 다른 값", fname, f"'{label}': {sorted(vals)} — 모순인지 시점 차이인지 명시 필요"))


def main(argv):
    out, files = None, []
    i = 0
    while i < len(argv):
        if argv[i] == "--out":
            out = argv[i + 1]; i += 2
        else:
            files.append(argv[i]); i += 1
    if not files:
        print(__doc__); return 2
    issues = []
    for f in files:
        try:
            text = open(f, encoding="utf-8").read()
        except Exception as e:
            print(f"읽기 실패 {f}: {e}", file=sys.stderr); return 2
        fname = os.path.basename(f)
        check_tables(text, fname, issues); check_ratios(text, fname, issues); check_sums(text, fname, issues); check_same_label(text, fname, issues)
    md = [f"# 숫자 정합 검사 — {', '.join(os.path.basename(f) for f in files)}", "", f"불일치 {len(issues)}건", ""]
    if issues:
        md += ["| 검사 | 파일 | 내용 |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in issues]
    md += ["", "규칙: T1~T3 불일치는 LLM 검증 전에 작성자가 고친다(수치 또는 식). T4 는 시점·정의 차이면 문장에 명시, 아니면 모순으로 FIX."]
    text = "\n".join(md)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True); open(out, "w", encoding="utf-8").write(text + "\n")
        print(f"[oracle-numbers] {out} · 불일치 {len(issues)}")
    else:
        print(text)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
