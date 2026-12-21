#!/usr/bin/env python3
"""oracle-links.py — 문서의 내부 링크·상대 경로·앵커 실재 확인 (ops-team docs 레인 · 하네스 문서 결정적 오라클).
매뉴얼·가이드·README 에서 `[텍스트](경로#앵커)` 와 이미지 경로가 실제 파일·절을 가리키는지 코드로 확인한다. 외부 http(s) 는 --web 일 때만 oracle-urls 와 같은 방식으로 확인.

용법: oracle-links.py <파일 또는 디렉터리>... [--web] [--out _workspace/03_oracle_links.md]
종료코드: 0 전부 유효 · 1 끊어진 링크 있음 · 2 입력 오류
"""
import os
import re
import sys

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEAD_RE = re.compile(r"^#{1,6}\s+(.*)$", re.M)


def slug(h):
    h = re.sub(r"[`*_~]", "", h.strip()).lower()
    h = re.sub(r"[^\w\s가-힣-]", "", h)
    return re.sub(r"\s+", "-", h).strip("-")


def anchors_of(path, cache):
    if path in cache:
        return cache[path]
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
        cache[path] = {slug(h) for h in HEAD_RE.findall(text)}
    except Exception:
        cache[path] = set()
    return cache[path]


def main(argv):
    out, web, paths = None, False, []
    i = 0
    while i < len(argv):
        if argv[i] == "--out":
            out = argv[i + 1]; i += 2
        elif argv[i] == "--web":
            web = True; i += 1
        else:
            paths.append(argv[i]); i += 1
    if not paths:
        print(__doc__); return 2
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                files += [os.path.join(root, f) for f in fs if f.endswith(".md")]
        else:
            files.append(p)
    cache, rows, broken, total = {}, [], 0, 0
    web_urls = []
    for f in files:
        try:
            text = open(f, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for m in LINK_RE.finditer(text):
            tgt = m.group(1)
            total += 1
            if tgt.startswith(("http://", "https://")):
                if web:
                    web_urls.append((f, tgt))
                else:
                    rows.append((os.path.relpath(f), tgt, "외부(미확인, --web)"))
                continue
            if tgt.startswith(("mailto:", "tel:")):
                continue
            path_part, _, anchor = tgt.partition("#")
            base = os.path.dirname(f)
            target = os.path.normpath(os.path.join(base, path_part)) if path_part else f
            if path_part and not os.path.exists(target):
                rows.append((os.path.relpath(f), tgt, "끊어짐: 파일 없음")); broken += 1; continue
            if anchor and target.endswith(".md"):
                if slug(anchor) not in anchors_of(target, cache) and anchor.lower() not in anchors_of(target, cache):
                    rows.append((os.path.relpath(f), tgt, "끊어짐: 앵커 없음")); broken += 1; continue
            rows.append((os.path.relpath(f), tgt, "유효"))
    if web and web_urls:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import importlib
            ou = importlib.import_module("oracle-urls".replace("-", "_")) if False else None
        except Exception:
            ou = None
        import urllib.request, urllib.error
        for f, u in web_urls:
            try:
                req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "ju-harness-oracle/1.0"})
                with urllib.request.urlopen(req, timeout=8) as r:
                    st = r.status
            except urllib.error.HTTPError as e:
                st = e.code
            except Exception as e:
                st = f"ERR {type(e).__name__}"
            ok = isinstance(st, int) and 200 <= st < 400
            if not ok:
                broken += 1
            rows.append((os.path.relpath(f), u, f"외부 {st} {'유효' if ok else '끊어짐'}"))
    bad = [r for r in rows if r[2].startswith("끊어짐") or "끊어짐" in r[2]]
    md = [f"# 링크 실재 확인 — 파일 {len(files)} · 링크 {total}", "", f"끊어짐 {broken}건", ""]
    if bad:
        md += ["| 파일 | 링크 | 판정 |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in bad]
    else:
        md += ["끊어진 내부 링크 없음."]
    md += ["", "규칙: 끊어진 링크는 docs 레인이 diff 초안에 포함한다(파일 이동이면 새 경로, 절 삭제면 링크 제거 또는 보관 절로)."]
    text = "\n".join(md)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True); open(out, "w", encoding="utf-8").write(text + "\n")
        print(f"[oracle-links] {out} · 링크 {total} · 끊어짐 {broken}")
    else:
        print(text)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
