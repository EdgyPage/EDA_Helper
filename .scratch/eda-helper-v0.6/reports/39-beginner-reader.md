# Beginner reader: 0.6 ticket 39

The reader's stops on `fc9d6014`, as the maintainer passed them on, each with its file and what was done.

| # | File | The stop | What was done |
|---|---|---|---|
| 1 | `docs/guide/percentile-contrast.md` | For a yes/no Target the line gives the change in the share of yes, which it didn't say | Said, with a reading example for explore, one of each kind of Target, and what the contrast can't tell there |
| 2 | `docs/guide/percentile-contrast.md` | "Outside the middle half, where the model saw few rows" is wrong: half the rows lie there | Corrected |
| 3 | `docs/guide/percentile-contrast.md` | "How much a model says the Target moves" reads as cause | Reworded as a gap, with the caution moved up to the first paragraph |
| 4 | `docs/guide/why-no-mean-for-skewed-data.md` | Why three or more groups get means and a rank test, and that the rank test gives no size in the user's units | Both said |
| 5 | `eda_helper/column_types.py` | What "This" is; `split.strata` unexplained; the Split can miss its balance rule | "Grouping by supplier is a Decision of its own"; `split.strata` dropped; "tries to balance" |
| 6 | `eda_helper/report_explore_models.py` | Did this model also read the transformed column? | The line ends "which this model reads too" or "which this model doesn't read" |
| 7 | `docs/guide/box-cox.md` | Which column to offer, and what offering both does to the coefficients | Both said |
| 8 | `docs/guide/the-split.md` | "Its made-up business" has no subject | "The research's one made-up business" |
| 9 | `docs/guide/the-split.md` | "Every Segment is in every part" is about strata | "Each large enough stratum is in every part", and that another Segment may be missing from one |
| 10 | `docs/main-readme.md` | Step 11's list for Step 6 of 8 leaves out the "days since first date" columns | Added |
| 11 | `eda_helper/segments.py`, `docs/guide/segment-error-measures.md` | A fairer size needs enough rows | Both give the ranking's floors, 100 rows and 5 Units |
| 12 | `docs/guide/anderson-darling.md` | One reason, not the reason, for showing no p-value | "One reason" |
