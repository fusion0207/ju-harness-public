// audit-fanout.js — ju-harness-public 워크플로 파일럿 (모드 A)
// 변경 파일별 감사 fan-out → 발견 병합·랭킹 → 적대적 재검증(반박 못 한 발견만 남김) → _workspace/wf_audit_report.md
// 실행: /audit-fanout "<git 범위, 예: main..HEAD>" [실행 디렉터리 D]
//   저장 위치: ~/ju-harness-public/workflows/ (원천) → bash ~/ju-harness-public/scripts/harness-link-workflows.sh 로 ~/.claude/workflows/ 에 링크
//   요구: Claude Code v2.1.248+ (/workflow-authoring), Dynamic workflows 켜짐(/config). 첫 실행은 사용자 승인.
// 규약: 스크립트는 파일을 만들지 못한다 — 결과 파일은 에이전트가 쓴다. Date.now()/Math.random() 금지(재개 시 같은 호출 반복). meta 는 리터럴만.
// 역할 파일: agentType 에 ju-harness-public 역할 파일(audit-security·audit-synthesizer·chief-verifier-detail)을 지정해 모델 고정·읽기 전용을 유지한다.
//   (agentType 옵션이 이 버전의 런타임에서 지원되지 않으면 /workflow-authoring 참조 문서를 보고 옵션 이름을 맞춘다 — 그때까지 결과 보고에 "역할 파일 미적용" 표기)

export const meta = {
  name: 'audit-fanout',
  description: 'ju-harness-public 파일럿: 변경 파일별 감사 fan-out → 병합·랭킹 → 적대적 재검증 → _workspace/wf_audit_report.md',
  phases: ['변경 파일 목록', '파일별 감사', '병합·랭킹', '적대적 재검증', '보고서 작성'],
}

const range = (args && (args.range || (Array.isArray(args) ? args[0] : args))) || 'HEAD~1..HEAD'
const D = (args && args.dir) || '.'
const maxFiles = (args && args.maxFiles) || 20   // 40파일·120발견 → 5h47m, Fable 한도 소진

phase('변경 파일 목록')
const listed = await agent(
  `git 범위 ${range} 에서 변경된 소스 파일 목록을 뽑아라. 삭제된 파일·생성 산출물(dist, lock, 이미지)은 제외. 상위 ${maxFiles}개(변경 줄 수 기준). 저장소 루트: ${D}.`,
  {
    label: 'list',
    schema: { type: 'object', required: ['files'], properties: { files: { type: 'array', items: { type: 'string' } } } },
  },
)
const files = (listed && listed.files) || []
log(`변경 파일 ${files.length}개 (${range})`)
if (files.length === 0) return { range, files: 0, findings: 0, note: '변경 파일 없음' }

phase('파일별 감사')
const audits = (await pipeline(files, file =>
  agent(
    `${D}/${file} 를 감사하라(범위 ${range} 의 변경분 중심, 파일 전체 맥락 참고). 관점: 보안(인증·권한·입력 검증·비밀값)·정확성(경계·널·예외)·성능(N+1·불필요한 I/O). ` +
    `발견마다 id(파일명-순번), severity(critical|high|medium|low), line, claim(한 문장), evidence(코드 인용 ≤3줄), fix(한 줄). 추측은 적지 않는다.`,
    {
      label: file,
      agentType: 'audit-security',
      schema: {
        type: 'object', required: ['file', 'findings'],
        properties: {
          file: { type: 'string' },
          findings: {
            type: 'array', items: {
              type: 'object', required: ['id', 'severity', 'claim', 'evidence'],
              properties: { id: { type: 'string' }, severity: { type: 'string' }, line: { type: 'integer' }, claim: { type: 'string' }, evidence: { type: 'string' }, fix: { type: 'string' } },
            },
          },
        },
      },
    },
  ),
)).filter(Boolean)
const all = audits.flatMap(a => a.findings.map(f => ({ ...f, file: a.file })))
log(`발견 ${all.length}건 / 감사 완료 ${audits.length}·실패 ${files.length - audits.length}`)

phase('병합·랭킹')
const merged = await agent(
  `다음 발견 목록을 병합하라: 같은 결함의 중복은 하나로(id 는 첫 것을 유지, merged_from 에 나머지), severity 와 영향 범위로 정렬. 근거 없는 항목은 drop 하고 사유를 적는다.\n\n${JSON.stringify(all)}`,
  {
    label: 'merge',
    agentType: 'audit-synthesizer',
    schema: {
      type: 'object', required: ['ranked'],
      properties: { ranked: { type: 'array', items: { type: 'object', required: ['id', 'severity', 'file', 'claim', 'evidence'], properties: { id: { type: 'string' }, severity: { type: 'string' }, file: { type: 'string' }, line: { type: 'integer' }, claim: { type: 'string' }, evidence: { type: 'string' }, fix: { type: 'string' }, merged_from: { type: 'array', items: { type: 'string' } } } } }, dropped: { type: 'array', items: { type: 'string' } } },
    },
  },
)
const ranked = (merged && merged.ranked) || []

