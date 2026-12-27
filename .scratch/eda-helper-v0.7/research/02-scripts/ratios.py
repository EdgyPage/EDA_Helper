"""What ticket 02 of 0.7 measures: a ratio's forms and floors, the evidence for one, and the small
models its worth is read in. Nothing here is the Toolbox's: it stays in memory.

The evidence for a feature beside the columns it is made from is read three ways:

- `loss_gains_of`: today's proof. Two fits on Training, with the feature and without, and the
  gain on Validation, with a paired bootstrap of Units.
- `slopes_of`: one additive fit on the part itself, then each feature's slope beside it, in
  closed form (the part of the feature the fit can't make, against what the fit misses), with
  a spread that holds where errors spread (HC3, summed by Unit).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / name) for name in ("tests/toolbox", "tests", "tools", ".")]

import eda_helper  # noqa: E402, F401 - before numpy, for the threads it sets

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402
from scipy.special import expit  # noqa: E402
from sklearn.ensemble import (  # noqa: E402
    HistGradientBoostingClassifier, HistGradientBoostingRegressor,
)

FORMS = ("ratio", "reverse", "share", "log ratio")
# Where a column's line may bend in the additive fit, as percentiles of its Training values.
MAIN_KNOTS = (5, 20, 40, 60, 80, 95)
LEVEL = 0.05


# --- Floors and forms -----------------------------------------------------------------------


def floor_of(values: np.ndarray, multiple: float = 2.0) -> float:
    """0.6's floor: `exp(median - multiple * s)` of the logs of the sizes other than 0."""
    logs = np.log(sizes_of(values))
    middle = np.median(logs)
    spread = 1.4826 * np.median(np.abs(logs - middle))
    if spread == 0:
        spread = logs.std()
    return float(np.exp(middle - multiple * spread))


def sizes_of(values: np.ndarray) -> np.ndarray:
    """The sizes other than 0, or one 1 where every value is 0."""
    sizes = np.abs(values[np.isfinite(values) & (values != 0)])
    return sizes if len(sizes) else np.ones(1)


def held_up(values: np.ndarray, floor: float) -> np.ndarray:
    """`values` with each size below the floor raised to it, keeping its sign; 0 is positive."""
    return np.where(values < 0, -1.0, 1.0) * np.maximum(np.abs(values), floor)


def form_of(name: str, first: np.ndarray, second: np.ndarray, floors: tuple[float, float]
            ) -> np.ndarray:
    """One form of the pair. The share is `a / (|a| + |b|)` with b's sign, which is
    `a / (a + b)` where both are above 0, and lies between -1 and 1 always; 0 of 0 is 0."""
    if name == "ratio":
        return first / held_up(second, floors[1])
    if name == "reverse":
        return second / held_up(first, floors[0])
    if name == "share":
        total = np.abs(first) + np.abs(second)
        return np.where(second < 0, -1.0, 1.0) * first / np.where(total == 0, 1.0, total)
    return np.log(np.maximum(np.abs(first), floors[0]) / np.maximum(np.abs(second), floors[1]))


# --- The additive fit and the slope beside it -----------------------------------------------


def bent_columns_of(values: np.ndarray, training: np.ndarray) -> list[np.ndarray]:
    """A column as a line that may bend at `MAIN_KNOTS`, held to its Training range."""
    seen = values[training]
    held = np.clip(values, seen.min(), seen.max())
    knots = np.unique(np.percentile(seen, MAIN_KNOTS))
    return [held, *(np.maximum(held - knot, 0) for knot in knots if knot < seen.max())]


def dummies_of(labels: np.ndarray, training: np.ndarray) -> list[np.ndarray]:
    """A category's levels seen in Training, all but the first, as 0 and 1."""
    return [(labels == level).astype(float) for level in np.unique(labels[training])[1:]]


def additive_design_of(table: pd.DataFrame, training: np.ndarray, *, bent: bool) -> np.ndarray:
    """An intercept, every number column (bent or a plain line) and every category."""
    columns = [np.ones(len(table))]
    for name in table:
        values = table[name].to_numpy()
        if values.dtype == object or values.dtype == bool:
            columns += dummies_of(values.astype(str), training)
        elif bent:
            columns += bent_columns_of(values.astype(float), training)
        else:
            columns.append(values.astype(float))
    return np.column_stack(columns)


def slopes_of(target: np.ndarray, design: np.ndarray, features: np.ndarray, units: np.ndarray
              ) -> np.ndarray:
    """The t of each feature's slope beside `design`, on the rows given. NaN where the design
    already makes the feature."""
    scale = np.linalg.norm(design, axis=0)
    kept = scale > 0
    left, sizes, _ = np.linalg.svd(design[:, kept] / scale[kept], full_matrices=False)
    base = left[:, sizes > 1e-8 * sizes[0]]
    centred = features - features.mean(axis=0)
    spread = np.linalg.norm(centred, axis=0)
    centred = centred / np.where(spread > 0, spread, 1)
    own = centred - base @ (base.T @ centred)
    own -= base @ (base.T @ own)
    length = (own ** 2).sum(axis=0)
    found = length > 1e-8
    length = np.where(found, length, 1)
    missed = target - base @ (base.T @ target)
    slope = own.T @ missed / length
    left_over = missed[:, None] - own * slope
    leverage = (base ** 2).sum(axis=1)[:, None] + own ** 2 / length
    parts = own * left_over / np.maximum(1 - leverage, 1e-3)
    if len(np.unique(units)) < len(units):
        parts = pd.DataFrame(parts).groupby(units).sum().to_numpy()
    error = np.sqrt((parts ** 2).sum(axis=0)) / length
    return np.where(found & (error > 0), slope / np.where(error > 0, error, 1), np.nan)


