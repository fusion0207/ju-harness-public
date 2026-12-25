#!/usr/bin/env python3
"""ju_hints.py — 평소 말투의 요청('요약해 줘' 등)을 알아보고 원하는 결과 조건 한 줄을 돌려준다.

표: config/request-hints.json (JU_HINTS_FILE 로 바꿀 수 있다). 끄기: JU_REQUEST_HINTS=0
부르는 곳: libs/ju_enforce.py cmd_intake (UserPromptSubmit). 직접 확인: python3 libs/ju_hints.py "이 보고서 요약해 줘"
붙여넣은 자료·터미널 기록·코드 블록·인용 속 낱말은 요청이 아니므로 보지 않는다. 표가 없거나 깨졌으면 빈 문자열(훅을 막지 않는다).
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 요청이 아닌 부분: 붙여넣은 글 태그 · 코드 블록 · 인라인 코드 · 인용 줄 · 따옴표 속
NOISE = [r"<pasted_content.*?</pasted_content[^>]*>", r"```.*?(```|\Z)", r"`[^`\n]*`", r"(?m)^\s*>.*$",
         r"\"[^\"\n]*\"|“[^”\n]*”|'[^'\n]*'|‘[^’\n]*’"]
# 터미널 프롬프트 줄: 'joo@mac 폴더 % 명령' · 'user@host:~$ 명령'
SHELL = re.compile(r"^\s*(\([^)]*\)\s*)?[\w.-]+@[\w.-]+[^\n%$#]*[%$#](\s|$)")
NEG = re.compile(r"^\S*\s*(하지|말고|말아|마라|금지|필요\s*없)")


def drop_terminal(prompt):
    """붙여넣은 터미널 기록을 뺀다 — 첫 프롬프트 줄부터 마지막 프롬프트 줄까지, 이어지는 출력은 빈 줄 전까지."""
    lines = prompt.split("\n")
    at = [i for i, x in enumerate(lines) if SHELL.match(x)]
    if not at:
        return prompt
    end = at[-1] + 1
    while end < len(lines) and lines[end].strip():
        end += 1
    return "\n".join(lines[:at[0]] + lines[end:])


def own_words(prompt):
    prompt = drop_terminal(prompt)
    for p in NOISE:
        prompt = re.sub(p, " ", prompt, flags=re.S)
    # 태그 없이 붙은 긴 자료: 요청은 보통 맨 앞이나 맨 뒤에 있다
    return prompt if len(prompt) <= 1200 else prompt[:400] + "\n" + prompt[-400:]


def find(prompt):
    """[(id, hint)] — 표 순서대로, 최대 max 개."""
    with open(os.environ.get("JU_HINTS_FILE") or os.path.join(ROOT, "config", "request-hints.json"), encoding="utf-8") as f:
        table = json.load(f)
    text, got = own_words(prompt), []
    for h in table["hints"]:
        for m in re.finditer(h["match"], text):
            line = text[text.rfind("\n", 0, m.start()) + 1:(text.find("\n", m.end()) + 1 or len(text) + 1) - 1]
            if (h.get("skip") and re.search(h["skip"], line)) or NEG.match(text[m.end():m.end() + 12]):
                continue
            got.append((h["id"], h["hint"]))
            break
    return got[:int(table.get("max", 2))]


def context(prompt):
    if os.environ.get("JU_REQUEST_HINTS") == "0":
        return ""
    try:
        got = find(prompt)
    except Exception:
        return ""
    if not got:
        return ""
    return ("[결과 조건 자동 매칭] " + " / ".join(f"{i}: {h}" for i, h in got)
            + " (사용자가 형식·분량을 정했으면 그쪽이 우선. 실제 요청이 이 유형이 아니면 무시하고, 이 안내를 답에 언급하지 않는다)")


if __name__ == "__main__":
    print(context(" ".join(sys.argv[1:])) or "(매칭 없음)")
