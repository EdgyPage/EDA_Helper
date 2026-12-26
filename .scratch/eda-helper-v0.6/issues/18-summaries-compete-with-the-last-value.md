# 18: Summaries compete with the last value

Type: task
Status: open
Blocked by: 15, 17

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). For a dataset with several rows a Unit: mean, lowest,
highest, count and time since the last.

**Measure before building.** 06 compared all or none: summaries gained 2.5 to 8.4 points where the Target followed
them and cost 3.3 where it followed the last value. On fresh synthetic Studies of those kinds, 20 or more of each,
compare the last value alone, summaries alone, and the two lists competing on Validation. Write the decision rule
here before the run.

- **If competing helps, or does no harm where the last value matters,** offer summaries as a second list beside it,
  chosen for each model Family by today's paired rule.
- **If not,** build nothing, record the numbers and tell the user.

## Files

16's module, `steps_explore_search_lists.py`, `steps_explore_search_families.py`, `report_explore_pruning.py`, tests,
the guide, `CHANGES.md`.

## Done when

- The measurement and its rule are here, with intervals.
- If built: tests that no summary reads past the cutoff, that a dataset with one row a key offers none, and the cost in
  fits and seconds.

## Comments

- 2026-12-25, maintainer. Measure on 43's generator once it is there: 06's bell-curve columns hid ratios and skewed shapes (D28).
- 2026-12-25, the measuring. Nothing in the Toolbox was changed. **In short: build it, with a list for each of the
  five summaries beside the last value. It gains 9.5 points where a summary matters and isn't shown to harm where none
  does. One list of all five passes less well, and always adding them does harm. The order's columns are
  [33's](33-what-a-units-history-adds.md) and wait for 0.7.**

  **The rule, written before the run.** A gain is in points: the drop in mean loss on fresh rows, in percent of the
  baseline's own loss. Intervals are 95% bootstrap over Studies.
  - A way of offering 18's summaries is worth building if its gain over the last value alone lies wholly above 0 over
    the Studies where a summary is planted (mean, highest or lowest, count, time since), and it does no harm: where
    nothing or only the last value is planted, its average isn't shown below 0 and its interval stays above -0.5.
    Of the ways that pass, take the one with the largest gain; if none is shown better, the cheapest.
  - The small list (mean, count, time since; named before the run) replaces all five if its gain isn't shown lower.
  - The order's columns are worth building if, over the Studies where an order is planted (change or slope, one category
    after another, largest step, run), they gain more than 18's own list by an interval wholly above 0, with no harm by
    the same test where none is planted.

  **What ran.** 300 synthetic Studies on 43's columns and noise: 1,200 Training, 400 Validation and 2,000 fresh rows,
  half number and half yes/no Targets. The Target's dataset has 3 numbers, a category and a yes/no column. The linked
  one has 3 numbers and a category, with 1 to 30 rows a Unit known before the cutoff (median 5) and 0 to 3 at or after
  it, read by `links.matches_of`. Setting every value at or after the cutoff to nonsense, in 3 Studies, changed no summary. The planted
  truth holds 20% of the Target's variance, and one of its own columns 10%. The whole models step ran, its search once
  for each way, with the lists put in memory. A Family takes a list only by today's paired rule. No Study failed, and
  the data wasn't changed after any result.

  **1. Gain of the best searched model over the last value alone, in points**

  | Planted | Studies | Always added | One list of five | A list for each | One list: mean, count, since |
  |---|---|---|---|---|---|
  | Any summary | 96 | +10.93 (+9.53 to +12.38) | +7.74 (+5.65 to +9.56) | +9.47 (+8.15 to +10.85) | +7.74 (+6.30 to +9.20) |
  | Mean | 24 | +8.30 (+6.25 to +10.63) | +5.45 (+3.70 to +7.33) | +6.40 (+4.64 to +8.28) | +5.33 (+3.12 to +7.45) |
  | Highest or lowest | 24 | +8.81 (+6.35 to +11.47) | +2.94 (-3.65 to +7.37) | +6.83 (+4.91 to +8.87) | +2.93 (+1.66 to +4.27) |
  | Count | 24 | +15.04 (+12.08 to +18.33) | +13.46 (+10.44 to +16.77) | +14.51 (+11.38 to +17.82) | +13.18 (+9.92 to +16.69) |
  | Time since the last | 24 | +11.59 (+9.26 to +14.07) | +9.11 (+6.82 to +11.44) | +10.11 (+7.74 to +12.38) | +9.52 (+7.10 to +11.89) |
  | **Harm:** the last value | 24 | -0.57 (-1.81 to +0.50) | 0.00 | -0.04 (-0.12 to 0.00) | 0.00 |
  | **Harm:** only an own column | 60 | -0.57 (-0.90 to -0.26) | -0.34 (-0.71 to -0.08) | -0.19 (-0.56 to +0.05) | -0.34 (-0.71 to -0.07) |
  | **Harm:** nothing at all | 24 | +0.76 (-0.08 to +2.40) | 0.00 | 0.00 | 0.00 |
  | **Harm:** all three | 108 | -0.27 (-0.72 to +0.24) | -0.19 (-0.40 to -0.04) | -0.11 (-0.31 to +0.02) | -0.19 (-0.39 to -0.04) |
  | Worse by over 0.5, of those 108 | | 37 | 6 | 5 | 6 |

  **2. What it costs a search** (means over the 300 Studies)

  | | Last value alone | Always added | One list of five | A list for each |
  |---|---|---|---|---|
  | Columns read from the two datasets | 9 | 20 | 20 | 20 |
  | Different fits | 30.7 | 31.9 | 32.4 | 37.9 |
  | Seconds of fitting, on a busy machine | 6.4 | 7.8 | 6.9 | 6.5 |

  **What follows from the rule.**
  - **A list for each summary passes**, the only way that does. Always adding them gains 1.47 points more (0.55 to
    2.45) where a summary is planted, but its harm interval goes past -0.5, and it is shown worse where only an own
    column matters. One list of five is shown worse than nothing added, by 0.19, and gains less than a list for each.
  - **Smallest set: mean, count and time since the last.** As one list it gains 1.73 points less than a list for each
    of the five (1.09 to 2.40), so the rule keeps all five. Given a list each, tried on the same Studies after the
    results were seen, the three gain 8.02 (6.56 to 9.55): 85% of the gain. What they lose is where the highest or
    lowest matters: +1.26 against +6.83.
  - The lists stay beside the last value, never in its place. No arm tried summaries without it.

  **Doubts.**
  - The harm is hardly ever a summary being taken: in the 108 harm Studies a Family took one in 1 Study for one list
    of five and in 3 for a list for each. The pick changed anyway because each option a stage tries takes two fits off
    the budget, so the halving tries other settings (`search.candidates_bought`). That is read from the code, not
    tested. It also explains why five more lists cost no more time.
  - A list for each lets a Family take one summary, or the last value with it, never two. No Study planted two
    summaries at once, so this flatters it against one list of five.
  - The averages weigh the four planted kinds alike. They don't say how often real data follows any of them.
  - One list of five has one Study at -60.6 (yes/no, highest), where boosting's log loss rose while its AUC went up.
    In AUC times 100 on yes/no Targets: one list +7.70, a list for each +8.56, always +8.66.
  - The interaction screen and the rote features read the summaries only where they are always added. The linked
    numbers don't go together, every Unit has a row before its cutoff, and one size and one strength were tried.
  - Cut for time: always adding the order's columns as well, and 24 Studies with nothing at all planted, not 60 (the
    60 are those where only an own column matters). The two runs took 2 hours 33 minutes.

