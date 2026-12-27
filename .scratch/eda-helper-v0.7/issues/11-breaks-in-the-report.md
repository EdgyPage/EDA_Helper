# 11: Breaks in the Report

Type: task
Status: open
Blocked by: 09, 10

## What to build

[D06](../decisions.md#d06---what-a-tipping-point-is-for-provisional). For each Predictor with a proven break, a chart of the relation and a sentence such as: "Late orders stay flat until about 92%
dock use, then climb." With it: the break's interval, how many rows lie past it, and what each stretch's slope is.

- It leads with the takeoff point ([D30](../decisions.md#d30---the-takeoff-point-is-what-a-person-is-told)), "starts to climb fast at about 92%", with its interval. Breaks are detail about the fit. Where
  there is none it says that the effect is steady, or levels off.
- The shape in plain words: steady, levels off, climbs faster and faster, changes at a point, or steps up at a point. Where the data
  doesn't settle it, which are still possible ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)).
- A pattern and never a cause, and the wording says so once.
- Where few rows lie past a break, or a load is averaged over a varying number of rows, it says what that puts in doubt.
- Whether it held up on Confirmation.
- Where the cap stopped the search, a sentence says so, with the setting that lifts it.
- The model's size as its Predictors and its breaks, beside the fewest breaks that score about as well.

## Files

`report_explore_features.py`, `report_explore_curves.py`, `charts_findings.py`, `wording.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: none, one and three breaks; a break with a wide interval; a break that didn't hold up.
- The beginner reader has read it.

## Comments
