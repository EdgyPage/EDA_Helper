# 59 · What judges a small table

Type: research
Status: resolved
Blocked by: 53

Design decisions · [D55](../decisions.md#d55---when-one-model-replaces-another), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row), [D77](../decisions.md#d77---what-judges-a-small-table)

## Answer

**One Validation part stays the judge,** by the marks and by the user's word of 2027-01-01 ("You're done here and you showed what I wanted to show").

- *Small tables want Training rows first.* On the same tables, from 1,200 Training rows and 360 of Validation, more of both bring 29 points, more Training alone 21, and more Validation alone 6.
- *Folds, each step chosen again in each,* recover 7 more at 600 and 1,200 rows, with false finds held. At 5,000 rows they aren't shown to match (-1.2, -5.9 to +2.6), for about four times the computing. They aren't built, and the fresh test wasn't run.
- *For the Report,* 61 says where the rows are too few to tell, and about how many would do.

## Question

One Validation part judges every step of the search. On a small table, or where a yes is rare, it can't tell a right step from a wrong one. Do folds over the same rows judge better, once the step is chosen again in each fold? It touches no product code.

## Measure

- *Which judge,* in 53's search: one Validation part, as now; folds with the step's column, form and place chosen again in each; the same with the choice held, to show what that costs; folds for the steps and Validation for one last look; folds repeated, or later in time.
- *53's false finds where rows share a Unit,* which nobody has measured. If they pass 5%, carry over the research search's noise by Unit (`fits.Left.sure`) and measure again.
- *A failure that starts at Validation* can only be seen by a later part: what each judge does to the failing meter.
- *Cost,* in fits and CPU.

**Tables.** 46's open plans and 01's at 600, 1,200 and 5,000 rows, all four Targets, and 600 empty tables, some with four rows a Unit. The seven real tables once, at the end.

## Done when

- The marks were committed before the main run, on seeds no run has used.
- Each judge has its figures: signal recovered, tables at the bar, false finds and cost, small tables apart.
- The user has chosen, and the choice is written as steps for 14 and 15 and as a sentence for the Report: how many rows of the rarer outcome a finding needs.

## Comments

- 2026-12-31, maintainer, **a first look,** by `judges.py`: a line in every Predictor against the same with the planted effect, the Target redrawn 60 times on the same rows. Percent of draws in which each judge is sure of the effect, then falsely sure of it where it isn't there (by 2 standard errors):

  | Rows | Target | Tables | One Validation part | Five folds | Five folds, 3 times |
  |---|---|---|---|---|---|
  | 1,200 | a number | 50 | 73.2, 1.5 | 94.9, 0.0 | 95.3, 0.0 |
  | 1,200 | a yes in 50% | 50 | 52.5, 1.6 | 90.8, 0.0 | 90.7, 0.0 |
  | 1,200 | a yes in 10% | 50 | 34.8, 1.5 | 73.3, 0.0 | 73.6, 0.0 |
  | 1,200 | a yes in 2% | 50 | 12.8, 2.1 | 29.4, 0.3 | 29.1, 0.2 |
  | 5,000 | a number | 25 | 94.8, 1.9 | 96.0, 0.0 | 96.0, 0.0 |
  | 5,000 | a yes in 50% | 25 | 90.6, 1.7 | 96.0, 0.0 | 96.0, 0.0 |
  | 5,000 | a yes in 10% | 25 | 75.3, 1.3 | 95.3, 0.0 | 95.5, 0.0 |
  | 5,000 | a yes in 2% | 25 | 43.3, 1.7 | 69.9, 0.0 | 70.6, 0.0 |

  Every judge reads the same rows. Folds gain most where rows are few or a yes is rare, and drawing them three times adds nothing. They are falsely sure less than 2 standard errors should allow, so their error is read too wide, or their bar could be lower. **What this can't say:** the effect is given and not searched for, so no fold had to choose it again. The full results are in `research/06-search/judges-out.json`.
- 2026-12-31, **the same table at more rows,** from the research session's draft; the maintainer computed the main figures again and they match.

  The user, 2026-12-31: "I think our machinery is good, but it fails by default on limited validation. Test this out by
  creating a larger version of the same datasets ie more rows to see if we can trace out performances over (y) over row
  counts (x) on datasets on fixed seeds at varying row lengths." Marks: `06-scripts/rows53-marks.md`, committed at
  `e46b33e3` before the run. Results: `06-search/rows/`, with two pictures. It is written up in this report as 14.4 when
  that section is in; until then the figures are here.

  - **The trace,** 53's search as taken, 100 tables a size (46's 25 planted plans, four Targets, the same table at every
    size): 36.1 recovered at 600 Training rows, 66.7 at 1,200, 81.1 at 2,500, 91.8 at 5,000, 95.8 at 10,000, of a possible
    90.0 to 99.6. A default is served on 25, 11, 3, 0 and 0 of the 100.
  - **Is it Validation?** From 1,200 Training rows and 360 of Validation: both to 10,000 and 3,000 bring +29.1 (+22.5 to
    +36.3); Validation alone +5.8 (+2.6 to +10.2), a fifth of that; Training alone +20.5 (+14.4 to +26.8). By the marks,
    under a quarter: limited Validation is not the cause. For a yes in 2% Validation alone brings +0.9 and Training alone
    +45.2.
  - **What it doesn't cover:** ticket 01's plans (begun, set aside for the power rule) and any real table.

  ---
- 2026-12-31, **folds at 5,000 rows are paused** at 58 of 108 tables, for 58's runs. On the 54 that count, folds with the step chosen again are 4.1 behind one Validation part (-12.4 to +2.2), and the median table is level. Three tables whose meter fails carry the loss. None is left out for that.
- 2027-01-01, **the verdict by the marks: one Validation part stays the judge.** Folds with the step chosen again met two marks of three. At 600 and 1,200 rows they recover 7.2 more (+4.6 to +10.0, 379 tables), with false finds held. At 5,000 rows they had to match, and that isn't shown: -1.2 (-5.9 to +2.6, 100 tables). Computed again by the maintainer.
  - Four tables carry that shortfall, those whose meter fails only on fresh rows, after every row a search can see. Without them it is +1.2 (-0.4 to +2.9). That was seen after the result, so it isn't a pass.
  - Folds take about four times the computing, leave only Confirmation unread by the search, and 58's final check would have to be written again for them.
  - **For the user:** one fresh test at 5,000 rows on new tables, with that plan scored apart by a mark written first, or the judge stays. The ticket is open for that answer alone.
- 2027-01-01, from the research session: **the fresh test was not run, and the judge stays.** Told that by the marks the judge stays one Validation part unless they wanted the test run, the user said: "You're done here and you showed what I wanted to show", and asked for the power rule and the split to be built as settings ([61](61-enough-rows-and-the-split-as-settings.md)). I read that as the answer this ticket was open for. Closing it, and freeing 14 and 15 of it, is the maintainer's.

- 2027-01-01, maintainer: closed, by the user's word above. 14 and 15 no longer wait for it.
