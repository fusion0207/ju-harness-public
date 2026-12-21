#!/usr/bin/env python3
"""harness-org.py — 조직표(docs/ORG.md)를 agents/·skills/ 프런트매터에서 생성한다.
CLAUDE.md 는 포인터 전용이므로 조직표는 손으로 쓰지 않고 이 스크립트로 만든다.
  python3 ~/ju-harness-public/scripts/harness-org.py            → docs/ORG.md 갱신
  python3 ~/ju-harness-public/scripts/harness-org.py --check    → 저장된 ORG.md 와 비교만(다르면 exit 1)
"""
import glob
import os
import re
import sys

JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ["chief", "research-team", "webdev-pipeline", "audit-team", "datapipe-team", "campaign-team",
         "strategy-team", "design-team", "youtube-team", "cost-team", "ops-team", "lib-team"]


def fm(path):
    s = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---", s, re.S)
    d = {}
    if m:
        for line in m.group(1).split("\n"):
            mm = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if mm:
                d[mm.group(1)] = mm.group(2).strip().strip('"')
    d["_lines"] = s.count("\n") + 1
    d["_bytes"] = len(s.encode())
    return d


def first_sentence(desc, n=70):
    d = re.split(r"[.。]\s|\s—\s", desc, maxsplit=1)[0]
    return (d[:n] + "…") if len(d) > n else d


DATE_RE = re.compile(r"\*\*갱신\*\* \d{4}-\d{2}-\d{2}")


def build(date="0000-00-00"):
    out = ["# ju-harness-public 조직표 (자동 생성 — `python3 scripts/harness-org.py`, 손으로 고치지 않는다)",
           "> **무슨 문서** agents/·skills/ 머리말(frontmatter)에서 생성한 조직표. 스킬과 역할 파일 전체 목록이다.",
           "> **보면 알 수 있는 것** 어떤 실장·팀·하위 스킬이 있고 역할 파일마다 model·effort·tools 가 무엇인지, 전체 합계와 model 분포.",
           f"> **언제 보나** 소환할 subagent_type 이나 자리별 모델을 확인할 때 · **상태** 현행 · **갱신** {date}", ""]
    skills = {os.path.basename(os.path.dirname(p)): p for p in glob.glob(os.path.join(JU, "skills", "*", "SKILL.md"))}
    out += ["## 스킬 (실장 + 오케스트레이터 팀)", "", "| 조직 | 스킬 | 한 줄 | SKILL.md | references |", "|---|---|---|---|---|"]
    names = [n for n in ORDER if n in skills] + sorted(n for n in skills if n not in ORDER)
    for n in names:
        d = fm(skills[n])
        kind = "실장" if n == "chief" else ("팀" if n in ORDER else ("하위 스킬" if any(n.startswith(t.split("-")[0] + "-") for t in ORDER if t != "chief") else "도구"))
        refs = len(glob.glob(os.path.join(JU, "skills", n, "references", "**", "*.md"), recursive=True))
        out.append(f"| {kind} | `{n}` | {first_sentence(d.get('description', ''))} | {d['_lines']}행 / {d['_bytes'] // 1024}KB | {refs} |")
    out += ["", "## 역할 파일 (agents/ — `~/.claude/agents/` 에 링크, 소환 가능한 subagent_type)", "",
            "| 역할 파일 | model | effort | tools | 팀 |", "|---|---|---|---|---|"]
    for p in sorted(glob.glob(os.path.join(JU, "agents", "*.md"))):
        d = fm(p); n = os.path.basename(p)[:-3]
        team = n.split("-")[0]
        out.append(f"| `{n}` | {d.get('model', '-')} | {d.get('effort', '-')} | {d.get('tools', '-')[:40]} | {team} |")
    ag = glob.glob(os.path.join(JU, "agents", "*.md"))
    models = {}
    for p in ag:
        models[fm(p).get("model", "-")] = models.get(fm(p).get("model", "-"), 0) + 1
    out += ["", f"합계: 스킬 {len(skills)} · 역할 파일 {len(ag)} · model 분포 " + ", ".join(f"{k} {v}" for k, v in sorted(models.items())), "",
            "규범: 모델 라우팅 `skills/chief/SKILL.md` §5 · 소환 규격 `skills/chief/references/execution-modes.md` · 집행 계약 `rules/harness-enforcement.md` · 변경 이력 `docs/CHANGELOG.md`", ""]
    return "\n".join(out)


def main():
    # 머리말 갱신 날짜(rules/doc-header.md): 내용이 같으면 기존 날짜 유지, 바뀌면 오늘(KST). --check 는 날짜를 빼고 비교한다
    p = os.path.join(JU, "docs", "ORG.md")
    cur = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    same = DATE_RE.sub("", cur) == DATE_RE.sub("", build())
    old = DATE_RE.search(cur)
    if same and old:
        date = old.group(0).split()[-1]
    else:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        date = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y-%m-%d")
    text = build(date)
    if "--check" in sys.argv:
        if same:
            print("[org] docs/ORG.md 최신"); return 0
        print("[org] docs/ORG.md 가 agents/·skills/ 와 다르다 — `python3 scripts/harness-org.py` 로 재생성"); return 1
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    print(f"[org] docs/ORG.md 생성 ({len(text.encode())}B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
