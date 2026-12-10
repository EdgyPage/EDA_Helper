export const meta = {
  name: 'phased-build',
  description: 'Build build-map tickets in fresh-context phases: tests, implement, suite and fix, review, reader, finish',
  whenToUse: 'One stage of a build map: args names the tickets, each with a prepared worktree',
  phases: [
    { title: 'Tests', detail: 'failing tests for the ticket' },
    { title: 'Implement', detail: 'make them pass, touched test files only' },
    { title: 'Suite', detail: 'whole suite, then a fresh fixer per round of failures' },
    { title: 'Review', detail: 'Standards and Spec reviewers, then a fixer' },
    { title: 'Reader', detail: 'beginner reader, then a wording fixer' },
    { title: 'Finish', detail: 'last suite, status, commit' },
  ],
}

// args: { tip, python, scratch, workers, build: '.scratch/eda-helper-v0.2-build',
//         decisions: '.scratch/eda-helper-v0.2/issues', tag: '0.2-build',
//         tickets: [{ n, file, worktree, full, userFacing, from }], checkpoints }
// from: the phase a ticket resumes at ('implement', 'nearby', 'review', 'reader' or 'finish'),
// when a stopped build's earlier phases are already in its worktree; omitted, it starts at 'tests'.
// checkpoints: true where the build map runs the repo-wide suites only at its checkpoints, so a
// ticket finishes on the tests near its change instead of the whole plain suite.
const { tip, python, scratch, workers, build, decisions, tag, checkpoints } = args

const RULES = (t) => `You build ONE PHASE of build ticket ${t.n}, \`${t.file}\`, in the git worktree
\`${t.worktree}\`. Start every Bash command with \`cd "${t.worktree}" && \`. Run Python as
\`"${python}"\`, never a bare \`python\`. Scratch files go in \`${scratch}/t${t.n}\`.

You start fresh: earlier phases' work is in the worktree (\`git status\`, \`git diff ${tip}\`) and
their notes are in the ticket's \`## Comments\`. Do this phase only.

Keep your context small, since every call re-sends all you've read:
- grep -n for a name, then Read only those lines (offset/limit); read a whole file only if short;
- send test output to a file and read only the failures
  (\`... -q -p no:cacheprovider > "${scratch}/t${t.n}/out.txt" 2>&1; tail -5 ...\`, then
  \`grep -n -A12 "^____\\|^E " ... | head -80\`);
- make a repeated mechanical edit with one script, not one Edit per site;
- run long commands in the foreground with a timeout; never poll background output.

Run tests sparingly: a pytest call whose tests use an explore walk fixture costs many minutes.
While you work, run only the tests in question by node id (\`file::test\`) or \`-k\`, never a
whole test file, and never \`--full\`; make a batch of edits, then run once. The workflow runs
the files near the change itself, once, after this phase.

Change only the ticket's \`## Files\`, plus these routine edits outside them, each noted in one
line under the ticket's \`## Comments\`: updating a caller, in any file, to a signature or return
type the ticket changed; updating an expectation in another test that the ticket's new behaviour
makes wrong (never one the tests phase wrote, never to hide a regression); regenerating \`eda_helper/dashboard.html\` (\`-m eda_helper.dashboard\`) or \`eda_helper/guide.html\` (\`tools/build_guide.py\`); setting \`docs/copilot-eval.md\`'s task counts to the tasks the ticket added; measuring a new test file's time for CI's shards (run it with \`--full --durations=0 > <scratch file>\`, then \`tools/ci_shards.py measure-log <that file>\`, which updates \`tests/file_seconds.json\`); shrinking
a \`LEFT_FOR_THEIR_TICKETS\` counter in \`tests/repo/\` for a break the ticket fixed. Leave any
other outside edit undone and list it in your reply. After creating a new file, run
\`git add -N <file>\` so diffs show it. Never commit (unless told), push, merge or switch branches.`

