#!/usr/bin/env python3
"""ju_enforce.py — ju-harness-public 집행 훅의 공통 로직.

하네스는 모든 프로젝트의 베이스다. 이 모듈은 "규약이 지켜졌는가"를 모델의 자기신고가 아니라 파일·훅으로 확인한다.

서브커맨드 (훅 래퍼·스크립트가 호출):
  pretool   PreToolUse(Agent)       : 소환 예산·Fable 동시 상주·미등록 소환(fork/general-purpose) 거부, 소환 트레이스 기록
  trace     SubagentStart/Stop      : agent_id·agent_type·소요 기록
  stop      Stop                    : 등급 L/XL 임무의 **최종 보고 턴**(chief §6 형식)에 게이트 산출물(판정: APPROVE) 없으면 차단(최대 2회). 중간 질문·승인 요청 턴은 통과
  intake    UserPromptSubmit        : chief §2 접수 리마인드 / 진행 중 임무 알림 (additionalContext)
  banner    SessionStart            : 하네스 베이스 한 줄 알림
  mission   open|close|status|reset|clear : ~/.claude/cache/chief/<cwd해시>/mission.json 계약 (reset = 차단 카운터 0)
            jr <확정 등급> <주관 팀> [협업 팀,…] | jr skip|change "…" : 합동 검토 기록 · ledger [--days N] : 임무 원장 표
  roster    [--all|--global]        : 트레이스에서 편성표(markdown) 생성 — chief §6 보고에 붙인다. --global 은 모든 디렉터리 합산
  baseline                          : ~/.claude/projects/*.jsonl 의 subagent_type·model 집계(검토 기준선)
  feedback  add|resolve|list|summary : ~/ju-harness-public/feedback.jsonl 외부 학습 루프 — 같은 팀·유형 2회↑ 는 세션 배너에 뜬다

상태 파일(모두 0600):
  JU_STATE_DIR (기본 ~/.claude/cache/chief)/<cwd해시>/mission.json
  JU_TRACE_DIR (기본 ~/.claude/work-log/trace)/<cwd해시>.jsonl
환경 변수:
  JU_ENFORCE_DISABLED=1   모든 훅 무동작(허용)
  JU_ENFORCE_STRICT=0     임무 미기록 상태의 fork/general-purpose 소환을 거부하지 않음(기본 1 = 거부)
  JU_BUDGET_AGENTS=80     세션당 Agent 소환 상한
  JU_BUDGET_FABLE=25      세션당 fable 소환 상한
  JU_FABLE_CONCURRENT=2   실장 외 fable 동시 상주 상한(실장 포함 3)
  JU_GATE_BLOCK_MAX=2     Stop 차단 최대 횟수(그 뒤 허용하고 기록)
  JU_GATE_REQUIRE_ORACLE=1 / JU_GATE_REQUIRE_LOOPSTATE=1   L/XL 종료에 오라클 결과 파일·loop_state.json 요구(0 이면 끔)
  JU_DEPRECATED_AGENT_PREFIXES=legacy-agent-   구 편제 역할 파일 접두사(쉼표 구분) — 등록돼 있어도 소환 거부
 
  JU_BRIEF_MAX=6000 / JU_BRIEF_MODE=shadow     소환 브리프 글자 상한. shadow=경고·기록만, enforce=거부(그림자 모드로 먼저 실측)
  JU_INTAKE_BACKOFF=1     접수·임무 알림을 세션 안 1·2·4·8…번째 입력에만 주입(0 이면 매번)
  JU_REQUIRE_RETURN=1     최종 보고 때 이 임무에서 반환 안 된 팀원이 있으면 1회 막고 '미반환 N명' 명시 요구(0 이면 끔)
  JU_REQUIRE_JR=1 / JU_JR_BLOCK_MAX=1   합동 검토 차단(L·XL+팀 2개↑ 또는 jr 선언 임무만, 1회) · JU_LEDGER · JU_LEDGER_DISABLED=1   임무 원장(libs/ju_ledger.py)
표준 출력은 훅 JSON만 쓴다. 진단은 stderr.
"""
import datetime as _dt
import glob
import hashlib
import json
import os
import re
import sys

try:   # 호칭·실장 이름 설정
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ju_persona import P as _PERSONA, josa as J
except Exception:
    J = lambda w, pair: w + pair.split("/")[0]
    _PERSONA = {"user_title": "사용자님", "lead_name_ko": "실장"}
UT, LN = _PERSONA.get("user_title", "사용자님"), _PERSONA.get("lead_name_ko", "실장")


HOME = os.path.expanduser("~")
JU = os.environ.get("JU_HARNESS_DIR") or os.path.join(HOME, "ju-harness-public")
STATE_DIR = os.environ.get("JU_STATE_DIR") or os.path.join(HOME, ".claude", "cache", "chief")
TRACE_DIR = os.environ.get("JU_TRACE_DIR") or os.path.join(HOME, ".claude", "work-log", "trace")
AGENTS_DIRS = [os.path.join(HOME, ".claude", "agents"), os.path.join(JU, "agents")]
BUILTIN_READONLY = {"Explore", "Plan", "claude-code-guide", "statusline-setup"}   # 항상 허용(읽기 전용·내장)
UNTYPED = {"fork", "general-purpose", "claude", ""}                                  # 역할 파일 없는 소환
DEPRECATED_PREFIXES = tuple(x for x in os.environ.get("JU_DEPRECATED_AGENT_PREFIXES", "legacy-agent-").split(",") if x)  # 구 편제 역할 파일(등록돼 있어도 거부)
GRADES = ("S", "M", "L", "XL")
VERDICTS = ("APPROVE", "REQUEST_CHANGES", "UNVERIFIED", "NA", "HOLD")   # HOLD = 보류(설계만 끝나고 구현 대기 등) — 임무 종료 판정이지 게이트 판정이 아니다


JR_MARK = "[합동 검토 의견서]"
# 되돌리기 어려운 영역 — M 이하라도 접수 문장·임무 폴더 이름에 걸리면 합동 검토를 제안한다.
# 차단하지 않는다(조건 충족으로만 센다 → 원장 '미실시'). 차단하려면 `mission.sh jr require "사유"` 또는 open 끝에 jr. 끄기 JU_JR_HINT=0
JR_SENSITIVE = {
    "급여": r"급여|임금|월급|상여|퇴직금|수당|원천세|원천징수|4대\s?보험|연말정산|payroll|salary",
    "정산": r"정산|월마감|마감\s?(해제|취소|처리)|미수금|세금계산서|청구|이월",
    "운영 데이터": r"운영\s?(DB|디비|데이터|서버\s?데이터)|백필|마이그레이션|일괄\s?(수정|삭제|변경|등록)|대량\s?(수정|삭제)",
    "외부 제출": r"외부\s?제출|제출|신고|공시|입찰|투자자|IR\b|지원사업\s?신청",
    "개인정보": r"주민(등록)?번호|개인정보",
}
JR_SLUG_RE = re.compile(r"(^|[-_/])(pay|payroll|salary|bil|settle|tax|prod-?db|backfill)([-_/]|$)")   # 합동 검토 의견서 소환 브리프의 첫 줄 표지(skills/chief/references/joint-review.md)


