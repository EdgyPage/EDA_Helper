"""Each Node's effect on the final Target: one total-effect model per Node and exposure, each
holding fixed its own adjustment set from the drawn Causal graph, never one big model whose
every coefficient is read as an effect.

For each Target, each Causal graph of the run's list, each Node and each of its `exposures`
(the columns whose effect is estimated, one at a time), for every Unit and then each named
Segment:

- **The adjustment set** is the one `graph.adjustment_set` reads from the graph: the O-set
  (the set of Nodes to hold fixed that gives the narrowest interval; see the guide's
  adjustment sets entry), or the measured Nodes standing in for it, and a minimal set as a
  cross-check. Where a Node that can't be measured leaves no valid set, the effect isn't
  estimated, and the reason says why.
- **The model.** A numeric Target gets least squares (OLS), a yes/no Target a Logit, each
  streamed over every row by `streamed_fits`, with standard errors that allow the spread of
  the misses to change from row to row (HC3 for OLS, HC0 for the Logit). Where the exposure's
  Node, or a Node held fixed, has no Unit key, every Unit passing on one day shares its
  values, so the standard errors are clustered by day, with the t distribution on the days
  less one, and fewer than 30 days are warned about (Cameron and Miller 2015).
- **The contrast.** A numeric exposure moves from its 25th to its 75th percentile among the
  rows the every-Unit model used, or over the earlier estimate's contrast where
  `earlier_contrasts` gives one, so an estimate made again on new rows (such as the
  Confirmation part's) compares like with like; a yes/no exposure moves from no to yes. Each
  Segment's estimate uses the every-Unit contrast, so the Segments compare over one span.
  `difference_from_earlier_of` sets an estimate made again beside the earlier one: their
  difference and its interval, which says whether it is consistent with the earlier
  estimate: where that interval holds 0.
- **Which Segments.** The graph is asked before an exposure is estimated within a column's
  levels (`graph.why_no_estimate_within`). Where the exposure may change the column, the
  column is at the Target's own Node, or looking within it would open another route to the
  Target, one entry for the column says why
  in place of its Segments' estimates.
- **An exposure made from a Node's events** (`graph.event_columns_of`) moves by one visit or
  one hour, a count most Units share included, and its claim says so in plain words: "each
  further visit to Inspection", "having been to Rework", "each further hour from first
  start to last end at Picking".
- **A category exposure** has no contrast: its levels are each compared with the best level
  in the direction the Objective names as better (`better_of`), or with the level with the
  most rows where it names none, by `best_level.comparison_with_best` (Hsu's MCB), on the
  Target less what the adjustment set explains in a least-squares fit beside the levels. A
  yes/no Target is read there as a share, its differences in percentage points.
- **The estimate is standardized** (the g-formula): the model's prediction for every row with
  the exposure set to the contrast's high end, less the same with it at the low end, the mean
  taken over the rows. For OLS, which holds no product of terms, that is the slope times the
  contrast, in the Target's units. For the Logit it is the change in the share of Units with
  the Target yes, in percentage points, its interval by the delta method from the model's
  covariance; the ratio of the two shares is given too.
- **Sensitivity.** For a yes/no Target, the E-value (VanderWeele and Ding 2017) of that ratio
  and of its interval's end nearer 1; for a numeric one, the robustness value (Cinelli and
  Hazlett 2020) of the exposure's plain t-statistic, as its authors define it. Both
  formulas were checked against their sources, so `SENSITIVITY_FORMULAS_CHECKED` is True.
- **Multiplicity.** Each Target's effects, under every graph, for every Unit and each named
  Segment, are one family, their p-values adjusted together by Benjamini-Hochberg.
- **The words.** Each claim is one sentence inside "If the drawn graph is right and complete,
  …"; an exposure of a keyless Node reads "for Units passing on days with …", since such an
  estimate says what goes with the days, not with any one Unit. Where the graph draws no path
  from the exposure's Node to the Target, the claim says the Target would stay as it is, and
  gives the estimate as a check of the graph; `reaches_target` marks it, so no later writer
  shows it as an effect. The sentences this module writes after it (the p-values, the
  sensitivity, the share of Units that never reached the end, the warnings) use no causal
  word; the adjustment set's notes after them are `graph.py`'s. No effect is split into
  direct and indirect parts.

"Cluster" here is the statistical sense, as in `streamed_fits`: the rows of one day.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from scipy import special, stats

from .best_level import (OTHER_LEVEL, SPREAD_NOTE_FOR_A_RATE, BestLevelComparison,
                         comparison_with_best)
from .cache import exact_quantiles
from .text import TINY_NUMBER, number_text, p_value_text, percent_text
from .effect_sizes import percentile_contrast
from .graph import (
    COUNT,
    DURATION,
    HAPPENED,
    AdjustmentSet,
    CausalGraph,
    EventColumn,
    Node,
    adjustment_set,
    check_causal_graph,
    column_text,
    columns_ruled_out,
    event_column_named,
    event_step_text,
    node_named,
    order_not_drawn_note,
)
from .intervals import (benjamini_hochberg_adjusted, holds_zero, interval_ends_of, level_text,
                        normal_reach_of)
from .refusals import Refused, refuse

from .streamed_fits import StreamedFit, design_chunks, glm_fit, ols_fit
from .suite_transforms import is_yes_no
from .units import REACHED_THE_END, without_end_text
from .wording import (
    count_of, graph_conditional_sentence, joined_as_list, level_against_best_text,
)

# The percentiles a numeric exposure moves between, and how a claim names them.
CONTRAST_PERCENTILES = [0.25, 0.75]
PERCENTILES_TEXT = "its 25th to 75th percentile"
# How a claim names a contrast `earlier_contrasts` gave, read on the earlier estimate's rows.
EARLIER_CONTRAST_TEXT = "in the earlier estimate"
# What an exposure made from a Node's events moves by, for a caption that says how the others
# move.
EVENT_CONTRASTS_TEXT = ("Where an exposure is made from a Node's events, a count moves by one "
                        "more visit, a duration by one more hour, and whether it happened from "
                        "no to yes.")
# The least share of Units that had been to a Node, and that hadn't, below which the Report
# warns that nearly every Unit is alike, and that warning, `few` saying how many weren't.
LEAST_SHARE_ON_EACH_SIDE = 0.05
NEARLY_ALIKE_WARNING = ("Whether a Unit had been to {node} is the same for nearly every Unit "
                        "here ({few}), so there is little to compare: the estimate rests on "
                        "those few.")
# Below this many days, standard errors clustered by day run too small (Cameron and Miller
# 2015).
FEWEST_DAYS = 30
# Whether the E-value's and the robustness value's formulas are checked against their sources:
# both were.
SENSITIVITY_FORMULAS_CHECKED = True
# The Segment name of an effect on every Unit, before any named Segment.
EVERY_UNIT = "every Unit"
# The two models, and the sensitivity measure each carries.
OLS = "OLS"
LOGIT = "Logit"
E_VALUE = "E-value"
ROBUSTNESS_VALUE = "robustness value"
# The units a yes/no Target's change is given in.
YES_NO_UNITS = "percentage points"
# The model column's name for a category exposure's levels each compared with the best level:
# Hsu's multiple comparisons with the best.
MCB = "MCB"


@dataclass(frozen=True, kw_only=True)
class NodeEffect:
    """One exposure's effect on one Target under one Causal graph, for every Unit or one named
    Segment.

    - `graph` (its version), `node`, `exposure`, `target`, and `segment` (EVERY_UNIT, the
      Segment's name, or the column's name where the graph rules out all its Segments);
    - `model`: OLS or LOGIT, "" where not estimated;
    - `contrast` in words ("from 8 to 14, its 25th to 75th percentile", "yes rather than
      no", or "each further visit to Inspection") and `contrast_values`, its low and high ends;
    - `estimate` and its `interval`, at the run's confidence level: the Target's change across
      the contrast, in its own units, or in `units` (YES_NO_UNITS) for a yes/no Target; NaN
      where not estimated; `units` holds the units the Run file names for a numeric Target, or
      "" for none;
    - for a yes/no Target, `risk_ratio`, the share of yes at the contrast's high end over the
      share at its low end, and its `risk_ratio_interval`; NaN otherwise;
    - `p_value`, and `adjusted_p_value` after Benjamini-Hochberg across the Target's family;
    - `standard_error_kind` ("HC3", "HC0" or "clustered") and `days`, the days clustered on,
      or None;
    - `n`, the Units the model used, and `rows_left_out`, the Units of the table (or Segment)
      it couldn't use, missing the Target (such as those that never reached the end) or
      another value it needs;
    - `adjustment` and `minimal_adjustment`, the columns held fixed, and the minimal set's
      `minimal_estimate` and `minimal_interval`, on the same Units;
    - `sensitivity_measure` (E_VALUE or ROBUSTNESS_VALUE), `sensitivity` for the estimate, and
      `interval_sensitivity` for its interval: the E-value of the ratio's interval end nearer
      1, or the robustness value for the plain interval to reach zero;
    - `claim`, the one sentence inside "If the drawn graph is right and complete, …", and
      `sentences`, the ones a Report shows after it; both empty where not estimated;
    - `reaches_target`: False where the graph draws no path from the exposure's Node to the
      Target, so the estimate is a check of the graph (it should stay near 0), not an effect;
    - `is_from_events`: whether the exposure is made from its Node's events, so that `contrast`
      names it in plain words;
    - `why_not_estimated`: "" or the plain sentences saying why;
    - `is_ruled_out_by_graph`: whether it stands for every Segment of a column the graph
      rules out for this exposure;
    - `comparison`: for a category exposure, each level against the best level
      (`best_level.comparison_with_best`, on the Target with what the adjustment set explains
      taken out), else None. Its `estimate` and `interval` are then those of the level
      furthest from the one it is compared with, `contrast` names the two, `model` is MCB and
      `p_value` is the comparison's one overall test of whether the levels differ at all.
    """

    graph: str
    node: str
    exposure: str
    target: str
    segment: str
    model: str = ""
    contrast: str = ""
    contrast_values: tuple[float, float] = (math.nan, math.nan)
    estimate: float = math.nan
    interval: tuple[float, float] = (math.nan, math.nan)
    units: str = ""
    risk_ratio: float = math.nan
    risk_ratio_interval: tuple[float, float] = (math.nan, math.nan)
    p_value: float = math.nan
    adjusted_p_value: float = math.nan
    standard_error_kind: str = ""
    days: int | None = None
    n: int = 0
    rows_left_out: int = 0
    adjustment: list[str] = field(default_factory=list)
    minimal_adjustment: list[str] = field(default_factory=list)
    minimal_estimate: float = math.nan
    minimal_interval: tuple[float, float] = (math.nan, math.nan)
    sensitivity_measure: str = ""
    sensitivity: float = math.nan
    interval_sensitivity: float = math.nan
    claim: str = ""
    sentences: list[str] = field(default_factory=list)
    reaches_target: bool = True
    is_from_events: bool = False
    why_not_estimated: str = ""
    is_ruled_out_by_graph: bool = False
    comparison: BestLevelComparison | None = None


@dataclass(frozen=True, kw_only=True)
class _Model:
    """One model's columns, on its complete rows only: the Target, the Predictors (the
    exposure first, then each column held fixed, a category as integer codes into its
    `levels`), each row's day for clustered standard errors or None, and the contrast (NaN
    to NaN for a category exposure, whose levels are compared instead).
    `complete` marks, over the table's rows, the ones the model holds; `level` is the
    confidence level its intervals are at."""

    target: np.ndarray
    predictors: dict[str, np.ndarray]
    levels: dict[str, list[str]]
    days: np.ndarray | None
    exposure: str
    contrast: tuple[float, float]
    is_yes_no_exposure: bool
    complete: np.ndarray
    level: float


@dataclass(frozen=True, kw_only=True)
class _Estimate:
    """What one fit gives an effect: the estimate and its interval in the Target's units (or
    percentage points), the ratio of shares and its interval for a Logit (else NaN), the
    p-value, the rows used, the days and the standard errors' kind, and the sensitivity of
    the estimate and of its interval."""

    estimate: float
    interval: tuple[float, float]
    risk_ratio: float
    risk_ratio_interval: tuple[float, float]
    p_value: float
    rows_used: int
    days: int | None
    standard_error_kind: str
    sensitivity: float
    interval_sensitivity: float


@dataclass(frozen=True, kw_only=True)
class _Wording:
    """What sets one exposure's claim apart: whether its own Node has no Unit key (so the
    claim speaks of the days Units pass on), whether its contrast is an earlier estimate's,
    whether the graph draws a path from its Node to the Target (where it doesn't, the
    estimate is a check of the graph), `drawn`, the graph itself, which says how its columns
    are named, `event_column`, what the exposure holds where it is made from a Node's events,
    and `has_unmatched_units`, whether some Units may be missing from the end only because
    their keys are written another way there."""

    drawn: CausalGraph
    event_column: EventColumn | None
    is_keyless_exposure: bool
    is_earlier_contrast: bool
    reaches_target: bool
    has_unmatched_units: bool


# --- Every effect of a run --------------------------------------------------------------------

def node_effects_of(table: pd.DataFrame, graphs: list[CausalGraph], *, targets: list[str],
                    day_columns: dict[str, str], dropped_out_share: float,
                    segments: dict[str, np.ndarray], level: float,
                    column_of_segment: dict[str, str] | None = None,
                    earlier_contrasts: dict[tuple[str, str, str, str], tuple[float, float]]
                    | None = None, units_of: dict[str, str] | None = None,
                    better_of: dict[str, str] | None = None,
                    has_unmatched_units: bool = False) -> list[NodeEffect]:
    """Every exposure's effect on each of `targets` under each of `graphs`, for every Unit and
    then each named Segment, in that order: Target, graph, Node, exposure, Segment.

    - `table` has one row per Unit (as `units.unit_table_of` makes it), with a column named
      as each graph names it for every column a model needs. A yes/no column is true/false
      or 0/1; any other column that isn't a number is read as a category.
    - `day_columns` maps the name of each Node with no Unit key to the column of the day each
      Unit took that Node's values on (as `UnitTable.day_columns` names them); {} for none.
    - `dropped_out_share` is the share of the run's Units that never reached the end
      (`UnitTable.dropped_out_share`), which every estimate on another Target leaves out.
    - `segments` maps each named Segment to its rows, a yes/no mask over the table's rows; {}
      for none.
    - `column_of_segment`, where given, maps each Segment made of one column's level to that
      column, so that each graph is asked whether an exposure may be estimated within it. A
      column a graph rules out for an exposure has one entry after the exposure's others, its
      `segment` the column's name, saying why.
    - `level` is the run's confidence level (`intervals.confidence_of`), which every interval
      and every sentence about one is at.
    - `earlier_contrasts`, where given, maps (graph version, Node, exposure, Target) to the
      low and high ends of an earlier estimate's contrast (its `contrast_values`), which the
      estimate for every Unit and each Segment then moves the exposure between, so that an
      estimate made again on other rows, such as the Confirmation part's, measures the same
      step of the exposure. An effect it has no entry for finds its own contrast.
    - `units_of`, where given, maps a numeric Target to the units the Run file names for it,
      such as "days" (`run_file.target_units_of`), which its estimates are written in; a
      yes/no Target's are in percentage points whatever it says.
    - `better_of`, where given, maps a Target to the direction that is better for it,
      "higher" or "lower" (the Objective's `better`). A category exposure's levels are each
      compared with the best level in that direction, or, for a Target it leaves out, with the
      level with the most rows, and none is called best.
    - `has_unmatched_units` is whether some Units may be missing from the end only because
      their keys are written another way there (`UnitTable.has_unmatched_units`), which the
      sentence on `dropped_out_share` then says.

    For example, `node_effects_of(unit_table.table, [graph], targets=["delivery days"],
    day_columns={"staffing": "staffing: day read for pick"}, dropped_out_share=0.04,
    segments={"north": (unit_table.table["site"] == "north").to_numpy()}, level=0.95)`.

    An effect that can't be estimated (a Node that can't be measured blocks it, too few
    rows) is kept, its estimate NaN and its `why_not_estimated` saying why.
    Each Target's estimated effects are one family, adjusted by Benjamini-Hochberg."""
    _check_segments(table, segments)
    if column_of_segment is None:
        column_of_segment = {}
    if earlier_contrasts is None:
        earlier_contrasts = {}
    if units_of is None:
        units_of = {}
    if better_of is None:
        better_of = {}
    effects = []
    for target in targets:
        is_yes_no_target = is_yes_no(_target_values_of(table, target))
        family = []
        for graph in graphs:
            check_causal_graph(graph)
            for node in graph.nodes:
                for exposure in node.exposures:
                    family += _exposure_effects_of(
                        table, graph, node, exposure, target=target,
                        is_yes_no_target=is_yes_no_target, units=units_of.get(target, ""),
                        better=better_of.get(target), day_columns=day_columns,
                        dropped_out_share=dropped_out_share,
                        has_unmatched_units=has_unmatched_units, segments=segments,
                        column_of_segment=column_of_segment,
                        earlier_contrast=earlier_contrasts.get(
                            (graph.version, node.name, exposure, target)), level=level)
        effects += _with_adjusted_p_values(family)
    return effects


