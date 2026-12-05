# Beginner reader: build ticket 49

Run on the uncommitted change against `d7d54c5` (`git diff d7d54c5 -- eda_helper docs/guide`),
on the newest Opus, over the sentences the ticket changes: periods' Report's link back to the
bands gloss (`_bands_html`), the memory sentences ("built to stay within") of three guide
entries, `eda_helper/__init__.py`'s warning and `suite_models.py`'s kernel SVM reason, and the
body of the k-means entry, `docs/guide/segment-clusters.md`, read whole. It ran no Workflow.
Its report, then what changed in answer.

## Stops

1. **`report_periods.py`, a Segment's bands**, "For what bands are, see above." and, two
   sentences on, "each Period's first week is in the table of every count tried, above".
   **A reread:** two "above"s close together, the first a link maybe many screens up (another
   Target's section), the second this search's own table; "above" doesn't say where the gloss
   is.
2. **`BANDS_GLOSS.format(grain=table.grain)`**. **A moment:** the gloss takes the first
   search's grain; if a later search were at another grain, the link would land on "each
   week's values". It couldn't tell from the code whether grains can differ in one Report.
3. **`segment-clusters.md`**, "A category column can't be grouped this way ... when the Run
   file names it a Grouping column." **A reread:** "grouped" (the k-means sense) beside
   "Grouping column" (naive Segments); "group" now means the k-means result, the naive
   grouping, and groups in general.
4. **The entry against the code.** **A moment:** `segments.py`'s docstring of
   `cluster_segments_of` still says "each a k-means cluster ... the cluster's number", and a
   Segment's kind is still `"cluster"`, so a reader going from the guide to the docstring or
   a Data packet file's kind column meets two words for one thing.
5. **`suite_models.py`, the kernel SVM reason**, "the Toolbox is built to stay within, about 1
   GB and 2 GB at peak, on any computer". **A moment:** "about 1 GB and 2 GB at peak" reads as
   two separate amounts; "on any computer" made it pause.

The other memory sentences (`__init__.py` and the three guide entries) read smoothly.

## Read as claiming more than its numbers show

- "Built to stay within", in all five places, reads as a promise the Toolbox never goes over,
  where "built to use" read as a budget. Mild.
- `segment-clusters.md`'s "a test of those differences tends to find them, even on new data
  (Gao, Bien and Witten 2022)", unchanged text: a strong blanket claim a Green Belt can't check
  from the citation alone.
- The effect-size example ("misses more for rows like these; it isn't a ranked finding") is
  honest.

## Costliest three

1. The two "above"s in a Segment's bands paragraph (a reread).
2. "group" overloaded beside "Grouping column" in the k-means entry (a reread).
3. The gloss's grain fixed by the first search (a moment; quiet if it ever happened).

## What changed in answer

- **Stop 1, fixed:** the link reads "For what bands are, see where the page first shows
  them.", so it says where the gloss is, and the Segment paragraph's own "above" is the only
  "above" left.
- **Stop 2, answered:** it can't happen. The grain is one Run file setting
  (`run_file["periods"]["grain"]`, read by every periods step), so every search in a Report is
  at the same grain, and the gloss's "week" or "day" is every search's.
- **Stop 3, fixed:** "A category column can't be sorted this way", the entry's own verb ("A
  way to sort the Validation part's rows"), so "Grouping column" stands alone.
- **Stop 4, left for the user:** `segments.py`'s docstring and the Segment kind `"cluster"` are
  outside this ticket's Files; the kind is a value in Data packet files, so changing it is more
  than wording.
- **Stop 5, fixed:** the reason reads "far more memory than the 1 GB (2 GB at peak) the Toolbox
  is built to stay within, on any computer", the same form as the other four sentences. "On
  any computer" stays: the bound is the Toolbox's, whatever the computer holds.
- **"Built to stay within", kept:** it is the user's answer of 2026-12-05, and
  `tests/toolbox/test_memory_budget.py` holds each Workflow's peaks under that bound.
- **Gao, Bien and Witten, kept:** unchanged text, outside this ticket; the entry's Sources
  give what the paper shows.
