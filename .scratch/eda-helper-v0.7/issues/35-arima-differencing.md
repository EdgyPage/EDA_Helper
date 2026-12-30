# 35 · Compare differencing choices for ARIMA

Type: research
Status: open
Blocked by: 20

Design decisions · [D37](../decisions.md#d37---q2)

## What to measure

Carry forward the additional dev handoff about differencing. Compare the present KPSS and information-criterion choices against validation on held-out weeks. Include short series, seasonality, gaps and undated prediction inputs. Preserve the refusal rules until evidence supports a change.

## Scope

After 20, preserve the extra dev handoff notes in this plan. Keep the saved forecast reproducible independently of later comparisons.

## Done when

Record series lengths, time ordering, baseline, horizons, losses and failures. Verify saved differencing settings reproduce the same forecast. Decide separately from routing and transforms.

## Comments