def _check_segments(table: pd.DataFrame, segments: dict[str, np.ndarray]) -> None:
    """Refuse a Segment whose mask doesn't have one value per row of the table."""
    for name, rows in segments.items():
        if len(rows) != len(table):
            refuse(f'The Segment "{name}" marks {number_text(len(rows))} rows, but the Unit '
                   f"table has {number_text(len(table))}, so its rows don't line up. Give one "
                   "yes/no value per Unit.")


def _exposure_effects_of(table: pd.DataFrame, graph: CausalGraph, node: Node, exposure: str, *,
                         target: str, is_yes_no_target: bool, units: str,
                         better: str | None, day_columns: dict[str, str],
                         dropped_out_share: float, has_unmatched_units: bool,
                         segments: dict[str, np.ndarray],
                         column_of_segment: dict[str, str],
                         earlier_contrast: tuple[float, float] | None,
                         level: float) -> list[NodeEffect]:
    """One exposure's effects on `target` under `graph`: for every Unit, then each Segment
    over the every-Unit contrast, which is `earlier_contrast` where given, each in the
    Target's `units` where the Run file names them ("" where not), at confidence `level`. A
    category exposure's levels are compared with the best in the direction `better`, or with
    the level with the most rows where it is None. A column of `column_of_segment` the graph
    rules out has one entry, last, in place of its Segments."""
    names = [EVERY_UNIT, *segments]
    try:
        adjustment = adjustment_set(graph, node.name, exposure)
    except Refused as refusal:
        return [_not_estimated(graph, node, exposure, target, name, str(refusal))
                for name in names]
    if adjustment.why_not_estimable is not None:
        return [_not_estimated(graph, node, exposure, target, name,
                               adjustment.why_not_estimable) for name in names]
    segment_columns = list(dict.fromkeys(column_of_segment.values()))
    ruled_out = columns_ruled_out(graph, adjustment, segment_columns)
    day_column = _day_column_of(graph, adjustment, day_columns)
    claim_wording = _Wording(drawn=graph, event_column=event_column_named(graph, exposure),
                             is_keyless_exposure=_is_keyless(node),
                             is_earlier_contrast=earlier_contrast is not None,
                             reaches_target=adjustment.reaches_target,
                             has_unmatched_units=has_unmatched_units)
    effects = []
    contrast = earlier_contrast
    for name in names:
        column = column_of_segment.get(name)
        if column in ruled_out:
            continue
        rows = table
        if name != EVERY_UNIT:
            rows = table[np.asarray(segments[name], dtype=bool)]
        try:
            effect = _node_effect_of(rows, _held_within(adjustment, rows, name),
                                     graph=graph.version, target=target,
                                     is_yes_no_target=is_yes_no_target, units=units,
                                     better=better, day_column=day_column,
                                     dropped_out_share=dropped_out_share, segment=name,
                                     contrast=contrast,
                                     claim_wording=claim_wording, level=level)
        except Refused as refusal:
            effect = _not_estimated(graph, node, exposure, target, name, str(refusal))
        if name == EVERY_UNIT and effect.why_not_estimated == "":
            contrast = effect.contrast_values
        if column is not None and effect.why_not_estimated == "":
            effect = _with_order_note(effect, order_not_drawn_note(graph, adjustment, column))
        effects.append(effect)
    for column, why in ruled_out.items():
        reason = _not_estimated(graph, node, exposure, target, column, why)
        effects.append(replace(reason, is_ruled_out_by_graph=True))
    return effects