def ledger():
    """임무 원장 모듈(libs/ju_ledger.py). 없거나 깨졌으면 None — 원장 없이도 집행은 돈다."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ju_ledger
        return ju_ledger
    except Exception:
        return None


# ---------- 공통 ----------
def now():
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def disabled():
    return os.environ.get("JU_ENFORCE_DISABLED") == "1"


def read_stdin_json():
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception as e:  # 깨진 입력은 허용 쪽으로
        sys.stderr.write(f"[ju_enforce] stdin JSON 파싱 실패: {e}\n")
        return {}


def cwd_key(cwd):
    cwd = os.path.realpath(cwd or os.getcwd())
    return hashlib.sha1(cwd.encode()).hexdigest()[:12]


def mission_path(cwd):
    return os.path.join(STATE_DIR, cwd_key(cwd), "mission.json")


def parked_dir(cwd):
    """동시 임무: 같은 cwd 에서 새 임무를 열면 앞 임무를 여기로 보류한다. 훅은 mission.json(활성)만 본다."""
    return os.path.join(STATE_DIR, cwd_key(cwd), "parked")


def parked_list(cwd):
    out_ = []
    for f in sorted(glob.glob(os.path.join(parked_dir(cwd), "*.json"))):
        m = read_json(f)
        if m and m.get("status") == "open":
            out_.append((f, m))
    return out_


def _mid():
    # 초 단위만 쓰면 같은 초에 연 임무끼리 ID 가 겹쳐 보류 파일을 덮어쓴다 — 무작위 4자리를 붙인다
    return _dt.datetime.now().strftime("%m%d-%H%M%S") + "-" + os.urandom(2).hex()


def _park(cwd, m):
    """보류 목록에 넣는다 — 같은 ID 파일이 있으면 새 ID 를 받아 덮어쓰지 않는다."""
    secure_mkdir(parked_dir(cwd))
    if not m.get("mid"):
        m["mid"] = _mid()
    while os.path.exists(os.path.join(parked_dir(cwd), m["mid"] + ".json")):
        m["mid"] = _mid()
    write_json(os.path.join(parked_dir(cwd), m["mid"] + ".json"), m)
    return m["mid"]


def mission_match(m, sel):
    """close·switch 대상 고르기 — 임무 ID·실행 디렉터리(D) 전체 또는 끝부분이 같으면 같은 임무."""
    if not m or not sel:
        return False
    if sel == m.get("mid"):
        return True
    D = os.path.realpath(m.get("D") or "")
    s_ = os.path.realpath(os.path.expanduser(sel)) if (sel.startswith(("/", "~", ".")) or os.path.exists(sel)) else sel.rstrip("/")
    return D == s_ or (not s_.startswith("/") and D.endswith("/" + s_))


def trace_path(cwd):
    return os.path.join(TRACE_DIR, cwd_key(cwd) + ".jsonl")


def secure_mkdir(p):
    os.makedirs(p, mode=0o700, exist_ok=True)
    try:
        os.chmod(p, 0o700)
    except OSError:
        pass


def write_json(path, data):
    secure_mkdir(os.path.dirname(path))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def append_trace(cwd, rec):
    p = trace_path(cwd)
    secure_mkdir(os.path.dirname(p))
    rec = {"ts": now(), **rec}
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass


def read_trace(cwd):
    p = trace_path(cwd)
    out = []
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def registered_agents():
    """역할 파일 이름 → model (없으면 None)."""
    reg = {}
    for d in AGENTS_DIRS:
        for f in glob.glob(os.path.join(d, "*.md")):
            name = os.path.basename(f)[:-3]
            if name in reg:
                continue
            model = None
            try:
                with open(f, encoding="utf-8") as fh:
                    head = fh.read(4000)
                m = re.search(r"^model:\s*([a-zA-Z0-9._-]+)", head, re.M)
                if m:
                    model = m.group(1)
            except Exception:
                pass
            reg[name] = model
    return reg


def mission_load(cwd):
    m = read_json(mission_path(cwd))
    if not m:
        return None
    # 24시간 지난 open 임무는 무시(세션이 바뀌었을 가능성) — 지우지는 않는다
    try:
        opened = _dt.datetime.fromisoformat(m.get("opened_at"))
        if m.get("status") == "open" and (_dt.datetime.now().astimezone() - opened).total_seconds() > 86400:
            m["_stale"] = True
    except Exception:
        pass
    return m


def out(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


# ---------- 반환 분류·토큰 ----------
RET_DONE_MARKERS = ("판정:", "산출물", "완료", "결과", "보고", "요약", "결론", "PASS", "FAIL", "APPROVE", "REQUEST_CHANGES")
RET_INPUT_MARKERS = ("【입력 필요】", "입력 필요", "확인 필요", "결정 필요", "승인 필요", "질문:",
                     "소환 대행 요청", "미수거 크루")   # 클라우드 대체 경로(execution-modes.md '클라우드 실행기 제약') — 실장 조치가 남은 반환


FUTURE_RE = re.compile(r"(겠습니다|겠음|겠어요|할 예정|하려 합니다)")
ACK_ONLY_RE = re.compile(r"(네|넵|예)?[,.\s]*(확인|접수|숙지|이해|파악|알겠)(했|하였)?(습니다|어요|음|다)?[.!]?")
PAST_RE = re.compile(r"(?<!확인)(?<!접수)(했습니다|했으며|했고|했음|하였습니다|됐습니다|됐으며|됐고|되었습니다|썼습니다|마쳤|완료했|통과했|통과한|저장했)")
RESULT_RE = re.compile(r"(했습니다|했으며|했고|했음|하였습니다|됐습니다|됐으며|됐고|되었습니다|었습니다|였습니다|썼습니다|마쳤|완료(했|됨|:)|"
                       r"통과(했|함|됨|\)|\.|,|$)|결과:\s*\S|판정:\s*\S|\b(PASS|FAIL)\b(?!\s*여부)|APPROVE|REQUEST_CHANGES)")
ACK_RE = re.compile(r"(확인했|알겠|진행하겠|시작하겠|착수하겠|살펴보겠|작업하겠|맡겠|볼게요|하겠습니다\.?$)")
EVIDENCE_RE = re.compile(r"(_workspace/|[\w./-]+\.(md|json|ts|tsx|py|sh|csv|xlsx|html)\b|\d)")
NEG_RE = re.compile(r"(없음|없습니다|없다|불필요|해당 없)")


def classify_return(text):
    """팀원 반환문을 done(실질 산출) / input(입력·결정 필요) / ack(형식 응답·빈 반환)으로 나눈다. 결정론 — LLM 없음.
    ack 는 좁게 본다: 40자 미만이면서 근거(파일 경로·_workspace·숫자)가 없거나, 200자 미만에
    '확인했습니다·진행하겠습니다' 류 문구만 있고 근거가 없을 때. 역할 파일 형식의 짧은 요약('논문 12편 — _workspace/01.md')은 done."""
    t = (text or "").strip()
    for k in RET_INPUT_MARKERS:
        i = t.find(k)
        if i >= 0 and not NEG_RE.search(t[i:i + len(k) + 12]):   # '확인 필요 사항은 없습니다' 는 입력 요청이 아니다(L4)
            return "input"
    has_ev = bool(EVIDENCE_RE.search(t)) or any(k in t for k in ("판정:", "APPROVE", "REQUEST_CHANGES", "UNVERIFIED", "PASS", "FAIL"))   # 판정 단문도 실질
    if not t or (len(t) < 40 and not has_ev):
        return "ack"
    # 착수·예정 응답은 숫자·경로·PASS 낱말이 있어도 산출이 아니다. 사례별 땜질 대신 원리로 판정한다:
    # ① '확인했습니다·접수했습니다' 같은 수신 표현을 걷어내고 ② 실제 결과 진술(했·됐·통과했·결과:·판정:·PASS)이 하나라도 남으면 완료,
    # ③ 결과 진술 없이 예정 어미(겠습니다·할 예정)만 있으면 무산출.
    if len(t) < 200 and FUTURE_RE.search(t):
        # 문장 단위로 본다: 예정 문장 안의 PASS·결과 낱말은 결과가 아니고(과거형 동사만 인정),
        # 수신 표현은 그 문장이 통째로 수신 인사일 때만 뺀다('통과한 것을 확인했습니다' 는 결과)
        sents = [x.strip() for x in re.split(r"(?<=[.!?。])\s+|\n+", t) if x.strip()]
        def is_result(x):
            if ACK_ONLY_RE.fullmatch(x):
                return False
            return bool(PAST_RE.search(x)) if FUTURE_RE.search(x) else bool(RESULT_RE.search(x) or PAST_RE.search(x))
        if not any(is_result(x) for x in sents):
            return "ack"
    return "done"


def transcript_tokens(path):
    """서브에이전트 기록(jsonl)의 usage 합계 — 입력·캐시·출력. 읽지 못하면 None."""
    if not path or not os.path.exists(path):
        return None
    tot = {"in": 0, "cache_read": 0, "cache_write": 0, "out": 0}
    seen = set()
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                msg = r.get("message") if isinstance(r.get("message"), dict) else {}
                u = msg.get("usage")
                if not u:
                    continue
                mid = msg.get("id") or r.get("uuid")
                if mid in seen:          # 같은 응답이 여러 줄(도구 블록별)로 나뉘어 기록되는 경우 중복 집계 방지
                    continue
                seen.add(mid)
                tot["in"] += int(u.get("input_tokens") or 0)
                tot["cache_read"] += int(u.get("cache_read_input_tokens") or 0)
                tot["cache_write"] += int(u.get("cache_creation_input_tokens") or 0)
                tot["out"] += int(u.get("output_tokens") or 0)
    except Exception:
        return None
    return tot


def backoff_due(key, session):
    """세션 안에서 key 알림을 1·2·4·8…번째 호출에만 true. key 가 바뀌면(새 임무) 다시 1부터. 끄기 JU_INTAKE_BACKOFF=0"""
    if os.environ.get("JU_INTAKE_BACKOFF", "1") == "0":
        return True
    p = os.path.join(STATE_DIR, "intake-" + hashlib.sha1((session or "-").encode()).hexdigest()[:12] + ".json")
    st = read_json(p) or {}
    if st.get("key") != key:
        st = {"key": key, "n": 0}
    st["n"] = int(st.get("n", 0)) + 1
    n = st["n"]
    try:
        write_json(p, st)
    except Exception:
        return True
    return n & (n - 1) == 0      # 1,2,4,8,16…


# ---------- 되돌리기 어려운 영역 힌트 ----------
def _hint_path(session):
    return os.path.join(STATE_DIR, "jr-hint-" + hashlib.sha1((session or "-").encode()).hexdigest()[:12] + ".json")


def sensitive_cats(text):
    return [k for k, rx in JR_SENSITIVE.items() if re.search(rx, text or "", re.I)]


def save_sensitive_hint(session, prompt):
    """접수 문장에서 민감 영역 분류만 남긴다(문장 원문은 저장하지 않는다). 20자 미만·명령은 건너뛴다."""
    if os.environ.get("JU_JR_HINT") == "0" or len(prompt or "") < 20:
        return
    cats = sensitive_cats(prompt)
    if cats:
        try:
            secure_mkdir(STATE_DIR)
            write_json(_hint_path(session), {"at": now(), "cats": cats})
        except Exception:
            pass


def sensitive_hint(session, D):
    """mission open 때: 최근 6시간 접수 문장 분류 + 임무 폴더 이름(pay·bil 등). 끄기 JU_JR_HINT=0"""
    if os.environ.get("JU_JR_HINT") == "0":
        return []
    cats = []
    h = read_json(_hint_path(session)) or {}
    t = _dt.datetime.fromisoformat(h["at"]) if h.get("at") else None
    if t and (_dt.datetime.now(t.tzinfo) - t).total_seconds() < 6 * 3600:
        cats += h.get("cats") or []
    base = os.path.basename((D or "").rstrip("/")).lower()
    if JR_SLUG_RE.search(base) or JR_SLUG_RE.search(os.path.basename(os.path.dirname((D or "").rstrip("/"))).lower()):
        cats.append("임무 이름")
    return list(dict.fromkeys(cats))


# ---------- mission ----------
def _promote_parked(cwd):
    """활성 임무가 끝나면 가장 최근 보류 임무를 활성으로 올린다."""
    pl = parked_list(cwd)
    if not pl:
        return
    f, m_ = pl[-1]
    write_json(mission_path(cwd), m_)
    os.remove(f)
    print(f"[mission] 보류 임무를 활성으로 올렸다 → ID {m_.get('mid')} · {m_.get('grade')} · {m_.get('team') or '-'} (남은 보류 {len(pl) - 1})")


def cmd_mission(argv):
    cwd = os.getcwd()
    sub = argv[0] if argv else "status"
    p = mission_path(cwd)
    if sub == "open":
        if len(argv) < 3:
            sys.stderr.write("usage: mission open <D(실행 디렉터리)> <S|M|L|XL(가등급)> [팀[,팀…]] [gate=required|optional|none|detail] [repo=<경로>[,<경로>]] [jr] [direct] [lite]\n")
            return 2
        D, grade = os.path.abspath(os.path.expanduser(argv[1])), argv[2].upper()
        FLAGS = ("direct", "lite", "jr")
        team = argv[3] if len(argv) > 3 and "=" not in argv[3] and argv[3] not in FLAGS else ""
        lite = "lite" in argv[3:]
        if not team and any("=" not in a and a not in FLAGS for a in argv[4:]):
            print("[mission] 경고: 팀 칸이 비었다 — 팀 이름은 등급 바로 뒤(넷째 자리)에 쓴다: open <D> <가등급> <팀[,팀…]> [repo=…] [jr]. 지금 기록은 팀 없음으로 열린다.")
        if lite and grade != "M":   # 경량 경로: 비용 관문 Q1~Q4 중 하나라도 '아니오'인 M 만 — L/XL 바닥선은 그대로
            sys.stderr.write("lite(팀장 생략 경량 경로)는 등급 M 에만 쓴다 — L/XL 은 팀장·검증 바닥선 유지\n")
            return 2
        gate, repo_spec = None, ""
        for a in argv[3:]:
            if a.startswith("gate="):
                gate = a.split("=", 1)[1]
                gate = {"v1": "detail", "v2": "required"}.get(gate, gate)   # 옛 값도 받는다
            elif a.startswith("repo="):
                repo_spec = a.split("=", 1)[1]
        if grade not in GRADES:
            sys.stderr.write(f"등급은 {GRADES} 중 하나\n")
            return 2
        gate_default = gate is None
        if gate is None:
            gate = "required" if grade in ("L", "XL") else "optional"
        L_ = ledger()
        teams = L_.parse_teams(team) if L_ else []
        direct = "direct" in argv[3:]
        # 합동 검토: 여는 조건 = 가등급 L·XL / 두 영역 이상 / (실장 판단) 방향 갈림·되돌리기 어려움 → `jr` 표지.
        # 차단은 가등급 L·XL 전체(단일 팀 포함)와 실장이 jr 로 스스로 선언한 임무만(근거: skills/chief/references/joint-review.md §6)
        # 되돌리기 어려운 영역(급여·정산·운영 데이터·외부 제출·개인정보)은 M 이하라도 조건 충족(제안)으로 센다 — 차단은 jr 선언·jr require 만.
        jr_flag = "jr" in argv[3:]
        sid0 = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("JU_SESSION_ID") or ""
        jr_suggest = [] if (direct or jr_flag or grade in ("L", "XL")) else sensitive_hint(sid0, D)
        jr_due = not direct and not lite and (grade in ("L", "XL") or len(teams) >= 2 or jr_flag) or bool(jr_suggest)
        jr_required = not direct and (grade in ("L", "XL") or jr_flag)
        repos = L_.resolve_repos(repo_spec, D, cwd) if L_ else []
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("JU_SESSION_ID") or ""
        m = {"D": D, "grade": grade, "grade_provisional": grade, "team": team, "teams": teams, "gate": gate, "gate_default": gate_default,
             "status": "open", "opened_at": now(), "cwd": os.path.realpath(cwd), "blocks": 0, "direct": direct, "lite": lite,
             "jr_due": jr_due, "jr_required": jr_required, "repos": repos, "session_ids": [sid] if sid else []}
        if jr_suggest:
            m["jr_suggest"] = jr_suggest
        m["mid"] = _mid()
        prev = read_json(p)
        if prev and prev.get("status") == "open":
            prev_l = mission_load(cwd) or prev
            if prev_l.get("_stale"):   # 24시간 지난 열린 임무는 보류하지 않고 보관
                os.replace(p, p.replace("mission.json", f"mission-{_mid()}-stale.json"))
            elif os.path.realpath(prev.get("D") or "") == D:
                print(f"[mission] 같은 D 의 열린 임무를 새 기록으로 바꾼다(이전 등급 {prev.get('grade')}) — 이어서 하는 회차면 open 대신 그대로 진행해도 된다")
            else:
                _park(cwd, prev)
                n = len(parked_list(cwd)) + 1
                print(f"[mission] 동시 임무 {n}개 — 앞 임무(ID {prev['mid']} · {prev.get('grade')} · {prev.get('team') or '-'} · D=…/{os.path.basename(prev.get('D') or '')})는 보류 목록으로 옮겼다. "
                      f"훅(게이트·팀장 확인)은 활성 임무 하나만 본다. 닫기: `mission.sh close <ID|D> <판정> [사유]` · 전환: `mission.sh switch <ID|D>` · 목록: `mission.sh list`")
        write_json(p, m)
        append_trace(cwd, {"event": "mission_open", "D": D, "grade": grade, "team": team, "gate": gate, "lite": lite,
                           "jr_due": jr_due, "jr_required": jr_required})
        print(f"[mission] open · ID {m['mid']} · 등급 {grade} · 게이트 {gate} · 팀 {team or '-'} · D={D}" + (" · 경량(팀장 생략, 크루 직접 소환)" if lite else ""))
        print("[mission] 원장 저장소: " + (", ".join(f"{r['path']}@{(r.get('head') or '?')[:8]}" for r in repos) if repos else "미식별 — 코드 줄 수를 세려면 repo=<경로>"))
        if L_:   # 저장소 원장 'open' 행 — 컨테이너가 사라져도 연 기록은 커밋으로 남는다
            try:
                L_.export(m, "open")
            except Exception as e:
                sys.stderr.write(f"[원장] 저장소 기록 실패(임무는 열림): {e}\n")
        if jr_suggest:
            print(f"[합동 검토 제안] 되돌리기 어려운 영역({', '.join(jr_suggest)})으로 보인다 — 가등급 {grade} 라도 배정 전에 합동 검토를 권한다. "
                  f"열기로 하면 `mission.sh jr require \"사유\"`(차단 대상으로 전환) 뒤 의견서 절차, 열지 않으면 `mission.sh jr skip \"사유\"`. "
                  f"아무것도 안 하면 원장에 '미실시'로 남는다.")
        elif jr_due:
            print(f"[합동 검토] 여는 조건 충족({'L·XL' if grade in ('L', 'XL') else ''}{' · 팀 ' + str(len(teams)) if len(teams) >= 2 else ''}{' · jr 선언' if jr_flag else ''}) — "
                  f"관련 팀장 2~4명 + 찰리(+코드·아키텍처면 샘)에게 브리프 첫 줄 `{JR_MARK}` 로 병렬 의견서(1인 1,500자) → "
                  f"합의안 `_workspace/00_joint_review.md` → `mission.sh jr <확정 등급> <주관 팀> [협업 팀,…]` → 배정. "
                  f"절차 skills/chief/references/joint-review.md" + (" · 기록 없이 최종 보고하면 1회 막힌다" if jr_required else " · 미실시는 원장에 남는다"))
        if "harness" not in D.replace("\\", "/"):
            print(f"[mission] 참고: D 는 팀 실행 디렉터리(예: {D}/docs/harness/<팀>/<slug>)가 정확하다. 저장소 루트를 넘긴 경우에도 게이트 파일은 docs/harness/**/_workspace/ 아래에서 찾는다.")
        return 0
    if sub == "jr":
        return cmd_jr(cwd, p, argv[1:])
    if sub == "ledger":
        L_ = ledger()
        return L_.main(["show"] + argv[1:]) if L_ else 1
    if sub == "close":
        # 인자 순서 자유: close <판정> [사유] · close <ID|D> <판정> [사유] · close <판정> <ID|D> [사유]
        #  선택자는 판정 앞 첫 인자 또는 --mission <ID|D> 만. 판정 뒤 인자는 모두 사유다
        rest = list(argv[1:])
        active = read_json(p)
        cands = ([(p, active)] if active else []) + parked_list(cwd)
        sel = None
        if "--mission" in rest:
            i = rest.index("--mission")
            if i + 1 >= len(rest):
                sys.stderr.write("[mission] --mission 뒤에 임무 ID 또는 D 를 적는다\n"); return 2
            sel = rest[i + 1]; del rest[i:i + 2]
        verdict_i = next((i for i, a in enumerate(rest[:2]) if a.upper() in VERDICTS), None)
        if verdict_i == 1 and sel is None:
            sel = rest.pop(0)
        elif verdict_i is None and rest:
            sys.stderr.write(f"[mission] 판정을 못 찾았다: {rest[:2]} — 사용법: close <판정> [사유] | close <임무ID|D> <판정> [사유] (판정 {'/'.join(VERDICTS)}). 열린 임무: mission.sh list\n")
            return 2
        result = (rest[0].upper() if rest else "NA")
        note = " ".join(rest[1:]).strip()   # 공백만인 사유는 없는 것으로
        if sel:
            hit = [c for c in cands if mission_match(c[1], sel)]
            if not hit:
                sys.stderr.write(f"[mission] '{sel}' 에 맞는 열린 임무가 없다 — mission.sh list 로 ID 를 확인\n")
                return 2
            if len(hit) > 1:
                sys.stderr.write(f"[mission] '{sel}' 에 맞는 임무가 {len(hit)}개 — 임무 ID 로 지정한다(mission.sh list)\n")
                return 2
            mp, m = hit[0]
        else:
            if len([c for c in cands if c[1].get("status") == "open"]) > 1:
                print(f"[mission] 열린 임무가 여럿이라 활성 임무(ID {(active or {}).get('mid', '-')})를 닫는다 — 다른 임무는 close <ID|D> <판정>")
            mp, m = p, active
        if not m:
            print("[mission] 열린 임무 없음")
            return 0
        p = mp
        if result == "HOLD" and not note:
            sys.stderr.write("HOLD(보류)로 닫을 때는 무엇이 남았고 어디에 적었는지 사유가 필요하다: mission close HOLD \"설계 끝·구현 대기 — NOW.md H-9\"\n")
            return 2
        if m.get("grade") in ("L", "XL") and result != "APPROVE" and not note:
            sys.stderr.write("등급 L/XL 임무를 APPROVE 아닌 판정으로 닫을 때는 사유가 필요하다: mission close UNVERIFIED \"사유\"\n")
            return 2
        if m.get("status") == "closed":   # 이미 닫힌 임무를 다시 닫으면 원장에 같은 임무가 두 줄로 쌓인다 — 아무것도 하지 않는다
            print(f"[mission] 이미 닫힌 임무(판정 {m.get('gate_result')}) — 다시 닫지 않는다. 새 임무는 open 부터")
            return 0
        m.update({"status": "closed", "closed_at": now(), "gate_result": result, "note": note})
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("JU_SESSION_ID") or ""
        if sid and sid not in (m.get("session_ids") or []):
            m["session_ids"] = (m.get("session_ids") or []) + [sid]
        write_json(p, m)
        append_trace(cwd, {"event": "mission_close", "grade": m.get("grade"), "gate_result": result, "note": note})
        # 임무 원장 한 줄 — 실패해도 닫기는 그대로
        try:
            L_ = ledger()
            if L_ and os.environ.get("JU_LEDGER_DISABLED") != "1":
                row = L_.build_row(m, read_trace(cwd))
                L_.append(row)
                print(L_.one_line(row))
                w = L_.export(row, "closed")
                if w:
                    print(f"[원장] 저장소 원장에도 기록: {', '.join(os.path.join(x, L_.REPO_DIR) for x in w)} — 다음 커밋이나 인계 커밋에 함께 올린다")
        except Exception as e:
            sys.stderr.write(f"[원장] 기록 실패(임무는 닫힘): {e}\n")
        print(f"[mission] closed · 판정 {result}" + (f" · 사유: {note}" if note else "") +
              (" · 보고에 'UNVERIFIED(사유)'를 명시할 것" if result == "UNVERIFIED" else "") +
              (" · 보류 — 남은 일을 작업 대장(NOW.md)에 적고, 재개는 새 임무로 open" if result == "HOLD" else ""))
        if p != mission_path(cwd):   # 보류 임무를 닫았으면 보류 파일은 보관으로 옮긴다
            os.replace(p, p[:-5] + "-closed.json")
        else:
            _promote_parked(cwd)
        return 0
    if sub == "agent-done":   # 끊긴 팀원 종료 수동 기록 — 확인한 뒤에만
        if len(argv) < 2:
            sys.stderr.write("usage: mission agent-done <agent_id> [사유]\n"); return 2
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("JU_SESSION_ID") or ""
        hit = [r for r in read_trace(cwd) if r.get("event") == "start" and r.get("agent_id") == argv[1]]
        if not hit:
            sys.stderr.write(f"[mission] 이 디렉터리 트레이스에 '{argv[1]}' 시작 기록이 없다\n"); return 2
        append_trace(cwd, {"event": "stop", "session_id": hit[-1].get("session_id") or sid, "agent_id": argv[1],
                           "agent_type": hit[-1].get("agent_type"), "manual": True, "note": " ".join(argv[2:])[:80]})
        print(f"[mission] {argv[1]}({hit[-1].get('agent_type')}) 종료를 수동 기록했다"); return 0
    if sub == "list":
        a = read_json(p)
        rows = ([("활성", a)] if a and a.get("status") == "open" else []) + [("보류", m_) for _, m_ in parked_list(cwd)]
        if not rows:
            print("[mission] 열린 임무 없음 (이 디렉터리)"); return 0
        for k, m_ in rows:
            print(f"{k}\tID {m_.get('mid', '-')}\t{m_.get('grade')}\t{m_.get('team') or '-'}\t{m_.get('opened_at', '')[:16]}\t{m_.get('D')}")
        return 0
    if sub == "switch":
        if len(argv) < 2:
            sys.stderr.write("usage: mission switch <임무ID|D>\n"); return 2
        hit = [(f, m_) for f, m_ in parked_list(cwd) if mission_match(m_, argv[1])]
        if not hit:
            sys.stderr.write(f"[mission] 보류 목록에 '{argv[1]}' 없음 — mission.sh list\n"); return 2
        if len(hit) > 1:
            sys.stderr.write(f"[mission] '{argv[1]}' 에 맞는 보류 임무가 {len(hit)}개 — 임무 ID 로 지정\n"); return 2
        f, m_ = hit[0]
        os.remove(f)                    # 대상부터 꺼내고(같은 ID 로 덮어써 지우는 사고 방지)
        a = read_json(p)
        if a and a.get("status") == "open":
            _park(cwd, a)
        write_json(p, m_)
        print(f"[mission] 활성 임무 전환 → ID {m_.get('mid')} · {m_.get('grade')} · {m_.get('team') or '-'}"); return 0
    if sub == "reset":   # 차단 카운터 0 (훅 수정 뒤 재무장)
        m = read_json(p)
        if not m:
            print("[mission] 없음"); return 0
        m["blocks"] = 0; m["lead_blocks"] = 0; m["jr_blocks"] = 0; m.pop("last_gate_check", None); write_json(p, m)
        print("[mission] blocks=0 — 게이트 차단이 다시 활성화됨"); return 0
    if sub == "clear":
        m = read_json(p)
        if m:
            arch = p.replace("mission.json", f"mission-{_dt.datetime.now().strftime('%Y%m%d-%H%M%S')}.json")
            os.replace(p, arch)
            print(f"[mission] 보관: {arch}")
        else:
            print("[mission] 없음")
        if len(argv) > 1 and argv[1] == "all":
            for f, m_ in parked_list(cwd):
                m_["status"] = "cleared"; write_json(f, m_)   # 상태를 바꿔야 parked_list 가 다시 읽지 않는다
                os.replace(f, f[:-5] + "-cleared.json")
        else:
            _promote_parked(cwd)
        return 0
    # status
    m = mission_load(cwd)
    if not m:
        print("[mission] 없음 (이 디렉터리)")
        return 0
    print(json.dumps(m, ensure_ascii=False, indent=2))
    return 0


def count_jr_spawns(m, cwd):
    """합동 검토 의견서 소환 수.
    트레이스는 훅 입력 cwd 별 파일이라 실장이 cd 한 뒤 `mission.sh jr` 를 부르면 파일이 갈린다 → 모든 트레이스에서 이 임무 세션(session_ids)·open 이후 기록을 센다. 시각은 문자열이 아니라 시각으로 비교한다."""
    sids = set(m.get("session_ids") or []) | {os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("JU_SESSION_ID") or ""}
    sids.discard("")
    try:
        t0 = _dt.datetime.fromisoformat(m.get("opened_at"))
    except Exception:
        t0 = None
    seen = set()
    mid, key = m.get("mid"), cwd_key(m.get("cwd") or cwd)
    for r in read_trace_all():
        if r.get("event") != "spawn" or not r.get("jr") or r.get("decision") != "allow":
            continue
        if r.get("mid") or mid:   # 임무 ID 가 있으면 ID 로만
            if r.get("mid") != mid:
                continue
        elif r.get("_cwd_key") != key or (sids and r.get("session_id") not in sids):
            continue          # ID 없는 옛 기록: 같은 cwd·같은 세션만
        try:
            if t0 and _dt.datetime.fromisoformat(r.get("ts")) < t0:
                continue
        except Exception:
            continue
        seen.add((r.get("ts"), r.get("subagent_type"), r.get("name"), r.get("_cwd_key")))
    return len(seen)


def cmd_jr(cwd, p, argv):
    """합동 검토 기록. jr <확정 등급> <주관 팀> [협업 팀,…] | jr skip "사유" | jr require "사유" | jr change "무엇이 왜" | jr status"""
    m = read_json(p)
    if not m or m.get("status") != "open":
        sys.stderr.write("[합동 검토] 열린 임무가 없다 — 먼저 `mission.sh open <D> <가등급> <팀…>`\n")
        return 2
    sub = argv[0] if argv else "status"
    if sub == "status":
        print(json.dumps({k: m.get(k) for k in ("grade_provisional", "grade", "jr_due", "jr_required", "jr", "jr_skip")}, ensure_ascii=False, indent=2))
        return 0
    if sub == "skip":
        reason = " ".join(argv[1:]).strip()
        if not reason:
            sys.stderr.write('[합동 검토] 생략 사유가 필요하다 — 예: mission.sh jr skip "앞 임무 합의안 재사용: <경로>"\n')
            return 2
        m["jr_skip"] = {"at": now(), "reason": reason}
        write_json(p, m)
        append_trace(cwd, {"event": "jr_skip", "reason": reason})
        print(f"[합동 검토] 생략 기록 · 사유: {reason} (원장·주간 점검에 '생략'으로 남는다)")
        return 0
    if sub == "require":   # 제안(민감 영역)·판단 조건을 차단 대상으로 올린다
        reason = " ".join(argv[1:]).strip()
        if not reason:
            sys.stderr.write('[합동 검토] 이유가 필요하다 — 예: mission.sh jr require "급여 지급 액션 변경"\n')
            return 2
        m["jr_required"] = True; m["jr_due"] = True; m["jr_require_reason"] = reason
        write_json(p, m)
        append_trace(cwd, {"event": "jr_require", "reason": reason})
        print(f"[합동 검토] 차단 대상으로 전환 · 이유: {reason} — 의견서 → 합의안 → `mission.sh jr <확정 등급> <주관 팀>` 없이 최종 보고하면 1회 막힌다")
        return 0
    if sub == "change":
        note = " ".join(argv[1:]).strip()
        if not m.get("jr") or not note:
            sys.stderr.write('[합동 검토] 합의(mission.sh jr <등급> <주관 팀>) 뒤에만, 무엇이 왜 바뀌었는지와 함께: mission.sh jr change "범위에 앱 저장소 추가 — 원인"\n')
            return 2
        m["jr"].setdefault("changes", []).append({"at": now(), "note": note})
        write_json(p, m)
        append_trace(cwd, {"event": "jr_change", "note": note})
        print(f"[합동 검토] 합의 뒤 방향 변경 {len(m['jr']['changes'])}건째 기록 — 원장의 '방향 변경' 칸에 남는다")
        return 0
    final = sub.upper()
    if final not in GRADES or len(argv) < 2:
        sys.stderr.write("usage: mission jr <확정 등급 S|M|L|XL> <주관 팀> [협업 팀,…] | jr skip \"사유\" | jr require \"사유\" | jr change \"내용\" | jr status\n")
        return 2
    prov = m.get("grade_provisional") or m.get("grade")
    if GRADES.index(final) < GRADES.index(m.get("grade") or prov):
        sys.stderr.write(f"[합동 검토] 확정 등급 {final} 이 현재 등급 {m.get('grade')} 보다 낮다 — 등급은 올리기만 한다(rules/task-grade-routing.md). "
                         f"하향이 맞다고 보면 {UT}께 선택지로 올린다.\n")
        return 2
    D = m.get("D") or cwd
    file_arg = next((a.split("=", 1)[1] for a in argv[2:] if a.startswith("file=")), "")
    rest = [a for a in argv[2:] if not a.startswith("file=")]
    if file_arg:
        jf = os.path.abspath(os.path.expanduser(file_arg))
    elif os.path.isdir(os.path.join(D, ".git")):
        sys.stderr.write(f"[합동 검토] 임무 D 가 저장소 루트({D})다 — 다른 임무의 옛 합의안으로 통과하지 않게, 이 임무 합의안 경로를 "
                         f"`file=<경로>` 로 준다(예: file={D}/docs/harness/chief/<slug>/_workspace/00_joint_review.md).\n")
        return 2
    else:
        jf = os.path.join(D, "_workspace", "00_joint_review.md")   # 이 임무 D 의 _workspace 만 본다(하위·다른 임무 폴더 탐색 금지)
    body = ""
    if os.path.isfile(jf):
        try:
            body = open(jf, encoding="utf-8").read()
        except Exception:
            body = ""
    if not body or "확정 등급" not in body or "주관" not in body:
        sys.stderr.write(f"[합동 검토] 합의안 `{jf}` 가 없거나 '확정 등급'·'주관' 줄이 없다 — "
                         f"skills/chief/references/joint-review.md §4 양식으로 먼저 쓴다.\n")
        return 2
    L_ = ledger()
    lead = (L_.parse_teams(argv[1]) or [argv[1]])[0] if L_ else argv[1]
    collab = [t for t in (L_.parse_teams(" ".join(rest)) if L_ else rest) if t != lead]
    opened = m.get("opened_at") or ""
    ops = count_jr_spawns(m, cwd)
    contract = os.path.isfile(os.path.join(os.path.dirname(jf), "00_contract.md"))
    old = m.get("jr") or {}   # 합의를 고쳐 다시 기록해도 첫 합의 시각과 방향 변경 이력은 남긴다
    m["jr"] = {**old, "at": old.get("at") or now(), "updated_at": now() if old else None, "grade_final": final, "lead": lead,
               "collab": collab, "file": jf, "opinions_traced": ops, "contract": contract}
    if not m["jr"].get("updated_at"):
        m["jr"].pop("updated_at", None)
    m["teams"] = [lead] + collab      # 합의가 정한 팀이 이후 팀장 확인(lead_check)의 기준이다
    if final in ("L", "XL") and m.get("lite"):
        m["lite"] = False             # 경량 경로는 M 전용 — L·XL 로 올리면 팀장·검증 바닥선으로 돌아간다
        print("[합동 검토] 확정 등급이 L·XL 이라 경량(lite) 표지를 해제했다 — 주관 팀장 소환이 필요하다.")
    if final != m.get("grade"):
        m["grade"] = final
        if m.get("gate_default", True):
            m["gate"] = "required" if final in ("L", "XL") else "optional"
    if len(set([lead] + collab)) >= 2 and final in ("L", "XL"):
        m["jr_required"] = True
    write_json(p, m)
    append_trace(cwd, {"event": "jr_consensus", "grade_provisional": prov, "grade": final, "lead": lead, "collab": collab,
                       "opinions_traced": ops, "contract": contract})
    print(f"[합동 검토] 합의 기록 · 가등급 {prov} → 확정 {final} · 주관 {lead} · 협업 {', '.join(collab) or '-'} · 의견서(트레이스) {ops}건 · 게이트 {m.get('gate')}")
    if collab and not contract:
        print("[합동 검토] 협업 팀이 있는데 계약 파일 `_workspace/00_contract.md` 가 없다 — 팀별 산출물 경로·형식·경계·인계 시점을 적고 배정한다(joint-review.md §5).")
    if final == "XL":
        print(f"[합동 검토] XL — 합의안을 {UT}께 올려 승인받은 뒤 착수한다(외부 제출도 같다).")
    return 0


# ---------- PreToolUse(Agent) ----------
def cmd_pretool():
    if disabled():
        return 0
    d = read_stdin_json()
    if d.get("tool_name") not in ("Agent", "Task"):
        return 0
    cwd = d.get("cwd") or os.getcwd()
    ti = d.get("tool_input") or {}
    stype = (ti.get("subagent_type") or "").strip()
    model_param = (ti.get("model") or "").strip()
    name = ti.get("name") or ""
    session = d.get("session_id", "")
    reg = registered_agents()
    resolved = model_param or (reg.get(stype) if stype in reg else None) or "inherit"
    m = mission_load(cwd)
    mission_open = bool(m and m.get("status") == "open" and not m.get("_stale"))
    grade = m.get("grade") if mission_open else None
    strict = os.environ.get("JU_ENFORCE_STRICT", "1") != "0"

    # 세션 집계
    tr = [r for r in read_trace(cwd) if r.get("session_id") == session]
    spawns = [r for r in tr if r.get("event") == "spawn"]
    fable_spawns = [r for r in spawns if r.get("model_resolved") == "fable"]
    # fable 동시 상주: start - stop (agent_type 기준, 역할 파일 model == fable)
    active = {}
    for r in tr:
        if r.get("event") == "start":
            active[r.get("agent_id")] = (r.get("agent_type"), r.get("ts"))
        elif r.get("event") == "stop":
            active.pop(r.get("agent_id"), None)
    # stale 정리: 사용 한도·컨테이너 재시작으로 끊긴 팀원은 stop 트레이스가 없다.
    #  경과 시간만으로 끝났다고 보지 않는다 — 마지막 도구 호출(ju_watch 하트비트)이 JU_FABLE_STALE_MIN(기본 30분) 넘게 없을 때만 제외
    #  하트비트(PreToolUse)는 긴 도구 실행·추론 중엔 갱신되지 않아 살아 있는 팀원도 빠질 수 있다 →
    #  자동 제외하지 않는다. 오래 활동이 없는 것은 거부문에 알리고, 실장이 확인한 뒤 `mission.sh agent-done <agent_id>` 로 종료 기록을 남긴다
    stale_min = int(os.environ.get("JU_FABLE_STALE_MIN", "30"))
    fable_types = ("chief-verifier-detail", "chief-verifier-final", "chief-strategist", *RENAMED_AGENTS)
    fable_all = [(aid, t, ts) for aid, (t, ts) in active.items() if reg.get(t) == "fable" or t in fable_types]
    fable_active = len(fable_all)
    fable_quiet = [aid for aid, t, ts in fable_all if not agent_alive(session, aid, ts, stale_min)]

    B_AGENTS = int(os.environ.get("JU_BUDGET_AGENTS", "80"))
    B_FABLE = int(os.environ.get("JU_BUDGET_FABLE", "25"))
    B_CONC = int(os.environ.get("JU_FABLE_CONCURRENT", "2"))

    deny = None
    ctx = []
    if stype in BUILTIN_READONLY:
        pass
    elif stype and stype.startswith(DEPRECATED_PREFIXES):
        deny = (f"[집행] 폐기된 역할 파일 '{stype}' — chief 편제로 대체됐다(chief-squad-leader · chief-verifier-detail/final · chief-strategist). "
                f"같은 자리의 chief-* 역할 파일로 소환할 것. 파일 정리는 {UT} 승인 뒤 `~/.claude/agents/` 에서. (JU_DEPRECATED_AGENT_PREFIXES)")
    elif stype in RENAMED_AGENTS and stype not in reg:
        deny = f"[집행] '{stype}' 는 이름이 바뀌었다 — '{RENAMED_AGENTS[stype]}' 로 소환할 것(세션 목록에 새 이름이 없으면 새 세션을 연다)."
    elif stype in UNTYPED or stype not in reg:
        kind = "역할 파일 없는 소환" if stype in UNTYPED else f"미등록 subagent_type '{stype}'"
        if mission_open and grade in ("L", "XL"):
            deny = (f"[집행] {kind}은 모델 고정·읽기 전용 제한이 풀린다. 등급 {grade} 임무 중에는 금지 — "
                    f"해당 팀 역할 파일(~/.claude/agents/<팀>-*.md)로 소환하고 model 매개변수를 명시할 것.")
        elif mission_open:
            ctx.append(f"[집행] {kind}: 등급 {grade}라 허용하지만 모델 고정·읽기 전용이 적용되지 않는다. 팀 역할 파일 소환을 권장.")
        elif strict:
            deny = (f"[집행] {kind}. 하네스는 모든 프로젝트의 베이스다 — 먼저 chief §2 접수: 등급을 매기고 "
                    f"`bash ~/ju-harness-public/scripts/mission.sh open <실행 디렉터리> <S|M|L|XL> <팀>` 으로 기록한 뒤, 팀 역할 파일로 소환한다. "
                    f"한 줄 질문·단순 조회(S)는 소환 없이 직접 처리. 읽기 전용 탐색은 Explore/Plan 을 쓴다.")
        else:
            ctx.append(f"[집행] {kind} (strict=0 허용)")
    else:
        if not model_param and mission_open:
            ctx.append(f"[집행] '{stype}' 소환에 model 매개변수가 없다(역할 파일 값 {reg.get(stype)} 적용 예상). org-model §3.2: 매개변수에 명시할 것.")

    if deny is None:
        if len(spawns) >= B_AGENTS:
            deny = f"[집행] 세션 소환 예산 초과({len(spawns)}/{B_AGENTS}). {UT}에게 상황을 보고하고 계속할지 묻는다. (JU_BUDGET_AGENTS)"
        elif resolved == "fable" and len(fable_spawns) >= B_FABLE:
            deny = f"[집행] fable 소환 예산 초과({len(fable_spawns)}/{B_FABLE}). 검증 게이트가 남았으면 UNVERIFIED로 보고. (JU_BUDGET_FABLE)"
        elif resolved == "fable" and fable_active >= B_CONC:
            deny = f"[집행] Fable 동시 상주 한도(실장 외 {B_CONC}) 초과 — 현재 {fable_active}개 활동 중. 앞 fable 팀원이 끝난 뒤 소환한다." + (f" 이 중 {len(fable_quiet)}개는 종료 기록이 없고 {stale_min}분 넘게 도구 호출이 없다({', '.join(fable_quiet[:3])}) — 사용 한도·재시작으로 끊긴 것이 확실하면(완료 알림 없음·결과 파일 없음 확인) `mission.sh agent-done <agent_id>` 로 종료를 기록한 뒤 다시 소환한다." if fable_quiet else "")

    # 팀장 병렬 기본값: 같은 저장소를 고치는 팀장은 한 번에 1명(차례로),
    #  저장소가 다르거나 조사·문서 팀장은 2명까지. 저장소 판별은 실장 몫이라 막지 않고 알린다(합동 검토 의견서는 제외)
    if deny is None and LEAD_RE.match(stype or "") and JR_MARK not in (ti.get("prompt") or "")[:300]:
        leads_on = sorted({t for t, _ in active.values() if LEAD_RE.match(t or "")})
        if leads_on:
            ctx.append(f"[팀장 병렬] 이미 활동 중인 팀장: {', '.join(leads_on)}. 기본값 — 같은 저장소를 고치는 팀장은 한 번에 1명(앞 팀장이 끝난 뒤 소환), "
                       f"저장소가 다르거나 조사·문서 팀장이면 2명까지" + (" — 지금 소환하면 3명째다. 앞 팀장이 끝난 뒤 소환한다" if len(leads_on) >= 2 else "") +
                       ". 근거: 같은 저장소 동시 팀장에서 편성표 덮어쓰기·e2e 충돌·커밋 amend, 사용 한도에 팀장 2명 동시 중단(execution-modes ④).")

    # 브리프 상한: 앞 단계 결과를 통째로 붙이지 말고 경로로 참조한다. 기본은 그림자 모드(경고·기록만)
    brief_len = len(ti.get("prompt") or "")
    B_BRIEF = int(os.environ.get("JU_BRIEF_MAX", "6000"))
    if deny is None and stype not in BUILTIN_READONLY and brief_len > B_BRIEF:
        msg = (f"[브리프 상한] {brief_len}자 > {B_BRIEF}자. 앞 단계 산출물은 전문 대신 `_workspace/<파일>` 경로로 참조하고, "
               f"인용은 건당 800자 이내, '이미 넘긴 것 N건' 한 줄로 요약한다(skills/chief/references/lead-staffing.md §브리프).")
        if os.environ.get("JU_BRIEF_MODE", "shadow") == "enforce":
            deny = msg
        else:
            ctx.append(msg)

    rec = {"event": "spawn", "session_id": session, "subagent_type": stype, "name": name,
           "model_param": model_param, "model_resolved": resolved, "registered": stype in reg or stype in BUILTIN_READONLY,
           "grade": grade, "decision": "deny" if deny else "allow", "brief_chars": brief_len,
           "brief_over": brief_len > B_BRIEF and stype not in BUILTIN_READONLY}
    if mission_open and m.get("mid"):
        rec["mid"] = m["mid"]     # 임무 ID — 동시 임무에서 의견서·소환을 임무별로 센다
    if JR_MARK in (ti.get("prompt") or "")[:300]:
        rec["jr"] = True          # 합동 검토 의견서 소환 — 팀장 소환으로 세지 않고, 원장이 의견서 비용을 따로 센다
    append_trace(cwd, rec)
    hso = {"hookEventName": "PreToolUse"}
    if deny:
        hso.update({"permissionDecision": "deny", "permissionDecisionReason": deny})
    else:
        hso.update({"permissionDecision": "allow", "permissionDecisionReason": "ju_enforce"})
        if ctx:
            hso["additionalContext"] = " ".join(ctx)
    out({"hookSpecificOutput": hso})
    return 0


# ---------- SubagentStart / SubagentStop ----------
def _who(t):
    n = nick(t)
    return f"{n}({t})" if n else (t or "팀원")


def _fmt_dur(s):
    return f"{s // 60}분 {s % 60}초" if s >= 60 else f"{s}초"


def _progress(msg):
    # 진행 표시(rules/progress-display.md) — 사용자 메시지 창에 한 줄. 끄기 JU_PROGRESS_MSG=0
    if os.environ.get("JU_PROGRESS_MSG", "1") != "0":
        out({"systemMessage": msg})


def cmd_trace():
    if disabled():
        return 0
    d = read_stdin_json()
    ev = d.get("hook_event_name", "")
    cwd = d.get("cwd") or os.getcwd()
    rec = {"session_id": d.get("session_id", ""), "agent_id": d.get("agent_id", ""), "agent_type": d.get("agent_type", "")}
    if ev == "SubagentStart":
        if d.get("model"):
            rec["model"] = d.get("model")
        append_trace(cwd, {"event": "start", **rec})
        _progress(f"▶ {_who(rec['agent_type'])} 작업 시작" + (f" · {rec['model']}" if rec.get("model") else ""))
    elif ev == "SubagentStop":
        # 소요 계산
        dur = None
        for r in reversed(read_trace(cwd)):
            if r.get("event") == "start" and r.get("agent_id") == rec["agent_id"]:
                try:
                    dur = (_dt.datetime.fromisoformat(now()) - _dt.datetime.fromisoformat(r["ts"])).total_seconds()
                except Exception:
                    pass
                break
        rec["duration_s"] = round(dur) if dur is not None else None
        last = d.get("last_assistant_message") or ""
        rec["last_chars"] = len(last)
        # done / input / ack. 입력에 반환문 필드가 없으면(구버전) 분류하지 않고 완료로 둔다 — 오판으로 막지 않게
        rec["ret"] = classify_return(last) if "last_assistant_message" in d else "done"
        tok = transcript_tokens(d.get("agent_transcript_path"))
        if tok:
            rec["tokens"] = tok
        append_trace(cwd, {"event": "stop", **rec})
        dur_s = f" · {_fmt_dur(rec['duration_s'])}" if rec.get("duration_s") is not None else ""
        tok_s = f" · {(tok['in'] + tok['cache_read'] + tok['cache_write'] + tok['out']) // 1000}k 토큰" if tok else ""
        if rec["ret"] == "done":
            _progress(f"✓ {_who(rec['agent_type'])} 완료{dur_s}{tok_s}")
        elif rec["ret"] == "input":
            _progress(f"⏸ {_who(rec['agent_type'])} 반환 · 입력·결정 필요{dur_s}")
        else:
            _progress(f"△ {_who(rec['agent_type'])} 반환 · 실질 산출 없음(형식 응답 {rec['last_chars']}자) — 완료로 보지 말 것{dur_s}")
    return 0


# ---------- Stop ----------
def ws_files(D, name_glob):
    """D 아래 _workspace/ 에서 name_glob 에 맞는 파일(보존본 _workspace_<ts> 제외). gate_verdict 와 같은 탐색 뿌리."""
    pats = [os.path.join(D, "_workspace", name_glob),
            os.path.join(D, "_workspace", "**", name_glob),
            os.path.join(D, "docs", "harness", "*", "*", "_workspace", name_glob),
            os.path.join(D, "docs", "harness", "*", "*", "_workspace", "**", name_glob),
            os.path.join(D, "*", "_workspace", name_glob)]
    c = set()
    for pat in pats:
        c.update(glob.glob(pat, recursive=True))
    return sorted(x for x in c if "_workspace_" not in x)


def loop_state_rounds(D):
    """loop_state.json 의 라운드 수(없으면 0)."""
    n = 0
    for p in ws_files(D, "loop_state.json"):
        try:
            n = max(n, len((json.load(open(p, encoding="utf-8")) or {}).get("rounds", [])))
        except Exception:
            pass
    return n


# 이름 변경: 품질 검증 = 정밀 검증(detail) → 최종 검증(final). 옛 이름 v1·v2 의 역할·게이트 값·판정 파일도 계속 받는다
RENAMED_AGENTS = {"chief-verifier-v1": "chief-verifier-detail", "chief-verifier-v2": "chief-verifier-final"}
GATE_FILES = {"detail": ("detail", "v1"), "final": ("final", "v2")}


def gate_verdict(D, which="final"):
    """D 아래에서 최종 검증 판정 파일을 찾는다. (없음, 경로) / ('APPROVE'|'REQUEST_CHANGES'|'UNVERIFIED'|'UNKNOWN', 경로)
    D 가 팀 실행 디렉터리(docs/harness/<팀>/<slug>)면 D/_workspace/, 저장소 루트를 넘겼으면 D/docs/harness/**/_workspace/ 까지 내려가 찾는다.
    여럿이면 가장 최근에 수정된 파일."""
    pats = [p for w in GATE_FILES[which] for p in (
            os.path.join(D, "_workspace", f"*gate_{w}*.md"),
            os.path.join(D, "_workspace", "**", f"*gate_{w}*.md"),
            os.path.join(D, "docs", "harness", "*", "*", "_workspace", f"*gate_{w}*.md"),
            os.path.join(D, "docs", "harness", "*", "*", "_workspace", "**", f"*gate_{w}*.md"),
            os.path.join(D, "*", "_workspace", f"*gate_{w}*.md"))]
    cands = set()
    for pat in pats:
        cands.update(glob.glob(pat, recursive=True))
    cands = [c for c in cands if "_workspace_" not in c]   # 보존된 이전 실행(_workspace_<ts>)은 제외
    if not cands:
        return None, None
    p = max(cands, key=lambda c: os.path.getmtime(c))
    try:
        s = open(p, encoding="utf-8").read()
    except Exception:
        return "UNKNOWN", p
    m = re.search(r"판정\s*[:：]\s*\**\s*(APPROVE|REQUEST_CHANGES|UNVERIFIED)", s)
    if m:
        return m.group(1), p
    if re.search(r"\bAPPROVE\b", s) and not re.search(r"REQUEST_CHANGES|UNVERIFIED", s):
        return "APPROVE", p
    return "UNKNOWN", p


REPORT_MARKERS = ("등급:", "편성표", "검증:", "산출물 경로", "자문:", "최종 보고", "종합 보고", "배정:")


def last_assistant_text(d):
    """Stop 입력의 last_assistant_message, 없으면 transcript_path 의 마지막 assistant 텍스트."""
    t = d.get("last_assistant_message") or ""
    if t:
        return t
    tp = d.get("transcript_path")
    if not tp or not os.path.exists(tp):
        return ""
    try:
        last = ""
        with open(tp, encoding="utf-8", errors="ignore") as f:
            for line in f:
                if '"role":"assistant"' not in line and '"role": "assistant"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                msg = r.get("message") or r
                parts = msg.get("content") if isinstance(msg, dict) else None
                if isinstance(parts, list):
                    txt = " ".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text")
                elif isinstance(parts, str):
                    txt = parts
                else:
                    txt = ""
                if txt.strip():
                    last = txt
        return last
    except Exception:
        return ""


def looks_like_final_report(text):
    """chief §6 보고 형식(배정·등급·편성표·검증·산출물 경로)이 2개 이상 보이면 최종 보고로 본다. 중간 질문·승인 요청은 해당 없음."""
    if not text:
        return None   # 판단 불가
    hits = sum(1 for k in REPORT_MARKERS if k in text)
    return hits >= 2


LEAD_RE = re.compile(r"^[a-z]+-lead$|^chief-squad-leader$")


def lead_check(d, cwd, m):
    """M 이상 최종 보고 직전, 이 임무(opened_at 이후)에 팀장 소환(allow)이 없으면 차단 사유를 돌려준다.
    체인(team 에 여러 팀)이면 등록된 팀장마다 확인. 면제: 팀장 역할 파일 없는 환경 · 직접 호출 임무(mission open … direct) · JU_REQUIRE_LEAD=0."""
    if os.environ.get("JU_REQUIRE_LEAD", "1") == "0" or m.get("direct"):
        return None
    reg = registered_agents()
    if not any(LEAD_RE.match(t) for t in reg):
        return None
    opened = m.get("opened_at") or ""
    session = d.get("session_id", "")
    allowed = [r.get("subagent_type") or "" for r in read_trace(cwd)
               if r.get("event") == "spawn" and r.get("decision") == "allow" and (r.get("ts") or "") >= opened and not r.get("jr")
               and (not session or not r.get("session_id") or r.get("session_id") == session)]
    if m.get("lite"):
        # 경량 M: 팀장은 생략하되 팀 역할 파일 크루는 1명 이상 — 0명이면 실장이 직접 쓴 것(S 재분류 대상)
        if any(t in reg and t not in BUILTIN_READONLY for t in allowed):   # 크루 직접이 원칙이나 팀장을 불렀어도 산출은 팀이 냈다
            return None
        missing = ["<팀>-<크루> 1명↑(lite)"]
        n = int(m.get("lead_blocks", 0))
        if n >= int(os.environ.get("JU_LEAD_BLOCK_MAX", "1")):
            append_trace(cwd, {"event": "lead_bypass_after_block", "grade": m.get("grade"), "missing": missing, "lite": True})
            return None
        m["lead_blocks"] = n + 1
        write_json(mission_path(cwd), m)
        append_trace(cwd, {"event": "lead_block", "grade": m.get("grade"), "missing": missing, "lite": True})
        return ("[lead-enforce] 경량(lite) M 임무인데 팀 역할 파일 크루 소환이 0건입니다. 경량 경로는 '팀장 생략·크루 직접 소환'이다 — "
                "해당 팀 크루(`<팀>-<역할>`, model 명시)를 1명 이상 소환하거나, 정말 S급이었다면 `mission.sh close NA \"S급 재분류: 사유\"` 후 보고에 적는다.")
    spawned = {t for t in allowed if LEAD_RE.match(t)}
    jr = m.get("jr") or {}
    if jr.get("lead"):
        # 합동 검토 합의: 책임은 주관 팀 1곳 — 주관 팀장은 필수, 협업 팀은 그 팀 팀장 또는 그 팀 크루 하나로 충족
        missing = []
        if f"{jr['lead']}-lead" in reg and f"{jr['lead']}-lead" not in spawned:
            missing.append(f"{jr['lead']}-lead(주관)")
        for c in jr.get("collab") or []:
            if not any(t.startswith(c + "-") and t in reg for t in allowed):
                missing.append(f"{c}-lead 또는 {c}-* 크루(협업)")
        if not missing and not (spawned or any(t in reg and t not in BUILTIN_READONLY for t in allowed)):
            missing = ["<주관 팀>-lead"]
    else:
        missing = None
    teams = [] if missing is not None else re.findall(r"([a-z]+)-(?:team|pipeline)\b", m.get("team") or "")
    if not teams and len(m.get("teams") or []) >= 2:      # 'research,strategy' 처럼 접미사 없이 쓴 여러 팀
        teams = list(m["teams"])
    if missing is None:
        need = [f"{t}-lead" for t in teams if f"{t}-lead" in reg]
        missing = [x for x in need if x not in spawned] if need else ([] if spawned else ["<팀>-lead"])
    if not missing:
        return None
    n = int(m.get("lead_blocks", 0))
    if n >= int(os.environ.get("JU_LEAD_BLOCK_MAX", "1")):
        append_trace(cwd, {"event": "lead_bypass_after_block", "grade": m.get("grade"), "missing": missing})
        return None
    m["lead_blocks"] = n + 1
    write_json(mission_path(cwd), m)
    append_trace(cwd, {"event": "lead_block", "grade": m.get("grade"), "missing": missing})
    exit_ = ("정말 S급이었다면 `mission.sh close NA \"S급 재분류: 사유\"` 후 종료하고 보고에 적는다" if m.get("grade") == "M" else
             "팀장 없이 진행할 수밖에 없었다면 보고에 사유를 적고 `mission.sh close UNVERIFIED \"팀장 미소환: 사유\"` (L/XL 등급은 내리지 않는다)")
    return (f"[lead-enforce] 등급 {m.get('grade')} 임무를 팀장 소환 없이 끝내려 합니다(미소환: {', '.join(missing)}). {J(LN, '은/는')} 니즈 파악·분배·최종 점검·머지·보고만 하고, "
            f"M 이상은 팀장에게 맡긴다 — `Agent(subagent_type: \"<팀>-lead\", model: \"opus\", prompt: <브리프>)` (편성은 팀장이 판단, "
            f"skills/chief/references/lead-staffing.md). {exit_}. 사용자가 `/팀` 을 직접 부른 임무는 `mission.sh open <D> <등급> <팀> direct` 로 연다. (끄기: JU_REQUIRE_LEAD=0)")


def jr_check(d, cwd, m):
    """합동 검토: 차단 대상(jr_required = 가등급 L·XL(단일 팀 포함), 또는 실장의 jr 선언·jr require)인데 합의 기록(mission.sh jr)도
    생략 기록(jr skip "사유")도 없이 최종 보고하면 1회 막는다. 그 밖의 '조건 충족' 임무는 막지 않고 원장에 '미실시'로 남긴다.
    면제: 직접 호출(direct) · JU_REQUIRE_JR=0."""
    if os.environ.get("JU_REQUIRE_JR", "1") == "0" or m.get("direct") or not m.get("jr_required"):
        return None
    if m.get("jr") or m.get("jr_skip"):
        return None
    n = int(m.get("jr_blocks", 0))
    if n >= int(os.environ.get("JU_JR_BLOCK_MAX", "1")):
        append_trace(cwd, {"event": "jr_bypass_after_block", "grade": m.get("grade")})
        return None
    m["jr_blocks"] = n + 1
    write_json(mission_path(cwd), m)
    append_trace(cwd, {"event": "jr_block", "grade": m.get("grade"), "teams": m.get("teams")})
    return (f"[합동 검토] 등급 {m.get('grade')} · 팀 {', '.join(m.get('teams') or []) or '-'} 임무인데 합동 검토 기록이 없습니다. "
            f"관련 팀장 2~4명 + 찰리(+코드·아키텍처면 샘)에게 브리프 첫 줄 `{JR_MARK}` 로 의견서를 병렬로 받고, 합의안 `_workspace/00_joint_review.md` 를 쓴 뒤 "
            f"`mission.sh jr <확정 등급> <주관 팀> [협업 팀,…]` 로 기록한다(skills/chief/references/joint-review.md). "
            f"앞 임무 합의안을 그대로 쓰는 후속 요청이면 `mission.sh jr skip \"사유\"`. (끄기 JU_REQUIRE_JR=0)")


# 팀원 반환을 기다리는 턴 — 단어 하나가 아니라 문맥으로 본다("대기 시간 개선 완료" 같은 최종 보고를 놓치지 않게)
WAIT_RE = re.compile(r"(결과가 (오|도착하)면|반환되면|끝나면 (통합|보고)|백그라운드로 (투입|실행|소환|돌)|(팀장|팀원|크루|검증자|Codex)[^.\n]{0,24}(기다리|대기 중|진행 중))")


def return_check(d, cwd, m):
    """수집 마감·no silent caps: 최종 보고 직전, 이 임무에서 시작했는데 반환(stop)이 없는
    팀원이 있거나 형식 응답(ack)만 낸 팀원이 있으면 1회 막고 보고에 '미반환·무산출 N명(누구)'을 적게 한다. 보고에 '미반환' 이 있으면 통과.
    백그라운드 팀원을 기다리는 턴('결과가 오면 통합' 등)은 막지도 차단 횟수를 쓰지도 않는다. 미반환·무산출 차단 횟수는 따로 센다.
    끄기 JU_REQUIRE_RETURN=0"""
    if os.environ.get("JU_REQUIRE_RETURN", "1") == "0":
        return None
    opened = m.get("opened_at") or ""
    session = d.get("session_id", "")
    started, stopped = {}, {}
    for r in read_trace(cwd):
        if (r.get("ts") or "") < opened or (session and r.get("session_id") and r.get("session_id") != session):
            continue
        if r.get("event") == "start":
            started[r.get("agent_id")] = r.get("agent_type")
        elif r.get("event") == "stop":
            stopped[r.get("agent_id")] = r.get("ret") or "done"
    open_ = [t for a, t in started.items() if a not in stopped]
    acks = [started.get(a) or "?" for a, k in stopped.items() if k == "ack" and a in started]
    text = last_assistant_text(d) or ""
    if "미반환" in text or "무산출" in text:
        return None
    if open_ and WAIT_RE.search(text):
        return None                      # 아직 도는 팀원을 기다리는 턴 — 차단도 횟수 소비도 없이, 반환 뒤 최종 보고에서 다시 본다
    if open_ and m.get("return_blocks_open"):
        open_ = []
    if acks and m.get("return_blocks_ack"):
        acks = []
    if not open_ and not acks:
        return None
    if open_:
        m["return_blocks_open"] = 1
    if acks:
        m["return_blocks_ack"] = 1
    write_json(mission_path(cwd), m)
    append_trace(cwd, {"event": "return_block", "open": open_, "ack": acks})
    parts = []
    if open_:
        parts.append(f"미반환 {len(open_)}명({', '.join(open_)})")
    if acks:
        parts.append(f"실질 산출 없음 {len(acks)}명({', '.join(acks)})")
    return (f"[수집 마감] 최종 보고에 빠진 팀원이 있습니다: {' · '.join(parts)}. 백그라운드로 아직 도는 중이면 지금 턴을 '결과가 오면 통합' 으로 끝내고 "
            f"반환 뒤 보고한다. 끊겼거나 시간 예산을 넘겼으면 기다리지 말고 지금 결과로 통합하되, 보고의 편성·검증 줄에 "
            f"'미반환·무산출 N명(누구·무엇이 빠졌는지)'을 적는다(조용한 누락 금지). (끄기 JU_REQUIRE_RETURN=0)")


def cmd_stop():
    if disabled():
        return 0
    d = read_stdin_json()
    cwd = d.get("cwd") or os.getcwd()
    m = mission_load(cwd)
    if not m or m.get("status") != "open" or m.get("_stale"):
        return 0
    grade, D = m.get("grade"), m.get("D")
    if grade not in ("M", "L", "XL"):
        return 0
    # 중간 턴(질문·승인 요청·진행 보고)은 막지 않는다 — 최종 보고 형식일 때만 게이트를 요구한다
    final = looks_like_final_report(last_assistant_text(d))
    if final is False:
        append_trace(cwd, {"event": "gate_skip_midturn"})
        return 0
    # 팀장 계층: M 이상 임무는 실장이 직접 쓰지 않고 팀장(<팀>-lead)에게 맡긴다 — 팀장 소환 0건이면 1회 차단
    reason = lead_check(d, cwd, m) or jr_check(d, cwd, m) or return_check(d, cwd, m)
    if reason:
        out({"decision": "block", "reason": reason})
        return 0
    if grade not in ("L", "XL") or m.get("gate") == "none":
        return 0
    verdict, path = gate_verdict(D, "detail" if m.get("gate") in ("detail", "v1") else "final")   # T2c 위험도는 gate=detail(정밀 검증 리처드까지), T2 는 gate=none
    # 2단계 승격: L/XL 최종 보고는 결정적 오라클 결과 파일과 수렴 기록(loop_state.json)도 있어야 한다
    missing = []
    if os.environ.get("JU_GATE_REQUIRE_ORACLE", "1") != "0" and not ws_files(D, "03_oracle_*.md"):
        missing.append("오라클 결과 파일 `_workspace/03_oracle_*.md` 없음 — rules/oracles.md 의 팀 오라클을 돌려 결과(빌드·테스트 로그 포함)를 그 이름으로 저장할 것")
    if os.environ.get("JU_GATE_REQUIRE_LOOPSTATE", "1") != "0" and loop_state_rounds(D) == 0:
        missing.append("수렴 기록 `_workspace/loop_state.json` 없음 — 검증 라운드마다 `python3 ~/ju-harness-public/scripts/loop-state.py --dir <D> add <검증자> <판정> [ID…]`")
    if verdict == "APPROVE" and not missing:
        append_trace(cwd, {"event": "gate_ok", "path": path})
        return 0
    blocks = int(m.get("blocks", 0))
    maxb = int(os.environ.get("JU_GATE_BLOCK_MAX", "2"))
    if blocks >= maxb:
        m["last_gate_check"] = {"ts": now(), "verdict": verdict, "path": path, "note": f"{maxb}회 차단 후 허용 — 보고에 UNVERIFIED 명시 필요"}
        write_json(mission_path(cwd), m)
        append_trace(cwd, {"event": "gate_bypass_after_blocks", "verdict": verdict, "path": path})
        return 0
    m["blocks"] = blocks + 1
    m["last_gate_check"] = {"ts": now(), "verdict": verdict, "path": path}
    write_json(mission_path(cwd), m)
    append_trace(cwd, {"event": "gate_block", "verdict": verdict, "path": path, "n": blocks + 1, "missing": [x.split(" ")[0] for x in missing]})
    state = "없음" if verdict is None else f"'{verdict}'({os.path.relpath(path, D) if path else ''})"
    extra = (" 또한: " + " / ".join(missing)) if missing else ""
    reason = (f"[gate-enforce {blocks + 1}/{maxb}] 등급 {grade} 임무({D})의 최종 검증 판정이 {state}입니다.{extra} 종료 전에 둘 중 하나: "
              f"① 오라클·수렴 기록을 갖추고 정밀 검증→최종 검증을 돌려 `_workspace/*gate_final.md` 에 `판정: APPROVE` 를 받는다 "
              f"② 돌릴 수 없으면(한도·폴백·검증자 사망) 보고에 `판정: UNVERIFIED(사유)` 를 적고 "
              f"`bash ~/ju-harness-public/scripts/mission.sh close UNVERIFIED \"사유\"` 로 임무를 닫은 뒤 종료한다. "
              f"통과로 바꾸거나 실장 재확인으로 대신하지 않는다(rules/verification-verdicts.md §2). (끄기: JU_GATE_REQUIRE_ORACLE=0 / JU_GATE_REQUIRE_LOOPSTATE=0)")
    out({"decision": "block", "reason": reason})
    return 0


# ---------- UserPromptSubmit ----------
def cmd_intake():
    if disabled():
        return 0
    d = read_stdin_json()
    prompt = (d.get("prompt") or "").strip()
    cwd = d.get("cwd") or os.getcwd()
    if not prompt or prompt.startswith("/"):
        return 0
    if not os.path.exists(os.path.join(HOME, ".claude", "skills", "chief")) and not os.path.exists(os.path.join(JU, "skills", "chief")):
        return 0
    session = d.get("session_id", "")
    save_sensitive_hint(session, prompt)
    hint = request_hint(prompt)   # 결과 조건은 접수 알림과 별개 — 백오프·20자 제한을 받지 않는다
    ctx = intake_notice(prompt, cwd, session)
    ctx = "\n".join(x for x in (hint, ctx) if x)
    if ctx:
        out({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}})
    return 0


def request_hint(prompt):
    """평소 말투 → 결과 조건 한 줄(libs/ju_hints.py · config/request-hints.json). 실패하면 빈 문자열."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ju_hints
        return ju_hints.context(prompt)
    except Exception:
        return ""


