"""Small made tables with an answer key, for testing each piece alone and the search beside a full grid.

Nothing here is real data. A table has a few number Predictors, two flags and a category, a Target that follows what
`plan` plants for a stated share of its variance, and the true mean of every row. The places, columns and forms a plan
uses are drawn by the seed, so that no search can be fitted to them."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from columns import Column, raw
from forms import Form

NUMBERS = ("a", "b", "c", "d", "e", "f")
UNIT_SHARE = 0.3  # of what no column holds, the part a Unit's rows share: as tests/toolbox/adversarial_studies.py has it
PLANS = (
    "one bend",
    "root of a bend",
    "jump",
    "ratio",
    "product",
    "sum",
    "three deep",
    "two effects",
    "four effects",
    "flag moves the place",
    "two flags turn it",
    "three flags turn it",
    "two numbers turn it",
    "levels turn it",
    "nothing",
)


@dataclass
class Made:
    training: pd.DataFrame
    validation: pd.DataFrame
    fresh: pd.DataFrame
    y: tuple  # the Target of each part
    mean: np.ndarray  # the fresh rows' true mean, or chance of a yes
    signal: (
        tuple  # the planted signal of each part, on its own scale: the answer key as one column
    )
    says: str
    key: list  # each planted effect's made column and form, where it is one column in one form
    yes_no: bool
    units: tuple = (
        None,
        None,
        None,
    )  # each part's Units, a number a row, where rows share a Unit


def _share(rng) -> float:
    return float(rng.choice(np.arange(0.25, 0.80, 0.05)))


def table_of(
    seed: int,
    plan: str,
    rows: int = 5000,
    yes_no: bool = False,
    share: float = 0.2,
    numbers: int = 6,
    rows_a_unit: int = 1,
    yes_share: float = 0.5,
) -> Made:
    """`rows_a_unit` rows share each Unit: its Predictors, and `UNIT_SHARE` of what no column holds. No Unit is in two
    parts. `yes_share` is how many rows of a yes/no Target are a yes."""
    rng = np.random.default_rng([56, seed])
    total = rows + int(0.3 * rows) + 4000
    count = total // rows_a_unit
    of_unit = np.repeat(np.arange(count), rows_a_unit)[:total]
    total = len(of_unit)
    names = NUMBERS[:numbers] + tuple(f"n{i:02d}" for i in range(len(NUMBERS) + 1, numbers + 1))
    table = pd.DataFrame(
        {n: np.exp(0.4 * rng.normal(size=count)) * (10 ** rng.integers(0, 3)) for n in names}
    )
    table[names[1]] = table[names[1]] * (
        0.6 + 0.4 * table[names[0]] / table[names[0]].mean()
    )  # two that go together
    table["night"], table["cold"], table["new"] = (
        rng.random(count) < p for p in (0.4, 0.5, 0.3)
    )
    table["site"] = rng.choice([f"site-{i:02d}" for i in range(1, 9)], count)
    table = table.iloc[of_unit].reset_index(drop=True)
    picked = [str(n) for n in rng.permutation(names)]
    keys = []
    first = table.iloc[:rows]

    def bend(column: Column, kind: str | None = None) -> tuple[np.ndarray, str]:
        values = column.values(table)
        place = float(np.percentile(column.values(first), 100 * _share(rng)))
        form = Form(kind or str(rng.choice(["past", "root past"])), place)
        keys.append((column, form))
        return form.drawn(values), form.says(column.says())

    def over(a, b):
        return Column("over", (raw(a), raw(b)), learned=(1e-12,))

    unit = lambda v: (v - v[:rows].mean()) / v[:rows].std()
    a, b, c, d = picked[:4]
    flags = lambda *names: sum(table[n].to_numpy(int) for n in names) % 2 == 1
    if plan == "nothing":
        effects = []
    elif plan == "one bend":
        effects = [bend(raw(a), "past")]
    elif plan == "root of a bend":
        effects = [bend(raw(a), "root past")]
    elif plan == "jump":
        effects = [bend(raw(a), "above")]
    elif plan == "ratio":
        effects = [bend(over(a, b))]
    elif plan == "product":
        effects = [bend(Column("times", (raw(a), raw(b))))]
    elif plan == "sum":
        spread = tuple((float(first[n].mean()), float(first[n].std())) for n in (a, b))
        effects = [
            bend(Column("along", (raw(a), raw(b)), float(rng.choice([45, 135])), spread))
        ]
    elif plan == "three deep":
        inner = (
            Column("times", (raw(a), raw(b)))
            if rng.random() < 0.5
            else Column("plus", (raw(a), raw(b)))
        )
        effects = [bend(Column("over", (inner, raw(c)), learned=(1e-12,)))]
    elif plan == "two effects":
        effects = [bend(over(a, b)), bend(Column("times", (raw(c), raw(d))))]
    elif plan == "four effects":
        effects = [
            bend(over(a, b)),
            bend(Column("times", (raw(c), raw(d)))),
            bend(raw(picked[4])),
            (over(picked[5], a).values(table), f"{picked[5]} over {a}"),
        ]
        keys.append((over(picked[5], a), Form()))
    elif plan == "flag moves the place":
        low, high = bend(raw(a), "past"), bend(raw(a), "past")
        effects = [
            (
                np.where(table["night"], unit(low[0]), unit(high[0])),
                f"at night {low[1]}, by day {high[1]}",
            )
        ]
        keys.clear()
    elif plan in ("two flags turn it", "three flags turn it"):
        some = ("night", "cold", "new")[: 2 if plan.startswith("two") else 3]
        effects = [
            (
                np.where(flags(*some), -1, 1) * unit(table[a].to_numpy()),
                f"{a}, turned round where an odd number of {some} hold",
            )
        ]
    elif plan == "two numbers turn it":
        cuts = [
            table[n].to_numpy() > np.percentile(first[n], 100 * _share(rng)) for n in (b, c)
        ]
        effects = [
            (
                np.where(cuts[0] ^ cuts[1], -1, 1) * unit(table[a].to_numpy()),
                f"{a}, turned round where one of {b} and {c} is high and not both",
            )
        ]
    elif plan == "levels turn it":
        sites = sorted(table["site"].unique())
        some = set(rng.choice(sites, len(sites) // 2, replace=False))
        effects = [
            (
                np.where(table["site"].isin(some), -1, 1) * unit(table[a].to_numpy()),
                f"{a}, turned round in {sorted(some)}",
            )
        ]
    else:
        raise ValueError(plan)
    signal = sum((unit(e) for e, _ in effects), np.zeros(total))
    if effects:
        signal = unit(signal)
    used = share if effects else 0.0
    noise = rng.normal(size=total)
    if rows_a_unit > 1:
        noise = (
            np.sqrt(UNIT_SHARE) * rng.normal(size=count)[of_unit]
            + np.sqrt(1 - UNIT_SHARE) * noise
        )
    latent = np.sqrt(used) * signal + np.sqrt(1 - used) * noise
    if yes_no:
        cut = stats.norm.ppf(1 - yes_share)
        y = (latent > cut).astype(float)
        mean = stats.norm.cdf((np.sqrt(used) * signal - cut) / np.sqrt(1 - used))
    else:
        y, mean = latent, np.sqrt(used) * signal
    ends = (
        slice(0, rows),
        slice(rows, rows + int(0.3 * rows)),
        slice(rows + int(0.3 * rows), total),
    )
    parts = [table.iloc[e].reset_index(drop=True) for e in ends]
    units = (
        tuple(np.unique(of_unit[e], return_inverse=True)[1] for e in ends)
        if rows_a_unit > 1
        else (None, None, None)
    )
    return Made(
        *parts,
        tuple(y[e] for e in ends),
        mean[ends[2]],
        tuple(signal[e] for e in ends),
        "; ".join(s for _, s in effects) or "nothing",
        keys,
        yes_no,
        units,
    )
