#!/usr/bin/env python3
"""session-brief.py — 새 세션 시작 점검.

SessionStart(startup|clear) 훅이 부른다(hooks/session-brief.sh). 출력은 그대로 실장의 문맥에 들어간다.
  ① 하네스 연결(스킬·역할·훅) ② Codex CLI·로그인(없으면 환경 변수 CODEX_AUTH_JSON_B64 로 복원 시도 — codex-setup.sh)
  ③ 작업 저장소(브랜치·main 대비) ④ 최근 인수인계의 '이어서 할 일' ⑤ 열린 PR · ⑤-2 다른 진행 중 브랜치 · ⑤-3 진행 중 세션 ⑥ 실장 첫 응답 지시
느린 일(네트워크·npx)은 시간 제한을 두고, 실패해도 세션을 막지 않는다. 끄기: JU_SESSION_BRIEF=0
  python3 ~/ju-harness-public/scripts/session-brief.py            지금 점검을 바로 보기
"""
import glob, json, os, re, subprocess, sys, urllib.request

HOME = os.path.expanduser("~")
try:   # 호칭·실장 이름 설정. 고정 안내 문구에만 적용한다
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "libs"))
    from ju_persona import P as _PERSONA, swap as _swap
except Exception:
    _PERSONA, _swap = {}, (lambda t: t)
UT, LN = _PERSONA.get("user_title", "사용자님"), _PERSONA.get("lead_name_ko", "실장")


def _p(t):
    return _swap(t)


def disp(f):
    """표시용 경로 — 저장소 이름부터(클라우드는 HOME=/root 라 HOME 기준 상대경로가 ../ 로 깨진다)."""
    f = os.path.abspath(f)
    for d in repos():
        if f.startswith(os.path.abspath(d) + os.sep):
            return os.path.basename(d) + f[len(os.path.abspath(d)):]
    return f.replace(HOME, "~", 1)
JU = os.environ.get("JU_HARNESS_DIR") or os.path.join(HOME, "ju-harness-public")
ROOTS = [p for p in (os.environ.get("JU_WORK_ROOTS") or f"/home/user:{HOME}").split(":") if os.path.isdir(p)]
GH_OWNER = os.environ.get("JU_GH_OWNER", "")   # 비우면 저장소 origin 주소에서 읽는다


def gh_owner(d):
    if GH_OWNER:
        return GH_OWNER
    try:
        u = subprocess.run(["git", "-C", d, "remote", "get-url", "origin"], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""
    m = re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?/?$", u)
    return m.group(1) if m else ""


_T0 = __import__("time").monotonic()
BUDGET = int(os.environ.get("JU_BRIEF_BUDGET", "75"))   # 훅 제한 85초 안 공통 마감


def left():
    return BUDGET - (__import__("time").monotonic() - _T0)


def sh(args, t=15, env=None, cwd=None):
    """셸 없이 인자 목록으로 실행한다 — 저장소 경로를 명령 문자열에 넣지 않는다(Codex 보안 P1).
    각 호출 제한은 공통 마감까지 남은 시간으로 줄인다."""
    if left() < 1:   # 마감 뒤에는 실행하지 않고 실패로 돌린다 — 부분 결과라도 출력되게
        return 1, ""
    t = max(1, min(t, int(left())))
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=t, env=env, cwd=cwd, stdin=subprocess.DEVNULL)
        return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()
    except Exception:
        return 1, ""


def first_line(t):
    return next((l for l in t.splitlines() if l.strip() and not l.startswith("WARNING")), "")


def repos():
    seen, out = set(), []
    for root in ROOTS:
        for g in sorted(glob.glob(os.path.join(root, "*", ".git"))):
            d = os.path.realpath(os.path.dirname(g))   # ~/ju-harness-public 링크와 /home/user/ju-harness-public을 하나로
            if os.path.isdir(g) and d not in seen:   # 작업용 worktree(.git 이 파일)는 제외
                seen.add(d); out.append(d)
    return out


