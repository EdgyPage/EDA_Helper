# 10: Breaks as features

Type: task
Status: open
Blocked by: 03, 07, 08, 32, 41, 51

Design decisions · [D41](../decisions.md#d41---q6), [D43](../decisions.md#d43---q8)

## What to build

**In the one search:** the break move. 03's gate is also the question every branch asks first: does the model miss anything? 40 gives it its place, and this ticket the rule.

**Keep one search for lines, curves and breaks.** Own the residual gate, unbroken rival, joint placement, bend or jump, takeoff and evidence per retained ratio or number. Try the two-pass correction for rare yes. Compare three policies for a row outside Training's range before choosing: hold the curved scale at that range (03, which mended an explosion), clip the forecast at Training's extremes (in Codex's 32 it lost 12 points where the growth was real, at 320 rows), and predict with a warning alone. Keep the gate and the criterion together. Honor most_breaks of unrestricted, 50, 2 and 0, always enforcing minimum stretch support. Count breaks in size and explain a binding cap. Replay none, one and multiple breaks with original endpoint rules.

03's procedure in explore's search ([D04](../decisions.md#d04---any-number-of-breaks), [D17](../decisions.md#d17---candidate-split-points-come-from-the-residuals)).

- For each number Predictor and each kept ratio, any number of breaks, zero included. A bend adds a hinge and a jump adds a flag.
- **The limit** ([D28](../decisions.md#d28---a-limit-on-breaks-and-breaks-count-towards-a-models-size)): `most_breaks` is `"unrestricted"`, the default, or a whole number from 0. At every setting the search
  also stops where another break isn't proven or a stretch has too few rows. One function reads the setting, so tests can set it.
- **The takeoff point** ([D30](../decisions.md#d30---the-takeoff-point-is-what-a-person-is-told)) is read from the chosen fit, curve or breaks, and offered as a split point and a flag (08).
- A cap that stopped a break that would have been proven is in the Run log.
- **Size:** a model's breaks count with its Predictors in the size groups, and the fewest breaks that score about as well are found.
- Built before 09 ([D29](../decisions.md#d29---breaks-first-then-transforms-between-them-and-no-naive-grid)). A Predictor whose line misses nothing gets no search. Until 09 adds its curves, one power over the whole
  range is the rival, so that a smooth curve isn't read as breaks.
- The Run log's row holds the shape's name, each break's kind, place and interval, the takeoff point, and the test that kept it ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)).

- **Two mends, found by [03](03-counting-and-placing-breaks.md) after its results,** so each is measured here on fresh seeds before it stays: the better of the two passes is kept for a
  yes/no Target, whose jump could be found and then lost where every row past it is a yes; and a curved scale is held at Training's
  range, since predictions just outside it could explode.
- The gate, the curves and the breaks are one search (03's steps 1 to 5), so this ticket builds the whole of it. 09 adds the names and chains.
- Log a hint where the gate passes and no shape beats the line, and say nothing of it in the Report.

- 28 found that the sign-only gate finds too much for ratios where a yes is rare. The maintainer checked it here, on 1,200 rows with nothing planted: 3 of
  150 with a yes in 10% and 1 of 75 in 5%. The criterion beside the gate holds it. Keep both.

## Files

A new module for shapes, `tools/toolbox_registry.py`, `steps_explore_features.py`, the search's modules, `steps_explore_model_sizes.py`, `run_file.py`, `dashboard.py`,
`run_log/actions.py`, `replay_functions.py`, `replay_recipe.py`, tests, the
guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Keep equality on the lower side of every searched split. Flag an out-of-range row and apply the saved, tested range policy. Distinguish the estimated takeoff, the fitted hinge and any routing cut on the same input.
- On 01's break tables, number and yes/no Targets, it at least matches the naive grid with fewer fits and slower growth in cost ([D35](../decisions.md#d35---search-cost-is-judged-by-how-it-scales)) ([D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number)).
- Tests: unrestricted, 50, 2 and 0; a small table that can't reach its cap; a cap that bites is logged; a Predictor with many
  breaks moves its model to a larger size group.
- Lines with skewed or spreading errors raise no more alarms than plain ones.
- Scripts match with none, one and three breaks. The scaling tests for the step pass.

## Comments
- 2026-12-30, by [D62](../decisions.md#d62---how-a-branch-finds-its-own-columns): **a branch finds its own columns by [51](51-columns-that-repeat-each-other.md#answer)'s seven steps,** after 03's search for shapes. 03's rule for keeping a line isn't built by itself: on real, wide data it kept nothing. Take both mends that 51 made in 03's and 04's code (`shapes.py` and `segments.py` in its scripts, on
  `research/v07-51-close-columns`): without them 8 of 170 folds of real data crashed. Each gets a test with the data that broke it.
- 2026-12-30, by [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row): breaks are looked for, placed and tested on every Training row. 03's 24 places are spread over all of them.
- 2026-12-30, by [D71](../decisions.md#d71---steps-that-come-to-the-same-are-never-made-twice): keep a break as a floor, with its place in the column's own units, so that a break of a log and a log of a break meet ([research 06](../research/06-dynamic-programming-search.md#3-steps-that-commute-on-combined-transforms), rule 7).
