# 10: Every Topic in the Report's index

Type: task
Status: open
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
