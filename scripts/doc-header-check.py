#!/usr/bin/env python3
"""doc-header-check.py — md 문서의 제목 바로 아래 머리말(무슨 문서·보면 알 수 있는 것·언제 보나·상태·갱신)을 검사한다.
원천 규칙: rules/doc-header.md.

  python3 ~/ju-harness-public/scripts/doc-header-check.py                     현재 폴더(저장소) 검사
  python3 ~/ju-harness-public/scripts/doc-header-check.py ~/my-project ~/x …    여러 저장소 — 누락 있으면 exit 1
  python3 ~/ju-harness-public/scripts/doc-header-check.py <경로> --json       기계 판독
  python3 ~/ju-harness-public/scripts/doc-header-check.py <경로> --summary    저장소별 건수만
  python3 ~/ju-harness-public/scripts/doc-header-check.py --with-projects     ju-harness-public + 형제 프로젝트(harness-drift.py 와 같은 찾기) — 주간 점검 7절

대상: git 저장소면 `git ls-files -z -co --exclude-standard`(추적 + gitignore 아닌 새 파일), 아니면 폴더 전체.
제외: frontmatter description 이 있는 문서 · 첫 줄이 `<!-- Source: …` 인 외부 원문 · CLAUDE.md·AGENTS.md · 상시 로드 규칙(ju-harness-public rules/ 중 cloud-setup.sh 가 링크하고 paths: 없는 것)
      · vendor/·.github/·node_modules/·_workspace/ · 저장소 루트 .doc-header-ignore(한 줄에 패턴 하나, # 뒤 사유).
"""
import fnmatch, json, os, re, subprocess, sys

LABELS = ("무슨 문서", "보면 알 수 있는 것", "언제 보나", "상태", "갱신")
STATES = ("현행", "기록", "보관")
SKIP_DIRS = {"_workspace", "_workspace_prev", "node_modules", ".git", ".next", "vendor", ".github", ".review"}
SKIP_NAMES = {"CLAUDE.md", "AGENTS.md", "GEMINI.md"}


def list_md(repo):
    try:
        # -z: 한글 파일 이름이 core.quotePath 로 "\353…" 처럼 따옴표·이스케이프되면 경로가 틀려 조용히 빠진다
        r = subprocess.run(["git", "-C", repo, "ls-files", "-z", "-co", "--exclude-standard", "--", "*.md"],
                           capture_output=True, timeout=30)
        if r.returncode == 0:
            return sorted(set(p for p in r.stdout.decode("utf-8", "replace").split("\0") if p))
    except Exception:
        pass
    out = []
    for d, ds, fs in os.walk(repo):
        ds[:] = [x for x in ds if x not in SKIP_DIRS]
        out += [os.path.relpath(os.path.join(d, f), repo) for f in fs if f.endswith(".md")]
    return sorted(out)


def ignore_patterns(repo):
    pats, always = [], []
    p = os.path.join(repo, ".doc-header-ignore")
    if os.path.isfile(p):
        for l in open(p, encoding="utf-8"):
            l = l.split("#", 1)[0].strip()
            if l:
                pats.append(l.rstrip("/") + ("/*" if l.endswith("/") else ""))
    # 상시 로드 규칙 — ju-harness-public 의 cloud-setup.sh 링크 목록 중 paths: 없는 것(상시 8KB 예산이 우선)
    cs = os.path.join(repo, "scripts", "cloud-setup.sh")
    if os.path.isfile(cs):
        m = re.search(r"for r in ([^;]+); do[^\n]*\.claude/rules", open(cs, encoding="utf-8").read())
        for n in (m.group(1).split() if m else []):
            rp = os.path.join(repo, "rules", n + ".md")
            if os.path.isfile(rp) and not re.match(r"^---\n(?:.*\n)*?paths:", open(rp, encoding="utf-8").read(800)):
                always.append(f"rules/{n}.md")
    return pats, always


