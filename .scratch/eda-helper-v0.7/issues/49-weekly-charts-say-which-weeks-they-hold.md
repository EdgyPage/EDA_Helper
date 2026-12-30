# 49 · Weekly charts that say which weeks they hold, and flag every point

Type: task
Status: open
Blocked by: 39

From [the reading of 0.6's finished Reports](../../eda-helper-v0.6/reports/41-what-the-reading-found.md): describe 1 to 7 and 11, explore's other pages 2, 9, 10 and 14. It touches no part of the search, so it can be built beside 40.

## What to build

**Checked in the code by the maintainer, 2026-12-30.** `suite_control_charts.i_mr_chart` takes each value's distance from the one before, whatever the time between them. The example's charts hold 62 of 103 weeks, since describe and explore read only Training, and 29 of the 61
moving ranges jump a gap. The limits rest on them. `chart_table_of` reads the first panel's signals alone, so a moving range past its limit is never flagged: 21 in describe's 14 charts.

- **A moving range is taken only between weeks next to each other.** The first week after a gap has none. Sigma is the mean of those left. Fewer than a stated number of them: no limits, and the page says so.
- **The run rules don't run across a gap either.** Rules 2 to 4 read points in a row, and a gap ends the row.
- **The page says** how many weeks the chart holds of how many in the span, why the others are missing (the Split's Validation and Confirmation weeks), and draws the gap as a gap.
- **Each panel's signals are flagged,** in the table and on the graph. A sentence that no week lies outside its limits says which panel it means.
- A column that counts days since a first date isn't a process measure: no chart, and the page says why.
- **Capability:** a page that asks whether the process is capable says what was measured, or that no specification was given and so nothing could be.
- Describe says how many Training rows it read, and why the rest weren't (the Split left them out). "Every row" isn't said where a column's missing rows were left out of a fit.
- "The log holds no row that leaves out a column" is said only where that is so.
- "i_mr" is written in words. A year has no decimal.

**A chart by any subgroup that isn't a week** keeps today's behaviour: the caller says what makes two subgroups neighbours.

## Files

`suite_control_charts.py`, `capability.py`, `steps_describe.py`, `steps_describe_run_log.py`, `steps_explore_control_charts.py`, `steps_periods.py`, `charts_findings.py`, `report_describe*.py`, `report_explore_control_charts.py`, `report_periods_weeks.py`, `report_decided.py`,
`replay_describe.py`, `replay_periods.py`, their tests, the guide's entries on control charts, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: no gap (limits as today, to the last digit); one gap; a gap after every week; a moving range past its limit; a rule that would have run across a gap; a date-count column; no specification; a subgroup that isn't a week.
- Against a hand calculation on 12 weeks with a gap.
- The Replay script draws the same limits and flags the same points.
- The example's figures before and after are here: weeks flagged for each column, and each sigma.
- The beginner reader has read the changed sentences.

## Comments
