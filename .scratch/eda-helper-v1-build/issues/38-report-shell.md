# The Report's shell and its honesty checks

Type: task
Status: resolved
Blocked by: 06, 08, 11, 21, 23, 25

## What to build

`eda_helper/report.py`, the Article every Workflow's Report is built in, from step results and
Artifacts only, computing nothing it doesn't need for interactivity:

- one long page by topic with the contents rail; one section per Target with an index;
- claims open the page, each with its primary or exploratory badge, n, Citation chips and guide
  links, each repeated in the section whose evidence it rests on; a claim whose assumptions all
  failed shown greyed with its reason;
- "How this was computed" and each Predictor's Lineage collapsed; a transformed Predictor's raw
  view beside its transformed one, and a model on a mix says which are which and why;
- each Proposal inline with its evidence, id and Decision, open ones flagged, read-only;
- always shown: rows dropped at each step and why, every Decision, every sample with size and
  seed, the Confirmation-open count, software versions, each step's run time and memory peak;
- the appendices: the test ledger (every test run, shown or not, with Warn reasons from the Run
  plan) and the collapsed Methods appendix of the guide entries it uses (ticket 25);
- calendar effects the data can't explain named plainly.

`tests/toolbox/report_checks.py`, the checks a test holds on any Report's HTML (used by tickets
44 to 47 and 54): every Citation resolves to a Data packet file; every number carries n; no
banned wording (ticket 21); bars and areas from zero; lie factor within 0.95-1.05; every method
links its guide entry; every Predictor links its Lineage.

The "Reports are honest" section of `docs/agents/standards.md`: what the reviewer judges
(plainness, overclaiming, honest captions) beside what these checks hold.

## Files

- `eda_helper/report.py`
- `tests/toolbox/report_checks.py`, `tests/toolbox/test_report.py`
- `docs/agents/standards.md` (the new "Reports are honest" section only)

## Implements

v1-18 (the Article and all its parts); v1-13 Q49 (every claim carries; every Report shows), Q51
(greyed, never dropped), Q52 (what a test holds and what the reviewer judges; the section of the
standards), Q34 comment (calendar effects named), the user's comment (every Predictor links its
Lineage; mixed models say which and why); v1-16 Q105, Q106; v1-14 Q99; v1-29 Q117 (the Methods
appendix); v1-30 Q123; the v1 map ("The Report computes nothing it doesn't need to").

## Done when

- Tests hold every check of `report_checks.py` on a Report built from synthetic step results,
  and each check fails on a planted breach (an unresolved Citation, a number with no n, a banned
  word, a bar off zero, a stretched bar, a missing guide link, a Predictor with no Lineage link).
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report's fixed text is
  what a user sees: the beginner reader reads it.

## Comments

- **From build 21 (wording, `6eb6189`):** the Methods appendix carries guide entries, and 17 of the 49 committed ones use banned words to explain a method. `report_checks.py` should leave the appendix out of the banned scan, and leave out slot values that are the user's data names (a column named "Average wait"). See ticket 21's Comments.
- **From build 25 (the Statistics guide):** the appendix exclusion is no longer needed. Every
  guide entry now passes `banned_phrases_in(..., is_effects=False, inside_conditional=False)`,
  held by `tests/repo/test_build_guide.py`, with one narrow allowance: three Ideas
  (why-no-significant, why-no-mean-for-skewed-data, if-the-drawn-graph-is-right) name a banned
  word in double quotes, as the word itself (`QUOTED_MENTIONS` there). A Report that copies one
  of those three into its appendix should drop those quoted mentions before its scan, the same
  way, or leave those Ideas out of the appendix. Copy entries with `guide.entries_of(names)`;
  link them as `#` + `guide.anchor_of(name)`.

- **From the build's lead:** "N Proposal(s)" plurals repeat in `run_plan.py`, `units.py` and `segments.py` (build 37). Add `wording.count_of(n, noun)` (or similar) and its recurring-task row here, since Report writers need it most; `wording.py` and that one row of `docs/agents/standards.md` join this ticket's Files for that. Ticket 25 made the guide hold the banned list itself, so the Methods appendix needs no exclusion from the Report's scan.

