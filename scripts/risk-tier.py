#!/usr/bin/env python3
"""risk-tier.py — 변경 파일 경로로 검증 위험도 T0·T1·T2(+T2 중 critical)를 판정한다 (rules/verification-tiers.md).

  python3 ~/ju-harness-public/scripts/risk-tier.py [--repo R] [--range A..B | --staged | FILE ...] [--json] [--direct]
  --direct: 팀 스킬을 직접 호출한 세션 — 마지막 줄 임무 명령에 direct 를 붙인다(팀장 소환 요구 면제).
  기본: --repo . , 범위 없으면 마지막 커밋(HEAD~1..HEAD)과 작업 트리 변경을 합친다.

판정: 파일마다 가장 높은 규칙을 고르고, 변경 전체의 등급 = 파일 중 최고 등급(한 파일이라도 T2 면 T2).
  T2c  인증·권한·결제/정산·급여·개인정보·되돌릴 수 없는 마이그레이션 → 등급 XL, gate=detail (Codex + 정밀 검증, 회차 상한 2)
  T2   재고·생산·원가·비파괴 스키마·API 계약·핵심 액션        → 등급 L, gate=none (Codex + 수정 diff 재검증, 상한 2)
  T1   일반 기능 코드(화면·조회·표시 로직·컴포넌트)            → 등급 M (Codex 1회, H·M 있을 때만 수정 diff 재검증, 상한 2)
  T0   문구·스타일·레이아웃·문서·이미지·테스트만               → 등급 M/S (건별 Codex 없음, 배포 전 묶음 1회)
`**/name*` 규칙은 파일 이름에 맞추고, T2c 규칙만 폴더 이름에도 맞춘다(auth/·payroll/ 아래 파일도 T2c — 올리는 쪽).
규칙은 <repo>/.harness/risk-tiers.json 이 있으면 그것을 앞에 붙여 쓴다(프로젝트 전용 경로 우선). 형식:
  {"T2c": ["glob", ...], "T2": [...], "T1": [...], "T0": [...], "replace": ["T2"]}   (fnmatch glob, 경로는 저장소 기준)
  "replace" 에 적은 등급은 기본 규칙에 덧붙이지 않고 프로젝트 목록으로 대체한다 — 기본 규칙이 넓게 잡는
  `**/actions.ts` 같은 패턴을 프로젝트가 경로 단위로 좁힐 때 쓴다. 대체 목록은 프로젝트 저장소에서 커밋·리뷰로 관리한다.
등급은 올리기만 한다 — 판정보다 낮게 운영하려면 사용자 결정이 필요하다(보고에 사유). replace 로 좁힌 경로 목록 자체가 사용자 결정 기록이다.
"""
import fnmatch
import json
import os
import subprocess
import sys

ORDER = {"T0": 0, "T1": 1, "T2": 2, "T2c": 3}
GRADE = {"T0": "M(또는 S)", "T1": "M", "T2": "L · gate=none", "T2c": "XL · gate=detail"}
DEFAULT = {
    "T2c": ["**/auth*", "**/jwt*", "**/rbac*", "**/session*", "**/impersonat*", "**/permission*", "**/policy*", "**/rls*",
            "**/proxy.ts", "**/middleware.ts", "**/payment*", "**/settlement*", "**/payroll*", "**/salary*",
            "**/*급여*", "**/*정산*", "**/secrets*", "**/.env*", "**/migrations/**/*drop*", "**/privacy*", "**/pii*"],
    "T2": ["**/migrations/**", "**/schema.prisma", "**/*.sql", "**/inventory*", "**/production*", "**/costing*",
           "**/cost*", "**/api/**", "**/actions.ts", "**/lock*", "**/attendance*/**/actions*",
           "**/worktime*", "**/timesheet*"],
    "T0": ["**/*.md", "docs/**", "**/*.css", "**/*.scss", "**/*.svg", "**/*.png", "**/*.jpg", "**/*.webp", "**/locales/**",
           "**/i18n/**", "**/*.test.*", "**/*.spec.*", "**/tests/**", "**/__tests__/**", "**/e2e/**", "**/*.stories.*", "public/**", ".github/**/*.md"],
    "T1": ["**/*"],
}


