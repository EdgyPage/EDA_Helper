"""Forecasting: a weekly measure carried forward, by ARIMA models and seasonal methods, each
with its interval.

`weekly_series` makes the weekly series from rows, in one pass of fixed-size chunks: the sum,
mean or count of each week's rows, Monday to Sunday and labelled by its Monday, one series per
level of an optional Grouping column (past 8 levels, the top 7 by rows and the rest one
"Other (n levels)" series).

`forecast_of` forecasts one weekly series on the forecast's own Split
(`split.week_split`): the last `horizon` weeks the Confirmation part, the `horizon` before
them the Validation part, the rest Training. Each method's shape is chosen on Training (ETS's
trend by AIC; ARIMA's differencing by a test for a level that wanders, then its other orders by
AIC), then rolling-origin forecasts from every Validation week, its
parameters held, are scored by MAE and MASE. Seasonal naive, the same week a year before, is
the reference: another method is kept only where the weeks show a pattern to carry forward
(the known inputs explain some of them, or the weeks left after them still follow each
other) and the method's Validation MAE beats seasonal naive's. The kept method is refitted
on Training and Validation and scored once on Confirmation, then refitted on every week to
forecast forward. Its intervals are empirical: the rolling-origin errors over the method's
own standard error, pooled across weeks ahead, give the multiple of that standard error that
held 80% and 95% of them; the model's own intervals stand beside them. `forecasts_of` does
the same for each series of a mapping.
"""

from __future__ import annotations

import warnings
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from itertools import product

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tools.sm_exceptions import ConvergenceWarning, InterpolationWarning
from statsmodels.tsa.exponential_smoothing.ets import ETSModel, ETSResults
from statsmodels.tsa.forecasting.stl import STLForecast, STLForecastResults
from statsmodels.tsa.statespace.sarimax import SARIMAX, SARIMAXResults
from statsmodels.tsa.stattools import kpss

from .intervals import normal_reach_of
from .period_search import MISSING_DAY, days_of, mondays_of
from .refusals import refuse
from .split import ALL_ROWS, MISSING, TRAINING, VALIDATION, week_split
from .text import number_text, p_value_text
from .wording import count_of

# The weeks forecast, by default, and the range an analyst may set.
HORIZON_WEEKS = 13
HORIZON_RANGE = (4, 52)
# The largest ARIMA orders (p, d, q) searched: autoregressive, differencing and moving
# average.
MOST_P = 2
MOST_D = 1
MOST_Q = 2
# The Fourier pairs (a sine and a cosine of the year each) that carry a yearly season.
FOURIER_PAIRS = 4
# The years of history the seasonal methods need.
SEASONAL_YEARS = 2

# The ways a week's rows make its value.
WAYS = ("sum", "mean", "count")
# The Grouping column's levels given their own series; the rest make one "Other" series.
TOP_LEVELS = 7
# Rows turned at once into day numbers, values and levels while making the weekly series, so
# the working copies stay this size whatever the rows; the columns given are already in
# memory.
CHUNK_ROWS = 50_000
# Seasonal naive's lag, the weeks in a year, and a year's length in weeks for its shape.
SEASON_WEEKS = 52
WEEKS_PER_YEAR = 365.25 / 7
# The interval levels, in percent.
LEVELS = (80, 95)
# With fewer Validation weeks than this, not one is expected outside a 95% interval, so nothing
# tells where its ends are.
FEW_WEEKS = 20
# The chance of finding a pattern in weeks that hold none, shared by the two tests for one.
PATTERN_ALPHA = 0.05
# The Ljung-Box test reads the weeks before by up to a year's lags, and at most one lag for this
# many weeks (Hyndman and Athanasopoulos, Forecasting: Principles and Practice, sec. 5.4).
WEEKS_PER_LAG = 5
# The series of pure noise the Ljung-Box statistic is compared with, and their seed.
NOISE_SERIES = 1_999
NOISE_SEED = 0
# ARIMA is differenced where KPSS's test rejects a steady level at this chance of being wrong.
WANDERING_ALPHA = 0.05

SEASONAL_NAIVE, ETS, ARIMA, STL = "seasonal naive", "ETS", "ARIMA", "STL"
METHODS = (SEASONAL_NAIVE, ETS, ARIMA, STL)
# ETS's trends, each as (trend, damped), chosen among by AIC.
ETS_TRENDS = ((None, False), ("add", False), ("add", True))
TREND_WORDS = {(None, False): "no trend", ("add", False): "a straight trend",
               ("add", True): "a damped trend"}

