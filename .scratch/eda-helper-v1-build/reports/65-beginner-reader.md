# Beginner reader: build ticket 65

Run on the uncommitted change against `0ecb8eb` (`git diff HEAD -- eda_helper docs/guide`), on
the newest Opus, over the sentences the ticket changes: periods' Report's gloss of "bands", the
memory sentences of three guide entries and `eda_helper/__init__.py`'s warning, and the Segment
clusters entry's heading and its mention in `leads.md`. It read `_bands_html`,
`steps_periods._bands_artifact`, and the bodies of `segment-clusters.md` and
`hierarchical-clustering-on-rows.md`; it ran no Workflow. Its report, then what changed in
answer.

## Stops

1. **`docs/guide/segment-clusters.md:1`**, "Groups of rows alike in their Predictors
   (hierarchical clustering)". **Stuck.** The entry's body says "The Toolbox finds 5 clusters by
   k-means", and `hierarchical-clustering-on-rows.md` says hierarchical clustering is "Never on
   rows: it is out of the suite", so the heading names a method the Toolbox refuses. "(k-means)"
   would match the body.
2. **`report_periods.py`, the gloss**, "A Predictor's bands are the 5th, 25th, 50th ...
   percentiles". **A reread:** it expected a band to be a range (5th to 95th, 25th to 75th);
   five lines, not one band.
3. **Same sentence, "each level's share of the week's rows"**. **A moment:** of every row, or
   of the rows that hold a level? The table's `rows` column counts every row.
4. **The gloss is said once**, before the first search's table. **A moment, recurring:** a
   reader who opens a later Target's section first meets an undefined "bands".
5. **"far past the 1 GB (2 GB at peak) the Toolbox is built to use"** (`kernel-svm.md`, and
   the same in the two other entries and `__init__.py`). **A moment:** "built to use" read as
   "it uses that much", where the point is a ceiling; "built to fit in" or "built to stay
   within" would not need the second look.
6. **`docs/guide/leads.md:28`, "groups of rows alike in their Predictors"**. **A moment:**
   generic, and it didn't tie it to the entry until stop 1 was sorted.

## Read as claiming more than its numbers show

- The gloss says flatly "the 5th ... 95th percentiles of each week's values", where the
  Artifact's caption says they are "estimated from the 100 quantiles stored for each week".
  Minor.
- The heading's "(hierarchical clustering)" claims a method the body and its sibling entry
  contradict.

## Costliest three

1. The heading names hierarchical clustering, the method run is k-means (stuck).
2. "Bands are the ... percentiles", where a band reads as a range (a reread).
3. The gloss said once, so a later bands table is undefined to a reader who jumps there.

## What changed in answer

- **Stop 1, fixed:** the heading is "Groups of rows alike in their Predictors (k-means
  clustering)". `segments.cluster_segments_of` runs scikit-learn's MiniBatchKMeans; round 7's
  "(hierarchical clustering)" named the wrong method. The ticket's Comments record it for the
  user.
- **Stop 2, fixed:** the gloss says the percentiles "mark out the middle half of them and the
  middle 90%", so a band reads as the range between two of them.
- **Stop 3, fixed:** "each level's share of the week's rows that hold a level", as
  `period_search._shares_by_step` computes it.
- **Stop 4, answered:** the user's answer to round 7's Q11 was one gloss, where the Report
  first uses the word. Left for the user if it should repeat per Target.
- **Stop 5, answered:** "is built to use" is the user's own choice in Q13; "built to stay
  within" is noted for the user.
- **Stop 6, kept:** "groups of rows alike" is the Segments' own name ("group N of rows alike"),
  which Q14 keeps.
- **Estimated percentiles, kept:** each is read between two of the 100 quantiles stored a week,
  which lie half a percentile either side of it, and the table's caption says so.
