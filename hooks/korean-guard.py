#!/usr/bin/env python3
"""korean-guard.py — Stop 훅: 이번 턴에 Claude 가 쓴 문장 중 영어 문장이 있으면 종료를 막고 한국어로 다시 정리하게 한다.
(rules/korean-only.md §3)

- 대상: 마지막 사용자 메시지 이후 assistant 의 text 블록(생각·도구 호출은 제외).
- 제외: 코드 블록·인라인 코드·URL·따옴표 인용("" “” ‘’ '' 「」)·원문을 말하는 줄 아래 인용 블록(>)·머리가 원문·로그인 표 열·공백 없는 식별자 — 코드 식별자·명령어·경로·원문 인용은 영어여도 된다.
- 판정: 남은 줄에 한글이 0자이고 영문자가 25자 이상이면 영어 줄.
- 무한 반복 방지: stop_hook_active 이면 통과. 끄기: JU_KOREAN_GUARD_DISABLED=1
- 점검 모드: python3 korean-guard.py --audit <transcript.jsonl>  → 세션 전체에서 영어 줄을 찾아 출력
"""
import json, os, re, sys

HANGUL = re.compile(r"[가-힣]")
LATIN = re.compile(r"[A-Za-z]")
STRIP = [
    re.compile(r"```.*?```", re.S),          # 코드 블록
    re.compile(r"`[^`\n]*`"),                 # 인라인 코드
    re.compile(r"https?://\S+"),              # URL
    re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|‘[^’\n]*’|「[^」\n]*」"),    # 따옴표 인용
    re.compile(r"(?<![A-Za-z])'[^'\n]{2,}'(?![A-Za-z])"),   # 홑따옴표 인용(낱말 속 아포스트로피는 제외)
]
# 원문 인용 판정 보완 — 형식만으로 통째 제외하지 않는다.
#  ① 인용 블록(> …)은 바로 위 한글 줄(2줄 안)이 원문·오류·로그·메시지·출력·인용을 말할 때만
#  ② 표는 칸 단위로 보고, 영문 칸은 그 열 머리가 원문·오류·로그·메시지·출력·인용·명령일 때만
#  ③ 공백 없는 식별자·경로 한 덩어리는 통과
QUOTE_HINT = re.compile(r"원문|오류|에러|로그|메시지|출력|인용|명령|경고")


def _eng(s):
    return not HANGUL.search(s) and len(LATIN.findall(s)) >= 25 and re.search(r"\s", s.strip("|-*#> "))


def english_lines(text):
    for p in STRIP:
        text = p.sub(" ", text)
    out = []
    lines = text.splitlines()
    head = None   # 현재 표의 머리 칸 — 다음 줄이 구분행일 때만 머리로 본다
    sep = lambda l: l.strip().startswith("|") and all(re.fullmatch(r":?-{2,}:?", c.strip() or "--") for c in l.strip().strip("|").split("|"))
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if sep(line):
                continue
            if head is None and i + 1 < len(lines) and sep(lines[i + 1]):
                head = cells
                out.extend(c[:120] for c in cells if _eng(c))   # 머리 칸도 영어 문장이면 위반
                continue
            for j, c in enumerate(cells):
                if _eng(c) and not (head and j < len(head) and QUOTE_HINT.search(head[j])):
                    out.append(c[:120])
            continue
        head = None
        if not s or not _eng(s):
            continue
        if s.startswith(">"):
            prev = [l for l in lines[max(0, i - 2):i] if l.strip() and not l.strip().startswith(">")]
            if any(HANGUL.search(l) and QUOTE_HINT.search(l) for l in prev):
                continue
        out.append(s[:120])
    return out


def is_real_user(d):
    if d.get("type") != "user":
        return False
    c = (d.get("message") or {}).get("content")
    if isinstance(c, str):
        return True
    return isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "text" for x in c) \
        and not any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c)


def assistant_texts(rows):
    for d in rows:
        if d.get("type") == "assistant":
            for x in (d.get("message") or {}).get("content") or []:
                if isinstance(x, dict) and x.get("type") == "text":
                    yield x.get("text") or ""


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for l in f:
            try:
                rows.append(json.loads(l))
            except ValueError:
                pass
    return rows


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--audit":
        rows = load(sys.argv[2]); turn = 0; hit = 0
        for d in rows:
            if is_real_user(d):
                turn += 1
            elif d.get("type") == "assistant":
                for t in assistant_texts([d]):
                    for s in english_lines(t):
                        hit += 1; print(f"[턴 {turn}] {s}")
        print(f"영어 줄 {hit}개"); return
    if os.environ.get("JU_KOREAN_GUARD_DISABLED") == "1":
        return
    try:
        ev = json.load(sys.stdin)
    except ValueError:
        return
    if ev.get("stop_hook_active"):
        return
    path = ev.get("transcript_path")
    if not path or not os.path.exists(path):
        return
    rows = load(path)
    last = max((i for i, d in enumerate(rows) if is_real_user(d)), default=-1)
    found = [s for t in assistant_texts(rows[last + 1:]) for s in english_lines(t)]
    if found:
        print(json.dumps({
            "decision": "block",
            "reason": "[언어 고정 위반] 이번 턴에 영어 문장이 있었다 — " + " / ".join(found[:3])
                      + " … 같은 내용을 한국어로 다시 정리해 사용자에게 보고하고, 영어로 쓴 것을 한 줄로 밝힌다(rules/korean-only.md).",
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
