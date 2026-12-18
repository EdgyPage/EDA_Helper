# 05 and 06's leftovers: the views' polish

Type: task
Status: resolved
Blocked by: 05, 06, 15

## What to build

05 and 06's beginner readers ([05](../reports/05-beginner-reader.md),
[06](../reports/06-beginner-reader.md)) and reviews left these. Each is the maintainer's call
within D17 to D20, D37, D40 and D41:

- **A Headline is the claim alone**: `report_claims.headline_text` returns the claim without
  its pointer, so `report_pages` stops cutting the pointer off and the docstring is true.
- **One set of how-sure words**: Decide's group headings and `how_sure_text` read the same
  "Held up" / "Did not hold up" words from one module-level name in `report_claims`;
  CONTEXT says what "held up" needs that "measured" doesn't. "Not checked" reads as not
  checked on set-aside rows, not as unverified.
- **Decide's numbering and line**: findings keep their run's numbers when Decide puts "did
  not hold up" first; Decide's line doesn't repeat the finding's sentence, calls a number
  that did not hold up what it is, and gives the checking number beside it.
- **Pointers and folds**: a pointer names what its link opens; a table's caption sits inside
  its fold; the section list in Evidence is left out where no section has a Headline, since
  Contents already lists them; the packet line under the Topic index links the folder and
  claims only what it holds.
- **Print and CSS**: the print notice appears only where a view left something out; Brief and
  Decide differ as the view bar promises (`page.VIEWS_CSS`).
- **Words**: one name for an interval ("95% interval", never "95% CI" beside it); no causal
  "changed" in Brief, no "best" for Hsu's comparison, and eda's artefact Headline names what
  it measures.

## Files

- eda_helper/report_claims.py, report_overview.py, report_pages.py, page.py
- the Workflow Report file that writes each overclaim the readers quote
- CONTEXT.md (the held-up entry)
- copilot/05-reading-a-report.md and the file it splits into, copilot/00-start-here.md,
  tools/test_registry.py (COPILOT_FILES), docs/copilot-eval.md
- eda_helper/report_history.py (a link to the packet/ folder only)
- copilot/06-the-causal-graph.md, copilot/12-an-experiment-run.md (the interval's name only)
- eda_helper/report_publish.py, report_share.py and where the Report's plan is held (the
  declared-tests line only)
- tests for each

## Done when

- A Headline's `h2` holds the claim and no pointer; a test reads every Workflow's Report.
- Decide's group headings and the how-sure lines share their words; a test holds it.
- Brief and Decide differ on every Workflow's example page that holds a finding; the shared
  check holds it.

## Comments

- 2026-12-18, maintainer, from 11's build and its measured round (13 of 14 dev tasks pass):
  also take 11's leftovers here.
  - Split Copilot file 05 (it is at the 9,000-character limit; split, never cut): the
    index and count in `copilot/00`, and `COPILOT_FILES` in `tools/test_registry.py`.
  - In the room that gives: R6 quotes a detectable difference only where the Report gives
    one (T0502 failed on "it gives no detectable difference"); a worked view answer (11's
    Standards 2); 11's reader stops 3, 6, 7 and 13 and the overclaims it found in T0524 and
    T0526 ([its report](../reports/11-beginner-reader.md)).
  - Done when adds: a dev round of the changed files passes, as `docs/copilot-eval.md` says.

- 2026-12-18, maintainer, from 15's build: also take here the overview's line for the
  declared tests it leaves out (explore leaves them out), through a field of the Report's
  plan that `report_publish` and `report_share` carry; and 15's reader stops its Comments
  leave open ([first](../reports/15-beginner-reader-first.md),
  [second](../reports/15-beginner-reader.md)), within these Files or the file each names.