INTERVAL_COLUMNS = ("forecast", "lower_80", "upper_80", "lower_95", "upper_95")
MODEL_COLUMNS = ("model_lower_80", "model_upper_80", "model_lower_95", "model_upper_95")


# A method's shape: ETS's (trend, damped), STL's the same for what its yearly shape leaves,
# ARIMA's (p, d, q) orders, None for seasonal naive.
Shape = tuple[str | None, bool] | tuple[int, int, int] | None


@dataclass(frozen=True, kw_only=True)
class MethodChoice:
    """How a forecast's method was chosen and how it forecasts, for the run log: its `shape`;
    how many pairs of the year's sine and cosine ARIMA reads (0 for none); the p-value of the
    test for a pattern; how many of the method's standard errors each interval reaches
    (`interval_multiples`, by level); why each method not tried or not fitted was `left_out`;
    and the `refits_failed`, "confirmation" or "forecast", where the method kept its earlier
    parameters since its fit to the later weeks didn't converge."""
    shape: Shape
    fourier_pairs: int
    pattern_p_value: float
    interval_multiples: dict[int, float]
    left_out: dict[str, str]
    refits_failed: list[str]


@dataclass(frozen=True, kw_only=True)
class Forecast:
    """One weekly series' forecast: the methods' Validation scores (`methods`, indexed by
    method, with `mae` and `mase`), the kept method and its one Confirmation score, how many
    of the `held_out_weeks` Confirmation weeks fell inside each interval (`coverage`, by
    level), the forward weeks with their empirical and model intervals, the warnings and
    sentences a person reads, and how the method was chosen (`choice`; None for a forecast read
    back from its Artifacts)."""
    measure: str
    kept: str
    methods: pd.DataFrame
    confirmation_mae: float
    confirmation_mase: float
    held_out_weeks: int
    coverage: dict[int, int]
    forward: pd.DataFrame
    warnings: tuple[str, ...]
    lines: tuple[str, ...]
    choice: MethodChoice | None = None


# The weekly series.

def weekly_series(dates: pd.Series, values: pd.Series, how: str,
                  group: pd.Series | None = None) -> dict[str, pd.Series]:
    """The weekly series of `values`, each week's rows taken by `how` ("sum", "mean" or
    "count"), keyed by name and indexed by each week's Monday. With no `group`, one series;
    with one, a series per level, and past 8 levels the top 7 by rows and one series named
    "Other (n levels)" for the rest. Every series runs over the same weeks, first to last; a
    week with no rows counts 0, sums to 0, and has a missing mean."""
    return weekly_series_and_merged_levels(dates, values, how, group)[0]


def weekly_series_and_merged_levels(dates: pd.Series, values: pd.Series, how: str,
                                    group: pd.Series | None = None
                                    ) -> tuple[dict[str, pd.Series], list[str]]:
    """`weekly_series`, and the levels of `group` its "Other" series holds, most rows first; no
    level where it makes none."""
    if how not in WAYS:
        refuse(f'Make each week by "sum", "mean" or "count", not "{how}".')
    chunks = [_chunk_weeks(dates.iloc[start:start + CHUNK_ROWS],
                           values.iloc[start:start + CHUNK_ROWS], how,
                           None if group is None else group.iloc[start:start + CHUNK_ROWS])
              for start in range(0, len(dates), CHUNK_ROWS)]
    totals = pd.concat(chunks or [_chunk_weeks(dates, values, how, group)]).groupby(
        level=["level", "monday"]).sum()
    if totals.empty:
        refuse("Give the forecast rows with a date and a value: none here has both.")
    return _series_by_level(totals, how)


def _chunk_weeks(dates: pd.Series, values: pd.Series, how: str,
                 group: pd.Series | None) -> pd.DataFrame:
    """One chunk's total and rows for each level and week, by its Monday's day number."""
    days = days_of(pd.to_datetime(dates, errors="coerce"), "the date")
    kept = days != MISSING_DAY
    numbers = np.ones(len(days))
    if how != "count":
        numbers = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float)
        kept &= ~np.isnan(numbers)
    levels = ALL_ROWS if group is None else (
        group.astype("string").fillna(MISSING).to_numpy(dtype=object)[kept])
    frame = pd.DataFrame({"level": levels, "monday": mondays_of(days[kept]),
                          "total": numbers[kept], "rows": 1})
    return frame.groupby(["level", "monday"])[["total", "rows"]].sum()


