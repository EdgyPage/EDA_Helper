# The sweep's four faults

Type: task
Status: resolved
Blocked by: 12

## What to build

The four Report faults 12's sweep found, which the user asked to fix ("yes, fix the four
Report faults", 2026-12-18). Each was repeated across readers and views
([the comparison](../reports/12-sweep.md#faults-readers-found-on-the-builds-pages)).

- **A difference's interval keeps its sign.** "lower by 0.9279 percentage points (95% interval
  0.2546 to 1.6013)" printed the interval unsigned beside the signed Effect line and how-sure
  line (−1.601 to −0.2546). A difference names its direction, then its number and interval
  with their signs: "lower, at −0.9279 percentage points (95% interval −1.6013 to −0.2546)".
- **The unusual-row caption counts the rows it marked.** It gave the 1% rule, the rows scored
  and the rows left out, and five of six readers added the last two (208, for 197). It says
  the 1% is of the rows scored and how many rows that marks. In explore, whose table lists the
  later parts' marked rows too, it also counts those.
- **The run's opening can be cited.** "About this run" held the claim counts and the ranking
  rule with no id. It gets the id `about`. It stays before the Principal findings, folded in
  Brief and Decide as before, since its notices qualify them (18's beginner reader, stop 9).
- **The Confirmation table marks what "first" ranks.** The overview ranks each leaderboard's
  picks and the baseline; the table beside it also lists models scored only as a Segment's
  best, some with smaller errors. A `compared_for_first` column marks the rows compared for
  first place, and the caption says what it marks and where "first" is said. The overview's
  sentence names the column.

## Files

- eda_helper/report_claims.py, steps_explore.py, report_overview.py,
  steps_explore_confirmation.py, winner_checks.py
- tests/toolbox/test_report_claims.py, test_steps_describe.py, test_steps_explore_drift.py,
  test_report_overview.py, test_steps_explore.py, test_winner_checks.py,
  test_report_explore.py
- tools/copilot_tasks/25-a-report-s-views.toml (its sample Report lines' wording)
- CHANGES.md (0.4.0's "Reading a Report")

## Done when

- Each fault has a test that failed before its fix.
- The Definition of done, the beginner reader among it.

## Comments

**The beginner reader, on the first draft** ([report](../reports/18-beginner-reader.md)). Its
costliest stop: moving "About this run" under the findings put the run's caveats (a
Confirmation part opened more than once, open Proposals) after the findings they qualify. The
move was undone and the opening given an id in place. Its other changes: explore's caption
counts the later rows too; the column is `compared_for_first`, added only with its sentence,
which names where "first" is said; counts go through `count_of`. The report's last section
answers each stop. Left for a later ticket: "eligible Training rows" means complete rows in
`outliers.py` and the Statistics guide, but every Training row in the caption's
`population_text` (stop 5).

**The code review** (review-standards and review-spec, on Sonnet), and its answers.

- Standards, hard: five comments in shipped files cited "12's sweep" ("What ships names no
  planning record"). Removed; each keeps its reason in plain words.
- Standards: `ranked` sat positional beside the bool `every_model`. Now keyword-only, and both
  callers name it.
- Standards, kept: `_confirmation_scores_result`'s `if checked:` block adds the sentence and the
  column together, so neither appears without the other (the reader's A5); splitting it out
  would part them. `RANKED_SENTENCE` and `_overturn_of` say "not compared/ranked" in two
  places, but each speaks of its own page's sentence, and the second points to the first's
  column.
- Spec: "the overview's sentence names the column" means `_overturn_of`'s sentence, the one
  the sweep's readers stopped on, which appears only when the two parts' winners differ;
  the table's caption names the column every time.
- Spec: no test covers the table with no checked model. Nothing is compared then, so the
  column and its sentence are left out together; `test_bayesian_network.py` runs that case
  for the unavailable caption.
- Spec, outside the Files: 2de208a, a README line defining "Segments where models miss" where
  the template first uses it. Ticket 15 made the name a glossary term and the glossary test
  failed on dev; the fix is its own commit, read by the beginner reader's second pass.

**The beginner reader's second read** ([report](../reports/18-beginner-reader.md#second-read-on-the-revised-wording)).
It found one stuck stop: the caption sent readers to a graph only the Data packet holds. It
also found one untruth: the list left out the best plain fit. Both are fixed, with its
wording stops; the report's last section answers each. Left for later: the "About this run"
fold's summary doesn't say the run's caveats are inside, and `outliers.unusual_rows_of`'s
docstring says "eligible Training rows" for the complete ones (stop 5).
