#!/usr/bin/env python3
"""kb-search.py — 지식 문서 키워드 색인·검색
문서를 통째로 읽거나 브리프에 붙이지 않고, 관련 조각 상위 N건의 '경로:줄 + 발췌'만 돌려준다 — 필요한 부분만 열어 읽는다.
외부 모델·설치 없음: Python 기본 sqlite3 의 FTS5 + 한글 2글자 단위 분해(trigram 은 '이월'·'잠금' 같은 2글자 단어를 못 찾음 — 실측).

  python3 ~/ju-harness-public/scripts/kb-search.py "환불 처리 기한"            현재 저장소 docs/knowledge(없으면 docs/) 상위 3건
  python3 ~/ju-harness-public/scripts/kb-search.py -n 5 "재고 실사"             건수 변경
  python3 ~/ju-harness-public/scripts/kb-search.py --root docs --root rules "…"   색인 대상 폴더 지정(여러 번)
  python3 ~/ju-harness-public/scripts/kb-search.py --harness "브리프 상한"        ju-harness-public rules/·docs/·skills/chief 도 함께
  python3 ~/ju-harness-public/scripts/kb-search.py --json "…"  /  --stats        기계 판독 / 색인 현황
색인: ~/.claude/cache/kb/<대상 해시>.sqlite — 파일 크기·수정 시각이 바뀐 파일만 다시 색인한다(검색할 때 자동).
"""
import argparse, hashlib, json, os, re, sqlite3, subprocess, sys

HOME = os.path.expanduser("~")
JU = os.environ.get("JU_HARNESS_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("JU_KB_CACHE") or os.path.join(HOME, ".claude", "cache", "kb")
EXTS = (".md", ".mdx", ".txt")
CHUNK_MAX = 1500
OVERLAP = 40
SCHEMA = 3          # 색인 구조·분할 방식 버전 — 바꾸면 옛 색인을 다시 만든다(3: 긴 줄 40자 겹침)
TOKEN_RE = re.compile(r"[가-힣]+|[A-Za-z0-9_][A-Za-z0-9_.-]*")


def grams(text):
    """한글 낱말은 2글자 단위, 영문·숫자 낱말은 소문자 그대로 — FTS5 unicode61 이 공백으로 나눠 색인한다."""
    out = []
    for w in TOKEN_RE.findall(text or ""):
        if "가" <= w[0] <= "힣":
            out += [w] if len(w) == 1 else [w[i:i + 2] for i in range(len(w) - 1)]
        else:
            out.append(w.lower().strip(".-"))
    return [g for g in out if g]


def chunks(path):
    """마크다운을 제목 단위로 나누고, 긴 절은 문단 단위로 CHUNK_MAX 이하로 자른다 → (시작 줄, 제목, 본문)"""
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
    except OSError:
        return []
    secs, head, start, buf = [], os.path.basename(path), 1, []
    for i, l in enumerate(lines, 1):
        if re.match(r"^#{1,6}\s", l) and buf:
            secs.append((start, head, buf)); buf = []
        if re.match(r"^#{1,6}\s", l):
            head, start = l.lstrip("#").strip(), i
        buf.append(l)
    if buf:
        secs.append((start, head, buf))
    out = []
    for start, head, buf in secs:      # 빈 줄이 없어도 CHUNK_MAX 에서 자른다 · 한 줄이 상한보다 길면 줄 안에서 나눈다
        cur, cur_start, n = [], start, 0
        for j, l in enumerate(buf):
            ln = start + j
            step = CHUNK_MAX - OVERLAP          # 긴 줄은 40자 겹쳐 자른다 — 경계에 걸린 낱말도 한쪽 조각에 온전히 남게
            pieces = [l[k:k + CHUNK_MAX] for k in range(0, max(1, len(l) - OVERLAP), step)] if len(l) > CHUNK_MAX else [l]
            for piece in pieces:
                if cur and n + len(piece) > CHUNK_MAX:
                    out.append((cur_start, head, "\n".join(cur))); cur, n = [], 0
                if not cur:
                    cur_start = ln
                cur.append(piece); n += len(piece) + 1
        if "".join(cur).strip():
            out.append((cur_start, head, "\n".join(cur)))
    return out


def repo_root():
    try:
        return subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5).stdout.strip() or os.getcwd()
    except Exception:
        return os.getcwd()


