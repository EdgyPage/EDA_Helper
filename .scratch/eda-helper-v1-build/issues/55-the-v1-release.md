# The v1 release

Type: task
Status: resolved
Blocked by: 50, 51, 52, 53, 54

## What to build

- `CHANGES.md`: v1's change notes, in the user's words where the tickets record them.
- Ask the user for v1's version number; never raise `eda_helper/version.txt` without it.
- The beginner reader over the whole of what `main` ships, its report linked here; the user
  decides what changes.
- The Copilot evaluation (ticket 49) on every Copilot file, as v1-28 Q116 requires before an
  export that changes what Copilot is taught; its results linked here.
- The drift review over the build's commits, every item closed.
- Once CI's jobs pass on the commit, `tools/export_main.py` to `main`, committed locally and never
  pushed: pushing `main` is the user's step.

## Files

- `CHANGES.md`
- `eda_helper/version.txt`, only with the user's number (or the export stamps it, as v1-05 set)
- `tools/export_main.py` and `tests/repo/test_export_main.py` (the export's Copilot check,
  build 49's hand-on)
- `copilot/04-answering-proposals.md` and `eda_helper/steps_prepare.py`, one example each: the
  beginner reader's plain error (a transform the Toolbox refuses)

## Implements

`CLAUDE.md` (export only a commit whose CI jobs passed; the export never pushes; never raise the
version yourself; drift items closed before export); v1-28 Q116 (the evaluation before an export
that changes `copilot/` or a public name); v1-29 Q120 (no unchecked source on `main`); v1-05 (the
export).

## Done when

- `main` holds the export of a dev commit whose CI passed, the drift file has no open item, the
  guide has no "source checked: no", and the evaluation's held-out pass rate is recorded as the
  first export's baseline.
- The Definition of done in `CLAUDE.md`.

## Comments

- **From build 49 (Copilot evaluation, `08482ba`):**
  `tools/export_main.py` should call
  `copilot_eval.export_problems(<dev tree>, <old main's tree>)` before it commits, refusing on any
  problem, and `copilot_eval.record_export(<dev root>)` after; it needs old `main`'s tree
  extracted to compare. Until then `export-check <folder>` and `export-record` run it by hand.
  The user may also want `.eval-local/` in the top `.gitignore` (the folder ignores itself
  today), and the map's Decisions line for 49.

- **From build 50 (Copilot files 00-03, `2c7ba9f`):**
  don't export while `copilot/00-start-here.md` names files 04 to 07
  that don't exist; consider a test that every file 00 names is in `copilot/`.

- **From build 51 (Copilot files 04-07, `3bf579b`):**
  every file 00 names now exists in `copilot/`; the user's two
  decisions from build 50 (bold ids and tables in Copilot files; the CRLF count) apply to
  04 to 07 too: each sits at 8,973 to 8,986 characters with CRLF.

- **From end to end and memory:**
  the full suite takes about 25 minutes at -n 2, 11 of them the
  memory file. The user decides the fresh-process `ALLOWED` entry (below). The million-row
  numbers are in the Answer.

- **Code review (build 55, `review-standards` and `review-spec` on Sonnet, fixed point
  `708d3af`, the change uncommitted).**
  Standards, fixed: `export`'s empty folder for a first export (no old `main`) now says why in
  a comment; `record_export` running after `update-ref` now says why in a comment (the rates
  are kept only for an export that committed; if keeping them fails, `main` has moved and
  `copilot_eval.py export-record` keeps them by hand); the module docstring's "but for what
  the Copilot evaluation measures" reworded. Answered, left: `extract_committed_files` lists
  the same paths for dev's commit and the old `main`'s, so the old tree may hold paths `main`
  never had, which `measured_parts` ignores; the three export tests keep their setup written
  out, as tests read best one by one; `source` is named as `build`'s own argument.
  **Not fixed here, for the lead or the drift review:** `tools/copilot_eval.py` (its module
  docstring, "ticket 55 wires it; until then, run `export-check` by hand", and
  `record_export`'s "(ticket 55 wires it)") and `docs/copilot-eval.md` ("Before an export":
  "`tools/export_main.py` doesn't call it yet") are now untrue; neither is this build's file.
  Spec, answered: the reports are linked from the Answer; the baseline is recorded in
  `reports/55-copilot-eval.md` and the Answer, and `exports.csv` gets it when the first export
  commits, as long as nothing the evaluation measures changes first (else a new held-out round
  is needed); `export_problems` and `record_export` are given the checkout, not the extracted
  commit, because the rounds and their records live in the checkout and are stamped from it:
  the stamp check (the checkout must hold what dev's commit holds of what the evaluation
  measures) is what makes the checkout stand for the commit, so it refuses even when no round
  would be needed, rather than guess; the task files extracted with dev's commit never reach
  `main`'s tree (`build` copies only the Toolbox, `copilot/`, the README and the root files,
  and `outside_allowlist` refuses anything else); the `steps_prepare.py` refusal and file 04's
  example are the beginner reader's own plain error, fixed as it found, so the reader wasn't
  run again for one example; `--preview` is covered by `test_a_preview_builds_the_checkout_*`
  and was run by hand.

