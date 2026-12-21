#!/usr/bin/env python3
"""harness-drift.py — 프로젝트 문서가 하네스 공통 규칙을 다시 복제하거나 어긋났는지 검사한다.
원칙(rules/harness-enforcement.md '규칙 수명' 4 정본 1곳): 하네스 운영 방식은 ju-harness-public이 원천, 프로젝트 CLAUDE.md 는 한 줄로 가리키기만.
프로젝트 고유 사항(도메인·DB·배포·과제 코드·위험도 경로)은 프로젝트가 원천이라 검사하지 않는다.

  python3 ~/ju-harness-public/scripts/harness-drift.py                    기본 프로젝트(아래) 검사, 문제 있으면 exit 1
  python3 ~/ju-harness-public/scripts/harness-drift.py ~/work/my-project …    지정한 프로젝트 폴더만
  python3 ~/ju-harness-public/scripts/harness-drift.py --list                    찾은 프로젝트 폴더만 한 줄씩(주간 점검·doc-header-check 용)
프로젝트 목록: 인자 > 환경 변수 JU_PROJECTS(콜론 구분) > 자동 탐색 — ju-harness-public 옆 폴더와 그 한 단계 아래(예: ~/work/<프로젝트>),
  환경 변수 JU_PROJECT_ROOTS(콜론 구분)의 바로 아래 폴더 중 CLAUDE.md 가 ju-harness-public을 언급하는 곳.

검사:
  ① 복제 — 하네스 규칙 원문의 문장(50자 이상)이 프로젝트 문서에 그대로 들어 있는가
  ② 긴 요약 — 하네스 규칙을 가리키는 줄이 900바이트를 넘는가(요약이 사본이 되어 가는 신호)
  ③ 끊긴 참조 — 문서가 가리키는 ~/ju-harness-public/<경로> 가 실제로 있는가
  ④ 옛 문장 — 사실이 바뀐 문장(STALE)이 남아 있는가
  ⑤ 사본 폴더 — 프로젝트에 하네스 사본(.claude/agents·skills·rules)을 두었는가
"""
import glob, os, re, sys

JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = ("CLAUDE.md", "AGENTS.md")
LONG = 900
# 사실이 바뀐 문장 → 지금의 사실. 하네스 동작을 바꿀 때 여기에 한 줄 추가한다
STALE = {
    "집행 훅은 미등록": "cloud-setup.sh 가 집행 훅도 등록한다",
    "집행 훅(agent-budget 등)을 사용자 settings.json 에 등록하지는 않는다": "cloud-setup.sh 가 집행 훅도 등록한다",
    "sed -i ''": "harness-fallback.sh 는 model-rollout.py 로 바뀌었다",
    "한 번에 하나의 팀만 가동한다": "주관 팀 1 + 협업 팀 병렬 레인, 순서가 필요한 부분만 체인(chief joint-review.md §5)",
    "L·XL+팀 2개↑": "합동 검토 차단은 가등급 L·XL 전체(단일 팀 포함)·jr 선언·jr require(joint-review.md §6)",
    "깊이 3 설정으로 팀장 Agent 도구는 해결됨": "Setup script 결과는 스냅숏이라 빠질 수 있다 — 배너 훅이 매 세션 cloud-spawn-depth.py 로 다시 건다",
}


def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def rule_sentences():
    out = set()
    for p in glob.glob(os.path.join(JU, "rules", "*.md")) + glob.glob(os.path.join(JU, "docs", "rules", "*.md")):
        body = open(p, encoding="utf-8").read()
        body = re.sub(r"^---\n.*?\n---\n", "", body, flags=re.S)
        for s in re.split(r"(?<=[.。!?])\s+|\n+|(?<=다)\.\s*", body):
            s = norm(s.strip("-*|# >"))
            if len(s) >= 50 and not s.startswith(("```", "|")):
                out.add((s, os.path.relpath(p, JU)))
    return out


SKIP_DIRS = {"Library", "Applications", "Desktop", "Documents", "Downloads", "Movies", "Music", "Pictures", "Public", "node_modules"}