def rules_for(repo):
    p = os.path.join(repo, ".harness", "risk-tiers.json")
    r = {k: list(v) for k, v in DEFAULT.items()}
    if os.path.exists(p):
        try:
            proj = json.load(open(p, encoding="utf-8"))
            replace = set(proj.get("replace", []))
            for k in ORDER:
                r[k] = list(proj.get(k, [])) + ([] if k in replace else r[k])
        except Exception as e:
            sys.stderr.write(f"[risk-tier] {p} 읽기 실패 — 기본 규칙 사용: {e}\n")
    return r


def match(path, pat, dirs=False):
    """`**/name*`(뒤에 / 없음)는 파일 이름에만 맞춘다 — `**/cost*` 가 `admin/costs/page.tsx` 화면까지 잡지 않게.
    dirs=True(T2c 규칙)면 폴더 이름에도 맞춘다 — `src/auth/login.ts`·`api/auth/login/route.ts` 가 T1 로 새지 않게.
    / 가 들어간 패턴은 경로 전체에 맞춘다(fnmatch 의 * 는 / 도 넘는다)."""
    if pat.startswith("**/") and "/" not in pat[3:]:
        parts = path.split("/")
        names = parts if dirs else parts[-1:]
        return any(fnmatch.fnmatch(n, pat[3:]) for n in names)
    return fnmatch.fnmatch(path, pat) or (pat.startswith("**/") and fnmatch.fnmatch(path, pat[3:]))


