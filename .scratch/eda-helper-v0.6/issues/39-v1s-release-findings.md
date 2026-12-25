# 39: What v1's release check found, checked against today

Type: task
Status: resolved
Blocked by: -

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

[v1's release ticket](../../eda-helper-v1-build/issues/55-the-v1-release.md) never closed. Its Comments end with a
beginner reader's findings on that version: a transform the explore Report denied, printed guidance that leads to a
refusal, too many Leads against the README's promise, a Split Proposal that fails its own rule, and smaller facts.

- Check each against `dev`, by running the example, and say here which still hold.
- Mend those that do. One that changes what the Toolbox does goes to the user.
- Then close v1's ticket, pointing here.

## Files

- `eda_helper/report_explore_models.py` (1: a raw column's line beside its models)
- `eda_helper/column_types.py` (4: what accepting a Grouping column does to the Split)
- `eda_helper/segments.py` (5: the caption's Confirmation score)
- `eda_helper/workflows.py`, and `docs/workflows.md`, which is made from it (5: step 4's title)
- `docs/main-readme.md` (5: Step 11)
- `docs/guide/`: `box-cox.md`, `why-no-mean-for-skewed-data.md`, `percentile-contrast.md`, `segment-error-measures.md`,
  `why-no-significant.md`, `the-split.md`, `anderson-darling.md`; and `eda_helper/guide.html`, which is made from them
- `eda_helper/suite_tests.py` (3: the groups' spreads in a claim), added after the reviews
- tests: `tests/toolbox/test_report.py`, `test_suite_tests.py`, `test_public_names.py`, `test_segments.py`, `test_column_types.py`, `test_steps_prepare.py`;
  `tests/repo/test_readme.py`
- `CHANGES.md`; v1's ticket 55

## Done when

- Each finding has a line: fixed since, and by what; mended here; or the user's.

## Comments

**2026-12-25. Each numbered finding, checked on a prepare run and an explore run of the example at a tenth of its
orders (the tests' `example_explore_run`, its small suite, fewer resamples), run to the end before and after the mends.**

1. **A transform the Report denied.**
   - The made column, `distance_km_log`: fixed since, by v1's fix wave (0.2's ticket 19, Q1).
   - The raw column, `distance_km`: it still said "no transform was offered for it". Mended here: "its transform is a
     column of its own, distance_km_log". The same for `travel_minutes` and `fuel_cost`.
   - The Box-Cox entry said explore "uses what the Decision kept". Mended here: explore reads the columns you offer.
2. **Printed guidance that leads to a refusal.**
   - The `billing_date` hint: fixed since, by v1's 56. It prints `<answer>` and names the change the warning gives.
   - Applying an edit twice: fixed since, by v1's 57, in the notebook and the README.
   - The self-check against README Step 21: fixed since, by v1's 57 and 59. Explore's models step now waits for its
     Decisions, so none is left open.
3. **Leads and the harbour finding.**
   - The README's promise: fixed since, by v1's 57 (why each is Partial) and by the README's Step 20, which now says to
     read each Lead's two misses side by side. `test_readme.py` holds that at least two of `order_value`'s Leads name
     harbour. Its walk is full-size, so it wasn't run here.
   - The mean and rank tests that disagree: half fixed since, by 0.3 (`9278e993`). The claim says that their p-values lie
     on opposite sides of the cutoff. It gave the groups' spreads only where an assumption had failed, as on the small
     run, and not at the example's full size. Mended here, after the spec review: a claim whose mean and rank tests part
     always says what Brown-Forsythe's test found and gives the narrowest and widest groups' standard deviations.
   - Leads that read as "big orders miss by more": **still so, and the user's to decide**, below.
4. **The Split Proposal.**
   - Taken by `accept_all` without a warning: fixed since, by v1's 56. It warns, and waits for a reason.
   - Stratified on supplier as a side effect: the README has said so since v1's 61, but `grouping:supplier` itself
     didn't. Mended here: its evidence says that the Split balances its parts by the column.
5. **Smaller facts.**
   - README Step 11, on Step 4's Proposals and on steps that aren't run again: mended here. Steps 4 to 7 do run again.
     `missing:late` comes at Step 3, and `grouping:supplier` at Step 4, not among Step 9's 14. Prepare's step 4 title
     said that it proposes which values mean missing, which step 3 does: mended.
   - The median and percentile-contrast entries: mended here, to what explore gives.
   - The caption that promises a Confirmation score: mended here, and in the guide's entry. It now says that the fairer
     size needs at least 100 rows and 5 Units of the Segment on the Confirmation part, the floors a Segment is ranked at.
   - "p = 0": fixed since, by 0.2 (`34f3b57a`). It prints "p < 0.001".
   - Guide sentences that claim too much: the Leads entry was fixed by 0.5 (`e253ced5`). Mended here: a few cents giving
     a tiny p-value (false at the example's spread), two in the Split's entry, and one in Anderson-Darling's.

**Its other hand-ons.** `.eval-local/` in `.gitignore` and the fresh-process `ALLOWED` entries: done, by v1's 60. The
map's Decisions line for 49 is a record of a closed map, so it is left.

**Not checked.** The reader's report also lists single stops, "a moment" or "a reread" each, that the ticket doesn't
number. Only those that a finding above covers were checked.

**For the user: Leads that follow the size of the Target.** At a tenth of the orders, 3 of `order_value`'s 4 Leads are
orders of 4 or more items, one of them at the four sites that aren't harbour or central. Larger orders are worth more,
and the models miss by more on them. That may explain those three Leads, but each says "No column checked explains the
gap". That check asks whether a column predicts which way a model misses, not whether larger values miss by more.

- **A. Leave it.** Step 20 already says to compare the two misses.
- **B. Add a check.** Compare the Segment's misses with those on other rows predicted about as large. Where that closes
  at least half the gap, the Lead says so and is listed last. It changes the Leads table, so it needs its own ticket.
- Recommended: B, since a person following these Leads would visit sites to explain what order size may explain.

**For ticket 30** (`copilot/`, not touched here):

- File 07, R10, sends every edit refused because `run.json` changed back to the Dashboard. It should first say: open
  `run.json`; if it already holds the edit, the edit is applied, and nothing is left to do.
- File 04 could say that accepting `grouping:<column>` also makes the Split balance its parts by that column.

**Reviews.** The standards and spec reviews and the beginner reader ran on `fc9d6014`. The reader's stops and what was
done with each are in [39-beginner-reader.md](../reports/39-beginner-reader.md). From the reviews:

- Spec: the claim's spreads (finding 3 above), and the skewed-data entry, which now says what a yes/no Target gets.
- Standards: `_transform_of`'s variable is named `proposal_id`; README Step 11 names Step 4 of 8 and its long sentence is
  split; prepare's step 4 title names the Unit key, the Grouping column and the levels models keep.

Nothing here needed a file of 17's or 24's.

**Tests.** `run_tests.py near dev` ended with two failures. Ruff's two long lines were this ticket's: mended, and that
test then passed on its own. `test_public_names.py::test_every_python_file_of_the_toolbox_is_imported_above` failed on
the base commit too, since the file didn't import `eda_helper.links` (ticket 16's module). At the maintainer's word it is
mended in the second commit: the file now imports `links` and the 20 other modules it relied on another import for.

For the second commit, `run_tests.py near dev` ran to its end with 11 failures, all from one word the guide bans, "cause",
in the percentile-contrast entry. It is reworded, and those tests then passed, with the guide's and the standard's own
test files. `near` wasn't run again after that one sentence.

- 2026-12-25, maintainer. The [byte check](../../byte-check/77b3d870-6d350526.md) finds 24 of 3,058 files different, each by
  the words this ticket mended. No number moved. The question on Leads that may only reflect a row's size is with the
  user.