def projects(argv):
    if argv:
        return [os.path.abspath(os.path.expanduser(a)) for a in argv]
    env = os.environ.get("JU_PROJECTS")
    if env:
        return [os.path.abspath(os.path.expanduser(x)) for x in env.split(":") if x]
    parent = os.path.dirname(os.path.realpath(JU))
    sib = [d for d in glob.glob(os.path.join(parent, "*")) if os.path.isdir(d)]
    cands = set(sib)
    # 옆 폴더 한 단계 아래(프로젝트를 묶음 폴더에 두는 경우) — 숨김·맥 시스템 폴더는 건너뛴다(권한 창 방지)
    # 범위 줄이기: 그 자체가 git 저장소인 옆 폴더는 내려가지 않고, 한 단계 아래는 git 저장소(.git)인 폴더만 후보로 본다
    for d in sib:
        if os.path.basename(d).startswith(".") or os.path.basename(d) in SKIP_DIRS or os.path.exists(os.path.join(d, ".git")):
            continue
        cands |= set(x for x in glob.glob(os.path.join(d, "*")) if os.path.isdir(x) and os.path.exists(os.path.join(x, ".git")))
    for r in (os.environ.get("JU_PROJECT_ROOTS") or "").split(":"):
        if r:
            cands |= set(glob.glob(os.path.join(os.path.expanduser(r), "*")))
    out = []
    for d in sorted(cands):
        c = os.path.join(d, "CLAUDE.md")
        if os.path.realpath(d) != os.path.realpath(JU) and os.path.isfile(c) and "ju-harness-public" in open(c, encoding="utf-8", errors="replace").read():
            out.append(d)
    return out


def check(proj, sents):
    issues = []
    for name in DOCS:
        p = os.path.join(proj, name)
        if not os.path.isfile(p):
            continue
        text = open(p, encoding="utf-8", errors="replace").read()
        flat = norm(text)
        for s, src in sents:                                               # ①
            if s in flat:
                issues.append(("복제", name, f"{src} 문장 그대로: {s[:60]}…"))
        for i, line in enumerate(text.split("\n"), 1):
            if "ju-harness-public" in line and "rules/" in line and len(line.encode()) > LONG:  # ② (경로를 끊어 쓴 `ju-harness-public \`rules/…\`` 도)
                issues.append(("긴 요약", f"{name}:{i}", f"{len(line.encode())}바이트 — 원천을 가리키는 한 줄로"))
            for ref in re.findall(r"~/ju-harness-public/([^\s`'\")\]]+)", line):   # ③ 한글 파일 이름도
                m = re.match(r"(.+?\.(?:md|sh|py|json|js|txt))", ref)          # 확장자 뒤에 붙은 조사('…md의')는 떼어 낸다
                ref = (m.group(1) if m else ref).rstrip(".,)·")
                if ref and not os.path.exists(os.path.join(JU, ref)):
                    issues.append(("끊긴 참조", f"{name}:{i}", f"~/ju-harness-public/{ref} 없음"))
            for old, now in STALE.items():                                  # ④
                if old in line:
                    issues.append(("옛 문장", f"{name}:{i}", f"'{old}' — {now}"))
    for sub in ("agents", "skills", "rules"):                               # ⑤
        d = os.path.join(proj, ".claude", sub)
        if os.path.isdir(d) and os.listdir(d):
            issues.append(("사본 폴더", f".claude/{sub}", "하네스 사본을 두지 않는다 — 프로젝트 고유가 아니면 ju-harness-public으로 옮긴다"))
    return issues


def main(argv):
    if "--list" in argv:
        print("\n".join(projects([a for a in argv if a != "--list"]))); return 0
    sents = rule_sentences()
    ps = projects(argv)
    if not ps:
        print("검사할 프로젝트 없음 — 인자나 JU_PROJECTS 로 지정"); return 0
    total = 0
    for proj in ps:
        iss = check(proj, sents)
        total += len(iss)
        print(f"- {proj}: " + ("이상 없음" if not iss else f"{len(iss)}건"))
        for kind, where, msg in iss:
            print(f"    [{kind}] {where} — {msg}")
    print(f"\n결과: 프로젝트 {len(ps)}곳 · 문제 {total}건")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
