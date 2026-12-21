#!/usr/bin/env python3
"""harness-budget.py — 하네스 컨텍스트 예산 측정
harness-diet 감사는 CLAUDE.md + rules/ 만 재는데, 이 저장소의 rules/ 는 ~/.claude/rules 에 링크돼 있지 않아 상시 로드가 아니고,
진짜 상시 비용인 스킬·에이전트 description 은 재지 않는다. 이 스크립트가 그 범위를 바로 잡는다.

  python3 ~/ju-harness-public/scripts/harness-budget.py            표 출력, 예산 초과면 exit 1
  python3 ~/ju-harness-public/scripts/harness-budget.py --json     기계 판독

측정 범위 (토큰은 바이트/4 추정 — 한국어·마크다운 혼합의 거친 근사)
  상시(세션마다): 스킬 description 합계 · 역할 파일 description 합계 · ~/.claude/CLAUDE.md · <JU>/CLAUDE.md · ~/.claude/rules 에 링크된 규칙
  임무(임무마다): chief SKILL.md 본문 · 가장 큰 팀 SKILL.md 본문 · 참조되는 rules 평균
예산(JU_BUDGET_* 로 조정): description 1개 ≤400자(경고)/≤600자(실패) · chief 본문 ≤20KB · 팀 본문 ≤24KB(경고)/≤30KB(실패) · CLAUDE.md ≤80행·≤8KB · 상시 합계 ≤64KB(68 스킬·60 역할 파일 기준)
"""
import glob
import json
import os
import re
import sys

JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
ORCH = ["chief", "research-team", "webdev-pipeline", "audit-team", "datapipe-team", "campaign-team", "strategy-team", "design-team", "youtube-team", "cost-team", "ops-team", "lib-team"]
B = {
    "desc_warn": int(os.environ.get("JU_BUDGET_DESC_WARN", "400")),
    "desc_fail": int(os.environ.get("JU_BUDGET_DESC_FAIL", "600")),
    "chief_body": int(os.environ.get("JU_BUDGET_CHIEF", "20480")),
    "team_warn": int(os.environ.get("JU_BUDGET_TEAM_WARN", "24576")),
    "team_fail": int(os.environ.get("JU_BUDGET_TEAM_FAIL", "30720")),
    "claude_lines": int(os.environ.get("JU_BUDGET_CLAUDE_LINES", "80")),
    "claude_bytes": int(os.environ.get("JU_BUDGET_CLAUDE_BYTES", "8192")),
    "always_total": int(os.environ.get("JU_BUDGET_ALWAYS", "65536")),
}


def split_fm(path):
    s = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n?", s, re.S)
    fm = m.group(1) if m else ""
    body = s[m.end():] if m else s
    d = re.search(r"^description:\s*\"?(.*?)\"?\s*$", fm, re.M)
    return (d.group(1) if d else ""), body, s


