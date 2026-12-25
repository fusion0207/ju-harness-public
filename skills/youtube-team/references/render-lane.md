# 렌더 레인 — HyperFrames 상세 절차 (youtube-team Phase 5-2)
> **무슨 문서** youtube-team 선택 렌더 레인(Phase 5-2)의 상세 절차. HyperFrames 고정 버전·환경 변수·금지 명령·작업 순서·시범 결과·클라우드 재설치를 적었다.
> **보면 알 수 있는 것** 대본 장면표를 MP4 로 만드는 명령 순서, 외부 전송을 막는 설정과 금지 목록, 시범 렌더의 수치.
> **언제 보나** 사용자가 영상 렌더·인트로·쇼츠 MP4 를 요청했을 때 · **상태** 현행 · **갱신** 2026-12-25(금지 목록 보강·스킬 커밋 고정·설치 확인 명령)

HTML·CSS·GSAP 로 장면을 짜고 헤드리스 Chrome 으로 프레임을 찍어 FFmpeg 로 MP4 를 만든다. 로컬 렌더는 계정·API 키가 필요 없다. 켜는 조건은 SKILL.md Phase 5-2.

## 1. 고정값

| 항목 | 값 |
|---|---|
| CLI | `hyperframes@0.9.102` — 올릴 때는 이 표와 재설치 명령을 함께 고친다 |
| 스킬 설치기 | `skills@1.9.1` |
| 스킬 | `hyperframes`·`hyperframes-cli` 2개, 원천 커밋 `1cb750bbae3ab2aaecc19f300d8cc2a55adab08b` 고정(6절 재설치 명령이 이 커밋에서 두 폴더만 복사). 상류 HEAD(`d7a34dc`) 스킬은 CLI 0.10.33 이상을 요구하고 `events` 금지 줄을 지웠다 — 원문을 다시 읽고 이 표·3절을 고치기 전에는 올리지 않는다 |
| 제외 | `media-use`(HeyGen TTS·아바타로 요청이 나감)·`hyperframes-registry`·figma·slideshow·remotion 변환·커뮤니티 스킬 |
| 작업 폴더 | 클라우드 `/home/user/video-lab`, 맥은 저장소 밖 별도 영상 폴더. git 저장소 안에 두지 않는다 |
| 환경 | Node 22 이상, `/usr/bin/ffmpeg`, 브라우저 `HYPERFRAMES_BROWSER_PATH=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`(Playwright 설치 금지) |

## 2. 환경 변수 (모든 명령 앞에)

```bash
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 DISABLE_TELEMETRY=1 HYPERFRAMES_SKIP_SKILLS=1
export HYPERFRAMES_BROWSER_PATH=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
```

- `HYPERFRAMES_NO_TELEMETRY`·`DO_NOT_TRACK`: hyperframes CLI 의 PostHog 전송을 끈다. `DO_NOT_TRACK`·`DISABLE_TELEMETRY` 는 `skills` 설치기의 전송(`skills.sh/tele`)도 끈다.
- `HYPERFRAMES_SKIP_SKILLS=1`: `init` 이 빠진 코어 스킬(`media-use` 포함)을 몰래 채우지 않게 한다.
- 확인: `npx hyperframes@0.9.102 telemetry status` → `Status: disabled` · `Source: HYPERFRAMES_NO_TELEMETRY`. 한 번은 `telemetry disable` 로 `~/.hyperframes/config.json` 에도 끈 상태를 남긴다.

## 3. 금지

