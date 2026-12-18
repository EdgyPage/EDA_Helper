"""Draw the graphs of an experiment: each Factor's effect, the effects' sizes and the fit's
residuals.

- **The main effects plot** (`main_effects_chart`): the Target's mean at each level of each
  Factor, a panel per Factor side by side on one scale, each mean with its t interval.
- **The interaction plot** (`interaction_chart`): one Factor's levels across and a line for
  each level of another, each cell's mean with its interval. Lines that aren't parallel, by more
  than their intervals allow, suggest one Factor's effect depends on the other's level.
- **A Pareto of standardized effects** (`effects_pareto_chart`): each term of a fit
  (`term_effects_of`) or of a run's saved tables (`term_effects_saved`) as a bar from a zero
  line, largest first. An unreplicated 2-level design's effects are divided by Lenth's pseudo
  standard error (PSE), so the line an effect must pass is Lenth's margin over the PSE; any
  other design's are divided by their interval's half-width, so an effect whose interval
  leaves out zero passes 1. Each effect stays in the Target's units, with its interval, in
  the data table and its tooltip.
- **The half-normal plot** (`half_normal_chart`), of an unreplicated 2-level design: each
  effect's size against its half-normal quantile, with the line noise effects lie along (slope
  the PSE) and Lenth's margin; the effects past the margin are named.
- **The residuals' Q-Q plot and residuals against fitted values** (`residuals_qq_chart`,
  `residuals_fitted_chart`), each of at most `MOST_POINTS` residuals, a stated sample of a
  larger fit.

Each takes a `charts_distributions.DrawnFor` and returns a `charts_distributions.Chart`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from . import page
from .cache import stated_sample
from .charts_distributions import (
    BARS_CSS, CHARACTER_WIDTH, FRAME_CSS, MOST_POINTS, WIDTH, Chart, DrawnFor, Frame,
    axis_title_of, cut_text, in_units_of, label_width, legend_marks, line_mark, nice_range, px,
    row_label, side_title, source_line_of, svg_start, text_mark, x_axis, x_of, y_axis, y_of,
)
from .designs import Design, DesignEffects, Lenth
from .intervals import interval_ends_of, level_text
from .page import escaped_text
from .records import ArtifactData
from .refusals import refuse
from .text import number_text
from .wording import count_of, level_words

# The series colours a page's palette holds, so the most levels an interaction plot draws
# as lines.
_SERIES_COLOURS = 8
# The seed of the stated sample a large fit's residual graphs draw.
_RESIDUALS_SEED = 0
# The units a Target in percent may be measured in: an effect, a difference of two percents,
# is in percentage points.
_PERCENT_UNITS = ("percent", "%")
# Beside Lenth's margin: every effect is held to it at once, so one may pass by chance.
_LENTH_NOTE = ("Every effect is held to this margin at once, so with many effects one may "
              "pass it by chance.")
EXPERIMENT_CSS = "\n".join([
    ".experiment .point{fill:var(--series-1)} .experiment .point:hover{opacity:.6}",
    ".experiment .mean-line{fill:none;stroke:var(--series-1);stroke-width:2}",
    ".experiment .interval{stroke:var(--reference);stroke-width:1.5}",
    ".experiment .identity{stroke:var(--reference);stroke-width:1;stroke-dasharray:5 4}",
    ".experiment .limit{stroke:var(--limit);stroke-width:1.5}",
    *[f".experiment .line-{index}{{fill:none;stroke:var(--series-{index});stroke-width:2}} "
      f".experiment .dot-{index}{{fill:var(--series-{index})}}"
      for index in range(1, _SERIES_COLOURS + 1)],
])
CSS = [EXPERIMENT_CSS]
# The plot's place in every graph but the Pareto, in px.
_LEFT = 76
_TOP = 28
_PLOT_HEIGHT = 252


# --- The main effects and interaction plots ---------------------------------------------------


def main_effects_chart(columns: Mapping[str, pd.Series], design: Design, target: str,
                       artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """The main effects plot of `design` (`designs.design_of`'s result over `columns`): the
    mean of `target` at each level of each Factor, with its interval at the run's confidence
    level, a panel for each Factor on one scale. Rows missing `target` or a Factor are left
    out."""
    present = _present_rows(columns, design, target)
    drawn = int(present.sum())
    data = pd.concat([_means_of(columns, design, target, [factor], present, drawn_for.level)
                      .rename(columns={factor: "level"}).assign(factor=factor)
                      for factor in design.factors], ignore_index=True)
    data = data[["factor", "level", "rows", "mean", "lower", "upper"]]
    data["level"] = data["level"].astype(object)
    y_title = axis_title_of(target, drawn_for)
    frame = _frame(_values_range(data), WIDTH - _LEFT - 16)
    gap = 12.0
    panel_width = (frame.width + gap) / len(design.factors) - gap
    parts = y_axis(frame, _y_ticks(frame), y_title)
    for place, factor in enumerate(design.factors):
        panel = data[data["factor"] == factor]
        left = frame.left + place * (panel_width + gap)
        parts.append(text_mark(left + panel_width / 2, _TOP - 10, cut_text(factor),
                               "heading", anchor="middle"))
        parts += _mean_marks(panel, design.levels[factor], frame, left, panel_width,
                             "mean-line", "point", f"{factor} ", drawn_for)
        parts += _level_labels(design.levels[factor], frame, left, panel_width)
    parts += _category_axis(frame, "level of each Factor")
    interval = level_words(drawn_for.level, "interval")
    caption = (f"Each dot is the mean of {target} at one level of a Factor, its line the "
               f"{interval} for that mean; each Factor has its own panel, on one scale. A "
               "steep panel is a Factor whose levels move the mean; a flat one barely does. "
               "Each panel averages over the other Factors' levels.")
    method = (f"Means over {count_of(drawn, 'row')}, each with a t interval at "
              f"{level_text(drawn_for.level)} confidence of the rows at that level alone, "
              "which hold the other Factors' spread too: not the effect's interval, which "
              "the fit's effects table states")
    source = source_line_of(drawn_for, [target, *design.factors], drawn,
                            len(present) - drawn, artifact_id)
    return _chart("main-effects", artifact_id, f"Mean {target} by level of each Factor",
                  "level of each Factor", y_title, source, caption, method,
                  drawn, data, parts, series=[target])


def interaction_chart(columns: Mapping[str, pd.Series], design: Design, target: str,
                      first: str, second: str, artifact_id: str, *,
                      drawn_for: DrawnFor) -> Chart:
    """The interaction plot of Factors `first` and `second` of `design`: `first`'s levels
    across and a line for each level of `second`, each point the mean of `target` in that cell
    with its interval at the run's confidence level. Lines that aren't parallel, by
    more than their intervals allow, suggest `first`'s effect depends on `second`'s level."""
    for factor in (first, second):
        if factor not in design.factors:
            refuse(f"{factor} isn't a Factor of this design, whose Factors are "
                   f"{', '.join(design.factors)}. Name two of those.")
    if first == second:
        refuse(f"{first} is named as both Factors. An interaction plot shows how one Factor's "
               "effect changes across another's levels; name two different Factors.")
    lines = [str(level) for level in design.levels[second]]
    if len(lines) > _SERIES_COLOURS:
        refuse(f"{second} has {len(lines)} levels, more than the {_SERIES_COLOURS} lines an "
               f"interaction plot can tell apart. Name {second} first, so its levels go "
               "across, and the Factor with fewer levels second.")
    present = _present_rows(columns, design, target)
    drawn = int(present.sum())
    data = _means_of(columns, design, target, [first, second], present, drawn_for.level)
    y_title = axis_title_of(target, drawn_for)
    frame = _frame(_values_range(data), WIDTH - _LEFT - 16)
    parts = y_axis(frame, _y_ticks(frame), y_title)
    for place, level in enumerate(design.levels[second], start=1):
        dodge = (place - (len(lines) + 1) / 2) * 5.0
        cell = data[data[second] == level].rename(columns={first: "level"})
        parts += _mean_marks(cell, design.levels[first], frame, frame.left + dodge,
                             frame.width, f"line-{place}", f"dot-{place}",
                             f"{second} {level}, {first} ", drawn_for)
    parts += _level_labels(design.levels[first], frame, frame.left, frame.width)
    parts += _category_axis(frame, first)
    entries = [(line_mark(f"line-{place}", 0, 0, 24, 0), name)
               for place, name in enumerate(lines, start=1)]
    parts.append(legend_marks(frame.left, frame.top + frame.height + 51, entries))
    interval = level_words(drawn_for.level, "interval")
    caption = (f"Each line joins the means of {target} at each level of {first}, for one level "
               f"of {second}; each dot's vertical line is the {interval} for that mean. "
               f"Parallel lines mean {first}'s effect is the same whatever {second}'s level; "
               f"lines that diverge or cross, by more than their intervals allow, suggest "
               f"{first}'s effect depends on {second}.")
    method = (f"Cell means over {count_of(drawn, 'row')}, each with a t interval "
              f"at {level_text(drawn_for.level)} confidence")
    source = source_line_of(drawn_for, [target, first, second], drawn,
                            len(present) - drawn, artifact_id)
    return _chart("interaction", artifact_id, f"Mean {target} by {first}, by {second}", first,
                  y_title, source, caption, method, drawn, data, parts,
                  series=lines, legend=entries)


def _present_rows(columns: Mapping[str, pd.Series], design: Design, target: str
                  ) -> np.ndarray:
    """Where a row has `target` and a level of every Factor."""
    if target not in columns:
        refuse(f"There is no column named {target}. Name the Target as the data holds it.")
    if not pd.api.types.is_numeric_dtype(columns[target]):
        refuse(f"{target} isn't a number or yes/no column, so it has no mean to draw. Name a "
               "Target of numbers or of yes/no.")
    present = np.asarray(columns[target].notna())
    for factor in design.factors:
        present = present & np.asarray(columns[factor].isin(design.levels[factor]))
    return present


def _means_of(columns: Mapping[str, pd.Series], design: Design, target: str,
              factors: list[str], present: np.ndarray, level: float) -> pd.DataFrame:
    """The `present` rows' mean of `target` in each combination of `factors`' levels that
    holds any, in the design's order: a column per Factor, then `rows`, `mean` and its t
    interval at confidence `level` (`lower`, `upper`), none for a cell of one row."""
    rows = pd.DataFrame({factor: pd.Categorical(np.asarray(columns[factor])[present],
                                                categories=design.levels[factor])
                         for factor in factors})
    rows["y"] = np.asarray(columns[target], dtype=float)[present]
    table = (rows.groupby(factors, observed=False)["y"].agg(["count", "mean", "std"])
             .reset_index().rename(columns={"count": "rows"}))
    table = table[table["rows"] > 0].reset_index(drop=True)
    reach = stats.t.ppf(interval_ends_of(level)[1], table["rows"] - 1)
    half = reach * table["std"] / np.sqrt(table["rows"])
    table["lower"] = table["mean"] - half
    table["upper"] = table["mean"] + half
    return table.drop(columns="std")


def _values_range(data: pd.DataFrame) -> tuple[float, float]:
    """The lowest and highest of the means and their intervals' ends."""
    values = data[["mean", "lower", "upper"]].to_numpy(dtype=float)
    return float(np.nanmin(values)), float(np.nanmax(values))


def _mean_marks(table: pd.DataFrame, levels: list[object], frame: Frame, left: float,
                width: float, line_class: str, dot_class: str, label: str,
                drawn_for: DrawnFor) -> list[str]:
    """A line through `table`'s means, one per `level`, each at its place among `levels`,
    spaced evenly across `width` px from `left`, each with its interval and a dot whose
    tooltip names it after `label`."""
    step = width / len(levels)
    places = {level: place for place, level in enumerate(levels)}
    xs = left + (table["level"].map(places).to_numpy(dtype=float) + 0.5) * step
    ys = y_of(frame, table["mean"].to_numpy(dtype=float))
    points = " ".join(f"{px(x)},{px(y)}" for x, y in zip(xs, ys, strict=True))
    parts = [f'<polyline class="{line_class}" points="{points}"/>']
    interval = level_words(drawn_for.level, "interval")
    for x, y, cell in zip(xs, ys, table.to_dict("records"), strict=True):
        lower, upper = cell["lower"], cell["upper"]
        tip = (f"{label}{cell['level']}: mean {number_text(cell['mean'])} over "
               f"{count_of(int(cell['rows']), 'row')}; {interval} {number_text(lower)} to "
               f"{number_text(upper)}")
        if np.isfinite(lower) and np.isfinite(upper):
            parts.append(line_mark("interval", x, y_of(frame, upper), x, y_of(frame, lower)))
        parts.append(f'<circle class="{dot_class}" cx="{px(x)}" cy="{px(y)}" r="3.5">'
                     f"<title>{escaped_text(tip)}</title></circle>")
    return parts


def _level_labels(levels: list[object], frame: Frame, left: float, width: float
                  ) -> list[str]:
    """Each of `levels`' names under the axis, spaced evenly across `width` px from `left`."""
    step = width / len(levels)
    most = max(int(step / CHARACTER_WIDTH), 3)
    return [text_mark(left + (place + 0.5) * step, frame.top + frame.height + 15,
                      cut_text(str(level), most), anchor="middle")
            for place, level in enumerate(levels)]


def _category_axis(frame: Frame, title: str) -> list[str]:
    """The axis line under a plot of levels, and its title."""
    bottom = frame.top + frame.height
    return [line_mark("axis", frame.left, bottom, frame.left + frame.width, bottom),
            text_mark(frame.left + frame.width / 2, bottom + 34, title, "axis-title",
                      anchor="middle")]


# --- The Pareto of standardized effects and the half-normal plot ------------------------------


@dataclass(frozen=True, kw_only=True)
class TermEffects:
    """What a Pareto draws of a design's terms for one Target: `effects` indexed by term, each
    with its `effect` and interval (`lower`, `upper`); whether the Target is yes/no; Lenth's
    PSE where the design has one; and the rows the effects were read from (`n`). Made from a
    fit (`term_effects_of`) or from the tables a run saved (`term_effects_saved`)."""

    target: str
    yes_no: bool
    effects: pd.DataFrame
    lenth: Lenth | None
    n: int


def term_effects_of(result: DesignEffects) -> TermEffects:
    """The terms' effects of the fit `result` (`designs.effects_of`), as the Pareto and the
    half-normal plot both draw them."""
    return TermEffects(target=result.target, yes_no=result.yes_no, effects=result.effects,
                       lenth=result.lenth, n=len(result.residuals))


def term_effects_saved(target: str, effects: pd.DataFrame,
                       fit_table: Mapping[str, object]) -> TermEffects:
    """What a Pareto draws of `target`'s effects as a run saved them.

    `effects` is the Target's effects table, one row a term, named in its `term` column.
    `fit_table` is its fit table's record, read for `yes_no` (whether the Target is yes/no),
    `lenth_pse` and `lenth_margin` (Lenth's PSE and margin, or None) and `n` (rows read)."""
    lenth = None if fit_table["lenth_pse"] is None else Lenth(
        pse=float(fit_table["lenth_pse"]), margin=float(fit_table["lenth_margin"]))
    return TermEffects(target=target, yes_no=bool(fit_table["yes_no"]),
                       effects=effects.set_index("term"), lenth=lenth, n=int(fit_table["n"]))


def effects_pareto_chart(result: TermEffects, artifact_id: str, *,
                         drawn_for: DrawnFor) -> Chart:
    """A Pareto of `result`'s standardized effects, largest first, each bar from a zero line,
    with the line an effect must pass. An unreplicated 2-level design's effects are divided by
    Lenth's PSE, and the line is Lenth's margin over the PSE. Any other design's effects are
    divided by their interval's half-width, so an effect whose interval leaves out 0 passes the
    line at 1."""
    data = result.effects.reset_index()[["term", "effect", "lower", "upper"]]
    if result.lenth is not None:
        data["standardized"] = data["effect"] / result.lenth.pse
        line = result.lenth.margin / result.lenth.pse
        method = (f"Each effect divided by Lenth's pseudo standard error (PSE "
                  f"{_effect_text(result.lenth.pse, result, drawn_for)}); an effect past "
                  f"{number_text(line, decimals=2)} stands out from the noise at "
                  f"{level_text(drawn_for.level)} confidence. {_LENTH_NOTE}")
    else:
        data["standardized"] = data["effect"] / ((data["upper"] - data["lower"]) / 2)
        line = 1.0
        method = ("Each effect divided by its interval's half-width; an effect past 1 has an "
                  f"interval at {level_text(drawn_for.level)} confidence that leaves out 0")
    data = data.sort_values("standardized", key=np.abs, ascending=False,
                            na_position="last").reset_index(drop=True)
    sizes = data["standardized"].abs().to_numpy(dtype=float)
    drawn = np.isfinite(sizes)
    if not drawn.all():
        method += f"; {count_of(int((~drawn).sum()), 'effect')} with no interval not drawn"
    x_title = "size of standardized effect"
    label_room = label_width(list(data["term"])) + 16
    _, high, ticks = nice_range(0.0, float(max(np.nanmax(sizes, initial=0.0), line)))
    frame = Frame(left=label_room, top=_TOP, width=WIDTH - label_room - 24,
                  height=22.0 * len(data), x_low=0.0, x_high=high)
    parts = [line_mark("grid", x_of(frame, tick), frame.top, x_of(frame, tick),
                       frame.top + frame.height) for tick in ticks]
    for place, term in enumerate(data.to_dict("records")):
        parts += _pareto_bar(term, frame.top + 22.0 * place, frame, result, drawn_for)
    parts.append(line_mark("baseline", frame.left, frame.top, frame.left,
                           frame.top + frame.height))
    parts.append(line_mark("limit", x_of(frame, line), frame.top - 6, x_of(frame, line),
                           frame.top + frame.height))
    parts.append(text_mark(x_of(frame, line) + 4, frame.top - 10,
                           f"line to pass: {number_text(line, decimals=2)}"))
    parts.append(side_title(16, frame.top + frame.height / 2, "term",
                            max(frame.height, 40.0)))
    parts += x_axis(frame, ticks, x_title)
    units = _effect_units_of(result, drawn_for) or f"{result.target}'s units"
    caption = (f"Each bar is one term's effect for {result.target}, standardized so terms "
               "can be compared, largest first; a bar's length is the effect's size, and its "
               "sign is in the data table and the tooltip. The vertical line is the size an "
               "effect must pass to stand out from the noise. The data table keeps each "
               f"effect in {units}, with its interval.")
    source = source_line_of(drawn_for, [result.target], result.n, 0, artifact_id)
    return _chart("effects-pareto", artifact_id, f"Standardized effect for {result.target} "
                  "by term", x_title, "term", source, caption, method, result.n,
                  data, parts, series=[x_title], height=frame.top + frame.height + 48)


def _pareto_bar(term: dict[str, object], top: float, frame: Frame, result: TermEffects,
                drawn_for: DrawnFor) -> list[str]:
    """A Pareto's row for one `term` from `top`: its name, and its bar where it has a
    standardized effect, its effect in units and interval in the tooltip."""
    parts = [row_label(str(term["term"]), frame.left - 8, top + 15)]
    standardized = float(term["standardized"])
    if not np.isfinite(standardized):
        return parts
    interval = (f"{number_text(term['effect'])} ({number_text(term['lower'])} to "
                f"{number_text(term['upper'])})")
    tip = (f"{term['term']}, effect {_with_units(interval, result, drawn_for)}; size of "
           f"standardized effect: {number_text(abs(standardized))}")
    parts.append(f'<rect class="bar" x="{px(frame.left)}" y="{px(top + 4)}" '
                 f'width="{px(x_of(frame, abs(standardized)) - frame.left)}" height="14">'
                 f"<title>{escaped_text(tip)}</title></rect>")
    return parts


def half_normal_chart(result: TermEffects, artifact_id: str, *,
                      drawn_for: DrawnFor) -> Chart:
    """The half-normal plot of an unreplicated 2-level design's effects: each effect's size,
    smallest first, against its half-normal quantile, with the line noise effects lie along
    (slope Lenth's PSE) and Lenth's margin, the size an effect must pass to stand out (the
    PSE times a t value; the Statistics guide's lenth-pse entry); the effects past the margin
    are named."""
    if result.lenth is None:
        reason = ("Its Target is yes/no" if result.yes_no else
                  "This design was replicated, or a Factor has more than 2 levels")
        refuse("A half-normal plot reads the effects of an unreplicated 2-level design (each "
               "combination run once, a number Target), where there is no spread within "
               f"cells to test them by. {reason}, so read its effects' intervals in the "
               "Pareto of standardized effects instead.")
    lenth = result.lenth
    data = result.effects.reset_index()[["term", "effect"]]
    data["size"] = data["effect"].abs()
    data = data.sort_values("size", kind="stable").reset_index(drop=True)
    data["quantile"] = stats.norm.ppf(0.5 + 0.5 * (np.arange(1, len(data) + 1) - 0.5)
                                      / len(data))
    x_title = "half-normal quantile"
    y_title = in_units_of("size of effect", result.target, drawn_for)
    x_low, x_high, x_ticks = nice_range(0.0, float(data["quantile"].max()))
    y_low, y_high, y_ticks = nice_range(0.0, float(max(data["size"].max(), lenth.margin)))
    frame = Frame(left=_LEFT, top=_TOP, width=WIDTH - _LEFT - 110, height=_PLOT_HEIGHT,
                  x_low=x_low, x_high=x_high, y_low=y_low, y_high=y_high)
    reach = min(x_high, y_high / lenth.pse)
    parts = [*y_axis(frame, y_ticks, y_title),
             line_mark("identity", x_of(frame, 0.0), y_of(frame, 0.0), x_of(frame, reach),
                       y_of(frame, lenth.pse * reach)),
             line_mark("limit", frame.left, y_of(frame, lenth.margin),
                       frame.left + frame.width, y_of(frame, lenth.margin))]
    for effect in data.to_dict("records"):
        x, y = x_of(frame, effect["quantile"]), y_of(frame, effect["size"])
        tip = (f"{effect['term']}: effect {_effect_text(effect['effect'], result, drawn_for)}"
               f", half-normal quantile {number_text(effect['quantile'])}")
        parts.append(f'<circle class="point" cx="{px(x)}" cy="{px(y)}" r="3.5">'
                     f"<title>{escaped_text(tip)}</title></circle>")
        if effect["size"] > lenth.margin:
            parts.append(text_mark(x - 6, y + 4, cut_text(effect["term"]), "label",
                                   anchor="end"))
    parts += x_axis(frame, x_ticks, x_title)
    entries = [(line_mark("identity", 0, 0, 24, 0), "Where noise effects lie"),
               (line_mark("limit", 0, 0, 24, 0), "Lenth's margin")]
    parts.append(legend_marks(frame.left, frame.top + frame.height + 51, entries))
    caption = (f"Each dot is one term's effect on {result.target}, its size against where it "
               "would fall if every effect were noise. Effects that are noise lie along the "
               "dashed line; the named effects, above the margin, stand out from the noise.")
    method = (f"Lenth's pseudo standard error (PSE) "
              f"{_effect_text(lenth.pse, result, drawn_for)}; Lenth's margin "
              f"{_effect_text(lenth.margin, result, drawn_for)} at "
              f"{level_text(drawn_for.level)} confidence. {_LENTH_NOTE}")
    source = source_line_of(drawn_for, [result.target], result.n, 0, artifact_id)
    return _chart("half-normal", artifact_id, f"Size of effect on {result.target} by "
                  "half-normal quantile", x_title, y_title, source, caption, method,
                  result.n, data, parts, series=[y_title], legend=entries)


def _effect_text(value: float, result: TermEffects, drawn_for: DrawnFor) -> str:
    """An effect, or a spread of effects, with its units where they are known."""
    return _with_units(number_text(value), result, drawn_for)


def _with_units(text: str, result: TermEffects, drawn_for: DrawnFor) -> str:
    """`text`, an effect written out (with its interval, where given), followed by the
    units effects are in where they are known."""
    units = _effect_units_of(result, drawn_for)
    if not units:
        return text
    return f"{text} {units}"


def _effect_units_of(result: TermEffects, drawn_for: DrawnFor) -> str | None:
    """The units an effect, a difference of two of the Target's values, is in, where known:
    percentage points for a yes/no Target or one measured in percent, else the Target's."""
    units = drawn_for.units.get(result.target)
    if result.yes_no or units in _PERCENT_UNITS:
        return "percentage points"
    return units


# --- The residuals ----------------------------------------------------------------------------


def residuals_qq_chart(result: DesignEffects, artifact_id: str, *,
                       drawn_for: DrawnFor) -> Chart:
    """The Q-Q plot of `result`'s residuals: each, smallest first, against the standard normal
    quantile at its place, with the line they lie along if they are normal. A fit of more than
    `MOST_POINTS` rows draws a stated sample of them."""
    rows, sample_words = _residuals_sample(result)
    residuals = np.sort(result.residuals[rows])
    theoretical = stats.norm.ppf((np.arange(1, len(residuals) + 1) - 0.5) / len(residuals))
    data = pd.DataFrame({"theoretical": theoretical, "residual": residuals})
    x_title = "standard normal quantile"
    y_title = in_units_of(f"residual of {result.target}", result.target, drawn_for)
    frame = _scatter_frame(theoretical, residuals)
    middle, spread = float(residuals.mean()), float(residuals.std())
    parts = [*y_axis(frame, _y_ticks(frame), y_title),
             line_mark("identity", x_of(frame, frame.x_low),
                       y_of(frame, middle + spread * frame.x_low), x_of(frame, frame.x_high),
                       y_of(frame, middle + spread * frame.x_high)),
             *_dots(frame, theoretical, residuals, "normal quantile", "residual"),
             *x_axis(frame, _x_ticks(frame), x_title)]
    caption = (f"Each dot is a residual of the fit to {result.target} against where it would "
               "fall if the residuals were normal. Dots along the dashed line are what normal "
               "residuals give; a bend at either end means a tail reaches further, or stops "
               "shorter, than a normal one, and the effects' intervals rest less firmly on "
               "the normal shape they assume.")
    source = source_line_of(drawn_for, [result.target], len(result.residuals), 0, artifact_id)
    return _chart("residuals-qq", artifact_id, f"Residual of {result.target} by standard "
                  "normal quantile", x_title, y_title, source, caption, sample_words,
                  len(result.residuals), data, parts, series=[y_title])


def residuals_fitted_chart(result: DesignEffects, artifact_id: str, *,
                           drawn_for: DrawnFor) -> Chart:
    """`result`'s residuals against its fitted values, with the zero line they scatter evenly
    about where the fit is right. A fit of more than `MOST_POINTS` rows draws a stated sample
    of them."""
    rows, sample_words = _residuals_sample(result)
    residuals, fitted = result.residuals[rows], result.fitted[rows]
    data = pd.DataFrame({"fitted": fitted, "residual": residuals})
    x_title = in_units_of(f"fitted {result.target}", result.target, drawn_for)
    y_title = in_units_of(f"residual of {result.target}", result.target, drawn_for)
    frame = _scatter_frame(fitted, np.append(residuals, 0.0))
    parts = [*y_axis(frame, _y_ticks(frame), y_title),
             line_mark("baseline", frame.left, y_of(frame, 0.0), frame.left + frame.width,
                       y_of(frame, 0.0)),
             *_dots(frame, fitted, residuals, "fitted", "residual"),
             *x_axis(frame, _x_ticks(frame), x_title)]
    caption = (f"Each dot is a row's residual against the value the fit gave {result.target}. "
               "Residuals scattered evenly about the zero line, as wide at every fitted value, "
               "are what a right fit gives; a curve suggests a term is missing, and a funnel "
               "suggests the spread grows with the fitted value.")
    source = source_line_of(drawn_for, [result.target], len(result.residuals), 0, artifact_id)
    return _chart("residuals-fitted", artifact_id, f"Residual of {result.target} by fitted "
                  f"{result.target}", x_title, y_title, source, caption, sample_words,
                  len(result.residuals), data, parts, series=[y_title])


def _residuals_sample(result: DesignEffects) -> tuple[np.ndarray, str]:
    """The rows of the stated sample of at most `MOST_POINTS` of `result`'s fitted rows that
    its residual graphs draw, and the method's words for it."""
    sample = stated_sample(len(result.residuals), MOST_POINTS, _RESIDUALS_SEED)
    words = f"Every one of the fit's {count_of(sample.population, 'residual')}"
    if sample.size < sample.population:
        words = (f"{number_text(sample.size)} of the fit's "
                 f"{count_of(sample.population, 'residual')}, a {sample.method}, seed "
                 f"{sample.seed}")
    return sample.rows, words


def _scatter_frame(xs: np.ndarray, ys: np.ndarray) -> Frame:
    """A scatter's plot, each scale fitted to round numbers around its values."""
    x_low, x_high, _ = nice_range(float(np.min(xs)), float(np.max(xs)))
    y_low, y_high, _ = nice_range(float(np.min(ys)), float(np.max(ys)))
    return Frame(left=_LEFT, top=_TOP, width=WIDTH - _LEFT - 16, height=_PLOT_HEIGHT,
                 x_low=x_low, x_high=x_high, y_low=y_low, y_high=y_high)


def _dots(frame: Frame, xs: np.ndarray, ys: np.ndarray, x_name: str, y_name: str
          ) -> list[str]:
    """A dot at each (x, y), its values in its tooltip. The callers pass at most
    `MOST_POINTS` of them (a stated sample), so the marks stay few at any size."""
    across, down = x_of(frame, xs), y_of(frame, ys)
    return [f'<circle class="point" cx="{px(x)}" cy="{px(y)}" r="2">'
            f"<title>{x_name} {number_text(float(x_value))}, {y_name} "
            f"{number_text(float(y_value))}</title></circle>"
            for x, y, x_value, y_value in zip(across, down, xs, ys, strict=True)]


# --- The frame and the chart ------------------------------------------------------------------


def _frame(values: tuple[float, float], width: float) -> Frame:
    """A plot of levels across `width` px, its values' scale fitted to `values`."""
    y_low, y_high, _ = nice_range(*values)
    return Frame(left=_LEFT, top=_TOP, width=width, height=_PLOT_HEIGHT, y_low=y_low,
                 y_high=y_high)


def _y_ticks(frame: Frame) -> list[float]:
    """The round numbers labelling `frame`'s values up its side."""
    return nice_range(frame.y_low, frame.y_high)[2]


def _x_ticks(frame: Frame) -> list[float]:
    """The round numbers labelling `frame`'s values across it."""
    return nice_range(frame.x_low, frame.x_high)[2]


def _chart(kind: str, artifact_id: str, title: str, x_title: str, y_title: str, source: str,
           caption: str, method: str, rows: int, data: pd.DataFrame, parts: list[str], *,
           series: list[str], legend: list[tuple[str, str]] | None = None,
           height: float | None = None) -> Chart:
    """An experiment graph of `kind` drawn from its marks (`parts`): its SVG under `title`,
    the `data` it plots over `rows` rows, its caption, method, axis titles, series and legend
    (each a mark and its words), and its Source line. Its height fits the plot and legend
    unless `height` is given."""
    entries = [] if legend is None else legend
    if height is None:
        height = _TOP + _PLOT_HEIGHT + 48 + 15 * len(entries)
    svg = "".join([svg_start(f"experiment {kind}", WIDTH, height, artifact_id, title, source),
                   *parts, "</svg>"])
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=rows, data=data, svg=svg)
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, BARS_CSS, *CSS], x_title=x_title, y_title=y_title,
                 series=series, legend=[words for _, words in entries], source_line=source)
