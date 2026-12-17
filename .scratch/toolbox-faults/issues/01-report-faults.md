# 01: Report sentences the Toolbox writes that contradict the tables beside them

Status: resolved

## What prompted it

The report-readability map's persona readers, over two design rounds, flagged sentences in the
Report content the Toolbox itself writes that contradict the tables beside them. They are
listed in `.scratch/report-readability/reports/v2.md`, "For the Toolbox, outside this map".
Explore's "first on Confirmation" sentence was fixed on dev (`9fc3670`) and is out of scope.

## The task

For each item, confirm it on a fresh run made from the tutorial Study
(`tools/review_output.py study`), then fix it test-first, or write down why it is not a fault.
Do not raise the Toolbox version.

1. Effects' Effect estimation: a figure's Source line says "drawn from N rows; none left out"
   while its table counts `rows_left_out` 625 (late) and 89 (order value).
2. Describe's relationships: supplier against billing date gives eta 0.08735 with a 95%
   interval of 0.1097 to 0.1328, which leaves out its own estimate; three more supplier rows
   do the same. Make the estimate and interval agree.
3. The collinearity note says "Over 5 is worth a look" while the flag column flags VIF 10 or
   more. Pick one rule and say it once.
4. Describe's weekly late control chart: its centre line (0.1743) sits beside the overview's
   19.4% late share with no word on why. Say which it is where it is drawn.
5. Describe's missing-patterns table shows the 10 commonest sets and states the cap nowhere
   beside it. Say it beside the table.
6. Effects' graph check shows an empty "0 rows" table under "Nothing to check".
7. Effects' Prior exposure lists the Explore run twice, as "unknown" and "possible".
8. Explore's Confirmation coverage-by-site table has no id.

## Decision on item 2 (the user, 2026-12-17)

"Use A": correct eta for chance as Cramér's V already is (the square root of omega squared),
and centre the share measures' bootstrap intervals (eta, omega and epsilon squared) on their
estimates, Explore's included. Run the beginner reader on the changed wording, and add a
CHANGES.md line saying what moved and why. No version change.

## Diagnosis

1. `charts_findings.effects_chart` passed 0 as the Source line's rows left out.
2. Supplier has 150 levels over 20,787 rows, some under 30 rows, so Cochran's rule took the
   percentile bootstrap. The plug-in eta is almost all chance (F = 1.06, p = 0.28, omega
   squared 0.00046), and resampling small groups adds that chance spread a second time, so
   every resample sat above the estimate. Omega and epsilon squared failed the same way.
3. The rule has two tiers (5 flags, 10 is serious and starts pruning); each caption named one.
4. `i_mr_chart_of_means` draws the mean of the weeks' points, each week weighing the same.
5. `steps_describe.missingness`'s caption never named `MOST_PATTERNS`.
6. `report_effects_checks._checks_html` placed the table whatever its rows.
7. `report_publish` checked each of the run's datasets (scopes) apart and kept both findings
   for one earlier record.
8. `report_explore_confirmation._coverage_html` placed its tables with no id.

## Commits

On `fix/report-toolbox-faults`:

- `fba92ee`: item 2.
- `a203d36`: items 1 and 3 to 8.
- `f806e21`: a refactor for item 4, one yes/no check.
- `8f3d8a2`: answers the code review and the reader's round 2, and adds this ticket.
- The commit after it: removes `eta_squared`, left with no caller by item 2. It also makes eta
  squared's guide entry an Idea, answers the reader's round 3, and records the fresh runs.

## Reviews

- Beginner reader, round 1: `.scratch/toolbox-faults/reports/01-beginner-reader-1.md`.
- Beginner reader, round 2, item 2's wording and the final wording of 1, 3, 4 and 5:
  `.scratch/toolbox-faults/reports/01-beginner-reader-2.md`. Each stop and what changed is
  there.
- Beginner reader, round 3, the guide entries changed when eta squared became an Idea:
  `.scratch/toolbox-faults/reports/01-beginner-reader-3.md`.

### Code review (Standards and Spec, over `84db265...a203d36`)

No hard violations. Answers:

- Standards, `omega_squared`'s docstring broke a line short: rewrapped.
- Standards, `_bootstrap_method_of`'s `centred` flag: kept. One function writes every bootstrap
  method's wording, so the centred one can't drift from the plain one.
- Standards, `_share_with_bootstrap_interval` beside `_effect_with_bootstrap_interval`: kept.
  They differ in the interval (centred and clipped to 0 to 1 against plain), and both read the
  one resampler, `intervals.bootstrap_replicates`.
- Standards, `prior_exposure_of`'s dense condition: the rank is named, `_strength_of`.
- Standards, the missing-patterns caption's `.strip()`: now joins only the sentences it has.
  The caption's line was over ruff's 96 too, which the rewrap fixes.
