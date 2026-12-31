"""The transforms table: one row per transform prepare can make, each with its function, the
column types it applies to and its tier, and the Proposals prepare makes from it.

Each Prepare transform reads Predictors alone and makes a new column beside its original,
with the change record the runner needs for it (`NewColumn`). Its function takes the
columns, the Proposal, the change its Decision kept, and the id of the Artifact that is its
evidence. Explore can also fit a combination on Training rows. A combined category with
many levels uses Training Targets from outside each row's Unit.

- **Box–Cox** for a number column above zero: λ by maximum likelihood with its interval at
  the run's confidence level (`scipy.stats.boxcox`), rounded to the simplest standard value
  inside it (none, the log, the square root, the reciprocal).
- **Yeo–Johnson** for a number column with zeros or negatives, with an interval for λ at the
  run's confidence level written here, since SciPy gives none; never log(1 + x), whose added 1
  is arbitrary, so its results swing with the column's units.
- A date's two Predictors, and nothing more: its **day of the week** and its **days since the
  first date**.
- The **combination** Predictors the Run file names: ratio, difference, product, sum.
- **Currency and percentages**, read as numbers once $ , % are removed.

Prepare shows each number column's shape and proposes no power transform: it makes one only
where a Decision in the Run file asks for it (`asked_transform_proposals`). Explore chooses, by
how a model then predicts: it straightens a skewed number column for a model or a pair that
reads it so, by the same two transforms, at the λ that fits its Training values best
(`straightening_power_of`), and gives a model a flag that says where one is zero
(`zero_flag_of`).

The table of shapes says where a power transform would help: a skew beyond ±1, and a λ that
changes something and straightens the normal Q–Q plot. It judges by sizes, never a normality
test's p-value. Two helpers serve explore's proposed log-OLS model, which reads a Target
and so is never prepare's: the Box–Cox λ from a model's residuals, and Duan's smearing
estimate of a logged Target's means. Each method's Statistics guide entry names its source.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import partial

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

# The column cache's reader of a number column's text, `measure_values`, so stripping $ , %
# reads numbers exactly as the cast does.
from .cache import (DATE_TYPES, MEASURE_TYPES, SLICE_ROWS, exact_quantiles, measure_values,
                    stated_sample)
from .encodings import target_encoding_of, uses_target_encoding
from .group_features import training_group_means_and_deviations
from .intervals import level_text, significance_level_of
from .records import ChangeRecord, Proposal
from .refusals import Refused, refuse
from .run_file import CENTERED_PRODUCT, OPERATIONS, TRAINING_OPERATIONS, TWO_COLUMN_OPERATIONS
from .text import number_text
from .wording import count_of, joined_as_list

# The λ values a Box–Cox λ is rounded to, simplest first, each with the name a Proposal gives
# it: λ 1 changes nothing; 0 is the log, 0.5 the square root, -1 the reciprocal.
STANDARD_LAMBDAS = {1.0: "none", 0.0: "log", 0.5: "square root", -1.0: "reciprocal"}
# How far from its estimate an end of λ's interval is looked for before giving up.
MOST_REACH = 64.0
# The step of the grid of λ from -5 to 5 the residual Box–Cox searches before refining.
GRID_STEP = 0.25
GRID_END = 5.0
# The new column's name ends in these for a standard Box–Cox λ, and in "box_cox" for any other:
# short names for column names, where STANDARD_LAMBDAS holds the words a Proposal says.
BOX_COX_SUFFIXES = {0.0: "log", 0.5: "sqrt", -1.0: "reciprocal"}
# A transform is proposed for a Predictor whose skew is beyond ±1, a rule of thumb for a
# highly skewed spread (the Statistics guide's "Skew and the Q–Q correlation" entry).
SKEW_LIMIT = 1.0
# The most values λ and the skew are worked out on: a seeded, stated sample beyond that.
TRANSFORM_SAMPLE_ROWS = 200_000
# A Predictor with fewer values present than this gets no transform.
FEWEST_VALUES = 20
# A power that leaves its values closer together than this share of the largest leaves mostly
# rounding between them, so their skew can't be read.
LEAST_RELATIVE_SPREAD = 1e-12
# The step every Proposal here comes from.
STEP = "transform_proposals"
# A flag beside a number column that says where it is zero, as the run log names its kind.
ZERO_FLAG = "zero flag"
TABLE_COLUMNS = ("predictor", "rows", "rows_sampled", "seed", "skew", "qq_correlation",
                 "transform", "lambda_estimate", "interval_low", "interval_high",
                 "lambda_proposed", "proposed_as", "standard_inside", "skew_after",
                 "qq_correlation_after", "proposed", "reason")
# How a combination's evidence joins its columns: "revenue divided by orders".
OPERATION_WORDS = {"ratio": " divided by ", "difference": " less ", "product": " times ",
                   "sum": " plus "}
# A day of the week's levels, Monday first, as pandas numbers them.
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
SLOPE_LEVELS = 9
COMBINED_LEVELS = 15


@dataclass(frozen=True, kw_only=True)
class PowerLambda:
    """A power transform's λ, chosen by maximum likelihood (the Statistics guide's "Box–Cox"
    entry): `estimate` is the λ that fits best, `interval` its interval at the run's confidence
    level, and `proposed` the λ a Proposal offers, named `proposed_as` ("log", "square root",
    "none" or "reciprocal" for Box–Cox, "Yeo–Johnson λ 0.3712" for Yeo–Johnson).
    `standard_inside` says whether `proposed` is a standard Box–Cox value inside the interval;
    when none lies inside, the nearest is offered, and the Proposal says so."""
    estimate: float
    interval: tuple[float, float]
    proposed: float
    proposed_as: str
    standard_inside: bool


@dataclass(frozen=True, kw_only=True)
class NewColumn:
    """What every transform returns: its new column, `values`, a Series named for it, made
    beside its raw one, and the change record the runner needs for it."""

    values: pd.Series
    change_record: ChangeRecord


@dataclass(frozen=True, kw_only=True)
class TransformRow:
    """One row of the transforms table: the transform's `name`, as a Proposal's change
    names it; its `function`, which takes the columns, the Proposal, the change its Decision
    kept and the id of the Artifact that is its evidence, and returns the new column; the
    `column_types` it applies to; its `tier` ("proposed", or "run when named" in the Run
    file); and its Statistics guide entry's file name in docs/guide/, without `.md`."""

    name: str
    function: Callable[[dict[str, pd.Series], Proposal, dict[str, object], str], NewColumn]
    column_types: tuple[str, ...]
    tier: str
    guide_entry: str


def box_cox_lambda(values: np.ndarray, level: float) -> PowerLambda:
    """The Box–Cox λ of `values`, every one above zero, by maximum likelihood with its
    interval at confidence `level` (`scipy.stats.boxcox`), rounded to the simplest standard
    value inside the interval: none, then the log, the square root and the reciprocal. When
    none lies inside, the one nearest the estimate is proposed, and `standard_inside` is
    False."""
    _check_above_zero(values, "The column")
    _, estimate, (low, high) = stats.boxcox(values, alpha=significance_level_of(level))
    return _rounded_lambda(float(estimate), (float(low), float(high)))