def harness():
    skills = len(glob.glob(os.path.join(HOME, ".claude", "skills", "*")))
    agents = len(glob.glob(os.path.join(HOME, ".claude", "agents", "*.md")))
    try:
        hooks = json.load(open(os.path.join(HOME, ".claude", "settings.json"), encoding="utf-8")).get("hooks", {})
        n = sum(len(g.get("hooks", [])) for v in hooks.values() for g in v)
    except Exception:
        n = 0
    ok = os.path.isdir(JU) and skills > 10 and agents > 10 and n > 5
    return ok, f"스킬 {skills} · 역할 {agents} · 훅 {n}" + ("" if ok else " — 연결 부족: bash ~/ju-harness-public/scripts/cloud-setup.sh")


def codex():
    rc, ver = sh(["codex", "--version"], 10)
    ver = first_line(ver) if rc == 0 else ""
    if not ver:
        return "missing", "CLI 없음 — bash ~/ju-harness-public/scripts/codex-setup.sh"
    env = dict(os.environ, CODEX_HOME=os.environ.get("CODEX_HOME") or HOME + "/.codex-ju")
    # 세션 간 보관함 먼저 — 로컬 파일이 있어도 다른 세션이 회전시킨 뒤면 죽은 토큰이다('로그인됨' 오판정 원인)
    _, vo = sh(["bash", os.path.join(JU, "scripts", "codex-vault.sh"), "pull"], 40, env)
    vault = " · 보관함 받음" if "로컬 설치" in (vo or "") else (" · 보관함 최신" if "로컬이 최신" in (vo or "") else "")
    rc, st = sh(["codex", "login", "status"], 15, env); st = first_line(st)
    if rc == 0 and "Logged in" in st:
        return probe(env, ver, f"{st}{vault}")
    if os.environ.get("CODEX_AUTH_JSON_B64"):   # 환경에 넣어 둔 구독 인증으로 복원(codex-setup.sh 가 처리)
        sh(["bash", os.path.join(JU, "scripts", "codex-setup.sh"), "--restore"], 40, env)
        rc, st = sh(["codex", "login", "status"], 15, env); st = first_line(st)
        if rc == 0 and "Logged in" in st:
            return probe(env, ver, f"{st} (환경 인증으로 복원)")
    return "login", f"{ver} · 로그인 없음"


def probe(env, ver, st):
    """'로그인됨'은 파일 존재만 본다 — 회전으로 죽은 토큰도 Logged in 으로 나온다.
    기본은 실호출하지 않는다 — 켜기 JU_CODEX_PROBE=1(약 10초·2천 토큰).
    실호출을 안 하면 회전으로 죽은 토큰은 첫 Codex 호출 때 드러난다 — 그때 codex-setup.sh --login."""
    if os.environ.get("JU_CODEX_PROBE", "0") != "1":
        return "ok", f"{ver} · {st}"
    if left() < 50:   # 뒤 점검(저장소·PR·대장)에 쓸 시간을 남긴다
        return "ok", f"{ver} · {st} · 실호출 생략(시작 점검 시간 부족 — 첫 Codex 호출 때 확인)"
    rc, o = sh(["codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
                "한 단어로 '확인'이라고만 답하라"], 25, env)
    if rc == 0 and left() > 30:   # 성공했을 때만, 시간이 남을 때만 보관함에 올린다(나머지는 codex-vault 훅이 턴 끝에)
        sh(["bash", os.path.join(JU, "scripts", "codex-vault.sh"), "push"], 15, env)
    if rc == 0 and "확인" in (o or ""):
        return "ok", f"{ver} · {st} · 실호출 ✓"
    why = next((l.strip() for l in (o or "").splitlines() if re.search(r"401|403|revoked|expired|error|오류", l, re.I)), "") or f"rc {rc}"
    return "login", f"{ver} · {st} · 실호출 실패({why[:80]}) — 재로그인 필요할 수 있음: bash ~/ju-harness-public/scripts/codex-setup.sh --login"