const SUITE = {
  type: 'object',
  properties: {
    passed: { type: 'boolean' },
    summary: { type: 'string', description: 'the pytest summary line' },
    failures: { type: 'array', items: { type: 'object', properties: {
      test: { type: 'string' }, error: { type: 'string', description: 'the assertion or error, at most 6 lines' } },
      required: ['test', 'error'] } },
  },
  required: ['passed', 'summary', 'failures'],
}
const NOTE = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'what this phase did, at most 120 words' },
    outsideFiles: { type: 'array', items: { type: 'string' }, description: 'edits outside Files left undone, each with why' },
    blocked: { type: 'boolean', description: 'true when a failure is left that only an edit you may not make would fix' },
  },
  required: ['summary', 'outsideFiles'],
}
const DONE = {
  type: 'object',
  properties: {
    commit: { type: 'string' },
    summary: { type: 'string', description: 'what the ticket changed, at most 150 words' },
    tests: { type: 'string' },
    outsideFiles: { type: 'array', items: { type: 'string' } },
    forUser: { type: 'array', items: { type: 'string' }, description: 'anything only the user can decide' },
  },
  required: ['commit', 'summary', 'tests', 'outsideFiles', 'forUser'],
}

const SMELLS = `Baseline smells, each a judgement call that a documented repo standard overrides:
Mysterious Name, Duplicated Code, Feature Envy, Data Clumps, Primitive Obsession, Repeated
Switches, Shotgun Surgery, Divergent Change, Speculative Generality, Message Chains, Middle Man,
Refused Bequest.`

// The test files near the ticket's change, by name: each test file it changed or added, and the
// test file of each Toolbox module it changed or added.
const testsByName = (t) =>
  `{ git diff --name-only ${tip}; git ls-files --others --exclude-standard; } | sort -u > "${scratch}/t${t.n}/changed.txt"; ` +
  `{ grep -E '^tests/.*/test_[^/]*\\.py$' "${scratch}/t${t.n}/changed.txt"; ` +
  `grep -E '^eda_helper/[^/]*\\.py$' "${scratch}/t${t.n}/changed.txt" | sed -E 's#^eda_helper/(.*)\\.py$#tests/toolbox/test_\\1.py#'; } ` +
  `| sort -u | while read -r f; do [ -f "$f" ] && echo "$f"; done > "${scratch}/t${t.n}/nearby.txt"`

// The test files near the ticket's change. Where the main checkout holds a test map
// (tools/test_map.py, `.test-map/map.json`), it is first brought in step with the main
// checkout's tree: `status` there, and on drift `update` (which reruns only what the drift
// needs, under the map's lock, so builders never write it at once). Then the map's selection:
// the files whose tests ran the changed functions or use its changed top-level names, with
// those by name; an entry that has drifted from the ticket's base is not used, but its module's
// test file by name. Its notes (unreached code, a drifted entry) go to map-notes.txt.
// Otherwise, or if any step fails, those by name. tests/repo (the repo's own fast checks) is
// added by the 'nearby' scope.
const nearbyTests = (t) => {
  const dir = `${scratch}/t${t.n}`
  const tool = `"${python}" tools/test_map.py`
  return `main="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"; ` +
    `map="$main/.test-map/map.json"; ` +
    `if [ -f tools/test_map.py ] && [ -f "$main/tools/test_map.py" ] && [ -f "$map" ] && ` +
    `{ (cd "$main" && ${tool} status > "${dir}/map-status.txt"); s=$?; ` +
    `[ $s = 0 ] || { [ $s = 1 ] && (cd "$main" && ${tool} update > "${dir}/map-update.txt" 2>&1); }; } && ` +
    `git diff -U0 ${tip} > "${dir}/change.diff" && ` +
    `${tool} select --map "$map" --new $(git ls-files --others --exclude-standard) ` +
    `< "${dir}/change.diff" > "${dir}/selected.txt" 2> "${dir}/map-notes.txt"; ` +
    `then { grep -vx tests/repo "${dir}/selected.txt" || true; } > "${dir}/nearby.txt"; else ${testsByName(t)}; fi`
}

