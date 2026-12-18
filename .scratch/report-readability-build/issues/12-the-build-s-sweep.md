# The build's sweep and the change notes

Type: task
Status: claimed
Blocked by: 05, 06, 07, 08, 09, 10, 14, 15, 16, 17

## What to build

The check that the build kept what the prototypes won.

- Make the baseline again at the build's commit with `tools/review_output.py study`.
- Run one sweep of 81 readers on it with this map's three task sets (find, judge, stress),
  as 12's round 2 did, and commit its scorecard to `.scratch/report-readability-build/reports/`.
- Compare it to 12's round 2: each view against the design D40 chose for it. A view that
  scores below its prototype is a finding for the user, not a reason to reopen D40.
- `CHANGES.md` says what a reader of a Report now sees, within 0.4.0 (D39).

## Files

- CHANGES.md
- .scratch/report-readability-build/reports/
- tools/report_tasks/ (only a task whose key the build's honest numbers changed, with why)

## Implements

D36 to D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The scorecard is committed and compared, and the comparison is in the Answer.
- The beginner reader reads `CHANGES.md`'s entry; its report is linked here.
- The Definition of done.

## Comments

- 2026-12-18, maintainer: the beginner readers' stops routed here from 15, 16 and 17, for the
  sweep to confirm or drop with its 81 readers before any is built:
  - 16's reader: 7 (Decide doesn't say its numbers follow the run's order), 9 (on the
    Confirmation page the claim and its check are one number), 14 (not every caption folds in
    Brief), 17 (the print notice on every page), and eda's artefact Headline saying what it
    measures ([report](../reports/16-beginner-reader.md)).
  - 17's reader: 3 ("sum of" in forecast's ahead line), 5 (count units in the weekly line
    chart), 6 ("less" beside the finding's "minus"), its four claims larger than their
    numbers, and marking the Pareto's aliased bars ([report](../reports/17-beginner-reader.md)).
  - 15's readers' stops its Comments leave open, after 16 takes those in its Files.
  - 17's second reader pass: stop 4 (a count's title names the measure though it counts dated
    rows) and stop 11 ([report](../reports/17-beginner-reader.md)).
  - For `CHANGES.md`: every interval is now named "95% interval", never "95% CI" (17); the
    forecast graph's title and the ahead line are reworded; Periods runs every Target (15).
  - 16's third reader pass: stop 2 (the explore grid's "Test ledger" link never reaches the
    library's Test ledger), 3 ("held up" defined only in CONTEXT), 5 (a signed estimate under
    "lower by"), 6 (Hsu's `tied_for_best` column and the guide's "tied for best"; 102.4
    beside 103.6), 12 ("Order_value" capitalised by `wording.sentence_start`)
    ([report](../reports/16-beginner-reader.md)).
