# Measure Workflow runtime growth

On dev, run the serial benchmark on an otherwise idle machine. It generates three synthetic
Studies from the same seeds, doubles the order rate between points, and runs Prepare for orders
and staffing, followed by Describe, Explore, Periods and Effects. The middle point is the
baseline. The measured sweep includes Workflow execution and Report generation. The test
creates its synthetic inputs before timing. The profile records the actual Raw row counts,
Run file settings, software versions, per-step stated operation estimates, final Decisions,
model fit routes, and the observed times used to compute ratios.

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

Quote the table with its profile name, measurement date, reported revision, baseline size,
and measured range. The sweep ratio
weights each Workflow by its share of the baseline runtime. If every Workflow gets the same
speedup on a new machine, that factor cancels out. Changes in relative CPU, memory, or disk
speed can shift the mix. Compare profiles only for the same workload and settings, and collect a
new profile for changes in width, model settings, or any other major driver of growth.
