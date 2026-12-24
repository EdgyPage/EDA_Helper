"""Which test tells whether x's effect on y depends on m? Fixed before the first run:

- 2,000 rows a sample. x is the exposure (its effect is 0.3 a standard deviation unless said), m the
  possible modifier, c a confounder held fixed. Noise 1. Tests are at 0.05, two sided.
- 500 samples a case (seeds 0 to 499) for the regressions. The double machine learning test is slow,
  so it reads the first 100, one case a run: `candidate_tests.py dml "<case>"`.
- A test is fit to use if its false finds stay near 0.05 (the interval's low end under 0.075) in every
  case with no modification. Among those, more finds is better.
- Shares come with their 95% Wilson interval.

Tests. Groups are m's thirds, or its two values when yes/no.
  one-not-other  some group's own interval leaves out 0 and another's doesn't (reading today's table)
  no-overlap     some two groups' own intervals don't overlap (reading today's table)
  groups-apart   the groups' own effects, tested against their weighted mean (Cochran's Q)
  product        x*m in one model, everything else as straight lines
  product-binned x*m in one model, with x, m and c each as a line and 10 bins
  groups-binned  x by group in one model, with x, m and c each as a line and 10 bins
  both-binned    x*m and x by group together, same model
  dml            y and x less boosted predictions from m and c (5 folds), then x*m on what is left
All but dml's boosting use HC3 standard errors."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = "1"
import sys
import time
import numpy as np
from scipy import stats

ROWS = 2_000
NONE = {"additive": 0, "spread depends on x and m": 1, "x's effect is curved, x and m related": 2,
        "c's effect is curved, c drives x and m": 3}
SOME = {"half-size product": 4, "product, no main effects": 5, "only above m's 80th percentile": 6,
        "at both ends of m, not the middle": 7, "half-size, m is yes/no": 8}
CASES = NONE | SOME


def made(case, seed):
    rng = np.random.default_rng([seed, CASES[case]])
    x, m, c, noise = rng.normal(size=(4, ROWS))
    x = 0.8 * x + 0.6 * c       # c confounds x
    y = 0.3 * x + 0.3 * c + noise
    if case == "additive":
        return x, m, c, y + 0.3 * m
    if case == "spread depends on x and m":
        return x, m, c, 0.3 * x + 0.3 * c + 0.3 * m + noise * np.exp(0.4 * x * np.sign(m))
    if case == "x's effect is curved, x and m related":
        m = 0.6 * x + 0.8 * m
        return x, m, c, y + 0.3 * m + 0.3 * (x ** 2 - 1)
    if case == "c's effect is curved, c drives x and m":
        m = 0.8 * m + 0.6 * c
        return x, m, c, y + 0.3 * m + 0.3 * (c ** 2 - 1)
    if case == "half-size product":
        return x, m, c, y + 0.3 * m + 0.15 * x * m
    if case == "product, no main effects":
        return x, m, c, 0.3 * c + 0.15 * x * m + noise
    if case == "only above m's 80th percentile":
        return x, m, c, 0.3 * c + 0.4 * x * (m > stats.norm.ppf(0.8)) + noise
    if case == "at both ends of m, not the middle":
        return x, m, c, y + 0.15 * x * (m ** 2 - 1)
    m = np.where(m > 0, 1.0, -1.0)
    return x, m, c, y + 0.3 * m + 0.15 * x * m


def fitted(design, y):
    """Least squares with HC3 covariance."""
    q, r = np.linalg.qr(design)
    keep = np.abs(np.diag(r)) > 1e-8 * np.abs(np.diag(r)).max()
    q, r = np.linalg.qr(design[:, keep])
    beta = np.linalg.solve(r, q.T @ y)
    left = (y - design[:, keep] @ beta) / (1 - (q ** 2).sum(axis=1))
    half = np.linalg.solve(r, (q * left[:, None]).T)
    where = np.full(design.shape[1], -1)
    where[keep] = np.arange(keep.sum())
    return beta, half @ half.T, where


def p_of(design, y, terms):
    """The Wald test that every one of `terms` is 0."""
    beta, covariance, where = fitted(design, y)
    rows = where[terms]
    rows = rows[rows >= 0]
    statistic = beta[rows] @ np.linalg.solve(covariance[np.ix_(rows, rows)], beta[rows])
    return stats.f.sf(statistic / len(rows), len(rows), len(y) - len(beta))


def binned(values):
    """A straight line and one 0/1 column for each tenth but the first."""
    if len(np.unique(values)) == 2:
        return values[:, None]
    edges = np.quantile(values, np.arange(1, 10) / 10)
    tenth = np.searchsorted(edges, values)
    return np.column_stack([values, tenth[:, None] == np.arange(1, 10)])


def tests_of(x, m, c, y):
    one = np.ones((len(y), 1))
    if len(np.unique(m)) == 2:
        group = (m > 0).astype(int)
    else:
        group = np.searchsorted(np.quantile(m, [1 / 3, 2 / 3]), m)
    effects, errors = [], []
    for each in range(group.max() + 1):
        rows = group == each
        design = np.column_stack([one[rows], x[rows], c[rows], m[rows]][:4 if group.max() == 2 else 3])
        beta, covariance, _ = fitted(design, y[rows])
        effects.append(beta[1])
        errors.append(np.sqrt(covariance[1, 1]))
    effects, errors = np.array(effects), np.array(errors)
    clear = np.abs(effects) > 1.96 * errors
    low, high = effects - 1.96 * errors, effects + 1.96 * errors
    weights = errors ** -2
    q = np.sum(weights * (effects - weights @ effects / weights.sum()) ** 2)
    by_group = x[:, None] * (group[:, None] == np.arange(1, group.max() + 1))
    lines = np.column_stack([one, x, m, c])
    bins = np.column_stack([one, binned(x), binned(m), binned(c)])
    product = (x * (m - m.mean()))[:, None]
    lines_product = np.column_stack([lines, product])
    bins_product = np.column_stack([bins, product])
    bins_group = np.column_stack([bins, by_group])
    both = np.column_stack([bins, product, by_group])
    width = bins.shape[1]
    return [clear.any() and not clear.all(), low.max() > high.min(),
            stats.chi2.sf(q, len(effects) - 1) < 0.05,
            p_of(lines_product, y, [4]) < 0.05, p_of(bins_product, y, [width]) < 0.05,
            p_of(bins_group, y, list(range(width, bins_group.shape[1]))) < 0.05,
            p_of(both, y, list(range(width, both.shape[1]))) < 0.05]


def dml_of(x, m, c, y, seed):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.model_selection import KFold, cross_val_predict
    held = np.column_stack([m, c])
    folds = KFold(5, shuffle=True, random_state=seed)
    model = HistGradientBoostingRegressor(max_iter=60, max_leaf_nodes=8, learning_rate=0.1,
                                          random_state=seed)
    x_left = x - cross_val_predict(model, held, x, cv=folds)
    y_left = y - cross_val_predict(model, held, y, cv=folds)
    design = np.column_stack([np.ones(len(y)), x_left, x_left * (m - m.mean())])
    return p_of(design, y_left, [2]) < 0.05


def share(count, n):
    low, high = stats.binomtest(int(count), n).proportion_ci(method="wilson")
    return f"{count / n:.2f} ({low:.2f}-{high:.2f})"


if __name__ == "__main__":
    started = time.perf_counter()
    if sys.argv[1] == "dml":
        case = sys.argv[2]
        found = sum(dml_of(*made(case, seed), seed) for seed in range(100))
        print(f"{case:40} dml {share(found, 100)}  {(time.perf_counter() - started) / 100:.3f} s a test")
    else:
        cases = NONE if sys.argv[1] == "none" else SOME
        print(f"{'':40}" + "".join(f"{name:>18}" for name in [
            "one-not-other", "no-overlap", "groups-apart", "product", "product-binned", "groups-binned",
            "both-binned"]))
        for case in cases:
            found = np.sum([tests_of(*made(case, seed)) for seed in range(500)], axis=0)
            print(f"{case:40}" + "".join(f"{share(count, 500):>18}" for count in found), flush=True)
        print(f"{(time.perf_counter() - started):.0f} s")
