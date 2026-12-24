# EDA Helper 0.5 handoff · 21 December 2026

**35 of 48 tickets are resolved on `dev`. The other 13 are open. No ticket
is in progress.** The last feature merge was [35](issues/35-kernel-columns-capped-by-the-fold-rows.md)
at `88104c7`. The user asked to stop after the tickets already started,
push `dev` and hand off the rest. No export or push of `main` was requested.

Read the [map and its Notes](map.md), [decision log](decisions.md), [working rules](../../docs/agents/working-rules.md)
and the next ticket's Comments before editing. Start by checking the latest
dev and nightly jobs. This is a development build of 0.5.0. D30 and
[63](issues/63-segment-tables-for-the-top-five.md) already set the version.
The December 19 presentation prototype remains a 0.4.0 example. The user
chose to present that copy and canceled the new presentation builds.
At the user's request the local demo now has an offline `index.html`
beside `practice/`. The separate local archive
`Prototype/eda-helper-demo-2026-12-19-with-index.zip` includes that
index and revised opening instructions. All 71 linked HTML pages and
the data files are unchanged. Keep these presentation files local.

## Sharing dev with 0.6, 24 December 2026

The user, 2026-12-24: 0.6 holds off until 0.5 is done. The 0.6 session merges nothing to dev until
0.5 is exported to `main` and the maintainer of 0.5 says so. It may build on `build/v0.6`. Message it before the Runtime profile starts and
when it ends: it runs no builds or tests in between.

## After the hand-back, 22 December 2026

Claude Code took the build back and read every commit from `91da10e` to `019785c`. The work was
sound. Three branches then tidied it, each reviewed and byte-checked with no difference:
the Report's shared helpers in their common modules, the model search and importance code, and
the effects Unit table. `CHANGES.md` lists the three faults they fixed that a user could meet.