- Standards, the centre-line note compares text, not numbers: a comment says why (a gap the
  page can't show needs no note).
- Standards, `FLAGS_SENTENCE` said nothing of VIF: renamed `VIF_FLAGS_SENTENCE`.
- Standards, `rows_left_out` now required by `effects_chart`: a column, not a public name;
  `graph_menu.EFFECTS_COLUMNS` lists it, and the effects step has always written it.
- Standards, "Source checked: yes" on `correlation-ratio.md`: its Sources are the omega
  squared entry's, already checked, and the two Wikipedia pages it had, unchanged.
- Standards, the one-function table: rows below.
- Spec, reader never read item 2's wording: round 2 reads it.
- Spec, fresh-run confirmation: the before and after runs are compared under "Fresh runs".
- Spec, item 1 gives one model's left-out count: by design. The line names the model it
  reads ("the model that used the most"); the table beside it gives each model's.
- Spec, item 4's note in fractions against the overview's percent: the reader's round 2
  stopped there too. A yes/no column's note now gives each mean with its share,
  "0.1743 (17.4% yes)". Whether a column is yes/no is `suite_transforms.is_yes_no`, moved
  there from `effects_models` in its own commit so the charts share it.
  `designs._is_yes_no` stays apart: it reads a Series, and a missing value there means not
  yes/no, where `is_yes_no` skips it.
- Spec, item 5's basis: the sentence and the table count the same rows, the step's selected
  rows (`dataset.rows`).
- Spec, item 8's test didn't check the ids differ: it now asserts each is unique.

## Rows for the one-function table

| Task | The one function |
|---|---|
| Bootstrap resamples of a statistic over groups | `intervals.bootstrap_replicates` |
| A bootstrap interval centred on its estimate | `intervals.centred_interval_of` |
| The VIF flag's rule in words | `collinearity.VIF_FLAGS_SENTENCE` |
| Whether a column, read as numbers, is yes/no | `suite_transforms.is_yes_no` |

## Fresh runs

Two tutorial Studies (`tools/review_output.py study`, about 50,000 orders), one from dev at
`84db265` (before), one from `a203d36` (after; this ticket's later wording is held by tests).

| Item | Before | After |
|---|---|---|
| 1 | Effect estimation: "drawn from 30,146 rows; none left out" | "30,146 rows; 625 left out (by the model that used the most ...)" |
| 2 | supplier against billing date: eta 0.0873, interval 0.1097 to 0.1328; 4 of 43 share rows with an interval leave out their estimate, all supplier pairs, all percentile bootstraps | eta, bias-corrected, 0.0215 (out of the top 30, so no interval); 41 of 41 share rows (27 distinct) inside their intervals |
| 3 | Explore's VIF caption: "Over 5 is worth a look." | both flags named, in Describe and Explore |
| 4 | the late chart's centre line, 0.1743, with no word | "The centre line, 0.1743, is the mean of the 62 points ... Over all 20,365 rows ... the mean is 0.1942." |
| 5 | the patterns caption states no cap | "at most 10" |
| 6 | "nothing to check" followed by the table of graph checks | no table |
| 7 | Prior exposure: late and order_value each listed as unknown and as possible | each listed once, possible |
| 8 | coverage tables with no id | `target-late-coverage`, `target-late-coverage-by-segment`, and order_value's |

The after run's share intervals are all Steiger's: every pair that shows one has groups of 30
rows or more, so the centred bootstrap is held by the unit tests, not this run. On the Clean
dataset's 50,183 rows (every supplier 57 rows or more) supplier against billing date gives
eta, bias-corrected, 0.0221 with Steiger's interval of 0 to 0.0371, and plug-in eta squared
0.00346 beside that same interval's 0 to 0.00138. The plug-in measure falls outside an
interval made for the population's share, which is why no step reports it now: `eta_squared`
had no caller left once the correlation ratio took omega squared, so it is removed and its
guide entry is an Idea.

Scaling: `test_epsilon_squared_scales_when_rows_double`, the one scaling test of a measure
item 2 changed, ran alone at 250,000 to 500,000 rows: 2.23x against its 2.5x bound. An earlier
2.82x came while both Studies were running on the same machine. The centring adds one mean
over the resamples, so the cost is unchanged.

Seen in passing, outside this ticket: the effects Report's causal-graph figures read "drawn
from 0 rows; none left out", as a graph drawn by hand reads no rows.

## Follow-ups, for the user to decide

- Epsilon squared, Kruskal-Wallis' effect size, is not corrected for chance. On groups that
  differ by chance alone it reads above 0, and its centred interval can leave out 0 (the
  guide's example: 0.062, 0.025 to 0.103). Correcting it, as omega squared corrects eta
  squared, would change what Explore's test grid reports.
- Cramér's V's percentile bootstrap, for a category of many small levels, likely has the same
  resampling bias that item 2 found in the share measures. Not checked here.