def _with_order_note(effect: NodeEffect, note: str) -> NodeEffect:
    """`effect` with `note` last among its sentences, or as it is where `note` is ""."""
    if not note:
        return effect
    return replace(effect, sentences=[*effect.sentences, note])


def _held_within(adjustment: AdjustmentSet, rows: pd.DataFrame,
                 segment: str) -> AdjustmentSet:
    """`adjustment` within a Segment's `rows`: a column held fixed that takes one value on
    every row there (such as the Segment's own column) holds nothing fixed, so it is left out,
    and the effect's `adjustment` says what was held. A column missing on some rows stays,
    for the model to leave those rows out."""
    if segment == EVERY_UNIT:
        return adjustment
    single_valued = {column for column in adjustment.columns
                     if column in rows.columns and _is_single_valued(rows[column])}
    return replace(adjustment,
                   columns=[column for column in adjustment.columns
                            if column not in single_valued],
                   minimal_columns=[column for column in adjustment.minimal_columns
                                    if column not in single_valued])


def _is_single_valued(values: pd.Series) -> bool:
    """Whether `values` holds one value on every row, none missing."""
    return bool(values.notna().all() and values.nunique() == 1)


def _day_column_of(graph: CausalGraph, adjustment: AdjustmentSet,
                   day_columns: dict[str, str]) -> str | None:
    """The day column to cluster standard errors on: that of the exposure's Node where it has
    no Unit key, else of the first Node held fixed that has none; None where every Node the
    model holds carries the Unit key. Refuses a keyless Node with no day column named."""
    for name in [adjustment.exposure_node, *adjustment.nodes]:
        if _is_keyless(node_named(graph, name)):
            if name not in day_columns:
                refuse(f'"{name}" has no Unit key, so every Unit passing on one day shares its '
                       "values, and a model holding it needs standard errors clustered by "
                       f'day. Give day_columns a key "{name}" naming the column of the day '
                       f'each Unit took "{name}"\'s values on.')
            return day_columns[name]
    return None


def _is_keyless(node: Node) -> bool:
    """Whether `node` is measured and none of its datasets has a Unit key."""
    return bool(node.datasets) and all(dataset.unit_key is None for dataset in node.datasets)


def _not_estimated(graph: CausalGraph, node: Node, exposure: str, target: str, segment: str,
                   why: str) -> NodeEffect:
    """An effect that couldn't be estimated, and why."""
    return NodeEffect(graph=graph.version, node=node.name, exposure=exposure, target=target,
                      segment=segment, why_not_estimated=why)


def _with_adjusted_p_values(family: list[NodeEffect]) -> list[NodeEffect]:
    """`family`, in its order, each estimated effect with its adjusted p-value by
    Benjamini-Hochberg across the family, and both p-values said first among its sentences;
    an effect not estimated keeps NaN, and counts in no family."""
    estimated = [effect for effect in family if not math.isnan(effect.p_value)]
    adjusted = iter(benjamini_hochberg_adjusted([effect.p_value for effect in estimated]))
    return [effect if math.isnan(effect.p_value)
            else _effect_adjusted(effect, next(adjusted), len(estimated))
            for effect in family]


def _effect_adjusted(effect: NodeEffect, adjusted_p_value: float,
                     family_size: int) -> NodeEffect:
    """`effect` with its adjusted p-value, and both p-values said first among its
    sentences."""
    adjusted = replace(effect, adjusted_p_value=adjusted_p_value)
    return replace(adjusted, sentences=[_p_value_sentence(adjusted, family_size),
                                        *effect.sentences])


def _p_value_sentence(effect: NodeEffect, family_size: int) -> str:
    """The effect's p-value, and its value once adjusted across its Target's family."""
    if family_size == 1:
        return (f"{p_value_text(effect.p_value)}. It is the run's only estimate on "
                f"{effect.target}, so adjusting for many estimates leaves it as it is.")
    return (f"{p_value_text(effect.p_value)}, or "
            f"{p_value_text(effect.adjusted_p_value, label=False)} "
            f"once adjusted across the run's {number_text(family_size)} estimates on "
            f"{effect.target} (Benjamini-Hochberg).")


# --- One effect -------------------------------------------------------------------------------

