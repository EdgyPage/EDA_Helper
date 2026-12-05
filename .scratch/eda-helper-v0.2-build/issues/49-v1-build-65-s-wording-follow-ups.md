# v1 build 65's wording follow-ups

Type: task
Status: open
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
- `docs/agents/instruction-rules.md`

None of these is in ticket 01's or 02's Files.

## Implements

The user's answer of 2026-12-05 to v1 build 65's left-open points.

## Done when

- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read the changed sentences, its report linked here.
- Nothing that ships names a ticket or "the work computer".
