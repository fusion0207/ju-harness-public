#!/usr/bin/env python3
"""oracle-contrast.py — 색 대비비(WCAG 2.x) 계산 (design-team 결정적 오라클).
design.md·CSS·토큰 파일에서 전경/배경 색 쌍을 뽑아 대비비를 계산한다. 본문 텍스트 4.5:1, 큰 글씨·UI 컴포넌트 3:1 미달을 판정 앞단에서 잡는다.

입력 인식:
  - 마크다운 표 행에 hex 두 개가 있으면 (앞=전경, 뒤=배경) 쌍으로 본다
  - CSS 블록 안 `color: #xxx` 와 같은 블록의 `background(-color): #yyy`
  - "전경 #xxx / 배경 #yyy", "text #xxx on #yyy" 문구
용법: oracle-contrast.py <design.md|*.css|tokens.json>... [--large] [--out _workspace/03_oracle_contrast.md]
종료코드: 0 전부 통과 · 1 미달 있음 · 2 입력 오류
"""
import os
import re
import sys

HEX = r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b"


def lum(hexs):
    h = hexs.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ratio(fg, bg):
    l1, l2 = lum(fg), lum(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def pairs_from_text(text):
    pairs = []
    # 1) 명시 문구
    for m in re.finditer(rf"(?:전경|text|글자|fg)\s*[:：]?\s*({HEX}).{{0,20}}?(?:배경|on|bg|background)\s*[:：]?\s*({HEX})", text, re.I):
        pairs.append((m.group(1), m.group(2), "문구"))
    # 2) 표 행: hex 2개
    for ln in text.split("\n"):
        if ln.strip().startswith("|"):
            hs = re.findall(HEX, ln)
            if len(hs) >= 2:
                pairs.append((hs[0], hs[1], "표 행: " + ln.strip()[:60].replace("|", "/")))
    # 3) CSS 블록
    for blk in re.finditer(r"\{([^{}]*)\}", text):
        body = blk.group(1)
        fg = re.search(r"(?<![-\w])color\s*:\s*(" + HEX + ")", body)
        bg = re.search(r"background(?:-color)?\s*:\s*(" + HEX + ")", body)
        if fg and bg:
            pairs.append((fg.group(1), bg.group(1), "CSS 블록"))
    # 중복 제거
    seen, out = set(), []
    for p in pairs:
        k = (p[0].lower(), p[1].lower())
        if k not in seen:
            seen.add(k); out.append(p)
    return out


def main(argv):
    out, large, files = None, False, []
    i = 0
    while i < len(argv):
        if argv[i] == "--out":
            out = argv[i + 1]; i += 2
        elif argv[i] == "--large":
            large = True; i += 1
        else:
            files.append(argv[i]); i += 1
    if not files:
        print(__doc__); return 2
    thr = 3.0 if large else 4.5
    rows, fails, total = [], 0, 0
    for f in files:
        try:
            text = open(f, encoding="utf-8", errors="ignore").read()
        except Exception as e:
            print(f"읽기 실패 {f}: {e}", file=sys.stderr); return 2
        for fg, bg, src in pairs_from_text(text):
            r = ratio(fg, bg); total += 1
            ok = r >= thr
            fails += 0 if ok else 1
            rows.append((os.path.basename(f), fg, bg, f"{r:.2f}:1", "통과" if ok else f"미달(<{thr})", "AAA" if r >= 7 else "AA" if r >= 4.5 else "AA-large" if r >= 3 else "실패", src))
    md = [f"# 색 대비비 검사 — 쌍 {total}개 · 기준 {thr}:1{'(큰 글씨/UI)' if large else '(본문)'}", "", f"미달 {fails}건", "",
          "| 파일 | 전경 | 배경 | 대비비 | 판정 | 등급 | 출처 |", "|---|---|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e} | {g} | {h} |" for a, b, c, d, e, g, h in rows]
    if total == 0:
        md += ["", "색 쌍을 찾지 못했다 — design.md 표에 전경/배경 hex 를 같은 행에 적거나 CSS 블록을 포함하면 측정된다."]
    md += ["", "규칙: 미달 쌍은 LLM 크리틱 전에 디렉터가 토큰을 조정한다. 장식 요소·비활성 상태는 예외로 표기."]
    text = "\n".join(md)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True); open(out, "w", encoding="utf-8").write(text + "\n")
        print(f"[oracle-contrast] {out} · 쌍 {total} · 미달 {fails}")
    else:
        print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
