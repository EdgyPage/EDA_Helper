# 07 and 08's leftovers: which findings lead, how sure a Lead is, and the reader's words

Type: task
Status: claimed
Blocked by: 07, 08, 09, 10

## What to build

07 and 08's beginner readers ([07](../reports/07-beginner-reader.md),
[08](../reports/08-beginner-reader.md)) and reviews left these. Each is the maintainer's call
within D04, D37, D41 and D43:

- **Which pairs lead describe's findings** (07's stops 2, 7 and 8). A pair where one column
  is made from the other (prepare's `*_days_since_first` from its date, or any pair the
  Lineage ties) or that is near-certain by construction never leads. The next strongest
  measured pair takes its place.
- **How sure a Lead is** (08's points 1, 2 and 6). Where Confirmation re-scored the Lead's
  Segment, the Lead says what it gave (held, did not hold, or measured, with its number and
  interval), not "Not checked". Say which Lead appears and why, and replace "Partial" with
  what it means.
- **One precision for one number** across its Headline, its finding and its graph (07's stop
  5), in `report_claims`.
- **"Held up" only where it means something** (09's reader stop 2): where both the estimate's
  and Confirmation's intervals hold zero, the finding doesn't say it held up; say what each
  gave. In `report_claims`, for every Workflow.
- **One template for a claim stated in a graph's caption** (09's Standards): effects'
  `_caption_stating`, experiment's inline copy and describe's use it; a `report_claims`
  predicate over `check_estimate` replaces the try/except wrappers; one home for the
  first-letter-capital helpers (`report_claims`, `report_library`, `charts_findings`).
- **Intervals beside "This run makes no claim about a wider population"** (07's second
  report, stops 2 and 3): the Summary's line and an interval must not contradict. Say what
  the interval is of.
- **Reader wording**: "No row was left out" beside eligible rows in no group; n set against
  the rows left out in the Source line; the level-count chart's "one level of group" and
  "Rows by part"; the association grid's caption and tooltips; the "Drawn from X" caption
  (`report_explore_shared._figure_drawn_from`, shared by every Workflow); the declared/Holm
  wording; the winner chart's caption, empty data fold and double period (`charts_winner`).
- **Code left over**: `charts_winner` draws each winner chart once from its table;
  Features and pruning stops drawing a second Predictor overlap heatmap (point the section at
  the first); `report.section` takes a Headline and a graph so `population_structure` and
  `research_opportunities` stop using `dataclasses.replace`; `report_shared_topics.Part`
  carries what explore's `_completed` re-adds, so it goes; `nothing_to_draw_note` moves to
  `report_pages` if 09 or 10 also need it; `docs/agents/standards.md` and
  `docs/guide/wilson-interval.md` name the now-public `wilson_interval`.

Left as designed: a finding's pointer and its evidence link may name different tables (08's
point 7, D37): the pointer says where the number's detail is, the link where its evidence is.

## Files

- eda_helper/report_describe.py, report_prepare.py, report_prepare_cards.py
- eda_helper/report_explore*.py, report_shared_topics.py, report.py
- eda_helper/report_claims.py (one precision only)
- eda_helper/charts_winner.py, charts_distributions.py, charts_findings.py
- docs/agents/standards.md, docs/guide/wilson-interval.md
- tests for each, the Workflows' Report tests among them

## Done when

- Describe's example run leads with no pair made from its partner; a test plants one.
- A Lead whose Segment Confirmation re-scored states what it gave; a test plants each case.
- One number reads the same in its Headline, finding and graph; a test holds it.
- The shared check passes on describe, prepare and explore's Reports.

## Comments

- 2026-12-17, maintainer: D45 makes what leads a Report one seam. Pick this Workflow's
  Principal findings in one function named `_principal_findings` in its Report code, and read
  the count rule from `report_claims.FEWEST_FINDINGS` and `MOST_FINDINGS`, never a number of
  its own. D44: 1 or 2 findings are shown; the overview writes the line saying why.
  Rename explore's `_findings` to `_principal_findings` (08 named it before D45).
