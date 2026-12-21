#!/usr/bin/env python3
"""harness-skill-listing.py — 스킬 목록 예산 관리
Claude Code 는 스킬 이름+설명 목록을 컨텍스트의 1% 예산에 넣고, 넘치면 덜 쓰인 스킬부터 설명을 잘라낸다(공식 문서 'Skill descriptions are cut short').
하위 스킬(팀이 이름으로 부르는 절차 스킬)은 설명이 필요 없으므로 ~/.claude/settings.json 의 skillOverrides 에 "name-only" 로 둔다.
→ 이름은 목록에 남아 팀이 그대로 호출할 수 있고, 설명 비용만 빠져 chief·팀 오케스트레이터 설명이 잘리지 않는다.
  python3 ~/ju-harness-public/scripts/harness-skill-listing.py            적용(settings.json 백업 후 skillOverrides 갱신)
  python3 ~/ju-harness-public/scripts/harness-skill-listing.py --check    현재 상태만
  python3 ~/ju-harness-public/scripts/harness-skill-listing.py --undo     우리가 넣은 name-only 항목 제거
"""
import datetime, glob, json, os, shutil, sys
JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.expanduser("~/.claude/settings.json")
KEEP = {"chief", "research-team", "webdev-pipeline", "audit-team", "datapipe-team", "campaign-team", "strategy-team",
        "design-team", "youtube-team", "cost-team", "ops-team", "relay", "harness-diet", "lib-team"}
PREFIX = ("research-", "webdev-", "audit-", "datapipe-", "campaign-", "strategy-", "design-", "youtube-", "cost-", "ops-", "lib-")

def subs():
    out = []
    for p in sorted(glob.glob(os.path.join(JU, "skills", "*", "SKILL.md"))):
        n = os.path.basename(os.path.dirname(p))
        if n not in KEEP and n.startswith(PREFIX):
            out.append(n)
    return out

def main():
    mode = "--check" if "--check" in sys.argv else ("--undo" if "--undo" in sys.argv else "apply")
    d = json.load(open(S, encoding="utf-8")) if os.path.exists(S) else {}
    ov = d.get("skillOverrides") or {}
    names = subs()
    cur = sum(1 for n in names if ov.get(n) == "name-only")
    print(f"하위 스킬 {len(names)}개 · name-only 적용 {cur}개 · 오케스트레이터 {len(KEEP)}개는 설명 유지")
    if mode == "--check":
        miss = [n for n in names if ov.get(n) != "name-only"]
        print("미적용:", ", ".join(miss[:10]) + (" …" if len(miss) > 10 else "") if miss else "없음"); return 0 if not miss else 1
    if os.path.exists(S):
        shutil.copy2(S, S + ".bak-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    if mode == "--undo":
        for n in names:
            if ov.get(n) == "name-only": ov.pop(n)
    else:
        for n in names:
            if n not in ov:            # 사용자가 따로 정한 값(off 등)은 건드리지 않는다
                ov[n] = "name-only"
    d["skillOverrides"] = ov
    json.dump(d, open(S, "w", encoding="utf-8"), ensure_ascii=False, indent=2); open(S, "a").write("\n")
    print(f"{'제거' if mode == '--undo' else '적용'} 완료 → {S} (백업 .bak-*). 새 세션부터 반영. 확인: /context 의 Skills 행, /doctor")
    return 0

if __name__ == "__main__":
    sys.exit(main())
