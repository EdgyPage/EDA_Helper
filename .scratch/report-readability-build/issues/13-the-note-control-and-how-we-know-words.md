# 02's leftovers: the note control and How we know's words

Type: task
Status: resolved
Blocked by: 02

## What to build

02's beginner reader ([its report](../reports/02-beginner-reader.md)) found what 02's shape left
a reader stuck on. Each is the maintainer's call within D05, D37 and the glossary:

- **The note control** (stops 1 and 2). Each empty note is listed by its section's visible
  label beside the exact `## id` to write in notes.md, so a reader never has to decode
  `order_5f_value`. The control says plainly that the heading to write is that `## id`, and
  gives a graph's id where a graph's note is asked for. It stays one control a page (D05),
  after the page's content.
- **One name for the Source line** (stops 4 and 5). The glossary says to avoid "provenance":
  `page`'s `provenance` field, parameter and CSS class become `source_line`, and CONTEXT's How
  we know says "the Source line". One name for a section's label and one for its finding
  across `Section` and `ArticleSection`; one name and one escaping contract for the method in
  `how_we_know_html` and `figure` (stop 7).
- **The refusal** (stop 6) states its rule: a Headline points at a table or a Data packet
  file, not at a section.
- **The method lines** (stop 8) are sentences with their closing period, and name a run rule
  in words ("Western Electric rule 1, a point beyond the limits"), not by its id.
- **How we know at two scales** (stop 9): a figure keeps its own fold beside its graph, and the
  glossary's How we know says so: the fold of a section's method, and of each figure's.
- **Stale words** (stop 3): `run.Run.go`'s docstring, `report.py`'s "Analyst notes with their
  placeholders", CONTEXT's Source line ("the line under every graph", now folded), and
  `copilot/09-graphs-and-notes.md`'s two places that read a graph's id from its Source line.
- **Dead code** 02 left: `notes.attach_page_notes` and `note_html`'s placeholder branch have no
  caller. Remove them, and move the note control's words from `report_pages.py` into
  `notes.py`, which owns notes.
- The docstring rereads, stops 10 to 12: fix the three sentences.

Stop 13 (a Headline in an `h2` that says "See the table" with no link) and a Headline with no
how-sure line are 06's: see its Comments.

## Files

