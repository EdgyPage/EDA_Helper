# The Copilot evaluation: cited sources, change-only rounds and testing sessions

Type: task
Status: open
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
