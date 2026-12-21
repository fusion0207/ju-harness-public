#!/usr/bin/env python3
"""ju_dbguard.py — PreToolUse(Bash · SQL MCP) 파괴적 DB 명령 차단 (ju-harness-public 집행 훅).
대상: Bash 의 psql·mysql·prisma·supabase CLI, 임의 SQL MCP.

  잡는 것   SQL: DROP TABLE|DATABASE|SCHEMA · TRUNCATE(권한 키워드 제외) · WHERE 없는 DELETE/UPDATE(문장 단위) · ALTER TABLE … DROP COLUMN
            CLI: dropdb · prisma migrate reset · prisma db push --force-reset|--accept-data-loss · supabase db reset --linked|--db-url
                 · rails/sequelize/knex db:drop|db:reset
  판정      대상이 로컬(localhost·127.0.0.1·::1·sqlite 파일·unix 소켓)로 확인되면 ask(사용자 확인 창) · 그 외(원격·불명·운영)는 deny
  끄기      JU_DBGUARD_DISABLED=1 (훅 프로세스 환경 — 명령 앞에 붙인 env 는 훅에 닿지 않는다) · 전체 끄기 JU_ENFORCE_DISABLED=1
  운영 DB   운영 연결 문자열은 세션에 두지 않는다(cost-team 운영 DB 미접속 원칙과 같은 줄). 운영 변경은 사용자가 직접 실행한다.
"""
import json
import os
import re
import shlex
import sys

try:   # 호칭·실장 이름 설정
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ju_persona import P as _PERSONA
except Exception:
    _PERSONA = {"user_title": "사용자님", "lead_name_ko": "실장"}
UT, LN = _PERSONA.get("user_title", "사용자님"), _PERSONA.get("lead_name_ko", "실장")


SQL_TOOLS = re.compile(r"^mcp__.*(sql|migration|postgres|supabase|mysql)", re.I)
DB_BIN = {"psql", "pgcli", "mysql", "mariadb", "sqlcmd", "sqlite3", "duckdb", "clickhouse-client", "cockroach", "usql"}
FEEDERS = {"echo", "printf", "cat"}               # 파이프로 DB 클라이언트에 SQL 을 먹이는 명령
LOCAL_HOST = re.compile(r"(-h\s*|--host[= ]\s*|@|//|host=)(localhost|127\.0\.0\.1|\[?::1\]?|/)(?=[\s:/'\"]|$)", re.I)
LOCAL_FILE = re.compile(r"(^|\s)(sqlite3|duckdb)\s|\.(sqlite3?|db)(?=[\s'\"]|$)", re.I)
REMOTE_HINT = re.compile(r"(prod|production|운영|rds\.amazonaws|supabase\.co|neon\.tech|planetscale|azure|cloudsql|@[a-z0-9.-]+\.[a-z]{2,}(:\d+)?/|(-h\s*|--host[= ]\s*)(?!localhost|127\.0\.0\.1)[a-z0-9-]+\.[a-z0-9.-]+)", re.I)

CLI_RULES = [
    (r"(^|[\s;&|])dropdb\b", "dropdb"),
    (r"prisma\s+migrate\s+reset\b", "prisma migrate reset"),
    (r"prisma\s+db\s+push\b[^\n;&|]*--(force-reset|accept-data-loss)", "prisma db push --force-reset/--accept-data-loss"),
    (r"supabase\s+db\s+reset\b[^\n;&|]*--(linked|db-url)", "supabase db reset (원격)"),
    (r"\b(rails|rake|sequelize|knex|bin/rails)\b[^\n;&|]*\bdb:(drop|reset|schema:load)\b", "db:drop/reset"),
]


def strip_sql_noise(sql):
    sql = re.sub(r"\$(\w*)\$.*?\$\1\$", "''", sql, flags=re.S)   # $$ … $$ 달러 인용
    sql = re.sub(r"'(?:[^']|'')*'", "''", sql)                     # 문자열 리터럴 먼저(안의 -- 를 주석으로 보지 않게)
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return sql