def _node_effect_of(table: pd.DataFrame, adjustment: AdjustmentSet, *, graph: str,
                    target: str, is_yes_no_target: bool, units: str, better: str | None,
                    day_column: str | None, dropped_out_share: float, segment: str,
                    contrast: tuple[float, float] | None,
                    claim_wording: _Wording, level: float) -> NodeEffect:
    """One exposure's effect on `target`, on the rows of `table`, holding fixed its
    `adjustment` set and, as a cross-check on the same rows, its minimal set. `contrast` is
    the every-Unit or earlier contrast, or None to find it here; `claim_wording` sets the
    claim's words; `units` are the Target's, as the Run file names them, or "" for none;
    every interval is at confidence `level`. A category exposure's levels are each compared
    with the best in the direction `better` instead (`_level_comparison_of`)."""
    exposure = adjustment.exposure_column
    model = _model_of(table, target, exposure, adjustment.columns, day_column, contrast,
                      level, claim_wording.drawn)
    if exposure in model.levels:
        return _level_comparison_of(model, adjustment, table=table, graph=graph,
                                    target=target, is_yes_no_target=is_yes_no_target,
                                    units=units, better=better,
                                    dropped_out_share=dropped_out_share, segment=segment,
                                    claim_wording=claim_wording)
    found = _estimate_of(model, is_yes_no_target)
    minimal = found
    if adjustment.minimal_columns != adjustment.columns:
        minimal_model = _model_of(table[model.complete], target, exposure,
                                  adjustment.minimal_columns, day_column, model.contrast,
                                  level, claim_wording.drawn)
        minimal = _estimate_of(minimal_model, is_yes_no_target)
    model_name, sensitivity_measure = OLS, ROBUSTNESS_VALUE
    if is_yes_no_target:
        model_name, units, sensitivity_measure = LOGIT, YES_NO_UNITS, E_VALUE
    effect = NodeEffect(
        graph=graph, node=adjustment.exposure_node, exposure=exposure, target=target,
        segment=segment, model=model_name,
        contrast=_contrast_text(model, claim_wording),
        contrast_values=model.contrast, estimate=found.estimate, interval=found.interval,
        units=units, risk_ratio=found.risk_ratio, risk_ratio_interval=found.risk_ratio_interval,
        p_value=found.p_value, standard_error_kind=found.standard_error_kind, days=found.days,
        n=found.rows_used, rows_left_out=len(table) - found.rows_used,
        adjustment=list(adjustment.columns),
        minimal_adjustment=list(adjustment.minimal_columns),
        minimal_estimate=minimal.estimate, minimal_interval=minimal.interval,
        sensitivity_measure=sensitivity_measure, sensitivity=found.sensitivity,
        interval_sensitivity=found.interval_sensitivity,
        reaches_target=claim_wording.reaches_target,
        is_from_events=claim_wording.event_column is not None)
    return replace(effect, claim=_claim_of(effect, model, claim_wording),
                   sentences=(_sensitivity_sentences(effect, level, graph=claim_wording.drawn)
                              + _warning_sentences(effect, level, graph=claim_wording.drawn)
                              + _nearly_alike_sentences(effect, model,
                                                        claim_wording.event_column)
                              + _no_event_value_sentences(table, effect, claim_wording.drawn)
                              + _dropped_out_sentences(target, dropped_out_share,
                                                       claim_wording.has_unmatched_units)
                              + adjustment.notes))


def _model_of(table: pd.DataFrame, target: str, exposure: str, held_fixed: list[str],
              day_column: str | None, contrast: tuple[float, float] | None,
              level: float, graph: CausalGraph) -> _Model:
    """The model's columns on its complete rows, and the exposure's contrast: `contrast`, or,
    where None, the one found among those rows; its intervals at confidence `level`.
    `graph` says which columns are made from a Node's events."""
    target_values = _target_values_of(table, target)
    exposure_values, exposure_levels = _column_of(table, exposure)
    predictors = {exposure: exposure_values}
    levels = {}
    if exposure_levels is not None:
        levels[exposure] = exposure_levels
    for column in held_fixed:
        values, column_levels = _column_of(table, column)
        predictors[column] = values
        if column_levels is not None:
            levels[column] = column_levels
    complete = ~np.isnan(target_values)
    for values in predictors.values():
        complete &= _is_present(values)
    days = None
    if day_column is not None:
        days = pd.factorize(_column_named(table, day_column))[0]
        complete &= days >= 0
        days = days[complete]
    exposure_values = predictors[exposure][complete]
    for column, values in predictors.items():
        _refuse_events_all_alike(graph, column, values[complete])
    event_column = event_column_named(graph, exposure)
    is_event_amount = event_column is not None and event_column.holds in (COUNT, DURATION)
    is_yes_no_exposure = (exposure not in levels and not is_event_amount
                          and is_yes_no(exposure_values))
    if exposure in levels:
        contrast = (math.nan, math.nan)
    elif contrast is None and is_event_amount:
        contrast = _one_step_contrast_of(exposure_values, event_column)
    elif contrast is None:
        contrast = _contrast_of(exposure, exposure_values, is_yes_no_exposure)
    return _Model(target=target_values[complete],
                  predictors={name: values[complete] for name, values in predictors.items()},
                  levels=levels, days=days, exposure=exposure, contrast=contrast,
                  is_yes_no_exposure=is_yes_no_exposure, complete=complete, level=level)


def _column_named(table: pd.DataFrame, column: str) -> pd.Series:
    """The Unit table's column `column`; refuses where the table has none."""
    if column not in table.columns:
        refuse(f'The Unit table has no column "{column}", which the model needs. Name each '
               "column of the table as the Causal graph names it.")
    return table[column]


def _target_values_of(table: pd.DataFrame, target: str) -> np.ndarray:
    """A numeric or yes/no Target as numbers, missing as NaN; refuses a category, which as a
    Target has no single change to estimate."""
    values, levels = _column_of(table, target)
    if levels is not None:
        refuse(f'"{target}", the Target, is a category (its values are neither numbers nor '
               "true/false), so it has no single change to estimate. Add to the Unit table a "
               "yes/no column (true/false or 0/1) for the level that matters, and name it as "
               "the Target instead.")
    return values


def _column_of(table: pd.DataFrame, column: str) -> tuple[np.ndarray, list[str] | None]:
    """A column as a fit reads it: a number or yes/no as float64 with NaN for missing, and no
    levels; any other as integer codes into its levels, -1 for missing, and the levels."""
    series = _column_named(table, column)
    if pd.api.types.is_datetime64_any_dtype(series):
        refuse(f'"{column}" holds dates, which a model can\'t use as they are. Offer a number '
               "made from them instead, such as days since the first date.")
    if pd.api.types.is_bool_dtype(series) or pd.api.types.is_numeric_dtype(series):
        return series.to_numpy(dtype="float64", na_value=np.nan), None
    categories = pd.Categorical(series)
    return (categories.codes.astype(np.int64),
            [str(level) for level in categories.categories])


def _is_present(values: np.ndarray) -> np.ndarray:
    """Which of `values` are present: not NaN in numbers, not -1 in a category's codes."""
    if values.dtype.kind == "f":
        return ~np.isnan(values)
    return values >= 0


def _contrast_of(exposure: str, values: np.ndarray,
                 is_yes_no_exposure: bool) -> tuple[float, float]:
    """The exposure's contrast: no to yes, or its 25th to its 75th percentile; refused where
    those percentiles are equal, since then the contrast spans nothing."""
    if is_yes_no_exposure:
        return (0.0, 1.0)
    low, high = exact_quantiles(values, CONTRAST_PERCENTILES)
    if not high > low:
        refuse(f"{exposure}'s 25th and 75th percentiles are both {number_text(low)}, so the "
               "middle half of its values doesn't move, and no change across it can be "
               f"estimated. Offer a yes/no column instead, such as whether {exposure} is "
               f"above {number_text(low)}.")
    return (low, high)


def _refuse_events_all_alike(graph: CausalGraph, column: str, values: np.ndarray) -> None:
    """Refuse a `column` made from a Node's events whose `values` are the same for every Unit,
    whether it is the exposure or held fixed, in the words a claim gives it."""
    event_column = event_column_named(graph, column)
    if event_column is None or (values.size > 0 and values.min() < values.max()):
        return
    refuse(f"Every Unit here has the same value for {column_text(graph, column)}, or no Unit "
           "has one, so there is nothing to compare. In the next version of the graph, name "
           f"another of {event_column.node}'s columns in its place.")


def _one_step_contrast_of(values: np.ndarray,
                          event_column: EventColumn) -> tuple[float, float]:
    """The contrast of a count or a duration: one more visit or hour, from the median, or
    from one below the most where a step from the median would pass the most, and never from
    below 0."""
    low = max(0.0, min(float(np.median(values)), float(values.max()) - 1.0))
    if event_column.holds == COUNT:
        low = math.floor(low)
    return (float(low), low + 1.0)


def _event_step_of(model: _Model, event_column: EventColumn) -> str:
    """How an exposure made from a Node's events moves: "each further visit to Inspection",
    with where it moves from and to for a yes/no Target, whose share of yes changes by a
    different amount from another start."""
    step = event_step_text(event_column)
    if event_column.holds == HAPPENED or not is_yes_no(model.target):
        return step
    low, high = model.contrast
    return f"{step} (from {number_text(low)} to {number_text(high)})"


def _contrast_text(model: _Model, claim_wording: _Wording) -> str:
    """The contrast in words, for the effects table."""
    if claim_wording.event_column is not None:
        return _event_step_of(model, claim_wording.event_column)
    is_earlier_contrast = claim_wording.is_earlier_contrast
    if model.is_yes_no_exposure:
        return "yes rather than no"
    low, high = model.contrast
    return (f"from {number_text(low)} to {number_text(high)}, "
            f"{_percentiles_text(PERCENTILES_TEXT, is_earlier_contrast)}")