def yeo_johnson_lambda(values: np.ndarray, level: float) -> PowerLambda:
    """The Yeo–Johnson λ of `values`, any numbers, zeros and negatives included, by maximum
    likelihood (`scipy.stats.yeojohnson_normmax`), with its profile-likelihood interval at
    confidence `level`, which SciPy doesn't give: every λ whose log-likelihood is within half
    the `level` point of chi-squared on 1 df of the best (the Statistics guide's "Yeo–Johnson"
    entry). The estimate itself is proposed, never rounded: rounded to 0, Yeo–Johnson would be
    log(1 + x), whose added 1 is arbitrary, so its results swing with the column's units."""
    estimate = float(stats.yeojohnson_normmax(values))
    interval = _profile_interval(partial(stats.yeojohnson_llf, data=values), estimate, level)
    return PowerLambda(estimate=estimate, interval=interval, proposed=estimate,
                       proposed_as=f"Yeo–Johnson λ {number_text(estimate, pastable=True)}",
                       standard_inside=False)


def straightening_power_of(values: np.ndarray) -> dict[str, object] | None:
    """The power that straightens a number column whose Training values are `values`, every one
    of them read (`fitted_power_of`), or None where there is nothing to straighten: too few
    values, a skew within SKEW_LIMIT, one no power brings nearer 0, only two different values,
    which any power leaves as two, or a power so strong that it leaves the values the same but
    for rounding. Refused, with why, where the column is skewed and no power can be fitted to
    it."""
    present = values[np.isfinite(values)]
    if len(present) < FEWEST_VALUES or len(np.unique(present)) < 3:
        return None
    skew = float(stats.skew(present, bias=False))
    if not abs(skew) > SKEW_LIMIT:
        return None
    try:
        power = fitted_power_of(present)
    except RuntimeError as failure:
        refuse(_no_power_text(failure))
    straightened = straightened_values_of(present, power)
    if not np.isfinite(straightened).all():
        refuse(f"The power that fits it best, {power_text_of(power)}, gives a number too large "
               "to hold.")
    if not np.ptp(straightened) > LEAST_RELATIVE_SPREAD * np.abs(straightened).max():
        return None
    if not abs(float(stats.skew(straightened, bias=False))) < abs(skew):
        return None
    return power


def fitted_power_of(values: np.ndarray, seed: int | None = None) -> dict[str, object]:
    """The power transform that fits a number column's Training `values` best, by maximum
    likelihood on every one of them: Box–Cox where every one is above zero, else Yeo–Johnson.
    With a `seed`, its λ is fitted as before version 0.7, on a sample of at most
    TRANSFORM_SAMPLE_ROWS of them, so a model of an earlier run is made again as it was.
    Box–Cox's `lowest` is the smallest of them, which any later value below it is raised to, a
    positive one too. Yeo–Johnson reads any number as it is. SciPy raises a RuntimeError where
    its search for the λ finds none."""
    present = values[np.isfinite(values)]
    read = present
    if seed is not None:
        read = present[stated_sample(len(present), TRANSFORM_SAMPLE_ROWS, seed).rows]
    if (present > 0).all():
        return {"transform": "box_cox",
                "lambda": float(stats.boxcox_normmax(read, method="mle")),
                "lowest": float(present.min())}
    return {"transform": "yeo_johnson", "lambda": float(stats.yeojohnson_normmax(read))}


def _no_power_text(failure: Exception) -> str:
    """Why no power could be fitted to a column, from SciPy's `failure`, as sentences."""
    return ("The search for the power that fits it best found none. SciPy's own message: "
            f"{str(failure).strip().rstrip('.')}.")


def zero_flag_of(values: np.ndarray) -> np.ndarray:
    """1 where a number column's `values` are zero and 0 on every other row, one with no value
    among them: what a model reads beside the number where zero is a case of its own, such as
    no order at all."""
    return (values == 0).astype(np.float64)


def straightened_values_of(values: np.ndarray, power: dict[str, object]) -> np.ndarray:
    """The numbers `values` through `power`: a Box-Cox or Yeo-Johnson transform at its
    `lambda`. A missing value stays missing. Box-Cox takes only numbers above 0, so any below
    `lowest`, the smallest it was fitted on, is raised to that, a positive one too."""
    values = np.asarray(values, dtype=np.float64)
    lam = power["lambda"]
    if power["transform"] == "box_cox":
        logs = np.log(np.maximum(values, power["lowest"]))
        return logs if lam == 0 else np.expm1(lam * logs) / lam
    # Yeo-Johnson raises 1 + x to lambda, and below 0 it raises 1 - x to 2 - lambda.
    logs = np.log1p(np.abs(values))
    with np.errstate(over="ignore"):
        rises = logs if lam == 0 else np.expm1(lam * logs) / lam
        falls = -logs if lam == 2 else -np.expm1((2 - lam) * logs) / (2 - lam)
    return np.where(values >= 0, rises, falls)


def power_text_of(power: dict[str, object]) -> str:
    """A `power` in words, such as "by Box–Cox with λ 0.25"."""
    method = "Box–Cox" if power["transform"] == "box_cox" else "Yeo–Johnson"
    return f"by {method} with λ {number_text(float(power['lambda']), pastable=True)}"


def power_by_hand_text_of(name: str, power: dict[str, object]) -> str:
    """How to put a value of the column `name` through `power` by hand, as
    `straightened_values_of` does, as a sentence: what a value below the smallest Training one
    is read as, then the formula."""
    lam = float(power["lambda"])
    shown = number_text(lam, pastable=True)
    if power["transform"] == "box_cox":
        raised = f"any {name} below its smallest Training value to that value"
        if "lowest" in power:
            least = number_text(float(power["lowest"]), pastable=True)
            raised = f"any {name} below {least}, its smallest Training value, to {least}"
        formula = f"({name}^{shown} - 1) / {shown}"
        if lam == 0:
            formula = f"log({name}), the natural log"
        return f"By hand, raise {raised}, then work out {formula}."
    rises = (f"log({name} + 1), the natural log" if lam == 0 else
             f"(({name} + 1)^{shown} - 1) / {shown}")
    below = number_text(2 - lam, pastable=True)
    falls = f"-log(1 - {name})" if lam == 2 else f"-((1 - {name})^{below} - 1) / {below}"
    return (f"By hand, work out {rises} where {name} is 0 or more, and {falls} where it is "
            "below 0. A value below every Training one is read as it is.")


def straightened_columns_of(columns: Mapping[str, pd.Series],
                            powers: Mapping[str, dict[str, object]], training: np.ndarray
                            ) -> dict[str, pd.Series]:
    """`columns` with each number column `powers` names read through its power, whose `lowest`
    is its smallest value above zero on the `training` rows."""
    straightened = dict(columns)
    for name, power in powers.items():
        values = numbers_of(columns[name])
        straightened[name] = pd.Series(straightened_values_of(
            values, {**power, "lowest": lowest_above_zero_of(values[training])}),
            index=columns[name].index)
    return straightened


def lowest_above_zero_of(values: np.ndarray) -> float:
    """The smallest of `values` above zero, which Box–Cox raises any lower number to. NaN where
    none is, since it then has nothing to read the rest as."""
    lowest = float(np.min(values, where=values > 0, initial=np.inf))
    return np.nan if lowest == np.inf else lowest