def main():
    rows, issues, warns = [], [], []
    always = 0
    # 스킬 description (링크된 것만 상시: harness-link-user.sh 접두사 + chief)
    linked = set(os.path.basename(p) for p in glob.glob(os.path.join(HOME, ".claude", "skills", "*")))
    sk = {}
    for p in sorted(glob.glob(os.path.join(JU, "skills", "*", "SKILL.md"))):
        n = os.path.basename(os.path.dirname(p)); desc, body, _ = split_fm(p)
        sk[n] = (len(desc), len(desc.encode()), len(body.encode()))
        if linked and n not in linked and n != "chief":
            continue
        always += len(desc.encode())
        if len(desc) > B["desc_fail"]:
            issues.append(f"{n} description {len(desc)}자 > {B['desc_fail']}")
        elif len(desc) > B["desc_warn"]:
            warns.append(f"{n} description {len(desc)}자 > {B['desc_warn']}")
    inc = [k for k in sk if not linked or k in linked or k == "chief"]
    orch = [k for k in inc if k in ORCH]; subs = [k for k in inc if k not in ORCH]
    rows.append(("상시", "오케스트레이터 description(실장+팀 11)", sum(sk[k][1] for k in orch), f"{len(orch)}개"))
    try:
        _ov = (json.load(open(os.path.join(HOME, ".claude", "settings.json"), encoding="utf-8")).get("skillOverrides") or {})
    except Exception:
        _ov = {}
    named = [k for k in subs if _ov.get(k) in ("name-only", "off", "user-invocable-only")]
    live = [k for k in subs if k not in named]
    always -= sum(sk[k][1] for k in named)   # name-only 는 설명이 목록에 안 실린다
    rows.append(("상시", "하위 스킬 description", sum(sk[k][1] for k in live), f"{len(live)}개 노출 · {len(named)}개 name-only(설명 비용 0, harness-skill-listing.py)"))
    # 역할 파일 description
    ad = 0
    for p in glob.glob(os.path.join(JU, "agents", "*.md")):
        desc, _, _ = split_fm(p); ad += len(desc.encode())
    always += ad; rows.append(("상시", "역할 파일 description 합계", ad, f"{len(glob.glob(os.path.join(JU, 'agents', '*.md')))}개"))
    # CLAUDE.md 둘
    for label, p in (("~/.claude/CLAUDE.md", os.path.join(HOME, ".claude", "CLAUDE.md")), ("<JU>/CLAUDE.md", os.path.join(JU, "CLAUDE.md"))):
        if os.path.exists(p):
            s = open(p, encoding="utf-8").read(); n = len(s.encode()); ln = s.count("\n") + 1
            rows.append(("상시", label, n, f"{ln}행"))
            if label.startswith("<JU>"):
                always += n
                if ln > B["claude_lines"] or n > B["claude_bytes"]:
                    issues.append(f"CLAUDE.md {ln}행/{n}B > {B['claude_lines']}행/{B['claude_bytes']}B — 포인터 전용(조직표는 docs/ORG.md)")
            else:
                always += n
    # 링크된 rules
    lr = [p for p in glob.glob(os.path.join(HOME, ".claude", "rules", "*.md")) if os.path.exists(p)]
    def _cond(p):  # 머리말에 paths: 가 있으면 경로 조건부 로드(상시 아님)
        try:
            h = open(p, encoding="utf-8").read(600)
            return h.startswith("---") and re.search(r"^paths:", h.split("\n---", 1)[0], re.M) is not None
        except Exception:
            return False
    la = [p for p in lr if not _cond(p)]; lc = [p for p in lr if _cond(p)]
    lrb = sum(os.path.getsize(p) for p in la)
    always += lrb; rows.append(("상시", "~/.claude/rules 링크 규칙(상시)", lrb, f"{len(la)}개 · 경로 조건부 {len(lc)}개 {sum(os.path.getsize(p) for p in lc):,}B 제외"))
    rows.append(("상시", "합계", always, f"≈{always // 4} 토큰"))
    if always > B["always_total"]:
        warns.append(f"상시 합계 {always}B > {B['always_total']}B")
    # 임무
    wb = sk.get("chief", (0, 0, 0))[2]; rows.append(("임무", "chief 본문", wb, ""))
    if wb > B["chief_body"]:
        warns.append(f"chief 본문 {wb}B > {B['chief_body']}B")
    teams = {k: v[2] for k, v in sk.items() if k in ORCH and k != "chief"}
    if teams:
        big = max(teams, key=teams.get)
        rows.append(("임무", f"팀 본문 최대({big})", teams[big], f"평균 {sum(teams.values()) // len(teams)}B"))
        for k, v in teams.items():
            if v > B["team_fail"]:
                issues.append(f"{k} 본문 {v}B > {B['team_fail']}B")
            elif v > B["team_warn"]:
                warns.append(f"{k} 본문 {v}B > {B['team_warn']}B")
    rb = [os.path.getsize(p) for p in glob.glob(os.path.join(JU, "rules", "*.md"))]
    rows.append(("임무", "rules/ 참조 평균(온디맨드)", (sum(rb) // len(rb)) if rb else 0, f"{len(rb)}개"))
    per_mission = wb + (max(teams.values()) if teams else 0) + ((sum(rb) // len(rb)) if rb else 0) * 2
    rows.append(("임무", "합계(chief + 최대 팀 + rules 2개)", per_mission, f"≈{per_mission // 4} 토큰"))

    if "--json" in sys.argv:
        print(json.dumps({"rows": rows, "issues": issues, "warns": warns, "budget": B}, ensure_ascii=False, indent=1)); return 1 if issues else 0
    print("# 하네스 컨텍스트 예산 (바이트, 토큰≈/4)\n\n| 구분 | 항목 | 바이트 | 비고 |\n|---|---|---|---|")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]:,} | {r[3]} |")
    for w in warns:
        print(f"  [!!] {w}")
    for i in issues:
        print(f"  [XX] {i}")
    print(f"\n판정: {'FAIL' if issues else ('WARN' if warns else 'PASS')}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
