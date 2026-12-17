# The persona sweep

Type: task
Status: resolved
Blocked by: 01

## What to build

Low-effort agents read Reports as three personas, do tasks, and mark the pages up in 01's
overlay ([D10](../decisions.md#d10---the-personas) to
[D13](../decisions.md#d13---the-sweep-is-part-of-the-overlays-tool)). It follows
`tools/copilot_eval.py`'s steps; reuse its pieces where they fit rather than copying them.

- **The brief**, `.claude/agents/report-reader.md`, `model: haiku`, tools Read and Write.
  Its prompt names a persona, a message file and an answers file; it reads the message file
  once, reads nothing else and runs nothing. The three personas, each with its job, time
  budget and the question it brings, are sections of the one brief:
  - ops manager: runs the shift, 5 minutes, "what do I change on the floor?";
  - logistics director: sets policy across sites, 15 minutes, "what is reliable enough to
    fund?";
  - analyst: an hour, "what is the evidence, and what do I run next?".
- **Tasks**, `tools/report_tasks/<report>.toml`, one file per baseline Report: an id, the
  persona, the request, and the answer with how to grade it (a number within a tolerance, a
  level or column name, a yes or no) and where it comes from (a `publication.json` key or an
  Artifact id), so grading needs no model. 03 writes the tasks; this ticket writes the format
  and a test task.
- **`render`**: a text rendering of each page, once per view (round 0's pages have one,
  `evidence`), keeping each element's id; a figure is `[graph: <title>. <caption>]`, a
  folded part is marked folded ([D12](../decisions.md#d12---what-the-agent-reads)).
- **`brief <round>`**: one message file per persona, Report and view under
  `.eval-local/report-readability/<round>/`: the persona's tasks and the rendered pages;
  prints one line per agent to spawn, as `copilot_eval.py batch` does.
- **The answers file**: `## <task id>`, then `Answer:`, `Found at: <page>#<element id>` (or
  `not found`), and comment lines `- [<kind>] #<element id>: <text>`; then `## Comments` for
  what the persona has to say outside a task.
- **`collect <round>`**: answers into 01's comment schema, `author` the persona, `round` the
  round, ready for `mark --comments`.
- **`score <round>`**: each task right, wrong or not found, by persona, Report and view; the
  comments counted by kind and by page; [D14](../decisions.md#d14---the-structural-design-criteria)'s
  six structural criteria read from the pages; written to
  `.scratch/report-readability/reports/<round>.md`, beside the last round's figures.
- **The cross-check** in `score`: no view hides a Principal finding, a warning beside a
  finding it shows, or a claim's Citation chip
  ([D18](../decisions.md#d18---what-no-view-may-hide)). Round 0 has one view; 05 is its
  first real use.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py`
- `.claude/agents/report-reader.md`
- `tools/report_tasks/` (the format, one test task)
- `.gitignore`, only if `.eval-local/` stops covering the round folders

## Done when

- A test renders a small marked-up Report, briefs one persona, takes a hand-written answers
  file, collects it into comments `mark` shows, and scores right, wrong and not found.
- A test feeds `score` a page with a folded warning and one with a missing one: the first
  passes the cross-check, the second fails it.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments
- Tests phase (2026-12-17): `tests/repo/test_review_output.py` pins the sweep's seam in
  `tools/review_output.py`, each a function taking the repo root as `copilot_eval` does:
  `render(page, view="evidence") -> str` (`#<id>` kept, `[graph: <title>. <caption>]`,
  `[folded: <summary>]` with the folded text kept, `hidden`, SVG text, styles, scripts and the
  overlay left out); `brief(root, round, folder) -> lines`, `folder` what `mark` takes, tasks
  read from `root/tools/report_tasks/<run>.toml` (the stem is the group `mark` lists), one
  line per persona, Report and view as `report-reader | haiku | ... Read <message>, then write
  your answers to <answers>.`, under `root/.eval-local/report-readability/<round>/`;
  `collect_answers(root, round) -> comments file` for `mark --comments` (the name `collect`
  is 01's; a comment's page is the one whose rendering holds its `#id`);
  `score(root, round) -> root/.scratch/report-readability/reports/<round>.md` (a line per
  task id with right, wrong or not found; a `criteria` heading naming D14's six; a
  `Cross-check` heading with a fail line for a page whose view `hidden`s a finding's warning,
  none for one that folds it; round 1 names round 0); `read_tasks(path)` (fields `id`,
  `persona`, `request`, `answer`, `grade` of `number` with `tolerance`, `name` or `yes-no`,
  `from`; ValueError otherwise; the committed folder holds at least one file). Tests:
  `test_render_writes_a_marked_up_page_as_text_with_its_ids_graphs_and_folds`,
  `test_the_sweep_briefs_collects_into_marked_comments_and_scores_each_task`,
  `test_score_cross_checks_that_a_view_folds_a_warning_but_never_hides_it`,
  `test_report_tasks_keep_one_format_that_grades_without_a_model`,
  `test_the_report_reader_brief_names_three_personas_on_haiku` (a heading per persona id with
  its budget and question). The CLI's sweep command names are the implementer's.
- Implement phase (2026-12-17): built the sweep in `tools/review_output.py` (`render`,
  `read_tasks`, `brief`, `collect_answers`, `score`; CLI `brief ROUND FOLDER`,
  `collect-answers ROUND`, `score ROUND`; `mark`'s Study-or-folder choice is now `_review`,
  shared with `brief`), `.claude/agents/report-reader.md` and `tools/report_tasks/example.toml`
  (the format's test task, named for no Report so no round briefs it; the format itself is in
  the module docstring, for 03). Choices left open: `brief` copies only the pages (no packet) to
  `<round>/pages/` and snapshots each agent's tasks in `<round>/round.json`, so collect and score
  re-read neither the source folder nor the tasks files; a persona with no task on a Report gets
  no agent; ids render as `{#id}`, an Artifact's anchoring a comment on its section with the
  Artifact set; a comment on an id no page shows is left out of the comments file and listed in
  the scorecard, as are answer lines that are neither; `VIEWS` is `("evidence",)` and criterion
  6 is judged only for `brief`/`decide` views, so 05 extends `VIEWS` and `render`; the
  cross-check reads findings' paragraphs, `p.warning` and Citation chips from the HTML with
  hidden parts and checks each in the view's text. `copilot_eval`'s pieces were not imported:
  it runs as a script with `tools/` on the path and loads the Workflow, which `-m
  tools.review_output` can't import; the shapes (round folder, brief line) follow it.
- Review fixes (2026-12-17): fixed: an `Agent` and `Answered` NamedTuple replace the agent
  dicts and the repeated `list[tuple[dict, Answers]]` (round.json written by `_record_of`, read
  by `_agent_of`, tasks round-tripped through `Task._asdict`); renames `_task_lines`,
  `_comment_lines`, `_criteria_lines`, `_cross_check_lines`, `_against_lines` (each now with a
  docstring), `_ids_shown`, `_comments_with_pages`, `_agents_with_answers`, `_grade_tasks`,
  `_one_line` (docstring added), `Answers.by_task`, and `theirs` for a persona's tasks;
  `_first_five_criteria` returns a dict keyed by criterion, not a list zipped against
  `CRITERIA`; the 3-tuple `_criteria_failing` is split into `_first_five_held` and
  `_headline_words`, the sixth judged in `_criteria_lines` with `WORD_LIMITED_VIEWS` and
  `WORDS_BEFORE_HEADLINE` named; `collect_answers` takes `artifact or anchor`; `from` is now
  checked as an Artifact id or `publication.json: <key>` (docstring says so), with the answer
  checks split into `_check_answer` to keep `_task` within the complexity limit.
- Declined: `_leads_with_findings`'s `FIRST_SECTION.search(html)[1]` cannot be None, since it
  runs only after `FINDINGS` matched a `<section ... id="findings">`, which `FIRST_SECTION` also
  matches (a comment says so). `VIEWS` and the `view` parameter stay: the ticket's brief line,
  scorecard ("by persona, Report and view") and D14's sixth criterion are written per view, and
  05 adds the views. `_PageText`'s state is one HTML walk's, kept in one parser. Rendering a
  page more than once per score is left: pages are small and a cache would add state. The
  `main()` elif chain is five commands. Glossary checked: Brief, Decide, Evidence (Report
  view), Headline, Principal finding, How we know, Citation chip and Analyst note are
  `CONTEXT.md` words. Moving the sweep to its own `tools/persona_sweep.py` is outside this
  ticket's Files (and moves 01's tests' import); left for the maintainer as its own refactor.
  `copilot_eval`'s pieces stay unimported, as the implement comment says.
