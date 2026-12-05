# The wording left open by 62 to 64

Type: task
Status: resolved
Blocked by: 63, 64

## What to build

The user answered round 7's Q10 to Q14 (`.scratch/eda-helper-v0.2/round-7.md`) on 2026-12-05,
"all as you said":

- **Q10, a Segment's bands:** kept in their Data packet file, as ticket 64 made them. No change.
- **Q11, "bands":** kept, and glossed once where periods' Report first uses it, with what the
  bands are (read the code for the percentiles they span; round 7 guessed "the 10th to 90th
  percentile range of each week", which must be checked, not copied).
- **Q12, the README:** keeps "your computer". No change.
- **Q13, "the Toolbox plans for":** becomes "the Toolbox is built to use" (or the sentence's
  natural form of it) everywhere it stands: `docs/guide/hierarchical-clustering-on-rows.md`,
  `docs/guide/kernel-svm.md`, `docs/guide/uncapped-random-forest.md`, `eda_helper/__init__.py`'s
  message, and the rule's own wording in `docs/agents/standards.md` ("What ships names no
  planning record") and `docs/agents/instruction-rules.md`.
- **Q14, the heading:** `docs/guide/segment-clusters.md`'s heading "Clusters of rows alike in
  their Predictors" becomes "Groups of rows alike in their Predictors (hierarchical
  clustering)"; its slug stays, so no link changes. The Segments keep "group N of rows alike".

Regenerate `eda_helper/guide.html` with its builder in `tools/`.

## Files

- `eda_helper/report_periods.py` (the gloss) and its test
- the three guide entries and `docs/guide/segment-clusters.md`; `eda_helper/guide.html`
  (regenerated)
- `eda_helper/__init__.py`
- `docs/agents/standards.md`, `docs/agents/instruction-rules.md`

## Implements

The user's answers to round 7's Q10 to Q14, 2026-12-05.

## Done when

- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read the changed sentences, its report linked here.
- Nothing that ships names a ticket or "the work computer".

## Comments

**Seam tested (tdd).** periods' Report as the runner writes it (`test_report_periods.py`, the
`planted` run at week grain and the `flat` run at day grain): the gloss is said exactly once,
and the article's first "bands" is the gloss's own, which names the 5th, 25th, 50th (the
median), 75th and 95th percentiles of each week's (or day's) values and each level's share of
the week's rows. Red first: the page's first "bands" was the closed table's label, "Each
Predictor's bands, 210 days, with the Period of each".

**What the bands are, read from the code.** `steps_periods._bands_artifact` writes, for each
week (or day) of a search, each measured Predictor's 5th, 25th, 50th, 75th and 95th
percentiles in its own units (`BAND_QUANTILES`, read between the 100 quantiles
`period_search` keeps a week), and each category's level shares, of the rows that hold a level
(`period_search._shares_by_step`). Round 7's "10th to 90th percentile range" was not what the
code does. The gloss is `report_periods.BANDS_GLOSS`; `periods_report` finds the first search
the page shows bands for (`_first_with_bands`: Targets in the Run file's order, every row
before each Segment, the first with a timeline test), and only that search's `_bands_html`
says it, before the closed table or, for a Segment, before the sentence citing its Data packet
file.

**"plans for".** Every one in what ships: the three guide entries, `eda_helper/__init__.py`'s
warning, and also the comment on `read.ASSUMED_FREE_BYTES`, which said the same. The rule's
wording in `docs/agents/standards.md` (both "What ships names no planning record" and the
first line of "Memory at size") and in `docs/agents/instruction-rules.md`, which now gives the
memory phrase beside "your computer". No other "plans for" in the memory sense is left in
`eda_helper/`, `docs/guide/`, `copilot/`, `CHANGES.md` or `requirements.txt`.

**The heading, and a correction to round 7.** `docs/guide/segment-clusters.md` is headed
"Groups of rows alike in their Predictors (k-means clustering)", not "(hierarchical
clustering)" as Q14 and this ticket said: `segments.cluster_segments_of` runs scikit-learn's
MiniBatchKMeans, the entry's own body says k-means, and the hierarchical clustering entry says
that method is never run on rows. The beginner reader was stuck on it. The bracket keeps Q14's
reason, the method's name a Green Belt may search for. `docs/guide/leads.md`'s "clusters of
rows alike in their Predictors" now says "groups", to match. The slug is unchanged.
`eda_helper/guide.html` was rebuilt with `tools/build_guide.py`.

**Code review** (fixed point 0ecb8eb, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `_first_with_bands` used a `next(...)` with a default and a comprehension
  with two `for`s, both refused by "Simple over short"; it is a plain loop now. The flag
  `glossed` (which read as "has been glossed") is `says_bands`, and the search key passed to
  `_target_html` is `bands_said_by`.
- Standards, answered: threading the flag through `_target_html`, `_search_html` and
  `_bands_html` is what "once" costs; a mutable "said already" holder would be the
  alternative, and isn't simpler. `BANDS_GLOSS` writes the percentiles out, as the bands
  table's own caption in `steps_periods` does; its comment names `BAND_QUANTILES`, and a
  change there must change both texts.
- Spec, answered: the `read.py` comment and `leads.md` go past the Files list, both in the
  ticket's "everywhere it stands" and Q14's spirit; the reviewer judged them in scope. The
  over-long line it named in `uncapped-random-forest.md` is rewrapped.

**Beginner reader** (the gloss, the memory sentences, the heading):
[65-beginner-reader.md](../reports/65-beginner-reader.md). Fixed as it said: the heading's
method; the gloss now says the percentiles "mark out the middle half of them and the middle
90%", so a band reads as a range, and that a level's share is of the rows that hold a level.

**Left for the user.**
- The heading's "(k-means clustering)" in place of Q14's "(hierarchical clustering)", above.
- The gloss is said once, as Q11 answered; the reader notes that someone who opens a later
  Target's section first meets "bands" unglossed.
- The reader read "is built to use" as "uses that much" and offered "is built to stay within";
  Q13 chose "is built to use", so it stands.
- `segment-clusters.md`'s body still says "cluster" for its Segments throughout ("Each cluster
  is a Segment"), which the glossary avoids; outside this ticket.

**Suite.** `.venv/Scripts/python -m pytest -n 2`: 3088 passed, 6 skipped (the Games-Howell floor
and the five whole-run memory peaks CI's Linux holds), with the new test for both grains.

## Answer

periods' Report says once, where it first shows bands, what they are: each Predictor's 5th,
25th, 50th, 75th and 95th percentiles of each week's (or day's) values, marking out the middle
half and the middle 90%, or a category's level shares. "The Toolbox plans for" is "the Toolbox
is built to use" everywhere it stood, the rule's wording included, and the Segment clusters
entry is headed "Groups of rows alike in their Predictors (k-means clustering)", naming the
method it really runs.