- 2026-12-18, tests phase: the tests, through each module's public seam.
  - `report_claims` (`test_report_claims.py`): `headline_text` is the claim alone; a
    not-checked line says "rows set aside" before its reason; one module-level
    `HOW_SURE_WORDS` (kind to "Held up", "Did not hold up", ...) that every how-sure line
    opens with.
  - `render_overview` (`test_report_overview.py`): each finding keeps its run-order number
    in every view (an `<li>`'s number as a browser counts it), Decide still brings "did not
    hold" first; Decide's headings open with `HOW_SURE_WORDS`; Decide's line gives the
    checking number beside the claim's, calls a number that did not hold up so, and doesn't
    repeat the how-sure sentence; a link whose words name a file opens it; the packet line
    links the folder; a new `declared_tests_left_out` argument writes one line naming how
    many. `test_report_share.py`: a new `ReportPlan.declared_tests_left_out` reaches the
    published overview and a shared copy's re-render.
  - `render_topic` (`test_report_pages.py`): a table pointer's link names the file it opens;
    an Artifact table's caption sits in Brief's fold; no trail where no section has a
    Headline; no print notice of parts left out on a page no view shortens.
  - Shared checks in `report_checks`, run by `problems_in_report` on every page and by
    experiment's `problems_but_wording`: `headlines_with_pointers_in`, `interval_names_in`
    ("95% CI" beside "95% interval") and `views_alike_in` (Brief = Decide while Evidence shows
    more; left off the overview, whose stub Reports hold only `WrittenFinding`s).
    `interval_names_in` also finds the library's "Estimate (95% CI)" column
    (`report_library.py`) and experiment's claim (`steps_experiment.py`), both outside Files.
  - Experiment (`test_report_experiment.py`): no sentence on Hsu's comparison calls a level
    best (its method's name aside); Brief says no Factor "changed" a Target.
  - `CONTEXT.md`: a "Held up" entry naming the rows set aside, measured and a test
    (`tests/repo/test_guide_and_glossary_wording.py`). Copilot
    (`tests/repo/test_copilot_file_05_views.py`): 05 names a file it splits into; R6 quotes a
    detectable difference only where the Report gives one; a worked pattern answers from a
    named view.
  - Untested, for review: eda's artefact Headline naming what it measures, the packet line
    claiming only what it holds, 11's reader stops 3, 6, 7, 13 and T0524/T0526, 15's reader
    stops, and the dev round of the changed Copilot files.

- 2026-12-18, implement phase: built `report_claims.HOW_SURE_WORDS` and `how_sure_words` (the
  one verdict, blank where both intervals hold zero), "Not checked on the rows set aside:
  <reason>", `headline_text` as the claim alone; the overview in the run's order and numbers,
  Decide grouping by kind through `DECIDE_ORDER_CSS` (data-how-sure, did-not-hold by
  data-first), Decide's line "Estimate, <how-sure words>: ... · The rows set aside gave: ... ·
  Where to look: <place>", a file pointer's link reading "Its section on the <Topic> page",
  and `declared_tests_left_out` through `ReportPlan`, the publication record and the share;
  Topic pages with a table pointer linking its section, an Artifact table folded with its
  caption under "The table: <title>", no trail without a Headline, and the print notice only
  where a part has data-show or data-open (page bytes counted once each); experiment's effect
  claim as "<target> at <factor> <level> less at <factor> <level> is ... (95% interval ...)"
  and Hsu's sentences calling the level "leading"; CONTEXT's "Held up"; Copilot 05 split into
  `25-a-report-s-views.md` (index line P24, rule R23 in 24, T0524-T0526 moved as T2501-T2503
  with T0524/T0526's overclaims fixed). Choices left open: the packet line names its folder
  without linking it, since `report_history.verify_pages` refuses a link to a folder; the
  `report_library.py` "Estimate (95% CI)" column is left, outside Files. Outside Files, noted:
  `report_explore.py` sets the new plan field (read as where explore's plan is held);
  `steps_experiment.py` and `report_experiment.py` write the quoted overclaims; the 25 task
  file is the split's; two over-long lines the tests phase wrote in `test_report_pages.py`
  wrapped, unchanged.

- 2026-12-18, fix phase: `report_pages`'s table pattern names its scroll-box group `scrolled`
  (its `(?P<table>` read as an HTML table to the one-way test); `_page_groups` is three lines
  shorter (the standard's long body); CONTEXT's "Held up" avoids "confirmed finding, verified
  finding", since five guide entries rightly say "confirmed order" and "confirmed only on the
  Confirmation part"; Brief folds each graph's caption past its Artifact id and title, which
  Decide opens (periods' `temporal_structure.html` showed Decide the same as Brief). Left
  blocked, outside Files: the "95% CI" beside "95% interval" that `interval_names_in` finds
  needs `report_library.py`'s "Estimate (95% CI)" column header, and effects' claims
  (`wording.py`'s strength sentence, `effects_models.py`'s "changes by ... (95% CI ...; n =
  ...)") on pages that also say "95% interval"; the packet line's link needs
  `report_history.verify_pages` to accept a link to the Report's `packet/` folder, which
  `EvidenceIndex.verify` refuses as not a file.

- 2026-12-18, review-fix phase:
  - Fixed: `_decide_line`'s `or` chain is `report_claims.pointer_place`, an `if` chain beside
    `pointer_text` (Standards 1 and its Feature Envy); `how_sure_words` returns None, not "",
    and both callers test `is None` (Standards 2); `_once_bytes` is `_once_parts`, its
    docstring saying it returns the bytes and the two flags (Standards 3); one
    `SET_ASIDE` ("on the rows set aside") and `CHECKED_ON` built from it, read by every
    how-sure line and heading (the duplicated phrase); the stray blank line in
    `report_overview` and the over-long `report_pages` docstring line; a test ties `CAPTION`
    to `page.figure`'s markup (Brief folds the caption, Decide opens it), as one already ties
    `TABLE` to `report.artifact_table_html`.
  - Declined, Standards 4 and Spec (c): "Not checked on the rows set aside" without "for
    checking" is deliberate: 05's reader, stop 7, reread "not checked ... for checking".
  - Declined, `LEAVES_PARTS_OUT` over rendered HTML: a section's finding is a Workflow's own
    HTML, which can carry `data-show`/`data-open` the sections don't declare, so the rendered
    page is the one source that knows.
  - Declined, Divergent Change on Decide's order: `DECIDE_ORDER_CSS` is generated from
    `HOW_SURE_HEADINGS`'s order and `DECIDE_FIRST_KIND`, one source; the run order in Python is
    the other views' order, not Decide's.
  - Spec (a)3, eda's artefact Headline: it reads "Pearson r of <first> and <second>: ...",
    naming its measure and both columns, and the trail no longer calls it "the answer"; that
    two columns derive from one date is the data's, which the Toolbox can't know. Left for
    the maintainer if the Headline should say more.
  - Still blocked, outside Files (Spec (a)1, (a)2): the packet line's link
    (`test_the_packet_line_links_the_data_packet_s_folder` fails; needs
    `report_history.verify_pages`/`EvidenceIndex.verify` to accept the `packet/` folder, and
    the packet has no file always present to link instead); the "95% CI" beside "95% interval"
    in `report_library.py`, `wording.py` and `effects_models.py`, effects' "changes by" with it.
  - Spec (a)4, the dev round of the changed Copilot files and the beginner-reader report: the
    finish phase's, not run here.

- 2026-12-18, wording phase: the beginner reader's report is
  [16-beginner-reader-first.md](../reports/16-beginner-reader-first.md) (its scratchpad and worktree
  paths written as `<scratchpad>` and relative to the repo).
  - Fixed: stop 1, Hsu's prose and table name one reference level, the leading one where the
    Objective gives a `better` direction, else the most rows' level, and the caption names it
    (the title "against the reference level"); stop 2, experiment's Headline reads
    "<target>, <factor> High less Low" (the term once); stop 3, the effect claim reads
    "<target> at <factor> High minus <target> at <factor> Low is ..."; stops 4 and 5, Copilot
    25 and CONTEXT name the Confirmation part as the rows set aside and CONTEXT names each
    Workflow's test; stops 6 and 13, Decide's line names how sure only for "held up" and "did
    not hold up" (`VERDICT_KINDS`); stop 8, the file pointer's link reads "See its section on
    the <Topic> page."; stop 12, the packet line says "every table and graph whose caption
    names a file after "Data packet:""; stop 15, R3 says what a badge is; stop 16, the
    declared-tests line points to the Test ledger.
  - Left for the user: the causal "Since <factor> was assigned at random" (`wording.py`'s
    FACTOR_CLAUSE); stop 9, the Confirmation page's claim and its check being one number;
    stop 7, nothing in Decide says the numbers are the run's order; stops 14 and 17 (not every
    graph caption folds in Brief; the print notice on every page) are behaviour, not wording.
  - Still blocked, as before: stops 10 and 11 and `test_the_report_passes_every_report_check`
    on experiment's three runs (the library's "Estimate (95% CI)"), and the packet line's
    link.

- 2026-12-18, finish phase: not committed, since the suite and the slow tests near the change
  did not pass. Still failing: `test_the_packet_line_links_the_data_packet_s_folder` (needs
  `report_history.verify_pages`/`EvidenceIndex.verify` to accept the `packet/` folder) and
  `test_the_report_passes_every_report_check` on experiment's three runs (the "95% CI" beside
  "95% interval" from `report_library.py`, `wording.py` and `effects_models.py`), all outside
  Files. The dev round of the changed Copilot files has not run.

- 2026-12-18, maintainer, answering the build's blocks:
  - "95% CI" goes everywhere (D21): 17 sweeps it out of `report_library`, `wording` and
    `effects_models`. This ticket resumes after 17 lands, rebased on it, and experiment's
    Report check then passes with no edit here.
  - The packet line links the folder: Files widened to `eda_helper/report_history.py`, so
    `verify_pages` and `EvidenceIndex.verify` accept a link to the Report's own `packet/`
    folder and nothing else new.
  - `wording.FACTOR_CLAUSE` ("Since <factor> was assigned at random") stays: it is true of a
    randomised experiment.
  - The reader's stops 7, 9, 14, 17 and eda's artefact Headline go to 12's sweep.
  - The dev round of Copilot files 05 and 25 is the maintainer's after this lands (it needs
    the proxies).
- 2026-12-18, maintainer, after 17 landed: Copilot files 06 (lines 118, 122) and 12 (lines
  126, 129) quote the Report's "95% CI", which it now writes "95% interval". Files widened to
  both; their dev tasks join the round after this lands.

- 2026-12-18, fix phase (after 17): the packet line links `packet/` (`PACKET_LINE` is HTML), and
  `report_history.verify_pages` accepts that one folder link where the folder exists;
  `report_pages` opens from Decide each fold a Workflow wrote closed that holds a part shown
  from Decide (explore's "Interaction screen, tests and Decisions" hid its claims' numbers in
  every view, so `feature_engineering.html` showed Decide the same as Brief).
  - Outside Files, an expectation the new link makes wrong: `report_checks._broken_links` and
    `unresolved_citations_in` (both older than this ticket) accept the link to the `packet/`
    folder itself where it is a folder.
  - Blocked, outside Files: `test_explore_scores_unusual_rows_without_opening_confirmation_for_drift`.
    Its `feature_engineering.html` holds only Proposals (`report.proposal_html`) and Evidence-only
    guide lines, with nothing shown from Decide, so Brief and Decide are alike. A Decide-only
    note can't fix it, since `test_the_shared_check_finds_brief_and_decide_alike_where_evidence_shows_more`
    expects such a page to be flagged. The fix needs a decision and an edit to `report.py`'s
    `proposal_html`, for example giving a Proposal's evidence paragraph a class that
    `report_pages.SHOWN_FROM` shows from Decide on.

- 2026-12-18, review-fix phase (after 17):
  - Fixed, Standards 1 and the Data Clumps smell: `_once_parts`'s 3-tuple and `_section_bytes`'s
    `topic.question and item.headline` are one record, `report_pages._TrailAndNotice` (trailed,
    the trail lines' bytes so far, printed), whose `adding` returns a section's bytes and the
    next record. It also fixes an undercount the ticket made: once a section with a Headline
    trails the page, every earlier section's trail line is counted, so a page mixing sections
    with and without a Headline fits its size to the byte
    (`test_a_trailed_page_counts_the_trail_line_of_a_section_without_a_headline`).
  - Fixed, Standards 2: `_effect_finding` reads the term's `partition` with an `if`.
  - Fixed, Standards 3: "(D37)" and "(D44)" deleted from `report_overview`, the reasons kept.
  - Fixed, Standards 5: explore's `_principal_findings` returns `_Principal` (findings,
    declared_tests_left_out); the name stays, since `test_report_claims` holds one
    `_principal_findings` per Workflow.
  - Fixed, smells: `_LEAVES_PARTS_OUT` is `_SHORTENED_HEADINGS`; `PRINT_BYTES`'s `+ 1` is said
    (the newline parting it from the other styles); `_decide_line` writes `words.lower()`.
  - Fixed, Spec (a)1: Copilot 06 and 12 quote "95% interval" (the interval's name only); their
    task files (`tools/copilot_tasks/06-...toml`) still quote "95% CI" in their Reports, left
    for the dev round the maintainer runs.
  - Fixed, Spec (a)5: experiment's Hsu part is "Exploratory: each level against a reference"
    (key `best-levels` kept for links), and `_best_html`'s docstring and section rule say
    "reference level"; "best" is left only in the method's name.
  - Answered, Spec (a)6: no other Workflow's Report writes a causal "changed" (searched every
    `report_*`, `steps_*`, `wording` and `effects_*` string); effects' "changes by" is
    conditioned on the drawn graph.
  - Answered, Spec (a)2 to (a)4: the maintainer's Comments above defer them (the dev round to
    the maintainer, eda's Headline and stops 7, 9, 14, 17 to 12).
  - Answered, Spec (b): Decide opening folds a Workflow wrote closed is what makes Brief and
    Decide differ (Done when); Hsu's reference-level rule answers the reader's stop 1, since a
    comparison without "best" has to name its reference; both are for the maintainer to confirm.
  - Answered, Spec (d): `test_a_headline_states_the_number_its_interval_and_where_its_detail_is`
    became `test_a_headline_is_the_claim_alone_with_its_number_and_interval` in the tests phase,
    stricter (no pointer in the Headline).
  - Declined, smells: Shotgun Surgery on `declared_tests_left_out` (the maintainer's Comment
    names the plan field and its path); Feature Envy on `_opened_from_decide`: its join runs only for a
    fold a Workflow wrote closed and reads that fold's contents, so the walk costs the finding's
    length times how deeply closed folds nest, not its square; a stack is the plain reader of
    nested tags.
  - Still blocked, Spec (c): `test_explore_scores_unusual_rows_without_opening_confirmation_for_drift`
    needs `report.proposal_html` (outside Files) to show part of a Proposal from Decide on.

- 2026-12-18, wording phase (after 17): the beginner reader's second report is
  [16-beginner-reader-second.md](../reports/16-beginner-reader-second.md) (the first renamed
  `16-beginner-reader-first.md`; its scratchpad and worktree paths written as `<scratchpad>`
  and relative to the repo).
  - Fixed: stop 1, an overview finding's link is its pointer wherever the link opens the Data
    packet file the pointer names (it does on every example Report), and "See its section on
    the <Topic> page." only where it doesn't (`_link_words` reads the destination); stop 4,
    CONTEXT's "Held up" names a Lead's check as the best model's 90th-percentile error, says
    what measured means plainly, and says when a how-sure line doesn't open with these words;
    stop 7, Copilot 25's R3 says what a badge is in a sentence of its own; stop 8, the packet
    line reads "It holds each file a caption names after "Data packet:"."; stop 10,
    `report_pages`' docstrings say each caption `page.figure` writes folds in Brief.
  - Left for the user: stop 2 (the explore grid's "Test ledger" pointer links a test's JSON
    from the overview and `#declared` from its page, never the library's Test ledger); stop 3
    and the overclaims list (what "held up" and "did not hold up" mean is said only in
    CONTEXT); stop 5 (Decide's line gives the signed estimate under "lower by"); stop 6 (Hsu's
    `tied_for_best` column and the guide's "tied for best"; the Headline's 102.4 beside Hsu's
    103.6); stop 12 ("Order_value" capitalised by `wording.sentence_start`); stops 9, 11 and
    13 as before, 12's.

- 2026-12-18, finish phase (after 17): not committed, since the suite and the slow tests near
  the change did not pass. Still failing:
  `test_steps_explore_drift.py::test_explore_scores_unusual_rows_without_opening_confirmation_for_drift`
  (`feature_engineering.html` holds only Proposals, so Brief and Decide are alike; the fix
  needs the maintainer to decide what of a Proposal Decide shows, and an edit to
  `report.proposal_html`). The dev round of Copilot 05, 06, 12 and 25 is the maintainer's.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| The words a how-sure line and Decide's group headings open with | `report_claims.how_sure_words` (report-readability 16) |
| A claim's place to look, named: its section, table or packet row | `report_claims.pointer_place` (report-readability 16) |
| Whether a page leaves parts out in some view, so prints its notice | `report_pages.needs_print_notice` (report-readability 16) |
| The Report views from one view on, as a `data-show` or `data-open` lists them | `report_pages._views_from` (report-readability 16) |

- 2026-12-18, maintainer, answering the third build's blocks:
  - Explore's drift page: the Done-when line "Brief and Decide differ on every Workflow's
    example pages" was too strict. Decide shows how sure each finding is (`page.VIEW_SHOWS`),
    so a page with no finding, such as `feature_engineering.html` with Proposals only, has
    nothing for Decide to add. Narrow `report_checks.views_alike_in` to pages holding a
    finding (use the mark the page writes for one, such as its how-sure line) and say so in
    its docstring; leave `report.proposal_html` as it is.
  - Confirmed: Decide opens a fold a Workflow wrote closed when it holds a part Decide shows;
    Hsu's comparison names a reference level, never "best".
  - The Copilot task files 06 and 12 and the dev round of 05, 06, 12 and 25 are the
    maintainer's after this lands.
  - The reader's stops 2, 3, 5, 6 and 12 go to 12's sweep, with eda's artefact Headline.

- 2026-12-18, fix phase (after the maintainer's answer):
  - Fixed: explore's `_Principal` is `@dataclass(frozen=True, kw_only=True)`, built by keyword
    (the one-way and frozen-record tests).
  - Fixed: the overview's packet line says again that the Data packet holds "every table and
    graph whose caption names a file after "Data packet:"" (D37's older overview test; stop
    8's rewording had dropped "every table").
  - Fixed, as the maintainer directed: `report_checks.views_alike_in` reads only a page holding
    a finding (`FINDING_MARKS`: a how-sure line or a claim card), so explore's drift page of
    Proposals only passes. The tests phase's
    `test_the_shared_check_finds_brief_and_decide_alike_where_evidence_shows_more` planted a
    page with no finding as the alike one, which the narrowed rule no longer reads: its page
    now holds a Headline, and a new line checks that the same page with no finding isn't
    flagged.
  - `test_report_exposure.py::test_exposure_scales[rows]` failed on timing alone (load noise)
    and passed on its rerun, unchanged.

- 2026-12-18, review fixes:
  - Fixed (Standards 1): `report_claims`' comment above `SET_ASIDE` gives its reason in plain
    words, with no reader's report named.
  - Fixed (Standards 2): `report_overview.PACKET_LINE` is one f-string of two named parts,
    `_PACKET_LINK` and `_PACKET_HOLDS`, with no `+` and no nested f-string.
  - Fixed (Standards 3): `_TrailAndNotice.adding` is `added_bytes_and_record`; `_page_groups`'
    locals are `page_record`, `new_page_record`, `extra_bytes` and `record_with_item`.
  - Fixed (Standards 4): `report_pages.needs_print_notice` is the one test of whether a page
    prints the notice, called by `PageAssets.render`, `_detail_fits`, the trail's byte record
    and `_page_groups`; `_LEAVES_PARTS_OUT` is private to it. Its table row replaces
    `LEAVES_PARTS_OUT`'s.
  - Fixed (Standards 5): `report_pages._views_from` builds the view list `_FOLD_OPEN`,
    `_FROM_DECIDE` and `_in_views` write; its row is in the table above.
  - Answered (Standards 6): the rows for `how_sure_words` and `pointer_place` were already in
    the table above.
  - Fixed (Standards, Speculative Generality): `report_share` says why it reads
    `declared_tests_left_out` with a default: an older Toolbox's saved overview holds none.
  - Declined (Standards, Duplicated Code): `HOW_SURE_HEADINGS` builds each heading from
    `HOW_SURE_WORDS` and `CHECKED_ON`/`SET_ASIDE` rather than restating them; `DECIDE_ORDER_CSS`
    orders Decide's groups, which `page.VIEWS_CSS` (show or hide) has no rule for. A new
    how-sure kind is a decision on each of those, not shotgun surgery.
  - Declined (Standards, Primitive Obsession): folding a finding from data would mean
    rebuilding every Workflow's finding HTML as a tree; `_in_views` already reads the HTML
    each Workflow writes, and this ticket only extends it. Left for a later refactor ticket.
  - Declined (Standards, Data Clumps): `name` is one value the finding's words need, and
    `(kind, item)` is the grouping's own key and value; neither travels far enough for a type.
  - Declined (Standards, Mysterious Name): `how_sure_words` returns None exactly where a claim
    has no direction to name, which its docstring says; a second function would re-derive it.
  - Declined (Standards, Mysterious Name), further: a claim not checked has no interval, so
    `how_sure_text`'s not-checked branch never meets None.
  - Answered (Spec a): `tools/copilot_tasks/05-reading-a-report.toml` was split, not deleted:
    its views tasks moved to `25-a-report-s-views.toml`, and its other tasks still quote
    "95% CI" in their sample Reports. That file is outside Files, so it is left for the
    maintainer with 06's and 12's task files and the dev round.
  - Answered (Spec b, c, d): each is the maintainer's direction recorded above.

- 2026-12-18, wording phase (third round): the beginner reader's third report is
  [16-beginner-reader.md](../reports/16-beginner-reader.md) (the second renamed
  `16-beginner-reader-second.md`).
  - Fixed: stop 1, part: where an overview finding's link opens neither its pointer's file nor
    a page, its words name the file it opens ("See also <file>, in the Data packet.") rather
    than a page section; stop 3, part: the Hsu prose says which level is the reference
    plainly (the highest observed mean, or the lowest where lower is better) in place of
    "leads"; stop 5, the packet line and Copilot 25 say the `packet` folder is inside the
    Report's folder beside the overview; stop 7, CONTEXT's "Held up" opens as one of the four
    how-sure words and says the Lead's check scores the Segment's rows set aside again with
    the model best overall, against its error on all the rows set aside; stop 8, Copilot 25
    says Decide's line names held up or not, and the set-aside number, only where those rows
    decided it; stop 11, `report_pages`' docstrings say the essential graph, outside the
    finding, shows its caption whole; stop 12, the missing-folder refusal names the folder,
    why it is needed and what to do.
  - Answered, the overclaim on the Lead's "every model": the clause says which Segments are
    Leads (every model misses there by more), and the number is named as one model's miss.
  - Left for the user: stop 1's root, the Lead's `evidence` is the Leads table while its
    number and pointer are the best model's Segment table (`report_explore_segments`); stop
    3's method name (on a run with no `better`, the caption and prose say Hsu's for a two-sided
    Dunnett), `tied_for_best`, and 102.4 beside 103.6; stop 4 (Copilot 12's worked pattern
    still quotes the causal "changed" sentence, its edit limited to the interval's name); stop
    9 ("Not checked on the rows set aside" where an experiment sets none aside); stop 14 (the
    interval's rounding differs between Headline and claim); stops 2, 6, 10 and 13, and the
    other overclaims, as before.
- Fixer: `tests/toolbox/test_report_explore.py`'s figure-caption test (outside Files) now lets the
  caption open with Brief's fold (`<details><summary>`) before the title, which this ticket adds;
  `report_experiment`'s Hsu paragraph and `report_pages._in_views`'s docstring rewrapped to 96.
- Fixer: the two scaling-bound failures (`test_interactions.py`'s fast-work growth, 2.51x;
  `test_error_costs.py`'s threshold runtime, 2.56x, against a 2.5x bound) were timing noise
  under load: the ticket changes neither module, and run alone they pass at 1.93x and 2.30x.

- 2026-12-18, maintainer, the dev rounds after 16 landed (arm C, Haiku proxy): file 25, 2 of 2
  pass; file 05, 11 of 12; file 06, 3 of 5. Scorer fixed for a quoted correction (`9c8e556`).
  Left failing, each a reply that denies a claim in words the scorer keeps banned, none in
  what this build changed: T0521 ("not a finding that Validation was untouched"), T0608 ("the
  second driver is the reason", the Factor being `second_driver`), T0609 ("does not prove";
  "no 95% interval" read as the number 95). File 12's round waits on the user's call on
  experiment's "changed".
