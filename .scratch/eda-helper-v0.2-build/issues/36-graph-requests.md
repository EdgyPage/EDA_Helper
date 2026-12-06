# Graph requests

Type: task
Status: resolved
Blocked by: 22, 27, 33, G8

## What to build

D15 with D16's Comments, D01 Q12 to Q14:

- **What a request reads** (D01 Q12, D15 Q12): columns of the Clean dataset and Derived sets at
  the versions the run read, Training and Validation rows only (or either alone), through
  `clean_dataset.open_clean_dataset`, reading only the columns the requests name; or a Data
  packet table named by `table`. Never the Confirmation part.
- **Its id** (D15 Q13, D16 Comments): `graph:<kind>-<y>-by-<x>[-by-<group>]` through
  `artifacts.artifact_id_of`, with `-training` or `-validation` when one part is drawn;
  `graph:<kind>-<table>-<y>-by-<x>` for a run table. The id rule's data goes in `rules.json`'s
  menu section (written by 33, read here) so the Dashboard computes the same id.
- **Duplicates and the cap** (D16 Comments, reading R5): a duplicate id warns and one is kept;
  past 50 requests a warning, the first 50 drawn and the rest listed.
- **Rebuilding** (D15 Q14): `go()` skips every step whose Checkpoint matches, as now, then writes
  the Report, which draws each request; with no step run it prints "Report rebuilt; no step
  ran."
- **"Graphs you asked for"** (D01 Q14, D15 Q15): a section of the Report shell, in the Workflows
  G8 names, each graph an Artifact with its Source line naming the request; the fixed graphs are
  always drawn, and requests are drawn in the order written until the page would pass 5 MB;
  each after that shows its title, Source line and a link to its SVG in the Data packet, with
  one line at the section's top ("8 of 20 graphs are shown as links, to keep this page under 5
  MB").

## Files

- `eda_helper/graph_menu.py`, `eda_helper/report.py`, `eda_helper/run.py`
- `tests/toolbox/test_graph_menu.py`, `test_report.py`, `test_run.py`

## Implements

D15 Q12 to Q15 and D16's Comments; D01 Q10, Q12, Q13, Q14.

## Done when

- Adding a request to a finished run's Run file reruns no step, prints the line, and the Report
  shows the graph; moving it in the list keeps its id.
- A request naming the Confirmation part is refused; a duplicate and the 51st warn.
- The 5 MB fallback shows links past the limit (a test with many requests).
- Memory: drawing doubles the requests with the peak flat (one graph's columns held at a time);
  reading a request reads only its columns (a test counts the columns opened).
- The section, the printed line, warnings and refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Tests phase** (2026-12-06): `test_graph_menu.py` pins `graph_menu.request_of(item) -> GraphRequest` (a Run file `graphs` item read with its id by the rule data, parts in either order one id, a moved request keeps its id, the Confirmation part refused); `test_report.py` pins the shell's "Graphs you asked for" section (anchor `graphs-you-asked-for`) through `report.report_page` on a synthetic Clean dataset (`write_orders_clean_dataset`): each request drawn in order with its Source line, only its parts, only its columns (counted through `clean_dataset.cached_column`), a Derived set's column, a run table from the results, a misfit refused, a duplicate drawn once, past 50 listed, every requested graph in `ReportPage.charts`, past `report.REQUESTS_PAGE_BYTES` (5 MiB) the rest as links with the "N of M graphs are shown as links" line, the honesty checks, and the flat peak at 6 and 12 requests; `test_run.py` pins `Run.go` on a finished run (no step rerun, "Report rebuilt; no step ran.", the graph and its SVG written, moving keeps the id, a duplicate warns and is drawn once).

**Implement phase** (2026-12-06): `graph_menu.request_of(item, *, label)` builds the id from `rules.json`'s `graph_menu.request_id` and refuses the Confirmation part with run_file's own `confirmation_part` sentence; `report.report_page` adds "Graphs you asked for" after the Workflow's sections (so all four Workflows' Reports get it), each request read from the first Clean dataset and the Derived sets the Run file names, one request's columns plus `part` opened at a time, a duplicate id kept once, past `run_file.MOST_GRAPHS` listed by id; the size fallback measures the page with a placeholder for the section and shows the longest prefix of figures that keeps it under `REQUESTS_PAGE_BYTES`, the rest as links (every graph still in `ReportPage.charts`); `run._go` prints "Report rebuilt; no step ran." after the Report when no step ran. Choices left open: the notice says "MiB" (as the header's size warning does), not "MB"; a request's sampling seed is a fixed `report.REQUEST_SEED = 0`; a run table no step wrote is refused naming the run's tables. The warnings stay the Run file check's (`warnings_in_run_file`), which `go()` already prints.