def _percentiles_text(percentiles: str, is_earlier_contrast: bool) -> str:
    """`percentiles`, such as "its 25th to 75th percentile", saying where they were read when
    the contrast is an earlier estimate's."""
    if is_earlier_contrast:
        return f"{percentiles} {EARLIER_CONTRAST_TEXT}"
    return percentiles


# --- A category exposure: each level against the best ---------------------------------------

def _refuse_one_level(model: _Model, target: str) -> None:
    """Refuse when the exposure takes one level, or `target` one value, on every Unit, so no
    level can be compared with another."""
    levels = model.levels[model.exposure]
    if np.count_nonzero(np.bincount(model.predictors[model.exposure],
                                    minlength=len(levels))) < 2:
        refuse(f"{model.exposure} takes one value on every row here, so it has no levels to "
               "compare.")
    if np.ptp(model.target) == 0:
        refuse(f"{target} takes one value on every Unit here, so no level of "
               f"{model.exposure} can differ from another on it.")


def _level_comparison_of(model: _Model, adjustment: AdjustmentSet, *, table: pd.DataFrame,
                         graph: str, target: str, is_yes_no_target: bool, units: str,
                         better: str | None, dropped_out_share: float, segment: str,
                         claim_wording: _Wording) -> NodeEffect:
    """A category exposure's effect on `target`, from the Units of `table`: each level
    against the best level in the direction `better` (or, with None, the level with the most
    rows), by Hsu's MCB on the Target with what the adjustment set explains taken out, each
    level's own part left in. A yes/no Target is read as a share, adjusted by least squares,
    and its differences given in percentage points; its spread can't be read from its rows."""
    codes = model.predictors[model.exposure]
    levels = model.levels[model.exposure]
    _refuse_one_level(model, target)
    # The levels go as their integer codes beside their names, never as a row-long text array.
    comparison = comparison_with_best(_adjusted_target_of(model),
                                      pd.Categorical.from_codes(codes, categories=levels),
                                      better=better, level=model.level)
    scale = 1.0
    if is_yes_no_target:
        comparison = _rate_comparison_of(comparison)
        units = YES_NO_UNITS
        scale = 100.0
    levels_table = comparison.table
    # Each level against the reference, its difference and interval in the Target's units.
    compared = levels_table[levels_table["level"] != comparison.reference].copy()
    compared[["difference", "low", "high"]] *= scale
    named = compared[compared["level"] != OTHER_LEVEL]
    if len(named) == 0:
        named = compared
    furthest = named["difference"].abs().idxmax()
    effect = NodeEffect(
        graph=graph, node=adjustment.exposure_node, exposure=model.exposure, target=target,
        segment=segment, model=MCB,
        contrast=(f"{model.exposure} {compared.at[furthest, 'level']} rather than "
                  f"{model.exposure} {comparison.reference}"),
        estimate=float(compared.at[furthest, "difference"]),
        interval=(float(compared.at[furthest, "low"]), float(compared.at[furthest, "high"])),
        units=units, p_value=comparison.overall_p, standard_error_kind="classical",
        n=len(model.target), rows_left_out=len(table) - len(model.target),
        adjustment=list(adjustment.columns),
        minimal_adjustment=list(adjustment.minimal_columns),
        reaches_target=claim_wording.reaches_target, comparison=comparison)
    target_words = target
    if is_yes_no_target:
        target_words = f"the share of Units where {target} is yes"
    # The claim names the level the estimate is, then the other levels in the table's order.
    ordered = compared.loc[[furthest, *(i for i in compared.index if i != furthest)]]
    clauses = [_level_clause_of(row, comparison, exposure=model.exposure, target=target_words,
                                units=units, confidence=model.level)
               for row in ordered.to_dict("records")]
    claim, level_sentences = _level_claims_of(effect, clauses, target_words, claim_wording)
    return replace(effect, claim=claim,
                   sentences=(level_sentences
                              + _comparison_sentences(effect, comparison, target_words)
                              + _no_event_value_sentences(table, effect, claim_wording.drawn)
                              + _dropped_out_sentences(target, dropped_out_share,
                                                       claim_wording.has_unmatched_units)
                              + adjustment.notes))


def _adjusted_target_of(model: _Model) -> np.ndarray:
    """The Target less what the columns held fixed explain, in a least-squares fit beside the
    exposure's levels, with that part's mean added back, so each level's mean is its Target
    with every column held fixed at its mean. The Target itself where nothing is held."""
    if len(model.predictors) == 1:
        return model.target
    fit = ols_fit(model.target, model.predictors, standard_errors="classical",
                  level=model.level, levels=model.levels)
    held_from = len(model.levels[model.exposure])
    held = np.concatenate([
        chunk[:, held_from:] @ fit.coefficients[held_from:]
        for chunk in design_chunks(model.target, model.predictors, levels=model.levels)])
    return model.target - held + held.mean()


def _rate_comparison_of(comparison: BestLevelComparison) -> BestLevelComparison:
    """`comparison` of an adjusted yes/no Target, which reached it as numbers, with no
    spread: a share's spread over its rows is fixed by the share, so it says why instead."""
    table = comparison.table.assign(spread=math.nan, spread_low=math.nan,
                                    spread_high=math.nan, adjusted_spread=math.nan,
                                    tied_for_consistent=False, reading="")
    return replace(comparison, table=table, most_consistent=None, mismatch=False,
                   spread_note=SPREAD_NOTE_FOR_A_RATE)


def _level_clause_of(row: dict[str, object], comparison: BestLevelComparison, *,
                     exposure: str, target: str, units: str, confidence: float) -> str:
    """The clause for one level of the comparison's `table` against its reference, its
    difference and interval, already in the Target's `units`, at the confidence level
    `confidence`: written without their sign as higher or lower, or, where the interval holds
    0, with it as neither, clearly."""
    difference = float(row["difference"])
    interval = (float(row["low"]), float(row["high"]))
    direction = "higher"
    if holds_zero(interval):
        direction = ""
    elif difference < 0:
        direction = "lower"
        difference, interval = -difference, (-interval[1], -interval[0])
    decimals = _decimals_for(interval)
    amount = number_text(difference, decimals=decimals)
    if units:
        amount = f"{amount} {units}"
    return level_against_best_text(
        str(row["level"]), str(comparison.reference), exposure=exposure, target=target,
        difference=amount, interval=(number_text(interval[0], decimals=decimals),
                                     number_text(interval[1], decimals=decimals)),
        direction=direction, level=confidence, is_best=comparison.best is not None,
        tied_for_best=(comparison.best is not None
                       and int(comparison.table["tied_for_best"].sum()) > 1))


def _level_claims_of(effect: NodeEffect, clauses: list[str], target: str,
                     claim_wording: _Wording) -> tuple[str, list[str]]:
    """The claim, inside "If the drawn graph is right and complete, …", saying what is held
    fixed and the first level (the estimate's) against the reference, and one such sentence
    for each other level. Where the graph draws no path from the Node to the Target, the
    claim says the Target would stay as it is, and the levels follow as a check of the graph."""
    held_fixed = _held_fixed_text(effect.adjustment, claim_wording.drawn)
    segment = ""
    if effect.segment != EVERY_UNIT:
        segment = f"among Units in the Segment {effect.segment}, "
    if not claim_wording.reaches_target:
        claim = (f"{segment}{effect.exposure} leaves {target} as it is, since {effect.graph} "
                 f'draws no path from "{effect.node}" to the Target')
        return graph_conditional_sentence(claim), [
            f"As a check of that graph, with {held_fixed} held fixed, where each difference "
            f"should stay near 0: {'; '.join(clauses)}."]
    claim = f"{segment}with {held_fixed} held fixed, {clauses[0]}"
    return (graph_conditional_sentence(claim),
            [graph_conditional_sentence(clause) for clause in clauses[1:]])


def _comparison_sentences(effect: NodeEffect, comparison: BestLevelComparison,
                          target: str) -> list[str]:
    """What the comparison's numbers are: its p-value one overall test, its intervals wide
    enough to hold together; the levels tied for best; and its warnings."""
    against = ("Hsu's comparison with the best (MCB)" if comparison.best is not None
               else f"Dunnett's comparison with {effect.exposure} {comparison.reference}")
    sentences = [f"The p-value is of one overall test, a one-way ANOVA on {target} with what "
                 f"is held fixed taken out, of whether it differs across the levels of "
                 f"{effect.exposure} at all, not of any one level's difference; each interval "
                 f"is {against}, made wider so that all the intervals hold together, not just "
                 "each one alone."]
    tied = [str(level) for level in comparison.table.loc[comparison.table["tied_for_best"],
                                                         "level"]
            if level != comparison.best]
    if tied:
        named = [f"{effect.exposure} {level}" for level in [comparison.best, *tied]]
        sentences.append(f"{joined_as_list(named)} are tied for best: the interval of each "
                         f"one's difference from {effect.exposure} {comparison.best} "
                         "reaches 0, so the data can't separate them.")
    return sentences + comparison.warnings


