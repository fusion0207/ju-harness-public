#!/usr/bin/env python3
"""ju_persona.py — 사용자 호칭·실장(비서) 이름·출력 언어 설정.

찾는 순서: 환경 변수 JU_USER_TITLE·JU_LEAD_NAME(값 하나씩 덮어씀) > JU_PERSONA_FILE > config/persona.json > config/persona.example.json > 내장 기본값.
  python3 libs/ju_persona.py                                     지금 설정 전체
  python3 libs/ju_persona.py get user_title                      값 하나(훅용)
  python3 libs/ju_persona.py josa lead_name_ko 이/가             값 + 받침에 맞는 조사
  python3 libs/ju_persona.py set user_title="팀장님" lead_name_ko="하루"   config/persona.json 에 저장
  python3 libs/ju_persona.py is-set                              사용자가 정한 적이 있으면 exit 0
"""
import json, os, re, sys

_JU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINE = os.path.join(_JU, "config", "persona.json")
DEFAULT = {"user_title": "사용자님", "banned_titles": [], "lead_name_ko": "실장", "language": "korean"}
ENV = {"user_title": "JU_USER_TITLE", "lead_name_ko": "JU_LEAD_NAME"}
JOSA = {"이/가": ("이", "가"), "은/는": ("은", "는"), "을/를": ("을", "를"), "과/와": ("과", "와"), "으로/로": ("으로", "로")}
BAD = re.compile(r"[\"'\\`$<>{}\x00-\x1f]")   # 훅이 sed·셸로도 읽으므로 이 글자는 받지 않는다


def load():
    d = dict(DEFAULT)
    for p in (os.environ.get("JU_PERSONA_FILE"), MINE, os.path.join(_JU, "config", "persona.example.json")):
        if p and os.path.isfile(p):
            try:
                d.update(json.load(open(p, encoding="utf-8")))
                break
            except Exception:
                continue
    for k, e in ENV.items():
        v = (os.environ.get(e) or "").strip()
        if v and not BAD.search(v):
            d[k] = v
    return d


def josa(word, pair):
    """받침에 맞는 조사를 붙인다. 한글로 끝나지 않으면 받침 없음으로 본다."""
    a, b = JOSA[pair]
    c = ord(word[-1]) - 0xAC00 if word else -1
    jong = c % 28 if 0 <= c < 11172 else 0
    return word + (a if jong and not (pair == "으로/로" and jong == 8) else b)


def swap(t, d=None):
    """고정 안내 문구의 기본 호칭을 설정 값으로 바꾸고 뒤따르는 조사를 맞춘다('전략실장' 같은 합성어는 건드리지 않는다)."""
    d = d or P
    for token, word in (("사용자님", d["user_title"]), ("실장", d["lead_name_ko"])):
        def rep(m, word=word):
            j = m.group(1)
            pair = next((k for k in JOSA if j in k.split("/")), None)
            return josa(word, pair) if pair else word
        t = re.sub(r"(?<![가-힣])" + token + r"(?:(으로|이|가|은|는|을|를|과|와|로)(?![가-힣]))?", rep, t)
    return t


def is_set():
    return os.path.isfile(MINE) or os.path.isfile(os.environ.get("JU_PERSONA_FILE") or "") or any(os.environ.get(e) for e in ENV.values())


def save(pairs):
    d = {}
    if os.path.isfile(MINE):
        d = json.load(open(MINE, encoding="utf-8"))
    for a in pairs:
        k, _, v = a.partition("=")
        v = v.strip()
        if k not in ENV or not v or len(v) > 20 or BAD.search(v):
            print(f"저장하지 않음: {a!r} — user_title·lead_name_ko 만, 20자 이내, 따옴표·역슬래시·기호($`<>{{}}) 없이 쓴다", file=sys.stderr)
            return 1
        d[k] = v
    tmp = MINE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps({**DEFAULT, **d}, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, MINE)
    print(f"저장: {MINE} — 다음 세션부터 모든 안내에 반영된다")
    return 0


P = load()

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "get":
        v = P.get(a[1], "")
        print("·".join(v) if isinstance(v, list) else v)
    elif len(a) == 3 and a[0] == "josa" and a[2] in JOSA:
        print(josa(str(P.get(a[1], "")), a[2]))
    elif len(a) >= 2 and a[0] == "set":
        sys.exit(save(a[1:]))
    elif a == ["is-set"]:
        sys.exit(0 if is_set() else 1)
    elif not a:
        print(json.dumps(P, ensure_ascii=False, indent=2))
    else:
        print(__doc__, file=sys.stderr); sys.exit(2)
