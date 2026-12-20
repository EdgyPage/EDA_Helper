# 10: Every Topic in the Report's index

Type: task
Status: resolved
Blocked by: 09

## What to build

[D10](../decisions.md#d10---the-reporting-schema-is-the-topic-list),
[D11](../decisions.md#d11---every-report-lists-every-topic). The user wants a Report to
"reflect the capabilities and configurations of the toolbox". Today a Report shows only the
Topics its Workflow filled; a Topic it couldn't fill shows only in `publication.json`
(`report_topics.planned_topics`; describe's "inapplicable" Data stability: "Describe did not
compare Split parts for drift").

- **Every Topic listed.** The Report's index (`report_overview.py`) lists every Topic in
  `report_topics.TOPICS`, in one order across Workflows. A filled Topic links its page, as now.
- **An unfilled Topic** is a row, no page: its name, why this run didn't fill it, and what
  would. The reasons are of a few kinds; write each once:
  - another Workflow fills it ("Model selection: run explore with a Target");
  - this Workflow could, with a setting ("Data stability: give the run a Split to compare");
  - this run left it out by its Reporting scope;
  - the evidence couldn't be made (the run's warning says why).
- **Configuration shown.** Where a setting decides a Topic (a Target, a Split, a Period
  column, a model named in `suite.add`), the row names the setting as the Run file spells it.
- The Data packet's layout is unchanged.
- A Report view (Brief, Decide, Evidence) shows the rows as fits it; the beginner reader runs
  on the new index.

## Files

- `eda_helper/report_overview.py` (the index), `eda_helper/report_topics.py` (`TOPICS`,
  `planned_topics`, each reason written once), `eda_helper/report_publish.py`
  (`publication.json`), and `eda_helper/report_pages.py` only for how a Report view shows the
  rows. Not the `report_*` Workflow modules, nor `report_library.py` or `report.py`, unless a
  Topic's reason can only be read there; say so in Comments first.
- `tests/toolbox/test_report_overview.py`, `test_report_topics.py`,
  `test_report_publish.py`, and each Workflow's Report test where its index is asserted.
- This ticket.

## Done when

- Every Workflow's small walk publishes an index that lists every Topic, each filled or with
  its reason and what would fill it.
- A test holds that `TOPICS` and the index agree, so a new Topic can't be left out.
- The byte check passes but for the index pages and `publication.json`, listed in the Answer.

## Comments

- Tests phase: `test_report_overview.py` adds `index_problems`/`published_index_problems`/`row_of` and three tests through `render_overview` (every Topic in `TOPICS`' order, filled rows link their page, unfilled rows give a reason; a Reporting-scope row names `report.topics`; Evidence shows every row open); `test_report_publish.py::test_a_published_index_and_its_record_hold_every_topic` holds `publish`'s index and `publication.json`'s overview record (every Topic key named there); each Workflow's Report test adds `test_the_index_lists_every_topic_filled_or_with_its_reason` on its small walk (a Topic the Workflow never fills names a Workflow that does), describe adds a training-only republish whose Data stability row names `analysis.describe`, and experiment's no-hypotheses test now wants `objective.hypotheses` in the Hypothesis tests row. Brief and Decide are left free in how they show the rows.
- Implement phase: `render_overview` now lists every Topic in `TOPICS`' order; an unfilled row folds its reason under its status (`Excluded`, `Inapplicable`, `Excluded from this shared copy`, `Not filled`) in a `<details data-open="evidence">`, open in Evidence, folded in Brief and Decide. `report_topics` writes each reason kind once (`elsewhere_reason`, `setting_reason`, `scope_reason`, `unmade_reason`). `publish` takes `fillers` (the Workflows that fill each Topic), which `run.py`'s new `_topic_fillers` builds from `WORKFLOWS`, since `report_publish` may not import `workflows` (layers); `publication.json`'s overview record gains `elsewhere`, which `report_share` reads back (an older record has none). Outside Files: `run.py` and `report_share.py` updated as callers of `publish`/`render_overview`; `report_describe.py` (Data stability names `analysis.describe`), `report_experiment.py` (`objective.hypotheses`) and `report_explore.py` (EDA only names `analysis.explore`) changed, because only those modules read the reasons; `test_report_overview.py`'s old `index_entries` helper keyed rows by first word, which collides once every Topic is listed ("Patterns", "Model"), so its two tests now use `row_of`. Left open: explore's `hypothesis_testing` contribution that doesn't apply still gets `_selection`'s generic "Does not apply to these Run file settings.", since naming `objective.hypotheses` there would need a field on `Contribution` set in `workflows.py`.
- Fix phase: `render_overview`'s index loop moved to `_index_rows` (its body broke the long-body rule). `test_report_experiment.py::test_the_checks_come_before_any_effect` (written by 21, not this ticket's tests phase) wanted `design_integrity.html` linked before `effect_estimation.html` in the index, which `TOPICS`' one order (D11) no longer gives; it now holds the checks-first reading order in the plan publication.json records (`overview.questions`). For the reviewer: an Experiment Report's index no longer reads checks before effects; reordering `TOPICS` would restore that, but it would also change the Dashboard's Topic list.
- Review-fix phase, Rows for the one-function table (per its rule for a running build):
  | Why a Topic's index row links no page, by kind of reason | `report_topics`' `elsewhere_reason`, `setting_reason`, `scope_reason`, `unmade_reason` (0.5's 10) |
  | The Workflows that fill each Topic | `run._topic_fillers` (0.5's 10) |
  `report_overview._index_rows` is one page's loop with one caller, not a recurring task, so it gets no row.
- Review-fix phase, fixed: "(D11)" left the shipped comment in `report_topics` and `render_overview`'s docstring, with the reason in plain words; describe's Data stability reason is an `if` statement; experiment's Interactions row names `experiment.factors` ("Name a second Factor"); the no-hypothesis reason is written once (`report_topics.NO_HYPOTHESIS_REASON`) and explore now gives it too, in place of `_selection`'s generic "Does not apply to these Run file settings." (the gap the Implement phase left open; the generic text stays only as a fallback no Workflow reaches today); `elsewhere_reason` with no Workflow says "No Workflow fills it yet." (`publish` called without `fillers`, as only tests do).
- Review-fix phase, declined: `fillers` and `elsewhere` are two mappings, not two names for one: `fillers` is every Topic's Workflows, `elsewhere` only the Topics this Workflow never fills, so each name says what it holds. The `(status, reason)` pair and the topic-state clump into `render_overview` stay: the pair lives in one module between two private functions, and a record for the clump would change `report_share`'s rebuild from an older `publication.json` too; a candidate for its own refactor. The Run file keys stay strings at their one call each; the Run file has no key constants to name them by.
- Review-fix phase, for the user (spec gaps left): explore's Process performance ("No weekly charts or capability measurements.") and Diagnostics ("No model checks were recorded for these Target types.") still name no setting: weekly charts come from the data having a date and capability from spec limits, not one Run file key this phase could name with confidence. No row names a Target or a Split: no Topic is unfilled by those settings in today's Workflows (explore's `elsewhere` rows name the Workflow, not its settings, since `Contribution` holds no setting). `report.topics` is the Run file's spelling (`run_file.py` validates `report.topics`).
- Review-fix phase, answered: `test_the_checks_come_before_any_effect`'s change follows the one order the ticket asks for, which the index can no longer hold checks-first; the user's call above. `run.py`'s edit was noted in Comments in the Implement phase, the same phase that made it. The Answer, the byte check and the beginner reader's report are the Finish phase's.
- Wording phase: the beginner reader's report is [reports/10-beginner-reader.md](../reports/10-beginner-reader.md), saved verbatim but for its scratch path, written `<scratchpad>` since no tracked file may hold one. Fixed: the status "Not filled" is now "Not in this Report" and the reasons say "covers it" / "to cover it", away from the glossary's **Fill** (stop 1); another Workflow's row reads "Another Workflow covers it: the explore, effects or forecast Workflow." (stop 5); the scope row reads 'This run's report.topics left it out: add this Topic's key, "eda", to publish it.' (stop 8); a shared copy's row reads "The Report this copy was shared from holds its page." (stop 10). Left for the user: stops 2, 3, 4, 6, 7, 9 and 11 and the five over-claiming sentences, each of which changes what a row claims or how the index is ordered or shown.

## Answer

Committed as `389e116`, merged into dev. Byte check of dev with 04 and 10 merged against
`9a871a9` (the byte check now compares each run folder's own files, the overview page among
them): 16 of 1,964 files differ, each Workflow run's `overview.html` (the index) and its
Report's `publication.json` (the overview record's `elsewhere`), as the ticket allows, and
nothing else. Open for the user: whether an Experiment Report's index should list its design
checks before its effects again (`TOPICS`' one order puts effects first; reordering it also
changes the Dashboard's Topic list), and the beginner reader's stops 2, 3, 4, 6, 7, 9 and 11.
