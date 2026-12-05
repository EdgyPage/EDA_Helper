# A leakage audit

Type: grilling
Status: open
Blocked by: 21

## Question

How does the Toolbox catch leakage before it flatters a model? Settle the checks: a Predictor too good to be true (one column alone nearly predicts the Target), a column recorded after the outcome (from the Run file's times, as effects' `outcome_time_column` does), a Markov-blanket child of the Target (ticket 21), an identifier that predicts, and duplicates across parts; whether each refuses, proposes leaving the column out, or warns; and the Report's wording.