- **From build 24 (findings graphs, `391f3ff`):**
  take `charts_distributions.CSS` and this file's `CSS`
  each piece once (`FRAME_CSS` is in both; `list(dict.fromkeys(a + b))`), and no second copy of
  `page.CAUSAL_GRAPH_CSS`, which this `CSS` holds. Dots are `g.dot-row` holding `line.interval`
  and `circle.dot` (hollow: `dot hollow`), with no `<rect>`: "never bars" can be checked from the
  HTML.

- **From build 24 (findings graphs, `391f3ff`):**
  once it lands, `charts_findings`' counts of Units, cells and
  weeks (`_units_text` and three f-strings) and 23's `_rows_text` can call it instead.

- **From build 38, the review (Standards and Spec axes) and how each finding closed:**
  - Fixed: `proposal_html` calls `_is_open`; the ledger names Benjamini–Hochberg from
    `ADJUSTMENTS`; `_cell_html` takes numpy's scalars, with a comment on why it is not the
    charts module's `_data_table_of` (one value at a time against whole columns); the double
    build over 10 MiB says the first only measures; the size warning promises only what the
    Citation check holds (each cited graph and table is a file in `packet/`); the quoted-mention allowance has a test
    (`why-no-significant` in the appendix); the raw view beside the transformed one is
    `charts_distributions.raw_and_transformed_chart` through `figure_html`, with a test that it
    passes every check (two zero lines); a lead part for 46's timeline and 47's graph is
    `report_page(opening=...)`, placed atop the Summary before its claims; CSS pieces are
    written once (build 24's note); the standards section says a Predictor is linked wherever
    the Report lists it.
  - Answered, not changed here: `run_plan._counted`, `units._counted` and `segments._plural`
    repeat `wording.count_of`, but those files are other tickets' (a hand-on below). Section
    tuples, `_listed` and the second HTML tree reader in `report_checks.py` stay: each is read
    in one place. A test that every Workflow's Report calls `report_page` belongs to 44-47.
- **From build 38, the beginner reader (report from its run, kept in this session's notes):**
  - Done: the open Proposal's call is pasteable, with `reason="..."` where its warning needs
    one and "reject" only for a refused one; a warning reads "Warning: ..."; assumptions read
    "name (held)" / "name (did not hold)"; the greyed sentence says what greyed means and not
    to rest a conclusion on it; an estimate equal to the standardized effect shows once; the
    Proposal line reads "for cols (change: k = v)"; a bulk Decision reads "Accepted in bulk,
    by run.accept_all(), on ..."; the Primary/Exploratory legend says "declared in it" and
    where to confirm; the open-Proposals notice links each open one; the Summary flags a
    Confirmation part opened more than once; the mixed-Predictors sentence says the
    coefficients can't be compared by size; the Lineage, rows-dropped, samples, header and
    ledger sentences were reworded.
  - Left, for the user: (1) the glossary says "Only declared hypotheses can be primary"
    (CONTEXT.md, Declared hypothesis) but also "Findings that answer the Objective are
    primary" (Relationships); the legend follows both, and which holds is the user's call.
    (2) `Claim` has no field for the test that ran instead when an assumption failed (v1-13
    Q51), nor for what a failed assumption affects. (3) The holm and benjamini-hochberg guide
    entries say the Report shows the raw and adjusted p-value beside the effect; `Claim` has
    no p-value, so they show only in the Test ledger: change the entries or add the field.
    (4) Whether a Report's claims were computed with or without an open Proposal's change is
    not said.

## Answer

Built `eda_helper/report.py`, the Report's shell, `tests/toolbox/report_checks.py`, the checks
any Report's HTML passes (`problems_in_report(report_file, *, is_effects)` runs them all with
`page.problems_in_page` and the offline policy), `wording.count_of` and its recurring-task row,
and the "Reports are honest" section of `docs/agents/standards.md`.

Shown by 41 tests in `tests/toolbox/test_report.py` (every check passes on a Report built
from synthetic step results, each fails on its planted breach, and the rest hold what the
shell shows) and 4 more in `test_wording.py`, and by a real-browser check of the rendered
Report: the chip hover preview shows and hides, Predictor and guide links open their closed
sections and land on them, an open Proposal's link lands, and a phone-width page has no
sideways scroll.

The interface 44-47 fill: `links = links_of(inputs, predictors)`; parts `claim_html`,
`claims_html`, `figure_html(chart)`, `artifact_table_html`, `table_html`, `proposal_html(p,
decision_of(p.id, inputs), links)`, `how_computed`, `model_predictors_html`,
`calendar_effect_sentence`, `predictor_link`, `guide_link`, `citation_chips`; sections from
`target_sections([(target, body)])` plus their own; then `report_page(title=, inputs=,
links=, sections=, lineage=, method_entries=, rows_dropped=, data_names=, css=, opening=)`,
which adds the Summary, Lineage, what the run read, run times, the Test ledger and the
Methods appendix. Each Report's test calls `report_checks.problems_in_report`.

## For other tickets

- **37 / 31 / 28 (run_plan, units, segments) and 24/23 (charts):** `run_plan._counted`,
  `units._counted`, `segments._plural`, `charts_findings._units_text` and 23's `_rows_text`
  should call `wording.count_of`.
- **page.py's owner:** one table writer in `page` should replace
  `charts_distributions._data_table_of` and `report.table_html`; the guide entries' CSS
  (`.facts`, `.level`) lives in `tools/build_guide.py`, so the Report's appendix shows them
  unstyled: move it to `page.py`; `content-visibility:auto` on `article>section` in BASE_CSS
  breaks links into closed `<details>` (the Report overrides it for #lineage and #methods).
- **artifacts:** an `artifacts.packet_path_of` should replace `report.packet_files_of`'s copy
  of the Data packet's naming rule.
- **45-47:** build `method_entries` from the suite tables' `guide_entry`; a method missing
  from it shows unlinked and fails the checks. 46's timeline and 47's graph go in `opening`.
  Pass each graph module's `CSS` whole; the shell writes each piece once.
- **44:** Lineage evidence from the prepare run's own packet shows as plain id text, since
  only this run's Artifacts are linked.
- **54:** holds G9's 5 MB budget for the example Study; the shell only warns over 10 MiB.

## Comments

- Cleanup sweep, commit 0280d7a: \`segments._plural\`, \`units._counted\`, \`run_plan._counted\` and \`charts_findings._units_text\` call \`wording.count_of\`; \`page.data_table\` replaces \`report.table_html\` and the charts' data table (Report tables now show six significant figures, as the graphs' do, and a hyphen minus); \`page.py\` lost \`content-visibility\` (and the Report's override) and holds \`.facts\` and \`.level\`; \`artifacts.packet_path_of\` replaced \`report.packet_files_of\`; \`guide.html\` was rebuilt.

- **From build 44 (prepare Report, `6dc2183`):**
  - In a prepare Report the Summary's paragraph on Primary, Exploratory and greyed claims
    comes before "This run makes no claim.", which is then said twice.
  - A reason ending in "." gets a second period.
  - The run-times caption says "for each Target" in a Report with none.
  - The Methods appendix reads "Source checked: no." and "Black Belt An Idea".
  - The Lineage table's "Predictor" heading covers `part` and `split_left_out`.
  - `links_of` needs the Clean dataset's columns before the links exist, so the Report reads
    the profile once on its own.

- **From build 47 (effects Report, `84de1ae`):**
  `proposal_html` writes "for  (change:" when `columns` is empty;
  "4 Proposals still open, waiting for its Decision" (grammar, and it counts Proposals no step
  waits on); the Primary/Exploratory sentence should say no hypothesis was declared; the
  Summary's claims don't name their graph.

- **From build 46 (periods Report, `09b0f43`):**
  `figure_html` links `graph:` packet files the runner never writes;
  the Run plan's acceptance reason reads "because The groups below the floors are expected.."
  (the sweep may fix it).

- **Done in cleanup sweep 2 (`95f09aa`):** the claims legend only with claims, no doubled period, no "for each Target" without one, `lineage_of_what`; a Proposal with no column and the open notice's grammar (`2536f5a`). "because The ..." and the appendix's guide lines are left.

- **Done in the fix wave (`8e0054e`):** a Decision's reason reads ". The reason given: ...", not "because The ...".