def split_fm(text):
    m = re.match(r"^---\n(.*?)\n---[ \t]*\n?", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


def check_file(path):
    """문제 목록(빈 목록 = 통과)과 상태 값을 돌려준다."""
    text = open(path, encoding="utf-8", errors="replace").read()
    _, body = split_fm(text)
    lines = body.split("\n")
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or not lines[i].startswith("# "):
        return ["제목(# ) 이 맨 위에 없음"], None
    i += 1
    block = []
    while i < len(lines) and lines[i].startswith(">"):
        block.append(lines[i]); i += 1
    if not block:
        return ["머리말 없음(제목 바로 아래 > 블록)"], None
    b = "\n".join(block)
    miss = [k for k in LABELS if f"**{k}**" not in b]
    if len(miss) == len(LABELS):
        return ["머리말 없음(제목 아래 인용은 있으나 머리말 항목 없음)"], None
    probs = [f"항목 누락: {'·'.join(miss)}"] if miss else []
    st = re.search(r"\*\*상태\*\*\s*([^\s·|]+)", b)
    state = st.group(1) if st else None
    if st and state not in STATES:
        probs.append(f"상태 값 '{state}' — {'|'.join(STATES)} 중 하나")
    if "**갱신**" in b and not re.search(r"\*\*갱신\*\*\s*\d{4}-\d{2}-\d{2}", b):
        probs.append("갱신 날짜 형식(YYYY-MM-DD) 아님")
    if state == "보관" and "**지금 원천**" not in b:
        probs.append("보관인데 **지금 원천** 없음")
    return probs, state


def scan(repo):
    repo = os.path.abspath(os.path.expanduser(repo))
    pats, always = ignore_patterns(repo)
    res = {"repo": repo, "checked": 0, "ok": 0, "missing": [], "states": {}, "exempt": {}}
    def ex(kind):
        res["exempt"][kind] = res["exempt"].get(kind, 0) + 1
    for rel in list_md(repo):
        parts = rel.split("/")
        full = os.path.join(repo, rel)
        if not os.path.isfile(full):
            continue
        if any(p in SKIP_DIRS for p in parts[:-1]):
            ex("제외 폴더"); continue
        if parts[-1] in SKIP_NAMES:
            ex("지시 파일(CLAUDE.md·AGENTS.md)"); continue
        if rel in always:
            ex("상시 로드 규칙"); continue
        if any(fnmatch.fnmatch(rel, p) for p in pats):
            ex(".doc-header-ignore"); continue
        fm, head = split_fm(open(full, encoding="utf-8", errors="replace").read(4000))
        if re.search(r"^description:\s*\S", fm, re.M):
            ex("frontmatter description"); continue
        if re.match(r"\s*<!--\s*Source:", head):
            ex("외부 원문(<!-- Source: 표기)"); continue
        res["checked"] += 1
        probs, state = check_file(full)
        if state:
            res["states"][state] = res["states"].get(state, 0) + 1
        if probs:
            res["missing"].append({"path": rel, "problems": probs})
        else:
            res["ok"] += 1
    return res


def main(argv):
    as_json = "--json" in argv
    summary = "--summary" in argv
    repos = [a for a in argv if not a.startswith("--")] or ["."]
    if "--with-projects" in argv:
        # 형제 프로젝트 찾기는 harness-drift.py 의 projects() 를 그대로 쓴다(JU_PROJECTS > ju-harness-public 옆 폴더와 한 단계 아래·JU_PROJECT_ROOTS)
        import importlib.util
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("harness_drift", os.path.join(here, "harness-drift.py"))
        drift = importlib.util.module_from_spec(spec); spec.loader.exec_module(drift)
        ju = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(here)
        base = [a for a in argv if not a.startswith("--")] or [ju]
        repos = base + [d for d in drift.projects([]) if d not in base]
    results = [scan(r) for r in repos]
    total = sum(len(r["missing"]) for r in results)
    if as_json:
        print(json.dumps({"results": results, "missing_total": total}, ensure_ascii=False, indent=1))
        return 1 if total else 0
    for r in results:
        ex = " · ".join(f"{k} {v}" for k, v in sorted(r["exempt"].items())) or "없음"
        st = " · ".join(f"{k} {v}" for k, v in sorted(r["states"].items())) or "-"
        print(f"- {r['repo']}: 검사 {r['checked']} · 통과 {r['ok']} · 누락 {len(r['missing'])} (상태 {st} / 예외 {ex})")
        if not summary:
            for m in r["missing"]:
                print(f"    [누락] {m['path']} — {'; '.join(m['problems'])}")
    print(f"\n결과: 저장소 {len(results)}곳 · 머리말 누락 {total}건")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
