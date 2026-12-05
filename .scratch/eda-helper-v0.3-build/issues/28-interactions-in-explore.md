# Interactions in explore

Type: task
Status: open
Blocked by: 13, 19, 21, 22, G5, G19

Blocked by 19 for `segments.py` and 22 for `steps_explore.py`.

## What to build

13's screen and 21's features at work in explore, and where a Segment's story is an
interaction's.

- **In the models step** (D26 Q4, Q6, G19): the screen runs per `suite.interactions` (0 turns
  it off); the top candidates are made and tested; every candidate screened is in a Data packet
  table.
- **Kept features** (D26 Q6): each a Proposal, accepted by `accept_all`, that writes the
  feature into the Run file's `combinations` with its operation; how the search treats it is
  G5's. Lineage gets the step, the screen's rank, the Validation gain with its interval, the
  candidates table as its Artifact, and the Decision.
- **Claims**: each gain's claim carries its `ledger_id` (D47 Q10).
- **The Report's wording** (D26 Q7): business units first, inside the claim's interval and n:
  "At the north site, each extra item adds $14 to order_value, against $9 elsewhere (a
  difference of $5, 95% interval $3 to $7, on 200,000 Validation rows)"; never "drives" or
  "causes".
- **Segments meet interactions** (D26 Q8): the Segments step reads the best model with its kept
  interactions; each Segment's table gains its median miss without them beside its median miss
  with them; where the gap is larger than its interval, the Report says "this Segment's larger
  misses mostly go away once the interaction between site and items is in the model", and the
  Segment's Lead points to the interaction.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/segments.py`
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_segments.py`

## Implements

D26 Q4, Q6, Q7, Q8; D47 Q10 (interaction gains).

## Done when

- On a planted interaction, the Proposal writes the combination, a rerun makes the same
  column, and Lineage holds every entry above.
- A planted Segment whose misses come from the interaction gets the sentence and its Lead
  points to it.
- Scaling along candidates; memory flat as candidates double.
- `--full` (run time and Report size). The sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
