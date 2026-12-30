# Sample ratio mismatch

Level: Green Belt
Kind: Method
Runs as: `designs.sample_ratio_of`
Source checked: yes

## What it is

A check that an experiment's groups came out the sizes it planned. When a test meant to split
visitors 50/50 holds 50,800 in one group and 49,200 in the other, investigate how visitors were
assigned and recorded. A page might have failed to log some visitors in one group. The chi-square
test compares the counts with the planned shares. A mismatch does not establish an error.

## When the Toolbox runs or proposes it

On every experiment it analyses, against equal shares unless the planned shares are given,
such as 70% control and 30% treatment.

## What it assumes, and how the Toolbox checks

That the planned shares are the ones the assignment used, and that each row is one assigned
unit. A p-value below 0.001 flags an unusually large
departure from the plan. Check assignment and logging before reading effects. The cutoff is strict
so that chance alone seldom flags a sound experiment: about 1 time in 1,000, where a cutoff of
0.05 would flag 1 in every 20. With many rows even a small gap passes it, and is still worth tracing.

## Its effect size, and how to read it

The groups' counts beside their planned shares, and the p-value. "Control 50,800 and treatment
49,200 against 50% each: p < 0.001, n = 100,000." A gap of 1.6% of the rows is small, but at
this size such a gap is unlikely under the planned split.

## What it can't tell you

Why the sizes differ, or which way the effects are biased. Passing it doesn't show the groups
are alike: read the balance check too.

## Sources

- Harness's documentation at developer.harness.io, the page "Sample ratio check": the chi-square
  test of the groups' sizes against the planned ratio, the p-value below 0.001 to keep false alarms
  to about 1 in 1,000, and smaller gaps being flagged with more rows.
- Microsoft Research, "Diagnosing Sample Ratio Mismatch in A/B Testing",
  www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/: the
  chi-square test before any effect is read, a cutoff of 0.0005 there, and how a mismatch comes
  about, from assignment to logging.
- Fabijan, A., and others (2019). Diagnosing Sample Ratio Mismatch in Online Controlled
  Experiments. KDD. Its abstract, at
  www.lukasvermeer.nl/publications/papers/2019/07/25/diagnosing-sample-ratio-mismatch-in-online-controlled-experiments.html:
  a mismatch as a symptom of many different faults in the data.
