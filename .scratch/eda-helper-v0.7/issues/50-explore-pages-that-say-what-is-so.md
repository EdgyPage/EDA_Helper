# 50 · Explore's pages say only what is so

Type: task
Status: open
Blocked by: 39

From [the reading of 0.6's finished Reports](../../eda-helper-v0.6/reports/41-what-the-reading-found.md), "Explore's model pages" and "Explore's other pages". It changes how results are said and shown, and no fit, score or choice.

## What to build

**Check each against the code and a run first.** Four were checked by 0.6's maintainer and are marked ✓. One that isn't so is answered here and left.

1. ✓ **Calibration bands of tied chances.** `suite_models.calibration_curve_of` cuts rows into ten equal groups in sorted order, so rows with one chance fall in several bands by their order in the data. Rows with the same chance stay in one band. The baseline then has one. Its Replay copy too.
2. ✓ **A coefficient that couldn't be estimated** is printed as 0. Leave it empty, and say why in the same table.
3. ✓ **"Already combined"** compares columns and ignores the Target. Read the Target too.
4. **"Left out" of a column the chosen model reads.** Accepting a pruning Proposal only makes the pruned list. Say that.
5. **The worst Segment** on the Segments page and on Confirmation can be two different ones. Name which, and why, on both pages.
6. **"Few rows"** marks a Segment with a wide interval. Say what it measures.
7. **Interaction fits tried and dropped** are named, with why. The best list's caption says that fits with interactions aren't in it.
8. **Predicted against actual** shows the centres of cells: say so, with their width.
9. **Reliance "uncertain" on a coefficient of exactly 0,** and the baseline's skill against itself: rounding is 0.
10. "Above -0.001" for a small loss, "eligible" rows that the Split left out and not Prepare's check, a fill said of columns with nothing missing, condition 30 without its second test, the baseline as a picked model, and the slips of grammar and spacing.
11. **A number column beside its own log** in the partial correlations splits each link in two. Fit one of the pair, and say which.

"Improved" with no interval, for bins, is [26](26-alarms-with-nothing-behind-them.md)'s.

## Files

`suite_models.py` (its calibration and coefficients' tables alone), `steps_explore_model_details.py`, `report_explore*.py`, `collinearity.py`, `associations.py`, `wording.py`, `replay_functions.py`, tests, the guide, `CHANGES.md`. **Not** `search*.py` or `steps_explore_search*.py`: they are 40's.

## Done when

- Each numbered item is mended with a test, or answered here with what was found.
- No fit, score, rank or pick changes: `tools/byte_check.py` shows the differences, and each is one of these items.
- The beginner reader has read the changed sentences.

## Comments
