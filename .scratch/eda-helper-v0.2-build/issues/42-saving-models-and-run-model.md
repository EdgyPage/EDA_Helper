# Saving each model, and `run.model`

Type: task
Status: open
Blocked by: 38, 39

## What to build

D20 Q16, Q17 and D18 Q8: the first two of the three new public names, filled in (ticket 03
stubbed them).

- **Saving** (D20 Q17): each fitted model is pickled to
  `<run>/models/<target>/<model>-<predictors>.pkl`, outside the Data packet (a kNN or baseline
  model holds Training values, so no pickle travels with a Report), its SHA-256 kept in
  `<run>/models/models.json` and on its Model card. The models step returns them in its
  `StepResult` and the runner writes them (reading R7).
- **`run.model(target, model, predictors="full")`** (D20 Q16): loads the run's pickle when its
  hash matches and the installed libraries load it; if they can't, refits exactly from the
  run's Run file, Clean dataset version and seed; prints which it did; returns one object with
  `.predict(path)` (ticket 44) and `.card`, the Model card as a dict, the same as its JSON copy
  (D18 Q8). Printing the object shows the card in plain words. A changed file (wrong hash) is
  refused, saying the file changed since the run, and never refit silently.
- **One loader**: one function loads only a file inside the Study's own runs whose hash matches,
  with its `ALLOWED` entry in `tools/offline_policy.py` and the reason D20 gives (the user's OK,
  D20: "q17: I ok it").

## Files

- `eda_helper/predictions.py`, `eda_helper/run.py`, `eda_helper/steps_explore.py`
- `tools/offline_policy.py`, `tests/repo/test_offline_policy.py`
- `tests/toolbox/test_predictions.py` (new), `test_run.py`, `test_steps_explore.py`

## Implements

D20 Q16, Q17 and its policy entry; D18 Q8; D01 Q23 (the exact refit, the pickle with a hash).

## Done when

- A loaded model and a refit one predict the same on a test's rows as the run's model did.
- A file changed after the run is refused; one the library can't read falls back to the refit,
  saying so; a file outside the Study's runs is never loaded.
- The offline policy test and `tools/code_audit.py` pass with the one new entry.
- Memory: saving keeps the models step's peak flat as the models double (one model pickled and
  let go at a time).
- `run.model`'s docstring, printout and refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
