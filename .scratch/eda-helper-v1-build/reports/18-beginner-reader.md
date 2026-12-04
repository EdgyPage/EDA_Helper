# Beginner reader: build ticket 18's Statistics guide entries

Run 2026-12-03 by `.claude/agents/beginner-reader.md` (Opus) on the nine entries as first
written: `docs/guide/anderson-darling.md` and the eight `*-distribution.md` entries (normal,
lognormal, gamma, Weibull, exponential, beta, Poisson, negative binomial), checked against
`eda_helper/suite_distributions.py`. Every worked example's arithmetic checked out. What was done
with each stop is in the ticket's Comments.

## Stops, most costly first

1. normal and Poisson entries, "its AIC rank among the continuous fits, and its
   Anderson-Darling statistic": both entries are Green Belt, but AIC and A² are explained only
   in the Black Belt entry, and there "log likelihood" is never said, nor why "a density and a
   probability aren't on one scale". Stuck.
2. anderson-darling, "a test would have to correct its critical values ... reading A² as a
   size ... needs no correction": if fitting shrinks A² by a different amount for each
   distribution, comparing A² across them carries that difference. Reread.
3. gamma, "Nor that a gamma, a lognormal and a Weibull close in AIC differ in any way that
   matters for the middle of the values": the double negative reads as its opposite. Reread.
4. exponential, "not fitted ... though a zero wait is possible for this curve": then why
   refused, and what of waits with zeros? Reread.
5. Poisson, "A numeric column is never fitted with it, even when its values happen to be
   whole": numeric and integer as separate column types weren't known; "an endless size" took
   a moment. Reread.
6. every entry, "before and after the column's transform": and with no transform? After a log,
   values below 1 turn negative, so the positive-only fits drop out. A moment.
7. beta, "every numeric and integer column whose values all lie strictly between 0 and 1": no
   integer can. A moment.
8. normal, "Welch's tests lean on the mean of many rows": no Welch entry to follow. A moment.
9. normal and lognormal, "with n, not n - 1, below the line": "below the line" means the
   denominator. A moment.
10. Weibull, "how the chance of finishing changes with time": the chance among those not yet
    finished. A moment.
11. negative binomial, "overdispersed" undefined; "Source checked: no" on all nine leaves
    trust unclear. A moment.

## Claims that look wrong or overclaim

- lognormal, "often look like this, since they grow by percentages": states a cause the entry
  itself says the fit can't show.
- lognormal, "prepare's transforms are proposed from the Predictor's skew and Q-Q correlation":
  matches build ticket 20's plan, not what `suite_transforms.py` (in progress) does.
- lognormal, "the transformed column's normal fit should then match this one: the same rows, the
  same parameters": only the parameters match, and only for a natural log; AIC and Q-Q differ.
- Weibull, "(63% resolved within 4.0 hours)": that is the fitted curve, not a count.
- anderson-darling, A² per row "can be set beside the same measure on another column": only at
  large n, since even a perfect fit gives about 1/n per row.
- normal, "with many rows any test says no": "almost any".