def residual_box_cox_lambda(target: np.ndarray, design: np.ndarray,
                            level: float) -> PowerLambda:
    """The Box–Cox λ of a Target, every value above zero, that best fits a straight-line
    model on `design` (rows by model columns, its intercept column included): the λ whose
    model leaves the most normal, even residuals, not the λ of the Target's own spread
    (the Statistics guide's "Box–Cox from a model's residuals" entry). For explore's
    proposed log-OLS model, chosen from its residuals; prepare never calls it, since it reads a
    Target.

    By maximum likelihood, Box and Cox's profile log-likelihood
    `-(n / 2) log(RSS(λ) / n) + (λ - 1) Σ log y`, RSS(λ) the residual sum of squares of the
    transformed Target on the design; with its profile-likelihood interval at confidence
    `level`, rounded as `box_cox_lambda` rounds. The design is read a slice of rows at a
    time. The Target is divided by its geometric mean first, which changes no λ and makes
    Σ log y 0. Left in its own units, a Target far from 0 for its spread is so nearly flat at
    a low λ that RSS(λ) is lost to rounding."""
    if not np.all(np.asarray(target) > 0):
        refuse("The Target has zeros or negatives, and a Box–Cox transform (a log, a square "
               "root or another power) takes only values above zero, so no log-OLS model is "
               "proposed for it.")
    if not np.any(np.all(design == 1.0, axis=0)):
        refuse("The design has no intercept column, a column of 1s, so the residuals can't be "
               "measured around a model's level. Add one.")
    scaled = target / np.exp(np.mean(np.log(target)))
    log_likelihood = partial(_residual_log_likelihood, target=scaled, design=design,
                             products=_cross_products(design))
    grid = np.arange(-GRID_END, GRID_END + GRID_STEP / 2, GRID_STEP)
    best = grid[int(np.argmax([log_likelihood(lam) for lam in grid]))]
    refined = optimize.minimize_scalar(_below_best, args=(log_likelihood,), method="bounded",
                                       bounds=(best - GRID_STEP, best + GRID_STEP))
    estimate = float(refined.x)
    return _rounded_lambda(estimate, _profile_interval(log_likelihood, estimate, level))


def smeared_means(log_predictions: np.ndarray, residuals: np.ndarray) -> np.ndarray:
    """A logged Target's predicted means back on its own scale, by Duan's smearing estimate
    (the Statistics guide's "Smearing" entry): each prediction's exp, times the mean of the
    model's residuals' exps. exp of a log prediction alone gives a value nearer the median,
    below the mean; smearing corrects it whatever the residuals' shape, so long as their
    spread is the same along the model. `log_predictions` are the model's predictions of the
    Target's log; `residuals` its residuals on the rows it was fitted on."""
    return np.exp(log_predictions) * float(np.mean(np.exp(residuals)))


def _residual_log_likelihood(lam: float, *, target: np.ndarray, design: np.ndarray,
                             products: np.ndarray) -> float:
    """Box and Cox's profile log-likelihood of λ `lam` for `target`, whose geometric mean is
    1, on `design`, whose cross-products are `products`."""
    rows = len(target)
    columns = design.shape[1]
    design_by_target = np.zeros(columns)
    squares = 0.0
    for start in range(0, rows, SLICE_ROWS):
        transformed = special.boxcox(target[start:start + SLICE_ROWS], lam)
        design_by_target += design[start:start + SLICE_ROWS].T @ transformed
        squares += float(transformed @ transformed)
    coefficients = np.linalg.lstsq(products, design_by_target, rcond=None)[0]
    residual_squares = squares - float(coefficients @ design_by_target)
    if not np.isfinite(residual_squares) or residual_squares <= 0:
        return -np.inf
    return -rows / 2 * np.log(residual_squares / rows)


def _cross_products(design: np.ndarray) -> np.ndarray:
    """The design's columns' sums of products, X'X, a slice of rows at a time."""
    products = np.zeros((design.shape[1], design.shape[1]))
    for start in range(0, len(design), SLICE_ROWS):
        block = design[start:start + SLICE_ROWS]
        products += block.T @ block
    return products


def _below_best(lam: float, log_likelihood: Callable[[float], float]) -> float:
    """The log-likelihood at `lam`, turned round so that the best λ is the smallest."""
    return -log_likelihood(lam)


def _check_above_zero(values: np.ndarray, what: str) -> None:
    """Refuse `values` unless every one is above zero, as Box–Cox needs."""
    if not np.all(values > 0):
        refuse(f"{what} has zeros or negatives, and a Box–Cox transform (a log, a square "
               "root or another power that draws in a long tail) takes only values above zero. "
               "Use Yeo–Johnson, which takes any number (see the Statistics guide's entries).")


def _profile_interval(log_likelihood: Callable[[float], float], estimate: float,
                      level: float) -> tuple[float, float]:
    """The λ values either side of `estimate` where `log_likelihood` falls half the `level`
    point of chi-squared on 1 df below its best: the ends of λ's profile-likelihood interval
    at confidence `level`. Each end is looked for within 1 of the estimate, then 2, 4 and so
    on, up to 64."""
    cut = log_likelihood(estimate) - stats.chi2.ppf(level, 1) / 2
    ends = []
    for side in (-1.0, 1.0):
        reach = 1.0
        while log_likelihood(estimate + side * reach) > cut:
            reach *= 2
            if reach > MOST_REACH:
                refuse("The data can't pin down the power λ to raise these values to: even λ "
                       f"{number_text(MOST_REACH)} away from the best fits them almost as "
                       "well. The values are too few, or too even, for a power transform.")
        far = estimate + side * reach
        ends.append(optimize.brentq(_above_cut, min(estimate, far), max(estimate, far),
                                    args=(log_likelihood, cut)))
    return float(ends[0]), float(ends[1])


def _above_cut(lam: float, log_likelihood: Callable[[float], float], cut: float) -> float:
    """How far `log_likelihood` at `lam` lies above `cut`: zero at an end of the interval."""
    return float(log_likelihood(lam)) - cut


def _rounded_lambda(estimate: float, interval: tuple[float, float]) -> PowerLambda:
    """The simplest standard λ inside `interval`, or the nearest to `estimate` when none is."""
    low, high = interval
    for value, name in STANDARD_LAMBDAS.items():
        if low <= value <= high:
            return PowerLambda(estimate=estimate, interval=interval, proposed=value,
                               proposed_as=name, standard_inside=True)
    nearest = min(STANDARD_LAMBDAS, key=lambda value: abs(value - estimate))
    return PowerLambda(estimate=estimate, interval=interval, proposed=nearest,
                       proposed_as=STANDARD_LAMBDAS[nearest], standard_inside=False)


def box_cox(columns: dict[str, pd.Series], proposal: Proposal, change: dict[str, object],
            artifact_id: str) -> NewColumn:
    """The Box–Cox transform of the column `proposal` names, with the λ `change` holds, as a
    new column beside it (the Statistics guide's "Box–Cox" entry): λ 0 is its log, named
    `<column>_log`; 0.5 its square root, `<column>_sqrt`; -1 its reciprocal, 1 / x,
    `<column>_reciprocal`, whose order is turned round; any other λ is (x^λ - 1) / λ,
    `<column>_box_cox`. Every value present must be above zero."""
    raw = proposal.columns[0]
    values = _numbers_of(columns, raw)
    _check_above_zero(values[~np.isnan(values)], raw)
    lam = float(change["lambda"])
    if lam == 1.0:
        refuse(f"A Box–Cox λ of 1 leaves {raw} as it is, so it makes no new column. Reject the "
               "Proposal to keep the column as it was.")
    made = _box_cox_of(values, lam)
    suffix = BOX_COX_SUFFIXES.get(lam, "box_cox")
    reason = (f"{raw} by Box–Cox with λ {number_text(lam, pastable=True)} "
              f"({_power_text(lam)}), so its long tail pulls less on a straight-line fit.")
    return _new_column(columns, f"{raw}_{suffix}", made, proposal, artifact_id, reason)


