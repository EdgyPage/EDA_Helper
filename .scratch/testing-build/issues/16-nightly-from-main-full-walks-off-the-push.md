# Nightly from main, the full walks off the push

Type: task
Status: resolved
Blocked by: 06

## What to build

The user, 2026-12-14: "Let's do the route 2 option for nightly CI with main pointing to dev. That
way we can take CI pressure off of our pushes." GitHub runs a scheduled workflow only from the
default branch, `main`, which holds no workflow; and every push walks the full-size example on
all four configurations, which is what the walk groups, the shard guard and 14 work around.

- **The export ships `.github/workflows/nightly.yml` to main**, one file, the same bytes as
  dev's (one source, kept on dev): the schedule fires from main and the job checks out dev, as
  it does today. main's tree checks (local paths, offline, code audit) read it like every shipped
  file; README and AGENTS.md's "main holds" lists name it.
- **A push runs `run_tests.py standard`** (every test but the full-size walks) on all four
  configurations, sharded as today; the scaling tests stay on the push.
- **The nightly runs the full-size walks on all four configurations** (`--full`, the tests
  `standard` leaves out, sharded if one job can't hold them in its limit), and the memory test
  on 3.12 at the floors as now, with no walk cache. A failure there is a red nightly the export
  already refuses (04).
- **The shard guard** reads the push's plan (the `standard` level) against 15 minutes; the
  nightly's jobs keep their 60-minute limit.
- `run_tests.py`'s docstring and dev.yml's and nightly.yml's headers say which tests run where.

## Files

- `.github/workflows/dev.yml`, `.github/workflows/nightly.yml`
- `tools/export_main.py`, `tests/repo/test_export_main.py`
- `tools/run_tests.py`, `tests/repo/test_run_tests.py`, `tests/repo/test_requirements.py`
- `docs/main-readme.md` only if it lists main's files

## Done when

- An export to a scratch folder holds `.github/workflows/nightly.yml`, byte for byte dev's, and
  main's tree checks pass on it.
- The push's plan holds no full-size walk, and each push shard fits the 15-minute guard (its
  xfail lifted, if so).
- Every test still runs somewhere: the push's tests and the nightly's together are `full`'s,
  shown by a test.
- The `code-review` skill has run with this ticket as its spec.

## Comments