// Three scopes, each run at most once per green: 'nearby' (the files near the change, before
// review, and again at the end under checkpoints), 'whole' (the plain suite, once at the end
// unless the map runs it only at checkpoints), 'slow' (--full over the nearby files, at
// the end, for a ticket that changes memory, run time, Report size or a whole Workflow's run).
// The whole --full suite runs once on dev after merges, not per ticket.
// 'failed' reruns only the tests the last run failed, by node id, after a fix round; 'slow' runs
// only the slow tests near the change (--slow-only), since its plain tests have just passed.
const suiteCommand = (t, scope) => {
  const pytest = `"${python}" -m pytest -n ${workers} -q -p no:cacheprovider -rfE`
  if (scope === 'whole') return pytest
  if (scope === 'failed') return `${pytest} $(cat "${scratch}/t${t.n}/failed.txt")`
  const files = `$(cat "${scratch}/t${t.n}/nearby.txt")`
  return `${nearbyTests(t)} && ${pytest}${scope === 'slow' ? ' --full --slow-only' : ''} ${files}${scope === 'nearby' ? ' tests/repo' : ''}`
}

// A fingerprint of the ticket's code and tests (the change, leaving out the ticket's own notes),
// so a run is skipped when nothing it tests has changed since it last passed.
const fingerprint = (t) =>
  `git -C "${t.worktree}" diff ${tip} -- . ':!.scratch' | sha1sum | cut -c1-40`

// The shell line a suite phase runs: skips a scope whose last green run saw this same code,
// and records the code's fingerprint on each green run.
const runCommand = (t, scope) => {
  const dir = `${scratch}/t${t.n}`
  const green = `${dir}/green-${scope}.txt`
  const run = `${suiteCommand(t, scope)} > "${dir}/suite.txt" 2>&1; code=$?; echo "exit $code" >> "${dir}/suite.txt"; ` +
    `[ $code = 0 ] && ${fingerprint(t)} > "${green}"`
  return `cd "${t.worktree}" && mkdir -p "${dir}" && ` +
    `if [ -f "${green}" ] && [ "$(${fingerprint(t)})" = "$(cat "${green}")" ]; then ` +
    `echo "unchanged since this scope last passed: skipped" > "${dir}/suite.txt"; echo "exit 0" >> "${dir}/suite.txt"; ` +
    `else ${run}; fi; true`
}

async function runSuite(t, scope) {
  return agent(`${RULES(t)}

This phase only runs tests and reports; change nothing. Run, with a 40-minute timeout:
\`${runCommand(t, scope)}\`
The last line holds pytest's exit code: 0 is a pass, whatever else the output shows or lacks
(a run skipped because nothing it tests changed since it passed says so, and exits 0).
On a fail, list the FAILED and ERROR lines (\`grep -E "^(FAILED|ERROR)"\`) and read each one's
assertion. Report every failing test, and write their node ids, one per line, to
\`${scratch}/t${t.n}/failed.txt\`.`,
    { label: `${scope} ${t.n}`, phase: 'Suite', schema: SUITE, effort: 'low', agentType: 'builder' })
}

// Per ticket, what the old one-agent build hid: how many fix rounds the suite took, and how
// long each reviewer's report ran, returned with the results to compare approaches.
const stats = {}
const statsOf = (t) => (stats[t.n] ??= { fixRounds: 0, standardsWords: 0, specWords: 0, readerWords: 0 })
const words = (text) => (text ?? '').split(/\s+/).filter(Boolean).length

// At most 3 fix rounds per ticket over the whole build, and none after a fixer is blocked:
// a failure only an outside edit fixes goes to the maintainer, not to another fresh fixer.
const MAX_FIX_ROUNDS = 3
const blocked = {}