def _box_cox_of(values: np.ndarray, lam: float) -> np.ndarray:
    """The Box–Cox transform of `values` with λ `lam`."""
    if lam == 0.0:
        return np.log(values)
    if lam == 0.5:
        return np.sqrt(values)
    if lam == -1.0:
        return 1 / values
    return special.boxcox(values, lam)


def yeo_johnson(columns: dict[str, pd.Series], proposal: Proposal, change: dict[str, object],
                artifact_id: str) -> NewColumn:
    """The Yeo–Johnson transform of the column `proposal` names, with the λ `change` holds,
    as a new column beside it, `<column>_yeo_johnson` (the Statistics guide's "Yeo–Johnson"
    entry). It takes any number, zeros and negatives included; a missing value stays
    missing."""
    raw = proposal.columns[0]
    values = _numbers_of(columns, raw)
    lam = float(change["lambda"])
    made = _yeo_johnson_of(values, lam)
    reason = (f"{raw} by Yeo–Johnson with λ {number_text(lam, pastable=True)}, "
              "since it has zeros or negatives, so its long tail pulls less on a straight-line "
              "fit.")
    return _new_column(columns, f"{raw}_yeo_johnson", made, proposal, artifact_id, reason)


def _yeo_johnson_of(values: np.ndarray, lam: float) -> np.ndarray:
    """The Yeo–Johnson transform of `values` with λ `lam`, a missing one still missing."""
    present = ~np.isnan(values)
    made = np.full(len(values), np.nan)
    made[present] = stats.yeojohnson(values[present], lmbda=lam)
    return made


def day_of_week(columns: dict[str, pd.Series], proposal: Proposal, change: dict[str, object],
                artifact_id: str) -> NewColumn:
    """The day of the week of the date column `proposal` names, as a new category column
    beside it, `<column>_day_of_week`, its levels Monday to Sunday (the Statistics guide's
    "Day of the week" entry). A missing date gives a missing day."""
    raw = proposal.columns[0]
    dates = _dates_of(columns, raw)
    made = pd.Categorical(dates.dt.day_name(), categories=list(DAYS))
    reason = (f"The day of the week of {raw}, so a model can tell days of the week apart: "
              "one of the two Predictors prepare makes from a date.")
    return _new_column(columns, f"{raw}_day_of_week", made, proposal, artifact_id, reason)


def days_since_first_date(columns: dict[str, pd.Series], proposal: Proposal,
                          change: dict[str, object], artifact_id: str) -> NewColumn:
    """The whole days from the first date, which `change` holds as `first_date` (such as
    "2024-01-01"), to each date of the column `proposal` names, as a new number column
    beside it, `<column>_days_since_first` (the Statistics guide's "Days since the first
    date" entry). A timestamp counts by its calendar day; a missing date gives a missing
    number."""
    raw = proposal.columns[0]
    dates = _dates_of(columns, raw)
    first = pd.Timestamp(str(change["first_date"]))
    made = _days_since(dates, first)
    reason = (f"The days from {first:%Y-%m-%d}, the first date of {raw}, to each date, so a "
              "model can follow a slow drift over time: one of the two Predictors prepare "
              "makes from a date.")
    return _new_column(columns, f"{raw}_days_since_first", made, proposal, artifact_id, reason)


def _days_since(dates: pd.Series, first: pd.Timestamp) -> np.ndarray:
    """The whole days from `first` to each of `dates`, a missing one NaN."""
    return (dates.dt.normalize() - first).dt.days.to_numpy(dtype=float, na_value=np.nan)


def combination(columns: dict[str, pd.Series], proposal: Proposal, change: dict[str, object],
                artifact_id: str) -> NewColumn:
    """The combination Predictor the Run file names, as a new column `change["name"]` beside
    the columns `proposal` names, in their order (the Statistics guide's "Combination
    Predictors" entry): a "ratio" or "difference" of two, or a "product" or "sum" of two or
    more, as `change["operation"]` says. A row missing any of them is missing, and so is a
    ratio whose second column is 0."""
    operation = str(change["operation"])
    _check_combination(str(change["name"]), operation, proposal.columns)
    if operation in TRAINING_OPERATIONS:
        refuse(f"The {operation} combination requires Training rows in Explore.")
    values = [_numbers_of(columns, name) for name in proposal.columns]
    made = _arithmetic_combination_of(operation, values)
    reason = (f"The {operation} of {joined_as_list(proposal.columns)}, a combination Predictor "
              "named in the Run file.")
    return _new_column(columns, str(change["name"]), made, proposal, artifact_id, reason)


def _arithmetic_combination_of(operation: str, values: list[np.ndarray]) -> np.ndarray:
    if operation == "ratio":
        made = np.full(len(values[0]), np.nan)
        np.divide(values[0], values[1], out=made, where=values[1] != 0)
        return made
    if operation == "difference":
        return values[0] - values[1]
    if operation == "product":
        made = values[0].copy()
        for value in values[1:]:
            made *= value
        return made
    return np.sum(np.vstack(values), axis=0)


def is_category_dtype(dtype: object) -> bool:
    """Whether a Clean dataset column is a category or yes/no."""
    return isinstance(dtype, pd.CategoricalDtype) or pd.api.types.is_bool_dtype(dtype)


def training_combination_of(
    columns: Mapping[str, pd.Series], proposal: Proposal, change: dict[str, object],
    artifact_id: str, *, training_rows: np.ndarray, target: np.ndarray | None = None,
    units: np.ndarray | None = None,
) -> list[NewColumn]:
    """Make a named combination with the Training rows allowed to fit it.

    For example, name `"slope by level"` with `["items", "site"]` to give items a separate
    slope at each of the largest sites and one for the rest. `"deviation from group"`
    subtracts the Training site mean. `change["straightened"]` gives the power each number
    column it names is read through first. `"combined"` joins category columns in order.
    Pass aligned Target values and Unit codes for a combination above 50 Training levels.
    """
    operation = str(change["operation"])
    made_from = proposal.columns
    made = training_combination_values_of(columns, made_from, change, training_rows,
                                          target=target, units=units)
    reason = (f"The {operation} of {joined_as_list(made_from)}, using Training rows to "
              "fit the combination.")
    if proposal.evidence:
        reason += f" {proposal.evidence}"
    index = columns[made_from[0]].index
    return [_new_column(columns, name, values, proposal, artifact_id, reason, index=index)
            for name, values in made.items()]