- Tests phase: `tests/repo/test_run_tests.py` pins the CLI seam `run_tests.main`, with pytest.main stubbed: `standard [--scaling] <pytest options>` (options passed on; `--scaling` adds test_scaling.py and keeps the scaling mark) and a new `nightly <pytest options>` entry (`--full`, exactly full's files less standard's, no memory test); the push guard (`test_the_repo_s_push_shards_..._15_minutes`, xfail lifted: about 12 min now), `plan` printing the push's plan with no full-size walk reader, and push + nightly + nightly.yml's memory job covering every (file, mark kind) `full` runs. `tests/repo/test_requirements.py` pins dev.yml's `python tools/run_tests.py standard --shard ${{ matrix.shard }}/K --durations=0 ${{ ... && '--scaling -rP' || '' }}`, nightly.yml's walks job (4 configurations, `python tools/run_tests.py nightly`, optional shard matrix, 60 minutes, `ref: dev`, the dispatch-or-changed `if`) beside the unchanged memory job, and both headers. `tests/repo/test_export_main.py` pins `.github/workflows/nightly.yml` as a shipped file (required, after the README template in `shipped_sources`, byte for byte, tree checks on dev's real file, a local path in it refused; dev.yml stays outside the allowlist).
- Implement phase: `tools/run_tests.py` gains `push_arguments(scaling)` (`standard`, or with `--scaling` `-m "not memory"` over standard's files plus `SCALING_FILE`), `nightly_arguments()` (`--full -m "not memory"` over every file standard leaves out), `tests_of` (each entry's pytest arguments, options passed on) and `run_pytest`; `plan` and the guard read the push's scaling job's files (about 12 min a shard). dev.yml runs `run_tests.py standard`; nightly.yml gains a `walks` job on the four configurations, unsharded (the plan puts the nightly's files at about 29 min in one job, the end-to-end group alone, so shards would not shorten it), no walk cache. Left open, chosen: the nightly keeps the scaling mark (the union test needs it), so the scaling tests in full-size walk readers and test_scaling.py run nightly on all four configurations too. `tools/export_main.py` ships `NIGHTLY_WORKFLOW` (`DEV_FILES` = root files + it, required, allowlisted, extracted); `docs/main-readme.md` lists it. The tests phase's synthetic nightly.yml in test_export_main.py gained `permissions: contents: read`, which the code audit requires of any workflow main holds; a comment in test_requirements.py was rewrapped to 96 columns. Not done (outside Files): AGENTS.md's opening "main holds" list does not yet name nightly.yml.
- Fix phase: `tests/repo/test_build_guide.py`'s unchecked-guide export test gained a synthetic `.github/workflows/nightly.yml`, which the export now requires; test_requirements.py's helper `tests_run_by` renamed `run_by` so pytest no longer collects it.
- Review fixes: `tests_of` renamed `pytest_arguments_for`; `push_arguments` and `nightly_arguments` now share `_keeping_scaling(files)` (replacing `_marks_left_out(kept=...)`), which holds the `--full -m ... files` shape once.
- Declined (Standards): `pytest_arguments_for` returning None for a non-test entry stays: `main` tries the test entries first and falls to `plan`/`measure`/`history`, one `if`; a refusal would need a second switch on the entry.
- Declined (Standards): the entry string switched on in both `pytest_arguments_for` and `main` is two disjoint sets of entries (test runs, other tools), not one switch repeated; `--scaling` is the one flag `standard` reads, a parser for one flag would add more than it holds.
- Declined (Standards): `shipped_sources` keeps `NIGHTLY_WORKFLOW` after `README_TEMPLATE` rather than `*DEV_FILES`, since its docstring and the tests phase's test pin that build order.
- Declined (Standards): nightly.yml's comments naming dev's tools stay: the file runs on dev's checkout (each job checks out dev), so its paths are dev's; main's README says main holds it only for GitHub's schedule.
- Open for the user (Spec): AGENTS.md's opening "main holds" list should name `.github/workflows/nightly.yml`; outside Files, left undone. The nightly keeping the scaling mark (scaling tests also run nightly on four configurations, while the spec says they "stay on the push") is the user's to confirm; the union-of-`full` test needs it, since scaling tests inside full-size walk readers run on no push; keeping them on the push instead would put those walks back on it.
- Fix phase (quantile fits): `test_steps_explore_quantiles.py::test_each_quantile_model_is_fitted_once_by_the_models_step_and_only_predicted_after` fails on dev at ec1b2dc too: this ticket changes nothing under `eda_helper/` or `tests/toolbox/`. A trace shows the extra 0.5 fit is `quantile_median` fitted `with interactions` (`steps_explore_interactions._with_interaction_fits`): only `quantile_p90` is in `NOT_COMPARED_ROWS`, so the median now ranks among the top `interaction_models` on Validation, likely since dev's b1f3455 changed what a picked seed draws. The test's expectation, or its comment that "the quantile models are not compared", needs fixing outside this ticket's Files; left undone.
- Maintainer, 2026-12-14: the nightly keeps the scaling mark, so a scaling test inside a
  full-size walk file runs there on all four configurations; every other scaling test stays on the
  push, as the Done-when's "together `full`" test needs. AGENTS.md's "main holds" list gains
  `.github/workflows/nightly.yml` in 11, which owns AGENTS.md. The one failing test,
  `test_steps_explore_quantiles.py`'s quantile-fit count, fails on dev at ec1b2dc too, not from
  this ticket; it is fixed on dev as its own commit before this merges.