def default_roots():
    r = repo_root()
    for c in ("docs/knowledge", "docs"):
        if os.path.isdir(os.path.join(r, c)):
            return [os.path.join(r, c)]
    return [r]


def open_db(roots):
    os.makedirs(CACHE, mode=0o700, exist_ok=True)
    key = hashlib.sha1("|".join(sorted(os.path.realpath(x) for x in roots)).encode()).hexdigest()[:12]
    db = sqlite3.connect(os.path.join(CACHE, key + ".sqlite"))
    if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA:   # 구조가 바뀐 옛 색인은 지우고 다시 만든다
        db.executescript("DROP TABLE IF EXISTS files; DROP TABLE IF EXISTS rows; DROP TABLE IF EXISTS chunk;")
        db.execute(f"PRAGMA user_version={SCHEMA}")
    db.executescript("""
      CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, sig TEXT);
      CREATE TABLE IF NOT EXISTS rows(path TEXT, rid INTEGER);
      CREATE INDEX IF NOT EXISTS rows_path ON rows(path);
      CREATE VIRTUAL TABLE IF NOT EXISTS chunk USING fts5(path UNINDEXED, line UNINDEXED, head, body UNINDEXED, g_head, g_body, tokenize='unicode61');
    """)
    return db


def drop(db, p):
    """경로의 조각을 행 번호로 지운다 — FTS 의 UNINDEXED 열로 지우면 매번 전체를 훑는다"""
    for (rid,) in db.execute("SELECT rid FROM rows WHERE path=?", (p,)).fetchall():
        db.execute("DELETE FROM chunk WHERE rowid=?", (rid,))
    db.execute("DELETE FROM rows WHERE path=?", (p,))


def inside(p, roots):
    """실경로가 색인 대상 폴더 안인지 — 링크로 범위 밖 문서를 끌어오지 않는다"""
    rp = os.path.realpath(p)
    return any(os.path.commonpath([rp, os.path.realpath(r)]) == os.path.realpath(r) for r in roots)


def refresh(db, roots):
    """크기·수정 시각(ns)이 바뀐 파일만 다시 색인, 사라졌거나 읽을 수 없거나 범위 밖으로 가는 파일은 색인에서 뺀다."""
    seen, changed = set(), 0
    for root in roots:
        for d, dirs, fs in os.walk(root):
            dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "_workspace", "vendor")]
            for f in fs:
                if not f.endswith(EXTS):
                    continue
                p = os.path.join(d, f)
                if not inside(p, roots):
                    continue
                try:
                    st = os.stat(p)            # 끊어진 링크·순회 중 삭제는 건너뛴다
                except OSError:
                    continue
                sig = f"{st.st_size}:{st.st_mtime_ns}"   # 같은 초 안의 같은 크기 수정도 잡는다
                seen.add(p)
                row = db.execute("SELECT sig FROM files WHERE path=?", (p,)).fetchone()
                if row and row[0] == sig:
                    continue
                if row:
                    drop(db, p)
                for line, head, body in chunks(p):
                    cur = db.execute("INSERT INTO chunk VALUES(?,?,?,?,?,?)", (p, line, head, body, " ".join(grams(head)), " ".join(grams(body))))
                    db.execute("INSERT INTO rows VALUES(?,?)", (p, cur.lastrowid))
                db.execute("INSERT OR REPLACE INTO files VALUES(?,?)", (p, sig))
                changed += 1
    for (p,) in db.execute("SELECT path FROM files").fetchall():
        if p not in seen:
            drop(db, p); db.execute("DELETE FROM files WHERE path=?", (p,)); changed += 1
    db.commit()
    return changed