DOC_EXT = (".md", ".mdx", ".txt", ".css", ".scss", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico")
import re as _re
DESTRUCTIVE = _re.compile(r"\b(DROP\s+(TABLE|COLUMN|SCHEMA|TYPE)|TRUNCATE|ALTER\s+TABLE\b[^;]*\bDROP\b|DELETE\s+FROM)\b", _re.I)


def tier_of(path, rules, repo="."):
    if path.lower().endswith(DOC_EXT):          # 동작을 바꾸지 않는 파일은 경로와 무관하게 T0 (docs/auth.md 등)
        return "T0", "문서·스타일·이미지 확장자"
    if "migrations/" in path and path.endswith(".sql"):   # 파괴적 마이그레이션은 내용으로 판정
        try:
            if DESTRUCTIVE.search(open(os.path.join(repo, path), encoding="utf-8", errors="ignore").read()):
                return "T2c", "마이그레이션 내용: DROP/TRUNCATE/DELETE"
        except OSError:
            pass
    # 위험이 높은 규칙부터 본다. T0 는 '이것만 바뀌었으면 낮다' — 코드 파일이 T0 패턴(테스트)에 걸려도 T2/T2c 규칙이 먼저 이긴다
    for t in ("T2c", "T2", "T0", "T1"):
        for pat in rules[t]:
            if match(path, pat, dirs=(t == "T2c")):
                return t, pat
    return "T1", "**/*"


# 의존성 파일은 버전 문자열만 바뀌어도 T0 으로 내리지 않는다(기본 T1)
DEP_FILES = {"package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb", "requirements.txt", "poetry.lock", "Pipfile.lock", "pyproject.toml", "uv.lock", "go.mod", "go.sum", "Cargo.toml", "Cargo.lock", "Gemfile.lock", "composer.lock"}
# 문구·주석만 바뀐 T1 코드 파일 → T0 제안.
#  바뀐 줄(+/-)에서 문자열 리터럴 내용·주석·JSX 텍스트(>…<)를 지운 뒤 지운 줄 묶음과 더한 줄 묶음이 같으면 '문구만'.
#  T2·T2c 는 낮추지 않는다(민감 경로는 문구만 바뀌어도 그 티어 절차) · 범위(--range)·스테이징이 있을 때만 본다.
_STR = _re.compile(r"""(["'`])(?:\\.|(?!\1)[^\\\n])*\1""")
_CMT = _re.compile(r"//.*$|/\*.*?\*/")
_JSX = _re.compile(r">[^<>{}]*<")


def _norm(line):
    line = _STR.sub('""', line)
    line = _CMT.sub("", line)
    line = _JSX.sub("><", line)
    return " ".join(line.split())


def text_only(repo, path, rng, staged):
    args = ["git", "-c", "core.quotePath=false", "-C", repo, "diff", "-U0"] + (["--cached"] if staged else [rng] if rng else ["HEAD"]) + ["--", path]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        return False
    minus, plus = [], []
    for ln in r.stdout.splitlines():
        if ln.startswith(("+++", "---")):
            continue
        if ln.startswith("-"):
            minus.append(_norm(ln[1:]))
        elif ln.startswith("+"):
            plus.append(_norm(ln[1:]))
    if not minus and not plus:
        return False
    return sorted(x for x in minus if x) == sorted(x for x in plus if x)


def changed_files(repo, rng, staged):
    def git(*a):
        r = subprocess.run(["git", "-c", "core.quotePath=false", "-C", repo, *a], capture_output=True, text=True)
        return [x for x in r.stdout.splitlines() if x.strip()] if r.returncode == 0 else []
    if staged:
        return git("diff", "--cached", "--name-only")
    if rng:
        return git("diff", "--name-only", rng)
    return sorted(set(git("diff", "--name-only", "HEAD~1..HEAD") + git("diff", "--name-only") + git("diff", "--cached", "--name-only")))


def main(argv):
    repo, rng, staged, as_json, direct, files = ".", None, False, False, False, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--repo":
            repo = argv[i + 1]; i += 2; continue
        if a == "--range":
            rng = argv[i + 1]; i += 2; continue
        if a == "--staged":
            staged = True
        elif a == "--json":
            as_json = True
        elif a == "--direct":                    # 팀 스킬 직접 호출(/webdev-pipeline 등) — 임무에 direct(팀장 소환 요구 면제)
            direct = True
        elif a in ("-h", "--help"):
            sys.stdout.write(__doc__); return 0
        else:
            files.append(a)
        i += 1
    files = files or changed_files(repo, rng, staged)
    rules = rules_for(repo)
    rows = [(f, *tier_of(f, rules, repo)) for f in files]
    rows = [(f, "T0", "문구·주석만 바뀜(diff 판정 — T0 제안)") if t == "T1" and os.path.basename(f) not in DEP_FILES and not f.lower().endswith(DOC_EXT) and (rng or staged) and text_only(repo, f, rng, staged) else (f, t, p) for f, t, p in rows]
    top = max((r[1] for r in rows), key=lambda t: ORDER[t], default="T0")
    gate = {"T2c": "XL", "T2": "L", "T1": "M", "T0": "M"}[top] + {"T2c": " <팀> gate=detail", "T2": " <팀> gate=none"}.get(top, " <팀>")
    mission = f"bash ~/ju-harness-public/scripts/mission.sh open <D> {gate}" + (" direct" if direct else "")
    if as_json:
        print(json.dumps({"tier": top, "grade": GRADE[top], "mission": mission, "files": [{"path": f, "tier": t, "rule": p} for f, t, p in rows]}, ensure_ascii=False))
        return 0
    print(f"위험도: {top} → 등급 {GRADE[top]}  (변경 파일 {len(rows)}개 · rules/verification-tiers.md)")
    for f, t, p in sorted(rows, key=lambda r: -ORDER[r[1]])[:40]:
        print(f"  {t:3} {f}   ← {p}")
    if len(rows) > 40:
        print(f"  … 외 {len(rows) - 40}개")
    print(f"임무 기록: {mission}")   # 항상 마지막 줄 — 팀 SKILL 이 '출력 마지막 줄'로 가리킨다
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
