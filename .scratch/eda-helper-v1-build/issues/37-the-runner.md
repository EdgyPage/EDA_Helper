# The runner and the Run's public names

Type: task
Status: resolved
Blocked by: 05, 06, 07, 09, 32

## What to build

`eda_helper/run.py`: the Run and the one runner that writes everything.

- `run.apply_edit(path)`: refuses if the Run file changed since the edit's base hash, shows what
  will change, writes the new Run file and keeps the old one in the run's history (ticket 05's
  reader does the reading).
- `run.go()`: runs the Workflow's steps (ticket 09's list) in order to the next open Decision or
  the end, resuming at the first step without a matching checkpoint; checkpoints after each step,
  Target and model; prints progress per step and per Target; records each step's run time and
  memory peak for the Report.
- `run.decide(proposal_id, answer, reason=...)` and `run.accept_all()`, which writes "accepted
  in bulk" Decisions, never accepts a Proposal carrying a Refuse check (a Run plan's,
  `records.py`), and needs a reason for a Warn.
- The runner calls each step with its `StepInputs`, takes its `StepResult`, and writes the
  Artifacts (ticket 06's writer), the Proposals and stale Decisions into the Run file, the
  Lineage (refusing a new column without a change record), and the checkpoints. Every Run file
  input is a list: it loops over datasets, Split folders, Targets and graphs, checkpointing each
  item. No suite step runs before the Run plan's Decision. It counts each opening of the
  Confirmation part and warns past one. One run writes one Report.

## Files

- `eda_helper/run.py`
- `tests/toolbox/test_run.py`

## Implements

v1-16 Q101 (`apply_edit`, `go`, `decide`, `accept_all`), Q102 (one runner writes everything;
steps write nothing), Q104 (refuse a new column without a change record), Q106 (lists and
batches, a Report per run); v1-19 Q58 (`apply_edit`); v1-14 Q96-Q98 (Proposals, Decisions,
stale, checkpoints, bulk accept); v1-31 Q131 (the gate); v1-13 Q48 (count Confirmation
openings, warn past one); v1-30 Q123 (step time and memory; progress prints).

## Done when

- Tests hold, with stub steps on synthetic data and no Workflow's real steps: `go` stops at a
  Decision and resumes after `decide`; a crash mid-step resumes there; `accept_all` refuses a
  Refuse; a step adding a column without a change record is refused; a second Confirmation
  opening warns; an edit on a changed base is refused.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Prints, warnings and refusals
  are what a user sees: the beginner reader reads them.

2026-12-03, from build 07 (`526a023`): `checkpoints.fingerprint_of` takes `earlier_fingerprint`,
the fingerprint of the step before, so a later step never reuses Targets saved before an
earlier step changed. The runner calls it that way. The text hash now recurs (05's Run file
hash, 07's fingerprint): by R5, add its row to the standards' table here or in 32.

2026-12-03, from build 09 (`ae2a1bf`): add the test that every step's `reads` entry in
`workflows.py` is a real Run file section (`run_file.SECTIONS`). Every ◆ step stops the run until
all its Proposals have a Decision; the Report is `Workflow.report`, run after the last step.

## Answer

Done, 2026-12-04, with `tdd`: `tests/toolbox/test_run.py` (39 tests) was written first and 37
of them failed on the stub (the two that passed hold the Workflows' `reads` and the banned
words, which held already). `eda_helper/run.py` then made them pass. Every test runs a made-up
Workflow of stub steps, put in place of explore's with `monkeypatch`, in a new Study. No
Workflow's real steps run.

- **`run.go()`** walks the Workflow's steps in order. A step whose Checkpoint matches its
  fingerprint is skipped, and its result is read back. Fingerprints come from
  `study.step_fingerprints_of`, each chained from the one before (build 07), and are worked out
  again after each Run file write. A step is called in **pieces**:
  - a non-Decision step that reads `objective` runs once for each Target, with the Objective
    narrowed to that Target and its own hypotheses;
  - one that reads `inputs` runs once for each Split folder, as a batch;
  - a Decision step runs once, on every Target.

  Each piece is checkpointed as it finishes, so a crash resumes at the piece it stopped on.
  For each piece, the runner:
  - refuses a column added or changed without a complete change record
    (`lineage.check_change_records`), or made from a Proposal no Decision accepts, before
    anything is written;
  - writes its Artifacts (`artifacts.write_artifact`, into `packet/`);
  - records its seconds and Python's memory peak (`tracemalloc`) in `run-record.json`;
  - counts each opening of the Confirmation part (the `confirmation` step), warning past one
    per Target;
  - prints its progress.

  Once every piece is done, it writes the step's Proposals, marking stale Decisions first
  (`run_file.mark_stale_decisions`), and saves the step's Checkpoint. At a Decision step it
  stops while any Proposal has no Decision or a stale one, and at a rejected Run plan. It
  prints each open Proposal's id, columns, change, evidence and checks, and how to answer.
  It refuses a Decision that its Proposal's checks don't allow, wherever it was written. At
  the end it writes one `report.html` from `Workflow.report`. Every call writes the run's
  Lineage (`lineage.json` in the run's folder) and calls `study.write_overview`.
- **`decide`** writes accept, reject, or "change" with the value, plus a reason and today's
  date. It refuses an unknown id (listing the open ones), "change" without a value, a Refuse
  going ahead, and a Warn without a reason. The Run plan is checked by
  `run_plan.check_run_plan_decision` (build 31).
- **`accept_all`** builds an "accepted in bulk" Decision for each open Proposal and lets the
  Proposal's own check decide. So a Refuse, a Warn (which needs a reason) and a Run plan that
  either refuses or warns are all left open, each listed with why.
- **`apply_edit`** calls `run_file.read_edit`, so it refuses a changed base. It also refuses a
  new Decision its Proposal's checks don't allow. It prints `changes_between` section by
  section, and `write_run_file` keeps the old file in `history/`.

**The interface steps 40 to 43 plug into:**
- A step is `function(inputs: StepInputs) -> StepResult`. `inputs.run_file` holds only the
  sections in its `Step.reads`, narrowed to its piece. `inputs.earlier` holds every earlier
  step's whole result, by function name. `inputs.study_folder` is the Study's folder.
  `inputs.columns` holds only the columns earlier steps of this `go()` made: a step opens a
  Clean dataset or Derived set itself, with `clean_dataset.open_clean_dataset`.
- A step adds or changes a column by putting it into `inputs.columns` and returning its
  `ChangeRecord`. That record's `proposal_id` must already have an accept or change Decision,
  so a column is made by a step that reads `decisions`, after the Decision.
- `Proposal.step` must be the step's function name. Each Proposal id is unique across the run.
- The Report function is given `report_reads`, every result, and `earlier["run_record"]`.
  That record holds the Artifacts `table:step-run-times` and `table:confirmation-openings`,
  and a Test ledger entry for each warning on a decided Run plan.

## Comments

- **From build 32 (the Study, `12adef7`):** `Run` has no constructor, so `study.py` sets the run's folder on it from outside; keep that, or add a constructor and take `study.py` into this ticket's Files for that one line. The runner must call `study.step_fingerprints_of` (now a recurring-task row) for each step's fingerprint, as `open_run` does. After a run writes a Clean dataset, Derived set or Causal graph, call `study.write_overview(study_folder)`.

- **From build 31 (the Run plan, `af03a56`):** call `run_plan.check_run_plan_decision` from `decide` and `accept_all` for the `run-plan` Proposal (`accept_all` passes `made_in_bulk=True` and skips a refused plan), and add `warning_ledger_entries` to the ledger once it is decided. (Recurring-task row, added by the lead: "A Decision on the Run plan".)

- **Readings this ticket took (confirm or correct):**
  - **New columns live in memory.** `records.StepResult` has no field for a column's data,
    and `records.py` is read-only. So a step hands a column over through the
    `StepInputs.columns` dict it was given, the shape `lineage.check_change_records` takes.
    Those columns aren't checkpointed: a step done before that made columns runs again (on
    its own) whenever a later step runs. The step's result is the same, so its fingerprint
    and every later Checkpoint stay good.
  - **Pieces.** v1-16 Q106 says the runner "loops over datasets, Split folders, Targets and
    graphs". The runner loops only over Targets and Split folders. Clean datasets, Raw data
    sources and Causal graphs reach a step as whole lists, because effects joins its Nodes'
    datasets, and graphs are compared side by side. A step loops over those itself, so a crash
    re-runs the whole list. Models inside a Target aren't pieces either: the runner can't see
    inside a step. If 41 needs per-model Checkpoints, it needs a seam (a `Step` field, or a
    step called per model), which goes through `workflows.py`.
  - **The Confirmation part** is the step named `confirmation` (explore's and effects').
    Openings are counted per Target. periods' `held_out_tests` isn't counted: say if it opens
    the Confirmation part.
  - **Memory** is what Python allocated (`tracemalloc`). A column mapped from its file isn't
    counted, and both the progress line and the Artifact's caption say so. `tracemalloc` slows
    a step that allocates many small objects. `resource.getrusage` would count the whole
    process, but only on Linux and only as a high-water mark.

- **Open, for the user or the build's lead (blocks 40 and 42):** nothing in `records.py`
  lets a step hand the runner a column cache, a Clean dataset or a Derived set to write
  (`cache.write_column_cache`, `clean_dataset.write_clean_dataset`, `write_derived_set`), yet
  "steps write nothing" (Q102). The options:
  - (a) add a field to `StepResult` naming what to write, which changes `records.py`;
  - (b) the runner writes the Clean dataset itself when prepare ends, from the column cache
    and `columns`, and a Derived set when periods ends;
  - (c) let the export steps write these Study items, an exception to Q102.

  The runner already calls `study.write_overview` at the end of every `go()`, so the overview
  follows any of the three.
- **Left to ticket 41:** checking `suite.add` names (build 05's note). The models table (27,
  35) and the test grid (26) aren't built, so the names have nothing to be checked against
  yet.
- **Recurring tasks (R5), for the lead:** the build 07 note's text-hash row. `run.py` adds no
  hash, and `docs/agents/standards.md` isn't this ticket's file. Also, "N Proposal(s)" plurals
  now repeat in `run_plan.py`, `units.py` and `segments.py`: `run.py` avoids a fifth copy by
  rewording, but a shared function with a row would remove the copies.
- **Ticket 31's comment** is folded in: `_check_decision` hands the Run plan to
  `check_run_plan_decision`, `accept_all` goes through it with `made_in_bulk=True`, and
  `warning_ledger_entries` goes to the Report under `run_record`.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`HEAD` with the change uncommitted).

Standards, fixed:
- `_counted` repeated the plural helpers in three files: removed by rewording;
- `_stops_at` printed and refused, but its name hid that: now `_is_waiting_at`, and its
  docstring says it prints and refuses;
- `_accepting_decision` refused inside a noun's name: now `_check_accepted` with
  `_decision_of`.

Standards, answered and left:
- `_write_json` is one `json.dumps` line, with settings unlike `clean_dataset`'s private one;
- the `_pieces_of` loops look alike, but "Simple over short" allows them;
- `content` is passed as the Run file's dict, which is `run_file.py`'s shape;
- the Run plan is special-cased by its id in four places: they are four different jobs (its
  check, its rejection stop, its ledger, its Lineage);
- `Run.go` delegates to `_go`, keeping the public class short.

Spec, fixed:
- `accept_all` now goes through the Proposal's checks, `check_run_plan_decision` included;
- the warning's `stacklevel` now points at the user's `go()`;
- a stopped run says the old `report.html` is from an earlier finished `go()`.

Spec, answered:
- per-model checkpoints, and datasets and graphs passed whole: see Readings;
- the hash row: see R5;
- memory: see Readings;
- the edit's Decision check and the hand-written-Decision check at `go`: Q131's gate;
- `run-record.json` and `run_record`: the store behind "for the Report" (Q123) and Q48's
  count;
- a re-run for columns counting as a Confirmation opening: only if `confirmation` made
  columns, which it doesn't;
- `ValueError` on a Proposal naming another step: a fault in the step, as `artifacts.py`
  raises for a bad id.

**Beginner reader** (2026-12-04, Opus, on the public docstrings and every print, refusal and
warning of `run.py`): ten stops and three overclaims. Done:
- stop 1, costliest: the stop line now shows each Proposal's columns and its change;
- stops 2 and 6: "change what it names in the Run file", and "the Toolbox refuses" (not "the
  Proposal refuses");
- stop 3: the column refusal names the step's title, says whether the Decision is missing,
  stale or a rejection, and gives the call to make;
- stop 4: "It runs again, to make the columns it made before";
- stop 5: `accept_all`'s docstring says a Refuse can be changed or rejected, and that any
  Proposal may refuse;
- stop 7: `go` names Split folders;
- stop 8: the example reason is now "why it is right anyway";
- stop 9: no empty quotes after a rejection without a reason;
- stop 10: `apply_edit` says the old file is kept in `history/`.

The overclaims are fixed too: the memory line and caption say what isn't counted; "may ... so
it can't be read as a fair check"; the caption says "Target or Split folder".

Left: "refuse", "warn", "stale", "open" and "piece" aren't glossary words. They are records'
and the Run file's words, and no message says "piece".

**Full suite:** at the commit, the only failures are in other tickets' work in progress:
`segments.py` and `test_segments.py` (28), `test_charts_distributions.py` (23),
`test_guide.py` (25) and `test_read.py` (02).

- Cleanup sweep, commit 0280d7a: `run_plan._counted` and `units._counted` are gone: both call `wording.count_of` (`units` now writes thousands with commas); `run_plan.counted_caption` is public and `dashboard.html` rebuilt.

- **From build 44 (prepare Report, `6dc2183`):**
  a public path for a Run's folder; the tests reach `run._folder`.

- **From build 42 (periods steps, `95910ab`):**
  write a copy of the Run file beside each Derived set it writes, as it
  does for a Clean dataset, so the Study overview traces it (build 32).

- **From build 47 (effects Report, `84de1ae`):**
  Report-drawn Charts (`graph:<version>`, `graph:effects-<Target>`,
  `graph:proposed-<version>`) name Data packet files the runner never writes, since it writes
  only step Artifacts.
