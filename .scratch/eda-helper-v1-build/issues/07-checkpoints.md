# Checkpoints

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/checkpoints.py`: each step saves what it made in the run folder with a fingerprint
of its inputs (the data versions it read, the Run file sections it reads, the Toolbox
version). Given a Workflow's step list and the saved checkpoints, say which step a run resumes
at: the first whose fingerprint doesn't match, and every step after it. Long steps
checkpoint after each Target and each model, so a stopped run resumes inside them. Save and
load a `records.StepResult` exactly. Report how far a run got, for `open_run` and the
notebook's first cell to print.

## Files

- `eda_helper/checkpoints.py`
- `tests/toolbox/test_checkpoints.py`

## Implements

v1-14 Q97 (fingerprints; skip matching steps, redo the first changed and all after; per-Target
and per-model checkpoints; resume after a crash or at a Decision; print how far it got); the v1
map's standing preference on Checkpoints.

## Done when

- Tests hold: a run stopped mid-step resumes at that step's last Target; changing one Run file
  section redoes the first step that reads it and every step after; changing the Toolbox version
  redoes all; a saved result loads back equal.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The "how far it got" text is
  what a user sees: the beginner reader reads it.

## Answer

Done, 2026-12-03, with `tdd` (each slice red, then green): `eda_helper/checkpoints.py` and
31 tests in `tests/toolbox/test_checkpoints.py`, which play the runner on a made-up
four-step Workflow in a temporary run folder.

- **Fingerprints:** `fingerprint_of(step, data_versions, sections, toolbox_version, *,
  earlier_fingerprint)`, the SHA-256 of all of them as JSON with keys sorted. The stub's
  signature gained the keyword-only `earlier_fingerprint` (the step before it, "" for the
  first): a step reads the earlier steps' results, so chaining makes a change to one step's
  inputs change its fingerprint and every later one's. Without it, a later step's saved
  Targets from before an earlier change would be reused. The runner (37) calls it so.
- **Resuming:** `steps_to_run(run_folder, steps, fingerprints)`, the first step with no
  finished Checkpoint under its fingerprint now, and every step after it.
  `saved_result(run_folder, step, fingerprint)` reads back a skipped step's result.
- **Inside a long step:** `write_piece_checkpoint(run_folder, step, fingerprint, piece,
  result)` saves one piece, a Target `("revenue",)` or a Target's model `("revenue", "ols")`;
  `piece_results(...)` gives the pieces saved under that fingerprint, in order, so the
  runner skips them. `write_checkpoint` saves the finished step and drops its pieces.
- **The file:** one JSON file per step, `checkpoints/<step>.json` in the run's folder,
  written beside and then moved into place, so a crash while writing keeps the last good
  one. One that can't be parsed is refused, saying to delete it.
- **Exact save and load:** every record of a `StepResult`; an Artifact's table column by
  column with its dtype (numpy numbers, yes/no, dates and time spans, text and mixed object,
  ordered or not categories, pandas' Int/Float/boolean/string/str), its row and column labels
  (a range, labels of any of those dtypes, a dated index's frequency); a sample's rows with
  their dtype; intervals as pairs. A table it can't hold exactly raises TypeError before
  writing. No pickle (the offline policy refuses it) and no `pd.read_*`.
- **How far a run got:** `progress_text(run_folder, steps, fingerprints)`, for `open_run`
  (32) and the notebook's first cell (48) to print: a heading (how many steps are done,
  and "Call run.go() to carry on at <step>"), then one line per step: done, next (with the
  pieces already done, or why it runs again from its start), to do (and "runs again,
  because a step before it runs again" where it ran before).

Shown by the tests the ticket names: stopped mid-step resumes at that step with its saved
Targets; each of four sections redoes its first reader and every step after; a new Toolbox
version redoes all; a result with every record and field, and a table of twelve dtypes,
loads back equal (`assert_frame_equal`, exact, and a type check on every value); plus the
fingerprint's inputs, stale pieces after an earlier change, the four progress texts
literally, the refusal and the TypeError. `tests/repo/` passes for these files; its two
standard checks fail only on `eda_helper/cache.py` (ticket 04, in progress). Not run here:
pandas 3.1.2 (CI's newest job), where text columns are dtype `str`, handled by its own
row in `SAVED_PANDAS_TYPES`.

## Comments

**R5, a text hash recurs.** `fingerprint_of` is the second SHA-256-of-JSON-text in the
Toolbox, beside 05's `run_file.hash_of` (33's Cleaning script hash will be the third). No
row is added here, as R5 and ticket 01's Answer say: the next ticket blocked by both 05 and 07
(32 or 37) adds the row, and could have `fingerprint_of` call the shared hash.

**Code review** (2026-12-03, `code-review`, fixed point `648803c`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis, fixed:
- "item" is a word the glossary says to avoid (for a Unit): renamed "piece"
  (`write_piece_checkpoint`, `piece_results`), as "part" is the Split's;
- the local `saved` named a whole step file beside `saved_result`, a result: now
  `step_file`, `_read_step_file`, `_write_step_file`;
- the finished-under-this-fingerprint test was written three times: `_is_finished_under`.

Standards axis, answered and left:
- `_result_from`'s hint is the shape `_result_json` writes, narrower than `object` read from
  JSON: kept, as it says what the value is;
- the helpers that turn loaded fields back into records change the dict they are given: each
  dict is fresh from JSON and used once;
- step files as plain dicts with string keys: "No abstraction to study first".

Spec axis, fixed:
- `asdict` deep-copied an Artifact's table and a sample's rows only to replace them: each
  is set aside before `asdict` now;
- "loads back exactly" claimed more than JSON values give: the module docstring now says
  JSON values (a Proposal's change, a test result) come back as JSON keeps them, a tuple
  inside them as a list, as `records.py` asks them to be JSON values.

Spec axis, answered and left:
- "stops at a Decision resumes there": the runner (37) knows the open Decisions; a step that
  made Proposals has finished and is saved, and after `decide` the steps that read
  `decisions` get new fingerprints. Whatever the notebook prints of open Decisions is 37's
  and 48's, beside this text;
- no structured "how far" value: `steps_to_run` and `piece_results` are it; the text is for
  people;
- `earlier_fingerprint`, the atomic write, the refusal, pieces starting afresh: see Answer;
- each piece rewrites the step's file (quadratic in pieces): pieces are Targets times
  models, dozens, each holding summary tables; a finished step keeps its result once;
- a hand-edited file that parses but lacks a key, or a runner that leaves out a step's
  fingerprint, raises Python's KeyError: a bug, not a user's mistake.

**Beginner reader** (2026-12-03, Opus, on the four progress texts, the docstrings and the
refusal): [report](../reports/07-beginner-reader.md). Eight stops; done:
- stops 1 and 6: "Call run.go() to carry on at <step>"; all done says "run.go() has no step
  left to run";
- stop 3: pieces read "revenue with ols; revenue with gamma. It keeps those and does the
  rest.";
- stops 4 and 5, costliest: "runs again from its start, because something it reads (a
  dataset, a Run file section, an earlier step's result) or the Toolbox's version has
  changed since it ran", and "runs again, because a step before it runs again";
- stop 8 and the understated refusal: "Delete it, and the next run.go() does the step <step>,
  and every step after it, again.";
- "loads back exactly": now "as it was saved", with what JSON values give.
Left: stop 7, the module docstring's references, are for the Toolbox's maintainers, not a
user. Which input changed isn't named: only the fingerprint is saved, not the inputs.

**For the user: the glossary's Checkpoint.** `CONTEXT.md` says a run "resumes after the
last step it finished"; it resumes at the first step whose saved Checkpoint no longer
matches its inputs, which may come before the last one finished. A glossary change is the
user's: perhaps "...so a run that stops or crashes resumes at the first step whose inputs
have changed since it was saved, or that didn't finish."
