# The confidence level

Level: Green Belt
Kind: Method
Runs as: `intervals.confidence_of`, `intervals.resamples_of`
Source checked: yes

## What it is

The run's confidence level, 95% unless the Objective sets another: how often, over many samples
like this one, an interval made this way holds the true value. A 95% interval is made so that 95
samples in 100 give an interval holding the truth and 5 give one that misses it. One level holds
for the whole run: every interval a Report gives is made at it, but for a forecast's bands, which
are always 80% and 95%, and every claim is judged at 1 minus it, the bar statistics books call
α: at 95%, α is 0.05, so a claim is judged at 5%.

## When the Toolbox runs or proposes it

In every run, from the Run file's `objective.confidence`, 0.95 unless the Objective sets
another. From 0.8 to 0.999 it runs as written; outside that range, with a warning. Each
Workflow's steps read it once and pass it down, and these follow it:

- every interval: an effect size's, a model's coefficient's and score's, a Box–Cox λ's, a graph
  check's strength's and a calibration bin's share of yes, each said from the level ("99%
  interval");
- the bar a claim is judged against, 1 minus the level: a p-value below it, the Holm-adjusted
  p-values of the declared hypotheses and the Benjamini–Hochberg false discovery rate;
- how far a normal interval reaches either side of its estimate: 1.96 standard errors at 95%,
  2.576 at 99%;
- how many resamples most bootstrap intervals use. The usual counts are 2,000 up to
  97.5%, 5,000 above 97.5% through 99%, and 25,000 above 99%. At 99.9% each end of a
  percentile interval based on 25,000 draws rests on 12 or 13 draws.

Permutation importance uses 500 resamples of whole Units at every confidence level.
At 99.9% each limit lies between the two most extreme draws at its end. A single
draw can move that limit. Treat a limit near zero with caution.

A Report's Summary states the level once, such as "Every interval here is a 99% interval; a
claim is judged at 1%."

## What it assumes, and how the Toolbox checks

That the level is chosen before the run sees its results, as the Objective is: a level picked
after seeing which claims it lets through says nothing about how often they are wrong. The Run
file holds it beside the question and the declared hypotheses, and the Toolbox reads no other.

## Its effect size, and how to read it

The level has no effect size of its own; it sets how wide every interval is. At 99% each
interval is wider than at 95%, and fewer claims clear the bar of 1%: "Revenue at the south site
is $18 higher a day (99% interval $6.80 to $29.20, n = 1,200)" is the same estimate as "(95%
interval $9.50 to $26.50)", read with more room for chance.

## What it can't tell you

Whether one given interval holds the truth: 95% is how often the method's intervals do, not the
chance that this one does. A higher level isn't a better analysis, only wider intervals, and it
fixes none of an interval's other faults: rows that aren't like the ones the claim is about, or
a confounder left out. With many intervals, some miss by chance alone: about 1 in 20 at 95%.

## Sources

- Wikipedia, "Confidence interval", en.wikipedia.org/wiki/Confidence_interval: the confidence
  level as how often, over repeated samples, intervals made by the method hold the true value,
  not the chance that one given interval does; and a test at 1 minus the level matching whether
  the interval leaves out the value tested.
- Wikipedia, "Standard error", en.wikipedia.org/wiki/Standard_error: a 95% interval reaching
  1.96 standard errors either side of its estimate.
- Wikipedia, "Bootstrapping (statistics)",
  en.wikipedia.org/wiki/Bootstrapping_(statistics): the percentile interval, read from the
  resampled measures' percentiles at the interval's two ends.