phase('적대적 재검증')
// 발견을 5개 묶음으로 나눠 반박 시도 — 코드로 반박되면 refuted, 확인되면 confirmed, 확인 불가는 unverified(통과 아님)
// 재검증은 critical/high/medium 만(fable 한도 보호), low 는 '재검증 생략' 으로 표기. 묶음 8건.
const SEV = { critical: 0, high: 1, medium: 2 }
const toVerify = ranked.filter(f => (f.severity || '').toLowerCase() in SEV)
const skipped = ranked.filter(f => !((f.severity || '').toLowerCase() in SEV))
const chunks = []
for (let i = 0; i < toVerify.length; i += 8) chunks.push(toVerify.slice(i, i + 8))
log(`재검증 대상 ${toVerify.length}건(묶음 ${chunks.length}) · low ${skipped.length}건 재검증 생략`)
const verdicts = (await pipeline(chunks, (chunk, idx) =>
  agent(
    `다음 감사 발견을 **반박**하려고 시도하라. 각 항목에 대해 파일을 직접 읽고 evidence 가 실제 코드와 맞는지, claim 이 성립하는지 확인한다. ` +
    `결과: confirmed(코드로 재현·확인) / refuted(반박 근거 코드 인용) / unverified(파일 접근 불가·판단 불가 — 통과가 아니다). 읽기 전용.\n\n${JSON.stringify(chunk)}`,
    {
      label: `verify-${idx + 1}`,
      agentType: 'chief-verifier-detail',
      schema: { type: 'object', required: ['results'], properties: { results: { type: 'array', items: { type: 'object', required: ['id', 'verdict'], properties: { id: { type: 'string' }, verdict: { type: 'string' }, note: { type: 'string' } } } } } },
    },
  ),
)).filter(Boolean)
const vmap = {}
for (const v of verdicts) for (const r of v.results) vmap[r.id] = r
const confirmed = toVerify.filter(f => vmap[f.id] && vmap[f.id].verdict === 'confirmed')
const refuted = toVerify.filter(f => vmap[f.id] && vmap[f.id].verdict === 'refuted')
const unverified = toVerify.filter(f => !vmap[f.id] || vmap[f.id].verdict === 'unverified')
log(`확인 ${confirmed.length} · 반박 ${refuted.length} · 미검증 ${unverified.length}`)

phase('보고서 작성')
const verdict = confirmed.some(f => /critical|high/i.test(f.severity)) ? 'REQUEST_CHANGES'
  : (toVerify.length && unverified.length / toVerify.length >= 0.3) ? 'UNVERIFIED' : 'APPROVE'
const row = f => `| ${f.id} | ${f.severity} | ${f.file}${f.line ? ':' + f.line : ''} | ${(f.claim || '').replace(/\|/g, '/')} | ${(f.fix || '').replace(/\|/g, '/')} |`
const reportMd = [
  `# wf_audit_report — ${range}`, '',
  `파일 ${files.length} · 발견 ${all.length} → 병합 ${ranked.length} · 재검증 대상(medium↑) ${toVerify.length}: 확인 ${confirmed.length} / 반박 ${refuted.length} / 미검증 ${unverified.length} · low ${skipped.length} 재검증 생략`, '',
  '## 확인됨', '| id | 심각도 | 위치 | 내용 | 수정 |', '|---|---|---|---|---|', ...confirmed.map(row), '',
  '## 미검증(통과 아님)', '| id | 심각도 | 위치 | 내용 | 수정 |', '|---|---|---|---|---|', ...unverified.map(row), '',
  '## 반박됨', ...refuted.map(f => `- ${f.id} — ${(vmap[f.id] && vmap[f.id].note) || ''}`), '',
  '## low (재검증 생략)', '| id | 심각도 | 위치 | 내용 | 수정 |', '|---|---|---|---|---|', ...skipped.map(row), '',
  `판정: ${verdict}`,
].join('\n')
const report = await agent(
  `${D}/_workspace/wf_audit_report.md 를 작성하라(디렉터리가 없으면 만든다). 내용: 범위 ${range}, 파일 ${files.length}개, 발견 ${all.length}→병합 ${ranked.length}→확인 ${confirmed.length}/반박 ${refuted.length}/미검증 ${unverified.length}. ` +
  `확인된 발견은 severity 순 표(id·파일:줄·claim·fix), 반박된 발견은 사유와 함께 별도 절, 미검증은 "통과 아님" 으로 명시. 마지막에 '판정: ' 줄 — critical/high 확인이 0이면 APPROVE, 있으면 REQUEST_CHANGES, 미검증이 전체의 30% 이상이면 UNVERIFIED. ` +
  `또 ${D}/_workspace/03_oracle_wf_audit.md 에 실행 요약(파일 수·에이전트 수·확인/반박/미검증 수)을 쓴다.\n\n확인: ${JSON.stringify(confirmed)}\n반박: ${JSON.stringify(refuted.map(f => ({ id: f.id, note: vmap[f.id] && vmap[f.id].note })))}\n미검증: ${JSON.stringify(unverified.map(f => f.id))}`,
  { label: 'report', agentType: 'audit-synthesizer' },
)
// report 에이전트가 실패(null)해도 reportMd 를 반환한다 — 메인 세션이 _workspace/wf_audit_report.md 로 저장

return {
  range, files: files.length, findings: all.length, ranked: ranked.length,
  confirmed: confirmed.length, refuted: refuted.length, unverified: unverified.length,
  report: `${D}/_workspace/wf_audit_report.md`, oracle: `${D}/_workspace/03_oracle_wf_audit.md`,
  report_written_by_agent: Boolean(report), verdict, skipped_low: skipped.length,
  reportMd: report ? undefined : reportMd,
  note: '파일럿 — 훅 가시성(roster)·eval 비교 후 확장 결정 (execution-modes.md §모드 A)',
}