def _series_by_level(totals: pd.DataFrame, how: str
                     ) -> tuple[dict[str, pd.Series], list[str]]:
    """The series of each level kept, the rest merged into "Other", over every week; and the
    levels merged."""
    rows = totals["rows"].groupby(level="level").sum()
    ranked = sorted(rows.index, key=lambda level: (-rows[level], level))
    names = {level: level for level in ranked}
    merged = []
    if len(ranked) > TOP_LEVELS + 1:
        merged = ranked[TOP_LEVELS:]
        names.update(dict.fromkeys(merged, f"Other ({len(merged)} levels)"))
    named = totals.rename(index=names, level="level").groupby(level=["level", "monday"],
                                                               sort=False).sum()
    mondays = named.index.get_level_values("monday")
    weeks = np.arange(mondays.min(), mondays.max() + 1, 7)
    index = pd.DatetimeIndex(weeks.astype("datetime64[D]"))
    series = {}
    for name in dict.fromkeys(names.values()):
        week = _week_values_of(named.loc[name].reindex(weeks, fill_value=0), how)
        series[name] = pd.Series(week.to_numpy(), index=index, name=name)
    return series, merged


def _week_values_of(weeks: pd.DataFrame, how: str) -> pd.Series:
    """Each week's value taken by `how`, from its rows' `total` and how many `rows` it has: a
    week with none counts 0, sums to 0, and has a missing mean."""
    return {"sum": weeks["total"], "count": weeks["rows"],
            "mean": weeks["total"] / weeks["rows"].replace(0, np.nan)}[how]


# The methods. `_chosen` chooses a method's shape and parameters on the weeks it is given and
# returns a `_Fitted`: `ahead` forecasts from any history with those parameters held, `refit`
# fits the same shape's parameters again.

# STL's trend after the yearly shape is taken out: a damped one.
STL_TREND = ("add", True)


@dataclass(frozen=True, kw_only=True)
class _Ahead:
    """A forecast of the weeks ahead, and each week's standard error."""
    mean: np.ndarray
    spread: np.ndarray


@dataclass(frozen=True, kw_only=True)
class _Fitted:
    """A method with its chosen shape, and its fit where it holds parameters (ETS and
    ARIMA); seasonal naive has none, and STL's fit is the decomposition of each history. ARIMA
    reads each week less `centre`, over `scale`, so its fit is the same in any units."""
    method: str
    shape: Shape
    model: ETSResults | SARIMAXResults | None
    centre: float = 0.0
    scale: float = 1.0

    def ahead(self, history: np.ndarray, inputs: np.ndarray, future: np.ndarray,
              steps: int) -> _Ahead | None:
        """The forecast `steps` weeks on from `history`, its known inputs `inputs` and the
        weeks ahead's `future`; None where STL, refitted from every history, fails to fit."""
        if self.method == SEASONAL_NAIVE:
            return _seasonal_naive_ahead(history, steps)
        if self.method == STL:
            return _stl_ahead(history, steps)
        if self.method == ETS:
            results = _model_of(ETS, self.shape, history, inputs).smooth(self.model.params)
            prediction = results.get_prediction(start=len(history),
                                                end=len(history) + steps - 1)
            return _Ahead(mean=prediction.predicted_mean.to_numpy(),
                          spread=np.sqrt(np.asarray(prediction.forecast_variance, dtype=float)))
        results = self.model.apply(_standard_weeks_of(history, self.centre, self.scale),
                                   exog=_exog(inputs))
        prediction = results.get_forecast(steps, exog=_exog(future[:steps]))
        return _Ahead(mean=self.centre + self.scale * np.asarray(prediction.predicted_mean),
                      spread=self.scale * np.asarray(prediction.se_mean))

    def refit(self, history: np.ndarray, inputs: np.ndarray) -> _Fitted:
        """The same shape's parameters fitted on `history`; unchanged for a method that holds
        none, as it reads each history afresh, or where the new fit doesn't converge."""
        if self.model is None:
            return self
        standard = _standard_weeks_of(history, self.centre, self.scale)
        model = _quiet_fit(_model_of(self.method, self.shape, standard, inputs), disp=False)
        if model is None:
            return self
        return replace(self, model=model)


