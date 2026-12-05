# v1 build 65's wording follow-ups

Type: task
Status: resolved
Blocked by: v1b-65

## What to build

v1 build ticket 65 (`.scratch/eda-helper-v1-build/issues/65-wording-left-open-by-62-to-64.md`)
left three wording points, which the user had folded into 0.2's first stage (2026-12-05,
"All as you said"):

- **The bands gloss in every search's section.** periods' Report says once, before the first
  search's bands, what bands are (`steps_periods.BAND_QUANTILES`: the 5th, 25th, 50th, 75th and
  95th percentiles of each week's or day's values; for a category, each level's share). A reader
  who jumps to a later search or Target's section meets "bands" bare. Give each search's bands a
  short pointer back to the gloss (a link to it), or the gloss again in one clause; keep one
  sentence holding the definition, so it can't drift.
- **"built to stay within".** The beginner reader found "the Toolbox is built to use" (65's
  wording for the memory figures) reads as a target to fill. Write "the 1 GB (2 GB at peak) the
  Toolbox is built to stay within", or the sentence's natural form of it, wherever 65 wrote
  "built to use": `docs/guide/hierarchical-clustering-on-rows.md`, `docs/guide/kernel-svm.md`,
  `docs/guide/uncapped-random-forest.md`, `eda_helper/__init__.py`, `eda_helper/read.py`'s
  comment, `eda_helper/suite_models.py`'s kernel SVM reason only if ticket 01 hasn't changed
  that line, and `docs/agents/instruction-rules.md`. `docs/agents/standards.md`'s two
  occurrences are ticket 02's, which owns that file in this stage.
- **"cluster" in the k-means entry's body.** `docs/guide/segment-clusters.md` is headed "Groups of
  rows alike in their Predictors (k-means clustering)", but its body still says "cluster" for
  the groups. The groups are "groups" (the glossary avoids "clusters" for Segments); the
  method's own name, k-means clustering, stays where it names the method.

Regenerate `eda_helper/guide.html` with `tools/build_guide.py`.

## Files

- `eda_helper/report_periods.py`, `tests/toolbox/test_report_periods.py`
- `docs/guide/hierarchical-clustering-on-rows.md`, `docs/guide/kernel-svm.md`,
  `docs/guide/uncapped-random-forest.md`, `docs/guide/segment-clusters.md`;
  `eda_helper/guide.html` (regenerated)
- `eda_helper/__init__.py`, `eda_helper/read.py` (a comment only)
- `eda_helper/suite_models.py` (the kernel SVM reason only: ticket 01's Files don't list it)
- `docs/agents/instruction-rules.md`

None of these is in ticket 01's or 02's Files.

## Implements

The user's answer of 2026-12-05 to v1 build 65's left-open points.

## Done when

- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read the changed sentences, its report linked here.
- Nothing that ships names a ticket or "the work computer".

## Comments

**Seam tested (tdd).** periods' Report as the runner writes it (`test_report_periods.py`, the
`planted` run at week grain and the `flat` run at day grain): the gloss's paragraph carries the
id `report_periods.BANDS_ANCHOR` once, its text is the gloss, and every other search's bands
link to it, each link after it. `planted` shows three searches' bands (every row, then north
and south of its Grouping column), so the gloss and two links; `flat` shows one, so the gloss
and none. Red first: `BANDS_ANCHOR` didn't exist.

**The bands pointer.** `_bands_html` gives the first search with bands the gloss, as 65 made it,
now as `<p id="what-bands-are">`; every other search's bands, the every-row table's and each
Segment's Data packet sentence alike, open on "For what bands are, see where the page first
shows them.", the last words a link to it. The definition stays in the one sentence,
`BANDS_GLOSS`. The gloss's "week" or "day" is right for every search: the grain is one Run
file setting (`run_file["periods"]["grain"]`).

**"built to stay within".** Every "built to use" in what ships, as the ticket lists them: the
three guide entries, `eda_helper/__init__.py`'s warning, `read.ASSUMED_FREE_BYTES`' comment,
`suite_models.OUT_REASONS["kernel_svm"]` (added to Files: ticket 01's Files don't list
`suite_models.py`), and the rule's wording in `docs/agents/instruction-rules.md`. The kernel
SVM reason also takes the other sentences' form, "the 1 GB (2 GB at peak) the Toolbox is built
to stay within", where it said "about 1 GB and 2 GB at peak". No "built to use" is left outside
`docs/agents/standards.md` (lines 162 and 207, ticket 02's) and the planning records.

**"cluster" in the k-means entry.** `docs/guide/segment-clusters.md`'s body says "group" for the
groups throughout, "sorted this way" for a category column (beside "Grouping column",
"grouped" read as the naive Segments' word), and its example reads "Group 2 of rows alike
(staff about 9, distance about 80)", the Segment's own name. "k-means clustering" stays in the
heading, and "clustering" in the Sources' titles and the paper's subject.
`eda_helper/guide.html` was rebuilt with `tools/build_guide.py`.

**Code review** (fixed point d7d54c5, the uncommitted change, `review-standards` and
`review-spec` on sonnet).
- Standards, fixed: `gloss` was assigned the link, then overwritten with the gloss; it is an
  `if says_bands: ... else: ...` now, each branch assigning once.
- Standards, answered: `docs/agents/standards.md` line 162 still quotes "built to use", so it
  now disagrees with `instruction-rules.md`; the ticket gives both its occurrences to ticket
  02, which owns the file this stage. "cluster" for these Segments is left in
  `docs/guide/segment-error-measures.md` (lines 50 and 57) and `docs/guide/leads.md` (lines 89
  to 92), outside this ticket's Files (below). The test's counts, 2 and 0, are the fixtures',
  as its comment says; the line lengths it named are within 100 characters.
- Spec: nothing missing and no scope creep; the `suite_models.py` edit checked against ticket
  01's Files. Answered: the link's wording, which the reader read too (it said "above" then;
  now it says where).

**Beginner reader** (the pointer, the memory sentences, the k-means entry):
[49-beginner-reader.md](../reports/49-beginner-reader.md). Fixed as it said: the link names
where the gloss is, where "above" sat two sentences from the Segment paragraph's own "above";
"sorted this way" beside "Grouping column"; the kernel SVM reason's amounts. Answered: one
grain per Report; "built to stay within" is the user's choice, and `test_memory_budget.py`
holds the peaks under it.

**Left for the user.**
- `docs/agents/standards.md`'s two "built to use" (lines 162 and 207), ticket 02's.
- "cluster" for these Segments elsewhere: `docs/guide/segment-error-measures.md` (lines 50 and
  57), `docs/guide/leads.md` (lines 89 to 92), the docstring of `segments.cluster_segments_of`,
  and the Segment kind `"cluster"` that Data packet files carry (a value, so more than wording).

**For CHANGES.md.** periods' Report: each search's bands after the first link back to the one
sentence saying what bands are. The memory sentences say "the 1 GB (2 GB at peak) the Toolbox
is built to stay within". The k-means entry calls its groups "groups".

**Suite.** `.venv/Scripts/python -m pytest -n 2`: SUITE_COUNTS.

## Answer

Every search's bands after the first in periods' Report open with a link to the one sentence
saying what bands are, "where the page first shows them", so a reader who jumps to a later
search or Target meets the definition one click away, and it is still written once. Every
"built to use" in what ships says "built to stay within", the kernel SVM reason included, and
the k-means entry's body calls its groups "groups", keeping "k-means clustering" only for the
method.