The [dev push at `019785c`](https://github.com/EdgyPage/EDA_Helper/actions/runs/50891999970) and
the nightly after it failed. The causes are fixed on dev and wait for a push to be confirmed:

- the run page said "runner", GitHub's own account name, so the privacy test refused it;
- five tests made pandas calls that pandas 3 warns about, or joined a missing value as text;
- two Describe tests, run only by the nightly, published results without a Run summary;
- the tutorial said `late` has no Leads. Since 63 it has two small ones.

The user settled the two questions this raised on 2026-12-23: effects keeps its event counts and
74 connects them (D37), and 75 has long histories score fewer models on Confirmation (D38).

## Start here

[36, the kernel SVM memory bound](issues/36-the-kernel-svm-within-the-memory-bound.md)
is ready. Ticket 35 caps columns for class Targets but a large numeric
fit can still exceed available memory. The largest old draw in 17 peaked
at 5.4 GB. Bound the search draw for every Target type. Preserve explicit
pins and plain fits. Check the largest Training sample a candidate can read
in a later round, including any rows added for class balance. A cheap first
round alone cannot establish that the full fit is safe.

- Read `steps_explore_models._halve` and `_kernel_rounds` alongside
  `halving.round_samples` and `_SettingsDraw`. Use `costs.model_cost_of`
  for the memory estimate. Keep the allowance and order of other models
  intact. A planned memory restriction and a refused fit have different
  meanings in the Report.
- Use counts for the large boundaries. Measure actual fits on small
  synthetic data and project growth as [the performance notes](../../tests/toolbox/performance.md)
  describe. The user's ceiling for the number of rows without further
  permission is the example Study.
- Start a fresh Run when comparing earlier 0.5.0 development revisions.
  The fingerprint of a completed Models step can match across those
  revisions. Reuse of that whole step bypasses the individual fit, pin
  and runner-up checks added in 35.

## The 13 open tickets

This is a suggested order. The table gives dependencies and the easiest
place to make a mistake. Keep tickets that edit the same file sequential.

| Ticket | What to preserve or check |
|---|---|
| [36 · Kernel memory](issues/36-the-kernel-svm-within-the-memory-bound.md) | Ready after 35. See above. |
| [64 · Fit budget](issues/64-the-budget-counts-free-rounds-as-free.md) | Coordinate `halving.py` with 36. Repeated scores are free only when both Training and Validation samples match. Keep the Run plan and actual costs together. |
| [65 · Convergence](issues/65-convergence-is-the-stop.md) | 28 and 35 are done. Separate final solver stops from tuning folds. A fold's iteration count alone does not prove convergence. |
| [66 · Reader findings](issues/66-the-beginner-readers-stops.md) | Collect each changed sentence before and after for the user's review. Coordinate guide and Report edits with 65 and 64. Include the open Proposal check from 12. |
| [60 · Paired choice](issues/60-stage-choices-by-the-paired-interval.md) | Ready under D28. Compare full loss less alternative loss on the same Validation Units. Zero at the lower endpoint keeps full. Distinguish missing evidence. |
| [51 · Target gate](issues/51-the-target-gate.md) | 27 and 50 are done. Use the gate statistic in 27, including summed class Brier scores. The yes/no Leaderboard uses AUC. Report the two checks and their limitations under D34. |
| [52 · Predictor screens](issues/52-screens-as-predictors-stage-options.md) | After 60. Keep every list and name in the record. Fit identical lists once. |
| [30 · kNN reduction](issues/30-knn-reduced-or-refused-by-its-geometry.md) | After 60. Offer a reduced space. Leave the refusal to 54. |
| [54 · kNN refusal](issues/54-knn-refused-by-the-shuffle-test.md) | After 30. Use the shuffle test from 50. |
| [53 · Rounds and evidence](issues/53-the-rounds-and-the-record.md) | After 51 and 52. Share one Run file setting with 51. Default to one cycle and give every Predictor a row under D36. |
| [55 · Score by size](issues/55-models-read-by-their-predictor-count.md) | After 53. Show the best score with strictly fewer Predictors, even in the same size group. The shortest competitive list is for display. |
| [56 · Family lists](issues/56-each-model-keeps-its-own-list.md) | After 53 and 60. Use the actual Family in the model definitions. OLS and elastic net share the linear Family. |
| [62 · Selective importance](issues/62-importance-where-it-is-read.md) | After 53. Measure each required fit once across views. Explain deliberate omissions and avoid recomputing them on the card. |

## Decisions that still guide implementation

- [29](issues/29-predictor-relevance-design.md) and D31 to D36 supersede
  the open design questions from the last pause. The user chose one list
  per Family even where members disagree. Compare the best eligible fit on
  each list with the best full-list fit. Keep full on a tie. Honour pins.
  The seven improvements in 160 samples in 27 used separate lists per
  named model, so they do not establish the benefit of sharing by Family.
- The user delegated the default and gate explanation. Keep one cycle
  by default. Show the baseline, both models' scores, measure, seed,
  shuffle count, p-value and how to disable the gate. Weak signal can
  escape detection. Keep Confirmation out of the choice.
- For each Target, Model selection links one table to three kinds of
  evidence. Separate association, added value beyond other Predictors
  and importance to a fitted model. Say where a comparison did not
  isolate a Predictor's contribution.
- [67](research/67-leakage.md) is research only. The audit could not
  distinguish identical values recorded at different times. The user
  reserved implementation for a later decision. Keep the research branch
  `research/67-leakage` at `8792635` separate.
- [50's source review](issues/66-the-beginner-readers-stops.md#comments)
  covers exchangeability, the plus-one calculation and the
  Benjamini–Hochberg procedure. The guide now explains why a single
  discovery needs the first threshold but two discoveries can pass
  together. Keep this correction in the user's wording review in 66.

## What changed since the previous handoff

- **28** merged in `eed7dd0`. A plain or searched fit predicting missing chances leaves a
  readable refusal and other models finish. An explicitly refused candidate loses its
  earlier score. [All 1,964 files matched](../byte-check/91da10e-38d109c.md).
- **21** merged in `a4544e1`. No Effects step exceeds 235.9 bytes per additional Unit.
  [All 1,964 files matched](../byte-check/91da10e-15fbfc9.md). The shared walk comparison
  checks each Report's own timing record, preserving the measured step times on a rebuild.
- **63** merged in `4bc0716`. Each Validation Leaderboard supplies up to five models
  for Segment tables. [All 111 differences](../byte-check/eed7dd0-26a45ca.md) are
  explained in [the ticket](issues/63-segment-tables-for-the-top-five.md). The example
  kept all five Leaderboards and all 21 retained tables byte for byte. The push
  review corrected the four guide entries listed in 66.
- **26** merged in `058058f`. Reuse a prediction across shuffles only for fits tested
  to keep the same bytes. Brute-force kNN with ties changed a point estimate. At eight
  classes and above, boosting and naive Bayes can change their probabilities with the
  batch. All three keep the old batches in these cases. [All 1,930 files matched](../byte-check/4bc0716-ba1004a.md).
- **61** merged in `4b58c40`. Importance uses 500 Unit resamples at each confidence
  level. The [45 changed files](../byte-check/058058f-695240d.md) hold the saved
  counts and captions. All 480 rows matched on the 20-draw walk. The normal
  count was verified separately. The guide now describes the 500-draw exception.
- **24** merged in `59a903d`. Segments and Confirmation reuse each fit verified
  against its design and file hash. The [four changed files](../byte-check/4b58c40-bd542e2.md)
  record only Progress labels and counts. Each step read 22 fits. Predictions
  and scores matched. The Report and Segments now share one ranked-row filter.
- **12** merged in `78fec94`. Seven smaller modules now handle the Report's
  evidence, figures, statements and Describe sections. The first check found
  a space in the padding of Forecast's file size. The
  [repeat](../byte-check/59a903d-a7a20ac.md) matched all 1,930 files.
  Ticket 66 calls for the Run and Report to share one function that
  decides whether a Proposal is open.
- **[68](issues/68-overview-size-padding.md)** merged in `697ff1b`. The
  byte check now counts the displayed file size and its padding together.
  Any difference in their combined width still fails the check. The
  publisher itself is unchanged.
- **35** merged in `88104c7`. `c0d81c8` shares defaults and whole-Unit
  samples between planning and fitting. `013425a` applies the class
  kernel limit and records the actual sample size, columns and fold
  iterations. The [standard comparison](../byte-check/59a903d-013425a.md)
  changed eight Dashboard warnings among 1,930 files. Its small suite
  omits the kernel SVM. The [extra Explore walk](../byte-check/59a903d-013425a-kernel.md)
  includes it. All five Leaderboards kept their order. The revised
  chances changed the cost decision for late orders and four Segment
  winners for priority.

### The fit-count tradeoff in 35

The [50 paired searches](issues/35-kernel-columns-capped-by-the-fold-rows.md#the-narrowed-draw-against-17)
on `research/35-draw` at `2f620fc` met the accuracy criterion in every
trial. No calibration fold reached its limit, down from 588. The broader
draw spent the same budget on 2,373 smaller candidate fits instead of
1,250. Solver iterations fell from 1,689,983 to 942,230. D23's goal of
fewer fits was **not met**. Ticket 35 permits different candidate counts.
The maintainer kept the budgeted draw. The user has not separately
endorsed that tradeoff. Keep the distinction visible in 64. The earlier
timings in 17 describe clamping a fixed draw. They cannot establish how
long the revised search takes. Do not merge the research branch.

## What the push review covered

The [drift ledger](../drift.md) records D56 through D76. The
[reader and review notes](reports/pre-push-beginner-reader.md) include
the issues found in the corrections and how each was handled. The guide,
Report, Run plan and Copilot examples now distinguish a refused plain fit
from a candidate dropped during search. They explain the models with
Segment tables, missing intervals, the shuffle test bound and what the
timing estimates count. The Run plan and Report use
`run_summary.estimate_has_range` to decide when to explain the spread.

The corrections and rate refresh landed together in `e253ced`. The
[seven-Workflow comparison](../byte-check/88104c7-e253ced.md) found
28 expected differences in 1,930 files after removing per-run noise.
The linked record lists each path and its first difference.

- Eight Evidence libraries explain piece totals and include the revised guide.
- Effects, Explore and Periods each have five Run plan changes. Their
  Dashboard, Run file and first Topic carry the revised estimate text.
  The two copies of each estimate table use the new reference rates.
- Explore's two copies of `model-checks-order_value.csv` and its Model
  checks page qualify the availability of elastic-net intervals.
- Two Segment pages in Explore and Periods link to the renamed Leads entry.

No leaderboard, prediction or Confirmation score file changed. Both
end-to-end walks passed all 26 checks. The standard suite passed 10,276
tests with seven skips. The version remains 0.5.0 under D30.

For 66, include these corrections in the user's before-and-after wording
review. Compare the push corrections with `88104c7` and use the Markdown
sources for the guide. Check the remaining stops against the current files. The requested
first-run breakdown for Explore and the Experiment index order still belong
to 66. Tiny p-values still share one display below 0.001. The unrounded
value decides even when the displayed value alone cannot show the decision.

## Runtime measurements

The table gives Explore seconds, including Reports, on the same synthetic
Studies at scale 0.05. Each run named every model and used one Target of
each type. The middle column of times is the baseline size.

| Revision and date | 2,504 orders | 5,010 orders | 9,941 orders |
|---|---:|---:|---:|
| [Baseline · a559956 · 19 Dec](../../runtime-history/2026-12-19-a559956.md) | 2,420 | 3,668 | 5,865 |
| [26 · 058058f · 21 Dec](../../runtime-history/2026-12-21-058058f.md) | 849 | 1,526 | 2,756 |
| [61 · 4b58c40 · 21 Dec](../../runtime-history/2026-12-21-4b58c40.md) | 728 | 1,270 | 1,721 |
| [24 · 59a903d · 21 Dec](../../runtime-history/2026-12-21-59a903d.md) | 932 | 768 | 1,436 |
| [35 · 88104c7 · 21 Dec](../../runtime-history/2026-12-21-88104c7.md) | 561 | 702 | 1,182 |

Several tickets separate the first two rows. Light review work and focused
checks overlapped part of the 61 measurement. The demo index and its links
were checked during the last sample for 24. These are observed totals.
They cannot isolate the time saved on importance or the kernel SVM search.
All four new profiles passed all 17 checks. The shipped rates now come
from `88104c7`. The sweep took 48 minutes 36 seconds at that revision.

Use [the serial procedure](../../docs/runtime-growth.md) on an otherwise
idle machine. Do not use `research/profile-04-under-load` as a baseline.
Refresh `eda_helper/rates.json` with the profile command's `--rates` option
whenever the latest profile changes, including at the end of the version.
The check in `test_runtime_growth.py` reads the last JSON filename in sort
order. For measurements on the same day, verify which revision that selects.

## Working and release checks

- Use a separate worktree based on current `dev`. Leave the user's
  ignored `Prototype/feedback` folder alone. Its presence causes a
  local failure in `tests/repo/test_review_output.py` in the shared
  checkout. An isolated worktree avoids it.
- Use the repo's virtual environment. On Windows the standard suite's
  temporary Git remote test needs Git's shell to start. In this session
  running the suite outside the sandbox fixed that permission failure.
- Follow [the phased build](../../.claude/workflows/phased-build.js)
  and [AGENTS.md](../../AGENTS.md). Read each ticket's Comments before
  its tests. Keep test expectations, address both reviews, link the
  beginner reader and account for every changed output. Rebuild the
  Statistics guide after editing its sources, including `suite_models.py`.
- At release, collect the one-function rows from resolved tickets into
  [the standards table](../../docs/agents/standards.md). Keep research,
  profiles and internal records off `main`. Any later push or export
  needs its own authorization.

## Credits

The project owner set the priorities, reviewed the design and chose the
version, the shared Family lists and the Predictor evidence table. Codex
implemented and integrated the changes with separate test, code review,
beginner reader and drift review roles. The ticket records credit the work
and link its evidence. [Claude usage](../../usage/report.html) accounts
for Claude Code sessions only. The [CI history](../../ci-history/report.html)
tracks the builds. The demonstration uses EDA Helper's synthetic Study.
