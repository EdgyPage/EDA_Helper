# The build's sweep and the change notes

Type: task
Status: resolved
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

- 2026-12-18, maintainer: the sweep's task changes, each to make a request or key true of the
  build's Reports (the full list and why is in
  [the comparison](../reports/12-sweep.md#task-changes)):
  three cold tasks' links to round 4's folders; the eta conflict, fixed by correcting eta for
  chance, replaced by `analyst-strongest-pair`; the overview's "one in five" and "tied", which
  it no longer says; Evidence's new wording for central; the collinearity task, reworded so
  the table settles it; the rows left out, whose source line now gives 625. `score` copies a
  reader's "Pages opened" line as written, and some readers wrote absolute paths there: the
  committed scorecards have them replaced with `<user folder>`.

- 2026-12-18, maintainer: the code review's findings and answers.
  - Standards: a 100-character ticket line and a 97-character comparison line, rewrapped; the
    CHANGES sentence's semicolon chain, split into three sentences. The old id
    `analyst-eta-outside-interval` is left only in past rounds' scorecards.
  - Spec: the baseline's commit is now named in the comparison (`study` at dev `13a8dd0`).
    The task files no longer match rounds 6 and 7 word for word: each round's tasks and keys
    are frozen in its `round.json` when it is briefed, and its scorecard is scored from there.
    The two requests reworded after round 7 kept their keys. The Answer now says Brief and
    Decide each score below their prototype, and names D18's cross-check and D14's failing
    criteria apart. Left for the user: the Files line allows "only a task whose key the
    build's honest numbers changed"; most changes here fix a request's premise or link that
    the build made untrue, with the key unchanged. The comparison lists each with why.
  - The drift review runs over the push, before the user pushes dev.

## Answer

81 readers read the build's Reports in three rounds of 27, one per persona, Report and view:
scorecards [5](../reports/sweep-5.md), [6](../reports/sweep-6.md) and
[7](../reports/sweep-7.md), compared in [12-sweep](../reports/12-sweep.md). Round 5 ran on
seven tasks the build had made untrue; rounds 6 and 7, on the fixed tasks, are the comparison.

Right answers out of 95, rounds 6 and 7's mean against round 4's chosen design (D40):

| View | Round 4 | Build |
| --- | --- | --- |
| Brief (`a`) | 86 | 83.5 |
| Decide (`c`) | 88 | 84.5 |
| Evidence (`c`) | 89 | 90.0 |

Evidence holds its prototype. Brief and Decide score below theirs, 2.5 and 3.5 answers in 95,
findings for the user and not a reason to reopen D40. Each gap sits in one cell:

- Brief on explore, 24 against 29: the ops manager runs out of time on `segments_and_leads`
  (about 35,000 words) before the Leads, and the generated Headline calls central "the worst
  of 56 ranked Segments" without its measure, where the prototype named it in words.
- Decide on describe, 24 against 28 (21 and 27 in the two rounds, within the noise): the
  overview leads with correlations only, so the floor reader has no figure to start from.
  That is D45's seam.

Faults readers found on the build's pages, each a Report change outside this ticket: the
Effects Headline's unsigned interval under "lower by"; the unusual-row count, never stated, so
five of six readers worked out 208 for 197; explore's 221-word overview block before its first
Headline; "first on Confirmation" holding only among six models; and figures only in folded
tables or the packet. The routed reader stops: 16's third-pass stop 5, 17's stop 6, 16's
third-pass stop 3 and, in part, 16's stop 14 are confirmed; the rest are dropped. Every view
passes D18's cross-check (no view hides a Principal finding, a warning beside it or a Citation
chip). Two of D14's structural criteria fail: seven pages draw no figure and are not marked as
having none (3), and explore's overview has 221 words before its first Headline (6).

`CHANGES.md` gains "Reading a Report" and "Periods with more than one Target" in 0.4.0. The
beginner reader read the first draft ([report](../reports/12-beginner-reader.md)): it found
four claims untrue of the Toolbox (every interval "95%", Prepare's findings, every section a
Headline, Periods' "Target change") and ten other stops; the entry is rewritten for each.
