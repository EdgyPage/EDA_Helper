# Measure Workflow runtime growth

On dev, run the serial benchmark on an otherwise idle machine. It generates three synthetic
Studies from the same seeds, doubles the order rate between points, and runs Prepare for orders
and staffing, followed by Describe, Explore, Periods, Effects, Experiment and Forecast. The
middle point is the baseline. The measured sweep includes Workflow execution and Report
generation. The test creates its synthetic inputs before timing. The profile records the actual
Raw row counts, Run file settings, software versions, per-step stated operation estimates,
final Decisions, model fit routes, and the observed times used to compute ratios. For each run
it also records each sitting's seconds (one call of `go`), its Reports' seconds apart from
analysis, and each model's fit and predict seconds and calls by step and Target, with the
search's total.

```powershell
New-Item -ItemType Directory -Force .pytest_cache
$profileRevision = git rev-parse HEAD
.venv/Scripts/python -B -m pytest --full -n 0 -s --workflow-growth-out .pytest_cache/runtime-profile.json --workflow-growth-revision $profileRevision tests/toolbox/test_workflow_growth.py
```

Use a fresh output filename. Supply a revision for a clean checkout that matches it. The default
starting order-rate scale produces about 6,250, 12,500 and 25,000 Raw orders. Use
`--workflow-growth-scale 5` to measure about 250,000, 500,000 and 1,000,000 Raw orders. Pick a
range near the proposed workload, especially when larger fits cross a sample cap or select a
different algorithm.

The standard benchmark declines optional Explore model and fill proposals at all three row
counts. To estimate the work from accepting them, generate a second profile with
`--workflow-growth-accept-model-additions` and a fresh output filename. Compare the recorded
Explore seconds at matching row counts on the same machine. Divide those seconds by the
default profile's Explore seconds at that row count for the workload ratio. Each preview
uses its own middle point as its baseline. Each profile records which choices were taken.

The benchmark uses the normal resample policy by default. Use `--workflow-growth-resamples 20`
for a shorter check that every Workflow and the preview can finish. The resulting profile
describes that resample count. Use a profile measured with the settings for the sweep you want
to estimate.
Run summary operation estimates use the run's resample count. If a step records its own
count, that count takes precedence for the step's estimate.

The profile reports the observed Workflow and serial sweep ratios for adjacent row counts,
which are roughly double. To turn a known growth
expectation into a regression check, add an option such as
`--workflow-growth-bound prepare=2.5`; repeat it for the other Workflows as needed.
Use bounds supported by the methods, fit routes and workload being tested. The test still
saves the profile when a measured ratio exceeds a bound.

```powershell
.venv/Scripts/python -B -m eda_helper.runtime_growth .pytest_cache/runtime-profile.json --rows 20000 --columns 40
```

## The every-model profile and its history

The Runtime profile is the dev-side benchmark later work compares with. Add
`--workflow-growth-every-model` and Explore names every model whose tier is neither "always
run" nor out, fits one Target of each type (a number, a count, yes/no, an ordinal, a category
and a time-to-event Target), and accepts the models step's Proposals, so the second pass is
measured too. The test fails, after saving the profile, if a named model or a Target type was
never fitted. A starting scale of 0.05 makes about 2,500, 5,000 and 10,000 Raw orders, enough
for every model and Target type to run.

```powershell
$profileRevision = git rev-parse HEAD
$profileName = "runtime-history/$(Get-Date -Format yyyy-MM-dd)-$($profileRevision.Substring(0, 7))"
.venv/Scripts/python -B -m pytest --full -n 0 -s --workflow-growth-every-model --workflow-growth-scale 0.05 --workflow-growth-out "$profileName.json" --workflow-growth-revision $profileRevision tests/toolbox/test_workflow_growth.py
.venv/Scripts/python -B -m eda_helper.runtime_growth "$profileName.json" --report "$profileName.md"
```

The report compares the Workflows against each other (each run's seconds split into analysis,
Report and the rest, by sitting), the steps within each Workflow, and the models within
explore, at each row count with how each grew between counts. Commit both files to
`runtime-history/`, one profile and its report per measured commit, as `ci-history/` keeps CI's
runs. The folder stays on dev; the export to `main` leaves it out. Measure from a clean
checkout of the commit the revision names.

After committing a new baseline profile, write the rates the Toolbox ships from it:
`.venv/Scripts/python -m eda_helper.runtime_growth runtime-history/<profile>.json --rates
eda_helper/rates.json`, and commit the file. It holds each Workflow's steps' seconds per
million Operations at the lowest, median and highest of the profile's runs, from which a
first run's Run plan estimates its time on the reference machine. It names only the
reference machine and the profile's commit.

Quote the table with its profile name, measurement date, reported revision, baseline size,
and measured range. The sweep ratio
weights each Workflow by its share of the baseline runtime. If every Workflow gets the same
speedup on a new machine, that factor cancels out. Changes in relative CPU, memory, or disk
speed can shift the mix. Compare profiles only for the same workload and settings, and collect a
new profile for changes in width, model settings, or any other major driver of growth.
