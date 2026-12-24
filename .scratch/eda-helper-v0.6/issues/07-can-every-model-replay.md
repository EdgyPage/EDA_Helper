# 07: Can every model be replayed, and how closely?

Type: research
Label: wayfinder:research
Status: claimed
Blocked by: 05
Findings: branch `research/v06-07-can-every-model-replay`, file `research/07-can-every-model-replay.md` beside this map.

## Question

D08 leaves no failure option. For every model and every kind of feature explore can publish, can a
throwaway script without `eda_helper` match its predictions and scores, and within what tolerance?

Build the scripts by hand on the example Study. Record for each model and feature: matched or not, the
largest difference, the lines of code needed, and what the run failed to record. Cover each model with
the Toolbox's own fitting, group aggregates, lags, encodings, made-up rows for class balance, and the
intervals as well as the scores. Try both the oldest and newest supported libraries. List what must
change in the Toolbox for the rest to match.
