"""How many modifiers can be tried? Fixed before the first run:

- 200 samples a row (seeds 0 to 199), or 100 where 200 are tried, to keep a run near a minute:
  `many_modifiers.py <tried> <real>`. 8,000 rows to search (Training and Validation), 2,000 for
  Confirmation. One exposure x (effect 0.3), noise 1. The candidates are related in blocks of 5 (0.5).
- 0 or 3 of them truly modify x's effect, each by 0.04, in different blocks. The rest don't, though
  the other members of those 3 blocks go with one that does, so they are counted apart, as proxies.
- Test: x*m in one model with x and m (HC3). The planted truth is straight, so lines are enough.
- Rules: every p < 0.05; Benjamini-Hochberg at 0.05; Holm at 0.05; the single smallest p if < 0.05.
- Shown: samples with any false claim; the mean share of claims that are false; the share of real ones
  found; and the size of those found over its true size, in the search and again on Confirmation."""
import candidate_tests as base     # first, so it sets one thread
import sys
import time
import numpy as np
from scipy import stats

TRIED, REAL = int(sys.argv[1]), int(sys.argv[2])
SEARCH, CONFIRM, SIZE = 8_000, 2_000, 0.04
SAMPLES = 100 if TRIED == 200 else 200


def estimates(x, candidates, y):
    found = np.empty((candidates.shape[1], 2))
    one = np.ones(len(y))
    for index, m in enumerate(candidates.T):
        beta, covariance, _ = base.fitted(np.column_stack([one, x, m, x * m]), y)
        found[index] = beta[3], np.sqrt(covariance[3, 3])
    return found


def claims_of(p):
    order = np.argsort(p)
    ranks = np.arange(1, len(p) + 1)
    passed = np.flatnonzero(p[order] <= 0.05 * ranks / len(p))
    bh = np.zeros(len(p), bool)
    if passed.size:
        bh[order[:passed[-1] + 1]] = True
    failed = np.flatnonzero(p[order] > 0.05 / (len(p) - ranks + 1))
    holm = np.zeros(len(p), bool)
    holm[order[:failed[0] if failed.size else len(p)]] = True
    best = np.zeros(len(p), bool)
    best[order[0]] = p[order[0]] < 0.05
    return {"every p < 0.05": p < 0.05, "Benjamini-Hochberg": bh, "Holm": holm, "smallest p only": best}


started = time.perf_counter()
print(f"{'tried':>5}{'real':>5}  {'rule':20}{'any false claim':>18}{'false share':>12}{'real found':>18}"
      f"{'size/true':>10}{'confirmed':>10}{'proxies':>9}")
for tried in (TRIED,):
    for real in (REAL,):
        tally = {}
        for seed in range(SAMPLES):
            rng = np.random.default_rng([seed, tried, real])
            rows = SEARCH + CONFIRM
            shared = np.repeat(rng.normal(size=(rows, tried // 5)), 5, axis=1)
            candidates = np.sqrt(0.5) * (shared + rng.normal(size=(rows, tried)))
            x, noise = rng.normal(size=(2, rows))
            true = np.zeros(tried, bool)
            true[[5 * block for block in range(min(real, tried // 5))]] = True
            proxy = np.repeat(true[::5], 5) & ~true
            y = 0.3 * x + SIZE * x * candidates[:, true].sum(axis=1) + noise
            search = estimates(x[:SEARCH], candidates[:SEARCH], y[:SEARCH])
            p = 2 * stats.norm.sf(np.abs(search[:, 0] / search[:, 1]))
            again = None
            for rule, claimed in claims_of(p).items():
                row = tally.setdefault(rule, [0, 0.0, 0, [], [], 0])
                false = claimed & ~true & ~proxy
                row[0] += false.any()
                row[1] += false.sum() / max(claimed.sum(), 1)
                row[2] += (claimed & true).sum()
                row[5] += (claimed & proxy).sum()
                if (claimed & true).any():
                    if again is None:
                        again = np.full(tried, np.nan)
                        again[true] = estimates(x[SEARCH:], candidates[SEARCH:][:, true], y[SEARCH:])[:, 0]
                    row[3] += list(search[claimed & true, 0] / SIZE)
                    row[4] += list(again[claimed & true] / SIZE)
        planted = min(real, tried // 5)
        for rule, row in tally.items():
            found = base.share(row[2], SAMPLES * planted) if planted else "-"
            sizes = [f"{np.mean(each):.2f}" if each else "-" for each in row[3:5]]
            print(f"{tried:5}{planted:5}  {rule:20}{base.share(row[0], SAMPLES):>18}"
                  f"{row[1] / SAMPLES:12.2f}{found:>18}{sizes[0]:>10}{sizes[1]:>10}"
                  f"{row[5] / SAMPLES:9.2f}", flush=True)
print(f"{time.perf_counter() - started:.0f} s")
