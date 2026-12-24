"""Can a key's links be told from chance? Planted keys on 10,000 synthetic orders.
Each link's lag (ship time less bake time) is set beside the lags of links shuffled at random and
of links moved to the next order in time; an attribute both datasets hold (site) is set beside
what shuffled links would agree on."""
import numpy as np

rng = np.random.default_rng(7)
N = 10_000
MINUTES = 60 * 24 * 365
baked = np.sort(rng.integers(0, MINUTES, N)).astype(float)
shipped = baked + rng.gamma(4, 360, N)          # about a day later, a few hours to three days
site = rng.choice(6, N, p=[.4, .2, .15, .1, .1, .05])
other_time = np.sort(rng.integers(0, MINUTES, N)).astype(float)   # an unrelated dataset
other_site = rng.choice(6, N, p=[.4, .2, .15, .1, .1, .05])


def spread(lag):
    return np.subtract(*np.percentile(lag, [75, 25])) / 60


def look(name, link, times=shipped, sites=site):
    """`link[i]` is the row of the second dataset that the key ties to bake i; -1 for none."""
    held = np.flatnonzero(link >= 0)
    row = link[held]
    lag = times[row] - baked[held]
    shuffled = times[rng.permutation(row)] - baked[held]
    order = np.argsort(times[row])
    moved = np.empty(len(row), dtype=int)
    moved[order] = row[np.roll(order, -1)]
    near = times[moved] - baked[held]
    share = np.bincount(sites[row], minlength=6) @ np.bincount(site[held], minlength=6) / len(row) ** 2
    agree = np.mean(sites[row] == site[held])
    print(f"{name:34} {len(held)/N:8.2f} {np.mean(lag >= 0):9.3f} {np.mean(shuffled >= 0):9.3f} "
          f"{spread(lag):8.1f} {spread(near):8.1f} {spread(shuffled):9.1f} {(agree-share)/(1-share):8.2f}")


print(f"{'key':34} {'coverage':>8} {'in order':>9} {'shuffled':>9} {'IQR h':>8} {'next one':>8} "
      f"{'shuffled':>9} {'site k':>8}")
true = np.arange(N)
look("true key", true)
look("true key, 60% covered", np.where(rng.random(N) < .6, true, -1))
part = true.copy()
bad = rng.choice(N, N // 10, replace=False)
part[bad] = rng.permutation(part[bad])
look("10% of keys wrong", part)
look("unrelated, both numbered in time", true, other_time, other_site)
look("unrelated, numbered at random", rng.permutation(N), other_time, other_site)
look("off by one order", np.minimum(true + 1, N - 1))
