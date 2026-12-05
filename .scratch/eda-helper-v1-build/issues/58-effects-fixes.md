# Effects fixes (fix wave 3)

Type: task
Status: resolved
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q4: the strong-chain fix in `graph_data.py`: each control column's normal score joins its
  10-bin adjustment, so x and y given m read independent in a strong x -> m -> y chain (build
  15 measured 0.055 before, 0.0006 to 0.0013 after). The guide entry for the check says so.
- Q11: effects' Confirmation part says, per estimate, whether it held up there, on the same
  contrast as Training (`node_effects_of`'s earlier contrast).
- Q12: an estimate for a Node with no drawn path to the Target is worded as a check of the
  graph, not as an effect, in the Report and its claims.

## Files

- `eda_helper/graph_data.py`, `effects_models.py`, `steps_effects.py`, `report_effects.py`,
  `graph.py` if needed
- their guide entries in `docs/guide/` and their tests in `tests/toolbox/`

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

## Answer

Each of 0.2 ticket 19's three decisions holds, each with a test written first.

- **Q4, the strong chain.** `graph_data._adjusting_of`: each control column (but a category) is
  held fixed by its normal score, as a straight line, beside its 10 bins; the calendar's trend,
  held that way by a line of its own before, now follows the same rule. In a chain x → m → y
  with links of correlation 0.7 and 0.8 at 400,000 rows, x and y given m measured 0.051 and
  0.048 before (two seeds), 0.00065 and 0.0024 after, below the noise floor (about 0.003); at
  0.8 and 0.9, 0.099 before, 0.0006 to 0.0025 after. `test_graph_data` holds a strong chain,
  straight and curved, under 0.005 at 200,000 rows. The binned partial correlation and graph
  check entries say so; Fisher's interval and the noise floor count the extra column.
- **Q11, held up.** The confirmation table gains `difference`, `difference_low`,
  `difference_high` (the Confirmation estimate less the earlier one, over the same contrast)
  and `verdict`: "held up" where the difference's 95% interval holds 0, "didn't hold up" where
  not, "" where there is no earlier estimate (`effects_models.difference_from_earlier_of`,
  each standard error read off its own interval, the two parts taken as independent). It
  replaces "falls inside the earlier interval", which a steady estimate on the smaller part
  misses far more often than 1 time in 20. Each claim's sentence says the verdict and the
  difference; where an effect held up but its own interval holds 0 and the earlier one
  didn't, it adds that the Confirmation part alone can't tell it from 0. The Report's
  Confirmation part opens with how many held up. The total-effect model entry says how.
- **Q12, checks.** `NodeEffect.reaches_target` and a `reaches_target` column carry the graph's
  path. A check's claim gives no "Effect:" line (its number is in its sentence), its ledger
  note ends "a check of the graph", the node_effects and confirmation captions say how to read
  one, the Summary's Node boxes mark it "(a check)", its dot's tooltip says so, and on the
  Confirmation part it says whether it gave the same result as before and whether its
  interval holds 0, as the graph says it should.

Checks: my files' tests pass; the full suite (`-n 2`) failed 11 tests, all in other builds' files
then in progress (Dashboard and workflows pages not rebuilt, the Run plan, explore's Report,
the README tests, and a Cleaning script's line). The code review's findings are fixed or
answered above; the beginner reader's report is linked above. `eda_helper/guide.html` is
rebuilt from the committed entries and this ticket's three.

**For the user:** whether "held up" (and a check's "the same result") should be softened
further, since it means no measurable difference rather than a second showing; and the guide's
older "An estimate clearly away from 0 suggests the graph is missing a path" has no criterion
for "clearly". No hand-on to another ticket.

## Comments

**Code review** (the `code-review` skill, fixed point `c197872`, its two sub-agents as
`review-standards` and `review-spec` on Sonnet), with each finding fixed or answered:

*Standards*
- New names `difference_from_earlier_of`, `difference_text`, `NodeEffect.reaches_target` and
  the `reaches_target` column without a ticket: *answered*. They are names inside Toolbox
  modules, not the Toolbox's public names (the eleven `eh.` names `test_public_names` holds);
  this ticket (0.2 ticket 19, Q11 and Q12) decided them, as the docstrings say.
- `_verdict_of` repeated `_holds_zero`'s test: *fixed*, it calls `_holds_zero`.
- `_days_of_row` read like the older `_days_of`: *fixed*, renamed `_clustered_days_of`.
- `_held_up_html` built the verdict mask twice: *fixed*, one `with_verdict` and `is_effect`.
- `_adjusting_of`'s `tested_of` only for scored plans; the `(estimate, interval, days)` clump;
  the verdict as a string; two `Claim(...)` calls in `_claim_of`; ticket labels in
  docstrings: *answered*, kept as the plainer shape the standards ask for (no type alias; the
  docstrings say what each holds; the repo cites tickets in docstrings throughout).

*Spec*
- Nothing missing or wrong. Scope: the "can't tell it from 0" sentence and the count of checks
  apart: *answered*, both keep a "held up" from saying more than its numbers (Reports are
  honest); a check's "same result" now says against what, and whether its interval holds 0.
- The difference's interval reads the normal even when clustered: *fixed* in the guide entry,
  which now says so and which way it errs; shared days err the other way, also said.
- A wide Confirmation interval always "holds up": *answered*, the Report and guide now say
  holding up means no measurable difference, not a second showing; the word itself is the
  user's (Q11), so softening it is left to the user.
- Search-found graphs get no verdict: *answered*, they have no earlier estimate to compare (the
  Training and Validation parts chose the graph), so the table leaves the verdict empty and
  the Report says so where none has one.

**Beginner reader** (Opus): [58-beginner-reader.md](../reports/58-beginner-reader.md). Its
three costliest stops and eight more were taken; two points are left to the user (below).