def _chosen(method: str, history: np.ndarray, inputs: np.ndarray) -> _Fitted | None:
    """`method` fitted on `history`, None where no shape converges: ETS's trend chosen by AIC,
    and ARIMA's p and q too, once `_differences_of` has chosen its d, as the AICs of fits with
    different d can't be compared."""
    if method == SEASONAL_NAIVE:
        return _Fitted(method=method, shape=None, model=None)
    if method == STL:
        return _Fitted(method=method, shape=STL_TREND, model=None)
    shapes = ETS_TRENDS
    if method == ARIMA:
        shapes = tuple(product(range(MOST_P + 1), [_differences_of(history, inputs)],
                               range(MOST_Q + 1)))
    centre, scale = _centre_and_scale_of(method, history)
    standard = _standard_weeks_of(history, centre, scale)
    fits = {shape: _quiet_fit(_model_of(method, shape, standard, inputs), disp=False)
            for shape in shapes}
    usable = {shape: fit for shape, fit in fits.items()
              if fit is not None and np.isfinite(fit.aic)}
    if not usable:
        return None
    shape = min(usable, key=lambda each: usable[each].aic)
    return _Fitted(method=method, shape=shape, model=usable[shape], centre=centre, scale=scale)


def _centre_and_scale_of(method: str, history: np.ndarray) -> tuple[float, float]:
    """What `method` takes from each week and divides it by: for ARIMA the mean and the standard
    deviation of `history`, 1 where every week is the same; 0 and 1 for any other method."""
    if method != ARIMA:
        return 0.0, 1.0
    return float(history.mean()), float(history.std()) or 1.0


def _standard_weeks_of(history: np.ndarray, centre: float, scale: float) -> np.ndarray:
    """Each week less `centre`, over `scale`; for ARIMA, to 10 decimals, so that rounding in
    other units doesn't send the fit another way."""
    if (centre, scale) == (0.0, 1.0):
        return history
    return np.round((history - centre) / scale, 10)


def _differences_of(history: np.ndarray, inputs: np.ndarray) -> int:
    """ARIMA's d, 0 or `MOST_D`: how many times to difference `history`. It is differenced where
    KPSS's test rejects a steady level in the weeks left after the known inputs, reading as many
    lags as R's `forecast::ndiffs`, which finds more wandering levels in few weeks than
    statsmodels' own choice of lags."""
    left = _residuals_of(inputs, history)
    if np.ptp(left) == 0:
        return 0
    with warnings.catch_warnings():
        # Its table of p-values stops at 0.01 and 0.1, on either side of the bar.
        warnings.simplefilter("ignore", InterpolationWarning)
        # statsmodels 0.15 warns that a later version gives a result object, which this line
        # reads the same.
        warnings.filterwarnings("ignore", message="kpss currently returns",
                                category=FutureWarning)
        _, p_value, *_ = kpss(left, regression="c",
                             nlags=int(3 * np.sqrt(len(left)) / 13))
    return MOST_D if p_value < WANDERING_ALPHA else 0


def _model_of(method: str, shape: Shape, history: np.ndarray,
              inputs: np.ndarray) -> ETSModel | SARIMAX:
    """ETS (additive error, no season) or ARIMA (the known inputs beside it, a constant where
    it isn't differenced) in `shape`, on `history`."""
    if method == ETS:
        trend, damped = shape
        return ETSModel(pd.Series(history), error="add", trend=trend, damped_trend=damped)
    return SARIMAX(history, exog=_exog(inputs), order=shape,
                   trend="c" if shape[1] == 0 else "n")


def _exog(inputs: np.ndarray) -> np.ndarray | None:
    """The known inputs as ARIMA takes them: None where there are none."""
    return inputs if inputs.shape[1] else None


def _seasonal_naive_ahead(history: np.ndarray, steps: int) -> _Ahead:
    """The same weeks a year before; the standard error is the spread of the history's
    changes from a year before."""
    start = len(history) - SEASON_WEEKS
    changes = history[SEASON_WEEKS:] - history[:-SEASON_WEEKS]
    spread = float(np.sqrt(np.mean(changes ** 2))) if len(changes) else np.nan
    return _Ahead(mean=history[start:start + steps].copy(), spread=np.full(steps, spread))


def _stl_ahead(history: np.ndarray, steps: int) -> _Ahead | None:
    """STL takes out a yearly shape and ETS with a damped trend carries the rest."""
    trend, damped = STL_TREND
    model = STLForecast(pd.Series(history), ETSModel, period=SEASON_WEEKS,
                        model_kwargs={"error": "add", "trend": trend, "damped_trend": damped})
    results = _quiet_fit(model, fit_kwargs={"disp": False})
    if results is None:
        return None
    frame = results.get_prediction(start=len(history),
                                   end=len(history) + steps - 1).summary_frame()
    return _Ahead(mean=frame["mean"].to_numpy(), spread=frame["mean_se"].to_numpy())