def intake_notice(prompt, cwd, session):
    """진행 중 임무 알림 또는 chief §2 접수 리마인드 — 낼 것이 없으면 빈 문자열."""
    m = mission_load(cwd)
    # 재촉 백오프: 같은 알림을 매 턴 넣지 않고 세션 안 1·2·4·8…번째 입력에만 — 턴당 주입 토큰 절감
    if m and m.get("status") == "open" and not m.get("_stale"):
        if not backoff_due("mission:" + (m.get("opened_at") or ""), session):
            return ""
        return (f"[chief] 진행 중 임무: {m.get('team') or '-'} · 등급 {m.get('grade')} · 게이트 {m.get('gate')} · D={m.get('D')}"
               + (" · 경량" if m.get("lite") else "") + ". 후속 요청이면 해당 팀 부분 재실행, 새 임무면 먼저 `mission.sh close` 후 다시 open.")
    else:
        if len(prompt) < 20:
            return ""
        if not backoff_due("intake", session):
            return ""
        return ("[chief §2 접수] 하네스가 베이스다. 작업 요청이면: 직접 처리(S) 판단 → 팀 라우팅 표 → 등급 S/M/L/XL → "
               "`bash ~/ju-harness-public/scripts/mission.sh open <실행 디렉터리> <등급> <팀>` 기록 → 브리프 → 팀 역할 파일로 소환(model 명시). "
               "M 인데 비용 관문 Q1~Q4 중 하나라도 '아니오'면 `… M <팀> lite`(팀장 생략·크루 직접, lead-staffing.md). "
               "한 줄 질문·단순 조회는 기록 없이 직접. 역할 파일 없는 fork/general-purpose 소환은 집행 훅이 막는다.")


