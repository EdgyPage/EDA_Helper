# Fix wave 3's follow-ups

Type: task
Status: resolved
Blocked by: 56, 59

## What to build

- **The README walk** (`docs/main-readme.md`, `tests/toolbox/test_readme.py`): ticket 56's Q3
  (`accept_all` leaves a Proposal that fails its own check open, the Split among them) and
  ticket 59's Q8 (explore's models step waits for its Decisions) change what the walk prints.
  Rewrite README steps 11 and 19 to 21, its explore self-check line and `MODELS_LEFT_OPEN` to
  match, as tickets 56, 57 and 59 describe in their Comments and Answers.
- **The histogram's guide link** (ticket 60's hand-on): `report_prepare.py` links the
  `freedman-diaconis-bins` entry from prepare's histograms; the change and its test are in
  ticket 60's Comments.
- **"Consistent with the earlier estimate"** (the user, 2026-12-05, Q2 of the fix wave's
  decisions): effects' Confirmation verdict says "consistent with the earlier estimate" in place
  of "held up", and a check of the graph says "no measurable change" in place of "same result";
  the total-effect-model guide entry defines it (the 95% interval of the Confirmation estimate
  less the earlier one holds 0).
- **"Clearly away from 0"** (Q3): defined as "its 95% interval leaves out 0" and worded that
  way everywhere it appears (`docs/guide/total-effect-model.md`, `docs/guide/point-biserial.md`,
  and any Report sentence).