- 2026-12-25, maintainer. **Build it: a list for each of the five summaries,** each the last values and that one summary, beside
  the last values alone, and each Family chooses by today's paired rule. It is the one way that passed the rule written
  before the run: +9.47 points (8.15 to 10.85) where a summary is planted, and -0.11 (-0.31 to 0.02) where none is. Build after 32
  merges, since both change `links.py`.
  - The lists are part of the search budget's plan (31), and the plan says how many fits they take.
  - A dataset with at most one row a key before each cutoff offers none. A fixed dataset has no "time since the last".
  - A Unit with no row before its cutoff has a count of 0 and the other four missing: test it, since no Study here had one.
  - The rows read are the last value's own: none at or after the cutoff.
  - The interaction screen and rote features don't read the summaries here either. The guide says so.
  - Replay scripts of such a model are 25's second half: say in the Comments what a recipe needs.

- 2026-12-26, maintainer. 32 is merged. **D33 changes the rows read:** a row dated the cutoff's own day, where one of the two has
  no hour, is read with a warning, so the summaries read it too. They take the last value's rows, by the one rule in `links.py`.
- 44, the run log, is being finished on its own branch and gives each choice of a Predictor list a row. Don't build that here:
  say in the Comments, under "For the merge with 44", which choices this ticket adds, and with what parameters.
- The time since the last row is in hours where both times have hours, and in whole days where either has only a date.