# ---------- SessionStart ----------
def cmd_banner():
    if disabled():
        return 0
    d = read_stdin_json()
    cwd = d.get("cwd") or os.getcwd()
    m = mission_load(cwd)
    line = "[ju-harness-public] 하네스 베이스 활성 — 실장 · 팀 11 · 집행 훅(소환 예산·게이트 강제·트레이스) · 등급 기록 `scripts/mission.sh`."
    if m and m.get("status") == "open":
        line += f" 열린 임무: {m.get('team') or '-'} {m.get('grade')} D={m.get('D')}" + (" (24h 경과 — close 또는 clear)" if m.get("_stale") else "")
    try:
        pend = feedback_pending(feedback_load())
        if pend:
            line += " 피드백 2회↑(스킬 수정 제안): " + ", ".join(f"{t}/{ty}×{n}" for (t, ty), n in sorted(pend.items(), key=lambda kv: -kv[1])[:4])
    except Exception:
        pass
    try:
        orphan = orphan_agents(cwd, d.get("source") or "", session=d.get("session_id") or "")
        mine = [(t, ts) for t, ts, own in orphan if own]
        other = [(t, ts) for t, ts, own in orphan if not own]
        fmt = lambda xs: ", ".join(f"{nick(t) or t}({t}) {ts[11:16]}" for t, ts in xs[:6])
        if mine:
            line += ("\n[끊긴 백그라운드 의심] 이 세션에서 시작 기록만 있고 종료 기록이 없으며 20분 넘게 도구 호출이 없는 팀원 " + str(len(mine)) + "명: " + fmt(mine) +
                     " — 컨테이너·프로세스 재시작이나 사용 한도로 끊겼을 수 있다(긴 명령·추론 중일 수도 있다). " + J(LN, "은/는") + " " + UT + "께 한 줄로 알리고, "
                     "다시 부르기 전에 완료 알림·D/_workspace/ 의 checkpoint-*·crew-*.done·최근 커밋을 먼저 확인한다. 끝난 것은 수거, 끊긴 것이 확실하면 "
                     "`mission.sh agent-done <agent_id>` 로 종료를 기록하고 체크포인트를 붙여 새로 소환한다. 백그라운드 Codex·장시간 명령도 결과 파일을 확인한다.")
        if other:
            line += ("\n[참고 — 다른 세션] 종료 기록이 없는 팀원 " + str(len(other)) + "명: " + fmt(other) +
                     " — 다른 세션이 아직 쓰는 중일 수 있다. 이 세션에서 다시 부르지 않는다(필요하면 list_sessions 로 그 세션 상태만 확인).")
    except Exception:
        pass
    out({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}})
    return 0


