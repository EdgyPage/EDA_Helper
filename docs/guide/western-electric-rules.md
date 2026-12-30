# Western Electric run rules

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: western_electric_1`, `suite_control_charts: western_electric_2`,
`suite_control_charts: western_electric_3`, `suite_control_charts: western_electric_4`
Source checked: yes

## What it is

Four rules that read a control chart for patterns chance alone rarely makes, each counting
sigmas from the centre line (the limits sit at 3 sigma):

- rule 1, `western_electric_1`: a point beyond its limits;
- rule 2, `western_electric_2`: 2 of 3 points in a row beyond 2 sigma on the same side;
- rule 3, `western_electric_3`: 4 of 5 points in a row beyond 1 sigma on the same side;
- rule 4, `western_electric_4`: 8 points in a row on the same side of the centre line.

Rules 2 to 4 flag the point that completes the pattern. Each flagged point is unusual against
this process's own spread: a week worth looking at, not a verdict on the work.

## When the Toolbox runs or proposes it

Rule 1 always reads every control chart, on every panel: the location panel (the values, means,
shares or counts: the individuals, X-bar, p, np, c or u chart) and the spread panel (the moving
range, R or S chart). Rules 2, 3 and 4 run only when the Run file names them in its `suite`
section's `add` list, for example `"add": ["western_electric_2", "western_electric_4"]`, and
then read every chart of the run.

## What it assumes, and how the Toolbox checks

The rules assume the points are independent and roughly bell-shaped around the centre line,
as the chart's limits do. Each extra rule raises the false alarms: with rule 1 alone, a stable
process flags about 1 point in 371 by chance; with all four, about 1 in 92. That is why only
rule 1 runs unless you ask. Moving ranges aren't bell-shaped, so more of them pass their limit
by chance: about 1 in 110 with rule 1 alone. A point with no value (a week of one row has no range) breaks a run
and counts on neither side. On a chart of single weekly values, a missing week ends the row too:
the rules start again after the gap.

## Its effect size, and how to read it

A rule has no effect size; read the weeks it flags in the measure's own units: "From the week of
5 May, 8 weeks in a row had means above the centre line of 3.1 days (rule 4), the latest at 3.4
days: a run unusual against this process's own spread."

## What it can't tell you

Why the pattern is there, or that it is real: with many charts and all four rules, some flags
are chance. A seasonal business shows rule 4's long runs every season; read them beside the
Periods the periods Workflow finds.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.2, "What are Variables Control
  Charts?", www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm: the Western Electric
  rules, and the false alarms rising from 1 point in 371 with the 3-sigma rule alone to about
  1 in 91.75 when the rules are added.
- Wikipedia, "Western Electric rules", en.wikipedia.org/wiki/Western_Electric_rules: the four
  zone rules, their history (a 1956 Western Electric handbook), and the false alarms (about 1
  in 370 for rule 1, 1 in 91.75 for all four) worked out for values from a normal
  distribution.
