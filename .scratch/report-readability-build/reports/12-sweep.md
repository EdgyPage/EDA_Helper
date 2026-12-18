# 12: the build's sweep against the prototypes

The build's Reports were read by 81 readers in three rounds of 27, one per persona, Report
and view (Haiku, `report-reader`), on the Study `tools/review_output.py study` made at dev
`13a8dd0`, the build's last commit: describe `report-7hqgfsts`, effects
`report-ayopnx3_`, explore `report-ts_atnn7`. Scorecards: [round 5](sweep-5.md),
[round 6](sweep-6.md), [round 7](sweep-7.md). Each is compared with
[round 4](../../report-readability/reports/4.md), the prototype round, where each view is
read in the design D40 chose for it: Brief in `a`, Decide and Evidence in `c`.

A round's tasks and keys are written to its `round.json` when it is briefed, and scored from
there. Round 5 ran on the task files as they stood. Seven tasks had a premise or a link the
build had made untrue (listed under "Task changes" below). Those were fixed, and rounds 6 and 7
ran on the fixed tasks. So rounds 6 and 7 are the comparison; round 5 shows what the stale tasks
cost. Two more requests were reworded after round 7, the collinearity task and the rows left
out; neither key changed, so neither round's score moves.

## Right answers, out of 95 in each view

| View | Round 4's chosen design | Round 5 | Round 6 | Round 7 | Rounds 6 and 7, mean |
| --- | --- | --- | --- | --- | --- |
| Brief (`a`) | 86 | 78 | 84 | 83 | 83.5 |
| Decide (`c`) | 88 | 79 | 80 | 89 | 84.5 |
| Evidence (`c`) | 89 | 80 | 92 | 88 | 90.0 |

By Report (rounds 6 and 7, mean, against round 4):

| View | describe (32) | effects (32) | explore (31) |
| --- | --- | --- | --- |
| Brief | 28.0 against 27 | 31.5 against 30 | 24.0 against 29 |
| Decide | 24.0 against 28 | 32.0 against 32 | 28.5 against 28 |
| Evidence | 29.5 against 27 | 31.5 against 31 | 29.0 against 31 |

By persona, the ops manager is the one who loses ground: Brief 22.5 against 24 (of 30),
Decide 22.5 against 24, Evidence 26 against 27. The analyst and the logistics director hold
within a point or two in every view.

One reader per cell is noisy. Decide moved from 80 to 89 between rounds 6 and 7 on the same
tasks and pages. A gap smaller than that swing is not a finding on its own.

## What scores below its prototype (findings for the user, not reasons to reopen D40)

1. **Brief on explore: 24 against 29.** The losses are the ops manager's: the late site, the
   harbour rows, the interaction lead's site, harbour's typical miss. Each reader ran out of
   time on `segments_and_leads` (about 35,000 words, 56 ranked late Segments, 82 folded
   Segments) before reaching the Leads. The prototype's Headline named the finding in words
   ("late model predicts late least well at central, a gap within chance"). The generated one
   says "site = central looks the worst of 56 ranked Segments", without the measure. Readers
   in every view asked which measure "worst" is.
2. **Decide on describe: 24 against 28 (21 and 27 in the two rounds).** The ops manager's
   floor questions fail: late count, busiest site and channel, the worst late week. Describe's
   overview leads with correlations only, so a floor reader has no figure to start from. The
   prototypes' overviews had hand-written floor lines (D34). This is the seam D45 left for
   later editing ("what leads a Report"), not a fault in the build.

Evidence holds its prototype (90 against 89).

## Faults readers found on the build's pages

These were repeated across readers and views. Each is a Report change outside 12's files.

- **The Effects Headline "lower by 0.9279 (95% interval 0.2546 to 1.6013)" prints its
  interval unsigned** beside the signed Effect line (−1.601 to −0.2546). Ops and analyst
  readers in all three views stopped on it. This confirms 16's third-pass stop 5.
- **The unusual-row count is never stated.** Population structure says "the highest-scoring 1%
  of the eligible Training rows, rounded up. It scored 19,665 rows and left out 1,122". Five
  of six readers added the two (20,787) and answered 208. The packet's `unusual-rows.csv`
  holds 197, which is 1% of the rows scored.