def agent_alive(session, agent_id, start_ts, stale_min):
    """마지막 활동(ju_watch 하트비트, 없으면 start 시각)이 stale_min 분 안이면 살아 있다고 본다."""
    last = None
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ju_watch as W
        last = W.last_activity(session, agent_id)
    except Exception:
        pass
    try:
        last = last or _dt.datetime.fromisoformat(start_ts)
        return (_dt.datetime.now().astimezone() - last).total_seconds() < stale_min * 60
    except Exception:
        return True


def orphan_agents(cwd, source, hours=6, session=""):
    """SessionStart(startup·resume) 때: 최근 hours 시간 안에 start 만 있고 stop 이 없는 팀원 (agent_type, ts) 목록.
    재시작 뒤 끊긴 백그라운드를 알리려는 것 — compact·clear 는 팀원이 아직 돌 수 있어 보지 않는다."""
    if source not in ("startup", "resume", ""):
        return []
    live = {}
    lim = _dt.datetime.now().astimezone() - _dt.timedelta(hours=hours)
    for r in read_trace(cwd):
        if r.get("event") == "start" and r.get("agent_id"):
            try:
                if _dt.datetime.fromisoformat(r.get("ts")) < lim:
                    continue
            except Exception:
                continue
            live[r["agent_id"]] = (r.get("agent_type") or "?", r.get("ts") or "", r.get("session_id") or "")
        elif r.get("event") == "stop":
            live.pop(r.get("agent_id"), None)
    # 다른 세션에서 아직 일하는 팀원은 빼고, 최근 20분 안에 활동이 있으면 끊긴 것으로 보지 않는다
    stale = int(os.environ.get("JU_ORPHAN_STALE_MIN", "20"))
    return [(t, ts, (not session or sid == session)) for aid, (t, ts, sid) in live.items()
            if not agent_alive(sid, aid, ts, stale) and (not session or sid == session or source == "startup")]


