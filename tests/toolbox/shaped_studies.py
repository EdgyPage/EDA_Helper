"""Seeded synthetic Studies whose columns have the shapes real data has, never real data.

`shaped_study` makes one: five number Predictors of different distributions, two categories, a
yes/no column and a Target with a stated truth planted in it. `NUMBER_SHAPES` names each number
column's distribution and `TRUTHS` each form a truth takes. tests/toolbox/test_shaped_studies.py
holds what each promises.

A pair is in alphabetical order, the order the interaction screen gives it, so the "rate" truth
is the first column over the second and the "reverse rate" is the second over the first.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from eda_helper.example import SITES, TYPICAL_DISTANCE_KM

# Each number column's distribution, in words.
NUMBER_SHAPES = {
    "amount": "money, with a long right tail",
    "amount_second": "a second money column, which goes with amount",
    "change": "money in less money out, so some values are below 0",
    "defects": "a count, about a quarter of it zeros",
    "distance_km": "the example Study's distances, set by the site",
    "hours": "a duration, which goes with amount",
    "hours_waiting": "a second duration, which goes with hours",
    "items": "the example Study's count, which starts at 1",
    "pressure": "a steady reading, with 1 value in 100 far above the rest",
    "price": "one of six list prices",
    "staff_absent": "the example Study's count, about half of it zeros",
    "temperature": "a mixture of two machines, so it has two humps",
    "travel_minutes": "the example Study's travel times, which follow the distance",
    "yield_percent": "a percentage, most of it near 100",
}
# The pairs a truth is planted in, none with a value at or below 0 until one is put there.
PAIRS = (("amount", "hours"), ("amount", "items"), ("distance_km", "hours"),
         ("hours", "pressure"), ("amount", "temperature"), ("amount", "amount_second"))
# The pairs with one unit, whose total means something.
SHARE_PAIRS = (("amount", "amount_second"), ("hours", "hours_waiting"))
# How the Target follows the pair, or its first column, for each truth.
TRUTHS = {
    "none": "nothing",
    "rate": "the first column over the second",
    "reverse rate": "the second column over the first",
    "log rate": "the log of the rate, so twice and half count alike",
    "share": "the first column's share of the two columns' total",
    "product": "the two columns multiplied",
    "crossing": "the two columns' percentiles, each less a half, multiplied: no main effect"
                " where the two do not go together",
    "main": "the first column, on its own skewed scale",
    "log main": "the log of the first column",
    "threshold": "whether the first column is in its highest 3 in 10",
}
LIST_PRICES = (4.99, 9.99, 14.99, 19.99, 49.99, 99.0)
PRICE_SHARES = (0.3, 0.25, 0.2, 0.12, 0.08, 0.05)
# What a planted tiny value is, as a share of the value it takes the place of.
TINY_SHARE = 1e-4
# How strongly amount, amount_second, hours and hours_waiting follow the same work.
TOGETHER = 0.7
NUMBERS_IN_A_STUDY = 5


@dataclass(frozen=True, kw_only=True)
class ShapedStudy:
    """One Study: its `table` (every Predictor, then the Target `value`), the `pair` its truth
    was planted in, the `signal` the Target follows on each row (all 0 where nothing was
    planted), and `form`, the same truth before it was put on a common scale."""

    table: pd.DataFrame
    pair: tuple[str, str]
    signal: np.ndarray
    form: np.ndarray


def shaped_study(seed: int | Sequence[int], *, rows: int, truth: str = "none",
                 share: float = 0.0, target_type: str = "numeric", noise: str = "normal",
                 pair: tuple[str, str] | None = None, zeros: float = 0.0, tiny: float = 0.0,
                 zero_means: str = "high", bell: bool = False) -> ShapedStudy:
    """One Study of `rows` rows, the same for the same `seed`.

    `truth` (one of `TRUTHS`) holds `share` of the variance of a number Target, or of the
    number a yes/no or three-class Target is cut from. `pair` is drawn from `PAIRS`, or
    `SHARE_PAIRS` for a share, where none is given. `zeros` and `tiny` are the shares of rows
    where the column below the line is 0, or 1/10,000 of itself. On those rows a rate is as high
    as an ordinary low value makes it ("high"), or what the value before it was lost gave
    ("ordinary"), as `zero_means` says. `noise` is "normal", "heavy" or "skewed" for a number
    Target, and "even" or "uneven" for the split of a yes/no one. With `bell`, every number
    column is a plain bell curve around 0 instead, for a truth that needs no value above 0."""
    rng = np.random.default_rng(seed)
    if pair is None:
        choices = SHARE_PAIRS if truth == "share" else PAIRS
        pair = choices[rng.integers(len(choices))]
    names = _number_names_of(pair, rng)
    columns = _columns_of(rows, rng)
    if bell:
        columns |= {name: rng.normal(size=rows) for name in names}
    below = pair[0] if truth == "reverse rate" else pair[1]
    before = columns[below]
    columns[below] = _with_low_values(before, zeros, tiny, rng)
    form = _form_of(truth, columns, pair, below, before, zero_means)
    signal = np.zeros(rows) if truth == "none" else (form - form.mean()) / form.std()
    latent = np.sqrt(share) * signal + np.sqrt(1 - share) * _noise_of(noise, rng, rows)
    table = {name: columns[name] for name in (*names, "site", "channel", "rush")}
    table["value"] = _target_of(latent, target_type, noise)
    return ShapedStudy(table=pd.DataFrame(table), pair=pair, signal=signal, form=form)


def _number_names_of(pair: tuple[str, str], rng: np.random.Generator) -> list[str]:
    """The Study's number columns: the pair, and others drawn from the rest."""
    others = [name for name in NUMBER_SHAPES if name not in pair]
    drawn = rng.choice(others, size=NUMBERS_IN_A_STUDY - len(pair), replace=False)
    return sorted([*pair, *drawn.tolist()])