# --- Today's proof: the gain on Validation --------------------------------------------------


def predicted_of(design: np.ndarray, target: np.ndarray, training: np.ndarray, *,
                 is_yes_no: bool) -> np.ndarray:
    """OLS or Logit fitted on the Training rows of `design`, its predictions at every row."""
    centre, spread = design[training].mean(axis=0), design[training].std(axis=0)
    spread = np.where(spread > 0, spread, 1)
    centre[0], spread[0] = 0, 1
    scaled = (design - centre) / spread
    fitted, seen = scaled[training], target[training]
    if not is_yes_no:
        return scaled @ np.linalg.lstsq(fitted, seen, rcond=None)[0]
    weights = np.zeros(design.shape[1])
    ridge = 1e-6 * np.eye(len(weights)) * len(seen)
    for _ in range(50):
        chance = expit(np.clip(fitted @ weights, -30, 30))
        slope = fitted.T @ (seen - chance) - ridge @ weights
        curve = (fitted * (chance * (1 - chance))[:, None]).T @ fitted + ridge
        step = np.linalg.solve(curve, slope)
        weights = weights + step * min(1, 5 / max(np.abs(step).max(), 1e-12))
        if np.abs(step).max() < 1e-6:
            break
    return expit(np.clip(scaled @ weights, -30, 30))


def losses_of(target: np.ndarray, predicted: np.ndarray, *, is_yes_no: bool,
              squared: bool = False) -> np.ndarray:
    """Each row's loss: the absolute miss or the log loss, or the squared miss."""
    if squared:
        return (target - predicted) ** 2
    if not is_yes_no:
        return np.abs(target - predicted)
    held = np.clip(predicted, 1e-12, 1 - 1e-12)
    return -np.where(target > 0.5, np.log(held), np.log(1 - held))


def bootstrap_p_of(gains: np.ndarray, units: np.ndarray, seed: int) -> np.ndarray:
    """The two-sided p of each column of row gains, as the Toolbox's: resampled whole Units, as
    many draws as the family needs. A column whose mean is not above 0 gets 1."""
    if len(np.unique(units)) < len(units):
        gains = pd.DataFrame(gains).groupby(units).sum().to_numpy()
    draws = max(2000, int(np.ceil(2 * gains.shape[1] / LEVEL)))
    rng = np.random.default_rng(seed)
    below = np.zeros(gains.shape[1])
    done = 0
    while done < draws:
        size = min(1000, draws - done)
        weights = rng.poisson(1.0, (size, len(gains))).astype(np.float32)
        below += (weights @ gains.astype(np.float32) <= 0).sum(axis=0)
        done += size
    p = np.minimum(1, 2 * (below + 1) / (draws + 1))
    return np.where(gains.mean(axis=0) > 0, p, 1.0)


