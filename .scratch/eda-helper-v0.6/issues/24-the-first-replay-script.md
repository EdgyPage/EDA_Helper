# 24: The first Replay script: one plain model, end to end

Type: task
Status: open
Blocked by: 20, 21, 23

## What to build

[D07](../decisions.md#d07---the-name), [D19](../decisions.md#d19---another-environment-is-a-warning-and-close-enough-is-good-enough-there).
Start from the draft the user liked: `study_tree.py` on `research/v06-07-can-every-model-replay` at `19f0835`.

- explore writes one self-contained script for the shallow tree. From the Raw data it cleans, makes that model's
  features, fits, predicts, and scores Validation and Confirmation. It imports no Toolbox code.
- It stops if the Raw data's hash differs.
- **In the run's own versions,** a number outside the tolerance stops it, naming the number.
- **In any others,** it names what differs, warns, and runs to the end.
- Either way it ends with a short table: each published number, the reproduced one, and the largest difference.
- Comments say why each step is there, for an analyst who hasn't read the Toolbox. The packet's README says how to run it.
- The script is built from parts, one a step, that 25 adds to. Replay script enters `CONTEXT.md`.
- If the script's template needs an entry in the offline policy's `ALLOWED`, ask the user first.

## Files

A new module that writes scripts, its templates, `tools/toolbox_registry.py`, `report_publish.py`, tests, a guide entry,
`CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests run the script in a process that can't import `eda_helper`: it passes; a changed Raw data byte stops it; a
  tampered published score stops it in the same versions; with a version changed in its record, the same tampering
  only warns, and it finishes.
- The user has the script to read, and the beginner reader has read it.

## Comments
