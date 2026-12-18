# 07 and 08's leftovers: which findings lead, how sure a Lead is, and the reader's words

Type: task
Status: resolved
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
- 2026-12-18, tests phase: tests written, each failing for the missing behaviour. `test_report_describe` (through `describe_report` and the Topics' renderers, on the example with its associations table planted): the example leads with no Lineage-tied or two-`_days_since_first` pair; a planted (Raw column, column made from it) pair gives its place to the next; the Headline's number and interval read verbatim in the pair's row of its graph's data; the row-groups, pairs and every graph's words (no "one level of group", no "No row was left out" beside "in no group", no "no value to no value", no "whose file is linked here after the graph's own"). `test_report_explore` (through `workflows.EXPLORE.report`, the Confirmation Segment table planted): a re-scored Lead states held / did not hold / measured with that Segment's Confirmation `p90_error` and interval (planted wholly above, wholly below, and holding the overall miss with no p-value), an unscored one stays not checked; no "Partial Lead" in the Leads part; no `graph:predictor-overlap`, the features section naming `graph:associations-<target>`; no "Rows by part", "one level of part" or "one level of Prepare's check". `test_report_claims`: `finding_text` never says "Held up" where both intervals hold zero and states both; `report_claims.is_stateable(number, interval)` and `report_claims.caption_stating(caption, headline)`; every Workflow's Report module has `_principal_findings` and no `_findings` (explore and prepare fail). `test_report_prepare`: no "no claim about a wider population" on a Report that draws intervals. `test_report`: `report.section(..., headline=, graph=)`. `test_report_pages`: `report_pages.nothing_to_draw_note`. `test_charts_winner`: the predictions graph's caption names its models, each winner figure's data fold holds a table, no "..". `tests/repo/test_standard`: every function the standards' one-function table names exists. Routine edits: `test_build_guide`'s Wilson entry now runs as `charts_findings.wilson_interval`; explore's old not-checked Lead test and helper (also used by `test_report_explore_full`) now say what Confirmation gave. For the builder: making these pass touches `report_pages.py` (the note's home; map gives it to 02, 13, 03, 04, 06), `wording.py` ("Partial Lead"), `report_claims.py` beyond one precision (held up, `is_stateable`, `caption_stating`) and its callers in `report_effects*`/`report_experiment`, and `report_library`'s capital helper, all outside Files as written; left to the reader phase, unpinned: which Lead and why, declared/Holm words, n against the Source line's rows left out, and the winner graphs drawn once.
- 2026-12-18, implement phase: built. Describe's leading pairs skip any pair its Clean dataset's Lineage ties (one made from the other, or both from one Raw column) or two `days_since_first_date` counts, the next pair taking the place; one precision through the now-public `report_claims.estimate_texts`, used by the association grid's data table and tooltip (no "no value to no value"); `report_claims.is_stateable`, `caption_stating` (effects, experiment and describe use it) and the "held up" rule (both intervals hold zero: says what the check gave instead); `wording.sentence_start` is the one capital helper (report_claims, report_library, charts_findings). A Lead's how sure reads explore's `table:segments-confirmation` row against its overall miss: held (interval wholly above), did not hold (wholly below, or a test ran), else measured; not checked where it wasn't re-scored. "Partial Lead" shows as "Lead that didn't pass every check," in the Leads part (saved sentence unchanged). Features and pruning points at `graph:associations-<target>` in a nothing-to-draw line; `report.section(headline=, graph=)` and `Part` replace explore's `_completed` and describe's `dataclasses.replace`; `nothing_to_draw_note` lives in `report_pages`; `_principal_findings` in explore (renamed) and prepare (none: it makes no claim); prepare's scope line says what its intervals are of; winner graphs drawn once each (`prefixes`), the predictions caption names its models, an empty `data_table` is made at `report.figure_preview`; the count graphs take `title`/`counted` ("Rows in each group", "Unusual rows by Split part"); `report.source_sentence` replaces "whose file is linked here after the graph's own" in explore's figures. Outside Files as written, made because What to build names them: report_pages, report_claims beyond one precision, wording, report_library, report_effects, report_effects_targets, report_experiment (and report_periods' import). Left for the reader phase: which Lead and why, declared/Holm words, n against the Source line's rows left out; `report_periods_searches` and `report_prepare_distributions` still say "linked here after the graph's own" (outside Files). Routine edits: `test_report_prepare`'s summary expectation (new scope line), `test_report_explore`'s Lead-wording test (shown sentence) and essential-graph helper (Feature engineering points at EDA's grid), `test_toolbox_registry` drops `report_library.py` from the modules past the bar (now within it), `eda_helper/guide.html` regenerated.
- 2026-12-18, fix phase: explore's `_part` makes its Part with `report.section(headline=)` and `Part.of` (the shared-topics test refuses a hand-built `Part(key=section.key`); `test_standard`'s one-function-table test reads each module's top-level names from its source with `ast` instead of `importlib.import_module` by a built name, which the offline policy finds as dynamic code; same assertion, nothing loosened.
- 2026-12-18, review-fix phase: fixed: planning references in the new docstrings and comments stated in plain words; `if` for the `or` defaults (`level_counts_chart_of_counts`, the day-count check); `_pairs_shown` reads the estimates as one array (no `iterrows`); `_leading_pairs` reads pairs strongest first only until `MOST_PAIR_FINDINGS` are found, through one `_tied_by_construction(lineage)` (folds `_made_from` and `_day_counts`, so one reader of the Lineage); `is_stateable` catches `ValueError` only, as the wrappers it replaced did; `estimate_texts` renamed `estimate_and_interval_texts`; the one-function table gains `wording.sentence_start`, `report.source_sentence`, `report_pages.nothing_to_draw_note`, `report_claims.estimate_and_interval_texts`, `is_stateable`, `caption_stating` and `wording.shown_lead_sentence`; "Partial Lead" and its shown form live in `wording` (`PARTIAL_LEAD`, `PARTIAL_LEAD_SHOWN`, `shown_lead_sentence`), not copied in `report_explore_segments`; a re-scored Lead's interval alone decides (holding the overall miss reads "measured" whether or not a test ran, as the held-up rule reads an interval holding zero); a Lead finding says which Lead it is and why (`_which_lead`: the first the Leads part lists, largest gap first); the association grid's Source line says its rows left out are the pair with the fewest rows'; prepare's scope line says its intervals show how precisely these rows measure a share; explore reads `FEWEST_FINDINGS` and `MOST_FINDINGS` from `report_claims` (it kept its own copies, against the comment above).
- 2026-12-18, review-fix phase, declined: the day-count check's `decision_id` prefix (the Proposal id is the one record a Lineage entry keeps of the transform that made a column, and the prefix comes from `days_since_first_date.__name__`); `charts_from_tables`' `prefixes` checks (three graphs each from its own table, chosen so each is drawn once); prepare's `_principal_findings` returning `[]` (the 2026-12-17 comment and the tests phase's test require it in every Workflow's Report module); a near-certain pair the Lineage doesn't tie (no measure tells a pair built together from a strong real one; What to build names the Lineage and the `_days_since_first` counts); the declared/Holm words and a line for declared tests the overview leaves out (the declared reason already calls the test declared and primary; the line belongs in the shared overview, `report_overview.py`, outside Files, the maintainer's call); the row-groups graph's "in no group" count (it is what makes "No row was left out" true beside eligible rows in no group, which What to build names); "linked here after the graph's own" in `report_periods_searches.py` and `report_prepare_distributions.py` (outside Files).
- 2026-12-18, review-fix phase, routine edit: `test_report_explore`'s Lead-wording test reads `PARTIAL_LEAD` and `PARTIAL_LEAD_SHOWN` from `wording`, where they moved.
- 2026-12-18, wording phase: the beginner reader's report is [14's reader](../reports/14-beginner-reader.md) (its scratchpad paths written as `<scratchpad>`, since no tracked file holds one). Fixed its small wording stops: the grid's Source line says its rows left out are "missing from the pair with the fewest rows" (stop 4); `caption_stating` writes "The section's Headline gives <what> as <number>" with one colon fewer (stop 5); the row-groups graph says the rows left out are the rows missing a measure (stop 6); a Lead finding names which Lead in brackets after its Segment, so the colon no longer follows "largest gap first" (stop 7's first point); Feature engineering's pointer names the page and part the Topic index shows, Patterns and relationships, `<target> — Associations` (stop 11's second point); the winner predictions graph says what its distinct column counts (stop 16); the Wilson entry says which graph counts each row once (stop 17's second point); `eda_helper/guide.html` regenerated. Left for the user, since each changes what a sentence claims: stops 1, 3, 7 (the order "largest gap first"; the interaction Lead listed first), 8, 9, 10, 11 (the pointer as a link; "the overlap pruning reads"), 12, 13, 14, 15, 17's first point, and the reader's sentences outside this diff.
- 2026-12-18, fix phase, routine edit: `test_report_explore_narrowed`'s Leads test finds each Lead's sentence as the Leads part shows it (`wording.shown_lead_sentence`), since a partial Lead now reads "Lead that didn't pass every check,".
- 2026-12-18, fix phase: `test_reduction`'s PCA column-scaling bound (2.50x to 2.76x against 2.5x on one run) is wall-clock noise on millisecond fits: the ticket touches no reduction code, and two of three reruns by node id passed unchanged; no edit.
