# Clearing the last fog

Type: grilling
Status: resolved
Blocked by: -

## Question

HITL. The five patches left in the map's "Not yet specified" once every decision ticket was
resolved: dates as Predictors, forecasting models, run time on millions of rows, the README
on main, and closing the gaps over time. Decide each, or rule it out of scope.

## Comments

2026-12-03, the user (Q121-Q125): accept all.

## Answer

Settled with the user, 2026-12-03 (Q121-Q125).

- **Dates as Predictors** (Q121): prepare proposes two Predictors from a date column, day of
  week and days since the first date, and nothing more. Month and holiday parts come from
  Periods or are named by the user (Q34).
- **Forecasting models** (Q122): out of scope for v1; two years of history give too few
  cycles for an honest seasonal forecast.
- **Run time** (Q123): no overall budget. Each Report lists every step's run time and memory
  peak; the notebook prints progress per step and per Target. Checkpoints, stated samples and
  the graph search's time limit are decided already (tickets 14, 17, 21).
- **The README on main** (Q124): a tutorial over a synthetic Study the Toolbox generates with
  `eh.example_study()`, an eleventh public name (ticket 16's list), walking Raw data, prepare,
  explore and the Report; written to the instruction rules and read by the beginner reader.
- **Closing the gaps over time** (Q125): v1 keeps only the generated Study overview of every
  run and which run fed which. Tracking whether Leads became Predictors and whether gaps
  shrank, run after run, is out of scope for v1.
