# Baseline-relative runtime for every Workflow

Type: task
Status: resolved
Blocked by: 50

## What to build

- Measure Prepare, Describe, Explore, Periods and Effects through their normal Workflow entry
  points with controlled synthetic workloads. Sweep rows at fixed width and settings. Reuse
  the focused tests for independent growth in columns, resamples, models and other counts.
- A named baseline includes the Toolbox revision, row and column counts, Workflow settings,
  fit and resample choices, and the run order. Preserve per-Workflow work counts, measured
  growth ratios and the aggregate ratio in a citable local record.
- Give an analyst a preview for a comparable proposed workload before launching it. Show the
  expected multiple of the baseline for each Workflow and for the serial sweep. Weight the
  aggregate by the baseline's measured work time per Workflow. Say which dimensions are
  covered, and identify interpolation, extrapolation and unavailable estimates in the output.
- Keep growth checks and any runner limit distinct. Use the operation counts and sample caps
  that explain each curve. Exercise the algorithm regime on each side of a relevant switch
  before claiming growth across that switch.

## Files

- `tests/toolbox/test_workflow_growth.py`, `tests/toolbox/test_runtime_growth.py` and
  `tests/conftest.py`, using the synthetic example and Workflow execution helpers.
- `eda_helper/runtime_growth.py` and `tools/toolbox_registry.py` for the shipped command
  `python -m eda_helper.runtime_growth`. The collector reuses the Run summary fields.
- `docs/main-readme.md` and `docs/runtime-growth.md` for using, generating and citing profiles.

## Done when

- Every shipped Workflow has a measured baseline and doubling check, with deterministic work
  checks where counts are available. Reports identify settings that can change the curve.
- Before a run, a comparable configuration can be expressed as a multiple of the named
  baseline. Tests cover the baseline at 1×, changed size, aggregate weighting, a size outside
  the measured range, and an incompatible workload.
- A local example contains actual measured ratios and can be cited without exposing local paths
  or data. The two review axes and beginner reader have checked the feature.

## Comments

- Tests phase pins `runtime_growth.compare_rows` for five Workflows, including a named
  measured baseline, baseline-weighted sweep ratios, log-log interpolation and extrapolation,
  common clock-factor invariance, and refusal of incomplete or invalid profiles. Ruff passed.
  The targeted pytest run is red because the `eda_helper.runtime_growth` module is pending.
- Implementation adds `runtime_growth.compare_rows` and registers its offline preview.
  The preview checks the profile schema and requested width, labels the proposed row count
  against the measured range, and gives each Workflow and the serial sweep in multiples of
  baseline time. It includes the profile name, measurement date, software and source revision
  when recorded. Applying the profile assumes an unchanged workload, model and run settings.
  A switch in fit or sample regime calls for measurements in that regime before relying on
  the extrapolation. The deterministic projection tests and a separate CLI smoke check passed.

- Beginner-reader review recorded in [the reader report](../reports/54-beginner-reader.md).

- The opt-in 20-resample profile ran every Workflow at 6,327, 12,548 and 25,068 rows,
  and the offline command used that output for both measured and interpolated comparisons.
  The 25,068-row sweep was 1.47 times its 12,548-row baseline. The 20,000-row preview
  estimated 1.29 times the same baseline. See [measurements](../reports/54-runtime-profile.md)
  for each Workflow, route evidence and the Prepare reruns (1.36? and 1.40?).
- The standard checks now cover a stated-work growth case for every Workflow. The opt-in
  benchmark records per-Workflow and total observed growth and can enforce explicit bounds
  while retaining the full profile. The default-resample benchmark was stopped before its
  first complete sweep and remains part of the performance calibration in ticket 23. The
  preview and measurement tooling have no dependency on the later formatting changes.
- The ordinary regression suite passed on dev with 5,355 tests and one skip at the SciPy
  library floor. This includes the deterministic growth checks and the pre-run preview tests.

### For CHANGES.md

- Preview the expected time of a comparable Workflow or serial sweep as a multiple of a
  recorded baseline, with the measured range and any observed model-route changes.
