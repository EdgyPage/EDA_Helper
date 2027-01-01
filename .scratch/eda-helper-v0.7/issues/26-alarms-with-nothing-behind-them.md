# 26: Alarms with nothing behind them

Type: task
Status: resolved
Blocked by: 05, 31

Design decisions · [D42](../decisions.md#d42---q7), [D44](../decisions.md#d44---q9)

## What to build

**Keep the alarm gate.** Require positive paired improvement for bins, control the family across Predictors for bins and splines, investigate spurious Boolean Leads and report unavailable checks when a store-constant column blocks OLS or Logit. Measure both any finding per null table and per-kind alarms. Preserve power on planted curves and disclose losses. Ticket 51’s forecast permutation test cannot close this.

Found by [01](01-the-adversarial-set.md), on today's Toolbox. Each says something where nothing is planted, or is silent where it shouldn't be.

- **Bins** are proposed in 98 of 100 Studies with nothing planted. `steps_explore_features._fewest_bins` takes any improvement on Validation,
  however small, the best of up to five counts. It needs an interval above 0, as a spline does.
- **Splines and bins are tested once a Predictor with no correction.** On yes/no Targets a spline was proposed in 8 of 50 Studies with
  nothing planted. Count the Predictors tried, by 03's rule for many Predictors.
- **Leads on plain yes/no lines,** in 14 of 15 Studies. Find why before changing anything: a chance near one half is missed by more
  than one near 0 or 1, which may be all it shows.
- **A column measured once a store stops OLS and Logit,** and every bins and spline check with them. The Report says the first and not
  the second. Say both, or leave such a column out of the checks and run them.

## Files

`steps_explore_features.py`, `segments.py`, `steps_explore_segments.py`, tests, the guide, `CHANGES.md`.

## Done when

- Keep public alarms, search nominations and independent claim verification distinguishable. Supply the raw test inputs, eligibility and family information to 37. Use separate truth labels for a predictive set and for its irrelevant components.
- On 01's Studies with nothing planted, number and yes/no, each kind of alarm is raised in at most 5%, bins included.
- The planted curves that bins or splines found before are still found, or the loss is here with its figures.

## Comments

- 2026-12-30, from 39: 0.6's finished Report shows the bins' fault in words too. Four Proposals said "improved on the unbinned fit" where the interval of the gain held 0 ([the reading](../../eda-helper-v0.6/reports/41-what-the-reading-found.md), model pages 2). Give the gain with its interval.
- 2026-12-31, maintainer, before the tests phase, **what is ready.** `raw_statistics` and the log's `statistics_kept` (31) hold each fit's counts, and `option_offered`, `option_chosen` and a feature check's purpose (30) name what was tried. The search of Segments is held ([D73](../decisions.md#d73---the-search-is-held-until-its-pieces-are-right)): this ticket is today's bins, splines and Leads, and builds nothing for 14.
  - *Every step's gate counts the Predictors tried,* and its interval is by whole Units. Give the gain with its interval wherever a page says "improved".
  - *Size of the check:* enough empty Studies that 5% can be told from 10%, small ones, and marked `slow` where they take long. The figures go in this ticket.
  - *Built beside this one:* 45. `docs/guide` and `CHANGES.md` are shared: keep to your own entries.
- 2026-12-31, tests phase: `tests/toolbox/test_alarms.py`, at the seams `steps_explore_models.models`, `steps_explore_segments.segments_and_leads`, and `segments.segment_tables_of` with `leads.leads_of`.
  - *A new table the tests ask for, for 37:* `table:feature-checks-<target>`, a row for each check, whether it proposed something, didn't or couldn't run. Columns: `predictor`, `feature`, `bins`, `rows`, `Units`, `unbinned score`, `candidate score`,
    `gain`, `gain low`, `gain high`, `level`, `Predictors tried`, `outcome` ("proposed", "not proposed", "not run"), `reason`, `independent check` ("unchecked").
  - *Leads, a cause found:* give every yes/no row its **true** chance, and 15 of 15 Studies of a plain line still have Leads (3 to 15 each, at 1,000 and 2,000 rows). So the models aren't at fault. The test compares a Segment's share of large
    misses with the overall share, and a chance near a half is missed by more. A site whose chances really are wrong is a Lead today and must stay one.
  - *Pass today, as guards of power:* `test_a_clear_curve_is_still_found` and `test_a_site_whose_chances_are_wrong_is_still_a_lead`. Every other quick test fails for the missing behaviour.
  - *Slow, 200 empty Studies of each type (900 and 300 rows):* not run in this phase; its helper ran on one Study of each. The slow curves test was run: 40 of 40 Studies raise an alarm on a column nothing is planted in, and at most 2 of the 20 number Studies miss their curve.
  - *Any finding per empty Study:* the slow empty-Studies test prints its share beside each kind's (`pytest -rP` shows it). Only the kinds have a limit, as Done when asks. D44 also names 5% for any finding on an empty table: write
    the measured share here, and say so if it is over.
  - *Left for later phases:* the new file's time in `tests/file_seconds.json`, and 01's own yes/no lines with the default models, which these tests don't repeat.
- 2026-12-31, implement phase. **Built:** bins and splines need the whole interval of their gain above 0, at a level shared (Bonferroni, each kind apart) among every number Predictor, and for bins its five counts; `table:feature-checks-<target>`; the gain with its interval in each Proposal; and Leads that test wrong chances.
  - *Choices left open:* (1) A number Target's check now compares the **mean** absolute error, not the median. On the median, the counted interval found 11 of the 20 number Studies' planted curves, and 16 of 20 uncounted. (2) The gain's interval is the normal one from the draws' spread, since 99.9% would need 25,000 draws. (3) A yes/no Segment's test takes off the large misses its own chances expect (`large_miss_excess`). (4) Every Segment's adjustment, number Targets' too, counts every group the scan scored: with (3) alone, 11% of 200 plain lines at 2,000 rows had a Lead. The groups the tree dropped aren't counted. (5) Where a number repeats a category and stops the fit, the other numbers are checked without it, with a warning. OLS and Logit themselves still stop, as before.
  - *Measured, 200 empty Studies of each type (900 and 300 rows), run by a script on the slow test's helpers, not by the slow test.* Number: bins 0.5%, splines 0.5%, Leads 0.5%, any finding 1.5%. Yes/no: bins 1%, splines 2%, Leads 0%, any finding 3%. True chances of a plain line: a Lead in 0 of 200 at 1,000 rows and 2 of 200 at 2,000.
  - *Power, same way:* 40 of 40 planted curves found (3,000 and 1,000 rows, a fifth of the variance), 1 of 40 Studies with an alarm beside. The site with wrong chances is a Lead in 40 of 40. Weaker curves, smaller Studies and sites only partly wrong weren't measured, so a loss there isn't known. These choices were tuned on the Studies counted here, so the shares aren't from fresh ones.
  - *Edits outside Files:* `suite_models.py`, where the paired gain is measured (its level, its score and why a fit failed); one sentence in `report_explore_segments.py`, untrue of a yes/no Target otherwise; `guide.html` rebuilt; one test renamed in `test_segments.py`.
  - *Not run:* the byte check, the scaling tests and the full walks. This changes explore's results, so the byte check would differ.
- 2026-12-31, fix phase, four failures. **Two test Studies leaned on bins the old gate proposed from noise,** so their data changed, not their assertions:
  - `test_run_log.py` (outside Files): its only fill was the missing level of a noise bins column. The Study now has some orders with no site, a fill in both Targets whatever is proposed.
  - `test_replay_models.py` (outside Files): `linear_svm` is pinned to SMOTE-NC, which needs a category, and `carrier` had one only through its bins. `carrier` now bends with the weight, so bins of it are proposed again.
  - `test_screens.py`'s mutual information time (2.51x against 2.5x, with five workers running) was the machine's load: alone it grew 2.21x. No ticket code is in that path, and nothing changed.
- 2026-12-31, review fixes. **Fixed, Standards:** every numbered finding. In code: one function for a large miss and one for the floors; the names; the warning's title; the Proposal names its measure ("The mean absolute error fell by", "The AUC rose by"); `gain low` and `gain high` in both tables;
  no tie breaker columns where a Target has none; a flat-peak test of the loop over numbers and categories (`test_steps_explore_features.py`). **Fixed, Spec:** the Segment table's new column `groups_counted` gives 37 the size of each adjusted p-value's family; a gain with no interval says why.
  - *Declined:* (1) `independent check` stays one constant: 37 reads it, and the tests phase asks for it. (2) `Segment.searched` stays on the Segment: the tests fix `scan_segments_of`'s return. So where the scan keeps nothing, the tree's Segments are adjusted without its count, as reported. (3) The gain is one subtraction in each of two modules, and sharing it would widen the return for nothing.
  - *A blind spot in the empty yes/no count of Leads:* a Lead needs the gap in every compared model, up to five. The baseline gives every row one chance, so it never has one. With three or four models it is always compared, and no yes/no Lead can come up. The 0% above, and that half of the slow test, say nothing of yes/no Leads. Counted again with the two best models compared, below; `test_a_plain_yes_no_line_has_next_to_no_lead_by_two_fitted_models` holds it.
  - *Fresh Studies, seeds from 1000, not those the rules were tuned on.* Empty, 200 of each type, 900 and 300 rows: number, bins 0, splines 1, Leads 0, any finding 1; yes/no, bins 2, splines 1, any finding 3. Yes/no Leads by the two best of Logit, LDA and gradient boosting: 1 of 200 empty Studies, and 3 of 200 plain lines at 3,000 and 1,000 rows (bins 3, splines 1). Before this ticket the same lines had Leads in 40 of 40 and bins in 40 of 40. True chances: 0 of 200 at 1,000 rows, 2 of 200 at 2,000.
    These are 01's plans on this ticket's own seeds and rows. 01's 5,000-row runs of the whole Workflow weren't repeated.
  - **The loss, old rule against new, same 20 fresh Studies a row** (the four clear curves; Training and Validation rows; share of variance planted):

    | Target, rows, share | Curve found, before | Curve found, now | Alarm on another column, before | Now |
    | --- | --- | --- | --- | --- |
    | number, 3,000 and 1,000, 20% | 20 | 19 | 20 | 1 |
    | number, 3,000 and 1,000, 10% | 20 | 15 | 20 | 1 |
    | number, 3,000 and 1,000, 5% | 20 | 5 | 20 | 1 |
    | number, 900 and 300, 20% | 19 | 14 | 20 | 0 |
    | yes/no, 3,000 and 1,000, 20% | 20 | 18 | 20 | 2 |
    | yes/no, 3,000 and 1,000, 10% | 20 | 16 | 19 | 0 |
    | yes/no, 900 and 300, 20% | 20 | 18 | 20 | 0 |

    The old rule "found" nearly every curve because it proposed bins for nearly every column, so its count isn't power. Weak curves are now often missed.
  - *Scaling, only the tests near the change, all pass:* `test_segments.py`'s, with the period, model-count and paired-comparison ones (growth 1.02x to 2.18x of 2.5x), `test_rote_models_scale_with_numeric_predictor_width` (1.11x for twice the Predictors) and the new flat-peak test.
  - **For the user:** a number Target's check compares the mean absolute error, and the leaderboards the median. The ticket didn't ask for it. The median found 11 of 20 planted curves where the mean finds 20. Keep it, or go back to the median?
  - *Edits outside Files:* `suite_models.py` again (keys with no empty second one); `guide.html` rebuilt.
- 2026-12-31, wording phase. The beginner reader's report is [reports/26-beginner-reader.md](../reports/26-beginner-reader.md), word for word but for its local path, written as `<user folder>`.
  - *Fixed, by words added or made plainer:* the gain's interval gives its level, and the bins' Proposal its five counts (stop 1); how the fewest bins win a tie (2, 4, 9); the AUC's minus sign (3); "unchecked" and a gain with no interval (5, 6); where the table is (7); the division behind each level (8); which column to leave out, and what to do where Units aren't known (10, 11); the Leads and Benjamini-Hochberg entries' count of tests (13); a worked example of a right chance that misses (14); the Claim's two comparisons told apart, and the test's context (15, 16, in part); what the adjustment leaves out (17); `large_miss_excess`, how to read it and its formula (18). The spline entry now says no later rows have tested it, as the bins entry does.
  - *Left, since a fix is no wording:* the Report's "over N tests" counts the ledger's rows, not `groups_counted` (12, in `report.py`), so it names too few. No page of the Report cites the checks table (7).
  - *Left for the user, since a fix changes what a sentence claims:* that a yes/no Segment is compared with 0 where the overall excess is below 0, in the Claim and the Report's context (15, 16; the guide says it); and every sentence under the report's "claim more than their numbers show", the understatement among them.
  - *Edited outside Files:* `report_explore_segments.py`, the same sentence as before. `guide.html` is built again.
- 2026-12-31, fix phase, three failures. **The slow test stopped on a real fault of `straightening_power_of`,** which no ticket code is in: a made count of a site's rows (140 to 171) got a Box–Cox power near -10, which leaves every value the same but for rounding. Its skew was then noise, and in some Studies the power was kept, so an interaction was made of a constant.
  - *Edit outside Files:* `suite_transforms.py` now gives no power where the straightened values differ by rounding alone (`LEAST_RELATIVE_SPREAD`), with a test in `test_suite_transforms.py`. Without it the slow test here can't finish.
  - *Long body:* `_feature_comparison_of` was 51 lines. Marking the Confirmation rows as left out is now a function of its own, `_with_confirmation_left_out`.
  - *The slow test's function, run by a script with warnings as errors, since plain pytest leaves it out:* it passes. Of 200 empty Studies, number: bins 0.5%, splines 0.5%, Leads 0.5%, any finding 1.5%. Yes/no: bins 1%, splines 2%, Leads 0%, any finding 3%.

- 2027-01-01, maintainer: the standard suite passed whole on this branch, without a time limit. Merged on the user's "carry on with the build", after the loss of weak curves had been put to them with the recommendation to take it. They didn't answer that question by name, so it is theirs to turn back.
  - *The mean absolute error stays* as the measure of a number Target's check: the median found 11 of 20 planted curves, and the mean 20.
  - *For 48:* the reader's sentences that claim more than their numbers show, and whether a Claim says that a yes/no Segment is compared with 0.
