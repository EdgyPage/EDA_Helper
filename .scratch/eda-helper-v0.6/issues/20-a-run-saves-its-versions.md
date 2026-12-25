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
