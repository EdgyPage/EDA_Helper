"""An as-of join on several keys with one sorted whole-number column, its memory beside pandas',
and what the last value loses. Synthetic, at most 10,000 rows a dataset."""
import tracemalloc

import numpy as np
import pandas as pd

rng = np.random.default_rng(11)
DAY = 86_400


def key_codes(left, right):
    """One whole number per distinct key across both datasets, over any number of key columns."""
    codes = np.zeros(len(left[0]) + len(right[0]), dtype=np.int64)
    for a, b in zip(left, right):
        part, levels = pd.factorize(np.concatenate([a, b]))
        codes = pd.factorize(codes * len(levels) + part)[0]
    return codes[:len(left[0])], codes[len(left[0]):]


def as_of(left_codes, cutoffs, right_codes, times):
    """Each left row's last right row of the same key known strictly before its cutoff; -1 for none."""
    start = min(cutoffs.min(), times.min())
    span = max(cutoffs.max(), times.max()) - start + 1
    placed = right_codes * span + (times - start)
    order = np.argsort(placed, kind="stable")
    placed = placed[order]
    at = np.searchsorted(placed, left_codes * span + (cutoffs - start), side="left") - 1
    rows = order[at]
    return np.where((at >= 0) & (right_codes[rows] == left_codes), rows, -1)


def peak_of(job):
    tracemalloc.start()
    result = job()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return result, peak


# Staffing by site and day (10 sites, 730 days), known at 06:00; 10,000 orders; the Target follows
# the order's own site's crew.
sites, days = np.meshgrid(np.arange(10), np.arange(730), indexing="ij")
staff_site, staff_day = sites.ravel(), days.ravel()
crew = 20 + 3 * staff_site + rng.normal(0, 4, len(staff_site))
staff_at = staff_day * DAY + 6 * 3600
order_site = rng.integers(0, 10, 10_000)
order_at = rng.integers(DAY, 730 * DAY, 10_000)
left, right = key_codes([order_site], [staff_site])
rows, ours = peak_of(lambda: as_of(left, order_at, right, staff_at))
frame = pd.DataFrame({"site": order_site, "at": order_at, "row": np.arange(10_000)})
table = pd.DataFrame({"site": staff_site, "at": staff_at, "crew": crew})
merged, theirs = peak_of(lambda: pd.merge_asof(
    frame.sort_values("at"), table.sort_values("at"), on="at", by="site",
    allow_exact_matches=False).sort_values("row"))
same = np.allclose(merged["crew"], np.where(rows >= 0, crew[rows], np.nan), equal_nan=True)
print(f"same as pandas.merge_asof: {same}; no value before the cutoff: {(rows < 0).sum()}")
print(f"peak bytes a row (orders + staffing rows): ours {ours / 17_300:.0f}, pandas {theirs / 17_300:.0f}")
known = rows >= 0
target = crew[rows] + rng.normal(0, 4, 10_000)
last_of_day = np.array([np.flatnonzero(staff_day == d)[-1] for d in range(730)])
by_day = crew[last_of_day[order_at // DAY]]
print(f"correlation with the Target, joined on site and time: "
      f"{np.corrcoef(crew[rows][known], target[known])[0, 1]:.2f}; by day alone, the day's last row: "
      f"{np.corrcoef(by_day[known], target[known])[0, 1]:.2f}")

# 2,500 orders with four oven readings each; the Target follows the hottest one.
readings = 200 + rng.normal(0, 10, (2_500, 4))
outcome = readings.max(axis=1) + rng.normal(0, 4, 2_500)
offered = {"last": readings[:, [-1]],
           "last, mean, lowest, highest, count": np.column_stack(
               [readings[:, -1], readings.mean(1), readings.min(1), readings.max(1)])}
for name, columns in offered.items():
    design = np.column_stack([np.ones(2_500), columns])
    fit = np.linalg.lstsq(design[:1_500], outcome[:1_500], rcond=None)[0]
    left_over = outcome[1_500:] - design[1_500:] @ fit
    print(f"R squared on 1,000 held-out orders, {name}: {1 - left_over.var() / outcome[1_500:].var():.2f}")