// Runs the scope once; after each fix round only the tests that failed rerun. The finish's run
// of the tests near the change then catches anything a fix broke elsewhere.
async function suiteUntilGreen(t, scope) {
  let first = true
  for (;;) {
    const result = await runSuite(t, first ? scope : 'failed')
    first = false
    if (!result || result.passed || blocked[t.n] || statsOf(t).fixRounds >= MAX_FIX_ROUNDS) return result
    statsOf(t).fixRounds += 1
    const round = statsOf(t).fixRounds
    log(`ticket ${t.n}: ${result.failures.length} failing, fix round ${round}`)
    const note = await agent(`${RULES(t)}

This phase fixes the failing tests below, nothing else. Find each failure's cause in the
ticket's change (\`git diff ${tip}\`) and fix the code, or the test where the ticket's new
behaviour makes the old expectation wrong. Rerun only those tests, by node id, until they pass.
Never weaken a test the tests phase wrote (its diff: \`${scratch}/t${t.n}/tests-phase.diff\`) to
make it pass: no loosened assertion, deleted test or case, or wider tolerance. If such a test is
right, fix the code; if it is truly wrong, say why in one line under the ticket's Comments.
If a failure is left that only an edit you may not make would fix, set blocked and say which edit.

${result.failures.map(f => `- ${f.test}: ${f.error}`).join('\n')}`,
      { label: `fix ${t.n} r${round}`, phase: 'Suite', schema: NOTE, agentType: 'builder' })
    if (note?.blocked) {
      blocked[t.n] = true
      log(`ticket ${t.n}: blocked, for the maintainer: ${note.summary}`)
    }
  }
}

const PHASES = ['tests', 'implement', 'nearby', 'review', 'reader', 'finish']
const runs = (t, phase) => PHASES.indexOf(t.from ?? 'tests') <= PHASES.indexOf(phase)