- **2026-12-25, closed.** v1 was never released on its own: its work went on in the versions after it. The beginner
  reader's findings under "For the user" were checked against 0.6's build, and each has its verdict in
  [0.6's ticket 39](../../eda-helper-v0.6/issues/39-v1s-release-findings.md).

## Answer

Built 2026-12-04 on dev, everything but the export. **The export waits:** the user has decided
there is no release to `main` for now, so v1 stays on dev. When the user decides to release,
what is left is, in order: the user's push of dev; CI's jobs passing on that commit (CI has
never run: dev has no upstream yet); the drift review over the push's commits, every item
closed; then `.venv/Scripts/python tools/export_main.py`, committed to `main` locally, never
pushed. `eda_helper/version.txt` is untouched, at `EDA Helper 0.1.0`, the version v1 is assumed
to ship as; the change notes are written under `## 0.1.0`.

- **`CHANGES.md`:** the 0.1.0 entry rewritten as v1's change notes (it said none of the
  analysis ran yet): what a person can do, from the user's own "put data in ... exported to an
  interactive html file": the Toolbox, Studies and runs, the four Workflows, Proposals and
  Decisions, Reports and Data packets, the Dashboard, the Statistics guide, the Copilot files,
  the example Study and the README. `wording.banned_phrases_in` finds nothing in it, with or
  without the effects rules.
- **The export's Copilot check** (build 49's hand-on), with `tdd`, five tests in
  `tests/repo/test_export_main.py`, each seen red first (or, for the old-main comparison, seen
  to fail with the comparison taken out): `export` extracts the old `main`'s tree (an empty
  folder before the first export) and, before it commits, refuses while
  `copilot_eval.export_problems` names a problem; once `main` has moved it calls
  `copilot_eval.record_export`. Since the evaluation keeps and stamps its rounds in the
  checkout, it also refuses while the checkout's Copilot files, task files, public names or
  Run file shape differ from dev's commit (`stamp_of` on each), and the task files are
  extracted with the commit to compare. `export_main.py --preview` still runs (about 15 s)
  and builds the 0.1.0 tree.
- **The Copilot evaluation** (v1-28 Q116), held-out, arms C and R, every file, proxies
  `copilot-proxy` on Haiku with the prompts `batch` printed:
  [`reports/55-copilot-eval.md`](../reports/55-copilot-eval.md). **The first export's
  baseline: arm C 31 of 31 pass (100%), arm R 30 of 31 (97%)** (R's miss, held-out T0404, names
  files 01 and 04 for a request with two halves; left as found). `export-check` against an empty
  old `main` lets the export go. `record_export` keeps these rates when the first export
  commits, as long as nothing the evaluation measures changes before then; otherwise run the
  two held-out rounds again first.
- **The beginner reader** (Opus) over a preview of main's whole tree, the README's tutorial
  followed to Step 21: [`reports/55-beginner-reader.md`](../reports/55-beginner-reader.md). One
  plain error fixed: file 04's and a `steps_prepare.py` refusal's transform example,
  `{"transform": "log"}`, which the Toolbox refuses, is now `{"transform": "yeo_johnson"}`;
  arm C re-measured after it (h2, same rates). Everything else is for the user (below).
- **The guide:** no "Source checked: no" in `docs/guide/` (126 entries, each "yes").
- **Tests:** `.venv/Scripts/python -m pytest -n 2`: 2,877 passed, 1 skipped (Games–Howell at
  the floor); the export's and repo checks rerun after the review's
  comment edits. `tools/claude_usage.py` run.
- **Code review:** in Comments.

### For the user

From the beginner reader (each in its report, with how it was checked), costliest first:

1. **The explore Report says "no transform was offered" for `distance_km`, `travel_minutes`
   and `fuel_cost`, which prepare transformed**: `report.py`'s `_transform_of` looks for the
   transform at step `transform_proposals`, but prepare records it at `clean_dataset_export`, on
   the `_log` column. False on every run (checked in the reader's run and its `lineage.json`);
   the guide's Box–Cox entry ("explore ... uses what the Decision kept") disagrees with the
   models' Predictor lists too.
2. **Printed guidance that leads to refusals:** `accept_all`'s hint and the no-reason refusal
   suggest accepting `type:billing_date` with a reason, which the next `run.go()` refuses (the
   README and file 07 rightly say change it); applying an edit twice is refused as "run.json has
   changed", not the README's "changes nothing"; the explore and effects notebooks' self-check
   wants every Proposal decided, against README Step 21.
3. **explore's Leads and the harbour finding:** 22 Partial Leads, most not about harbour,
   several reading as "big orders miss by more", while the README promises a harbour finding;
   the Summary's mean gap and rank test disagree and the spread difference sits in a Test ledger
   note.
4. **The Split Proposal** fails its own balance rule yet is taken by `accept_all` without a
   warning, stratified on supplier as a side effect of `grouping:supplier`.
5. Smaller facts: README Step 11's list of Step 4's Proposals and "a step done before isn't run
   again"; the median-not-mean and percentile-contrast guide entries against what the explore
   Report shows; a caption promising a Confirmation score its section says doesn't exist;
   "p = 0"; guide sentences the reader read as claiming more than shown.

Also for the user: `.eval-local/` in the top `.gitignore`, and the map's Decisions line for 49
(build 49's hand-on); the fresh-process `ALLOWED` entry (build 54's).
