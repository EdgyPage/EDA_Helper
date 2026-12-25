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
- 2026-12-25, **maintainer's answers.** To the stops the wording phase left for the user:
  - A third ending, "Not reproduced", where the script had nothing to work from: data not found, a missing column, a
    file it can't read, or no `rows.csv`. It opens with a capital, since the reason after it is a sentence and a test
    holds the last line to one.
  - `PACKAGES` now comes from the script's own import lines. A test holds it to what the script imports.
  - `DAY_OF_WEEK_ID` is written once, in `suite_transforms.py`, a file outside Files. This replaces the review's answer
    on `_DAY_OF_WEEK`.
  - 25's Comments hold the timestamp column that mixes zones, and what gets no script yet.
  - Left, as it is outside Files: `test_every_python_file_of_the_toolbox_is_imported_above` in `test_public_names.py` fails
    on this branch alone, since `links.py` isn't in its list. dev's copy already lists it, so merging dev mends it.
  - The user's example, a made Study of 2,000 orders with its script and two outputs, is in the git-ignored
    `Prototype/replay-script-2026-12-25/`.

| Where | Before | After |
|---|---|---|
| No data found (stop 2) | "raw/orders.csv and the Clean dataset clean-orders-1 are gone, so the model and its scores couldn't be made again." | "Not reproduced: This script looked in the folder <Study> for raw/orders.csv, or else the Clean dataset clean-orders-1, and they were not found there. If the Study is somewhere else, run the script again with the Study's folder after its name, in quotes." |
| No Raw data file (stop 2) | "raw/orders.csv is gone, so this starts from ..." | "raw/orders.csv was not found in the Study's folder, so this starts from ..." |
| Any early end (stop 6) | the reason alone | "Not reproduced: " and the reason |
| Script's opening (stop 7) | "It warns about whatever differs from the run ... and carries on to the end." | "It warns about whatever differs from the run ... and carries on. It ends early only where it has nothing to work from, such as data that isn't where it looks or a packet without rows.csv, and then says what is missing." The guide, `CONTEXT.md` and `CHANGES.md` say the same. |
| Report, older data (stop 12) | "There is no Replay script, because clean-orders-1 was prepared before EDA Helper 0.6 ..." | "No model fitted on clean-orders-1 has a Replay script, because that data was prepared before EDA Helper 0.6 ..." |
| Script's step 1 (stop 16) | "A row marked as left out is in none of them, since it is too close to another part." | "A row marked as left out is in none of them: its date is too close to another part's, or its Unit (what a row is about, such as one customer) has rows in another part too." |
| Versions alike | "The Raw data and the software versions are the run's own." | "The versions of Python, numpy, pandas and scikit-learn are the run's own." and "Each Raw data file is the one the run read." |
| README, on what it makes | "from the Raw data to the last score" | "It takes as given what the run chose (the Split, how to read each column, the list of Predictors and every setting), and works out again the cleaned values, the Predictors made from them, the fit, the predictions and the scores." Also in the script's opening. |
| Guide, on a match | "A match means that the Report's scores follow from the data by the steps in the script." | The README's sentence, then "So a match means that the Report's scores follow from the data and those choices, not that the choices were good ones." |

- Still owed: the user's reading of the script.

### Rows for the one-function table

| Task | The one function |
|---|---|
| What prepare saved with a Clean dataset of where it came from | `clean_dataset.read_clean_origin` (0.6's 24) |
| Each Target explore modelled, with its profile and models record | `replay_recipe.modelled_targets` (0.6's 24) |
| The recipes and Replay scripts of a run, in its Data packet | `replay_recipe.write_replay_scripts` (0.6's 24) |
| A Replay script from its recipe | `replay_script.write_script` (0.6's 24) |

- 2026-12-25, maintainer. The [byte check](../../byte-check/a2af29e5-7a45a434.md) finds 21 of 3,058 files different:
  `rows.csv`'s two new columns, and the Report's lines on Replay scripts. No number moved. The user has the made
  example, its script (910 lines, the analysis itself about 115) and what it printed with one value changed. Run again
  by the maintainer without the Toolbox: "matches", in 5 seconds.
