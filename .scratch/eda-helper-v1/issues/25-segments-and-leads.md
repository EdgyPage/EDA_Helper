# Segments, and the leads they raise for qualitative research

Type: grilling
Status: resolved
Blocked by: 13, 23, 24

## Question

HITL. From ticket 24's findings: which kinds of segment explore builds (naive category ×
time with sizes; supervised; unsupervised), and which the user decides; how the best model
per segment is chosen and scored without fooling itself; how the Report shows the gaps
between segments (errors' spread, never the mean alone; sizes; intervals); when a segment is
highlighted as a lead for qualitative research ("something here isn't measured"), and how
that is worded so a weak model reads as a measurement gap, not a broken model; and how
periods and effects take segments in (a segment as a Predictor, a Node's effect per segment).
Settle the words for segment and lead in `CONTEXT.md`.

## Comments

2026-12-03, the user (Q31): the words are settled in `CONTEXT.md`: **Segment** and **Lead**.

2026-12-03, the user (round of Q32–Q42): (Q40) report both the best model per Segment and the best overall. A multiple-model approach is brought in as the business requires or as data performance demands, and the Report shows which was used and why.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

Segments:
- Ranked only with at least 100 held-out rows and 5 distinct Units. A partial Lead is shown
  with its failed checks named.

2026-12-03, the user (Q74-Q78): all good.

## Answer

Settled with the user, 2026-12-03 (Q74-Q78), with the defaults accepted earlier.

- **Kinds** (Q74): naive (each cluster column × time; the Run file names the cluster
  columns, high-count categoricals proposed as candidates, a Decision); supervised (a shallow
  tree on the errors plus a scan of single columns and pairs, always built); clusters on the
  Predictors, as description only, never to find failures.
- **Best model per Segment and overall** (Q75): fitted on the Training part, ranked on the
  Validation part, scored once on the Confirmation part. Numeric Target: median absolute
  error, then 90th-percentile error. Yes/no Target: AUC and calibration within the Segment,
  never accuracy alone. A per-Segment model only where the Segment can be ranked (at least
  100 held-out rows and 5 Units); smaller ones use the overall model, and the Report says so.
- **The gaps** (Q76): one row per Segment with rows and Units, median error, 90th-percentile
  error, bias and skill against its own median, each with an interval resampling whole
  Units; drawn as dots with intervals, never bars; sorted by the 90th-percentile gap; never
  a mean alone.
- **A Lead's wording** (Q77): "Lead for qualitative research, not a finding: at [Segment],
  every model misses by more (90th-percentile error X here, against Y overall). No column we
  have explains the gap, it persisted into later data, and the data checks are clean.
  Something here may not be measured." A partial Lead names the checks it failed.
- **Segments in periods and effects** (Q78): only Segments the Run file names: periods
  searches per named Segment; effects reports a Node's effect per named Segment with
  Benjamini–Hochberg across them. A discovered Segment reaches later runs only as a Derived
  set the user names.
