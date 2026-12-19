# Beginner reader, round 1: epsilon squared and Cramér's V, corrected and centred

Read before the review answers. It covers the uncommitted diff against dev `31e7018`, with no
Workflow run. The reader checked the worked numbers by hand and they hold: Kruskal-Wallis
0.027, epsilon 0.71, Mood's 0.35 and 0.28.

## Stops

1. `effect_sizes.py`, `centred_root_interval_of`: "as Cramer's V is of a corrected phi squared
   over its most". It reads "over its most" as nothing, and guessed "maximum". Stuck.
2. "as eta's interval is the root of omega squared's" (`effect_sizes.py`,
   `bootstrap-interval.md`, CHANGES). The reader had to search `associations.py` to learn
   that eta is the square root of omega squared. Reread.
3. The Report text "percentile bootstrap of the table centred on the estimate" reads as if
   the table is centred. It leaves out "in V squared", so it reads the same as epsilon's
   plain shift, though the method differs. Mood's text has the same gap. Reread.
4. "centred on the estimate, in V squared". The reader expected the estimate at the interval's
   midpoint, but V 0.055 has 0 to 0.136, and epsilon 0 has 0 to 0.045. Only
   `intervals.centred_interval_of` told it that "centred" means shifted by the resamples'
   mean less the estimate, clipped, then rooted. Stuck.
5. "bias-corrected" in each name. It first read it as describing the interval, after the
   bias-corrected and accelerated (BCa) interval in `bootstrap-interval.md`. One idea has
   three names: "corrected for chance", "Bergsma's correction" and "bias-corrected". Reread.
6. `epsilon-squared.md`: "The Toolbox keeps the name epsilon squared, marked bias-corrected,
   as it keeps eta's." The source calls the formula eta squared H, and "keeps eta's" is
   elliptical. Reread.
7. `bias_corrected_v_of`: "over the smaller of the corrected rows and columns less 1". It
   never says the root is taken, and it's unclear what "less 1" attaches to. The same in
   `cramers-v-moods-median.md`; the worked example settled it. Reread.
8. CHANGES: "each one's interval". Each measure or each group? Moment.
9. The examples in CHANGES and `bootstrap-interval.md` look like near-twins, and the reader
   reread to tell whether they were one example. CHANGES gives no second column or row
   count. Reread.
10. "Cramer's V (Mood's median), bias-corrected" against "Cramér's V, bias-corrected": the two
    differ by the accent. Moment.

## Sentences that claim more than their numbers show

- CHANGES: "each one's interval left out 0 every time". It gives no count of runs.
- `bootstrap-interval.md`: "every resampled V sat above it, from 0.190 to 0.256". That range
  is the percentile interval, not the lowest and highest resample.
- `cramers-v.md`: "had every resampled V above its estimate". It gives no numbers.
- CHANGES: "On a small, well-filled table, the interval reaches lower than before". It gives
  no numbers.
- "Chance's share adds in V squared, not in V". It is stated with nothing shown.
- `epsilon-squared.md`: "9% of the spread in the ranks ... goes with the site (epsilon squared,
  bias-corrected, 0.09". Corrected, 0.09 is the share beyond chance.

## On the two phrases

- "bias-corrected": partly clear. "Bias" collides with BCa and with the bootstrap's own bias.
  "corrected for chance" would read without a stop.
- "centred on the estimate, in V squared": not clear. "Centred" promises a symmetry the
  intervals don't show, and the Report text drops "in V squared".

## Three costliest stops

1. "centred on the estimate, in V squared" (stop 4).
2. "corrected phi squared over its most" (stop 1).
3. "bias-corrected" against BCa and the bootstrap's bias (stop 5), with stop 3 close behind.