def depth0(s):
    """괄호 안(하위 쿼리·CTE 본문)을 지워 바깥 문장만 남긴다 — WHERE 가 하위 쿼리에만 있으면 없는 것으로 본다."""
    prev = None
    while prev != s:
        prev, s = s, re.sub(r"\([^()]*\)", " ", s)
    return s


def sql_findings(sql):
    out = []
    for st in strip_sql_noise(sql).split(";"):
        s = " ".join(st.upper().split())
        if not s:
            continue
        top = depth0(s)
        if re.search(r"\bDROP\s+(TABLE|DATABASE|SCHEMA)\b", s):
            out.append("DROP TABLE/DATABASE/SCHEMA")
        if (re.search(r"^TRUNCATE\b", top) or re.search(r"\bTRUNCATE\s+(TABLE\s+|ONLY\s+)", s)) and not re.match(r"^(GRANT|REVOKE)\b", s):
            out.append("TRUNCATE")
        if re.search(r"\bDELETE\s+FROM\b", top) and not re.search(r"\bWHERE\b", top):
            out.append("WHERE 없는 DELETE")
        if re.search(r"^(WITH\s+.*?\s)?UPDATE\s+(ONLY\s+)?\S+\s+(AS\s+)?(\S+\s+)?SET\b", top) and not re.search(r"\bWHERE\b", top):
            out.append("WHERE 없는 UPDATE")
        if re.search(r"\bALTER\s+TABLE\b.*\bDROP\s+(COLUMN\b|(?!CONSTRAINT|INDEX|DEFAULT|NOT\b|IDENTITY|EXPRESSION)\w+\s*(,|$))", s):
            out.append("ALTER TABLE … DROP COLUMN")
    return sorted(set(out))


HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", re.S)
OPT_PREFIX = re.compile(r"^(--command=|--execute=|-[ce](?=\S))")


def simple_commands(body):
    """명령줄을 단순 명령 목록 [(토큰들, 뒤 연산자)] 로 나눈다. 따옴표는 shlex 가 처리."""
    lex = shlex.shlex(body.replace("\n", " ; "), posix=True, punctuation_chars=";&|")
    lex.whitespace_split = True
    cmds, cur = [], []
    for t in lex:
        if t and set(t) <= set(";&|"):
            cmds.append((cur, t)); cur = []
        else:
            cur.append(t)
    cmds.append((cur, ""))
    return cmds


def is_db(tokens):
    return any(os.path.basename(t).lower() in DB_BIN for t in tokens)


def sql_segments(cmd):
    """SQL 후보: heredoc 본문 + DB 클라이언트 명령(과 그 명령에 파이프로 SQL 을 먹이는 echo/printf/cat)의 인자.
    git commit -m "…psql…DROP TABLE…" 처럼 DB 클라이언트가 아닌 명령의 따옴표 인자는 보지 않는다."""
    segs = [m.group(2) for m in HEREDOC.finditer(cmd)]
    body = HEREDOC.sub(" ", cmd)
    try:
        cmds = simple_commands(body)
    except ValueError:      # 따옴표 불일치 — 보수적으로 전체 따옴표 인자를 본다
        return segs + [m.group(1) for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|\'([^\']*)\'', body) if m.group(1)]
    for i, (toks, op) in enumerate(cmds):
        feeds_db = False
        if op == "|" and toks and os.path.basename(toks[0]) in FEEDERS:
            j = i + 1
            while j < len(cmds):
                if is_db(cmds[j][0]):
                    feeds_db = True; break
                if cmds[j][1] != "|":
                    break
                j += 1
        if is_db(toks) or feeds_db:
            args = [OPT_PREFIX.sub("", t) for t in toks]
            segs.append(" ".join(a for a in args if a and not a.startswith("-")) if feeds_db else "")
            segs += [a for a in args if " " in a.strip() or re.match(r"(?i)^(drop|truncate|delete|update|alter)\b", a)]
    return [x for x in segs if x]