- **Explore's overview has 221 words before its first Headline** (criterion 6, in Brief and
  Decide). It also holds the claim counts and the rule that ranks only six models, in a folded
  "About this run" block with no id. Readers who needed either could not cite where it was.
- **Explore's "first on Confirmation" holds only among the six named models.** Pruned and
  searched 1 have lower medians in the table. Every director reader caught it.
- **The order_value collinearity caption names "over 5", a level no row reaches,** so the flag
  column only shows "10 or more". The Toolbox flags both levels, but four of six analyst
  readers took the missing level for a caption that disagrees with its column.
- **Describe's `process_performance` (about 39,000 words) has one heading for every chart.**
  Readers could not find the late weekly chart. Its centre line (0.1743, the mean of weekly
  shares) sits beside the row-weighted share (0.1942) with no line saying which is the share
  of late orders.
- **Some figures are only in a folded table or the Data packet:** the 625 rows left out, the
  set-aside E-value (1.384) and robustness value (15.6%), the GGM's chosen penalty, the
  winner's resample share, harbour's median miss and the late share on the rows set aside.
- **Smaller, from one or two readers each:** the Confirmation difference "−7 (−13 to −1)" is
  rounded to whole units; Graph checks' "Strength" names no measure; "winner's curse" is not
  glossed; per-site effects sit under "Within each named Segment" with no id.
- **Criterion 3** names seven pages that draw no figure and are not marked as having nothing
  to draw: both Libraries, Research opportunities, Feature engineering, Graph evaluation and
  Robustness.

One reader called describe's strongest-pairs graph wrong for leaving out the dates pair
(r 0.999). That is deliberate: two day counts from dates are tied by construction and are kept
out of the Principal findings and the graph. Patterns and relationships lists the pair.

## The routed reader stops (12's Comments)

Confirmed by the sweep's readers:

- 16, third pass, stop 5: a signed estimate under "lower by" (above).
- 17, stop 6: "less" beside the finding's "minus". An ops reader could not tell which way
  "site (east less central)" runs.
- 16, third pass, stop 3: "held up" is defined only in CONTEXT. One reader asked; the rest
  read "Held up" and "Did not hold up" correctly.
- 16, stop 14, in part: in Brief, central's chance caveat sits inside a folded caption.

No reader stopped on the rest, so the sweep drops them: 16's stops 7, 9 and 17, and eda's
artefact Headline; 17's stops 3, 4, 5 and 11, its four claims larger than their numbers, and
the Pareto's aliased bars; 16's third-pass stops 2, 6 and 12. Readers did ask for the
suppliers inside the Pareto's Other bar, which is a different question from aliasing.

## Task changes

Each change makes a task's request or key true of the build's Reports; none was made to raise
a score.

- **Three cold tasks** named round 4's Report folders (`report-obtzqnza`, `report-viyl1wbf`,
  `report-sf5fdvnq`), which today's Study does not make. Each now names the page and id in
  its run's Report.
- **`analyst-eta-outside-interval` (describe) is replaced by `analyst-strongest-pair`.** Its
  premise was an eta outside its interval, which correcting eta for chance fixed. The new
  conflict task asks whether the overview's 0.9913 pair is the strongest Pearson r. It is not:
  Patterns gives the dates pair r 0.999.
- **`director-late-share-vs-centre`** began with "The overview says about one order in five
  is late". The build's overview no longer says so, and the request now starts at the chart.
- **The explore tie task** quoted the overview calling the two best models "tied". The
  overview no longer does, and the request now says they "score close".
- **`analyst-switch-brief-central`** quoted Evidence's old wording for central. It now quotes
  "looks the worst of late's ranked Segments, partly by chance".
- **`analyst-collinearity-threshold` is reworded.** It asked whether the caption and the flag
  column use the same threshold, to catch round 0's contradiction (a caption of over 5 against
  a flag of 10 or more). The build's caption names both levels, which the Toolbox flags, so
  the old key "no" is no longer true of the code. But no Predictor here is over 5 and under 10,
  so the page cannot show the "over 5" flag, and "no" is a fair reading of the page. It now
  asks whether any Predictor sits at the lower level only; the key is "no", which is how
  rounds 6 and 7 were scored.
- **`analyst-late-rows-left-out`** said the graph's source line gives "none left out". The
  build fixed that line, and the request now starts from the caption's n = 30,146. Rounds 6
  and 7 read the old request; its key, 625, is the same.
