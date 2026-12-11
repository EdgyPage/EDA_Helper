# The Copilot evaluation: cited sources, change-only rounds and testing sessions

Type: task
Status: resolved
Blocked by: 39

## What to build

The user, 2026-12-11:
- "I want the copilot answers to cite their sources so we can make targeted edits to the
  documentation."
- "Only test what changed during edit sessions and full sweep only twice (start and end) for
  a testing session where the end of the last suite of tests are the start of the newest
  suite (so no redundant testing)."
- After reading the comparison with SQL-Composer: "build out your implementation for the
  copilot changes".

SQL-Composer's evaluation (`../SQL-Composer/docs/copilot-eval.md`, `tools/copilot_eval.py`,
`tools/eval_sources.py`) is the model for part 1. Port its behaviour, not its code shape: this
repo's `tools/copilot_eval.py` and `docs/copilot-eval.md` stay the one place for the
evaluation.

### 1. Cited sources, kept and reported

Every reply ends with a `Used:` line, such as `Used: 05:P3, 24:R6`, as
`.claude/agents/copilot-proxy.md` asks. Today `copilot_eval.py` deletes that line before
scoring (`USED_LINE`) and keeps nothing of it.

- When a round is scored, keep one row per new reply in `.eval-local/copilot/sources.csv` (it
  is git-ignored like the rest of `.eval-local/`): round, arm, task, split, passed, the ids
  it cited, the ids it cited that no loaded file defines, and a hash of the text it loaded.
  A reply from the memo is not kept again.
- A reply with no `Used:` line counts as "no source": noted, not a failure.
- An id that no loaded file defines is flagged in the score output, by task.
- A new `sources` command prints the targeted-edit list:
  - per cited id, how many failing replies cite it against how many passing replies, ranked
    by the share of failures that cite it, highest first;
  - the failing replies that cited nothing;
  - the unknown ids.

  It can be limited to a round, or to the latest round of each arm. It must name the file
  and id, such as `05:R14`, so the person can open the rule.
- The score step's printout ends with the top few failing-cited ids, so each round points at
  its likely edit.

### 2. Change-only rounds: say why each task is asked

