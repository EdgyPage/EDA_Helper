# The Markov blanket beside the drawn graph's, in effects

Type: task
Status: open
Blocked by: 05, 12

## What to build

D21 Q5's effects part, with 12's methods: the data's blanket set against the drawn graph's.

- Per Target, the blanket found from the data beside the drawn graph's blanket (parents,
  children and the children's other parents), with the three lists: in both, only in the
  graph, only in the data.
- The sentence: "the data and the drawn graph agree on 5 of 7; the data finds a link the graph
  lacks between X and the Target (0.06, 0.05 to 0.07)".
- A drawn child of the Target stays refused as a Predictor (D29, v02b-25); nothing new is
  refused.

## Files

- `eda_helper/steps_effects.py`, `eda_helper/report_effects.py`
- `tests/toolbox/test_steps_effects.py`, `tests/toolbox/test_report_effects.py`

## Implements

D21 Q5 (effects).

## Done when

- On the example, the comparison shows under each graph version, and the Report passes
  `report_checks`.
- A planted link the graph lacks is listed "only in the data" with its sentence.
- `--full` (Report size). The new sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
