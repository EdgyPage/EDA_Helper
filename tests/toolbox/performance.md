# Performance evidence

Use the checks that fit the change. The costly path, the Workflows that call it, and the
outputs they consume determine what to verify.

| Change | Evidence to look for |
| --- | --- |
| Defer work until selection | Compare the selected items and required outputs with the baseline. Count the rows, fits, intervals or rendered items the change avoids. |
| Share an existing result | Confirm that inputs, settings, Split and seed match wherever they affect the result. Exercise an edit that should invalidate it and one that can reuse it. A warning threshold or formatting edit can often rebuild the Report from saved findings. |
| Change the algorithm | Describe how the required work grows before and after the change. Compare values and Decisions on the inputs that distinguish the methods, including ties or missing data where relevant. Use the method's stated tolerance. |
| Bound a batch or stream | Test different batch sizes for result parity. Measure peak working memory as the relevant row, width or item count grows. |

Measure the dimensions that drive the work, such as rows, Predictor count, model count,
Units or resamples. Change one dimension at a time when isolating a cost. Place data generation
outside the measurement. Where the code exposes deterministic counts, verify them alongside
runtime ratios. Measure the fit regimes that matter when a sample cap or solver switch can
change the curve. Keep the observed range and the conditions for extrapolating from it.

Use the shared helpers in `scaling.py` for the existing growth and peak checks. No CI job runs
the scaling tests, so run them all for a change to a step's cost or memory; the passing-test
output can show measured ratios:

```powershell
.venv/Scripts/python tools/run_tests.py scaling -n 0 -rP
```

For whole Workflows, [measure a named baseline](../../docs/runtime-growth.md) and keep its
settings with the result. Cite the measured range, workload and baseline when reporting a ratio.
Keep stated operation estimates distinct from measured work counts and elapsed times.

Optimization agents and builders leave reproduction commands and the smallest relevant
evidence in the test or ticket. Reuse a recorded baseline when its workload matches.
Spec reviewers check the outputs, selections and settings against the promised behavior.
Standards reviewers check that the test exercises the claimed dimensions and that the
reported growth, memory and extrapolation follow from the evidence.
