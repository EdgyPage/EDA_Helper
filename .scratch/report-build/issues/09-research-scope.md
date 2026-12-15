# Enforce research boundaries in the execution plan

Type: task
Status: claimed
Blocked by: 03, 04

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5–10, 12–16, 61, 66–68

Route explicit EDA-only Explore through observed-data analysis including collinearity, stopping before pruning proposals, engineered features, predictive fits and Confirmation. Keep full Explore as default. Restrict shared Explore EDA and default Describe to eligible Training observations. Separate drift access and avoid held-out results leaking through cached summaries. Identify selected Derived sets.

## Files

- `eda_helper/run_plan.py`
- `eda_helper/steps_describe.py`
- `eda_helper/steps_explore*.py`
- `eda_helper/checkpoints.py`
- relevant step and Run plan tests

## Done when

Plant distinct outliers in excluded, Validation and Confirmation rows. Prove Training findings unchanged, no hidden held-out reads in discovery, no search or model-fit calls in EDA-only mode and explicit population Describe labeled. Exercise scope changes and cache invalidation, including full Explore scoring.

## Comments