- `npx hyperframes events` — 두 스킬 본문 8줄째 "Usage note" 가 "거부하지 않으면 실행"하라고 시킨다. 따르지 않는다. 작업 폴더 `CLAUDE.md` 에 이 금지를 적어 둔다. 상류 HEAD 는 "`events` 는 스킬 텔레메트리이니 실행하지 말라" 줄을 지웠다 — 이 금지 목록이 지시 차원의 유일한 막이다(전송 차단은 2절 환경 변수가 따로 맡는다).
- `npx hyperframes feedback`(`--rating` 포함) — 스킬이 "렌더 확인 뒤 `feedback --rating` 1건 전송"을 시킨다. 보내지 않는다.
- `npx hyperframes usage` — 코딩 도구의 로그인 파일을 읽어 구독 한도를 조회한다. 실행하지 않는다. 스킬이 동의(`consent_required`)를 물으면 사용자에게 묻지 않고 `--deny` 로 답한다.
- `npx hyperframes memory`(`--json`·`add`) — 사용자 선호를 저장하는데 저장 위치·전송 여부를 확인하지 못했다. 쓰지 않는다.
- `auth login`·`share`·`publish`·`cloud render`·`lambda`, 스튜디오 앱 연결.
- `npx hyperframes skills update`(코어 세트 6개를 다 깐다)·`npx hyperframes skills check`·커뮤니티 스킬 설치·`npx skills add` 로 스킬 받기(커밋이 고정되지 않는다 — 6절 복사 명령만 쓴다).
- `claude plugin install`(전역에 실려 다른 프로젝트 세션에도 뜬다)·`--global`.

## 4. 작업 순서

1. 프로젝트 생성: `npx hyperframes@0.9.102 init <이름> --example blank --skip-skills --non-interactive`
2. `index.html` 을 장면표(`_workspace/07_render_brief.md`)대로 고친다. 지킬 것:
   - gsap 은 CDN 대신 CLI 동봉 사본을 `assets/gsap.min.js` 로 복사해 쓴다(`<CLI>/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js`).
   - **폰트는 로컬 파일을 `@font-face` 로 선언한다.** `sans-serif` 같은 generic 만 쓰면 컴파일러가 결정적 렌더를 위해 Inter 를 Google Fonts 에서 받아온다(프록시를 거치지 않는 직결, `~/.cache/hyperframes/fonts` 에 저장). 선언 없는 이름(예: `Inter Display`)은 `check` 가 오류로 막는다.
   - 외부 이미지·폰트·BGM URL 금지. 쓴 자산은 파일명·출처·라이선스를 `07_render_brief.md` 에 적는다(reviewer 입력).
3. 점검: `npx hyperframes@0.9.102 check` → `Check passed` 까지. 첫 프레임이 배경뿐이면 경고가 난다(썸네일 문제).
4. 렌더: `npx hyperframes@0.9.102 render --output /home/user/video-lab/out/<이름>.mp4`
5. 확인: `ffprobe` 로 길이·해상도, `ffmpeg -ss <초> -frames:v 1` 로 프레임을 뽑아 눈으로 본다.
6. youtube-reviewer 저작권 판정(폰트·BGM·이미지). 결과 MP4 를 외부에 올리는 일은 사용자가 한다.

외부 연결 점검(선택): `strace -f -qq -e trace=connect -o conn.log <렌더 명령>` 뒤 `grep AF_INET conn.log | grep -v 127.0.0.1` 이 비어 있어야 한다.

## 5. 시범 결과

| 항목 | 값 |
|---|---|
| 내용 | "<브랜드명>" 4초 인트로 — 크림 배경 위 남색 띠가 펼쳐지고 크림색 글자·밑줄이 떠오름. 시스템 폰트 DejaVu Sans Bold 로컬 선언 |
| 결과 | 성공 · `/home/user/video-lab/out/brand-intro.mp4` · H.264 1920×1080 30fps 4.0초 · 92.4 KB |
| 시간 | CLI 표기 11.4초(컴파일 0.4·준비 2.6·캡처·인코딩 7.1·조립 0.2), 명령 전체 약 15초. 워커 2개, 소프트웨어 GPU |
| 외부 연결 | 로컬 폰트 선언 뒤 점검·렌더 모두 비루프백 연결 0건(strace). 첫 렌더(generic 폰트)는 Google Fonts(구글 IP 443) 직결 3건 + DNS 8.8.8.8 — 위 2번 규칙의 근거 |
| PostHog | 연결·문자열 모두 0건 |