The memo already reruns only tasks whose request or loaded text changed (`memo_path`'s key).
Two gaps:
- The plan prints "no reply kept for this text" for every ask. Say which input changed instead:
  - no reply was ever kept for this task;
  - the task's request changed;
  - a loaded Copilot file changed (name the file or files);
  - `--fresh`.

  This needs the previous key's parts kept beside each memo reply. Find the cheapest sound
  way.
- A change to the Toolbox's public names or the Run file's shape changes no memo key, though
  `stamp_of` counts it for an export. Decide whether those should re-ask the tasks that
  depend on them. If they should, which tasks? If all of them, say so and why. Record the
  decision in `docs/copilot-eval.md`.

### 3. Testing sessions: a full sweep at the start and the end, and none redundant

A testing session is one stretch of Copilot file edits. Its rules:
- **Start:**
  - A full sweep runs: a held-out round of every file, in each of arms C and R.
  - When the newest full sweep on record was scored on the same inputs (the same `stamp_of`),
    it is the start and nothing reruns.
- **During:**
  - Only change-only rounds run: the memo re-asks only what an edit changed.
  - Dev tasks are tuned on.
  - Held-out tasks are never tuned on, as now.
- **End:** one full sweep runs on the files as they now are, and becomes the next session's
  start.

Commands: `session start`, `session end` and `session status`. Keep them few; fold them into
existing commands if that's cleaner.
- `session start` either says the last full sweep stands, or plans the sweep that must run.
- `session status` says:
  - whether a session is open;
  - which files changed since its start;
  - which tasks a change-only round would ask now.
- `session end` plans the end sweep.

A full sweep is still built from the memo: it asks only tasks whose inputs changed. "Full"
means every held-out task is scored on the current text, not that every task is re-asked.
State this plainly in the doc.

**The export gate (`export_problems`).** Its rule stays: a held-out round of every file, on dev
as it is now, for each required arm, with a pass rate no lower than the last export's. State
that a session's end sweep is that round, so an export straight after a session runs nothing
new.

## Not in scope

The cheapest-model ladder, per-round budget caps, an A1 baseline arm and generated Copilot
files: SQL-Composer has them. List them in this ticket's Comments as possible later work, and
build none of them.

## Files

- `tools/copilot_eval.py`
- `tests/repo/test_copilot_eval.py`
- `docs/copilot-eval.md`
- `.claude/agents/copilot-proxy.md`, only if the `Used:` line's format needs saying more
  exactly

## Done when

- Tests, written first, cover each of these:
  - citations kept;
  - an unknown id flagged;
  - "no source" counted;
  - the `sources` ranking;
  - the plan's reason for each ask;
  - a session whose start reuses the last sweep;
  - a session's status naming the changed files and tasks;
  - an end sweep that becomes the next start;
  - the export gate passing straight after a session end with no new asks.
- The existing rounds `2026-12-10-c2` and `2026-12-10-r2` in `.eval-local` can be rescored to
  fill `sources.csv`. Do this, and give the `sources` output in the Comments.
- `docs/copilot-eval.md` describes the session, the sources report and the reasons, in the
  repo's instruction-rule style (`docs/agents/instruction-rules.md`).
- `tests/repo` passes, and the code review has run with this ticket as its spec.

## Comments

- Tests phase: `tests/repo/test_copilot_eval.py` adds 11 tests through `copilot_eval`'s seams
  (`score_round` and `sources.csv` with `SOURCE_FIELDS`, `main(["sources", "--round"/"--latest"])`,
  `plan_round`'s `Asked.reason` and `plan`, `main(["session", "start"|"status"|"end"])`,
  `export_problems`): citations kept, an unknown id flagged by task, "no source" counted, the
  ranking, each ask's reason, a start reusing the last sweep, status naming files and tasks, an end
  sweep becoming the next start, and the export gate after a session's end. Ids are kept as
  `02:R1`, space-separated; a bare id is read as the one loaded file's. The public-names /
  Run-file-shape re-ask decision is left to the build (not pinned).
- Implement phase: `tools/copilot_eval.py` keeps a `sources.csv` row per new reply (`Cited`,
  `cited_in`, `defined_ids`: ids are `**R1**`, `| P1 |` and `### W1` lines; a bare id is the
  first loaded file's), notes unknown ids and "no source" in the score report and ends it with
  the top 3 failing-cited ids; adds `sources [--round R | --latest]` (latest = each arm's latest
  round that asked anything) and `session start|status|end` (state in
  `.eval-local/copilot/session.json`; status plans change-only dev rounds of arms C and R). Each
  memo reply now keeps `input: <name> <hash>` lines (`memo_inputs`), and `ask_reason` compares
  them with the task's newest memo file; a memo kept before this says it can't tell which input
  changed. Decision, recorded in `docs/copilot-eval.md`: a public-name or Run-file-shape change
  re-asks nothing, since the proxy never sees them and every round rescores its memo replies on
  the Toolbox as it is; the stamp still makes a new full sweep needed. Not done here: rescoring
  `2026-12-10-c2`/`-r2` in the main checkout's `.eval-local` (outside this worktree) for the
  `sources` output. Possible later work, not built: the cheapest-model ladder, per-round budget
  caps, an A1 baseline arm, generated Copilot files.
- Fix phase: `test_dashboard.py::test_a_take_away_offers_only_the_run_tables_the_graph_menu_draws_from_that_it_holds`
  failed once with `KeyError: 'run_tables'` but passes by node id and with every `take_away`
  test; this ticket touches neither `eda_helper/` nor that test, so nothing was changed for it.
- Review fixes: `session_text` split into `start_session`, `end_session` and `session_status`
  over a `session_state` reader and a `write_session` step; `sweep_text` now only words a
  `full_sweep` (the per-arm `held_out_result` dict), and each caller decides whether it stands.
  `main` is back to one `elif` chain (the lambdas broke "a lambda only as a `key=`"); new
  `batch_text` and `collect_text` keep it under ruff's branch limit. `pass_text`/`row_passed`
  hold the pass/fail spelling of `sources.csv`, `file_number` the `NN` of a file's name, and
  `append_source_row` the sources row, so `score_round` binds `score` and `cited` once.
  `sources_text` is split into `source_rows` and `cited_ranking`, which counts with two named
  `Counter`s; the four dense comprehensions `test_standard` found are gone. `ask_reason`'s
  list is `changes` and its fallback an `if`. The parser's `which` group is `rounds`.
- `session start` with a session still open now says it restarts it (`docs/copilot-eval.md`
  says so too). Declined resetting nothing: `test_a_session_s_end_sweep_becomes_the_next_session_s_start`
  starts again over a session `end` left open and needs the new baseline.
- Declined: `ask_reason`'s mtime order of memo files. The memo's `asked:` line holds only the
  day, and the memo is local and never copied, so mtime is the finest order kept; a wrong pick
  only words the reason, never what is asked.
- Declined: the "order of the files loaded changed" and old-memo fallbacks. The key changes
  with no request or file hash changed only when the order does, and a memo kept before this
  ticket holds no input hashes; both say the truth rather than one of the four reasons.
- Declined: the tests' `is_pass`, `answered_round`, `sources_of` and `session` helpers. They
  are the tests phase's, which this phase doesn't rewrite; `scored_round` scores but keeps no
  answers file, which the sources tests need.
- Checked: CONTEXT.md lists neither "sweep" nor "testing session" as a word to avoid ("session"
  is avoided as a word for a Sitting; the testing session is the dev-only evaluation's).
- Still not done (outside this worktree): rescoring `2026-12-10-c2` and `-r2` in the main
  checkout's `.eval-local` and pasting the `sources` output here; the merger runs
  `tools/copilot_eval.py score 2026-12-10-c2`, `score 2026-12-10-r2`, then `sources --latest`.

- **Rescored on merge** (2026-12-11, maintainer): `score 2026-12-10-c2` gives 78 of 81 and
  `score 2026-12-10-r2` gives 72 of 81; `sources --latest` keeps 119 replies, 12 failing, none
  citing nothing and no unknown ids. Cited most by failing replies, each by 2 of 12: 00:P7,
  00:P1, 24:R7, 24:R1, 00:P5 (the routing of refusals and of starting a run); then file 10's
  P1, R1, R2, R4 and W2, cited only by failing replies (T1005 answered from 10, not 19).
- **Confirmed** (the user, 2026-12-11: "Yes, skip re-asks"): a change to the public names or
  the Run file's shape re-asks no task; the stamp still asks for a full sweep before an export.