def sql_files(cmd, cwd):
    """psql -f x.sql · mysql < x.sql · cat x.sql | psql · \\i x.sql 의 파일 본문(≤1MB)도 본다."""
    out = []
    for m in re.finditer(r"(?:-f\s*|--file[= ]\s*|<\s*|\bcat\s+|\\i\s+)['\"]?([^\s'\";|&]+\.sql)\b", cmd):
        fp = os.path.join(cwd or os.getcwd(), os.path.expanduser(m.group(1)))
        try:
            if os.path.getsize(fp) <= 1_048_576:
                out.append(open(fp, encoding="utf-8", errors="ignore").read())
        except OSError:
            pass
    return out


def bash_findings(cmd, cwd=None):
    f = [label for pat, label in CLI_RULES if re.search(pat, cmd, re.I)]
    if re.search(r"(?i)\b(" + "|".join(sorted(DB_BIN)) + r")\b", cmd):
        for seg in sql_segments(cmd) + sql_files(cmd, cwd):
            f += sql_findings(seg)
    return sorted(set(f))


def target_kind(text):
    if REMOTE_HINT.search(text):
        return "remote"
    if LOCAL_HOST.search(text) or LOCAL_FILE.search(text):
        return "local"
    return "unknown"


def mcp_sql(ti):
    keys = ("query", "sql", "statements", "statement", "migration", "sqlStatements", "queries")
    parts = []
    for k in keys:
        v = ti.get(k)
        if isinstance(v, list):
            parts += [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in v]
        elif isinstance(v, str):
            parts.append(v)
    return ";\n".join(parts)


def main():
    if os.environ.get("JU_ENFORCE_DISABLED") == "1" or os.environ.get("JU_DBGUARD_DISABLED") == "1":
        return 0
    try:
        d = json.load(sys.stdin)
    except Exception:
        return 0
    tool = d.get("tool_name") or ""
    ti = d.get("tool_input") or {}
    if not isinstance(ti, dict):
        return 0
    if tool == "Bash":
        text = ti.get("command") or ""
        found = bash_findings(text, d.get("cwd"))
    elif SQL_TOOLS.search(tool):
        found = sql_findings(mcp_sql(ti))
        text = tool + " " + json.dumps(ti, ensure_ascii=False)   # 연결 정보(project_id 등)는 판정 근거로만
    else:
        return 0
    if not found:
        return 0
    if tool == "Bash":
        kind = target_kind(text)
    else:   # MCP: sqlite·로컬 연결이면 local, 그 밖은 원격으로 본다
        kind = "local" if re.search(r"(?i)sqlite|localhost|127\.0\.0\.1", text) else "remote"
    what = ", ".join(found)
    if kind == "local":
        dec = "ask"
        why = (f"[db-guard] 파괴적 DB 명령({what}) — 대상이 로컬로 보인다. {UT} 확인 후 진행. "
               f"되돌릴 수 없으면 먼저 덤프(pg_dump/mysqldump)를 남긴다.")
    else:
        dec = "deny"
        why = (f"[db-guard] 파괴적 DB 명령({what}) — 대상이 {'원격/운영' if kind == 'remote' else '확인되지 않음'}. 에이전트는 실행하지 않는다. "
               f"① WHERE·대상 범위를 좁혀 다시 쓰거나 ② 로컬/스테이징 DB(localhost)에서 재현하거나 ③ {UT}에게 명령을 보고해 직접 실행받는다. "
               f"운영 DB 변경은 백업·롤백 계획(SQL 원문 + 영향 행 수 SELECT)과 함께 보고한다.")
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": dec,
                                                         "permissionDecisionReason": why}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:   # 훅 오류는 세션을 막지 않는다
        sys.stderr.write(f"[ju_dbguard] 오류 — 허용으로 진행: {e}\n")
        sys.exit(0)
