# Informative, Segment-aware splits

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/26-informative-segment-aware-splits` (ce4b31a), file `.scratch/eda-helper-v1/research/26-informative-segment-aware-splits.md`

## Question

AFK. The user's data is not homogeneous across Segments, and a plain random split is ruled
out (ticket 13, Q48). With numpy, pandas, scipy, statsmodels and scikit-learn only, at up to
millions of rows in 2 GB: how to split a Clean dataset into three parts (fit, judge, confirm)
so each part is representative and informative. Cover: stratified splits by one or more
categorical columns and by Target-blind clusters, with rare strata; grouped splits that keep
a Unit in one part; time-ordered and blocked splits and how they combine with
stratification; representative-subset methods (Kennard–Stone, SPXY, support points / SPlit,
twinning, distribution-matching or energy-distance splits) and their cost at scale; how
each choice biases a held-out score (does an "informative" split make the confirm part
easier or harder than new data?), so the Report can say honestly what its held-out score
means; how to check that the parts match (per-stratum sizes, distribution distances); and
what scikit-learn ships (StratifiedGroupKFold, TimeSeriesSplit, GroupShuffleSplit) versus
what must be written. Recommend a default and the options a Run file may name.

## Answer

Resolved by research, 2026-12-03. Measured on synthetic data (Python 3.11, scikit-learn
1.8.0, Windows); each figure in the findings is marked measured or arithmetic.

- **The cut decides what the held-out score means:** by time, next season; by Unit, new
  Units; at random, even within Segments, more of the same days, which flatters the model
  when neighbouring rows are alike (Roberts et al. 2017; Kapoor & Narayanan 2023).
- **Measured on a synthetic seasonal panel:** random, random within Segment, Kennard–Stone
  and twinning all scored ~30% better on their held-out part than on the next year; whole
  weeks held out within each month ~12%; the latest 20% of time within 5%; whole locations
  held out ~7% worse.
- **Stratifying keeps each Segment's share but doesn't remove the optimism,** and narrows
  the score's spread artificially (scikit-learn's guide). Stratify only on Target-blind
  columns, since one split serves every Target.
- **scikit-learn breaks on rare Segments** (`train_test_split` refuses, `StratifiedGroupKFold`
  silently left one out of 3 of 5 folds) and is slow at scale (54 s at 1M rows, 50,000
  Units, against 0.08 s for a 15-line pandas allocator). Merge too-small strata into "other"
  and list the merges.
- **Seasonal data:** with 3 or more whole years, split forward by whole years; with fewer,
  hold out whole weeks within each month with a 2-day buffer (costs ~23% of fit rows), and
  say that score is better than a true forecast.
- **Representative-subset methods are out as defaults:** Kennard–Stone ~9 hours at 1M rows,
  SPlit ~2 days; their better scores don't mean better models (Martin et al. 2012); none
  handles Units or time. Twinning (~10 min) stays an option for fit vs judge only.
- **"Most informative" = floors plus weights:** at least 100 rows and 5 Units per Segment in
  the Validation and Confirmation parts where the Segment has them, and stratum weights so
  overall scores estimate the real mix (Cochran 1977).
- **Checks that the parts match**, Target-blind and as sizes: rows and Units per part and
  Segment, standardized mean difference (0.1 flag), KS, and one energy distance or
  classifier test; under 1 s at 1M rows. In a time-ordered split a difference is drift, a
  finding.
- **Default `auto`:** never reads the Target, seed recorded, redraw only under a rule written
  beforehand (Morgan & Rubin 2012), one plain sentence on what the confirm score means;
  ~150–250 lines of numpy and pandas to write. The findings end with a Run file option table
  and 11 open questions, for ticket 14.
