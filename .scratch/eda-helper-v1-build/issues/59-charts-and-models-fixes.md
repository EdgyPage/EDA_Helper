# Charts and models fixes (fix wave 3)

Type: task
Status: resolved
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q8: explore's models step stops for its Decisions (the model Proposals) before Segments and
  the Confirmation part, as other steps with Proposals do, so answering one later never opens
  the Confirmation part a second time.
- Q9: weekly charts plot each week's mean on an I-MR chart, not an X-bar chart whose
  within-week limits are too narrow at hundreds of rows a week. The guide entries say so.
- Q14: no Gamma or log-OLS Proposal when the transform's lambda interval lies within 0.9 to
  1.1.
- Q28 (glossary): a chart caption in `charts_findings.py` says "cluster" for a Segment; say
  Segment ("cluster" is kept only in the statistical sense).

## Files

- `eda_helper/workflows.py`, `suite_control_charts.py`, `charts_findings.py`,
  `steps_periods.py` (charts only), `suite_models.py`, `report_periods.py` if needed
- their guide entries in `docs/guide/` and their tests in `tests/toolbox/`
- If Q8 needs a change in `steps_explore.py` (ticket 56 owns it, for units), keep it to the
  step's Decision handling and say so in the commit.

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Comments

**Seams tested** (the `tdd` skill; the lead's brief stood in for the user's confirmation):
`workflows.EXPLORE`'s Decision steps and an explore run through the runner (Q8);
`suite_models.skew_checks_of` (Q14); a periods run's control chart Artifacts (Q9);
`charts_findings.segment_gaps_chart`'s caption (Q28). Each test was seen to fail first.

**Build notes**

- **Q8.** `workflows.py` marks explore's `models` step a Decision (◆), and its title now says
  it proposes other models. The runner already stops at a ◆ step until each of its Proposals
  has a Decision, and calls a ◆ step once on every Target; `steps_explore.models` loops over
  the Targets it is given, so no step code changed, only `steps_explore.py`'s docstring (the
  step's Decision handling, as the ticket allows). `docs/workflows.md` is regenerated. The
  cost: the models step no longer checkpoints Target by Target, as the pruning step doesn't.