# --- The fits ---------------------------------------------------------------------------------

def _estimate_of(model: _Model, is_yes_no_target: bool) -> _Estimate:
    """The effect from an OLS of a numeric Target or a Logit of a yes/no one, with standard
    errors clustered by day where the model has days, else robust to an uneven spread."""
    if model.days is not None:
        kind = "clustered"
    elif is_yes_no_target:
        kind = "HC0"
    else:
        kind = "HC3"
    if is_yes_no_target:
        return _logit_estimate_of(model, kind)
    return _ols_estimate_of(model, kind)


def _ols_estimate_of(model: _Model, kind: str) -> _Estimate:
    """The OLS slope across the contrast: in a model with no product of terms, the
    standardized change is the slope times the contrast's span. The robustness value reads
    the plain fit's t-statistic, as Cinelli and Hazlett define it."""
    fit = ols_fit(model.target, model.predictors, standard_errors=kind, level=model.level,
                  levels=model.levels, clusters=model.days)
    plain = ols_fit(model.target, model.predictors, standard_errors="classical",
                    level=model.level, levels=model.levels)
    term = fit.terms.index(model.exposure)
    slope = float(fit.coefficients[term])
    slope_interval = (float(fit.interval_low[term]), float(fit.interval_high[term]))
    if model.is_yes_no_exposure:
        estimate, interval = slope, slope_interval
    else:
        effect = percentile_contrast(model.contrast, slope, slope_interval, fit.rows_used)
        estimate, interval = effect.estimate, effect.interval
    t_statistic = float(plain.statistics[term])
    return _Estimate(estimate=estimate, interval=interval, risk_ratio=math.nan,
                     risk_ratio_interval=(math.nan, math.nan),
                     p_value=float(fit.p_values[term]), rows_used=fit.rows_used,
                     days=fit.clusters, standard_error_kind=kind,
                     sensitivity=robustness_value_of(t_statistic, plain.residual_df),
                     interval_sensitivity=interval_robustness_value_of(
                         t_statistic, plain.residual_df, model.level))


def _logit_estimate_of(model: _Model, kind: str) -> _Estimate:
    """The Logit's standardized change in the share of yes across the contrast, in percentage
    points, with its delta-method interval and p-value (the t distribution on the days less
    one where clustered, else the normal), and the ratio of the two shares with its interval
    and E-value."""
    fit = glm_fit(LOGIT, model.target, model.predictors, standard_errors=kind,
                  level=model.level, levels=model.levels, clusters=model.days)
    covariance = fit.covariance
    (low_share, high_share), (low_gradient, high_gradient) = _standardized_shares_of(fit, model)
    if not (0.0 < low_share and 0.0 < high_share):
        refuse("The model gives a share of yes of 0 at one end of the contrast, so the "
               "change can't be set as a ratio. Check that the Target has both yes and no "
               "among these Units.")
    distribution = stats.norm
    if fit.t_df is not None:
        distribution = stats.t(fit.t_df)
    reach = distribution.ppf(interval_ends_of(model.level)[1])
    difference = high_share - low_share
    gradient = high_gradient - low_gradient
    standard_error = math.sqrt(gradient @ covariance @ gradient)
    log_ratio = math.log(high_share / low_share)
    ratio_gradient = high_gradient / high_share - low_gradient / low_share
    ratio_reach = reach * math.sqrt(ratio_gradient @ covariance @ ratio_gradient)
    ratio_interval = (math.exp(log_ratio - ratio_reach), math.exp(log_ratio + ratio_reach))
    return _Estimate(
        estimate=100.0 * difference,
        interval=(100.0 * (difference - reach * standard_error),
                  100.0 * (difference + reach * standard_error)),
        risk_ratio=math.exp(log_ratio), risk_ratio_interval=ratio_interval,
        p_value=float(2.0 * distribution.sf(abs(difference / standard_error))),
        rows_used=fit.rows_used, days=fit.clusters, standard_error_kind=kind,
        sensitivity=e_value_of(math.exp(log_ratio)),
        interval_sensitivity=interval_e_value_of(ratio_interval))


def _standardized_shares_of(fit: StreamedFit, model: _Model
                            ) -> tuple[tuple[float, float], tuple[np.ndarray, np.ndarray]]:
    """The share of yes the Logit predicts over every row with the exposure set to the
    contrast's low end, then its high end, and each share's gradient in the coefficients
    (the mean of p(1 - p) times the row's terms), in one pass over the rows."""
    term = fit.terms.index(model.exposure)
    share_sums = np.zeros(2)
    gradient_sums = np.zeros((2, len(fit.terms)))
    rows = 0
    for chunk in design_chunks(model.target, model.predictors, levels=model.levels):
        for end, value in enumerate(model.contrast):
            design = chunk.copy()
            design[:, term] = value
            chances = special.expit(design @ fit.coefficients)
            share_sums[end] += chances.sum()
            gradient_sums[end] += (chances * (1.0 - chances)) @ design
        rows += len(chunk)
    shares = share_sums / rows
    gradients = gradient_sums / rows
    return (float(shares[0]), float(shares[1])), (gradients[0], gradients[1])


# --- The sensitivity measures -----------------------------------------------------------------

def e_value_of(risk_ratio: float) -> float:
    """The E-value of a risk ratio (VanderWeele and Ding 2017): the risk ratio something
    unmeasured would need with each of the exposure and the Target, beyond what is held
    fixed, to explain the estimate away, were it equally strong with both. RR + sqrt(RR (RR -
    1)), a ratio below 1 inverted first."""
    if not risk_ratio > 0:
        refuse(f"An E-value needs a risk ratio above 0, and {number_text(risk_ratio)} isn't "
               "one. Check the standardized shares it came from.")
    ratio = risk_ratio
    if ratio < 1.0:
        ratio = 1.0 / risk_ratio
    return ratio + math.sqrt(ratio * (ratio - 1.0))


def interval_e_value_of(interval: tuple[float, float]) -> float:
    """The E-value of a risk ratio's interval: of its end nearer 1, or 1 where it holds 1,
    since then nothing unmeasured is needed to bring it there."""
    low, high = interval
    if low <= 1.0 <= high:
        return 1.0
    if low > 1.0:
        return e_value_of(low)
    return e_value_of(high)


def robustness_value_of(t_statistic: float, residual_df: int) -> float:
    """The robustness value (Cinelli and Hazlett 2020): the share of the variation the other
    columns leave unexplained, in the exposure and in the Target alike, that something
    unmeasured would have to explain to bring the estimate to zero. From the plain OLS
    t-statistic and its residual degrees of freedom, with f = |t| / sqrt(df):
    2 / (1 + sqrt(1 + 4 / f²)), the stable form of (sqrt(f⁴ + 4f²) - f²) / 2."""
    f = abs(t_statistic) / math.sqrt(residual_df)
    return _robustness_value_from(f)


def interval_robustness_value_of(t_statistic: float, residual_df: int, level: float) -> float:
    """The robustness value for the plain interval at confidence `level` to reach zero
    (Cinelli and Hazlett 2020, as their sensemakr package works it): f less the critical f,
    |t*| / sqrt(df - 1) for t* the t distribution's critical value on df - 1 (its 97.5th
    percentile at 0.95); 0 where the interval already holds zero; and, where f is above
    1 / f*, the paper's "extreme" robustness value (f² - f*²) / (1 + f²)."""
    f = abs(t_statistic) / math.sqrt(residual_df)
    critical = stats.t.ppf(interval_ends_of(level)[1], residual_df - 1) / math.sqrt(
        residual_df - 1)
    if f <= critical:
        return 0.0
    if f > 1.0 / critical:
        return (f**2 - critical**2) / (1.0 + f**2)
    return _robustness_value_from(f - critical)


def _robustness_value_from(f: float) -> float:
    """2 / (1 + sqrt(1 + 4 / f²)), and 0 where f is 0."""
    if f == 0.0:
        return 0.0
    return 2.0 / (1.0 + math.sqrt(1.0 + 4.0 / f**2))


# --- The words --------------------------------------------------------------------------------

