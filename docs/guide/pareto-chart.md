# Pareto chart

Level: Green Belt
Kind: Method
Runs as: `charts_quality.pareto_chart`
Source checked: yes

## What it is

A bar chart of a category column's levels, largest first, with a line of the cumulative share
over the bars. Each bar is a level's rows, such as how many complaints of each type, or its sum
of a number column, such as the dollars lost to each defect type. It answers which few levels
hold most of the rows or most of the sum: the "vital few" a Green Belt looks for before
choosing what to work on.

## When the Toolbox runs or proposes it

The `describe` Workflow's Report draws one for each of its first 20 category columns, by rows.
The Graph menu's Pareto chart draws one for any category column you name as `y`, by rows, or,
where you also name a number column as `x`, by that column's sum. Past 20 levels, the 19
largest are drawn and the rest are summed into one Other bar, always drawn last however large
it is.

## What it assumes, and how the Toolbox checks

A sum needs a measure that adds up: each row's number must be at least 0, and the Toolbox
refuses the chart where some are below 0. A row with no level, or no number where one is
summed, is left out, and the chart says how many. Each share's interval takes the rows as
independent of each other. That isn't checked: rows that come in clusters, such as many
complaints from one customer, make the true interval wider than the one shown. Where a few
large numbers make up most of a sum, a share of that sum is less sure than a share of as many
rows, so its interval is drawn at its effective rows: the count of plain rows that would make
the share as sure as it is, as the chart's caption says. This is the weighted interval: the
Wilson interval of the share, read at the effective rows in place of the rows. With every row
of the same size, the effective rows are the rows, and it is the plain interval.

## Its effect size, and how to read it

Each bar's share of the whole, with its interval at the run's confidence level, is in the
chart's table (share, share low and share high), beside the cumulative share. Read the bars in
business units first: "Late delivery is $41,200 of the $96,000 lost (share 43%, 95% interval
38% to 48%); with damaged goods, the first two levels hold 71%." Where two bars' intervals
overlap a lot, their order may not hold in new data.

## What it can't tell you

Why a level is large, or that fixing it would shrink the total: a Pareto counts, it doesn't
explain. A level can be large because it is broad (a catch-all such as "other issue") rather
than because one problem is behind it. By rows and by a sum can rank the levels differently:
the most frequent defect may not be the most costly one.

## Sources

- Wikipedia, "Pareto chart", en.wikipedia.org/wiki/Pareto_chart: bars in descending order, the
  line of the cumulative share, bars by count or by cost, and the chart as one of the seven basic
  tools of quality.
- Wikipedia, "Pareto principle", en.wikipedia.org/wiki/Pareto_principle: Juran's use of the idea
  in quality work, and his "vital few".
- Wikipedia, "Binomial proportion confidence interval",
  en.wikipedia.org/wiki/Binomial_proportion_confidence_interval: the Wilson interval of a share.
- Wikipedia, "Design effect", en.wikipedia.org/wiki/Design_effect: Kish's effective sample size,
  the number of plainly sampled rows that would give an estimate the same variance. Reading the
  Wilson interval at that number is the Toolbox's choice.
