# A leakage audit

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

How does the Toolbox catch leakage before it flatters a model? Settle the checks: a Predictor too good to be true (one column alone nearly predicts the Target), a column recorded after the outcome (from the Run file's times, as effects' `outcome_time_column` does), a child of the Target in the drawn Causal graph (the Markov blanket found from the data joins in 0.3, ticket 21), an identifier that predicts, and duplicates across parts; whether each refuses, proposes leaving the column out, or warns; and the Report's wording.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

| Problem | What happens |
|---|---|
| A single column almost predicts the Target alone (AUC over 0.95, or R² over 0.9) | A Proposal to leave it out, with a warning |
| A column recorded after the outcome (from the Run file's times) | Refused |
| A child of the Target in the drawn Causal graph | Refused as a Predictor |
| An identifier that predicts | A Proposal to leave it out |
| Duplicate rows across the Split's parts | Counted and warned; the Split keeps duplicates in one part |
