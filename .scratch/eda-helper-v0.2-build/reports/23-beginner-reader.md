# Beginner reader for the quantile sample limit

I could tell that both quantile fits use at most 50,000 complete Training rows. Three places interrupted the reading, ranked by cost.

1. **A reread.** “A value outside its range produces a warning” in `gradient-boosting.md:41`. If I enter 30,000, I want to know whether the fit still uses 30,000. The quantile guide says a smaller sample works.
2. **A moment.** “The Run file?s” in `quantile-regression.md:22`. The literal question mark interrupts the sentence.
3. **A moment.** “`quantile_sample` is the smaller sample” in `suite_models.py:264`. On a small Study the two samples can be equal. “The sample the quantile fits share, capped at 50,000 rows” covers both cases.

I found no statistical overclaim in the changed guide text.

## Dashboard estimate follow-up

**A reread.** Requesting 25,000 rows lowers the quantile estimate. Raising the shared request
to 400,000 leaves it at the estimate for 50,000 rows. The quantile guide explains the cap.
A note beside the median and 90th-percentile estimates could save that lookup. The estimate
uses “about” for memory, which reads as an estimate rather than a measured peak.

## Runtime reporting follow-up

The reader followed the million-row Describe notebook, Report and Data packet. They read the
runtime guide and the linked association and bootstrap guide entries as a new Toolbox analyst.

- The default Explore sweep and the row-count baseline sounded like the same choice. The
  guide now says which Proposals the standard benchmark declines at all three row counts and
  shows how to compare Explore seconds at matching row counts on the same machine.
- The profile generator and its guide disagreed about whether work estimates used the actual
  resample count. New profiles now describe the same count that the Run summary uses.
- The Run summary implied that the biggest operation count at this size must cost most at
  larger sizes. It now points the reader to the terms in each step's formula for growth.

The reader also found existing Describe wording issues. The interval sample count could read
as the count used for both the point estimate and its interval. Two Confirmation claims said
columns were associated even though they displayed no measure. A near-perfect correlation and
its nonzero interval rounded to equal values. The reader needed the method guide to see that
different kinds of association magnitude lack a common scale. The release check tracks these
findings for review alongside the final Reports.