def _claim_of(effect: NodeEffect, model: _Model, claim_wording: _Wording) -> str:
    """The one sentence inside "If the drawn graph is right and complete, …": how the exposure
    moves, what is held fixed, and the Target's change with its interval and n. Where the graph
    draws no path from the exposure's Node to the Target, it says the Target would stay as it
    is, and gives the change as a check of the graph. Where the interval holds 0, it says that
    no change is clear."""
    held_fixed = _held_fixed_text(effect.adjustment, claim_wording.drawn)
    segment = ""
    if effect.segment != EVERY_UNIT:
        segment = f"among Units in the Segment {effect.segment}, "
    target = _target_text(effect)
    change = estimate_text(effect.estimate, effect.interval, n=effect.n, level=model.level,
                           units=effect.units, days=effect.days)
    moved = (f"moving {effect.exposure} "
             f"{_moved_text(model, claim_wording.is_earlier_contrast)}")
    if claim_wording.event_column is not None:
        moved = _event_step_of(model, claim_wording.event_column)
    is_unclear = holds_zero(effect.interval)
    target_changes = f"{target} changes by {change}"
    if is_unclear:
        target_changes = f"{target} shows no clear change: the estimate is {change}"
    if not claim_wording.reaches_target:
        claim = (f"{segment}{moved} leaves {target} as it is, since "
                 f'{effect.graph} draws no path from "{effect.node}" to the Target; as a check '
                 f"of that graph, with {held_fixed} held fixed, {target_changes}, "
                 "where it should stay near 0")
    elif claim_wording.is_keyless_exposure:
        claim = (f"{segment}for Units passing on days with {effect.exposure} "
                 f"{_keyless_moved_text(model, claim_wording.is_earlier_contrast)}, with "
                 f"{held_fixed} held fixed, {target_changes}")
    elif is_unclear:
        claim = (f"{segment}{moved}, with {held_fixed} held fixed, "
                 f"shows no clear change in {target}: the estimate is {change}")
    else:
        claim = (f"{segment}{moved}, with {held_fixed} held fixed, "
                 f"changes {target} by {change}")
    return graph_conditional_sentence(claim)


def _held_fixed_text(columns: list[str], graph: CausalGraph) -> str:
    """The columns held fixed as `graph` has a sentence name them, or "nothing"."""
    if not columns:
        return "nothing"
    return joined_as_list([column_text(graph, column) for column in columns])


def _moved_text(model: _Model, is_earlier_contrast: bool) -> str:
    """How the exposure moves across the contrast: "from no to yes", or "from 8 to 14 (its
    25th to 75th percentile)"."""
    if model.is_yes_no_exposure:
        return "from no to yes"
    low, high = model.contrast
    return (f"from {number_text(low)} to {number_text(high)} "
            f"({_percentiles_text(PERCENTILES_TEXT, is_earlier_contrast)})")


def _keyless_moved_text(model: _Model, is_earlier_contrast: bool) -> str:
    """The days' values a keyless claim compares: "yes rather than no", or "at 14 rather than
    8 (its 75th and 25th percentiles)"."""
    if model.is_yes_no_exposure:
        return "yes rather than no"
    low, high = model.contrast
    percentiles = _percentiles_text("its 75th and 25th percentiles", is_earlier_contrast)
    return f"at {number_text(high)} rather than {number_text(low)} ({percentiles})"


def _target_text(effect: NodeEffect) -> str:
    """The Target as the claim names it: itself, or for a yes/no Target its share of yes."""
    if effect.model == LOGIT:
        return f"the share of Units where {effect.target} is yes"
    return effect.target


def estimate_text(estimate: float, interval: tuple[float, float], *, n: int, level: float,
                  units: str = "", days: int | None = None) -> str:
    """An estimate in words, rounded to two significant figures of its interval's width
    or finely enough to preserve the bounds' signs, with its units, interval and n.
    At 0.95, "0.96 (95% interval 0.90 to 1.02; n = 4,000 Units)", with the clustering of errors
    where `days` is given."""
    n_text = f"n = {number_text(n)} Units"
    if days is not None:
        n_text += f" on {number_text(days)} days, standard errors clustered by day"
    return _with_interval_text(estimate, interval, units, n_text, level)


def difference_text(difference: float, interval: tuple[float, float], *, level: float,
                    units: str = "") -> str:
    """A difference between two estimates in words, rounded as `estimate_text` rounds, with
    its interval at confidence `level`: at 0.95, "0.03 (95% interval −0.07 to 0.13)". It has
    no n of its own: each of the two estimates is given with its own."""
    return _with_interval_text(difference, interval, units, "", level)


def _with_interval_text(value: float, interval: tuple[float, float], units: str,
                        after: str, level: float) -> str:
    """`value` rounded to two significant figures of its interval's width, in `units` where
    given, then its interval at confidence `level` in brackets, with `after` (such as its n)
    where given."""
    decimals = _decimals_for(interval)
    amount = number_text(value, decimals=decimals)
    if units:
        amount = f"{amount} {units}"
    inside = (f"{level_text(level)} interval {number_text(interval[0], decimals=decimals)} to "
              f"{number_text(interval[1], decimals=decimals)}")
    if after:
        inside += f"; {after}"
    return f"{amount} ({inside})"


def difference_from_earlier_of(estimate: float, interval: tuple[float, float],
                               days: int | None, *, earlier_estimate: float,
                               earlier_interval: tuple[float, float],
                               earlier_days: int | None,
                               level: float) -> tuple[float, tuple[float, float]]:
    """How far an estimate made again on other Units, such as the Confirmation part's, sits
    from an earlier estimate of the same step of the exposure: this estimate less the earlier
    one, and the interval at confidence `level` of that difference. Each estimate's standard
    error is read off its own interval at that level, as its half-width over the normal's
    critical value (its 97.5th percentile, about 1.96, at 0.95), or over the t distribution's
    on the days less one where `days` (or `earlier_days`) says its standard errors were
    clustered by day. The two are taken as independent, since their Units differ, so the
    difference's standard error is the square root of the sum of their squares. Where
    the interval holds 0, the two differ by no more than chance gives at these sizes."""
    difference = estimate - earlier_estimate
    standard_error = math.hypot(_standard_error_from(interval, days, level),
                                _standard_error_from(earlier_interval, earlier_days, level))
    reach = normal_reach_of(level) * standard_error
    return difference, (difference - reach, difference + reach)


def _standard_error_from(interval: tuple[float, float], days: int | None,
                         level: float) -> float:
    """The standard error behind an interval at confidence `level`: its half-width over the
    normal's critical value, or the t distribution's on `days` less one where clustered by
    day."""
    distribution = stats.norm
    if days is not None:
        distribution = stats.t(days - 1)
    return (interval[1] - interval[0]) / 2 / distribution.ppf(interval_ends_of(level)[1])


def _decimals_for(interval: tuple[float, float]) -> int:
    """The interval-width precision, increased only to keep a displayed bound off zero."""
    width = interval[1] - interval[0]
    decimals = max(0, 1 - math.floor(math.log10(width)))
    while any(abs(bound) >= TINY_NUMBER and round(bound, decimals) == 0 for bound in interval):
        decimals += 1
    return decimals


def _sensitivity_sentences(effect: NodeEffect, level: float, *,
                           graph: CausalGraph) -> list[str]:
    """What it would take of something not measured to explain the estimate away, its
    intervals at confidence `level`, each column named as `graph` has a sentence name it."""
    beyond = ""
    if effect.adjustment:
        beyond = f", beyond {_held_fixed_text(effect.adjustment, graph)},"
    exposure = column_text(graph, effect.exposure)
    if effect.sensitivity_measure == E_VALUE:
        return _e_value_sentences(effect, exposure, beyond, level)
    sentences = [
        f"To bring this estimate to zero, something not measured{beyond} would have to explain "
        f"at least {percent_text(effect.sensitivity)} of what the model "
        f"leaves unexplained in {exposure}, and as much in {effect.target} (its "
        "robustness value)."]
    if effect.days is not None:
        sentences.append("The robustness value reads the model's plain standard errors, not "
                         "those clustered by day, so it may look sturdier than the interval "
                         "shown.")
    return sentences


def _e_value_sentences(effect: NodeEffect, exposure: str, beyond: str,
                       level: float) -> list[str]:
    """The ratio of the two shares with its interval at confidence `level`, and the E-values
    of both; `exposure` is the exposure as a sentence names it."""
    low, high = effect.risk_ratio_interval
    e_value = number_text(effect.sensitivity)
    sentences = [
        f"At the high end of the contrast, the share where {effect.target} is yes is "
        f"{number_text(effect.risk_ratio)} times its share at the low end ("
        f"{level_text(level)} interval {number_text(low)} to {number_text(high)}).",
        f"To explain this estimate away, something not measured{beyond} would have to make "
        f"{effect.target} yes at least {e_value} times as likely, and go with "
        f"{exposure} at least {e_value} times as strongly, both at once (its "
        "E-value)."]
    if effect.interval_sensitivity == 1.0:
        sentences.append("The ratio's interval already reaches 1, no change.")
    else:
        sentences.append(f"For the ratio's interval to reach 1, no change, "
                         f"{number_text(effect.interval_sensitivity)} times would do.")
    return sentences


