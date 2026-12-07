# Saving each model, and `run.model`

Type: task
Status: resolved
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

### For CHANGES.md

- Explore saves fitted models separately from the Report's Data packet. Use
  `run.model(...)` to open a saved model and read its Model card.

### Build notes

- Codex Standards and Spec review findings are recorded below. The final Spec pass confirmed
  model release, canonical run-folder checks and digest agreement by inspection.
- The writer hashes the open temporary model file using `hashlib.file_digest`. Checkpoints
  have a path helper with a missing-file result. The loader hashes the same bytes it reads to
  deserialize, so replacing that check with a separate path read would break the guarantee.
- The [beginner reader's implementation pass](../reports/42-beginner-reader.md#beginner-reader-report-for-ticket-42)
  covers the live output and refusals. The wording now tells the reader how to recover with a
  backup or a new explore run, what the refit leaves on disk, and what the link function means.

- Review fixes: the runner now takes one Target's model result at a time while keeping the
  all-Target Decision checkpoint. It pops each fit before writing it, including a regression
  check that neither the next write nor the next Target holds the previous fit. The returned
  model no longer keeps the refit's rows. The reader checks that the card and index agree
  before loading, so an interrupted publication fails with recovery advice. The inert refit
  fixture updates both hashes, and a separate test checks refusal when they differ.
- Outside Files: `records.py` includes the model handoff in the runner's existing Study-item
  list without importing the model suite. `workflows.py` gives the runner, Dashboard and
  loader the same run-folder pattern. Both changes preserve the existing callers' behavior.
- Codex build: the user approved the model writer (2026-12-07), alongside D20 Q17's
  earlier approval for the loader. The policy allows the two sites by function and
  operation. Each models piece hands the runner its fits. The runner saves one pickle
  at a time outside the Data packet, records its SHA-256 in the index and card, then
  drops the fits before checkpointing. The compatible loader verifies the exact file
  bytes before reading them. If the libraries cannot read those verified bytes, the
  saved profile and settings give the original rows and seed for the requested refit.
- Reused the tests-phase diff. The obsolete stub-only test in
  `tests/toolbox/test_public_names.py` moved to the opened-model exercise in
  `tests/toolbox/test_predictions.py`. The changed-hash and outside-path tests now
  use inert fixtures. The focused runner test was red at the missing handoff, then
  passed. All 16 model-reuse tests passed, including agreement on the Validation rows
  for OLS, Logit and kNN.
- Integration checks updated the timing test's callable, kept the Explore helpers out
  of the Workflow step list, and covered the new handoff in the exact records test.
  Predictions follows the repository's dataclass spelling and uses an internal sentinel
  for the unreadable-file outcome. The affected tests and all 17 model-reuse cases
  passed after those fixes. The benchmark-generated bytecode behind the audit failure
  was removed, and all 1,169 repository checks passed on dev.
- Dev's pre-commit suite passed (5,267 passed and one skipped). With `--full` on the
  integrated tree, 5,374 passed, one skipped, and one expected failure. An unchanged
  missing-data scaling test exceeded its 2.5× time ratio in that run (2.58×) and passed
  immediately on its own. The threshold and implementation were left as written.

- Tests phase: `tests/toolbox/test_predictions.py` (new: `Run.model` load, refit, refusals and printout on a narrowed explore run of a small synthetic Study, about 45 s to set up; the one loader `predictions.load_model_file(study_folder, path, sha256)`), `test_steps_explore.py` (the models step hands each fit to the runner as `steps_explore.ModelToWrite(target=, fit=)` and writes nothing; `<run>/models/<target>/<model>-<predictor_set>.pkl`, none in the packet; `models/models.json` maps each path under `models/` to its SHA-256, and the card's `sha256` holds it), `test_run.py` (the runner saves handed models with their hashes; `scaling` flat peak as models double 4 to 8; the stub refusal test now expects a refusal naming the Target), `tests/repo/test_offline_policy.py` (exactly one `ALLOWED` entry covers a pickle load: `predictions.py`'s `load_model_file`, "dynamic code", its reason naming the hash and the runs). For the builder: the refit test reaches `FittedModel._fit` (a `suite_models.FittedModel`) and, on a refit, `_rows` (its `ModelRows`) until 44's `predict(path)` can stand in; the refit path is checked by making a hash-matched file the libraries can't read (`models.json` rewritten), so the loader checks `models.json`; `pickle.dump` is a "dynamic code" finding too, and the user OK'd one entry, for the loader, so a second (saving) entry is the user's to OK; `tests/toolbox/test_public_names.py`'s `test_until_it_is_built_a_fitted_model_refuses_to_predict_or_give_its_card` (outside Files) needs its card half updated once `card` is built.
- Implement phase: blocked before any code. Adding the loader's `ALLOWED` entry (`eda_helper/predictions.py`, `load_model_file`, "dynamic code", `pickle.*`) to `tools/offline_policy.py` was refused by the permission check, and the offline hook judges every edit by the main checkout's policy, so `load_model_file`'s `pickle.load` can't be written in a worktree until dev holds that entry. Saving needs `pickle.dump`, which is a second "dynamic code" site the user hasn't OK'd. To unblock: the maintainer lands the loader entry on dev, and the user OKs (or turns down) a saving entry, such as `predictions.py`'s `write_model_file`, so both pickle sites stay in one module. Plan for the builder after that: the runner writes each `ModelToWrite` as its piece's result is taken, before the Artifacts, streaming one pickle to its file at a time, then hashing the file; it records the hash in `models/models.json` and on the card (`sha256`), and drops the fits from the result. The refit goes through `steps_explore` with the models step's `profile:models` setup, fitting only the one model asked for.
- Fix phase: still blocked, no code written. Dev (`e4db6c8`) still has no `ALLOWED` entry for the loader's `pickle.load`, and the user hasn't OK'd a second one for saving's `pickle.dump`, so every failing test except the row loop one waits on those two policy entries. The row loop failure (`report_explore.py`, a map with a callable) was already broken at this worktree's base `83d0aa8` and is fixed on dev by `16fd19e`, so it goes away when the ticket merges onto dev.
- Review fixes: `test_run.py`'s twice-written models step setup is now one helper, `put_models_step(monkeypatch, count)` (it takes in `handing_models`); `test_predictions.py`'s `Saved` is renamed `FinishedRun`, since it holds a finished run's Study and run folders. No expectation changed. Every Spec finding is the unbuilt implementation, which stays blocked on the two `ALLOWED` entries (the loader's, which the user OK'd, isn't on dev yet; saving's `pickle.dump` the user hasn't OK'd).
- Declined: the private reads (`run._folder`, `FittedModel._fit`, `_rows`) stay until 44's `predict(path)` exists, as the tests phase's note says. Moving the `models/<target>/<model>-<predictors>.pkl` layout behind one helper shared by three test files would need a shared module outside Files; each file builds the path once and checks what the runner wrote. The `rsplit("-", 1)` split is safe because a predictor set name (the explore step names them `full` and `pruned`) has no "-", and that is the only part it splits off.
- **Beginner reader** (opus): [report](../reports/42-beginner-reader.md), saved verbatim but for its worktree path, written relative to the repo since no tracked file holds an absolute path. It read the stub docstrings only, since no printout or refusal is written yet, so the Done-when line still needs a read of the real printout and refusals once they exist. Changed from it (stops 1, 2, 3, 4, 6, 7): a changed file "is refused, saying so, and is never fitted again in its place"; `predictors` names the fit's Predictor set (the card's `predictor_set`), and the Leaderboard's "ols (full)" is `model="ols"`, `predictors="full"`; a kNN or baseline model's saved file holds Training rows, so `models/` is kept out of the Data packet and out of what the user shares; the card's JSON copy is named by its path, and its hash by its key, `sha256`. For the implementer: stop 5 (the module docstring's "Neither is built yet" once `card` works, and `Run.model` promising a `predict` that refuses until 44), stop 8 (a refit's printout says why the file couldn't be read and that it used the run's Run file, Clean dataset version and seed) and stop 9 (a run that fitted no model is refused saying its Workflow fits none). Left for the user: "exactly" for a refit under other library versions, and "unchanged since the run" for a hash checked against `models.json` beside the file.
