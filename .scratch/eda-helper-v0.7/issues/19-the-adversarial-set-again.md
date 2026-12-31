# 19: The adversarial set, on the finished build

Type: research
Status: open
Blocked by: 07, 10, 14, 15, 17, 18, 26, 32, 37, 42, 45, 46

Design decisions · [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5), [D41](../decisions.md#d41---q6), [D42](../decisions.md#d42---q7), [D43](../decisions.md#d43---q8), [D44](../decisions.md#d44---q9)

## Question

**In the one search:** the finished search against its rivals, and against 41's figures for the same procedure outside the Toolbox.

**Extend integrated acceptance.** Use the plan’s side_by_side harness and fresh assignment seeds. Compare 0.6, guided, every sweep and strong plain controls on the same final model families and splits. Include a ratio with a bend inside a store group, reversed slopes, rare outcomes, a changing proxy and genuine nulls. Evaluate frozen winners on ten new draws. For D34 require the paired 95% lower bound above −0.5 points for matching and above zero for exceeding. Also require less search under D35. Measure fits, operations, CPU and memory growth, caps and skipped work. Score the names and unavailable answers from 01. Report the frequency of any finding on null tables separately from FDR.

Does the build at least match the naive grid search, and preferably exceed it, with less search ([D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number)), on tables no ticket has seen?

- 01's generator with fresh seeds, set beside 01's baseline and by the same rules.
- [46](46-harder-tables-to-break-the-search.md)'s harder tables, the open and the sealed ones apart. The sealed are run here for the first time.
- The parts together: a ratio with a break inside one kind of store.
- Preserve three benchmark searches alongside the equally informed controls on the same tables: 0.7's, the same with every sweep run, and 0.6's. Each against the ceiling, the true function.
- Shapes, breaks, takeoff points and Segments, as rates beside the grid's. At most 5% of tables with nothing planted find something.
- Each setting of `most_breaks`: unrestricted, 50 and 3.
- The gain of the best model on fresh rows over 0.6's, and the harm where nothing is planted.
- How the search's fits, CPU time and memory grow with rows, Predictors and Segments, beside the naive grid's and 0.6's ([D35](../decisions.md#d35---search-cost-is-judged-by-how-it-scales)).

## Done when

- Check the nine decision examples end to end. Reconcile the Report, both scripts and the log on paired rows, for each of the three searches (D52), leaving out what moved to 0.8 (costs that choose the set, the shared copy). Stress a 2% event, a selected noise term in a useful set and mixed nulls. Preserve the original winner after verification. Report known-mean recovery separately from observed error. No real-data recovery claim without truth.
- Every item that 01 marked "no way to say it today" is said, and is scored from the Run log ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)). How often "can't tell" is the
  answer is here too, so that it can't hide a miss.
- The figures are here. Any mark missed goes to the user with what was tried, and isn't reworded into a pass.

## Comments

- 2026-12-30, by [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data): run the finished search on Codex's own tables, on its seeds and on fresh ones, beside its loop, its guarded loop and its guided search. At least match the better of them on each group. Then the same with the breaks planted at other places, since its five fixed places are where its tables plant them
  ([what is hard-coded](../reports/codex-hard-coded-things.md)). Move our own fixed numbers the same way.
- 2026-12-30, by [D64](../decisions.md#d64---every-failure-is-logged-against-the-answer-key): the finished search's failures go in [the failure log](../failures/README.md), with where each happened read from the Run log (30), and are set beside 46's and 53's.
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s): the confirming run in [research/06-search](../research/06-search/) is the form of this ticket's run: `confirm-marks.md` first, then `hard46.py`, `empty.py` and `confirm_read.py`.