def training_combination_values_of(
    columns: Mapping[str, pd.Series], made_from: list[str], change: dict[str, object],
    training_rows: np.ndarray, *, target: np.ndarray | None = None,
    units: np.ndarray | None = None,
) -> dict[str, np.ndarray | pd.Categorical]:
    """Fit a combination on the indicated Training rows and give it in input row order."""
    name, operation = combination_name_and_operation_of(change)
    _check_combination(name, operation, made_from)
    _check_training_flags(change, operation)
    for source in made_from:
        if source not in columns:
            refuse(f"{name} needs the column {source}. Check the Run file's combinations.")
    _check_straightened(name, columns, made_from, change)
    columns = straightened_columns_of(columns, change.get("straightened", {}), training_rows)
    if operation == "combined":
        sources = [_category_of(columns[source], source) for source in made_from]
        return {name: _combined_of(sources, training_rows, target, units)}
    if operation in ("slope by level", "deviation from group"):
        numbers = _numbers_of(columns, made_from[0])
        groups = _category_of(columns[made_from[1]], made_from[1])
        codes, levels = pd.factorize(groups, sort=True)
        if operation == "slope by level":
            return _slopes_by_level(name, numbers, codes, levels, training_rows)
        _, deviation = training_group_means_and_deviations(numbers, codes, training_rows)
        return {name: deviation}
    values = [_numbers_of(columns, source) for source in made_from]
    # A straightened column is held by `values` alone, so each is let go once it is centred.
    del columns
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        if (operation == "ratio" and change.get("positive_training") is True
                and not _positive_training_of(values, training_rows)):
            return {}
        if operation == CENTERED_PRODUCT or change.get("center_on_training") is True:
            centers = change.get("centers")
            if centers is None:
                centers = [_training_median(value, training_rows) for value in values]
            for place, (value, center) in enumerate(zip(values, centers, strict=True)):
                values[place] = value - center
            operation = "product"
        return {name: _arithmetic_combination_of(operation, values)}


def combination_name_and_operation_of(change: dict[str, object]) -> tuple[str, str]:
    """Read a saved combination's name and operation as nonempty text."""
    if not isinstance(change, dict):
        refuse("Give the saved combination as an object with its 'name' and 'operation'.")
    name = change.get("name")
    operation = change.get("operation")
    if not isinstance(name, str) or not name.strip():
        refuse("Give the new column's name as text under 'name' in the saved combination.")
    if not isinstance(operation, str) or not operation.strip():
        refuse(f"Give the operation for {name!r} as text under 'operation'.")
    return name, operation


def _check_straightened(name: str, columns: Mapping[str, pd.Series], made_from: list[str],
                        change: dict[str, object]) -> None:
    """Refuse a saved combination `name` that straightens anything but its number columns."""
    for source in change.get("straightened", {}):
        if source not in made_from or not is_number_dtype(columns[source].dtype):
            refuse(f"{name} can't straighten {source}: it isn't one of its number columns. "
                   "Check the Run file's combinations.")


def _check_training_flags(change: dict[str, object], operation: str) -> None:
    for key, expected in (("positive_training", "ratio"), ("center_on_training", "product")):
        if key not in change:
            continue
        if not isinstance(change[key], bool):
            refuse(f"Give {key!r} as true or false in the saved combination.")
        if operation != expected:
            refuse(f"Use {key!r} only with the {expected} operation.")


def _positive_training_of(values: list[np.ndarray], training: np.ndarray) -> bool:
    return all(all_positive_finite_of(value[training]) for value in values)


def all_positive_finite_of(values: np.ndarray) -> bool:
    """Whether every value is present, finite and above zero, with at least one value."""
    return bool(values.size and np.all(np.isfinite(values) & (values > 0)))


def training_centers_of(columns: Mapping[str, pd.Series], names: tuple[str, ...],
                        training: np.ndarray) -> list[float]:
    """The Training medians the centered product subtracts before multiplying."""
    return [_training_median(_numbers_of(columns, name), training) for name in names]


def _training_median(values: np.ndarray, training: np.ndarray) -> float:
    observed = values[training & np.isfinite(values)]
    median, = exact_quantiles(observed, [0.5])
    return float(median)


def _category_of(series: pd.Series, name: str) -> pd.Series:
    if not is_category_dtype(series.dtype):
        refuse(f"{name} isn't a category or yes/no column, so this combination can't use it.")
    return series


def ranked_training_levels_of(codes: np.ndarray, count: int,
                              training: np.ndarray) -> np.ndarray:
    """Observed level codes, from the most Training rows to the fewest, omitting missing."""
    counts = np.bincount(codes[training & (codes >= 0)], minlength=count)
    observed = np.flatnonzero(counts)
    return observed[np.argsort(-counts[observed], kind="stable")]


def _slopes_by_level(name: str, numbers: np.ndarray, codes: np.ndarray, levels: pd.Index,
                     training: np.ndarray) -> dict[str, np.ndarray]:
    ranked = ranked_training_levels_of(codes, len(levels), training)
    named = ranked[:SLOPE_LEVELS]
    present = np.isfinite(numbers) & (codes >= 0)
    if len(ranked) <= SLOPE_LEVELS:
        present &= np.isin(codes, named)
    slopes = {}
    for code in named:
        column = f"{name}={levels[code]}"
        while column in slopes:
            column += " (another level)"
        slopes[column] = _slope_of(numbers, codes == code, present)
    if len(ranked) > SLOPE_LEVELS:
        slopes[f"{name}_other"] = _slope_of(numbers, ~np.isin(codes, named), present)
    return slopes


def _slope_of(numbers: np.ndarray, matches: np.ndarray, observed: np.ndarray) -> np.ndarray:
    values = np.where(matches, numbers, 0.0)
    values[~observed] = np.nan
    return values


def _combined_of(sources: list[pd.Series], training: np.ndarray, target: np.ndarray | None,
                 units: np.ndarray | None) -> np.ndarray | pd.Categorical:
    codes, count = _joint_codes_of(sources)
    ranked = ranked_training_levels_of(codes, count, training)
    if uses_target_encoding(len(ranked), model="", search=False):
        if target is None or units is None:
            refuse("This combined category has more than 50 Training levels. Give the "
                   "Target values and Unit codes to make its target encoding.")
        return target_encoding_of(pd.Series(codes, copy=False), target, training, units=units)
    return _commonest_joined_of(sources, codes, count, ranked)


def _commonest_joined_of(sources: list[pd.Series], codes: np.ndarray, count: int,
                         ranked: np.ndarray) -> pd.Categorical:
    """The `sources` joined into one category: a level for each of the commonest of their
    `count` joint `codes`, which `ranked` lists by their Training rows, and one for the
    rest."""
    named = ranked[:COMBINED_LEVELS]
    labels = _joint_labels_of(sources, codes, named)
    other = "Other"
    while other in labels:
        other += " (pooled)"
    mapping = np.full(count + 1, len(labels), dtype=np.int8)
    mapping[named] = np.arange(len(labels))
    mapping[-1] = -1
    return pd.Categorical.from_codes(mapping[codes], [*labels, other])


def _joint_codes_of(sources: list[pd.Series]) -> tuple[np.ndarray, int]:
    codes, levels = pd.factorize(sources[0], sort=True)
    count = len(levels)
    for source in sources[1:]:
        right, levels = pd.factorize(source, sort=True)
        present = (codes >= 0) & (right >= 0)
        paired, distinct = pd.factorize(codes[present] * len(levels) + right[present],
                                        sort=True)
        codes[~present] = -1
        codes[present] = paired
        count = len(distinct)
    return codes, count