def fts_query(q, op):
    parts = []
    for term in q.split():
        g = grams(term)
        if g:
            parts.append("(" + " AND ".join('"' + x.replace('"', '') + '"' for x in g) + ")")
    return f" {op} ".join(parts)


def snippet(body, q, width=220):
    """첫 일치 낱말 주변 2~3줄 발췌"""
    terms = [t for t in q.split() if t]
    pos = min([i for i in (body.find(t) for t in terms) if i >= 0] or [0])
    s = max(0, pos - 60)
    nl = body.rfind("\n", s, pos)
    s = nl + 1 if nl >= 0 else s
    out = re.sub(r"\s+", " ", body[s:s + width]).strip()
    return out + ("…" if len(body) > s + width else "")


def search(db, q, n):
    rows = []
    for op in ("AND", "OR"):           # 모두 포함 우선, 없으면 하나라도
        fq = fts_query(q, op)
        if not fq:
            return []
        try:
            rows = db.execute("SELECT path, line, head, body, bm25(chunk, 0, 0, 0, 0, 3.0, 1.0) AS r FROM chunk "
                              "WHERE chunk MATCH ? ORDER BY r LIMIT ?", (fq, n)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        if rows:
            return [{"path": p, "line": int(l), "head": h, "snippet": snippet(b, q), "match": op} for p, l, h, b, _ in rows]
    return []


def main(argv):
    ap = argparse.ArgumentParser(prog="kb-search.py", description="지식 문서 키워드 검색 — 상위 N건의 경로:줄과 발췌")
    ap.add_argument("query", nargs="*", help="낱말 2~3개")
    ap.add_argument("-n", type=int, default=3, help="결과 건수(1~50)")
    ap.add_argument("--root", action="append", default=[], help="색인 대상 폴더(여러 번)")
    ap.add_argument("--harness", action="store_true", help="ju-harness-public rules/·docs/·skills/chief 포함")
    ap.add_argument("--json", action="store_true"); ap.add_argument("--stats", action="store_true")
    a_ = ap.parse_intermixed_args(argv)    # '정산 -n 2 이월' 처럼 검색어 사이 옵션도 받는다
    if not 1 <= a_.n <= 50:
        ap.error("-n 은 1~50")
    n, js, stats, q = a_.n, a_.json, a_.stats, a_.query
    roots = [os.path.abspath(x) for x in a_.root] + ([os.path.join(JU, x) for x in ("rules", "docs", "skills/chief")] if a_.harness else [])
    roots = [r for r in (roots or default_roots()) if os.path.isdir(r)]
    if not roots:
        print("색인할 폴더가 없음 — --root <폴더>"); return 2
    db = open_db(roots)
    changed = refresh(db, roots)
    if stats:
        f = db.execute("SELECT count(*) FROM files").fetchone()[0]; c = db.execute("SELECT count(*) FROM chunk").fetchone()[0]
        print(f"색인: 파일 {f} · 조각 {c} · 이번 갱신 {changed} · 대상 {', '.join(roots)}"); return 0
    query = " ".join(q).strip()
    if not query:
        print(__doc__); return 2
    res = search(db, query, n)
    if js:
        print(json.dumps(res, ensure_ascii=False, indent=2)); return 0 if res else 1
    if not res:
        print(f"[kb] '{query}' 일치 없음 — 낱말을 바꾸거나 --harness/--root 로 범위를 넓힌다"); return 1
    base = repo_root()
    for r in res:
        rel = os.path.relpath(r["path"], base) if r["path"].startswith(base) else r["path"]
        print(f"- {rel}:{r['line']} · {r['head']}" + (" (일부 일치)" if r["match"] == "OR" else ""))
        print(f"  {r['snippet']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
