# 24: The first Replay script: one plain model, end to end

Type: task
Status: open
Blocked by: 20, 21, 23

## What to build

[D07](../decisions.md#d07---the-name), [D19](../decisions.md#d19---another-environment-is-a-warning-and-close-enough-is-good-enough-there).
Start from the draft the user liked: `study_tree.py` on `research/v06-07-can-every-model-replay` at `19f0835`.

- **Two parts** ([D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here)). explore writes a **recipe**, a JSON file of the model's steps
  in order, each naming a function and its parameters, with the published numbers and no row of the data. A **builder**
  reads the recipe alone and writes the script, from a fixed set of functions kept in the Toolbox as source text. The
  same recipe gives the same bytes on any computer. A recipe has a version, and an unknown step or version is refused by
  name.
- The first script is the shallow tree's, self-contained. From the Raw data it cleans, makes that model's
  features, fits, predicts, and scores Validation and Confirmation. It imports no Toolbox code.
- **It reports and never refuses** ([D21](../decisions.md#d21---a-replay-script-reports-and-never-refuses)). Changed Raw
  data, other versions and a number outside the tolerance are warnings, and it runs to the end.
- It opens with what differs from the run, and closes with a short table: each published number, the reproduced one, the
  largest difference, and one verdict. It writes the same result to a small file.
- **A lost Raw data file** ([D22](../decisions.md#d22---a-lost-raw-data-file)): it starts from the Study's Clean dataset
  and says that the cleaning wasn't checked. With that gone too, it shows the published numbers as not reproduced.
- **A Study made before 0.6** holds no hash and no versions. Its packet gets no script until explore is run again, and
  the Report says so in one line, by [D23](../decisions.md#d23---the-topics-left-open-join-06).
- Where it can't go on, such as a missing column, it says why in one plain sentence.
- Comments say why each step is there, for an analyst who hasn't read the Toolbox. The packet's README says how to run it.
- The script is built from parts, one a step, that 25 adds to. Replay script enters `CONTEXT.md`.
- The tests run scripts in a Python of their own, which the user approved for the repo's tests alone (D26). The Toolbox
  starts no process.

## Files

A module for the recipe, one that builds a script from it, the functions' source, `tools/toolbox_registry.py`, `report_publish.py`, tests, a guide entry,
`CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests run the script in a process that can't import `eda_helper`: its verdict is that it matches. With
  one changed cell of Raw data, a changed version in its record, or a tampered published score, it finishes each time,
  names that difference, and never gives a bare "matches". A missing column ends it with one plain sentence. With the Raw data file
  deleted it still refits and scores, and says that the cleaning wasn't checked; with the Clean dataset deleted too, it
  names both and claims no match.
- Tests: one recipe gives the same bytes in two processes with other hash seeds, other locales and other line endings,
  and after the recipe is saved and read again; the builder reads no Study, clock, version or environment.
- The user has the script to read, and the beginner reader has read it.

## Comments

- 2026-12-25, maintainer. The draft is `.scratch/eda-helper-v0.6/research/07/study_tree.py` on that research branch: read it
  with `git show research/v06-07-can-every-model-replay:<path>`, and never merge the branch. What earlier tickets give:
  `packet/versions.json` (20), each Raw data file's hash and each row's source and number (21, `trace.json`, `rows.csv`),
  and `model_weights.py`, whose code is copied as text (23). A test file that starts this same Python needs its own two
  `ALLOWED` entries, worded like `test_model_weights.py`'s: D26 covers them for the repo's tests alone.
