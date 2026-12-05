# Beginner reader: ticket 06, one way in the statistics modules

Run on the newest Opus over a sample of the messages ticket 06 changed: the five kinds of change
the practice Reports show (a graph link's Validation strength, the robustness percent, the VIF
list, Segment names, a Periods p-value), and in place in `split.py`, `period_tests.py`,
`graph_data.py`, `units.py` and `intervals.py`. It read `text.number_text` and tried it on edge
values. Advisory only.

## Stops

**1. Two precisions in one sentence (graph link): a reread.**
"strength 0.729, 95% CI 0.722 to 0.735 ... the strength 0.7408". The same measure is given to
three decimals, then four; the reader wondered whether the Validation figure was measured more
exactly. "95% CI" and "95% interval" also name one thing two ways. Suggested: write the first
strength through `number_text` too, and use one name for the interval.

**2. Uneven digits in the VIF list: a moment.**
"distance_km 108.2, travel_minutes 57.42, fuel_cost 51.83". Clear once the four-figure rule was
spotted; a VIF over 50 needs no two decimals. No change needed (three figures would read more
evenly).

**3. Percent and fraction in one share-gap failure (`split.py`): stuck briefly.**
"12.5% of the Validation part against 10% of all rows, a share gap of 0.025". The shares are
percents, the gap and its limit fractions; the reader had to work out that 0.025 is 2.5 points.
Suggested: write the gap in percentage points, or say once that it is a fraction.

**4. 1e−09 in prose: a moment, stuck for some readers.**
"above the rule's limit of 1e−09". Most Green Belts know scientific notation only from a
calculator, and the true minus makes it look less like something they could type. Only the
tests set this limit, so users rarely see it. Suggested: "p < 0.001" for tiny p-values; keep
`e` notation elsewhere.

**5. A comma missing at the 1,000 boundary (from running the formatter): a trap, not yet a stop.**
999.96 writes "1000" with no comma, while 1000.2 writes "1,000": the `.4g` branch rounds up
past 1,000 without the comma. Suggested: round to four significant figures before choosing the
branch.

**6. Dropping the trailing zero ("17%", "p = 0.35"): no stop.** Nothing is lost; "17.0%"
claimed a precision the sensitivity figure doesn't have.

**7. Four figures as false precision: a moment.** "fuel_cost about 2.705" in a Segment name
reads like a measured fact rather than a centre; "118.8" as an edge is fine. Optional: three
figures for "about" values.

**8. `_duration_text` and the day-of-week refusal: no stop.** "2.5 hours", "45 minutes", "this
data has 6" read plainly.

## Sentences that claim more than their numbers show

None new here; the wording is unchanged. "at least 17% of what the model leaves unexplained" is
fair, but "at least" hangs on the model's assumptions, which the sentence doesn't name. "Links
kept were not tested against larger sets, so some may be weaker than shown" is honest.

## Costliest three

1. Stop 3, the share gap as a fraction beside percents.
2. Stop 1, two precisions for one strength in one sentence.
3. Stop 4, 1e−09 and tiny p-values in scientific notation.
