#!/bin/bash
# 실장 + 오케스트레이터 팀을 claude.ai(일반 채팅) 업로드용 스킬 패키지(.skill = zip)로 묶는다.
# 각 패키지 = 오케스트레이터 SKILL.md + references/ + references/roles/<하위 스킬>.md(+하위 references) + references/agents/<에이전트>.md
# 채팅에는 서브에이전트가 없으므로 오케스트레이터의 "실행 환경 판별" 절에 따라 한 모델이 역할을 순서대로 수행한다.
#   bash scripts/harness-dist.sh [출력 디렉토리]   (기본: ~/Downloads/claude-harness-skills)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HOME/Downloads/claude-harness-skills}"
python3 - "$ROOT" "$OUT" <<'PY'
import sys, shutil, zipfile, tempfile
from pathlib import Path
root, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
ORCH = {"chief":"chief","research":"research-team","webdev":"webdev-pipeline","audit":"audit-team",
        "datapipe":"datapipe-team","campaign":"campaign-team","strategy":"strategy-team","design":"design-team","youtube":"youtube-team",
        "cost":"cost-team","ops":"ops-team","lib":"lib-team"}
skills, agents = root/"skills", root/"agents"
for prefix, orch in ORCH.items():
    with tempfile.TemporaryDirectory() as td:
        pkg = Path(td)/orch
        shutil.copytree(skills/orch, pkg)                      # SKILL.md + references/
        roles = pkg/"references/roles"; roles.mkdir(parents=True, exist_ok=True)
        members = sorted(d for d in skills.glob(f"{prefix}-*") if d.name != orch and (d/"SKILL.md").exists())
        for m in members:
            shutil.copy(m/"SKILL.md", roles/f"{m.name}.md")
            if (m/"references").is_dir():
                shutil.copytree(m/"references", roles/m.name, dirs_exist_ok=True)
        ag = pkg/"references/agents"; ag.mkdir(exist_ok=True)
        for a in sorted(agents.glob(f"{prefix}-*.md")):
            shutil.copy(a, ag/a.name)
        # 채팅용 목차: 단독 모드에서 역할 문서를 찾는 안내
        (pkg/"references/INDEX.md").write_text(
            f"# {orch} 패키지 목차 (단독 모드용)\n\n"
            "- `references/roles/<스킬명>.md` — 각 역할의 절차(원본 .claude/skills/<스킬명>/SKILL.md). 하위 참조 파일은 `references/roles/<스킬명>/`.\n"
            "- `references/agents/<에이전트명>.md` — 각 역할의 페르소나·원칙·입출력 프로토콜.\n"
            "- 프로젝트 전용 팀 규칙은 하네스가 아니라 각 프로젝트 저장소의 `.harness/team-refs/<팀>.md` 에 둔다.\n\n"
            "## 역할 목록\n" + "".join(f"- {m.name}\n" for m in members) +
            "\n## 에이전트 목록\n" + "".join(f"- {a.stem}\n" for a in sorted(agents.glob(f'{prefix}-*.md'))),
            encoding="utf-8")
        # claude.ai 업로드 규칙: zip 안의 SKILL.md(대소문자 무관)는 정확히 1개. 하위 참고 스킬(harness-100 skill.md 등)은 skill-guide.md 로 개명하고 본문 경로도 맞춘다
        import re as _re
        for f in list(pkg.rglob("*")):
            if f.is_file() and f.name.lower() == "skill.md" and f.parent != pkg:
                f.rename(f.with_name("skill-guide.md"))
        for f in pkg.rglob("*.md"):
            t = f.read_text(encoding="utf-8", errors="ignore")
            t2 = _re.sub(r"(?<![A-Z])skill\.md", "skill-guide.md", t)
            if t2 != t:
                f.write_text(t2, encoding="utf-8")
        cnt = sum(1 for f in pkg.rglob("*") if f.is_file() and f.name.lower() == "skill.md")
        assert cnt == 1, f"{orch}: SKILL.md {cnt}개 — claude.ai 는 1개만 받는다"
        dst = out/f"{orch}.skill"
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(pkg.rglob("*")):
                if f.is_file() and not f.name.startswith("."):
                    z.write(f, f.relative_to(pkg.parent))
        n = sum(1 for f in pkg.rglob("*") if f.is_file())
        print(f"{dst.name:24} 파일 {n:3}개  {dst.stat().st_size//1024:4}KB")
print(f"출력: {out}")
PY
