# The `.npz` Checkpoint

Type: task
Status: open
Blocked by: 14

## What to build

D09 Q6: a Checkpoint keeps its arrays in a NumPy `.npz` file beside its JSON, which keeps only
the small fields (today explore's `distributions` step writes a 91 MB JSON Checkpoint,
research 08). The fingerprint covers both; loading reads the arrays only when asked. A
Checkpoint written before this change still resumes, or is treated as stale and the step runs
again, as the Comments record.

## Files

- `eda_helper/checkpoints.py`
- `tests/toolbox/test_checkpoints.py`

## Implements

D09 Q6.

## Done when

- A run resumes from `.npz` Checkpoints to the same Report on the example.
- A changed array changes the fingerprint.
- Memory: loading a Checkpoint without its arrays keeps the peak flat as the arrays double;
  saving doubles in time at most 2.5 times as the rows double.
- Nothing a user sees changes; the Definition of done.

## Comments
