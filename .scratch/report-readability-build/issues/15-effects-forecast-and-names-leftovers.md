# 03, 09 and 10's leftovers: names, which findings lead, and each Workflow's words

Type: task
Status: claimed
Blocked by: 14

## What to build

03, 09 and 10's beginner readers ([03](../reports/03-beginner-reader.md),
[09](../reports/09-beginner-reader.md), [10](../reports/10-beginner-reader.md)) and reviews
left these. Each is the maintainer's call within D03, D04, D41, D44 and D45; 14 lands the
shared template fixes first.

- **Which findings lead** (D45's seam): experiment's `_principal_findings` passes over a large
  declared interaction for null exploratory effects (09's stops 3 and 5): a declared test's
  effect leads before an exploratory one. Periods' findings follow the order its searches ran,
  so the first search can take every slot: take each Target's strongest change in turn. In the
  factorial run, the line on few findings must agree with the table it points to.
- **Each finding's lines once**: the aliased run repeats the same 3 alias limitations under
  every finding (09's stop 4): say them once, under the list.
- **Topic names** (03's reader): `docs/main-readme.md`'s Report steps and the test that holds
  its wording name Topics by their names; `report_gallery`'s placement labels show the name;
  ADR 0002 names Topics as `report_topics` does; describe's "Preparation impact" heading reads
  "Before and after preparation"; CONTEXT gets Model checks and Graph checks; "Segments and
  leads" is renamed so it doesn't read as the glossary's Lead; Causal structure and Robustness
  are named for what their pages show.
- **Words** (10's reader F1, F2, F10, F14; 09's stop 17): the level banner in `report.py`;
  `weekly_line_chart`'s "Mean" title, axis and method; `effect_sizes_chart`'s title and Source
  line; the forecast step's ahead line; an experiment graph's Data packet listing its CSV once.
- **09's second reader pass** (stops 2 to 8, 10 to 13, 15 and 16, and its list of sentences
  that claim more than their numbers support): fix each within this ticket's Files.
- **One rule, one place**: `steps_experiment` exposes the rule `_effect_claim` uses to pick a
  term, so `report_experiment._term_of` stops mirroring it; `designs` words the sample ratio
  warning without its p-value, so `_assignment_warnings` stops stripping it.
- **Charts**: `charts_experiment.effects_pareto_chart` draws from the saved table, with a zero
  line and "effect on" only inside a Factor clause, so Hypothesis testing draws it; forecast's
  confirmation Topic draws the methods' Validation scores, not the forecast chart again.

Sections that say they draw no graph (robustness, what-if, graph evaluation, yes/no
diagnostics, wide Factor pairs) stay so: D06 is met by the line saying why. 12's sweep
reports whether readers miss them.

## Files

- eda_helper/report_effects*.py, report_experiment.py, report_forecast.py, report_periods.py
- eda_helper/report_gallery.py, report.py, report_describe.py (the heading only)
- eda_helper/report_periods_searches.py, report_prepare_distributions.py (the caption line),
  report_overview.py (the declared-tests line only)
- eda_helper/charts_experiment.py, charts_findings.py, charts_models.py
- eda_helper/steps_forecast.py (the ahead line only), steps_experiment.py (the term rule
  only), designs.py (the warning's words only)
- docs/main-readme.md, docs/adr/0002-report-topics.md, CONTEXT.md
- tests for each, the Workflows' Report tests among them

## Done when

- Experiment's aliased run leads with its declared interaction; a test plants the case.
- Periods' overview gives each Target a finding before any Target a second; a test holds it.
- No page names a Topic by its question where it means the Topic; a test reads the README.
- The shared check passes on effects, experiment, forecast and periods' Reports.

## Comments

- 2026-12-18, maintainer, from 04's reader (second pass, point 3): `docs/main-readme.md's Report steps say each page has the Brief, Decide and Evidence bar, what each view shows, and that Evidence shows everything.

- 2026-12-18, maintainer, from 14's build: also fix here
  - 14's reader stops 1, 3, 7 to 15 and 17's first point
    ([its report](../reports/14-beginner-reader.md)), each within this ticket's Files or the
    file the stop names;
  - "linked here after the graph's own" in `report_periods_searches.py` and
    `report_prepare_distributions.py`, worded as explore now words it;
  - the overview's line for declared tests it leaves out, in `report_overview.py` (after 05
    lands; 05 owns that file until then).
