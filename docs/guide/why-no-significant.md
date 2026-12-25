# Why a Report never says "significant"

Level: Green Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

A Report never calls a result "significant" or "statistically significant". It gives what the word
hides instead: the estimate in business units, its interval at the run's confidence level (95%
unless the Objective sets another), the effect size, the exact p-value, the degrees of freedom and
n. The word mixes up two questions. "Is there a difference the data can detect?" is what a p-value
below 1 minus the level (0.05 at 95%) answers. "Is the difference big enough to matter?" is what
the estimate and its interval answer. With hundreds of thousands of rows, the first answer is
often yes for a gap too small to matter. Take 300,000 orders whose values have a standard
deviation of $200: a gap of $3 between the means of two equal halves gives a p-value far below
0.05. So the word would be true of many small gaps, and say nothing about what matters.

## When the Toolbox runs or proposes it

In every Report, for every test. The wording is fixed: the Toolbox writes the sentences, and a
test reads every Report it builds against one banned list (`eda_helper/wording.py`). A result
the test did not detect is written "Not detected", with its estimate and interval, never as a
finding that the groups match.

## What it assumes, and how the Toolbox checks

That the reader judges a result by its size and its interval, in business units. The Toolbox
helps in three ways:

- each claim gives the estimate first, in the column's units, then the effect size;
- each claim is labelled primary (it answers a declared hypothesis) or exploratory (everything
  else the run found); the declared hypotheses are adjusted together by Holm's adjustment, and
  every other finding by the Benjamini-Hochberg adjustment, each with its entry;
- every test the run made sits in the Report's Test ledger, shown or not, so none is hidden.

## Its effect size, and how to read it

Read the interval against the size that would matter to the business, which only you know. "Delivery
takes 0.2 days longer from the north site (95% interval 0.1 to 0.3 days, n = 240,000; p < 0.001)":
the p-value says the gap is detected; the interval says it is likely no more than 0.3 days, which
may not matter at all. "Not detected: a difference in returns between the two carriers. The estimate
is 0.4 points (95% interval -0.9 to 1.7 points, n = 3,100)": the data fit a gap anywhere from
0.9 points one way to 1.7 the other, so a gap of 1.5 points is not ruled out.

## What it can't tell you

Where your line between "matters" and "doesn't" sits. The Toolbox can't know what a day of
delivery or a point of returns is worth to you; the Report gives the numbers to judge it by.

## Sources

- American Statistical Association (2016). News release of the ASA's statement on p-values,
  March 7, 2016. Freely readable on the ASA's own site at
  www.amstat.org/asa/files/pdfs/p-valuestatement.pdf. The statement's six principles, among
  them that a p-value doesn't measure the size of an effect, and that a conclusion shouldn't
  rest only on whether it passes a threshold.
- Wasserstein, R. L., Schirm, A. L., & Lazar, N. A. (2019). Moving to a world beyond "p <
  0.05". The American Statistician, 73(sup1), 1-19. Open access, at
  tandfonline.com/doi/full/10.1080/00031305.2019.1583913. Section 2, which asks that
  "statistically significant" be said no more, and section 3.1: give every estimate with its
  uncertainty, such as an interval, in place of the word.
- Wikipedia, "Statistical significance", en.wikipedia.org/wiki/Statistical_significance: the
  word's meaning, and that a result can pass the threshold and still not matter in practice.
- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size: that any effect that isn't
  exactly zero can be detected with a large enough sample.
