# Graph requests

Type: task
Status: open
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
