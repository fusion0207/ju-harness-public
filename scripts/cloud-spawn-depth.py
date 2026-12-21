#!/usr/bin/env python3
"""cloud-spawn-depth.py — 클라우드 중첩 소환 깊이(CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH)를 사용자 설정 env 에 건다.

배경:
  · 클라우드 실행기는 프로세스 환경에 CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1 을 넣는다 → 팀장(1단)에게 Agent 도구가 빠진다.
  · ~/.claude/settings.json 의 "env" 값이 프로세스 환경보다 우선한다(같은 컨테이너에서 `claude -p` 대조 실험: 설정 없음 → 서브에이전트
    Agent 없음, --settings env 3 → 있음).
  · 그런데 환경 Setup script 는 **컨테이너를 만들 때 한 번** 돌고 그 결과(~/.claude)가 스냅숏으로 재사용된다.
    컨테이너 재시작도 스냅숏으로 되돌린다 — 세션 중에 손으로 넣은 값도 재시작 때 사라진다.
  → 그래서 이 스크립트를 cloud-setup.sh ③-c 와 SessionStart 배너 훅(harness-banner.sh, 스냅숏에 이미 등록된 훅) 양쪽에서 부른다.

  python3 cloud-spawn-depth.py [--check] [--value N]
    (기본)   settings.json env 에 값이 없거나 다르면 백업(.bak-spawn) 후 기록. 출력: changed|ok
    --check  쓰지 않고 상태만: settings 값 · 프로세스 환경 값 · 판정
  값: --value > JU_SPAWN_DEPTH > 3. JU_SPAWN_DEPTH=1 이면 실행기 기본과 같으므로 settings 키를 지운다(끄기).
  설정 파일: JU_CLAUDE_SETTINGS(시험용) > ~/.claude/settings.json. 실패해도 exit 0(세션 시작을 막지 않는다).

  CODEX_HOME 도 함께 건다 — 값이 없을 때만 `~/.codex-ju`(codex-setup.sh·codex-vault.sh 기본 폴더).
  codex-setup.sh 는 ~/.bashrc 에만 적어 Bash 도구(비대화 셸)에는 안 보인다 → 셸에서 `codex exec` 가 인증 없는 ~/.codex 로 401.
  끄기: JU_CODEX_HOME_ENV=0. 설정이나 프로세스 환경에 이미 값이 있으면 건드리지 않는다.
"""
import json
import os
import shutil
import sys

KEY = "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"


def main(argv):
    path = os.environ.get("JU_CLAUDE_SETTINGS") or os.path.expanduser("~/.claude/settings.json")
    val = os.environ.get("JU_SPAWN_DEPTH") or "3"
    if "--value" in argv:
        val = argv[argv.index("--value") + 1]
    try:
        d = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    except Exception as e:
        print(f"error 설정 파일을 읽지 못함: {e}")
        return 0
    cur = (d.get("env") or {}).get(KEY)
    if "--check" in argv:
        proc = os.environ.get(KEY)
        eff = cur if cur is not None else proc
        state = "ok" if eff not in (None, "", "0", "1") else "missing"
        print(f"{state} settings={cur} process={proc} → 실효 {eff or '기본'}"
              + ("" if state == "ok" else " — 팀장(1단)에 Agent 도구 없음. `python3 ~/ju-harness-public/scripts/cloud-spawn-depth.py` 로 건다"))
        return 0
    want_remove = val == "1"
    codex_want = None
    if os.environ.get("JU_CODEX_HOME_ENV") != "0" and not (d.get("env") or {}).get("CODEX_HOME") and not os.environ.get("CODEX_HOME"):   # 프로세스에 이미 있으면 그 값을 존중
        codex_want = os.path.expanduser("~/.codex-ju")
    if ((want_remove and cur is None) or (not want_remove and cur == val)) and not codex_want:
        print("ok")
        return 0
    try:
        if os.path.exists(path):
            shutil.copy(path, path + ".bak-spawn")
        env = d.setdefault("env", {})
        if want_remove:
            env.pop(KEY, None)
            if not env:
                d.pop("env", None)
        else:
            env[KEY] = val
        if codex_want:
            env = d.setdefault("env", {})
            env["CODEX_HOME"] = codex_want
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp-spawn"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        print("changed")
    except Exception as e:
        print(f"error 기록 실패: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
