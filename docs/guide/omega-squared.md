# Omega squared

Level: Beyond
Kind: Method
Runs as: `effect_sizes.omega_squared`
Source checked: yes

## What it is

Eta squared with a correction for the spread that chance alone puts between groups: the share of
the Target's variation that goes with the groups, estimated for the population rather than this
sample. It is a little smaller than eta squared. Where the groups' means differ less than chance
would make them, the correction would take it below 0, and the Toolbox gives 0 instead.

## When the Toolbox runs or proposes it

explore's test grid gives it beside Welch's ANOVA, for a numeric Target against a category
Predictor, after the business-unit differences between the groups' means.

## What it assumes, and how the Toolbox checks

Groups that vary about alike (not checked), and, for its analytic interval, each group's
mean close to normal (see the eta squared entry). When a group has fewer than 30 rows, or is too skewed for its size
by Cochran's rule (more than 25 times its squared skew in rows), the Toolbox uses the percentile
bootstrap interval instead, centred on the estimate (see "The bootstrap interval"), and says so.

## Its effect size, and how to read it

"12% of daily revenue's variation goes with the site (omega squared 0.12, 95% interval 0.10 to
0.14, n = 3,000)", given after the differences in dollars. With 3,000 rows its correction is
tiny: beside an eta squared of 0.120 it is 0.119. The interval is Steiger's, set out in the
eta squared entry: it is for the population's share, which omega squared estimates. A value of 0 reads as "about none":
the groups differ no more than chance would make them.

## What it can't tell you

Which groups differ, or by how much in the Target's units.

## Going further

`omega squared = (SS between - (k - 1) MS within) / (SS total + MS within)`, with k groups and
`MS within = SS within / (n - k)` (Hays 1963). With groups 1 to 3, 4 to 6 and 7 to 9, SS between
is 54 and SS within 6, so omega squared is 52 / 61 = 0.852 against eta squared's 0.9. Its
interval is Steiger's noncentral F interval for the population's share, which the eta
squared entry sets out.

## Sources

- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Omega-squared". The
  formula, `(SS between - df between MS within) / (SS total + MS within)`, and that it is less
  biased than eta squared.
- Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited. An
  overview of some recommended measures of effect size. Trends in Sport Sciences, 1(21), 19-25.
  Freely readable at tss.awf.poznan.pl/pdf-188960-110189?filename=The-need-to-report-effect.pdf,
  page 22. The same formula for a between-groups design.
- Steiger, J. H. (2004). Beyond the F test: effect size confidence intervals and tests of close
  fit in the analysis of variance and contrast analysis. Psychological Methods, 9(2), 164-182.
  Freely readable from the author's site at www.statpower.net/Steiger%20Biblio/Steiger04.pdf,
  pages 168 to 170. The noncentral F interval for the population's share, as the eta squared
  entry gives it.