const results = await pipeline(
  args.tickets,

  t => !runs(t, 'tests') ? { summary: "written earlier: see the ticket's Comments" } : agent(`${RULES(t)}

PHASE: TESTS. Read the ticket, the build map's Notes it needs
(\`${build}/map.md\`), and the \`## Answer\` and \`## Comments\` of each
decision ticket it cites (\`${decisions}/\`), reading by section. Write the
tests that pin what the ticket's "What to build" and "Done when" ask, test-first: through each
module's public interface, on synthetic data the test makes. Run them: each must fail for the
reason that the behaviour is missing, not on a typo. Add one line to the ticket's Comments naming
the tests and the seam they test. Write no implementation. Last, save the tests' diff for later
phases: \`git diff ${tip} > "${scratch}/t${t.n}/tests-phase.diff"\`.`,
    { label: `tests ${t.n}`, phase: 'Tests', schema: NOTE, agentType: 'builder' }),

  (tests, t) => !runs(t, 'implement') ? tests : agent(`${RULES(t)}

PHASE: IMPLEMENT. The tests phase wrote failing tests (its note: ${tests?.summary ?? 'see Comments'}).
Implement the ticket so they pass, following \`docs/agents/standards.md\` (read only the sections
you need). Rerun only the tests the tests phase wrote (their node ids, from
\`${scratch}/t${t.n}/tests-phase.diff\`) until they pass. Add one line to the
ticket's Comments on what you built and any choice the ticket left open.`,
    { label: `implement ${t.n}`, phase: 'Implement', schema: NOTE, agentType: 'builder' }),

  async (_, t) => ({ nearby: runs(t, 'nearby') ? await suiteUntilGreen(t, 'nearby') : null }),

  async (suites, t) => {
    if (!runs(t, 'review')) return { suites }
    const diff = `\`git -C "${t.worktree}" diff ${tip}\` (the ticket's whole change; new files show via git add -N)`
    const [standards, spec] = await parallel([
      () => agent(`Review the change ${diff} against this repo's standards:
\`docs/agents/standards.md\` and \`AGENTS.md\`. Report, per file and hunk, (a) every place it breaks
a documented standard, citing the rule, and (b) any baseline smell, naming it and quoting the
hunk. Documented breaches can be hard; smells are judgement calls. Skip what tooling enforces.
Under 400 words. ${SMELLS}`, { label: `standards ${t.n}`, phase: 'Review', agentType: 'review-standards' }),
      () => agent(`Review the change ${diff} against its spec, the ticket \`${t.worktree}/${t.file}\`
read with its map \`${t.worktree}/${build}/map.md\` and the decision tickets
it cites. Report (a) requirements missing or partial, (b) behaviour not asked for, (c)
requirements implemented wrongly, quoting the spec line for each, and (d) any test the tests phase
wrote (\`${scratch}/t${t.n}/tests-phase.diff\`) that was later loosened or removed, quoting both
versions. Under 400 words.`,
        { label: `spec ${t.n}`, phase: 'Review', agentType: 'review-spec' }),
    ])
    const fixed = await agent(`${RULES(t)}

PHASE: REVIEW FIXES. Two reviewers read the ticket's change. Fix each finding that holds; answer
each you decline, in one line under the ticket's Comments with why. Rerun only the tests you touch, by node id.

## Standards
${standards ?? '(no report)'}

## Spec
${spec ?? '(no report)'}`, { label: `review fixes ${t.n}`, phase: 'Review', schema: NOTE, agentType: 'builder' })
    statsOf(t).standardsWords = words(standards)
    statsOf(t).specWords = words(spec)
    return { suites, fixed }
  },

  async (prior, t) => {
    if (!t.userFacing || !runs(t, 'reader')) return prior
    const report = await agent(`Read what a user sees that build ticket ${t.n} (\`${t.worktree}/${t.file}\`)
changes, in the worktree \`${t.worktree}\`: the diff is \`git -C "${t.worktree}" diff ${tip}\`.
Read the changed docstrings, printouts, refusals, Report sentences and guide or Copilot text as
your agent definition describes, and report every place you had to stop and study.`,
      { label: `reader ${t.n}`, phase: 'Reader', agentType: 'beginner-reader' })
    statsOf(t).readerWords = words(report)
    const fixed = await agent(`${RULES(t)}

PHASE: WORDING. Save the beginner reader's report below verbatim as
\`${build}/reports/${t.n}-beginner-reader.md\` and link it from the ticket.
Fix its small wording stops yourself. A fix that would change what a sentence claims you leave
undone and list in outsideFiles as "for the user: ...". Rerun only the tests you touch, by node id.

${report ?? '(no report)'}`, { label: `wording ${t.n}`, phase: 'Reader', schema: NOTE, agentType: 'builder' })
    return { ...prior, reader: fixed }
  },

  async (prior, t) => {
    // The plain suite (or, under checkpoints, the tests near the change) once, then, where the
    // ticket asks for it, the slow tests near the change.
    const blockedResult = { passed: false, summary: 'blocked: see the fix notes in the ticket' }
    const finalScope = checkpoints ? 'nearby' : 'whole'
    const fast = (blocked[t.n] ? null : await suiteUntilGreen(t, finalScope)) ?? blockedResult
    const full = !t.full ? null
      : !fast.passed ? fast
      : (blocked[t.n] ? null : await suiteUntilGreen(t, 'slow')) ?? blockedResult
    return agent(`${RULES(t)}

PHASE: FINISH. The suite ${fast?.passed ? 'passed' : 'did NOT pass: ' + (fast?.summary ?? '')}${t.full ? `; the slow tests near the change ${full?.passed ? 'passed' : 'did NOT pass'}` : ''}.
${fast?.passed && (!t.full || full?.passed) ? `Set the ticket's \`Status: resolved\`. Check the ticket's
Comments answer every review finding. Then commit everything (\`git add -A && git commit\`, never
--no-verify; the repo's configured no-reply email), with a message in the repo's style
(\`feat(${tag}): ${t.n} ...\`) ending with the line
\`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\`. Report the commit hash.` : `Do not commit.
Report commit as "none" and say in summary what still fails.`}
Gather from the ticket's Comments: every outside edit made or left undone, and anything only the
user can decide.`, { label: `finish ${t.n}`, phase: 'Finish', schema: DONE, agentType: 'builder' })
  },
)

return results.map((r, i) => ({
  ticket: args.tickets[i].n,
  stats: stats[args.tickets[i].n] ?? null,
  ...(r ?? { commit: 'none', summary: 'dropped: a stage threw' }),
}))
