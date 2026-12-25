# 24: The first Replay script: one plain model, end to end

Type: task
Status: resolved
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
- **Tests phase.** `tests/toolbox/test_replay_script.py` (new; its docstring states the shapes) tests two seams:
  `replay_script.write_script(recipe)`, a new `eda_helper/replay_script.py`, which writes the script beside the recipe's
  path; and what an explore run leaves in its packet, `replay/<model>.json` and `.py` and `README.md`, whose script runs
  in a Python that refuses `eda_helper`. Until that module exists the file fails at its import; with an empty stand-in, all
  18 tests fail as the recipe, script, README, Report's line or guide entry is missing. With a throwaway fake builder, all
  but those of the Report's line and the guide entry passed, so the tests can be met.
  - Outside Files, as the maintainer's comment says: the test file's two `ALLOWED` entries in `tools/offline_policy.py`.
- **For the implement phase.**
  - `_refresh_packet` leaves files a new Report no longer writes in the run's `packet/`, so an old script stays there. The
    test of a Study made before 0.6 fails on that.
  - The script runs from the run's `packet/` and from the published `report-.../packet/`, and must find the Study from both.
  - The hash and row numbers come from prepare, so a Study made before 0.6 needs prepare again too, then explore. The test
    asks only for one sentence with "Replay script" and "explore again".
  - `rows.csv` doesn't say which rows the Split left out, or their weights; `models_read:<target>` marks the rows read.
  - Not tested, as the ticket doesn't say: a Study with a Cleaning script (`packet/cleaning/`), and the prediction interval
    the draft also checks. A script that skips a Cleaning script would score other data.
  - To do once the tests pass: the test file's time in `tests/file_seconds.json`.
- **Implement phase.** Built `replay_recipe.py` (what explore writes), `replay_script.py` (the builder and its `STEPS`, one
  entry a step for 25 to add to) and `replay_functions.py` (the code copied into a script). All 18 tests pass, and two
  other small Studies made by hand, one with the search on, matched too. Choices the ticket left open:
  - Only a shallow tree on plain settings, of a number Target, gets a script. One whose models read anything a script can't
    make yet (a Cleaning script, a filled number, an interaction, a feature kind outside the eight `_FEATURE_STEPS`) gets
    none, and the Report says why. So the example Study may get none until 25.
  - `rows.csv` gains `left_out` and `weight`, as the script needs both when the Clean dataset is gone. The script leaves out
    the prediction interval, and compares the versions of Python, numpy, pandas and scikit-learn alone.
  - A gap under a billionth of the Target's usual miss counts as 0, since a share of a score near 0 means nothing.
  - Outside Files, each needed: `clean_dataset.py` (`CleanOrigin` moved there from `report_publish.py`, which passed its size
    bar); `test_trace.py` (that name, and `rows.csv`'s two columns); `guide.html` built again; `file_seconds.json`. New
    `tests/toolbox/test_replay_functions.py` holds the script's reading of a CSV file, a folder and a zip to prepare's.
  - Found, not fixed: in a timestamp column that mixes times with and without a zone, pandas gives a time without one the zone
    of the row before it, in prepare too. A script may then read such a column otherwise than prepare did.
- **Fix phase.** The guide entry no longer uses three words the glossary avoids. Outside Files: `tests/repo/test_build_guide.py`'s
  `IDEAS` gains `replay-script`, and its test is now `test_the_ideas_have_their_entries`, as there are nine; `guide.html`
  built again.
- **Review fixes.** Fixed:
  - Data that differ: a changed Raw data file is named even where another is gone, and a CSV file added to a folder since
    the run is named. A Clean dataset with a part gone, or a file that can't be opened, ends in one plain sentence.
  - A published score with no finite value, such as R squared of a constant Target, stays out of the recipe.
  - Names, as the review asked. `ROWS_FILE` and `REPORT_PREFIX` are written once, in `replay_script.py`, which
    `report_publish.py` reads. `_write_origins` is now `_write_reproduction`. The text cleaning loops over values less.
  - New tests of these are in `test_replay_functions.py`.
- Declined, each with why:
  - The dicts a script hands on stay plain: a script holds only functions, so its reader has no class to look up. The
    docstring of `replay_functions.py` now says so.
  - The script still reads a CSV file line by line, as blank lines and ragged rows must be numbered as prepare numbers them,
    and loops over a category's distinct levels to number them as they first appear. Measured here on 1,000,000 rows of four
    columns, two of them all distinct numbers and one an identifier: 2.2 s to read, 7.6 s to read and clean. No scaling
    test was added: each step passes over the rows once.
  - `modelled_targets` stays in `replay_recipe.py`: both modules need it, and `report_publish.py` already imports that one.
  - `replay_functions.py` repeats the Toolbox's cleaning, pooling and scoring, as D26 has a script stand alone. The tests
    that run a script against the published scores, and that hold its reading to prepare's, guard the copies.
  - `_DAY_OF_WEEK` repeats the id `suite_transforms.py` builds, a file outside Files. If the id changed, the column would
    fail `_is_made_again`, and the Report would say why there is no script.
  - That only a plain-fit tree of a number Target has a script stands until 25, as the implement phase's note says.
- **Wording phase.** The beginner reader's report is [reports/24-beginner-reader.md](../reports/24-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds none).
  - **Fixed, wording only.** Stops 1 (each score is defined in the script's `number_scores_of`, which the script, README
    and guide point to), 3 (the table says what a difference is, and the last line under it names the score), 4 and 5
    (what the count counts, and what else differs is led in), 8 to 11, 13, 14, 15 and 17 to 21. `guide.html` built again.
  - **Not changed.** Stop 22: the heading is the guide template's, the same in every entry. Of 4, the ends of the
    intervals stay in the table, as each is compared.
  - **For the user,** as each would change what a sentence claims: stops 2, 6, 7, 12 and 16, and the three sentences the
    report says claim too much. On 16: a row can also be left out because its Unit is in another part.
- Still owed: the user's reading of the script.

### Rows for the one-function table

| Task | The one function |
|---|---|
| What prepare saved with a Clean dataset of where it came from | `clean_dataset.read_clean_origin` (0.6's 24) |
| Each Target explore modelled, with its profile and models record | `replay_recipe.modelled_targets` (0.6's 24) |
| The recipes and Replay scripts of a run, in its Data packet | `replay_recipe.write_replay_scripts` (0.6's 24) |
| A Replay script from its recipe | `replay_script.write_script` (0.6's 24) |
