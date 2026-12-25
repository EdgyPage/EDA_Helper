# 20: Every run saves the versions it ran on

Type: task
Status: resolved
Blocked by: -

## What to build

[D11](../decisions.md#d11---a-run-saves-the-versions-it-ran-on-and-a-replay-uses-them) and
[D12](../decisions.md#d12---threadpoolctl-is-approved).

- Record Python, each library, the matrix library and its processor code, the threads and the system, once a run, from
  one function (`run_summary.py` reads library versions today).
- The packet gets them as data and as a `requirements` file of exact pins.
- `threadpoolctl` enters `OPTIONAL_LIBRARIES` in `tools/toolbox_registry.py`, for this use alone. Without it the run says
  that the matrix library isn't known and carries on.

## Files

`run_summary.py`, `report_publish.py`, `model_cards.py`, `tools/toolbox_registry.py`, `requirements-dev.txt` if a pin is
needed, tests, `CHANGES.md`.

## Done when

- Tests: with and without `threadpoolctl`; the file's pins equal the versions imported; no user name, path or computer
  name is recorded.

## Comments

- **Tests phase.** The seams are `run_summary.software_versions()`, which gains "Matrix library", "Processor code",
  "Threads" and "System" after the libraries (`test_run_summary.py`); `report_publish.publish`, whose packet gains
  `versions.json` (the same pairs, as an object) and `requirements.txt` (`test_report_publish.py`); every Model card's
  `versions`, those with a formula or rules too (`test_model_cards.py`); and `OPTIONAL_LIBRARIES`
  (`test_toolbox_registry.py`, `test_requirements.py`). The tests replace `threadpoolctl` in `sys.modules`, so import it
  inside the function and keep no cache across calls. A Report rebuilt with no step run (`rebuilt=True`) keeps the
  packet's saved versions, since the numbers came from that run.
- **Implement phase.** Built `software_versions()`'s four new entries, `requirements_text`, the packet's two files and
  `versions` on every card, cox's too. Choices left open: Threads is the matrix library's own count and also reads "not
  known" without `threadpoolctl`; where numpy and scipy load different matrix libraries, both are named; the pins are
  the five libraries of `LIBRARIES`, not what those need in turn. No requirements file changed: each already pins
  `threadpoolctl`, which scikit-learn needs.
- **Fix phase.** `versions.json`'s text is joined by an f-string, not `+`. The two tests on user paths write the made-up
  user's name into the path when they run, since the local-path check refuses it spelled out in a tracked file; the
  values and assertions are the same. `test_kept_fits.py`'s
  `test_later_steps_read_twice_the_fits_in_at_most_two_and_a_half_times_the_time` is unchanged: its job reads saved
  fits and calls nothing this ticket changed. Run alone, it went over its 2.5 bound once in 4 runs at the base commit
  (2.71) and once in 5 runs here (2.59), so its timing is noisy at about 0.05 s a job.
- **Review fixes.** Fixed: `versions.json` is written with `indent=1`, as every JSON file is; `_matrix_libraries` uses
  an `if` and clearer names; `_estimator_json` is now `_fit_details_json`; `_run_versions` and `CHANGES.md` say that
  the packet's versions are those of the last sitting that ran a step. Holds, left undone (outside Files): the Software
  list in `report_library.py` calls `software_versions()` itself, so a Report rebuilt after a library upgrade shows the
  new versions beside the packet's old ones. The fix: `library_pages` and `_run_summary_html` take the versions, and
  `_prepare` passes its own through `_write_library`. Declined:
  - Pinning what the five libraries need in turn: D11 asks for each library, and the Toolbox's own requirements files
    are where the rest are pinned.
  - OpenMP threads: D12 approves `threadpoolctl` only for the matrix library, its processor code and its threads.
  - Reading the versions once for each card and once for the packet: one function reads them all, and a card must say
    what its own sitting ran on.
  - Mixing versions in one packet file after an upgrade between sittings: one requirements file describes one
    environment, a test from the tests phase sets that it is the latest, and each card keeps its own model's.
  - A rebuild with no saved `versions.json`: the release raises the Toolbox version, which is in every step's
    fingerprint, so an earlier release's run runs its steps again and saves its versions.
- **Wording phase.** The beginner reader's report is [reports/20-beginner-reader.md](../reports/20-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds no local path). Fixed: stop 4's "processor code" and
  stop 5 (both files follow the last sitting, so an earlier model goes by its card) in `CHANGES.md`, and stop 6's
  "start from that Python" (now a new environment) in the `requirements.txt` header.
- **Left undone, outside Files.** Stops 1 and 2 (`report_explore_cards.py`), 3 (`report_library.py`), 7 and 8
  (`predictions.py`), 9 (`copilot/19-a-model-card.md`) and 10 (`docs/main-readme.md`).
- **For the user, as each changes a claim.** The header's "The library versions this run used" (it pins five
  libraries, at the last sitting's versions); `CHANGES.md`'s "Every run saves the versions it ran on" and "you can
  install the same ones"; and saying what the versions are for (stops 3 and 4).
- **2026-12-25, the reader's stops and the Software list.** Fixed, with edits outside Files that the maintainer asked
  for (`report_library.py`, `report_explore_cards.py`, `predictions.py`, `docs/main-readme.md` and their tests):
  - The Software list no longer reads versions itself. `report_publish` reads or keeps them once and passes the same
    ones to the packet and to `library_pages`, so a Report rebuilt after an upgrade shows the packet's own.
  - The Model card and the Software list share `software_html`: one version to a line, with why one is "not known"
    (stops 1 and 2). The Software list explains the three less usual names (stop 3).
  - A run saved before 0.6 has no `requirements.txt`, so the two refusals (stop 7) name its Run summary instead.
  - `VERSIONS_FILE` and `REQUIREMENTS_FILE` moved to `run_summary.py`, since `predictions.py` reads one too.

  | Where | Before | After |
  | --- | --- | --- |
  | Model card | "Fitted with The Toolbox 0.5.0, ..., Threads 24, System ...." | "Fitted with this software, whose names the Run summary's Software list explains:", then one `name: version` to a line |
  | Model card and Software list, a value not known | (no reason) | "A value reads "not known" where the threadpoolctl package isn't installed or can't read it. That changes no result." |
  | Software list | (no explanation) | "The matrix library does the arithmetic on tables of numbers; numpy and scipy can each load their own. The processor code is the part of that library written for the type of processor the run used. The threads are how many calculations the library can run at the same time." |
  | Refusal, a graph of a saved model | "Use the library versions in the original Run summary, or start a new Explore run." | "Install the library versions `<run>`/packet/requirements.txt lists, or start a new Explore run." |
  | Refusal, a paired difference | "Install the library versions `<run>`'s Run summary lists, or set compare_with to null." | "Install the library versions `<run>`/packet/requirements.txt lists, or set compare_with to null." |
  | `FittedModel.card` | "for any other model, its settings, seed, sample, the libraries' versions and how much each Predictor matters to it" | "For every model, it holds the settings, seed, sample and software versions it was fitted with and, except for cox, how much each Predictor matters to it or why that wasn't measured." |
  | README | (neither file named) | "Two files name the software the run used: `packet/versions.json` lists every version, and `packet/requirements.txt` holds the library versions in the form `pip` installs." |
  | `requirements.txt` header | "The library versions this run used, with Python `<version>`." | "The five libraries the Toolbox imports, at the versions of the run's last sitting that ran a step, with Python `<version>`. Another version can change the last digits of a result." |
  | `CHANGES.md` | "Every run saves the versions it ran on." | "Every run saves the versions its last step ran on." |
  | `CHANGES.md` | "`requirements.txt` beside it pins each library, so you can install the same ones where packages can be downloaded." | "`requirements.txt` beside it pins the five libraries the Toolbox imports, so you can install those versions where packages can be downloaded. Another version can change the last digits of a result. Where the installed libraries can't open a saved model, the refusal names this `requirements.txt`." |
  | `CHANGES.md` | "read "not known"." | "read "not known", which changes no result." |
- **For ticket 30** (2026-12-25). `copilot/19-a-model-card.md`, rule R3, says "`versions` names the libraries used."
  Every card now has `versions`, those with a formula or rules too, and it also names the Toolbox, Python, "Matrix
  library", "Processor code", "Threads" and "System", any of the middle three of which can read "not known".
- **Checks** (2026-12-25). `run_tests.py near d4afd703`: 8,389 passed, 3 skipped, 1 failed, ruff's line length on one
  source line. That string was then split elsewhere, its text the same, and the standard, README, Run summary, publish
  and library test files passed.
- 2026-12-25, maintainer. The [byte check](../../byte-check/d4afd703-c23d347b.md) finds 162 of 3,002 files different: the
  two new files, the Software list, the publication record, and 54 Model cards. Compared field by field, those cards
  differ in `versions` alone.
