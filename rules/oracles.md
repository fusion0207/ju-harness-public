---
name: oracles
description: 팀별 결정적 오라클(코드로 판정하는 검사)과 수렴 판정(loop_state)의 사용 규칙. LLM 검증자 앞단에 두어 판정 노이즈를 줄이고, 루프를 '횟수'가 아니라 '나아지는가'로 끝낸다.
---

# 결정적 오라클과 수렴 판정 (CRITICAL)

> 코드로 셀 수 있는 것을 모델에게 묻지 않는다. URL 이 살아 있는지, 합계가 맞는지, 대비비가 4.5 를 넘는지는 의견이 아니라 측정이다. 오라클이 먼저 걸러낸 뒤에만 LLM 검증자가 판단을 한다 — 그래야 루프가 돌수록 품질이 오른다.

## 1. 팀별 오라클 (검증자 소환 **전**, 오케스트레이터가 실행)

| 팀 | 오라클 | 명령 (D = 팀 실행 디렉터리) | 실패 시 |
|---|---|---|---|
| research-team | 출처 URL 실재 | `python3 ~/ju-harness-public/scripts/oracles/oracle-urls.py D/research-report.md D/_workspace/02_*_findings.md --out D/_workspace/03_oracle_urls.md` | 죽은 URL 을 근거로 쓴 문장은 verifier 전에 writer FIX |
| strategy-team · cost-team | 숫자 정합(표 합계·비율·합산 식·같은 지표 다른 값) | `python3 ~/ju-harness-public/scripts/oracles/oracle-numbers.py D/strategy.md D/cost-report.md … --out D/_workspace/03_oracle_numbers.md` | T1~T3 불일치는 작성자가 고침, T4 는 시점·정의 명시 |
| datapipe-team | SQL/DDL 정적 검사(sqlfluff 또는 최소 규칙) | `bash ~/ju-harness-public/scripts/oracles/oracle-sql.sh D/design.md --out D/_workspace/03_oracle_sql.md` | 파괴적 DDL·비-additive 변경은 롤백 절 필수(XL) |
| design-team | 색 대비비(WCAG) | `python3 ~/ju-harness-public/scripts/oracles/oracle-contrast.py D/design.md D/assets/*.css --out D/_workspace/03_oracle_contrast.md` | 미달 쌍은 크리틱 전에 토큰 조정 |
| ops-team · 하네스 문서 | 내부 링크·앵커 실재 | `python3 ~/ju-harness-public/scripts/oracles/oracle-links.py <문서 디렉터리> --out D/_workspace/03_oracle_links.md` | 끊어진 링크는 docs 레인 diff 초안에 포함 |
| webdev-pipeline · audit-team | 기존: `tsc --noEmit`·lint·test, audit-db EXPLAIN 실측 + 브라우저 E2E(webapp-testing → `03_oracle_e2e.md`) | 팀 문서대로 | E2E FAIL 은 qa 수정 요청 |
| (코드 팀 공통) | 위험도 판정 · 단계 소요 | `python3 ~/ju-harness-public/scripts/risk-tier.py --repo <ROOT> --range <기점>..HEAD` · `python3 ~/ju-harness-public/scripts/stage-time.py --dir D start|end <단계>` | 판정보다 낮은 강도로 운영하려면 사용자 결정 |
| lib-team | 요건 반영(REQ-ID)·출처·확인일·90일 STALE | `python3 ~/ju-harness-public/scripts/oracles/oracle-coverage.py D/_workspace/02_merged_draft.md --req D/_workspace/01_requirements.md --out D/_workspace/03_oracle_coverage.md` (+금액표 oracle-numbers) | 누락·근거 없음은 검토자 소환 전에 작성자 수정 |
| cost-team | 기존: verifier 가 스크립트 **재실행** 검산 | `cost-report-merge` 절차 | 검산 불일치는 분석자 값 폐기 |
| campaign-team · youtube-team | 한국어 산문 6패턴 정찰 `/humanize-scan` + 글자 수·금칙어는 팀 체크리스트 | 팀 문서대로 | — |

- 오라클 결과 파일(`03_oracle_*.md`)은 검증자 프롬프트에 경로로 넘긴다. 검증자는 오라클이 잡은 항목을 다시 판단하지 않고 **반영 여부만** 본다.
- 오라클이 "확인 불가"(네트워크·도구 없음)만 내면 미실행으로 보고한다. 통과로 적지 않는다.
- 오라클은 모델이 아니라 코드다 — 민감 데이터가 외부로 나가지 않는다(URL HEAD 요청만 예외: 출처 URL 자체가 공개 주소일 때만 돌린다).

## 2. 수렴 판정 — `loop_state.json`

검증 라운드마다 오케스트레이터가 기록한다:
```bash
python3 ~/ju-harness-public/scripts/loop-state.py --dir D add <검증자> <APPROVE|REQUEST_CHANGES|UNVERIFIED|PASS|FIX|REDO> [발견ID …]
python3 ~/ju-harness-public/scripts/loop-state.py --dir D check     # CONVERGING | DONE | STALL(exit 3) | OSCILLATION(exit 4)
python3 ~/ju-harness-public/scripts/loop-state.py --dir D show      # 라운드 표 → 보고 §6 '검증' 줄에 붙인다
```
- **STALL**(잔여가 줄지 않음) → 더 돌지 않고 사용자 에스컬레이션. 등급 L/XL 은 산출물 상단 "품질 검증 미승인".
- **OSCILLATION**(같은 발견 ID 두 라운드 연속) → 진단이 틀린 것이다. 전략실장 자문 1회 또는 사용자 결정. 세 번째 수정 시도를 하지 않는다(`verification-verdicts.md` §4).
- 발견 ID 는 검증자가 매긴 것(정밀 검증: `G1-nn`, 도메인: `PERF-nn`·`COST-nn` 등)을 그대로 쓴다. ID 없는 반려는 기록할 수 없으므로 검증자 보고에 ID 를 요구한다.

## 3. 재검증은 두 층

반려 뒤 재검증 프롬프트에는 둘을 함께 넣는다: ① **반려 항목 정밀** — 지적이 반영됐는가, 재현 명령 결과 ② **변경 diff 전체의 가벼운 회귀** — 수정이 새 결함을 만들지 않았는가(`git diff <반려 전 리비전>..HEAD` 또는 변경 파일 목록). 정밀 검증은 둘 다 적고, 회귀에서 새 발견이 나오면 새 ID 로 기록한다(같은 ID 재등장과 구분). XL 은 2층을 Codex 로 돌릴 수 있다(`call-codex.py`, 마스킹 규칙 준수).

## 관련
`task-grade-routing.md` 루프 정책 · `verification-verdicts.md` · `harness-enforcement.md` · chief SKILL.md §4·§10