def _joint_labels_of(sources: list[pd.Series], codes: np.ndarray,
                     named: np.ndarray) -> list[str]:
    labels = []
    for code in named:
        position = np.argmax(codes == code)
        label = " | ".join(str(source.iloc[position]) for source in sources)
        while label in labels:
            label += " (another combination)"
        labels.append(label)
    return labels


def strip_currency(columns: dict[str, pd.Series], proposal: Proposal,
                   change: dict[str, object], artifact_id: str) -> NewColumn:
    """The numbers in the text column `proposal` names once each of the characters `change`
    lists under `strip` ($ , %) is removed, as a new number column beside it,
    `<column>_number` (the Statistics guide's "Currency and percentages" entry): "$1,234.50"
    is 1234.5 and "12%" is 12. It has no Proposal of its own here: prepare proposes it with
    the column's type (`column_types.type_proposals`), and the column cache applies it as it
    casts; this reads by the cache's own reader, so the two never part."""
    raw = proposal.columns[0]
    text = columns[raw].astype(object)
    made = measure_values(text, {"type": "numeric", "strip": list(change["strip"])})
    reason = (f"{raw} as numbers, once {' '.join(change['strip'])} are removed from its "
              "values, which every value fits.")
    return _new_column(columns, f"{raw}_number", made, proposal, artifact_id, reason)


def transform_row(name: str) -> TransformRow:
    """The row of the transforms table named `name`, such as "box_cox"; refused for a name
    the table doesn't hold."""
    for row in TRANSFORMS:
        if row.name == name:
            return row
    refuse(f"{name} isn't a transform the Toolbox makes. The transforms are "
           f"{joined_as_list([row.name for row in TRANSFORMS])}.")


def power_transform_table(columns: dict[str, pd.Series], predictors: list[str],
                          seed: int, level: float) -> pd.DataFrame:
    """For each number Predictor `predictors` names, read from `columns` and never any other
    column, so never a Target: how skewed it is, and the power transform that would make it less
    so (the Statistics guide's "Skew and the Q–Q correlation" entry). One row per number
    Predictor, in their order: its `rows` present and `rows_sampled`, a seeded sample of at most
    TRANSFORM_SAMPLE_ROWS of them drawn with `seed`; its `skew` and `qq_correlation`, the
    correlation of its normal Q–Q plot (1 for a straight line); the `transform`, "box_cox" when
    every value is above zero and "yeo_johnson" otherwise; λ's `lambda_estimate`, `interval_low`
    and `interval_high` (at confidence `level`), and the `lambda_proposed`, named `proposed_as`;
    the `skew_after` and `qq_correlation_after` that λ gives; whether it is `proposed`, that is,
    would help; and the `reason`. Where no power could be fitted, the row holds the shape alone.
    A transform would help when the skew is beyond ±1, the λ proposed changes something, and the
    Q–Q correlation rises: judged by the size of the skew and the straightness of the Q–Q plot,
    never a normality test's p-value, which at this many rows calls almost every column not
    normal."""
    rows = []
    for name in predictors:
        if is_number_dtype(columns[name].dtype):
            rows.append(_power_transform_row(name, _numbers_of(columns, name), seed, level))
    return pd.DataFrame(rows, columns=list(TABLE_COLUMNS))


def power_transform_proposals(table: pd.DataFrame, artifact_id: str,
                              level: float) -> list[Proposal]:
    """A `transform:<column>` Proposal for each row of `power_transform_table`'s `table`
    that is proposed, citing the table's Artifact, `artifact_id`, its λ intervals made at
    confidence `level`. Its change names the transform and λ, such as
    {"transform": "box_cox", "lambda": 0.0}; a Decision may change the λ."""
    proposals = []
    for row in table.to_dict("records"):
        if row["proposed"]:
            proposals.append(Proposal(
                id=f"transform:{row['predictor']}", step=STEP, columns=[row["predictor"]],
                change={"transform": row["transform"],
                        "lambda": float(row["lambda_proposed"])},
                evidence=_power_evidence(row, level), artifact_ids=[artifact_id]))
    return proposals


def asked_transform_proposals(table: pd.DataFrame, asked: list[str], artifact_id: str,
                              level: float) -> list[Proposal]:
    """A `transform:<column>` Proposal for each column of `power_transform_table`'s `table`
    that is among `asked`, those the Run file holds a Decision for: how a person adds a
    transform by hand, and how a Run file from before 0.7 keeps the ones it accepted. Its
    change is the table's power, for the Decision to keep or change. Where the table has none,
    its λ is None, which only a Decision that gives a λ can go ahead with."""
    rows = table[table["predictor"].isin(asked)]
    proposals = [
        replace(proposal, evidence=f"{_asked_text(proposal.columns[0])} {proposal.evidence}")
        for proposal in power_transform_proposals(rows, artifact_id, level)]
    helped = {proposal.columns[0] for proposal in proposals}
    for row in rows.to_dict("records"):
        name = row["predictor"]
        if name in helped:
            continue
        if pd.notna(row["lambda_proposed"]):
            change = {"transform": row["transform"], "lambda": float(row["lambda_proposed"])}
            found = f"The table of shapes finds no need for one: {row['reason']}"
        else:
            # A column of too few values has no transform either: Yeo–Johnson takes any number.
            transform = row["transform"] if pd.notna(row["transform"]) else "yeo_johnson"
            change = {"transform": transform, "lambda": None}
            found = (f"The table of shapes has no λ for one: {row['reason']} To make one, give "
                     "a λ of your own as the Decision's new_value.")
        proposals.append(Proposal(
            id=f"transform:{name}", step=STEP, columns=[name], change=change,
            evidence=(f"{_asked_text(name)} {found} "
                      f"The transform is a new column beside {name}, which stays. Only {name} "
                      "was read, never a Target."),
            artifact_ids=[artifact_id]))
    return proposals


def _asked_text(name: str) -> str:
    """Why the transform of the column `name` has a Proposal, as its evidence opens."""
    return (f"The Run file holds a Decision on a transform of {name}, so this is its "
            "Proposal.")


def date_proposals(columns: dict[str, pd.Series], predictors: list[str],
                   artifact_id: str) -> list[Proposal]:
    """For each date Predictor `predictors` names, read from `columns` and never any other
    column, two Proposals, and nothing more: `day_of_week:<column>`, its day of the week,
    and `days_since_first_date:<column>`, its days since its first date, which the change
    holds. A date column with no date present gets neither."""
    proposals = []
    for name in predictors:
        if not pd.api.types.is_datetime64_any_dtype(columns[name].dtype):
            continue
        first = columns[name].min()
        if pd.isna(first):
            continue
        shared = (f"Prepare makes two Predictors from each date, its day of the week and its "
                  f"days since its first date, {first:%Y-%m-%d}, and nothing more: month and "
                  "holiday effects come from Periods, or from columns you name. Only "
                  f"{name} was read, never a Target.")
        proposals.append(Proposal(
            id=f"day_of_week:{name}", step=STEP, columns=[name],
            change={"transform": "day_of_week"}, artifact_ids=[artifact_id],
            evidence=f"{name}'s day of the week, Monday to Sunday, as a category. {shared}"))
        proposals.append(Proposal(
            id=f"days_since_first_date:{name}", step=STEP, columns=[name],
            change={"transform": "days_since_first_date", "first_date": f"{first:%Y-%m-%d}"},
            artifact_ids=[artifact_id],
            evidence=f"The whole days from {first:%Y-%m-%d} to each of {name}'s dates. "
                     f"{shared}"))
    return proposals