def _quiet_fit(model: ETSModel | SARIMAX | STLForecast, **settings: object
               ) -> ETSResults | SARIMAXResults | STLForecastResults | None:
    """The model's fit, or None where it doesn't converge; the library's notes on its
    starting values, which it replaces, are not the person's to read."""
    with warnings.catch_warnings():
        warnings.filterwarnings("error", category=ConvergenceWarning)
        warnings.filterwarnings("ignore", "Non-stationary starting autoregressive")
        warnings.filterwarnings("ignore", "Non-invertible starting MA")
        try:
            return model.fit(**settings)
        except (ConvergenceWarning, np.linalg.LinAlgError, ValueError):
            return None


# The known future inputs.

def _known_inputs(weeks: pd.DatetimeIndex, *, seasonal: bool, holidays: Iterable[str],
                  training_weeks: int) -> np.ndarray:
    """One row per week, past and forward: the yearly Fourier pairs where the weeks cover
    `SEASONAL_YEARS`, and the holidays in each week where any falls in Training."""
    columns = []
    if seasonal:
        number = np.arange(len(weeks))
        for pair in range(1, FOURIER_PAIRS + 1):
            angle = 2 * np.pi * pair * number / WEEKS_PER_YEAR
            columns += [np.sin(angle), np.cos(angle)]
    holiday_days = days_of(pd.Series(pd.to_datetime(list(holidays)), dtype="datetime64[ns]"),
                           "the holidays")
    holiday_weeks = pd.Series(mondays_of(holiday_days)).value_counts()
    in_week = holiday_weeks.reindex(days_of(pd.Series(weeks), "the weeks"),
                                    fill_value=0).to_numpy(dtype=float)
    if in_week[:training_weeks].any():
        columns.append(in_week)
    return np.column_stack(columns) if columns else np.empty((len(weeks), 0))


def _residuals_of(inputs: np.ndarray, series: np.ndarray) -> np.ndarray:
    """What is left of `series` (one value a week, or a column for each of several series) once
    its mean and what the known inputs explain are taken out."""
    design = np.column_stack([np.ones(len(inputs)), inputs])
    return series - design @ (np.linalg.pinv(design) @ series)


def _pattern_p(history: np.ndarray, inputs: np.ndarray) -> float:
    """The smaller p-value, by Bonferroni over its two tests, that the weeks hold a pattern:
    the known inputs' F test, and a Ljung-Box test of the weeks left after them."""
    left = _residuals_of(inputs, history)
    p_values = []
    if inputs.shape[1]:
        explained = np.sum((history - history.mean()) ** 2) - np.sum(left ** 2)
        freedom = len(history) - inputs.shape[1] - 1
        f_ratio = (explained / inputs.shape[1]) / (np.sum(left ** 2) / freedom)
        p_values.append(float(stats.f.sf(f_ratio, inputs.shape[1], freedom)))
    if np.ptp(left) > 0:
        p_values.append(_ljung_box_p(left, inputs))
    return min(1.0, min(p_values, default=1.0) * len(p_values))


