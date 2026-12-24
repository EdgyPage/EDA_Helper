"""Second round. In candidate_tests.py's first run no test was fit to use: 10 bins leave too much of a
strong curve behind, and double machine learning can't see that x's own effect is curved. So the main
effects' shape is widened. Fixed before this script's first run:

- New seeds (1000 to 1499), 500 samples a case, 2,000 rows, tests at 0.05, same fit-to-use rule: the
  interval's low end stays under 0.075 in every case with no modification.
- Smaller planted sizes, since every test found nearly everything at 0.15.
- Main effects of x, m and c: "spline" is a cubic spline with 5 knots at quantiles (scikit-learn's
  SplineTransformer, straight beyond its end knots); "full" is that spline and 10 bins.
- What is tested: "line" is x*m; "groups" is x by m's thirds; "both" is the two together.
- "both+xc" is spline's both with x*c held too, so m gets no credit for what c does."""
import candidate_tests as base     # first, so it sets one thread
import sys
import time
import numpy as np
from sklearn.preprocessing import SplineTransformer

NONE = ["additive", "spread depends on x and m", "x curved, x and m related",
        "c curved, c drives x and m", "x steps, x and m related", "c steps, c drives x and m"]
SOME = ["product 0.06", "0.15 above m's 80th percentile", "0.06 at both ends of m",
        "0.06, m is yes/no", "c modifies (0.15), m only goes with c"]


def made(case, seed):
    rng = np.random.default_rng([seed, (NONE + SOME).index(case)])
    x, m, c, noise = rng.normal(size=(4, base.ROWS))
    x = 0.8 * x + 0.6 * c
    if case in ("x curved, x and m related", "x steps, x and m related"):
        m = 0.6 * x + 0.8 * m
    if "c drives" in case or "goes with c" in case:
        m = 0.8 * m + 0.6 * c
    if case == "0.06, m is yes/no":
        m = np.where(m > 0, 1.0, -1.0)
    if case == "spread depends on x and m":
        noise = noise * np.exp(0.4 * x * np.sign(m))
    y = 0.3 * (x + m + c) + noise
    y += {"x curved, x and m related": 0.3 * (x ** 2 - 1), "c curved, c drives x and m": 0.3 * (c ** 2 - 1),
          "x steps, x and m related": 0.8 * (x > 0.5), "c steps, c drives x and m": 0.8 * (c > 0.5),
          "product 0.06": 0.06 * x * m, "0.15 above m's 80th percentile": 0.15 * x * (m > 0.84),
          "0.06 at both ends of m": 0.06 * x * (m ** 2 - 1), "0.06, m is yes/no": 0.06 * x * m,
          "c modifies (0.15), m only goes with c": 0.15 * x * c}.get(case, 0.0)
    return x, m, c, y


def spline(values):
    if len(np.unique(values)) == 2:
        return values[:, None]
    return SplineTransformer(n_knots=5, knots="quantile", extrapolation="linear",
                             include_bias=False).fit_transform(values[:, None])


def tests_of(x, m, c, y):
    one = np.ones((len(y), 1))
    group = (m > 0).astype(int)
    if len(np.unique(m)) > 2:
        group = np.searchsorted(np.quantile(m, [1 / 3, 2 / 3]), m)
    by_group = x[:, None] * (group[:, None] == np.arange(1, group.max() + 1))
    product = (x * (m - m.mean()))[:, None]
    smooth = np.column_stack([one, *map(spline, (x, m, c))])
    full = np.column_stack([smooth, *(base.binned(each)[:, 1:] for each in (x, m, c))])
    both = np.column_stack([product, by_group])
    with_xc = np.column_stack([smooth, x * c])
    found = []
    for held, tested in [(smooth, product), (smooth, by_group), (smooth, both),
                         (full, product), (full, by_group), (full, both), (with_xc, both)]:
        design = np.column_stack([held, tested])
        found.append(base.p_of(design, y, list(range(held.shape[1], design.shape[1]))) < 0.05)
    return found


if __name__ == "__main__":
    started = time.perf_counter()
    cases = NONE if sys.argv[1] == "none" else SOME
    if len(sys.argv) > 2:
        cases = cases[int(sys.argv[2])::2]
    print(f"{'':40}" + "".join(f"{name:>18}" for name in [
        "spline line", "spline groups", "spline both", "full line", "full groups", "full both", "both+xc"]))
    for case in cases:
        found = np.sum([tests_of(*made(case, seed)) for seed in range(1000, 1500)], axis=0)
        print(f"{case:40}" + "".join(f"{base.share(count, 500):>18}" for count in found), flush=True)
    print(f"{(time.perf_counter() - started):.0f} s")
