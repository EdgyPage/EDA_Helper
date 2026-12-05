# The Bayesian network in effects, and "what if"

Type: task
Status: open
Blocked by: 18, 27, G9

Blocked by 27 for `steps_effects.py` and `report_effects.py`.

## What to build

D21 Q6 and Q7 in effects: the Bayesian network fitted on each drawn graph, and the one kind of
"what if" it answers.

- **In effects once a graph exists** (Q6): 18's row fitted on each drawn graph, shown as G9
  settles.
- **"What if"** (Q7), asked as `effects.what_if: [{"node": "staffing", "value": 12}]`:
  - "if Node X were set to x for every Unit, the Target's mean (or rate) would be y", worded
    inside "If the drawn graph is right";
  - answered by passing a 10,000-Unit sample down the graph, Node by Node, each Unit drawing
    from its fitted regression, with a Unit-resampled interval;
  - a value of x outside the range Training saw gets a warning, and the answer is greyed;
  - questions about a single Unit are out.

## Files

- `eda_helper/bayesian_network.py` (the draw down the graph), `eda_helper/steps_effects.py`,
  `eda_helper/report_effects.py`
- `tests/toolbox/test_bayesian_network.py`, `test_steps_effects.py`, `test_report_effects.py`
- `docs/guide/what-if.md` (new)

## Implements

D21 Q6, Q7; G9.

## Done when

- On a planted linear graph, the "what if" mean matches the worked value inside its interval.
- A value outside Training's range is greyed with its warning.
- Scaling along Nodes; memory flat as Nodes double.
- `--full` (a whole Workflow's run and Report size). The sentences and the guide entry: the
  beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
