# Checking and searching a graph against the data

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/graph_data.py`, everything that tests a graph against data, read off one small
cross-product table built in a single pass over the column cache:

- **The table and its test:** a partial correlation of two columns given a set, each control
  column adjusted in 10 bins (fewer when it has fewer values), as an effect size with its
  interval, never a p-value verdict.
- **The check of a drawn graph** (it takes the implied independences as pairs and sets, from
  ticket 14's function, but is tested on lists it makes itself): one test per implied
  independence, each shown as an effect size against a noise floor; a graph that passes is
  "not contradicted".
- **The search:** PC-stable's skeleton search with the Nodes' time order as tiers, a link kept
  at a weakest partial correlation of at least 0.02, proposed at Node level only (links inside a
  Node shown undirected, as information); run on the Training part with each link's strength
  re-checked on the Validation part; it estimates its cost per depth and stops at the Run file's
  time limit (10 minutes by default), saying how deep it got. Each drawn edge the data doesn't
  support is listed as "not supported by the data: strength r (CI) given [set], below threshold
  t". The result is proposed as a new Causal graph version.
- Tests with a keyless Node run on day-level rows adjusted for trend, season and weekday;
  tests on later Nodes use only Units that reached them, and say so.

## Files

- `eda_helper/graph_data.py`
- `tests/toolbox/test_graph_data.py`
- `docs/guide/` entries for the partial-correlation test with binned adjustment, the graph
  check (Shipley) and the search (PC-stable); Shipley's test and the noise-floor approximation
  start "source checked: no"

## Implements

v1-27 (all of it: one table, PC-stable with tiers, effect-size thresholds, 10-bin adjustment,
Training search and Validation re-check, the check of a drawn graph, the time budget, the
"not supported" wording; ~380 lines, no new import); v1-21 Q79, Q108-Q110 (the check always
runs; the search on every effects run within a time limit; 0.02; Node level only; 10 bins;
keyless Nodes at day level; later Nodes only Units that reached them; proposed as a new
version).

## Done when

- Tests hold, on synthetic data drawn from known graphs: the search recovers the true skeleton
  at 30 columns within the time v1-27 measured (14 s table, under 0.5 s search) and under 750 MiB;
  a false graph's check fails the right independence; the time limit stops it and reports the
  depth reached; links inside one Node stay undirected.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The wording and entries are
  what a user sees: the beginner reader reads them.