def _ljung_box_p(left: np.ndarray, inputs: np.ndarray) -> float:
    """The Ljung-Box test's p-value that the weeks `left` after the known inputs follow one
    another: the share of `NOISE_SERIES` series of normal noise, with the same inputs taken
    out, whose statistic is as large, this series counted among them. Read on its chi-square
    curve instead, the test finds a pattern in noise too often: the curve is only near for
    many weeks, and taking inputs out makes the weeks left go together a little."""
    lags = min(SEASON_WEEKS, len(left) // WEEKS_PER_LAG)
    noise = np.random.default_rng(NOISE_SEED).standard_normal((len(left), NOISE_SERIES))
    of_noise = _ljung_box_statistics(_residuals_of(inputs, noise), lags)
    as_large = np.sum(of_noise >= _ljung_box_statistics(left[:, None], lags))
    return float((1 + as_large) / (1 + NOISE_SERIES))


def _ljung_box_statistics(left: np.ndarray, lags: int) -> np.ndarray:
    """Ljung and Box's statistic of each column of `left` over lags of 1 week to `lags`."""
    weeks = len(left)
    total = np.einsum("ij,ij->j", left, left)
    summed = np.zeros(left.shape[1])
    for lag in range(1, lags + 1):
        correlation = np.einsum("ij,ij->j", left[lag:], left[:-lag]) / total
        summed += correlation ** 2 / (weeks - lag)
    return weeks * (weeks + 2) * summed


# The forecast.

def _left_out_for_season(weeks: int, training: int, *, seasonal: bool, decomposed: bool
                         ) -> dict[str, str]:
    """Why STL, and with it the year's shape, was left out: each needs the year's shape twice,
    and STL, refitted at every rolling origin, needs it in Training."""
    if not seasonal:
        return {STL: f"The series covers {weeks} weeks, under {SEASONAL_YEARS} years, so STL "
                     "was left out and ARIMA ran without the year's shape: each needs "
                     f"{SEASONAL_YEARS} years to see the year's shape twice."}
    if not decomposed:
        return {STL: f"STL was left out: it needs {SEASONAL_YEARS} years of Training weeks to "
                     f"see the year's shape twice, and Training holds {training}."}
    return {}


def forecast_of(series: pd.Series, *, measure: str, horizon: int = HORIZON_WEEKS,
                holidays: Iterable[str] = ()) -> Forecast:
    """Forecast one weekly series, indexed by each week's Monday, `horizon` weeks forward
    (4 to 52), and return the `Forecast`: the kept method, every method's scores, the
    forward weeks with their intervals, and the Report's lines. `measure` is the measure's
    name as the lines print it, such as "orders"; `holidays` are the holiday table's dates,
    such as "2024-12-25". Refuses a series without a year of Training weeks before its two
    held-out parts of `horizon` weeks."""
    notes = []
    weeks = _weeks_of(series, measure, horizon, notes)
    parts = week_split(len(weeks), horizon)
    training = int(np.sum(parts == TRAINING))
    before_confirmation = training + int(np.sum(parts == VALIDATION))
    if training < SEASON_WEEKS:
        refuse(f"A forecast {count_of(horizon, 'week')} ahead needs at least "
               f"{count_of(SEASON_WEEKS + 2 * horizon, 'week')}, a year to fit on before the "
               f"two held-out parts of {count_of(horizon, 'week')}; this series has "
               f"{len(weeks)}.")
    seasonal = len(weeks) >= SEASONAL_YEARS * WEEKS_PER_YEAR
    decomposed = training >= SEASONAL_YEARS * SEASON_WEEKS  # STL refits from Training on
    left_out = _left_out_for_season(len(weeks), training, seasonal=seasonal,
                                    decomposed=decomposed)
    forward_weeks = pd.date_range(series.index[-1] + pd.Timedelta(weeks=1), periods=horizon,
                                  freq="7D")
    inputs = _known_inputs(series.index.append(forward_weeks), seasonal=seasonal,
                           holidays=holidays, training_weeks=training)
    methods = [method for method in METHODS if decomposed or method != STL]
    scored = _scored(methods, weeks, inputs, training, horizon, left_out)
    notes += left_out.values()
    scale = _naive_scale(weeks[:before_confirmation])
    table = pd.DataFrame({"mae": [np.mean(np.abs(each.errors)) for each in scored.values()]},
                         index=list(scored))
    table["mase"] = [_mase(mae, scale) for mae in table["mae"]]
    pattern = _pattern_p(weeks[:before_confirmation], inputs[:before_confirmation])
    kept, (on_confirmation, ahead, refits_failed) = _method_and_its_forecasts(
        _ranked(table, pattern), scored, weeks, inputs, before_confirmation, horizon, notes)
    se_multiples = _se_multiples(scored[kept].ratios)
    misses = np.abs(weeks[before_confirmation:] - on_confirmation.mean)
    coverage = {level: int(np.sum(misses <= se_multiples[level] * on_confirmation.spread))
                for level in LEVELS}
    confirmation_mae = float(np.mean(misses))
    confirmation_mase = _mase(confirmation_mae, scale)
    forward = _forward_frame(ahead, se_multiples, forward_weeks)
    lines = (_choice_line(table, kept, pattern, horizon),
             f"Scored once on the {horizon} Confirmation weeks, {kept} had an MAE of "
             f"{number_text(confirmation_mae)} (MASE {number_text(confirmation_mase)}), and "
             f"{coverage[80]} of {horizon} held-out weeks fell inside the 80% interval.",
             _forward_line(forward, measure, len(weeks), horizon,
                           pattern_shown=pattern < PATTERN_ALPHA))
    return Forecast(measure=measure, kept=kept, methods=table,
                    confirmation_mae=confirmation_mae, confirmation_mase=confirmation_mase,
                    held_out_weeks=horizon, coverage=coverage, forward=forward,
                    warnings=tuple(notes), lines=lines,
                    choice=MethodChoice(shape=scored[kept].fitted.shape,
                                        fourier_pairs=FOURIER_PAIRS if seasonal else 0,
                                        pattern_p_value=pattern,
                                        interval_multiples=se_multiples, left_out=left_out,
                                        refits_failed=refits_failed))


def _method_and_its_forecasts(ranked: list[str], scored: dict[str, _Scored],
                              weeks: np.ndarray, inputs: np.ndarray,
                              before_confirmation: int, horizon: int, notes: list[str]
                              ) -> tuple[str, tuple[_Ahead, _Ahead, list[str]]]:
    """The first of the methods `ranked` that can be fitted again to the later weeks, with what
    it then forecasts (`_held_out_and_forward`); each one that can't is noted in `notes`."""
    for kept in ranked:
        refitted = _held_out_and_forward(scored[kept].fitted, weeks, inputs,
                                         before_confirmation, horizon)
        if refitted is not None:
            break
        notes.append(f"{kept} couldn't be fitted again to the later weeks, so the next best "
                    "method was kept.")
    return kept, refitted


def _weeks_of(series: pd.Series, measure: str, horizon: int, notes: list[str]) -> np.ndarray:
    """The series' values, a week with no rows filled in from the weeks on each side, noted
    in `notes`; a horizon outside its range refused."""
    low, high = HORIZON_RANGE
    if not low <= horizon <= high:
        refuse(f"Forecast between {low} and {high} weeks ahead, not {horizon}.")
    missing = int(series.isna().sum())
    if missing:
        notes.append(f"{count_of(missing, 'week')} had no rows, so their {measure} was "
                     "filled in from the weeks on each side.")
    return series.interpolate(limit_direction="both").to_numpy(dtype=float)


def forecasts_of(series: Mapping[str, pd.Series], *, measure: str,
                 horizon: int = HORIZON_WEEKS,
                 holidays: Iterable[str] = ()) -> dict[str, Forecast]:
    """Each weekly series' forecast, by its name, one at a time."""
    holidays = tuple(holidays)
    return {name: forecast_of(weekly, measure=measure, horizon=horizon, holidays=holidays)
            for name, weekly in series.items()}


@dataclass(frozen=True, kw_only=True)
class _Scored:
    """A method fitted on Training, its rolling-origin errors over Validation, and each error
    over its forecast's standard error."""
    fitted: _Fitted
    errors: np.ndarray
    ratios: np.ndarray


def _scored(methods: list[str], weeks: np.ndarray, inputs: np.ndarray, training: int,
            horizon: int, left_out: dict[str, str]) -> dict[str, _Scored]:
    """Each method fitted on Training and scored over Validation, by method; a method that
    can't be fitted is added to those `left_out`, with why."""
    scored = {}
    for method in methods:
        fitted = _chosen(method, weeks[:training], inputs[:training])
        rolled = None if fitted is None else _rolling_errors(fitted, weeks, inputs, training,
                                                             horizon)
        if rolled is None:
            left_out[method] = (f"{method} couldn't be fitted to these weeks, so it was left "
                                "out.")
            continue
        scored[method] = rolled
    return scored


def _rolling_errors(fitted: _Fitted, weeks: np.ndarray, inputs: np.ndarray, training: int,
                    horizon: int) -> _Scored | None:
    """The forecasts from each Validation week to the part's end, the parameters held,
    scored; None if a forecast fails."""
    errors, ratios = [], []
    end = training + horizon
    for origin in range(training, end):
        ahead = fitted.ahead(weeks[:origin], inputs[:origin], inputs[origin:], end - origin)
        if ahead is None:
            return None
        missed = weeks[origin:end] - ahead.mean
        errors.append(missed)
        ratios.append(np.divide(missed, ahead.spread, out=np.full(len(missed), np.nan),
                                where=ahead.spread > 0))
    return _Scored(fitted=fitted, errors=np.concatenate(errors),
                   ratios=np.concatenate(ratios))


def _held_out_and_forward(fitted: _Fitted, weeks: np.ndarray, inputs: np.ndarray,
                          before_confirmation: int, horizon: int
                          ) -> tuple[_Ahead, _Ahead, list[str]] | None:
    """The method refitted on the weeks before Confirmation and forecast over it, then
    refitted on every week and forecast forward, and which of the two refits, "confirmation" or
    "forecast", kept the earlier parameters; None if either forecast fails."""
    earlier = fitted.refit(weeks[:before_confirmation], inputs[:before_confirmation])
    on_confirmation = earlier.ahead(weeks[:before_confirmation],
                                    inputs[:before_confirmation],
                                    inputs[before_confirmation:], horizon)
    every = fitted.refit(weeks, inputs[:len(weeks)])
    forward = every.ahead(weeks, inputs[:len(weeks)], inputs[len(weeks):], horizon)
    if on_confirmation is None or forward is None:
        return None
    # `refit` gives the fit it was called on back where the new one doesn't converge.
    refits_failed = [name for name, refitted in (("confirmation", earlier), ("forecast", every))
                     if fitted.model is not None and refitted is fitted]
    return on_confirmation, forward, refits_failed


def _naive_scale(weeks: np.ndarray) -> float:
    """MASE's scale: seasonal naive's mean absolute error within the weeks given."""
    return float(np.mean(np.abs(weeks[SEASON_WEEKS:] - weeks[:-SEASON_WEEKS])))


def _mase(mae: float, scale: float) -> float:
    """MAE over seasonal naive's within the weeks before Confirmation; missing where
    seasonal naive made no error there, so there is nothing to scale by."""
    return mae / scale if scale > 0 else float("nan")


def _ranked(table: pd.DataFrame, pattern: float) -> list[str]:
    """The methods that may be kept, best first: those whose Validation MAE beats seasonal
    naive's, by MAE, where the weeks hold a pattern, then seasonal naive."""
    beating = table[table["mae"] < table.loc[SEASONAL_NAIVE, "mae"]]
    if pattern >= PATTERN_ALPHA:
        return [SEASONAL_NAIVE]
    return [*beating["mae"].sort_values(kind="stable").index, SEASONAL_NAIVE]


def _se_multiples(ratios: np.ndarray) -> dict[int, float]:
    """The multiple of the standard error that held each level's share of the rolling-origin
    errors, by level; 0 where no forecast had a spread, as then none missed."""
    usable = np.abs(ratios[np.isfinite(ratios)])
    return {level: float(np.quantile(usable, level / 100)) if len(usable) else 0.0
            for level in LEVELS}


def _forward_frame(ahead: _Ahead, se_multiples: dict[int, float],
                   weeks: pd.DatetimeIndex) -> pd.DataFrame:
    """The forward weeks' forecast, its empirical intervals, then the model's own."""
    frame = {"forecast": ahead.mean}
    for level in LEVELS:
        frame[f"lower_{level}"] = ahead.mean - se_multiples[level] * ahead.spread
        frame[f"upper_{level}"] = ahead.mean + se_multiples[level] * ahead.spread
    for level in LEVELS:
        reach = normal_reach_of(level / 100)
        frame[f"model_lower_{level}"] = ahead.mean - reach * ahead.spread
        frame[f"model_upper_{level}"] = ahead.mean + reach * ahead.spread
    return pd.DataFrame(frame, index=weeks)[list(INTERVAL_COLUMNS + MODEL_COLUMNS)]


def _forward_line(forward: pd.DataFrame, measure: str, week_count: int, horizon: int, *,
                  pattern_shown: bool) -> str:
    """The sentence on the first forward week's 80% interval, as expected, never certain, and
    the `horizon` Validation weeks it rests on, with a caution where they are few; it
    reads on from the last weeks' pattern only where the weeks show one."""
    week = f"the week of {forward.index[0]:%Y-%m-%d}"
    opening = (f"If the weekly pattern of the last {week_count} weeks continues, {measure} in "
               f"{week}" if pattern_shown else f"In {week}, {measure}")
    caution = ", so it can be far off" if horizon < FEW_WEEKS else ""
    return (f"{opening} is expected between "
            f"{number_text(forward['lower_80'].iloc[0])} and "
            f"{number_text(forward['upper_80'].iloc[0])} (80% interval). The interval rests on "
            f"{horizon} Validation weeks{caution}.")


def _choice_line(table: pd.DataFrame, kept: str, pattern: float, horizon: int) -> str:
    naive = table.loc[SEASONAL_NAIVE, "mae"]
    if kept != SEASONAL_NAIVE:
        return (f"{kept} had a lower MAE than seasonal naive (the same week a year before) "
                f"over the {horizon} Validation weeks, an MAE of "
                f"{number_text(table.loc[kept, 'mae'])} against {number_text(naive)} "
                f"(MASE {number_text(table.loc[kept, 'mase'])}), "
                "so it is kept.")
    if pattern >= PATTERN_ALPHA:
        return ("The test for a pattern to carry forward beyond the weeks' level didn't show "
                f"one ({p_value_text(pattern)}, by Ljung-Box's test of whether the weeks "
                "follow one another and, where they cover two years, a test of the year's "
                "shape). That doesn't show that there is none, but seasonal naive (the "
                "same week a year before), the reference, is kept: another method is kept "
                "only where its MAE is lower and the test shows a pattern.")
    return (f"No method had a lower MAE than seasonal naive (the same week a year before) "
            f"over the {horizon} Validation weeks (its MAE {number_text(naive)}), so seasonal "
            "naive, the reference, is kept.")