def combination_proposals(columns: dict[str, pd.Series],
                          combinations: list[dict[str, object]],
                          artifact_id: str) -> list[Proposal]:
    """A `combination:<name>` Proposal for each combination Predictor the Run file's
    `combinations` section names (`name`, `operation`, `columns`, `notes`), reading only the
    columns each names, with what it leaves missing in its evidence. Refused for a
    combination of a column that isn't there."""
    proposals = []
    for named in combinations:
        made_from = list(named["columns"])
        _check_combination(str(named["name"]), str(named["operation"]), made_from)
        for name in made_from:
            if name not in columns:
                refuse(f"The combination {named['name']} is made from {name}, which isn't a "
                       "column here. Check its spelling in the Run file's combinations.")
        proposals.append(Proposal(
            id=f"combination:{named['name']}", step=STEP, columns=made_from,
            change={"transform": "combination", "name": named["name"],
                    "operation": named["operation"]},
            evidence=_combination_evidence(columns, named), artifact_ids=[artifact_id]))
    return proposals


def _power_transform_row(name: str, values: np.ndarray, seed: int,
                         level: float) -> dict[str, object]:
    """One row of `power_transform_table`, for the number Predictor `name`, its λ's interval
    at confidence `level`."""
    present = values[~np.isnan(values)]
    if len(present) < FEWEST_VALUES or np.all(present == present[0]):
        return {"predictor": name, "rows": len(present), "rows_sampled": 0, "seed": seed,
                "proposed": False,
                "reason": (f"{name} has fewer than {number_text(FEWEST_VALUES)} values, or "
                           "only one value, so it has no shape to change.")}
    sample = stated_sample(len(present), TRANSFORM_SAMPLE_ROWS, seed)
    sampled = present[sample.rows]
    transform = "yeo_johnson"
    if np.all(present > 0):
        transform = "box_cox"
    skew, qq = _shape_of(sampled)
    try:
        power = _power_lambda_of(transform, sampled, level)
    except (Refused, RuntimeError) as failure:
        why = str(failure) if isinstance(failure, Refused) else _no_power_text(failure)
        return {"predictor": name, "rows": len(present), "rows_sampled": sample.size,
                "seed": seed, "skew": skew, "qq_correlation": qq, "transform": transform,
                "proposed": False, "reason": f"No power was fitted to {name}. {why}"}
    skew_after, qq_after = _shape_after(sampled, transform, power.proposed)
    reason_not_proposed = _reason_not_proposed(skew, qq, qq_after, transform, power, level)
    reason = reason_not_proposed
    if reason_not_proposed is None:
        reason = (f"Its skew is beyond ±{number_text(SKEW_LIMIT)}, and λ "
                  f"{number_text(power.proposed, pastable=True)} would straighten its Q–Q "
                  "plot.")
    return {"predictor": name, "rows": len(present), "rows_sampled": sample.size,
            "seed": seed, "skew": skew, "qq_correlation": qq, "transform": transform,
            "lambda_estimate": power.estimate, "interval_low": power.interval[0],
            "interval_high": power.interval[1], "lambda_proposed": power.proposed,
            "proposed_as": power.proposed_as, "standard_inside": power.standard_inside,
            "skew_after": skew_after, "qq_correlation_after": qq_after,
            "proposed": reason_not_proposed is None, "reason": reason}


def _power_lambda_of(transform: str, values: np.ndarray, level: float) -> PowerLambda:
    """The λ of `values` for the power transform named `transform`, its interval at
    confidence `level`."""
    if transform == "box_cox":
        return box_cox_lambda(values, level)
    return yeo_johnson_lambda(values, level)


def _shape_of(values: np.ndarray) -> tuple[float, float]:
    """The skew of `values`, adjusted for the sample's size, and the correlation of their
    normal Q–Q plot."""
    skew = float(stats.skew(values, bias=False))
    _, (_, _, correlation) = stats.probplot(values, dist="norm", fit=True)
    return skew, float(correlation)


def _shape_after(values: np.ndarray, transform: str, lam: float) -> tuple[float, float]:
    """The skew and Q–Q correlation of `values` once transformed with λ `lam`."""
    if transform == "box_cox":
        return _shape_of(special.boxcox(values, lam))
    return _shape_of(stats.yeojohnson(values, lmbda=lam))


def _reason_not_proposed(skew: float, qq: float, qq_after: float, transform: str,
                         power: PowerLambda, level: float) -> str | None:
    """Why a power transform isn't proposed, or None when it is; λ's interval is at
    confidence `level`."""
    if abs(skew) <= SKEW_LIMIT:
        return (f"Its skew, {number_text(skew)}, is within ±{number_text(SKEW_LIMIT)}: left as "
                "it is.")
    low, high = power.interval
    if transform == "box_cox" and power.proposed == 1.0:
        return (f"The nearest standard λ to its best, {number_text(power.estimate)}, is 1, "
                "which changes nothing: only a power above 1 draws in a long left tail, and "
                "none is a standard value. Name a transform in a Cleaning script if you need "
                "one.")
    if transform == "yeo_johnson" and low <= 1.0 <= high:
        return f"λ 1, which changes nothing, lies inside λ's {level_text(level)} interval."
    if qq_after <= qq:
        return (f"That λ would not straighten its Q–Q plot (its correlation goes from "
                f"{number_text(qq)} to {number_text(qq_after)}).")
    return None


def _power_evidence(row: dict[str, object], level: float) -> str:
    """A power transform Proposal's evidence, in plain sentences, from its table row, its
    λ's interval at confidence `level`."""
    name = row["predictor"]
    estimated = number_text(row["lambda_estimate"], pastable=True)
    interval = (f"{estimated} ({level_text(level)} interval "
                f"{number_text(row['interval_low'])} to {number_text(row['interval_high'])})")
    proposed = number_text(row["lambda_proposed"], pastable=True)
    if row["transform"] == "yeo_johnson":
        how = (f"It has zeros or negatives, so Yeo–Johnson is used rather than log(1 + x), "
               "whose added 1 is arbitrary, so its results swing with the column's units; "
               "Yeo–Johnson fits its λ to this column's own spread. It raises each value to a "
               f"power, λ, to draw the tail in; the best λ is {interval}, which is proposed")
    elif row["standard_inside"]:
        how = (f"A Box–Cox transform raises each value to a power, λ, to draw the tail in; "
               f"the best λ is {interval}, so λ {proposed}, the {row['proposed_as']}, a "
               "standard value inside that interval, is proposed")
    else:
        how = (f"A Box–Cox transform raises each value to a power, λ, to draw the tail in; "
               f"the best λ is {interval}, and no standard λ lies inside that interval, so "
               f"the nearest, λ {proposed}, the {row['proposed_as']}, is proposed; your "
               f"Decision may use λ {estimated} itself")
    return (f"{name} is skewed: its skew is {number_text(row['skew'])}, and the correlation of "
            f"its normal Q–Q plot is {number_text(row['qq_correlation'])}, where 1 is a "
            "straight line. A long tail lets a few extreme values pull hard on a straight-line "
            f"fit, and a curved relationship may straighten once the tail is drawn in. {how}: "
            f"the transform brings the skew to {number_text(row['skew_after'])} and the Q–Q "
            f"correlation to {number_text(row['qq_correlation_after'])}, {_sample_text(row)}. "
            f"The transform is a new column beside {name}, which stays. The Statistics guide's "
            f"Box–Cox and Yeo–Johnson entries say more. Only {name} was read, never a Target.")


