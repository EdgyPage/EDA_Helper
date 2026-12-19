# 03: The red nightly of 2026-12-19

Status: resolved
Type: task

## What prompted it

The nightly of 2026-12-19 (run 50472225440, dev at `d7dc222`) failed three full-size tests on
every configuration. The report-readability build's tickets ran `standard`, which leaves out
the full-size walks, so none of its phases saw them.

- `test_report_describe.py::test_whole_population_routes_questions_and_groups_to_separate_topics`
  asserted the overview shows "See evidence". Report-readability ticket 16 made each finding's
  link name what it opens (`report_overview._link_words`): "See evidence" is now only a
  `WrittenFinding`'s, and describe's findings are `Finding`s. A stale assertion.
- `test_end_to_end_explore.py::test_explore_finds_the_lead_planted_at_harbour` asserted
  "Partial Lead for qualitative research". Report-readability ticket 14 shows a partial Lead as
  "Lead that didn't pass every check," (`wording.PARTIAL_LEAD_SHOWN`); the saved sentence is
  unchanged. A stale assertion.
- `test_end_to_end_experiment.py::test_each_report_passes_every_report_check[experimented]`:
  every experiment Topic page showed 75 to 81 words before its first Headline in the Brief and
  Decide views, past the readability criterion's 60 (`report_checks.words_before_headline_in`).
  A real fault: experiment's context, which every Topic page repeats above its Headline, held
  the design checks' whole paragraph and every warning, where the other Workflows repeat only
  their scope. The example's experiment has a sample ratio mismatch, so its warning made the
  paragraph long; the small fixtures' `test_the_report_passes_every_report_check` doesn't run
  criterion 6 (`problems_but_wording`), so nothing faster caught it.

## The task

- The two stale assertions read the wording the readability build decided.
- Experiment's Topic pages keep the scope sentence, then the checks and every warning folded
  under one line that says how many warn; the overview shows them unfolded, and the Report's qualifications keep every
  warning. A fast test holds criterion 6 on the troubled fixture's pages.

## Answer

- `tests/toolbox/test_report_describe.py` asserts the strongest association's link names its
  table ('See the table "table:associations".'); `test_end_to_end_explore.py` asserts the
  shown partial Lead through `wording.PARTIAL_LEAD_SHOWN`.
- `report_experiment._folded_checks`: each Topic page shows the scope sentence, then one
  folded line: "2 experiment warnings: read them before any effect below.", or "The
  experiment's checks: no warnings (open to see them).", either followed by "Some terms of the
  design can't be told apart." where the design aliases terms. The checks, every warning and
  every alias line are inside it; the overview shows them unfolded; `qualifications` is
  unchanged. Test-first: `test_design_warnings_leave_each_topic_s_headline_near_its_top` (the
  troubled fixture's pages, criterion 6) failed at 127 words, then passed.

## Comments

- Code review on Sonnet. Standards: no hard violation; taken: the summary's count is named
  (`warnings` plus the fit warnings, never the alias lines or the scope), the scope paragraph
  written once (`scope_html`), the fit notices built as a list; the describe assertion now names
  the exact link words rather than a pattern. Spec: nothing missing; the zero-warning line was
  new wording, so the beginner reader ran on it.
- Beginner reader (Opus): [report](../reports/03-beginner-reader.md). Taken, wording the user
  may overrule: "experiment warnings" for "design warnings", "no warnings (open to see them)"
  for "none of which warns", and aliased terms named in the folded line even when nothing
  warns. Left: the folded paragraph still opens "The experiment's checks come first", which
  stays true on the overview, where it is shown unfolded.
- Refactor, as its own step of this fix: the fold took `report_experiment.py` past its
  siblings' size bar (`test_no_report_module_passes_its_siblings_size_without_a_reason`, 584
  lines against 564). Its "Summary's opening: the checks" and "design and the checks" sections
  moved, unchanged but for public names, into `report_experiment_checks.py` (as effects has
  `report_effects_checks.py`), registered in `tools/toolbox_registry.py`'s files and L5 layer;
  `report_experiment.py` is 466 lines.