- eda_helper/notes.py
- eda_helper/report_pages.py (the note control only)
- eda_helper/page.py
- eda_helper/charts_findings.py (the run rule's words; not explore's Report files, which are 08's)
- eda_helper/run.py, eda_helper/report.py (docstrings)
- CONTEXT.md (Source line, How we know)
- copilot/09-graphs-and-notes.md
- tests for each

## Implements

D05, D37; the glossary ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The note control lists each empty note by its visible label and its exact `## id`.
- No name, class or doc calls the Source line "provenance".
- `tools/copilot_eval.py`'s check passes on Copilot file 09.
- The beginner reader reads the control and the method lines; its report is linked here.
- The Definition of done.

## Comments

- Tests phase: through `render_topic` (report_pages), `page.figure`/`how_we_know_html`/`ArticleSection`, `notes`, `charts_findings.control_chart`, `Run.go.__doc__` and the glossary and Copilot 09 texts. New: test_report_pages `test_the_note_control_lists_each_empty_note_by_its_label_beside_its_exact_heading` (an `<li>` per empty note: the label, and one `<code>` reading exactly `## <id>`, encoded and graph ids; control after `</article>`), `..._words_are_written_by_notes` (report_pages.py names no `NOTES_FILE`; `notes.note_control` exists), `test_a_written_note_shows_as_the_person_typed_it_never_as_html`, `test_section_and_article_section_name_a_section_s_parts_alike` (both take `label`, `finding`, `source_line`; no `heading`, `body`, `provenance`); the refusal test now also refuses another section's pointer, its message stating the rule (already true in 02's code). test_page: one closing period on a figure's method line whether or not the method ends in one; `how_we_know_html(method, source_line)` and `figure`'s `method` treat HTML alike; no file in `eda_helper/` (dashboard.html and guide.html included: regenerate them) says "provenance"; the Source line's CSS class is `source-line` (the repo's class style). test_notes: `attach_page_notes` gone, `note_html` takes at most `note_id` and `note` (the attach tests and their scaling test removed). test_charts_findings: the control chart's method says "Western Electric rule N, <what it looks for>", no ids, and renders as a sentence. tests/repo: How we know names the Source line and figures, the Source line entry drops "line under every graph" and names How we know, "provenance" only on `_Avoid_` lines; Copilot 09 reads no id from a Source line and its Graph id names the caption. test_run: `go`'s docstring names no placeholder and no Source line. test_report: report.py drops "with their placeholders". Stops 10 to 12 (docstring rereads) have no test; the reader checks them.
- Outside Files, routine: `provenance` → `source_line`/`source-line` and `heading`/`body` → `label`/`finding` in test_page.py and test_report_pages.py callers; the `provenance` class expectation in test_chart_contract.py, test_report_effects.py and test_report_explore.py changed to `source-line`. Left for the build phase: the other `Section(heading=..., body=...)` callers (eda_helper renderers and tests, among them test_report_effects.py's `section.body`).
- Implement phase: `notes.py` now writes the note control (`note_control(empty_notes)` taking each empty part's (label, id), `note_control_bytes` for `report_pages`' page sizing), each `<li>` the label then `<code>## id</code>`; `note_html(note)` keeps only the written note; `attach_page_notes` and `NoteSection`'s unused `target`/`graph` fields are gone. `Section` takes `label`/`finding`/`source_line`, `ArticleSection` `source_line`, CSS `.source-line`. Open choice: the method's one contract is HTML (`how_we_know_html(method, source_line)` and `figure(method=...)`, which adds the closing period only where missing), so `report.figure_preview` and the `charts_findings` docstring escape `chart.method`. Run rules read "Western Electric rule N, <looks for>", `; `-joined; tooltips name the rule the same way. CONTEXT, Copilot 09, `go`'s and report.py's words fixed; dashboard.html and guide.html regenerated.
- Outside Files, routine: callers renamed to `label`/`finding` (Section's keywords and `.heading`/`.body` reads) in report.py, report_experiment, report_explore, report_gallery, report_library, report_periods, report_prepare, report_publish, report_history, report_shared_topics (`Part.of`/`Part.section`) and tests test_report, test_report_build (`note_html(note)`), test_report_claims, test_report_effects, test_report_estimates, test_report_explore, test_report_explore_control_charts, test_report_gallery, test_report_overview, test_report_periods, test_report_prepare, test_report_publish, test_report_shared_topics, test_run; test_page's `sample_page` escapes the figure's method under the HTML contract.
- Left for the maintainer: `report_shared_topics.Part` still names its fields `heading`/`body`, a mirror of Section's old names (a refactor outside Files); Copilot 09's R13 "Keep any Target suffix" and "shows once across pages" described `attach_page_notes`' slots, which had no caller.
- Fix phase, outside Files, routine: test_charts_distributions' `check_the_page_rules` and `check_escaped` call `page.figure` with `page.escaped_text(chart.method)`, the caller's side of the method's HTML contract (the hostile column name was written raw); `ci-history/report.html` regenerated from its committed runs (`ci_history.history_page`), the shared CSS class now `source-line`.
- Review fixes: fixed Standards' names finding: the run rule's title comes from its own id (`_run_rule_title("western_electric_1")` is "Western Electric rule 1", not its place in `RUN_RULES`), and the dicts say what they hold, `RUN_RULE_METHOD_WORDS` and `RUN_RULE_TOOLTIPS`. Fixed `_note_bytes`, the unnamed (label, id) pair and the split byte arithmetic: `notes.EmptyNote` (label, note_id, its `item()` line) is what `Section.empty_note()` returns and `note_control` lists, and `notes.note_control_growth(empty_note, empty_notes)` does all of the control's byte counting; `_note_bytes` is gone. Fixed Spec's stale Copilot 09 R13 (in Files): it now says to copy the heading exactly as notes.md or the note control lists it, and drops "Target suffix" and "once across pages". The earlier "left for the maintainer" line's R13 half is done.
- Review, declined: escaping `figure`'s method once inside `figure`. The one contract is HTML because `how_we_know_html` takes a section's method and caveats as markup, and the tests phase holds `figure` and `how_we_know_html` to that contract. `report.figure_preview` is the only production caller and escapes `chart.method` once.
- Review, declined: `Section.empty_note()` as a Middle Man. It decides whether a section has an empty note (a note id and no note), so it is not a one-call wrapper.
- Review, declined: Message Chains. The closing-period rule is in `figure`, which builds the figure's method line. `how_we_know_html` writes its method as given and has no period logic.
- Review, declined: `Part`'s `heading`/`body` are left for the maintainer, as noted above (`report_shared_topics.py` is outside Files). `report_publish` uses a section's label as its Topic's question, which is that label's job there, not a second name.
- Review, verified: the refusal states its rule ("A Headline points at a table or a Data packet file, never at a section", `report_pages.py`).
- Review, not this phase's: the beginner reader's report and `tools/copilot_eval.py`'s measured check on file 09 both need spawned agents (the reader and the Haiku proxy), so they are for the finish phase or the maintainer. `tests/repo/test_copilot_files.py` passes on 09, including the 9,000-character limit.
- Wording phase: the beginner reader's report is [13-beginner-reader.md](../reports/13-beginner-reader.md) (its local paths written as `<scratchpad>` and `<user folder>`). Fixed: stop 1 and 11, the control, `go`'s docstring, the notes.py docstring and Copilot 09 R14 now say only a requested graph takes a note, under `## graph:<id>` added at the end of notes.md, and other graphs take none; stops 2, 3 and 4, the control is rewritten with "section" and "label" (no "part", no "title"), copy-exactly second, and the add-at-the-end sentence naming the requested graph's heading it is for; stop 6, `go` calls the notes.md line a line and the page's name a label; stop 7, the method line is two sentences ("...from the data in hand. Its points are read against these run rules: ..."), so the semicolons only separate rules; stop 8, each tooltip names its rule in the method line's words, rule 1's as "Western Electric rule 1, a point beyond its limits: unusual against this process's own spread"; stop 9, `figure`'s and `how_we_know_html`'s docstrings each state the method's HTML contract without pointing at the other. Left: stop 5 (the encoded `_5f_` beside a caption's plain id), stop 10 (`report.section`'s `heading`/`body` and Section's `finding` holding non-findings, a rename outside this phase's wording), the figcaption's doubled Data packet file and CHANGES.md's entry, each listed in this phase's reply.
- Fix phase, outside Files, routine: `eda_helper/guide.html` regenerated with `tools/build_guide.py` after the wording phase's source changes left its source hash stale.

- 2026-12-18, maintainer: the measured round Done when asks for ran: arm C, Haiku proxy,
  dev split of Copilot file 09 (round `2026-12-18-c09`), 4 of 4 pass.