def _columns_of(rows: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Every column a Study can hold, each from its own distribution."""
    work = rng.normal(size=rows)
    place = rng.integers(len(SITES), size=rows)
    typical_km = np.array([TYPICAL_DISTANCE_KM[name] for name in SITES], dtype=float)
    distance = typical_km[place] * rng.lognormal(0, 0.5, rows)
    second_machine = rng.random(rows) < 0.4
    pressure = rng.normal(5, 0.4, rows)
    far_above = rng.random(rows) < 0.01
    return {
        "amount": np.exp(6.5 + 0.9 * _with_work(work, rng)),
        "amount_second": np.exp(6.0 + 0.8 * _with_work(work, rng)),
        "change": rng.lognormal(5, 0.8, rows) - rng.lognormal(4.5, 0.8, rows),
        "defects": rng.negative_binomial(1.2, 0.3, rows).astype(float),
        "distance_km": distance,
        "hours": stats.gamma.ppf(stats.norm.cdf(_with_work(work, rng)), 2.5, scale=3),
        "hours_waiting": stats.gamma.ppf(stats.norm.cdf(_with_work(work, rng)), 1.5, scale=4),
        "items": rng.poisson(1.4, rows) + 1.0,
        "pressure": np.where(far_above, pressure * rng.uniform(5, 20, rows), pressure),
        "price": rng.choice(LIST_PRICES, size=rows, p=PRICE_SHARES),
        "staff_absent": rng.poisson(0.7, rows).astype(float),
        "temperature": np.where(second_machine, rng.normal(85, 4, rows),
                                rng.normal(60, 3, rows)),
        "travel_minutes": np.maximum(np.round(1.6 * distance + rng.normal(0, 2.5, rows)), 1),
        "yield_percent": 100 * rng.beta(12, 0.7, rows),
        "site": np.array(SITES)[place],
        "channel": rng.choice(["phone", "store", "web"], size=rows, p=[0.35, 0.2, 0.45]),
        "rush": rng.random(rows) < 0.3,
    }


def _with_work(work: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A bell curve that follows `work`, the amount of work each row holds."""
    return TOGETHER * work + np.sqrt(1 - TOGETHER ** 2) * rng.normal(size=len(work))


def _with_low_values(values: np.ndarray, zeros: float, tiny: float,
                     rng: np.random.Generator) -> np.ndarray:
    """`values` with a share of the rows 0 and another share tiny."""
    draw = rng.random(len(values))
    lowered = np.where(draw < zeros, 0.0, values)
    is_tiny = (draw >= zeros) & (draw < zeros + tiny)
    return np.where(is_tiny, values * TINY_SHARE, lowered)


def _form_of(truth: str, columns: dict[str, np.ndarray], pair: tuple[str, str], below: str,
             before: np.ndarray, zero_means: str) -> np.ndarray:
    """What the Target follows on each row, before it is put on a common scale."""
    first, second = (columns[name] for name in pair)
    if truth in ("rate", "reverse rate", "log rate"):
        # The process runs on a value that isn't 0: an ordinary low one, or the one lost.
        divisor = before
        if zero_means == "high":
            divisor = np.maximum(columns[below], np.quantile(before, 0.01))
        rate = (second if truth == "reverse rate" else first) / divisor
        return np.log(rate) if truth == "log rate" else rate
    if truth == "crossing":
        return (_percentiles_of(first) - 0.5) * (_percentiles_of(second) - 0.5)
    single = {"main": first, "threshold": (first > np.quantile(first, 0.7)).astype(float)}
    if truth in single:
        return single[truth]
    if truth == "log main":
        return np.log(first)
    if truth == "share":
        return first / (first + second)
    return first * second if truth == "product" else np.zeros(len(first))


def _percentiles_of(values: np.ndarray) -> np.ndarray:
    """Each value's place among the rest, from 0 to 1, ties sharing one."""
    return (stats.rankdata(values) - 0.5) / len(values)


def _noise_of(noise: str, rng: np.random.Generator, rows: int) -> np.ndarray:
    """What no column holds, with a mean of 0 and a variance of 1."""
    if noise == "heavy":
        return rng.standard_t(2.5, rows) / np.sqrt(5)
    if noise == "skewed":
        return (rng.lognormal(0, 1, rows) - np.exp(0.5)) / np.sqrt((np.e - 1) * np.e)
    return rng.normal(size=rows)


def _target_of(latent: np.ndarray, target_type: str, noise: str) -> np.ndarray:
    """The Target: the number itself, or the classes it is cut into, half and half or 7 to 3
    for a yes/no one, and 5 to 3 to 2 for three classes."""
    if target_type == "numeric":
        return latent
    if target_type == "boolean":
        return latent > np.quantile(latent, 0.7 if noise == "uneven" else 0.5)
    cuts = np.quantile(latent, [0.5, 0.8])
    return np.array(["low", "middle", "high"])[np.searchsorted(cuts, latent)]
