#!/usr/bin/env python3
"""oracle-urls.py — 보고서·조사 파일의 URL 실재 확인 (research-team 결정적 오라클).
LLM 검증자 앞단에서 돈다: 출처 URL 이 살아 있는가(2xx/3xx), 죽었는가(4xx/5xx/연결 실패), 리다이렉트 끝이 어디인가.

용법: oracle-urls.py <파일 또는 디렉터리>... [--timeout 8] [--out _workspace/03_oracle_urls.md]
종료코드: 0 전부 살아 있음 · 1 죽은 URL 있음 · 2 입력 오류. 네트워크가 막힌 환경이면 '확인 불가'로 적고 1 이 아닌 0 을 돌려주지 않는다(→ 5 = 확인 불가).
"""
import os
import re
import sys
import urllib.request
import urllib.error
import socket

URL_RE = re.compile(r"https?://[^\s<>()\[\]\"'`]+")


def collect(paths):
    urls = {}
    for p in paths:
        files = []
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                files += [os.path.join(root, f) for f in fs if f.endswith((".md", ".txt", ".json"))]
        else:
            files.append(p)
        for f in files:
            try:
                s = open(f, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            for u in URL_RE.findall(s):
                u = u.rstrip(".,;:!?)»”’")
                urls.setdefault(u, set()).add(os.path.basename(f))
    return urls


def check(u, timeout):
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "ju-harness-oracle/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        if e.code in (403, 405):   # HEAD 거부 → GET 1회
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "ju-harness-oracle/1.0"})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return r.status, r.geturl()
            except urllib.error.HTTPError as e2:
                return e2.code, u
            except Exception as e2:
                return f"ERR {type(e2).__name__}", u
        return e.code, u
    except Exception as e:
        return f"ERR {type(e).__name__}", u


def main(argv):
    timeout, out, paths = 8, None, []
    i = 0
    while i < len(argv):
        if argv[i] == "--timeout":
            timeout = int(argv[i + 1]); i += 2
        elif argv[i] == "--out":
            out = argv[i + 1]; i += 2
        else:
            paths.append(argv[i]); i += 1
    if not paths:
        print(__doc__); return 2
    urls = collect(paths)
    rows, dead, unreachable = [], 0, 0
    for u, srcs in sorted(urls.items()):
        st, final = check(u, timeout)
        if isinstance(st, int):
            ok = 200 <= st < 400
            tag = "살아 있음" if ok else "죽음"
            dead += 0 if ok else 1
        else:
            tag = "확인 불가"; unreachable += 1
        rows.append((tag, st, u, final if final != u else "", ", ".join(sorted(srcs))))
    md = [f"# URL 실재 확인 — {len(urls)}개 (타임아웃 {timeout}s)", "",
          f"살아 있음 {len(urls) - dead - unreachable} · 죽음 {dead} · 확인 불가 {unreachable}", "",
          "| 판정 | 상태 | URL | 리다이렉트 끝 | 출처 파일 |", "|---|---|---|---|---|"]
    md += [f"| {t} | {s} | {u} | {f} | {src} |" for t, s, u, f, src in rows]
    md += ["", "규칙: '죽음' URL 을 근거로 쓴 문장은 LLM 검증 전에 FIX. '확인 불가'가 전부면 네트워크 문제이니 오라클 미실행으로 보고."]
    text = "\n".join(md)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True); open(out, "w", encoding="utf-8").write(text + "\n")
        print(f"[oracle-urls] {out} · 살아 있음 {len(urls) - dead - unreachable} · 죽음 {dead} · 확인 불가 {unreachable}")
    else:
        print(text)
    if urls and unreachable == len(urls):
        return 5
    return 1 if dead else 0


if __name__ == "__main__":
    socket.setdefaulttimeout(10)
    sys.exit(main(sys.argv[1:]))