- **Q9.** explore already charted each week's mean on the I-MR chart (`CHART_EACH_WEEK_AS =
  WEEK_MEANS`, build 41). periods now does for every measured Predictor: `MANY_ROWS_A_WEEK_CHART`
  (which swapped only the X-bar and S chart) is gone, and `MEASURED_CHARTS` sends the I-MR,
  X-bar and R, and X-bar and S charts alike to `i_mr_chart_of_means`. Its count and yes/no
  charts (c, u, p, np) are left as they were: they are not X-bar charts, and the user asked
  that the periods side do only what the chart change needs. The I-MR and X-bar and R guide
  entries say so (the X-bar and S entry already did); `suite_control_charts`' docstrings too.
- **Q14.** `suite_models.NEAR_ONE = (0.9, 1.1)`: the skew check proposes neither model when
  λ's interval lies within it, and its reason says why. The Gamma and log-OLS guide entries say
  so.
- **Q28.** The Segment gaps caption and docstring say "a Segment of rows grouped as alike" for
  a cluster Segment.

- **Build 60's hand-on**, done: `steps_periods.py`'s docstring no longer says Periods are
  "found, not imposed". It says periods finds Periods in the data, that a Period may also be
  named by the person or left out, and that it need not be seasonal (the glossary).

**Code review** (`code-review`, fixed point `c197872`, its axes as `review-standards` and
`review-spec` on Sonnet, over this ticket's hunks only, since four builds share the tree):

Standards: no hard violation. Judgement calls: `_skew_reason` re-derived the near-1 test that
`skew_checks_of` makes. Fixed: it now reads `not proposed and high < 1.0`, so `_is_near_one`
is asked once. Three docstrings wrapped badly (`segment_gaps_chart`, `skew_checks_of`,
`workflows.py`'s module docstring). Fixed. The Data Clumps and Primitive Obsession notes are on
ticket 56's `units` hunks in `steps_explore.py`, not this ticket's.

Spec: Q9, Q14 and Q28 hold, and there is no scope creep (the periods side changes only its
measured charts). Q8's mechanism holds: the runner stops at a ◆ step until each of its
Proposals has a Decision that isn't stale. Two findings:
- The README tutorial (`docs/main-readme.md`, steps 19 to 21 and the self-check) still teaches
  the old behaviour. Answered: the README is ticket 57's file, so the change is a hand-on below.
- No test showed that an accepted model is fitted after the stop. Fixed: the explore test now
  checks that `gamma (full)` is scored once `accept_all` accepted it at the step 6 stop.

**Beginner reader** (Opus): [59-beginner-reader.md](../reports/59-beginner-reader.md). What
was done about its stops:
- Fixed: 1 (step 6's title names the models and the checks), 2 (the docstring), 4 to 8 (the
  near-1 reason is given only for an interval below 1, and no longer says "a log would change
  little"; "wholly within"; the bounds are the user's, with no published source), 9 (the
  caption says "a Segment found by grouping rows with similar Predictor values, not by how the
  models miss them"), 10 (the periods caption names the most rows a week and what narrow limits
  do), 11 to 14 (the I-MR, X-bar and R and c entries), the unwrapped lines, and the overclaims
  it lists ("a sign the misses grow"; "wherever the weeks differ").
- Answered: 3, the runner's stop message, is `run.py`'s (ticket 56's). The README hand-on
  below says that step 6 runs again after the models are accepted.
- Answered: the explore Report's copy of the guide looks stale only until `guide.html` is
  rebuilt, which happens before the commit.

**Hand-ons for other tickets**

- **Ticket 56, `steps_explore.py` and `tests/toolbox/test_steps_explore.py`.** Ticket 56 had
  uncommitted edits in both when this ticket was committed, so ticket 59's hunks are left in the
  working tree for ticket 56 to commit with its own:
  - `steps_explore.py`: the module docstring's "Every step but the three Decisions (the Run
    plan, the pruning and the models)" and step 6's "(a Decision) ... (0.2 ticket 19, Q8)".
  - The test file: `STOPS` gains `"Step 6 of 8: Fit the models"`; the stops test is renamed
    `..._then_at_the_models_then_runs_to_the_end` and expects 4 stops; and there is a new
    `test_segments_and_the_confirmation_part_wait_for_the_model_decisions`.
  - Without these hunks the stops test fails against `workflows.py`.
- **Ticket 56, `tests/toolbox/test_report_explore.py`.**
  `test_the_model_checks_show_their_reasons_and_open_proposals_inline` expects
  "Open: waiting for its Decision" beside `model:order_value:gamma`. The run now stops at step 6
  and its `accept_all` accepts the model Proposals, so the Report shows each as accepted in
  bulk. Assert that wording, or rename the test for decided Proposals. Q16's "no
  `order_value's units`" test had failed on log-OLS's Proposal reason ("brought back to
  order_value's units by smearing"). The reason now says "brought back from the log by
  smearing", and that test passes.
- **Ticket 56, optional.** `steps_explore.CHART_EACH_WEEK_AS` and its unused `WEEK_ROWS` branch
  are the switch Q9 has now settled. explore already charts week means, so nothing is wrong. It
  could be cut to the week-means path, the test's `CHART_EACH_WEEK_AS` line with it.
- **Ticket 57 (committed before this hand-on, so the lead routes it), the README (`docs/main-readme.md`) and its walk (`tests/repo/test_readme.py`).**
  explore now stops at step 6 for the model Proposals:
  - Step 19's "You get": three stops, not two. After the pruning stop, it also stops at
    `Step 6 of 8: Fit the models ...`, where it proposes `model:order_value:gamma`,
    `model:order_value:log_ols` and `model:order_value:robust_regression`, one model each
    beside OLS because a check of OLS's misses failed. The notebook's step 4 cell accepts them,
    and step 6 runs again and fits them before Segments and the Confirmation part.
  - Step 20: drop "The Summary also lists the Proposals still open: here three, one model each
    (step 21)".
  - Step 21 becomes "Read the models you accepted" (or goes):
    - Each model's evidence in the "Models" part, scored beside OLS on the Validation part.
    - The models step waits for these Decisions, so the Confirmation part is opened once.
    - A model wanted from the start can still be named in `suite.add`.
  - Self-check: "In explore's, each has one" (drop "but the three model Proposals step 21
    leaves open").
  - `test_readme.py`:
    - `MODELS_LEFT_OPEN` becomes the models accepted.
    - `test_the_proposals_left_open_are_the_models_the_readme_names` checks that none are left
      open and that those three were decided.
    - `QUOTED_PRINTS` may gain `"Step 6 of 8: Fit the models"` if step 19 quotes it.
  - The walk's at-each-stop loop already accepts them (the model Proposals carry no warning).

**Left for the user**

- periods' count and yes/no charts (c, u, p, np) still take their limits from within each week
  (Poisson and binomial spreads), so with hundreds of rows a week they are narrow for the same
  reason the X-bar charts were. They were left as they are, since Q9 named X-bar charts and
  Periods are low priority. explore already charts every type as week means on the I-MR chart.
- `segments.py` (not this ticket's) still says "cluster" for a Segment in its notes and kind
  ("A cluster describes Validation rows alike ..."), and the Segment table's tooltips show it.
  Q28 named only the `charts_findings.py` caption.

## Answer

Every decision holds, each with a test seen to fail first:
- **Q8.** explore's models step is a Decision (◆), so the run stops there until each model
  Proposal has a Decision, and Segments and the Confirmation part run once, after them.
- **Q9.** periods charts every measured Predictor as each week's mean on an I-MR chart, in place
  of the X-bar and R and X-bar and S charts, as explore already did. The I-MR, X-bar and R and
  c chart guide entries say so.
- **Q14.** No Gamma or log-OLS Proposal when the residual Box–Cox λ's interval lies wholly within
  0.9 to 1.1 (`suite_models.NEAR_ONE`). The reason and the two guide entries say why.
- **Q28.** The Segment gaps caption says "a Segment found by grouping rows with similar Predictor
  values" where it said "cluster".

`steps_explore.py`'s and `test_steps_explore.py`'s Q8 hunks are left in the working tree for
ticket 56 to commit, since it had uncommitted edits in both (the hand-ons above). The README's
change for Q8 is a hand-on too.

Full suite, `-n 2`, with every build's work in the tree: 2,933 passed, 6 skipped, 2 failed and
9 errors.
- Errors: the README walk (`tests/repo/test_readme.py`) errors at setup, where prepare's
  `accept_all` now skips the Split (ticket 56's Q3). That is not this ticket's.
- Failures: `test_report_explore.py`'s inline "Open" Proposal test is the hand-on to ticket 56
  above. Its Q16 units test passes after this ticket's reworded log-OLS reason.

The code review's findings are fixed or answered above, and so are the beginner reader's
([report](../reports/59-beginner-reader.md)). This ticket opens no drift item.
