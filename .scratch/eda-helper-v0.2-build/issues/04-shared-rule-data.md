# The shared rule data and one element builder

Type: task
Status: open
Blocked by: 01, 02

## What to build

- **`rules.json`** (D03 Q10): the Dashboard's restated rule data (the Run file's field lists,
  limits and sentences; the Causal graph rules' data; the Run plan's shape) moves into one
  JSON file beside the Toolbox, read by Python through `rules.py`, its one reader, and embedded
  in the Dashboard for its script. The rule logic stays written twice, held together by the
  existing parity tests (research 02: 1,683 of the Dashboard's 3,112 script lines restate
  Python rules). Sections are named so later tickets add theirs (Notes: who edits
  `rules.json`).
- **One element builder** (D03 Q10): the Dashboard's `make(tag, properties, children)` and
  `svgElement` move into a script piece in `page.py`, and `CITATION_SCRIPT` builds its element
  with it, so every page builds elements one way.
- **One way in these files**: every one-way row of ticket 02's table applied to `run_file.py`,
  `graph.py`, `run_plan.py` and `page.py`.

## Files

- `eda_helper/rules.json`, `eda_helper/rules.py`
- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `eda_helper/run_file.py`, `eda_helper/graph.py`, `eda_helper/run_plan.py`, `eda_helper/page.py`
- `tests/toolbox/test_rules.py` (new), `test_dashboard.py`, `test_dashboard_graph_and_plan.py`,
  `test_run_file.py`, `test_graph.py`, `test_run_plan.py`, `test_page.py`

## Implements

D03 Q10 (the rule data in one JSON file; one element builder in `page.py`); D02's page and
script findings; D12 Q1 and D16 Q6 (the file the Model library's rows and the Graph request id
rule join later).

## Done when

- Python and the Dashboard read every field list, limit and sentence from `rules.json`; no
  such value is written in `dashboard.py`'s script or restated in Python.
- The Dashboard behaves as before: its tests and the parity tests pass, and the committed page
  is what `dashboard.py` builds.
- `rules.json` holds no colour and no planning word.
- The Definition of done (the Dashboard's words are what a user sees only if they change).

## Comments