def loss_gains_of(target: np.ndarray, mains: np.ndarray, features: np.ndarray,
                  training: np.ndarray, validation: np.ndarray, *, is_yes_no: bool
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Each feature's row gains on Validation beside its pair's two lines: by the loss a model
    is ranked by, and by the squared miss."""
    plain = predicted_of(mains, target, training, is_yes_no=is_yes_no)[validation]
    seen = target[validation]
    by_rank, by_square = [], []
    for column in features.T:
        full = predicted_of(np.column_stack([mains, column]), target, training,
                            is_yes_no=is_yes_no)[validation]
        for held, squared in ((by_rank, False), (by_square, True)):
            held.append(losses_of(seen, plain, is_yes_no=is_yes_no, squared=squared)
                        - losses_of(seen, full, is_yes_no=is_yes_no, squared=squared))
    return np.column_stack(by_rank), np.column_stack(by_square)


def adjusted_of(p_values: np.ndarray) -> np.ndarray:
    """Benjamini and Hochberg's adjustment; NaN counts as 1."""
    p_values = np.where(np.isnan(p_values), 1.0, p_values)
    if not len(p_values):
        return p_values
    order = np.argsort(p_values)
    ranked = p_values[order] * len(p_values) / np.arange(1, len(p_values) + 1)
    adjusted = np.empty(len(p_values))
    adjusted[order] = np.minimum(1, np.minimum.accumulate(ranked[::-1])[::-1])
    return adjusted


# --- The small models a feature's worth is read in ------------------------------------------


def model_inputs_of(table: pd.DataFrame, features: np.ndarray, training: np.ndarray
                    ) -> tuple[np.ndarray, np.ndarray]:
    """The table and features as a line's design, and as boosting reads them."""
    line = np.column_stack([additive_design_of(table, training, bent=False), features])
    codes = [pd.factorize(table[name].astype(str), sort=True)[0].astype(float)
             if table[name].dtype in (object, bool) else table[name].to_numpy(dtype=float)
             for name in table]
    return line, np.column_stack([*codes, features])


def boosted_of(inputs: np.ndarray, target: np.ndarray, training: np.ndarray, *,
               is_yes_no: bool) -> np.ndarray:
    """A small boosting fitted on Training, its predictions at every row."""
    options = {"learning_rate": 0.08, "max_iter": 50, "max_leaf_nodes": 12,
               "min_samples_leaf": 20, "early_stopping": False, "random_state": 0}
    if is_yes_no:
        model = HistGradientBoostingClassifier(**options)
        model.fit(inputs[training], target[training] > 0.5)
        return model.predict_proba(inputs)[:, 1]
    model = HistGradientBoostingRegressor(**options)
    return model.fit(inputs[training], target[training]).predict(inputs)


def worth_of(table: pd.DataFrame, features: np.ndarray, target: np.ndarray,
             expected: np.ndarray, parts: tuple[np.ndarray, np.ndarray, np.ndarray], *,
             is_yes_no: bool, boosting: bool = True) -> dict[str, float]:
    """The line's and boosting's loss on fresh rows, as points of the baseline's gained, and
    percent of the truth caught there; and both for the one Validation ranks first."""
    training, validation, fresh = parts
    line, boosted = model_inputs_of(table, features, training)
    predicted = {"line": predicted_of(line, target, training, is_yes_no=is_yes_no)}
    if boosting:
        predicted["boosted"] = boosted_of(boosted, target, training, is_yes_no=is_yes_no)
    seen = target[training]
    level = np.full(len(target), seen.mean() if is_yes_no else np.median(seen))
    base = losses_of(target[fresh], level[fresh], is_yes_no=is_yes_no).mean()
    ranks = {name: losses_of(target[validation], values[validation], is_yes_no=is_yes_no).mean()
             for name, values in predicted.items()}
    predicted["best"] = predicted[min(ranks, key=ranks.get)]
    # The better model's loss on Validation, by which a grid picks, and what the truth would gain.
    truth = expected[fresh]
    perfect = losses_of(target[fresh], truth, is_yes_no=is_yes_no).mean()
    worth = {"validation": float(min(ranks.values())),
             "ceiling gain": float(100 * (1 - perfect / base))}
    for name, values in predicted.items():
        loss = losses_of(target[fresh], values[fresh], is_yes_no=is_yes_no).mean()
        worth[f"{name} gain"] = float(100 * (1 - loss / base))
        if truth.std() > 1e-9:
            worth[f"{name} caught"] = float(
                100 * (1 - np.mean((truth - values[fresh]) ** 2) / truth.var()))
    return worth


def training_cost_of(design: np.ndarray, target: np.ndarray) -> float:
    """Schwarz's cost of a line on the rows given, from one least-squares solution: lower is
    better, and each further term costs the log of the rows."""
    spread = design.std(axis=0)
    scaled = design / np.where(spread > 0, spread, 1)
    solved, _, rank, _ = np.linalg.lstsq(scaled, target, rcond=None)
    missed = np.mean((target - scaled @ solved) ** 2)
    return float(len(target) * np.log(missed) + rank * np.log(len(target)))


# --- Study helpers --------------------------------------------------------------------------


def parts_of(training: int, validation: int, fresh: int) -> tuple[np.ndarray, ...]:
    """Row numbers of the three parts, in that order."""
    ends = np.cumsum([training, validation, fresh])
    return np.arange(ends[0]), np.arange(ends[0], ends[1]), np.arange(ends[1], ends[2])


def planted_target_of(form: np.ndarray, share: float, rng: np.random.Generator, *,
                      is_yes_no: bool) -> tuple[np.ndarray, np.ndarray]:
    """A Target that follows `form` for `share` of its variance, and its true mean or chance."""
    signal = np.zeros(len(form)) if form.std() == 0 else (form - form.mean()) / form.std()
    mean = np.sqrt(share) * signal
    latent = mean + np.sqrt(1 - share) * rng.normal(size=len(form))
    if not is_yes_no:
        return latent, mean
    cut = np.quantile(latent, 0.5)
    return (latent > cut).astype(float), stats.norm.cdf((mean - cut) / np.sqrt(1 - share))


def turning_point_of(values: np.ndarray, missed: np.ndarray) -> float:
    """Where the running sum of what a line misses, in the column's order, is furthest from 0
    (0.7's D17), between the 5th and 95th percentiles."""
    order = np.argsort(values, kind="stable")
    running = np.abs(np.cumsum(missed[order] - missed.mean()))
    edge = len(values) // 20
    return float(values[order][edge + np.argmax(running[edge:-edge])])