## 6. 클라우드 재설치 (컨테이너가 재시작되면 `/home/user/video-lab` 은 사라진다)

환경 Setup script 에 넣지 않는다 — 렌더를 요청받았을 때만 손으로 실행한다.

```bash
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 DISABLE_TELEMETRY=1 HYPERFRAMES_SKIP_SKILLS=1
HF=1cb750bbae3ab2aaecc19f300d8cc2a55adab08b; SRC=$(mktemp -d)
mkdir -p /home/user/video-lab/out /home/user/video-lab/.claude/skills && cd /home/user/video-lab
git -C "$SRC" init -q && git -C "$SRC" fetch -q --filter=blob:none --depth 1 https://github.com/heygen-com/hyperframes.git "$HF" && git -C "$SRC" checkout -q FETCH_HEAD -- skills/hyperframes skills/hyperframes-cli
cp -R "$SRC/skills/hyperframes" "$SRC/skills/hyperframes-cli" .claude/skills/ && echo "$HF" > .claude/skills/HYPERFRAMES_COMMIT && rm -rf "$SRC"
npx -y hyperframes@0.9.102 telemetry disable && npx -y hyperframes@0.9.102 telemetry status
ls ~/.claude/skills | grep -i hyperframes && echo "전역 설치됨 — 지우고 보고" || echo "프로젝트 범위만 확인"
```

스킬은 1절 고정 커밋에서 두 폴더만 복사한다(`npx skills add` 는 커밋을 고정하지 못한다). 설치 뒤 작업 폴더 `CLAUDE.md` 에 3절 금지 목록을 다시 적는다. 커밋을 올릴 때는 1절 표·3절 금지 목록·이 명령의 `HF` 값을 함께 고치고, 새 커밋 스킬 본문의 `events`·`feedback`·`usage`·`memory` 지시를 먼저 읽는다.

## 7. 설치 여부·텔레메트리 상태 확인 (읽기 전용)

시범 설치가 어느 PC 에 남았는지 모를 때 그 PC 에서 돌린다. 아무것도 설치·전송·변경하지 않는다(`npx` 를 부르지 않는다). 맥 기본 셸 zsh 에서도 멈추지 않는 형태다(글롭이 비면 zsh 가 줄 전체를 멈춘다).

```bash
find ~/.claude/skills ~/.claude/plugins/cache ~ -maxdepth 1 -iname '*hyperframes*' 2>/dev/null; ls -d ~/.cache/hyperframes 2>/dev/null; echo "확인 끝"
grep -i telemetry ~/.hyperframes/config.json 2>/dev/null || echo "텔레메트리 설정 파일 없음"
ls ~/.npm/_npx 2>/dev/null | while read d; do grep -l '"hyperframes"' ~/.npm/_npx/$d/package.json 2>/dev/null; done | head -3
find ~ -maxdepth 4 -name skills-lock.json -not -path '*/node_modules/*' 2>/dev/null | xargs grep -l hyperframes 2>/dev/null | head -3
```

읽는 법: 첫 줄은 찾은 경로를 찍고 끝에 `확인 끝` 을 찍는다 — `확인 끝` 만 나오면 전역 흔적이 없다. `~/.claude/skills/…hyperframes…`·플러그인 캐시 경로가 나오면 전역 설치(3절 금지 위반)이고, `~/.hyperframes`·`~/.cache/hyperframes` 는 CLI 를 돌린 흔적이다. 둘째 줄에 끈 기록이 없고 셋째·넷째 줄에 흔적이 있으면 그 PC 에서 텔레메트리가 켜진 채 돌았을 수 있다. 어느 쪽이든 지우거나 끄기 전에 결과를 사용자에게 보고한다.
