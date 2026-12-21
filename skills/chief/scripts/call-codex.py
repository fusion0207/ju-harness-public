# -*- coding: utf-8 -*-
"""
chief 조직 외부 용역자문 호출 스크립트 (OpenAI Codex CLI, `codex exec` 비대화 모드)

용법:
  python call-codex.py "자문 요청 프롬프트"
  python call-codex.py --file 검토대상.md
  python call-codex.py --model gpt-6-astra --effort high --file 질문.md
  python call-codex.py --quiet "..."          # 진행 로그(stderr) 숨김

기본값: model=gpt-5.6-sol, reasoning effort=xhigh, 읽기 전용 샌드박스, 세션 미보존(--ephemeral)
인증: `codex login`(ChatGPT 구독) 상태를 재사용. 환경변수 CODEX_API_KEY가 있으면 그 호출은 API 과금.
의존성: 표준 라이브러리 + 설치된 `codex` CLI (npm install -g @openai/codex)

출력: 최종 답변 → stdout / 진행 로그·토큰 사용량·과금 경로 → stderr
종료코드: 0 정상 / 1 호출 실패 / 2 CLI 미설치·미로그인
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

DEFAULT_MODEL = "gpt-5.6-sol"
DEFAULT_EFFORT = "xhigh"
EFFORT_LEVELS = ("minimal", "low", "medium", "high", "xhigh")
RETIRED_MODELS = {
    "gpt-5.5": "ChatGPT 로그인 Codex에서 퇴역 — gpt-5.6-sol 사용",
    "gpt-5.4": "퇴역 — gpt-5.6-terra 사용",
    "gpt-5.4-mini": "퇴역 — gpt-5.6-luna 사용",
}

DEFAULT_PREAMBLE = (
    "언어: 모든 출력(진행 메시지·답변·리포트)은 한국어로 쓴다. 코드 식별자·명령어·경로·원문 인용만 원문 유지(rules/korean-only.md).\n"
    "역할: 너는 이 하네스의 외부 용역자문(OpenAI)이다. 편제 밖의 독립 자문사로서 "
    "아래 요청에 대해 판단만 한다 — 파일을 수정하거나 작업을 수행하지 않는다.\n"
    "형식: 결론 먼저(통과/반려/조건부 또는 추천안 1개), 근거는 3개 이내, 반대 논거와 놓치기 쉬운 리스크를 반드시 1개 이상 짚는다. "
    "확인 불가한 사실은 추정이라고 표시한다.\n\n"
)


def find_codex():
    path = shutil.which("codex")
    if path:
        return path
    # Windows npm 전역 경로 예비 탐색
    if os.name == "nt":
        for base in (os.environ.get("APPDATA", ""), ):
            for name in ("codex.cmd", "codex.exe", "codex"):
                cand = os.path.join(base, "npm", name)
                if base and os.path.exists(cand):
                    return cand
    return None


def pick_codex_home():
    """CODEX_HOME 이 비어 있으면 로그인된 홈을 고른다.
    codex-setup.sh·프로젝트 codex-review 스크립트 기본값 ~/.codex-ju 를 먼저 보고, 없으면 codex 기본 ~/.codex."""
    if os.environ.get("CODEX_HOME"):
        return os.environ["CODEX_HOME"]
    home = os.path.expanduser("~")
    for name in (".codex-ju", ".codex"):
        cand = os.path.join(home, name)
        if os.path.exists(os.path.join(cand, "auth.json")):
            os.environ["CODEX_HOME"] = cand
            return cand
    return None


def login_status(codex):
    """codex login status: 종료코드 0이면 로그인됨. 출력에서 인증 방식을 추출."""
    try:
        r = subprocess.run([codex, "login", "status"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
    except Exception as e:  # noqa: BLE001
        return False, f"login status 확인 실패: {e}"
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode == 0, out.strip()


def main():
    parser = argparse.ArgumentParser(description="외부 용역자문(Codex CLI) 자문 호출")
    parser.add_argument("prompt", nargs="?", help="자문 요청 프롬프트")
    parser.add_argument("--file", help="프롬프트(자문 요청서)를 파일에서 읽기")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Codex 모델 (기본 {DEFAULT_MODEL})")
    parser.add_argument("--effort", default=DEFAULT_EFFORT, choices=EFFORT_LEVELS,
                        help=f"model_reasoning_effort (기본 {DEFAULT_EFFORT})")
    parser.add_argument("--no-preamble", action="store_true", help="역할 전문(前文)을 붙이지 않음")
    parser.add_argument("--quiet", action="store_true", help="codex 진행 로그(stderr) 숨김")
    parser.add_argument("--timeout", type=int, default=1800, help="초 (기본 1800)")
    parser.add_argument("--cwd", default=None, help="codex 실행 디렉터리 (검토 대상 파일을 읽게 할 때)")
    args = parser.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            prompt = f.read()
    elif args.prompt:
        prompt = args.prompt
    else:
        parser.error("프롬프트 또는 --file 중 하나가 필요합니다")

    if args.model in RETIRED_MODELS:
        print(f"[오류] {args.model}: {RETIRED_MODELS[args.model]}", file=sys.stderr)
        sys.exit(2)

    codex = find_codex()
    if not codex:
        print(
            "[오류] codex CLI를 찾을 수 없습니다.\n"
            "설치: npm install -g @openai/codex  (Node 22+)\n"
            "로그인: codex login  (ChatGPT 계정, 브라우저)  /  헤드리스: codex login --device-auth\n"
            "외부 용역자문 없이 진행하려면 실장이 사용자 보고에 그 사실을 명시하십시오.",
            file=sys.stderr,
        )
        sys.exit(2)

    pick_codex_home()
    api_key_mode = bool(os.environ.get("CODEX_API_KEY"))
    logged_in, status_text = login_status(codex)
    if not logged_in and not api_key_mode:
        print(
            "[오류] codex가 로그인되어 있지 않습니다.\n"
            f"  ({status_text})\n"
            "로그인: codex login  (ChatGPT 계정)  /  헤드리스: codex login --device-auth\n"
            "API 키로 이번 호출만 처리하려면 CODEX_API_KEY를 이 프로세스에만 지정하십시오 (API 건당 과금).",
            file=sys.stderr,
        )
        sys.exit(2)
    billing = "API 키(CODEX_API_KEY, 건당 과금)" if api_key_mode else "ChatGPT 구독 로그인"

    full_prompt = prompt if args.no_preamble else DEFAULT_PREAMBLE + prompt

    tmp = tempfile.NamedTemporaryFile(prefix="codex-advice-", suffix=".md", delete=False)
    tmp.close()
    out_path = tmp.name

    cmd = [
        codex, "exec",
        "--ephemeral",
        "--skip-git-repo-check",
        "--sandbox", "read-only",
        "-m", args.model,
        "-c", f"model_reasoning_effort={args.effort}",
        "--json",
        "-o", out_path,
        "-",  # 프롬프트는 stdin에서 읽는다
    ]

    t0 = time.time()
    try:
        r = subprocess.run(
            cmd,
            input=full_prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=args.timeout,
            cwd=args.cwd,
        )
    except subprocess.TimeoutExpired:
        print(f"[오류] codex exec 시간 초과 ({args.timeout}s)", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"[오류] codex 실행 실패: {e}", file=sys.stderr)
        sys.exit(1)

    if not args.quiet and r.stderr:
        print(r.stderr, file=sys.stderr, end="" if r.stderr.endswith("\n") else "\n")

    # 1) -o 파일에서 최종 답변
    final_text = ""
    try:
        with open(out_path, encoding="utf-8", errors="replace") as f:
            final_text = f.read().strip()
    except OSError:
        pass
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass

    # 2) JSONL에서 토큰 사용량·(예비) 최종 메시지
    usage, last_msg, err_msgs, used_model = {}, "", [], args.model
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type", "")
        if t == "turn.completed":
            usage = ev.get("usage", usage) or usage
        elif t == "item.completed":
            item = ev.get("item", {})
            if item.get("type") == "agent_message" and item.get("text"):
                last_msg = item["text"]
        elif t in ("turn.failed", "error"):
            err_msgs.append(json.dumps(ev, ensure_ascii=False))
        if isinstance(ev.get("model"), str):
            used_model = ev["model"]

    if not final_text:
        final_text = last_msg or (r.stdout or "").strip()

    ok = not (r.returncode != 0 or (not final_text and err_msgs))
    log_usage(ok, int(time.time() - t0), used_model, usage, jr=JR_MARK in prompt[:300])

    if not ok:
        print(f"[오류] codex exec 실패 (exit {r.returncode})", file=sys.stderr)
        for m in err_msgs[:3]:
            print("  " + m, file=sys.stderr)
        if final_text:
            print(final_text)
        sys.exit(1)

    print(final_text)
    print(
        f"\n--- [외부 용역자문 호출 완료] model={used_model} effort={args.effort} "
        f"in={usage.get('input_tokens', '?')} cached={usage.get('cached_input_tokens', '?')} "
        f"out={usage.get('output_tokens', '?')} reasoning={usage.get('reasoning_output_tokens', '?')} tok "
        f"| 과금 경로: {billing} ---",
        file=sys.stderr,
    )


JR_MARK = "[합동 검토 의견서]"   # 합동 검토 의견서 표지(skills/chief/references/joint-review.md) — 원장이 샘의 의견서 비용을 따로 센다


def log_usage(ok, sec, model, usage, jr=False):
    """검증 자원 집계(harness-qa-usage.py)용 한 줄 기록 — 실패해도 호출 결과에는 영향 없음."""
    try:
        from datetime import datetime, timedelta, timezone
        p = os.environ.get("JU_CODEX_USAGE") or os.path.join(os.path.expanduser("~"), ".claude", "work-log", "codex-usage.jsonl")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tok = sum(int(usage.get(k) or 0) for k in ("input_tokens", "output_tokens")) if usage else None
        row = {"ts": datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds"), "src": "call-codex",
               "cwd": os.getcwd(), "model": model, "ok": ok, "sec": sec, "tokens": tok,
               "cached": int(usage.get("cached_input_tokens") or 0) if usage else None}
        if jr:
            row["jr"] = True
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass


if __name__ == "__main__":
    main()