def _sample_text(row: dict[str, object]) -> str:
    """Which values λ and the shape were worked out on, as the evidence says it. The seed is
    a name for the sample, written as it is, not a quantity."""
    if row["rows_sampled"] == row["rows"]:
        return f"on all {number_text(row['rows'])} of its values"
    return (f"on a seeded sample of {number_text(row['rows_sampled'])} of its "
            f"{number_text(row['rows'])} values (seed {row['seed']})")


def _combination_evidence(columns: dict[str, pd.Series], named: dict[str, object]) -> str:
    """A combination Proposal's evidence: what it is, and the rows it leaves missing."""
    made_from = list(named["columns"])
    if named["operation"] in TRAINING_OPERATIONS:
        return (f"{named['name']} uses {joined_as_list(made_from)} for "
                f"{named['operation']}, fitted on Training rows.")
    values = [_numbers_of(columns, name) for name in made_from]
    missing = int(np.sum(np.any(np.isnan(np.vstack(values)), axis=0)))
    joiner = OPERATION_WORDS[str(named["operation"])]
    text = (f"{named['name']}, {joiner.join(made_from)}, a combination Predictor named in "
            "the Run file.")
    if missing > 0:
        text += (f" {_rows_text(missing)} a missing value in one of them, so {named['name']} "
                 "is missing there.")
    zeros = 0
    if named["operation"] == "ratio":
        zeros = int(np.sum(values[1] == 0))
    if zeros > 0:
        text += (f" In {count_of(zeros, 'row')} {made_from[1]} is 0, where the ratio is "
                 "missing too.")
    if named.get("notes", "") != "":
        text += f" Your note in the Run file: {named['notes']}"
    return text


def _check_combination(name: str, operation: str, made_from: list[str]) -> None:
    """Refuse a combination whose operation the Run file doesn't know, or that has the wrong
    number of columns for it."""
    if operation not in OPERATIONS:
        refuse(f"The combination {name} has the operation {operation}, which isn't one the "
               f"Toolbox makes. The operations are {joined_as_list(list(OPERATIONS))}.")
    if operation in TWO_COLUMN_OPERATIONS and len(made_from) != 2:
        refuse(f"The combination {name} is a {operation}, which takes exactly two columns, in "
               f"order, not {number_text(len(made_from))}.")
    if len(made_from) < 2:
        refuse(f"The combination {name} is a {operation}, which takes two columns or more, not "
               f"{number_text(len(made_from))}.")


def _rows_text(count: int) -> str:
    """"1 row has" or "12 rows have", as a sentence starts."""
    if count == 1:
        return "1 row has"
    return f"{count_of(count, 'row')} have"


def _new_column(columns: Mapping[str, pd.Series], name: str, made: np.ndarray | pd.Categorical,
                proposal: Proposal, artifact_id: str, reason: str, *,
                index: pd.Index | None = None) -> NewColumn:
    """A transform's new column `name` and its change record; refused when `columns` already
    holds a column of that name."""
    if name in columns:
        refuse(f"There is already a column named {name}, so the new column can't take that "
               "name. Reject the Proposal, or rename the column that has it.")
    record = ChangeRecord(column=name, raw_columns=list(proposal.columns), reason=reason,
                          artifact_id=artifact_id, proposal_id=proposal.id)
    return NewColumn(values=pd.Series(made, name=name, index=index), change_record=record)


def _numbers_of(columns: Mapping[str, pd.Series], name: str) -> np.ndarray:
    """The number column `name` as float64, a missing value NaN; refused for any other."""
    series = columns[name]
    if not is_number_dtype(series.dtype):
        refuse(f"{name} isn't a number column (it is {series.dtype}), so this transform can't "
               "be made from it.")
    return series.to_numpy(dtype=np.float64, na_value=np.nan)


def _dates_of(columns: dict[str, pd.Series], name: str) -> pd.Series:
    """The date column `name`; refused for any other."""
    series = columns[name]
    if not pd.api.types.is_datetime64_any_dtype(series.dtype):
        refuse(f"{name} isn't a date column (it is {series.dtype}), so no day of the week or "
               "days since the first date can be made from it.")
    return series


def numbers_of(series: pd.Series) -> np.ndarray:
    """A column's values as floats, a missing value NaN. A category's are its codes, which
    are meant for a yes/no column: a Categorical of False and True reads as 0 and 1. The one
    function that reads a Clean dataset's column as numbers."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = np.asarray(series.array.codes).astype(np.float64)
        codes[codes < 0] = np.nan
        return codes
    return series.to_numpy(dtype=np.float64, na_value=np.nan)


def is_yes_no(values: np.ndarray) -> bool:
    """Whether every present value of `values`, as `numbers_of` reads them, is 0 or 1, and at
    least one is present: a yes/no column, whose mean is its share of yes."""
    present = values[~np.isnan(values)]
    return present.size > 0 and bool(np.isin(present, (0.0, 1.0)).all())


def is_number_dtype(dtype: object) -> bool:
    """Whether a column's dtype holds numbers: a Clean dataset's float64, or any integer or
    float, but not True and False. The one function for whether a column holds numbers."""
    return pd.api.types.is_numeric_dtype(dtype) and not pd.api.types.is_bool_dtype(dtype)


def _power_text(lam: float) -> str:
    """What a Box–Cox λ does, in words: "its log", or "(x^0.25 - 1) / 0.25"."""
    if lam == 0.0:
        return "its log"
    if lam == 0.5:
        return "its square root"
    if lam == -1.0:
        return "its reciprocal, 1 / x, which turns its order round"
    power = number_text(lam, pastable=True)
    return f"(x^{power} - 1) / {power}"


# The table: a transform is added with one function, one row, one Statistics guide
# entry and one test. Every transform reads Predictors alone, never a Target, so a row names
# only the column types it applies to.
TRANSFORMS = (
    TransformRow(name="box_cox", function=box_cox, column_types=MEASURE_TYPES,
                 tier="proposed", guide_entry="box-cox"),
    TransformRow(name="yeo_johnson", function=yeo_johnson, column_types=MEASURE_TYPES,
                 tier="proposed", guide_entry="yeo-johnson"),
    TransformRow(name="day_of_week", function=day_of_week, column_types=DATE_TYPES,
                 tier="proposed", guide_entry="day-of-week"),
    TransformRow(name="days_since_first_date", function=days_since_first_date,
                 column_types=DATE_TYPES, tier="proposed",
                 guide_entry="days-since-first-date"),
    TransformRow(name="combination", function=combination, column_types=MEASURE_TYPES,
                 tier="run when named", guide_entry="combination-predictors"),
    # Proposed with the column's type by column_types.type_proposals, as its
    # change's "strip"; the raw column is Raw data text, and "numeric" the type it becomes.
    TransformRow(name="strip_currency", function=strip_currency, column_types=("numeric",),
                 tier="proposed", guide_entry="currency-and-percentages"),
)
