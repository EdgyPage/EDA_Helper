### 25 — Expected runtime

- **Reread** at `eda_helper/run_summary.py:783–784`, “Expected time for {workload} relative to {name} at matching settings, using the median of earlier measurements”. I could see the multiplier, but I needed the named run’s duration to work out how long to allow. The nearby estimate in minutes covers counted steps only.
- **Reread** at `eda_helper/report_publish.py:416`, “Generated Topics”, “Rebuilt Topics”. I expected zero rebuilt Topics on the first publication. Apparently every freshly written Topic counts as rebuilt, even on the first run.
- **A moment** at `eda_helper/run_summary.py:782`, “no Workflow total”. I expected a reason. I had to look back through the individual timings for an unmeasured component.

**Overclaims** — None in the reviewed Report text.

**Costliest stops** — Converting the multiplier to minutes, interpreting first-run rebuild counts, understanding the missing total.

Both reports cover the changed text and examples. I didn’t run a complete synthetic Workflow or read its rendered Report and guide entries.