# ---------- roster ----------
def read_trace_all():
    out = []
    for p in sorted(glob.glob(os.path.join(TRACE_DIR, "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line); r["_cwd_key"] = os.path.basename(p)[:-6]; out.append(r)
                except Exception:
                    pass
    return out


NICK = {  # 호칭(docs/NAMES.md) — 편성표 표시용. 시스템 이름은 바꾸지 않는다
    'chief': LN, 'chief-strategist': '찰리', 'chief-verifier-detail': '리처드', 'chief-verifier-v1': '리처드', 'chief-verifier-v2': '그레이스', 'chief-verifier-final': '그레이스', 'chief-squad-leader': f'{LN} 편성 팀장',
    'research': '가트너', 'webdev': '에반', 'audit': '밥', 'datapipe': '랄프', 'campaign': '데이비드', 'strategy': '마이클',
    'design': '조니', 'youtube': '지미', 'cost': '월튼', 'ops': '토니', 'lib': '듀이'}


def nick(t):
    # 호칭은 실장·전략실장·정밀 검증·최종 검증·팀장까지. 팀원은 '<팀장 호칭> 팀 크루' 로 부른다(docs/NAMES.md)
    if t in NICK:
        return NICK[t]
    if re.match(r"^[a-z]+-lead$", t or "") and t.split("-")[0] in NICK:
        return f"{NICK[t.split('-')[0]]} 팀장"
    lead = NICK.get((t or '').split('-')[0], '')
    return f'{lead} 팀 크루' if lead else ''


def cmd_roster(argv):
    cwd = os.getcwd()
    if "--global" in argv:
        tr = read_trace_all()
        if not tr:
            print(f"편성표: 트레이스 없음 — 아직 어떤 디렉터리에서도 소환 기록이 없다 ({TRACE_DIR}). 훅은 맥 터미널의 Claude Code 세션에서만 돈다(claude.ai 채팅·클라우드 세션 아님).")
            return 0
        keys = sorted(set(r.get("_cwd_key") for r in tr))
        print(f"(전체 {len(keys)}개 디렉터리 기록 합산 — 디렉터리별로 보려면 그 디렉터리에서 --all)")
        argv = [a for a in argv if a != "--global"] + ["--all"]
    else:
        tr = read_trace(cwd)
    if not tr:
        print(f"편성표: 트레이스 없음 — 이 디렉터리({cwd})에서 소환 기록이 없다. 다른 디렉터리 기록은 그곳에서 실행하거나 --global. 훅은 맥 터미널의 Claude Code 세션에서만 돈다.")
        return 0
    sessions = [r.get("session_id") for r in tr if r.get("session_id")]
    sess = None if "--all" in argv else (sessions[-1] if sessions else None)
    rows = [r for r in tr if sess is None or r.get("session_id") == sess]
    reg = registered_agents()
    spawns = [r for r in rows if r.get("event") == "spawn"]
    starts = {r.get("agent_id"): r for r in rows if r.get("event") == "start"}
    stops = [r for r in rows if r.get("event") == "stop"]
    dur = {}
    for s in stops:
        t = s.get("agent_type") or "?"
        dur.setdefault(t, []).append(s.get("duration_s") or 0)
    by = {}
    for r in spawns:
        t = r.get("subagent_type") or "(없음)"
        b = by.setdefault(t, {"n": 0, "deny": 0, "models": set(), "explicit": 0})
        b["n"] += 1
        b["deny"] += 1 if r.get("decision") == "deny" else 0
        b["models"].add(r.get("model_resolved") or "inherit")
        b["explicit"] += 1 if r.get("model_param") else 0
    print(f"### 편성표 (트레이스 기반 · 세션 {sess or '전체'} · {len(spawns)}건 소환)")
    print("| 팀원(agent_type) | model(해석) | model 명시 | 소환 | 거부 | 평균 소요 | 등록 |")
    print("|---|---|---|---|---|---|---|")
    for t, b in sorted(by.items(), key=lambda kv: -kv[1]["n"]):
        avg = dur.get(t)
        avg_s = f"{sum(avg)/len(avg):.0f}s" if avg else "-"
        regd = "○" if (t in reg or t in BUILTIN_READONLY) else "✕"
        print(f"| {t}{(' · ' + nick(t)) if nick(t) else ''} | {'/'.join(sorted(b['models']))} | {b['explicit']}/{b['n']} | {b['n']} | {b['deny']} | {avg_s} | {regd} |")
    untyped = sum(b["n"] for t, b in by.items() if t in UNTYPED or (t not in reg and t not in BUILTIN_READONLY))
    fable = sum(1 for r in spawns if r.get("model_resolved") == "fable")
    gate = [r for r in rows if r.get("event") in ("gate_ok", "gate_block", "gate_bypass_after_blocks", "mission_open", "mission_close")]
    print(f"\n요약: 소환 {len(spawns)} · 역할 파일 없는/미등록 {untyped} · fable {fable}(누적 소환 수, 동시 상주 아님) · 거부 {sum(b['deny'] for b in by.values())}")
    if gate:
        # 게이트·임무 이벤트는 시각순으로 마지막 5개만 — 과거 차단/우회 기록이 최근 결과처럼 읽히지 않게 한다
        print("게이트·임무 이벤트(최근 5, 시각순):")
        for r in gate[-5:]:
            extra = r.get("gate_result") or r.get("verdict") or ""
            print(f"  - {str(r.get('ts', ''))[:16]} {r.get('event')} {extra} {('— ' + str(r.get('note'))) if r.get('note') else ''}".rstrip())
        print("  (마지막 mission_close 의 gate_result 가 그 임무의 최종 판정. gate_bypass_after_blocks 는 차단 2회 뒤 허용된 '턴' 기록이며, 그 뒤 게이트가 통과됐을 수 있다.)")
    stops = [r for r in rows if r.get("event") == "stop"]
    if spawns and len(stops) < len(spawns) // 2:
        print(f"  (SubagentStop 기록 {len(stops)}/{len(spawns)} — 이름 붙인 소환이 팀메이트로 승격되면(Agent Teams 플래그 1) 종료 이벤트가 남지 않는다. settings env 플래그 0 권장: execution-modes.md)")
    print("(이 표는 자기신고가 아니라 훅 기록이다. 이 디렉터리 기록만 본다 — 워크트리·다른 디렉터리 세션은 --global. 구역·담당은 chief가 덧붙인다.)")
    return 0


# ---------- feedback (3단계: 외부 학습 루프) ----------
FEEDBACK_PATH = os.environ.get("JU_FEEDBACK_PATH") or os.path.join(JU, "feedback.jsonl")
FEEDBACK_TYPES = ("라우팅", "품질", "형식", "속도", "비용", "기타")


def feedback_load():
    out = []
    if os.path.exists(FEEDBACK_PATH):
        with open(FEEDBACK_PATH, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def feedback_pending(items):
    """팀·유형별 미해결(resolve 이후) 건수 → {(team,type): n} 중 n>=2."""
    cnt, resolved_at = {}, {}
    for r in items:
        k = (r.get("team"), r.get("type"))
        if r.get("event") == "resolve":
            resolved_at[k] = r.get("ts"); cnt[k] = 0
        elif r.get("event", "add") == "add":
            cnt[k] = cnt.get(k, 0) + 1
    return {k: n for k, n in cnt.items() if n >= 2}


def cmd_feedback(argv):
    sub = argv[0] if argv else "summary"
    if sub == "add":
        if len(argv) < 4:
            sys.stderr.write("usage: feedback add <팀> <유형: 라우팅|품질|형식|속도|비용|기타> \"<내용>\" [--mission D]\n"); return 2
        team, ftype, text = argv[1], argv[2], " ".join(a for a in argv[3:] if not a.startswith("--"))
        if ftype not in FEEDBACK_TYPES:
            sys.stderr.write(f"유형은 {FEEDBACK_TYPES} 중 하나\n"); return 2
        rec = {"ts": now(), "event": "add", "team": team, "type": ftype, "text": text, "cwd": os.path.realpath(os.getcwd())}
        m = mission_load(os.getcwd())
        if m:
            rec["mission"] = {"D": m.get("D"), "grade": m.get("grade")}
        os.makedirs(os.path.dirname(FEEDBACK_PATH), exist_ok=True)
        with open(FEEDBACK_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        pend = feedback_pending(feedback_load())
        n = sum(1 for r in feedback_load() if r.get("event", "add") == "add" and r.get("team") == team and r.get("type") == ftype)
        print(f"[feedback] 적재 · {team}/{ftype} · 누적 {n}" + ("  → 2회 이상: 해당 스킬 수정 제안 시점(§8). 고친 뒤 `feedback resolve {team} {ftype}`".format(team=team, ftype=ftype) if (team, ftype) in pend else ""))
        return 0
    if sub == "resolve":
        if len(argv) < 3:
            sys.stderr.write("usage: feedback resolve <팀> <유형> [메모]\n"); return 2
        rec = {"ts": now(), "event": "resolve", "team": argv[1], "type": argv[2], "text": " ".join(argv[3:])}
        with open(FEEDBACK_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[feedback] 해결 표시 · {argv[1]}/{argv[2]}"); return 0
    items = feedback_load()
    if sub == "list":
        for r in items[-30:]:
            print(f"{r.get('ts','')[:16]} {r.get('event','add'):7} {r.get('team','-'):16} {r.get('type','-'):4} {r.get('text','')[:80]}")
        return 0
    # summary
    if not items:
        print(f"피드백 없음 ({FEEDBACK_PATH}) — 임무 끝에 `harness-feedback.sh add <팀> <유형> \"내용\"`"); return 0
    cnt = {}
    for r in items:
        if r.get("event", "add") == "add":
            k = (r.get("team"), r.get("type")); cnt[k] = cnt.get(k, 0) + 1
    pend = feedback_pending(items)
    print(f"# 피드백 누적 ({len(items)}건, {FEEDBACK_PATH})\n\n| 팀 | 유형 | 누적 | 미해결 2회↑ |\n|---|---|---|---|")
    for (t, ty), n in sorted(cnt.items(), key=lambda kv: -kv[1]):
        print(f"| {t} | {ty} | {n} | {'**스킬 수정 제안**' if (t, ty) in pend else ''} |")
    return 0


# ---------- baseline ----------
def cmd_baseline():
    import collections
    cnt_t, cnt_m = collections.Counter(), collections.Counter()
    files = glob.glob(os.path.join(HOME, ".claude", "projects", "*", "*.jsonl")) + glob.glob(os.path.join(HOME, ".claude", "projects", "*", "**", "*.jsonl"), recursive=True)
    pat_t = re.compile(r'"subagent_type":"([^"]*)"')
    pat_m = re.compile(r'"model":"([^"]*)"')
    for f in set(files):
        try:
            s = open(f, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        cnt_t.update(pat_t.findall(s))
        cnt_m.update(pat_m.findall(s))
    print(f"# subagent_type/model 기준선 {now()} · 파일 {len(set(files))}")
    print("> **무슨 문서** ~/.claude/projects 세션 기록의 서브에이전트 소환(subagent_type)·model 집계 측정 기록.")  # 머리말(rules/doc-header.md)
    print("> **보면 알 수 있는 것** 역할 파일 소환과 fork 소환의 비율, model 명시 건수 — 편제가 실제로 도는지.")
    print(f"> **언제 보나** 집행 훅 효과를 이전 기준선과 비교할 때 · **상태** 기록 · **갱신** {_dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).strftime('%Y-%m-%d')}\n")
    print("## subagent_type")
    for k, v in cnt_t.most_common():
        print(f"{v:6d}  {k}")
    print("## model (Agent 매개변수·턴 기록 혼합)")
    for k, v in cnt_m.most_common(20):
        print(f"{v:6d}  {k}")
    return 0


def main(argv):
    if not argv:
        sys.stderr.write(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "pretool":
            return cmd_pretool()
        if cmd == "trace":
            return cmd_trace()
        if cmd == "stop":
            return cmd_stop()
        if cmd == "intake":
            return cmd_intake()
        if cmd == "banner":
            return cmd_banner()
        if cmd == "mission":
            return cmd_mission(rest)
        if cmd == "roster":
            return cmd_roster(rest)
        if cmd == "baseline":
            return cmd_baseline()
        if cmd == "feedback":
            return cmd_feedback(rest)
    except Exception as e:  # 훅은 실패해도 세션을 막지 않는다(허용 쪽으로)
        sys.stderr.write(f"[ju_enforce:{cmd}] 오류 — 허용으로 진행: {e}\n")
        return 0
    sys.stderr.write(f"unknown: {cmd}\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