def repo_line(d):
    _, br = sh(["git", "-C", d, "branch", "--show-current"])
    rc, behind = sh(["git", "-C", d, "rev-list", "--count", "HEAD..origin/main"]); behind = behind if rc == 0 else "?"
    _, st = sh(["git", "-C", d, "status", "--porcelain"]); dirty = len([l for l in st.splitlines() if l.strip()])
    return f"{os.path.basename(d)}: {br or '(분리)'} · main 대비 뒤처짐 {behind or '?'} · 미커밋 {dirty or 0}"


def section(t, cap=40):
    m = re.search(r"^## [^\n]*(이어서 할 일|다음 세션)[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
    lines = (m.group(0) if m else "\n".join(t.splitlines()[:30])).strip().splitlines()
    return "\n".join(lines[:cap]) + ("\n…(이하 생략 — 파일 참조)" if len(lines) > cap else "")


def handoff():
    """저장소마다 작업 대장 docs/handoff/NOW.md 를 우선 읽는다. 대장이 없는 저장소만 예전 인계 파일 중 최신."""
    out = []
    for d in repos():
        now = os.path.join(d, "docs", "handoff", "NOW.md")
        if os.path.exists(now):
            t = open(now, encoding="utf-8").read()
            head = next((l.strip("> ").strip() for l in t.splitlines() if "마지막 인계" in l), "")
            out.append((now, head, section(t)))
            continue
        files = [f for f in glob.glob(os.path.join(d, "docs", "knowledge", "handoff-*.md")) if "ui-ux-handoff" not in f]
        if files:
            f = max(files, key=lambda p: (os.path.basename(p)[:18], os.path.getmtime(p)))
            out.append((f, "예전 인계 파일(대장 없음 — 다음 인수인계 때 NOW.md 로 옮김)", section(open(f, encoding="utf-8").read(), 25)))
    return out


def fetch_json(url, limit):
    """연결부터 본문 수신까지 절대 마감.
    데몬 스레드에서 받고 limit 초만 기다린다. 넘으면 None(스레드는 프로세스 종료와 함께 버려진다)."""
    import threading
    box = {}
    def run():
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"}), timeout=max(1, limit))
            box["v"] = json.load(r)
        except Exception as e:
            box["e"] = e
    if limit < 1:
        return None
    t = threading.Thread(target=run, daemon=True); t.start(); t.join(limit)
    if t.is_alive():
        return None          # 시간 초과
    return box.get("v", [])  # 조회 오류는 예전처럼 조용히 빈 목록


def open_prs():
    out = []
    for d in repos():
        name = os.path.basename(d)
        if left() < 2:   # 공통 마감(M9) — 남은 저장소는 '확인 못 함'
            out.append(f"{name}: 시간 부족으로 PR 확인 생략"); continue
        try:
            own = gh_owner(d)
            if not own:
                continue
            u = f"https://api.github.com/repos/{own}/{name}/pulls?state=open&per_page=10"
            rs = fetch_json(u, min(8, left() - 1))
            if rs is None:
                out.append(f"{name}: PR 확인 못 함(시간 초과)"); continue
            out += [f"{name}#{p['number']} {p['title'][:60]}{' (초안)' if p.get('draft') else ''}" for p in rs]
        except Exception:
            pass
    return out


def other_branches(days=7, names=False, found=None):
    """다른 세션이 진행 중일 수 있는 브랜치 — 최근 days 일 안에 커밋이 있고 main 에 고유 변경이 남은 원격 브랜치(rules/parallel-sessions.md).
    클라우드 얕은 복제는 공통 조상이 없어 병합된 브랜치도 미병합처럼 보이므로 최근 30일 이력을 더 받고, 그래도 공통 조상이 없으면 전체 이력을 받는다.
    조회 실패는 '없음'으로 숨기지 않고 '확인 실패'로 드러낸다. 스쿼시 병합한 브랜치는 미병합처럼 보일 수 있다(git cherry 한계)."""
    import time
    out = []
    since = time.time() - days * 86400 if days else 0  # days=None → 기간 제한 없음(인수인계 브랜치 대장용)
    for d in repos():
        notes = []
        _, shallow = sh(["git", "-C", d, "rev-parse", "--is-shallow-repository"])
        fetch = ["git", "-C", d, "fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*"]
        if shallow.strip() == "true":
            fetch[5:5] = ["--shallow-since=30 days ago"]
        if sh(fetch, t=40)[0] != 0:
            notes.append("원격 가져오기 실패 — 목록이 오래됐을 수 있음")
        _, cur = sh(["git", "-C", d, "branch", "--show-current"])
        rc_refs, refs = sh(["git", "-C", d, "for-each-ref", "--sort=-committerdate", "--no-merged=origin/main", "--format=%(refname:short)|%(committerdate:unix)|%(committerdate:short)", "refs/remotes/origin"])  # main 에 이미 든 브랜치(ff 병합)는 한 번에 거른다
        if rc_refs != 0:  # origin/main 이 없거나 조회가 실패하면 저장소를 빼지 않고 실패로 드러낸다
            out.append(f"{os.path.basename(d)}: 확인 실패 — 브랜치 목록을 읽지 못함(origin/main 확인 필요)")
            continue
        cands = []
        for line in refs.splitlines():
            try:
                r, ts, day = line.split("|")
            except ValueError:
                continue
            name = r[len("origin/"):] if r.startswith("origin/") else r
            if name in ("HEAD", "main", "prod", cur.strip()) or not ts.isdigit() or int(ts) < since:
                continue
            cands.append((r, name, day))
        if len(cands) > 20:  # 대장 대조는 끝까지 전부 본다 — 많으면 정리하라는 안내만(권장 저장소당 5개, branch-naming §7)
            notes.append(f"미병합 브랜치 {len(cands)}개 — 정리 필요(권장 5개 이하)")
        deepened = False
        items, failed = [], []
        for r, name, day in cands:
            if sh(["git", "-C", d, "merge-base", "origin/main", r])[0] != 0 and not deepened:
                deepened = True
                sh(["git", "-C", d, "fetch", "-q", "--unshallow", "origin"], t=90)
            rc, ch = sh(["git", "-C", d, "cherry", "origin/main", r])
            if rc != 0:
                failed.append(name)
                continue
            uniq = len([l for l in ch.splitlines() if l.startswith("+")])
            if uniq == 0:
                continue
            if found is not None:
                found.append((os.path.basename(d), name))
            _, mig = sh(["git", "-C", d, "diff", "--name-only", f"origin/main...{r}", "--", "prisma/migrations"])
            migs = [l.split("/")[-2] for l in mig.splitlines() if l.endswith("migration.sql")]
            nm = len(migs)
            _, subj = sh(["git", "-C", d, "log", "-1", "--format=%s", r])
            subj = re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029「」]", " ", subj)[:40]  # 원격 커밋 제목은 데이터 — 제어문자 제거
            mtxt = (" · 마이그레이션 " + ", ".join(migs)) if names and nm else (f" · 마이그레이션 {nm}" if nm else "")
            items.append(f"{name}(고유 {uniq}{mtxt} · {day[5:]} · 제목 「{subj}」)")
        if failed:
            notes.append("확인 실패 " + ", ".join(failed[:3]) + (f" 외 {len(failed) - 3}" if len(failed) > 3 else ""))
        if items or notes:
            out.append(f"{os.path.basename(d)}: " + (", ".join(items[:6]) + (f" 외 {len(items) - 6}" if len(items) > 6 else "") if items else "없음") + (f" [{' · '.join(notes)}]" if notes else ""))
    return out


