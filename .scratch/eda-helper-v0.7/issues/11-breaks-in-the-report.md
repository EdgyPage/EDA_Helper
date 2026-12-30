# 11: Breaks in the Report

Type: task
Status: open
Blocked by: 09, 10, 30, 31, 37

Design decisions · [D43](../decisions.md#d43---q8), [D44](../decisions.md#d44---q9)

## What to build

**Revise the shape view.** Present the estimated takeoff and its range separately from fitted breaks and operational routing thresholds. Reuse the common evidence projection. Show slope direction, intervals, thin support, a varying number of contributors to averages, Confirmation status and binding caps. Include ambiguous fits and no takeoff. No causal language. Test agreement across the Report, register and log.

[D06](../decisions.md#d06---what-a-tipping-point-is-for-provisional). For each Predictor with a proven break, a chart of the relation and a sentence such as: "Late orders stay flat until about 92%
dock use, then climb." With it: the break's interval, how many rows lie past it, and what each stretch's slope is.

- It leads with the takeoff point ([D30](../decisions.md#d30---the-takeoff-point-is-what-a-person-is-told)), "starts to climb fast at about 92%", with its interval. Breaks are detail about the fit. Where
  there is none it says that the effect is steady, or levels off.
- The shape in plain words: steady, levels off, climbs faster and faster, changes at a point, or steps up at a point. Where the data
  doesn't settle it, which are still possible ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)).
- A pattern and never a cause, and the wording says so once.
- Where few rows lie past a break, or a load is averaged over a varying number of rows, it says what that puts in doubt.
- Whether independent evidence supports the shape, reported separately from the model’s Confirmation score. Show a reason when checking was impossible.
- Where the cap stopped the search, a sentence says so, with the setting that lifts it.
- The model's size as its Predictors and its breaks, beside the fewest breaks that score about as well.

## Files

`report_explore_features.py`, `report_explore_curves.py`, `charts_findings.py`, `wording.py`, tests, the guide, `CHANGES.md`.

## Done when

- Show an accepted shape with an unchecked component and one contradicted on independent evidence. Link to the exact claim and frozen set. The displayed flags cannot alter the fitted shape or published predictions.
- Tests: none, one and three breaks; a break with a wide interval; a break that didn't hold up.
- The beginner reader has read it.

## Comments
- 2026-12-30, by [D63](../decisions.md#d63---where-the-search-breaks), **what the Report has to say of what it can't find:** which combinations the search never looked at; with under 40 yeses, that it looked for lines alone; and the column that a forecast leans on most, with what it would catch without it, since a column that fails later can make a forecast worse than a guess and no earlier row warns of it.
