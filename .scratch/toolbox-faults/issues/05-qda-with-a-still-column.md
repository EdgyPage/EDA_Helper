# 05: QDA on a class that holds a column still

Type: task
Status: claimed
Blocked by: -

## What happened

0.5 ticket 02's every-model profile stopped in explore's models step: `_seed_plain_losses`
scored a QDA fit whose chances were missing, and `segments._check_rows` refused ("some actual
or predicted values here are missing"), with QDA's divide-by-zero warnings on the wide number
columns. When a class holds a column at one value, its spread along that direction is 0, or
1e-34 once the design is built. QDA's chances are then missing or degenerate.

## The task

QDA's fit is refused when a class has no spread along some direction of its design, so the
run sets QDA aside with the failed-fit warning and its proposed alternative, as for any model
that can't be fitted. QDA is a named model, not one that always runs, so a default run's
results don't change. A fast test holds it.

## Answer

## Comments