- **README step 11** (ticket 56's Answer): after `accept_all` the walk prints `Skipped, since
  each carries a warning or a refusal, and left open for your Decision: 1 Proposal.` and the
  Split's line; the README adds `run.decide("split", "accept", reason="...")` before the next
  `go`, saying why in plain words.
- **A Target's `units` in effects** (ticket 56's hand-on): the effects Report writes a Target's
  `units` where it gives an estimate in the Target's units, as explore now does. (Periods are
  left as they are: the user keeps Periods work to the minimum.)
- **`copilot/05-reading-a-report.md`** (ticket 56's hand-on): it words "primary" the old way;
  match the glossary (only declared hypotheses, and the Confirmation part's checks of them).
  A Copilot evaluation round is due before any export.
- **README steps 19 to 21 after Q8** (ticket 59's Comments): step 19 now stops three times,
  step 21 and the explore self-check change, and `MODELS_LEFT_OPEN` in `test_readme.py` no
  longer holds; the exact changes are in ticket 59.
- **`test_report_explore`'s "Open: waiting for its Decision"** (ticket 59's hand-on): after Q8
  the model Proposals are answered at the step 6 stop; update the test (and the Report's
  wording if it still promises open model Proposals).
- **"cluster" for a Segment in `segments.py`** (ticket 59's note): say Segment, as the glossary
  does; "cluster" stays only in its statistical sense.
- **`steps_explore.py`'s unused `WEEK_ROWS` switch** (ticket 59): remove it.

## Files

- `docs/main-readme.md`, `tests/toolbox/test_readme.py`
- `eda_helper/report_prepare.py`, `eda_helper/report_explore.py`, `eda_helper/segments.py`,
  `eda_helper/steps_explore.py`, `eda_helper/report_effects.py`, `eda_helper/steps_effects.py`,
  `eda_helper/effects_models.py`, `eda_helper/graph.py` (wording only), and their tests
- `copilot/05-reading-a-report.md`
- `docs/guide/total-effect-model.md`, `docs/guide/point-biserial.md`, `eda_helper/guide.html`
  (regenerated)

## Implements

The user's whiteboard review (0.2 ticket 19) and the fix wave's four decisions (2026-12-05,
whiteboard).

## Done when

- The README walk passes in order on the example, with the wave's other changes in.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read what changed, its report linked here.

## Comments

- **Seams tested** (tests first): the README walk (`tests/repo/test_readme.py`, the file's real
  home, not `tests/toolbox/`); effects' Confirmation sentences (`steps_effects`) and the
  Report's count of them (`report_effects`); the Report's estimate in the Target's units; the
  total-effect-model entry's two verdicts (`test_build_guide`); the no-path note (`graph`);
  the Segment note, refusal and names (`segments`); prepare's histogram link
  (`report_prepare`); explore's decided model Proposals (`report_explore`); Copilot file 05's
  Primary (`test_copilot_files`).

- **The suite.** Before: only the two expected failures (the README walk's 9 errors and
  `test_report_explore`'s open-Proposal test). After: 2,949 passed, 6 skipped and one failed,
  the README's glossary test, since step 11's new sentence wrote "Units" before the README
  defines a Unit; the sentence now names only the rows floor, and `tests/repo` passes again.

- **The code review** (`code-review`, fixed point `309d564`, `review-standards` and
  `review-spec` on Sonnet).
  - *Standards.*
    - Fixed: README step 11's decision sat in prose after "You get". The Action now names the
      step 5 cell at the third stop, the decide block follows its reason, and the
      `split.floors` fallback is a rule beside the other one.
    - Fixed: the Segment names said "cluster 2 (...)", which `CONTEXT.md` avoids. They now read
      "group 2 of rows alike (staff about 9, distance about 80)", in the code, its docstring
      and `docs/guide/segment-clusters.md`. The kind value `"cluster"` and the constant names
      stay: they are the method's name and internal.
    - Fixed: `total-effect-model.md`'s ragged wrapping; `_consistency_html`'s docstring;
      `named` is now `units_written`; `_weekly_chart_of`'s signature.
    - Answered: "consistent with the earlier estimate" is plain English, the user's own words
      (the fix wave's Q2), defined where it is used (the guide entry and the Report's
      paragraph), not a new domain term; `CONTEXT.md` is left as it is.
    - Answered: `target_units_of(...)` is called once in each of the two steps that need it,
      as explore's step does; `units_of` travels as `suite_tests`' `units_of` already does.
    - Answered: `_consistency_sentence` sets the "more than" wording and overrides it when
      consistent, as the standards' rule against nested conditional expressions and the
      repo's other sentence builders do.
  - *Spec.*
    - Fixed: the beginner reader's report is linked below; `guide.html` and `dashboard.html`
      are rebuilt in this commit.
    - Answered: `docs/guide/point-biserial.md` holds no "clearly away from 0" (its "same
      result as `pearsonr`" is about two programs agreeing), so it is unchanged. The phrase is
      reworded in `total-effect-model.md` and `graph.py`'s no-path note, the only places it
      appeared.
    - Answered: `report_explore.py` promises no open model Proposal: its "opening" matches are
      the Confirmation part's openings. The test now asserts the models' Decisions are shown
      as accepted in bulk, with no "Open: waiting".
    - Answered (scope): the removed `WEEK_MEANS`, `CHART_EACH_WEEK_AS`, `CHARTS` import and
      `column_type` parameter were dead once `WEEK_ROWS` went. `run_file.target_units_of`
      is the one function both explore and effects now read units through ("One function per
      recurring task"), with its row in `standards.md`; the Dashboard's "Measured in" help and
      the Run file docstring say effects now writes them too. Step 11's longer paragraph and
      its `split.floors` rule answer the beginner reader's costliest stop: why the Split warns.
    - Open, not code: **a Copilot evaluation round is due before any export**, since
      `copilot/05-reading-a-report.md` changed (now 8,969 characters with CRLF, under 9,000).
      It was not run here.

- **The beginner reader** (Opus) read README steps 11 and 19 to 21 and the Self-check, effects'
  Confirmation sentences, the total-effect-model entry, the no-path note, the Segment wording,
  Copilot file 05 and the histogram link: [its report](../reports/61-beginner-reader.md), each
  stop fixed or answered there. Its costliest (why the Split warns at all: now named as
  `grouping:supplier` and `split.floors`; "no measurable change" read as the Target's: now "its
  estimate here shows no measurable change") are fixed.

- **Left for the user.**
  - Whether explore's model scores on the Confirmation part are Primary claims (ticket 56's
    question). Copilot file 05 and the README's step 20 word Primary as the glossary does;
    explore's Report still marks those scores as it did.
  - "Leaves out 0" has no size: a rule on how far away from 0 would be a new decision.
  - Periods' charts are untouched, as asked.

## Answer

All eleven items are built.

- **The README walk** passes in order. Step 11 stops three times, and at the third
  `run.decide("split", "accept", reason=...)` accepts the Split, saying in plain words why six
  small suppliers a few rows short of the floor are close enough. Step 19 stops at pruning and
  at `Step 6 of 8: Fit the models`, where `accept_all` accepts the three model Proposals; step
  21 reads the accepted models; the Self-check counts the Decisions. `MODELS_LEFT_OPEN` is now
  `MODELS_ACCEPTED`, and a new test holds that every Proposal is decided.
- **Histogram link**: prepare's Freedman–Diaconis histograms link `freedman-diaconis-bins`.
- **"Consistent with the earlier estimate"** replaces "held up", and a check of the graph shows
  "no measurable change"; the guide entry defines both by the 95% interval of the difference.
- **"Clearly away from 0"** is "its 95% interval leaves out 0" in the guide and the no-path
  note.
- **Units**: effects' estimates name the Target's `units`, read through
  `run_file.target_units_of`, which explore now uses too.
- **Copilot file 05** words Primary as the glossary does. A Copilot evaluation round is due
  before any export.
- **`test_report_explore`** asserts the model Proposals are decided, not open.
- **Segments** say Segment, and are named "group N of rows alike (...)".
- **`WEEK_ROWS`** and what only it used are removed.