def _warning_sentences(effect: NodeEffect, level: float, *, graph: CausalGraph) -> list[str]:
    """Too few days behind clustered standard errors, and a minimal set's estimate further
    from this one than its interval, at confidence `level`, is wide, its columns named as
    `graph` has a sentence name them."""
    sentences = []
    if effect.days is not None and effect.days < FEWEST_DAYS:
        sentences.append(f"Only {number_text(effect.days)} days stand behind this estimate, "
                         f"under the {number_text(FEWEST_DAYS)} that standard errors "
                         "clustered by day need, so its interval may be too narrow.")
    width = effect.interval[1] - effect.interval[0]
    if abs(effect.minimal_estimate - effect.estimate) > width:
        held = "nothing"
        if effect.minimal_adjustment:
            held = f"only {_held_fixed_text(effect.minimal_adjustment, graph)}"
        sentences.append(
            f"Holding fixed {held}, the smallest set the graph allows, gives "
            f"{number_text(effect.minimal_estimate)} instead on the same Units ("
            f"{level_text(level)} interval {number_text(effect.minimal_interval[0])} to "
            f"{number_text(effect.minimal_interval[1])}), further from this estimate than its "
            "interval is wide: the estimate leans on which columns are held fixed.")
    return sentences


def _nearly_alike_sentences(effect: NodeEffect, model: _Model,
                            event_column: EventColumn | None) -> list[str]:
    """That nearly every Unit is alike in whether any of the exposure's events happened; none
    where they aren't, or for any other exposure."""
    if event_column is None or event_column.holds != HAPPENED:
        return []
    there = int(model.predictors[model.exposure].sum())
    never = effect.n - there
    if min(there, never) >= LEAST_SHARE_ON_EACH_SIDE * effect.n:
        return []
    few = f"only {number_text(there)} of the {number_text(effect.n)} had been there"
    if never < there:
        few = f"only {number_text(never)} of the {number_text(effect.n)} had not been there"
    return [NEARLY_ALIKE_WARNING.format(node=event_column.node, few=few)]


def nearly_alike_warning_in(sentences: str, node: str) -> str:
    """`NEARLY_ALIKE_WARNING` on `node` as an estimate's saved `sentences` hold it, "" where
    they don't, so a Report shows it wherever it shows the claim."""
    opening, closing = NEARLY_ALIKE_WARNING.replace("{node}", node).split("{few}")
    _, found, after = sentences.partition(opening)
    if not found:
        return ""
    return f"{opening}{after.partition(closing)[0]}{closing}"


def _no_event_value_sentences(table: pd.DataFrame, effect: NodeEffect,
                              graph: CausalGraph) -> list[str]:
    """For each column made from a Node's events the estimate moves or holds fixed, how many
    Units of `table` it leaves out for having no value there, and why; nothing where every Unit
    has one. A Unit never at the Node has no duration, but a count and whether it happened are
    missing only for an event with no time. `table` holds only the parts of the Split, and the
    Segment, the estimate reads, so each sentence says so: the Report's Units section counts
    the same gap over all the run's Units."""
    of_segment = ""
    if effect.segment != EVERY_UNIT:
        of_segment = f"of the Segment {effect.segment} "
    units = count_of(len(table), "Unit")
    among = f"Of the {units} {of_segment}in the Split parts this estimate reads"
    sentences = []
    left_out = np.zeros(len(table), dtype=bool)
    for column in dict.fromkeys([effect.exposure, *effect.adjustment]):
        event_column = event_column_named(graph, column)
        if event_column is None:
            continue
        has_none = table[column].isna().to_numpy()
        missing = int(has_none.sum())
        if missing == 0:
            continue
        left_out |= has_none
        if sentences:
            among = f"Of those {units}"
        if event_column.holds != DURATION:
            sentences.append(f"{among}, {_unknown_events_text(event_column, missing)}")
            continue
        were, they, are = "were", "they have", "aren't"
        if missing == 1:
            were, they, are = "was", "it has", "isn't"
        sentences.append(
            f"{among}, {count_of(missing, 'Unit')} {were} never at {event_column.node}, "
            f"or had no visit there the run could use, so {they} no hours there and {are} in "
            "this estimate, which uses those hours.")
    if len(sentences) > 1:
        sentences.append(f"Some Units can be in more than one of these groups: together they "
                         f"leave out {count_of(int(left_out.sum()), 'Unit')}.")
    return sentences


def _unknown_events_text(event_column: EventColumn, missing: int) -> str:
    """Why the `missing` Units with no value in `event_column`, a count or whether any event
    happened, aren't in an estimate that uses it."""
    their, them, they = "their", "them", "they"
    if missing == 1:
        their, them, they = "its", "it", "it"
    unknown, used = f"{their} number of visits before the outcome", "that number"
    if event_column.holds == HAPPENED:
        unknown = f"whether {they} had been there before the outcome"
        used = f"whether {they} had"
    visits = "a visit"
    if event_column.holds == HAPPENED:
        visits = "only visits that don't count, at least one of them"
    return (f"{count_of(missing, 'Unit')} had {visits} to {event_column.node} with no time, so "
            f"{unknown} isn't known. This estimate uses {used}, so it leaves {them} out "
            "of its model.")


def _dropped_out_sentences(target: str, dropped_out_share: float,
                           has_unmatched_units: bool) -> list[str]:
    """The share of the run's Units with no event at the end, which an estimate on the Target
    leaves out, said of them as `units.without_end_text` does; none for
    "reached the end" itself, which every Unit has."""
    if target == REACHED_THE_END or dropped_out_share == 0.0:
        return []
    estimated = "that did"
    if has_unmatched_units:
        estimated = "matched there"
    return [f"{percent_text(dropped_out_share)} of the run's Units "
            f"{without_end_text(has_unmatched_units)}, so they aren't in this estimate, which "
            f"holds for the Units {estimated}."]


# --- The table the findings graph draws -------------------------------------------------------

def effects_table_of(effects: list[NodeEffect]) -> pd.DataFrame:
    """One row per effect, as `charts_findings.effects_chart` reads it (`graph`, `node`,
    `exposure`, `contrast`, `estimate`, `low`, `high`, `n`, `note`), with `segment`, `target`,
    the ratio of shares, the p-values, the kind of standard errors and the days clustered
    on, what was held fixed, the minimal set's estimate, the sensitivity, and whether the
    graph draws a path from the Node to the Target (`reaches_target`; where not, the estimate
    is a check of the graph) beside them. The graph draws one Segment's rows at a time."""
    return pd.DataFrame({
        "graph": [effect.graph for effect in effects],
        "node": [effect.node for effect in effects],
        "exposure": [effect.exposure for effect in effects],
        "segment": [effect.segment for effect in effects],
        "target": [effect.target for effect in effects],
        "contrast": [effect.contrast for effect in effects],
        "estimate": [effect.estimate for effect in effects],
        "low": [effect.interval[0] for effect in effects],
        "high": [effect.interval[1] for effect in effects],
        "units": [effect.units for effect in effects],
        "risk_ratio": [effect.risk_ratio for effect in effects],
        "risk_ratio_low": [effect.risk_ratio_interval[0] for effect in effects],
        "risk_ratio_high": [effect.risk_ratio_interval[1] for effect in effects],
        "n": [effect.n for effect in effects],
        "rows_left_out": [effect.rows_left_out for effect in effects],
        "p_value": [effect.p_value for effect in effects],
        "adjusted_p_value": [effect.adjusted_p_value for effect in effects],
        "standard_error_kind": [effect.standard_error_kind for effect in effects],
        "days": [effect.days for effect in effects],
        "held_fixed": [", ".join(effect.adjustment) for effect in effects],
        "minimal_held_fixed": [", ".join(effect.minimal_adjustment) for effect in effects],
        "minimal_estimate": [effect.minimal_estimate for effect in effects],
        "minimal_low": [effect.minimal_interval[0] for effect in effects],
        "minimal_high": [effect.minimal_interval[1] for effect in effects],
        "sensitivity_measure": [effect.sensitivity_measure for effect in effects],
        "sensitivity": [effect.sensitivity for effect in effects],
        "interval_sensitivity": [effect.interval_sensitivity for effect in effects],
        "reaches_target": [effect.reaches_target for effect in effects],
        "note": [effect.why_not_estimated for effect in effects]})