def ledger_names(hs):
    """작업 대장 '## 브랜치 대장' 표의 첫 칸(브랜치 이름) — 대장에 없는 미병합 브랜치를 드러내는 데 쓴다."""
    names = {}  # 저장소 이름 → 브랜치 이름 집합(저장소마다 따로 대조)
    for f, _, _ in hs:
        try:
            t = open(f, encoding="utf-8").read()
        except Exception:
            continue
        own = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(f)))))
        cov = re.search(r"대상 저장소:\s*([^\n]+)", t)
        covered = [x.strip(" `") for x in cov.group(1).split(",")] if cov else [own]
        m = re.search(r"^## 브랜치 대장\s*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
        for l in (m.group(1).splitlines() if m else []):
            cell = l.strip().strip("|").split("|")[0].strip()
            m2 = re.search(r"`([^`]+)`", cell) or re.match(r"(\S+)", cell)  # 첫 칸 = 브랜치 이름(백틱 우선, 뒤 설명 허용)
            if l.strip().startswith("|") and m2 and not re.match(r"^[\s:-]*$", cell) and m2.group(1) != "브랜치":
                repo = next((c for c in sorted(covered, key=len, reverse=True) if re.search(r"\(\s*" + re.escape(c) + r"(?![\w-])", cell)), own)
                names.setdefault(repo, set()).add(m2.group(1))
    return names


def ledger_section(hs):
    """작업 대장의 '## 브랜치 대장' 절 본문(있는 저장소만)."""
    out = []
    for f, _, _ in hs:
        try:
            t = open(f, encoding="utf-8").read()
        except Exception:
            continue
        m = re.search(r"^## 브랜치 대장\s*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
        if m and m.group(1).strip():
            out.append(f"---- {disp(f)} · 브랜치 대장 ----\n" + m.group(1).strip())
    return out


def live_sessions(hs):
    """작업 대장의 '진행 중 세션' 절(있을 때만) — 세션을 둘 이상 띄운 날 자리 표시(rules/parallel-sessions.md §2)."""
    out = []
    for f, _, _ in hs:
        try:
            t = open(f, encoding="utf-8").read()
        except Exception:
            continue
        m = re.search(r"^## 진행 중 세션\s*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
        rows = [l.strip() for l in (m.group(1).splitlines() if m else []) if l.strip().startswith("|") and not re.match(r"^\|[\s:|-]+$", l.strip())][1:]  # 첫 행 = 머리줄
        if rows:
            out.append(f"{disp(f)}: " + " ; ".join(rows[:5]))
    return out


def main():
    if os.environ.get("JU_SESSION_BRIEF") == "0":
        return 0
    if "--branches" in sys.argv:  # 병합·마이그레이션 직전 재확인과 인수인계 브랜치 대장용(3초 안팎, rules/parallel-sessions.md §1·§3)
        allb = "--all" in sys.argv
        hs = handoff()
        known = ledger_names(hs)
        found = []
        rows = other_branches(days=None if allb else 7, names=True, found=found)
        print(f"[미병합 원격 브랜치 — {'전체' if allb else '최근 7일'}]")
        print("\n".join(rows) if rows else "없음")
        miss = [f"{r}:{n}" for r, n in found if n not in known.get(r, set())]
        if miss:
            print("⚠ 브랜치 대장에 없는 브랜치: " + ", ".join(miss) + " — 담긴 기능·마이그레이션을 확인하고 대장에 적는다")
        return 0
    h_ok, h = harness()
    c_state, c = codex()
    rs = repos()
    hs = handoff()
    prs = open_prs()
    found = []
    others = other_branches(days=None, found=found)  # 대장 대조는 기간 무관 전체
    lives = live_sessions(hs)
    known = ledger_names(hs)
    miss = [f"{r}:{n}" for r, n in found if n not in known.get(r, set())]
    L = [_p("[세션 시작 점검 — 실장 자동 수행]"),
         f"① 하네스: {'✓' if h_ok else '✗'} {h}",
         f"② Codex(외주실장 샘): {'✓' if c_state == 'ok' else '✗'} {c}",
         "③ 저장소: " + (" | ".join(repo_line(d) for d in rs) or "없음"),
         "④ 작업 대장: " + (" | ".join(disp(f) for f, _, _ in hs) if hs else "없음")]
    for f, head, body in hs:
        L += [f"---- {disp(f)} · {head} ----", body]
    if hs:
        L.append("----")
    L.append("⑤ 열린 PR: " + ("; ".join(prs) if prs else "없음(또는 조회 불가)"))
    L.append("⑤-2 다른 진행 중 브랜치(main 미병합 전체): " + (" | ".join(others) if others else "없음"))
    L += ledger_section(hs)
    if miss:
        L.append("⚠ ⑤-2 중 브랜치 대장에 없는 것: " + ", ".join(miss) + " — 이전 세션이 대장에 안 적은 브랜치. 착수 전에 담긴 기능·마이그레이션을 확인한다")
    if lives:
        L.append("⑤-3 작업 대장 '진행 중 세션': " + " | ".join(lives))
    L += [_p(x) for x in ["⑥ 실장 첫 응답 지시(사용자님이 따로 지시하지 않아도 한다):",
          "  - 사용자님 첫 메시지에 답하기 전에 ①~⑤(⑤-2·⑤-3 포함)를 6줄 이내 표로 보인다(▶ 실장 직접 처리 · 세션 시작 점검).",
          "  - ⑤-2·⑤-3에 다른 브랜치·세션이 있으면 표에 한 줄로 알리고, 이번 세션 과제가 같은 기능·파일·마이그레이션을 건드리면 착수 전에 사용자님께 묻는다(rules/parallel-sessions.md). 마이그레이션이 있는 브랜치가 있으면 새 마이그레이션을 만들기 전에 순서를 묻는다.",
          "  - 다른 세션이 떠 있을 수 있으니 `list_sessions(mine)`(claude-code-remote)로 활성 세션을 본다. 다른 저장소를 고칠 일이 생기면 rules/parallel-sessions.md §3(주인 세션에 요청서 또는 짧은 교차 PR)을 따른다.",
          "  - 세션 제목: 작업 검토(④ 대장·사용자님 첫 지시) 직후 `[주인 표지] 주요 작업명`(예: `[WEB] 결제 화면 개편`, 30자 안팎)으로 set_session_title 한다. 큰 작업이 바뀌면 다시 바꾼다. 인수인계로 마무리할 때 프로젝트 문서에 종료 이름 규칙(`<프로젝트>_backup_<YYMMDD>` 등)이 있으면 그 이름이 이 제목을 대신한다(handoff 6단계).",
          "  - ①이 ✗ 이면 `bash ~/ju-harness-public/scripts/cloud-setup.sh` 를 먼저 돌린다.",
          "  - ②가 로그인 없음이면 `bash ~/ju-harness-public/scripts/codex-setup.sh --login` 을 백그라운드로 돌려 화면에 나온 주소·코드만 사용자님께 전한다(승인 한 번). 토큰·키를 채팅으로 받지 않는다.",
          "  - 프로젝트 학습: 각 저장소 CLAUDE.md(자동 로드)와 ④ 작업 대장(NOW.md)·그 대장이 가리키는 최근 archive 기록을 읽는다. 필요한 docs/knowledge 문서는 작업할 때 읽는다(한꺼번에 읽지 않음 — 토큰).",
          "  - ④의 '이어서 할 일'에서 [자동 진행] 항목은 사용자님 첫 지시와 겹치지 않으면 바로 착수하고, [결정 필요] 항목은 질문 하나로 묶는다. 사용자님 첫 메시지가 다른 일을 지시하면 그것이 우선이다.",
          "  - 운영 배포·운영 DB 쓰기는 이 지시로 하지 않는다(사용자님 명시 지시가 있을 때만).",
          "  - 사용자님이 '인수인계하자'·'세션 마무리' 등을 말하면 handoff 스킬로 대장(NOW.md)과 세션 기록(archive)을 갱신·커밋한다."]]
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