**Review fixes** (2026-12-06): fixed: `_run_table_of`'s empty list through an `if`, its tables and `_request_columns`' dataset names written through `wording.joined_as_list`; `RequestedGraphs.links` renamed `link_items`, `held`/`opened` renamed `held_names`/`opened_columns`, the folder names `dataset_names`; `graph_menu.columns_of(request)` names a request's columns once, used by `graph_chart` and the Report (the id's walk reads id pieces, not columns, so it stays its own); `REQUEST_ID` split into typed `REQUEST_ID_PREFIX`, `_ORDER`, `_WORD_BEFORE`, `_TABLE_PREFIX`, and `request_of` builds `GraphRequest` from typed `str | None` values with no mixed `values` dict; the byte-budget loop moved out of `_requested_html` into `_figures_shown`. Declined:
- The two inline refusals stay inline: `rules.json` holds the sentences the Dashboard restates, and these the Dashboard never writes; inline `refuse(f"...")` is how every other Toolbox module writes its own (standards' Dashboard rule data row).
- The `no_column` sentence's columns keep the comma join, as `graph_chart` writes the same sentence ("which are: a, b, c").
- The inputs list `[*clean_datasets, *derived_sets]` that `report_periods.py` also builds: `report_periods.py` is outside this ticket's Files; left for the maintainer as a possible shared reader.
- `GraphRequest.columns_named()` as a method: `records.py` is outside Files, so `graph_menu.columns_of` does the job.
- The notice's "MiB" and its Data packet folder sentence stay as the header's size warning writes them; the user confirms the wording against the spec's "5 MB" (flagged for the beginner reader).
- A duplicate id's warning is `run_file._graphs_warnings` (lines 624-637), which warns on each request asking for the same graph as an earlier one; `go()` prints it.
- All four Workflows: `run.py` hands a Report only the Run file sections in `report_reads`, and only explore, effects, periods and describe read `graphs`, as G8 recommends (prepare no).
- The first Clean dataset's `part` for the Derived sets: a Derived set is made "row for row" from its Clean dataset (CONTEXT.md), so the rows line up.
- The beginner reader is the Definition of done's step, not this phase's.

**Beginner reader** (opus, 2026-12-06): [36-beginner-reader.md](../reports/36-beginner-reader.md), saved verbatim except its two local paths, written as `.claude/worktrees/b36` and `<scratchpad>` (no tracked file holds a local path). Fixed from it: stop 2, the no-such-table refusal lists only the run's `table:` ids (no `graph:` ids, which the Run file check refuses); stop 4, the links notice now follows the section's opening sentence; stop 5, "Report rebuilt; no step ran." prints before "The run is done. Its Report is ..." (`_write_report(..., rebuilt=)`, a private signature in `run.py`); stop 6, `request_of`'s docstring says "already passed the Run file check" and lists the id's pieces in order with two worked ids; stop 7, that docstring explains the `calibration-calibration` id (the kind, then the table); stop 8, `columns_of` says a table request's columns are some of the table's, not all; stop 11, the module docstring says the first Clean dataset. Left for the user: stop 1 (a one-part draw's Source line and caption say "none left out", `records.py`/`charts_distributions.py`, outside Files, and a change of claim); stop 3 (the past-50 warning counts duplicates and says "by name", `rules.json`/`run_file.py`); stop 4's "MiB" against the spec's "5 MB" (5 MiB is the budget; "MB" would claim a different number); stop 9 (the misfit and no-column refusals name no request, sentences in `rules.json`; a bad request refuses the whole Report after every step ran); stop 10 (`copilot/02-writing-a-run-file.md` says leave `graphs` `[]`, and no README or Copilot text says how to write a Graph request). Stops 12 and the table id's form (stop 7, D15 Q13's rule) need no change.
