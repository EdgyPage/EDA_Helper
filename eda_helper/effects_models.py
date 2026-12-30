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
  Segment's estimate of a number uses the every-Unit contrast, so the Segments compare over
  one span; a category's is of the level furthest, within that Segment, from the one the
  others are compared with.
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
  yes/no Target is read there as a share, its differences in percentage points. Its estimate
  is the level furthest from the one the others are compared with. Made again on new rows, it
  compares the two levels the earlier estimate did (`levels_compared`), whichever are best or
  furthest apart there, each level against that same one by Dunnett's two-sided intervals;
  where the new rows lack one of the two, it says so and gives no estimate.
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
- **Whether an effect depends on another column** (`effect_dependences_of`). Each exposure is
  tested by each modifier, a column settled before the exposure by the graph's arrows, by the
  Nodes' times or by its mark, in one model that holds the adjustment set and the modifier
  (`graph.adjustment_set_with`). Each number column's own effect is a cubic curve with steps,
  since a bend left out would pass for a dependence. The exposure is multiplied by the modifier,
  steadily and by its thirds, and one Wald test asks whether any product matters, on the
  Target's own scale: percentage points for a yes/no Target. The pairs tried on a Target are a
  family of their own. `dependences_again_of` estimates the finds on other rows.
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
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import partial

import numpy as np
import pandas as pd
from scipy import special, stats

from .best_level import (LEVELS_KEPT, LEVELS_SHOWN, OTHER_LEVEL, SPREAD_NOTE_FOR_A_RATE,
                         BestLevelComparison, comparison_with_best)
from .cache import exact_quantiles, holds_only_dates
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
    adjustment_set_with,
    check_causal_graph,
    column_text,
    columns_of,
    columns_ruled_out,
    comes_before,
    event_column_named,
    event_step_text,
    node_named,
    order_not_drawn_note,
)
from .intervals import (benjamini_hochberg_adjusted, detectable_difference_of, holds_zero,
                        interval_ends_of, level_text, normal_reach_of, significance_level_of,
                        standard_error_of)
from .refusals import Refused, refuse

from .streamed_fits import StreamedFit, design_chunks, glm_fit, ols_fit
from .suite_transforms import is_yes_no
from .units import (EDGE_TOLERANCE, REACHED_THE_END, SHARE_AGAINST_WARNED,
                    without_end_text)
from .wording import (
    count_of, graph_conditional_sentence, joined_as_list, level_against_best_text,
    size_change_words,
)

# What an estimate compares: the two values a number moves between, or two levels of a
# category, the estimate being the first's less the second's.
Contrast = tuple[float, float] | tuple[str, str]
# The percentiles a numeric exposure moves between, and how a claim names them.
CONTRAST_PERCENTILES = [0.25, 0.75]
PERCENTILES_TEXT = "its 25th to 75th percentile"
# How a claim names a contrast `earlier_contrasts` gave, read on the earlier estimate's rows.
EARLIER_CONTRAST_TEXT = "in the earlier estimate"
# How the effects table names a yes/no exposure's contrast.
YES_NO_CONTRAST = "yes rather than no"
# Whether an estimate made again on the Confirmation part agrees with the one before it.
CONSISTENT = "consistent with the earlier estimate"
NOT_CONSISTENT = "not consistent with the earlier estimate"
CHANCE_TEXT = "chance alone gives with this many Units in each part"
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
# What is asked where Units' times run against an arrow.
TIMES_AGAINST_ARROW = ("Is the arrow drawn the wrong way round, are rows matched to the wrong "
                       "Unit by their key, or is a dataset attached to the wrong Node?")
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
# The fewest Units in a group of a modifier (a column another's effect may depend on) for the
# group to be compared: fewer leave a standard error that itself can't be relied on.
FEWEST_IN_A_GROUP = 30
# How closely two modifiers go together, as a correlation of their groups, to be one find.
CLOSE_CORRELATION = 0.5
# A direction of a joint test with less than this share of the largest one's spread is only
# rounding, so it isn't counted.
NO_SPREAD_SHARE = 1e-9
# The columns of the table of pairs tried.
DEPENDENCE_COLUMNS = [
    "graph", "node", "exposure", "modifier_node", "modifier", "target", "contrast",
    "contrast_low", "contrast_high", "cut_low", "cut_high", "group", "effect_in_group",
    "other_group", "effect_in_other_group", "every_group", "difference", "low", "high", "units",
    "n", "p_value", "adjusted_p_value", "found", "detectable", "standard_error_kind", "days",
    "held_fixed", "listed_with", "claim", "note"]


@dataclass(frozen=True, kw_only=True)
class ClusteredBy:
    """What standard errors are clustered by: the `noun` for one group of Units, a day whose
    values they share or, for a dataset with no times, a row of `dataset` that they share."""

    noun: str = "day"
    dataset: str = ""

    def counted(self, count: int) -> str:
        """How many groups there are: "20 days", or "12 shared rows of clean-sites-1"."""
        counted = count_of(count, self.noun)
        return f"{counted} of {self.dataset}" if self.dataset else counted


BY_DAY = ClusteredBy()


@dataclass(frozen=True, kw_only=True)
class NodeEffect:
    """One exposure's effect on one Target under one Causal graph, for every Unit or one named
    Segment.

    - `graph` (its version), `node`, `exposure`, `target`, and `segment` (EVERY_UNIT, the
      Segment's name, or the column's name where the graph rules out all its Segments);
    - `model`: OLS or LOGIT, "" where not estimated;
    - `contrast` in words ("from 8 to 14, its 25th to 75th percentile", "yes rather than
      no", or "each further visit to Inspection") and `contrast_values`, its low and high ends;
      for a category exposure those are NaN, and `levels_compared` holds the level the estimate
      is of and the one it is compared with, None for any other;
    - `estimate` and its `interval`, at the run's confidence level: the Target's change across
      the contrast, in its own units, or in `units` (YES_NO_UNITS) for a yes/no Target; NaN
      where not estimated; `units` holds the units the Run file names for a numeric Target, or
      "" for none;
    - for a yes/no Target, `risk_ratio`, the share of yes at the contrast's high end over the
      share at its low end, and its `risk_ratio_interval`; NaN otherwise;
    - `p_value`, and `adjusted_p_value` after Benjamini-Hochberg across the Target's family;
    - `standard_error_kind` ("HC3", "HC0" or "clustered") and `days`, how many days, or
      other groups that `clustered_by` says, they are clustered on, or None;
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
      `p_value` is the comparison's one overall test of whether the levels differ at all;
    - `spread_by`: for a category exposure, the column of periods each level's spread in
      `comparison` is read across, None where the Run file names none for the Target;
    - `is_made_again`: whether it compares the two levels an earlier estimate did;
    - `shares_values_by`: for a category exposure, what its Units share values by, where
      they do. The comparison takes every Unit as independent, so it can't be clustered by it;
      None for any other.
    """

    graph: str
    node: str
    exposure: str
    target: str
    segment: str
    model: str = ""
    contrast: str = ""
    contrast_values: tuple[float, float] = (math.nan, math.nan)
    levels_compared: tuple[str, str] | None = None
    estimate: float = math.nan
    interval: tuple[float, float] = (math.nan, math.nan)
    units: str = ""
    risk_ratio: float = math.nan
    risk_ratio_interval: tuple[float, float] = (math.nan, math.nan)
    p_value: float = math.nan
    adjusted_p_value: float = math.nan
    standard_error_kind: str = ""
    days: int | None = None
    clustered_by: ClusteredBy = BY_DAY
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
    spread_by: str | None = None
    is_made_again: bool = False
    shares_values_by: ClusteredBy | None = None


@dataclass(frozen=True, kw_only=True)
class _Clusters:
    """The Unit table's `column` that standard errors are clustered on, and the `datasets`, in
    words, of the Node whose values its Units share."""

    column: str
    datasets: str


@dataclass(frozen=True, kw_only=True)
class _Model:
    """One model's columns, on its complete rows only: the Target, the Predictors (the
    exposure first, then each column held fixed, a category as integer codes into its
    `levels`), each row's day for clustered standard errors or None, and the contrast (NaN
    to NaN for a category exposure, whose levels are compared instead).
    `clustered_by` says what `days` holds: days, or the rows of a dataset that Units share.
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
    clustered_by: ClusteredBy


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
                    earlier_contrasts: dict[tuple[str, str, str, str], Contrast]
                    | None = None, units_of: dict[str, str] | None = None,
                    better_of: dict[str, str] | None = None,
                    spread_by_of: dict[str, str] | None = None,
                    has_unmatched_units: bool = False) -> list[NodeEffect]:
    """Every exposure's effect on each of `targets` under each of `graphs`, for every Unit and
    then each named Segment, in that order: Target, graph, Node, exposure, Segment.

    - `table` has one row per Unit (as `units.unit_table_of` makes it), with a column named
      as each graph names it for every column a model needs. A yes/no column is true/false
      or 0/1; any other column that isn't a number is read as a category.
    - `day_columns` maps the name of each Node with no Unit key to the column of the day each
      Unit took that Node's values on, or of the row it read, in numbers, where the dataset has
      no times (as `UnitTable.day_columns` names them); {} for none.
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
      estimate for every Unit and each Segment then moves the exposure between, or, for a
      category exposure, to its `levels_compared`, which each then compares, so that an
      estimate made again on other rows, such as the Confirmation part's, measures the same
      step of the exposure. An effect it has no entry for finds its own contrast.
    - `units_of`, where given, maps a numeric Target to the units the Run file names for it,
      such as "days" (`run_file.target_units_of`), which its estimates are written in; a
      yes/no Target's are in percentage points whatever it says.
    - `better_of`, where given, maps a Target to the direction that is better for it,
      "higher" or "lower" (the Objective's `better`). A category exposure's levels are each
      compared with the best level in that direction, or, for a Target it leaves out, with the
      level with the most rows, and none is called best.
    - `spread_by_of`, where given, maps a Target to the column of `table` whose periods each
      level's spread is read across, in place of across Units (the Objective's `spread_by`).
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
    if spread_by_of is None:
        spread_by_of = {}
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
                        better=better_of.get(target), spread_by=spread_by_of.get(target),
                        day_columns=day_columns,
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
                         better: str | None, spread_by: str | None,
                         day_columns: dict[str, str],
                         dropped_out_share: float, has_unmatched_units: bool,
                         segments: dict[str, np.ndarray],
                         column_of_segment: dict[str, str],
                         earlier_contrast: Contrast | None,
                         level: float) -> list[NodeEffect]:
    """One exposure's effects on `target` under `graph`: for every Unit, then each Segment
    over the every-Unit contrast, which is `earlier_contrast` where given (each Segment of a
    category exposure finds its own two levels where not), each in the
    Target's `units` where the Run file names them ("" where not), at confidence `level`. A
    category exposure's levels are compared with the best in the direction `better`, or with
    the level with the most rows where it is None, and their spread read across the periods of
    `spread_by`, where it is a column. A column of `column_of_segment` the graph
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
    clusters = _clusters_of(graph, adjustment, day_columns)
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
                                     better=better, spread_by=spread_by, clusters=clusters,
                                     dropped_out_share=dropped_out_share, segment=name,
                                     contrast=contrast,
                                     claim_wording=claim_wording, level=level)
        except Refused as refusal:
            effect = _not_estimated(graph, node, exposure, target, name, str(refusal))
        if (name == EVERY_UNIT and effect.why_not_estimated == ""
                and effect.levels_compared is None):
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


def _clusters_of(graph: CausalGraph, adjustment: AdjustmentSet,
                 day_columns: dict[str, str]) -> _Clusters | None:
    """The column to cluster standard errors on: that of the exposure's Node where `day_columns`
    has one, else of the first Node held fixed that it has one for; None where every Node the
    model holds carries the Unit key. Refuses a keyless Node with no day column named."""
    for name in [adjustment.exposure_node, *adjustment.nodes]:
        node = node_named(graph, name)
        if name in day_columns:
            return _Clusters(column=day_columns[name], datasets=joined_as_list(
                [dataset.dataset for dataset in node.datasets]))
        if _is_keyless(node):
            refuse(f'"{name}" has no Unit key, so every Unit passing on one day shares its '
                   "values, and a model holding it needs standard errors clustered by "
                   f'day. Give day_columns a key "{name}" naming the column of the day '
                   f'each Unit took "{name}"\'s values on.')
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
                    clusters: _Clusters | None, dropped_out_share: float, segment: str,
                    contrast: Contrast | None, claim_wording: _Wording, level: float,
                    spread_by: str | None = None) -> NodeEffect:
    """One exposure's effect on `target`, on the rows of `table`, holding fixed its
    `adjustment` set and, as a cross-check on the same rows, its minimal set. `contrast` is
    the every-Unit or earlier contrast, or None to find it here; `claim_wording` sets the
    claim's words; `units` are the Target's, as the Run file names them, or "" for none;
    every interval is at confidence `level`. A category exposure's levels are each compared
    with the best in the direction `better` instead (`_level_comparison_of`), or, where
    `contrast` is an earlier estimate's two levels, with the second of those, each level's
    spread read across the periods of the column `spread_by`, where one is named."""
    exposure = adjustment.exposure_column
    model = _model_of(table, target, exposure, adjustment.columns, clusters, contrast,
                      level, claim_wording.drawn)
    if exposure in model.levels:
        return _level_comparison_of(model, adjustment, table=table, graph=graph,
                                    target=target, is_yes_no_target=is_yes_no_target,
                                    units=units, better=better, spread_by=spread_by,
                                    earlier=contrast,
                                    dropped_out_share=dropped_out_share, segment=segment,
                                    claim_wording=claim_wording)
    found = _estimate_of(model, is_yes_no_target)
    minimal = found
    if adjustment.minimal_columns != adjustment.columns:
        minimal_model = _model_of(table[model.complete], target, exposure,
                                  adjustment.minimal_columns, clusters, model.contrast,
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
        clustered_by=model.clustered_by,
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
              clusters: _Clusters | None, contrast: Contrast | None,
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
    if clusters is not None:
        days = pd.factorize(_column_named(table, clusters.column))[0]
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
                  is_yes_no_exposure=is_yes_no_exposure, complete=complete, level=level,
                  clustered_by=_clustered_by_of(table, clusters))


def _clustered_by_of(table: pd.DataFrame, clusters: _Clusters | None) -> ClusteredBy:
    """What standard errors clustered on `clusters` are clustered by: days, or the rows that
    Units share where its column holds rows' places."""
    if clusters is None or pd.api.types.is_datetime64_any_dtype(table[clusters.column]):
        return BY_DAY
    return ClusteredBy(noun="shared row", dataset=clusters.datasets)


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
        return YES_NO_CONTRAST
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
                         better: str | None, spread_by: str | None,
                         earlier: tuple[str, str] | None,
                         dropped_out_share: float, segment: str,
                         claim_wording: _Wording) -> NodeEffect:
    """A category exposure's effect on `target`, from the Units of `table`: each level
    against the best level in the direction `better` (or, with None, the level with the most
    rows), by Hsu's MCB on the Target with what the adjustment set explains taken out, each
    level's own part left in. The estimate is of the level furthest from that one; or, where
    `earlier` gives the two levels an earlier estimate compared, of the first of those against
    the second, which every level is then compared with. A yes/no Target is read as a share,
    adjusted by least squares, and its differences given in percentage points; its spread can't
    be read from its rows, only across the periods of the column `spread_by`, where one is
    named."""
    keep_levels = reference = None
    if earlier is not None:
        keep_levels, reference = _levels_kept_for(model, earlier), earlier[1]
    _refuse_one_level(model, target)
    # The levels go as their integer codes beside their names, never as a row-long text array.
    levels = pd.Categorical.from_codes(model.predictors[model.exposure],
                                       categories=model.levels[model.exposure])
    comparison = comparison_with_best(_adjusted_target_of(model), levels, better=better,
                                      level=model.level, keep_levels=keep_levels,
                                      reference=reference,
                                      spread_by=_periods_of(model, table, spread_by))
    scale = 1.0
    if is_yes_no_target:
        units, scale = YES_NO_UNITS, 100.0
        comparison = _rate_comparison_of(comparison, spread_by)
    levels_table = comparison.table
    # Each level against the reference, its difference and interval in the Target's units.
    compared = levels_table[levels_table["level"] != comparison.reference].copy()
    compared[["difference", "low", "high"]] *= scale
    estimated = _row_estimated(compared, earlier)
    levels_compared = (str(compared.at[estimated, "level"]), str(comparison.reference))
    effect = NodeEffect(
        graph=graph, node=adjustment.exposure_node, exposure=model.exposure, target=target,
        segment=segment, model=MCB,
        contrast=(f"{model.exposure} {levels_compared[0]} rather than "
                  f"{model.exposure} {levels_compared[1]}"),
        levels_compared=levels_compared, estimate=float(compared.at[estimated, "difference"]),
        interval=(float(compared.at[estimated, "low"]), float(compared.at[estimated, "high"])),
        units=units, p_value=comparison.overall_p, standard_error_kind="classical",
        n=len(model.target), rows_left_out=len(table) - len(model.target),
        adjustment=list(adjustment.columns),
        minimal_adjustment=list(adjustment.minimal_columns),
        reaches_target=claim_wording.reaches_target, comparison=comparison,
        spread_by=spread_by,
        is_made_again=earlier is not None,
        shares_values_by=None if model.days is None else model.clustered_by)
    target_words = target
    if is_yes_no_target:
        target_words = f"the share of Units where {target} is yes"
    claim, level_sentences = _level_claims_of(
        effect, _level_clauses_of(effect, compared, model.level, target_words), target_words,
        claim_wording)
    return replace(effect, claim=claim,
                   sentences=(level_sentences
                              + _comparison_sentences(effect, comparison, target_words)
                              + _spread_sentences(effect, target_words, scale, model.level)
                              + _no_event_value_sentences(table, effect, claim_wording.drawn)
                              + _dropped_out_sentences(target, dropped_out_share,
                                                       claim_wording.has_unmatched_units)
                              + adjustment.notes))


def _row_estimated(compared: pd.DataFrame, earlier: tuple[str, str] | None) -> int:
    """The index in `compared`, the levels set against a comparison's reference, of the one the
    estimate is of: the first of an `earlier` estimate's two, else the furthest from the
    reference, "Other" only where it is alone."""
    if earlier is not None:
        return compared.index[compared["level"] == earlier[0]][0]
    named = compared[compared["level"] != OTHER_LEVEL]
    if len(named) == 0:
        named = compared
    return named["difference"].abs().idxmax()


def _levels_kept_for(model: _Model, earlier: tuple[str, str]) -> list[str] | None:
    """The levels a comparison shows by name so that the two of `earlier` are among them, most
    rows first, or None where every level fits. Refuses where the model's rows lack one of the
    two, since then they can't be compared again."""
    levels = model.levels[model.exposure]
    rows = np.bincount(model.predictors[model.exposure], minlength=len(levels))
    held = [levels[code] for code in np.argsort(-rows, kind="stable") if rows[code] > 0]
    missing = [f"{model.exposure} {level}" for level in earlier if level not in held]
    if missing:
        refuse(f"The earlier estimate compared {model.exposure} {earlier[0]} with "
               f"{model.exposure} {earlier[1]}, and no Unit here that the model can use has "
               f"{' or '.join(missing)}, so the two can't be compared again.")
    if len(held) <= LEVELS_SHOWN:
        return None
    others = [level for level in held if level not in earlier]
    kept = {*earlier, *others[:LEVELS_KEPT - len(earlier)]}
    return [level for level in held if level in kept]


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


def _periods_of(model: _Model, table: pd.DataFrame, spread_by: str | None
                ) -> pd.api.extensions.ExtensionArray | None:
    """The period in the column `spread_by` of each row the `model` holds, None where no column
    is named."""
    if spread_by is None:
        return None
    return _column_named(table, spread_by).array[model.complete]


def _rate_comparison_of(comparison: BestLevelComparison, spread_by: str | None
                        ) -> BestLevelComparison:
    """`comparison` of an adjusted yes/no Target, which reached it as numbers, with no
    spread unless it was read across the periods of `spread_by`: a share's spread over its rows
    is fixed by the share, so it says why instead."""
    if spread_by is not None:
        return comparison
    table = comparison.table.assign(spread=math.nan, spread_low=math.nan,
                                    spread_high=math.nan, adjusted_spread=math.nan,
                                    tied_for_consistent=False, reading="")
    return replace(comparison, table=table, most_consistent=None, mismatch=False,
                   spread_note=SPREAD_NOTE_FOR_A_RATE)


def _level_clauses_of(effect: NodeEffect, compared: pd.DataFrame, confidence: float,
                      target: str) -> list[str]:
    """The clause for each level of `compared` against the reference, the level the estimate of
    `effect` is of first, then the others in the table's order."""
    is_first = compared["level"].astype(str) == effect.levels_compared[0]
    ordered = pd.concat([compared[is_first], compared[~is_first]])
    return [_level_clause_of(row, effect.comparison, exposure=effect.exposure, target=target,
                             units=effect.units, confidence=confidence,
                             is_earlier=effect.is_made_again)
            for row in ordered.to_dict("records")]


def _level_clause_of(row: dict[str, object], comparison: BestLevelComparison, *,
                     exposure: str, target: str, units: str, confidence: float,
                     is_earlier: bool) -> str:
    """The clause for one level of the comparison's `table` against its reference, its
    difference and interval, already in the Target's `units`, at the confidence level
    `confidence`: written without their sign as higher or lower, or, where the interval holds
    0, with it as neither, clearly. `is_earlier` is whether the reference is the level an
    earlier estimate compared with."""
    difference = float(row["difference"])
    interval = (float(row["low"]), float(row["high"]))
    direction = "higher"
    if holds_zero(interval):
        direction = ""
    elif difference < 0:
        direction = "lower"
        difference, interval = -difference, (-interval[1], -interval[0])
    decimals = decimals_for(interval)
    amount = number_text(difference, decimals=decimals)
    if units:
        amount = f"{amount} {units}"
    return level_against_best_text(
        str(row["level"]), str(comparison.reference), exposure=exposure, target=target,
        difference=amount, interval=(number_text(interval[0], decimals=decimals),
                                     number_text(interval[1], decimals=decimals)),
        direction=direction, level=confidence, is_best=comparison.best is not None,
        is_earlier=is_earlier,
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
    tied = comparison.others_tied_for_best
    if tied:
        named = [f"{effect.exposure} {level}" for level in [comparison.best, *tied]]
        sentences.append(f"{joined_as_list(named)} are tied for best: the interval of each "
                         f"one's difference from {effect.exposure} {comparison.best} "
                         "reaches 0, so the data can't separate them.")
    return sentences + comparison.warnings


def _spread_sentences(effect: NodeEffect, target: str, scale: float, confidence: float
                      ) -> list[str]:
    """Each level's spread across the periods of the effect's `spread_by`, in the Target's units
    times `scale`, with the most consistent level; none where no such column is named."""
    if effect.spread_by is None:
        return []
    comparison = effect.comparison
    if comparison.spread_note:
        return [comparison.spread_note]
    said = []
    for row in comparison.table[comparison.table["spread"].notna()].to_dict("records"):
        interval = (scale * row["spread_low"], scale * row["spread_high"])
        reading = f", {row['reading']}" if row["reading"] else ""
        said.append(f"{effect.exposure} {row['level']} "
                    + _with_interval_text(scale * row["spread"], interval, effect.units, "",
                                          confidence) + reading)
    sentences = [f"Each level's spread is the standard deviation of its means of {target} "
                 f"across the periods of {effect.spread_by}, with what is held fixed taken "
                 f"out: {'; '.join(said)}."]
    if comparison.most_consistent is None:
        return sentences
    steadiest = f"{effect.exposure} {comparison.most_consistent}"
    named = f"{steadiest} is the most consistent, with the smallest spread"
    tied = [f"{effect.exposure} {row['level']}" for row in comparison.table.to_dict("records")
            if row["tied_for_consistent"] and row["level"] != comparison.most_consistent]
    if tied:
        named += (f", and {joined_as_list(tied)} {'is' if len(tied) == 1 else 'are'} tied with "
                  "it")
    sentences.append(f"{named}.")
    if comparison.mismatch:
        sentences.append(f"The best level, {effect.exposure} {comparison.best}, isn't the most "
                         "consistent one: the pair is worth investigating.")
    return sentences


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
                           units=effect.units, days=effect.days,
                           clustered_by=effect.clustered_by)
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
                  units: str = "", days: int | None = None,
                  clustered_by: ClusteredBy = BY_DAY) -> str:
    """An estimate in words, rounded to two significant figures of its interval's width
    or finely enough to preserve the bounds' signs, with its units, interval and n.
    At 0.95, "0.96 (95% interval 0.90 to 1.02; n = 4,000 Units)", with the clustering of errors
    where `days` is given, by day or by what else `clustered_by` says."""
    n_text = f"n = {number_text(n)} Units"
    if days is not None:
        n_text += (f" on {clustered_by.counted(days)}, standard errors clustered by "
                   f"{clustered_by.noun}")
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
    decimals = decimals_for(interval)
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
    standard_error = math.hypot(
        standard_error_of(_half_width_of(interval), level, days),
        standard_error_of(_half_width_of(earlier_interval), level, earlier_days))
    reach = normal_reach_of(level) * standard_error
    return difference, (difference - reach, difference + reach)


def _half_width_of(interval: tuple[float, float]) -> float:
    """Half of `interval`'s width."""
    return (interval[1] - interval[0]) / 2


def verdict_of(difference_interval: tuple[float, float]) -> str:
    """Whether an estimate on the Confirmation part is consistent with the earlier one:
    CONSISTENT where the interval of its difference from the earlier estimate holds 0,
    NOT_CONSISTENT where it leaves out 0, and "" where there is no earlier estimate (the
    interval is NaN)."""
    if math.isnan(difference_interval[0]):
        return ""
    if holds_zero(difference_interval):
        return CONSISTENT
    return NOT_CONSISTENT


def verdict_sentence_of(again: float, difference: float, interval: tuple[float, float], *,
                        level: float, units: str = "") -> str:
    """The verdict on an estimate that the Confirmation part gave `again`, `difference` from
    the earlier one with its `interval` at confidence `level`: whether the two are consistent,
    where not, whether it is smaller there, larger or of the other sign, and by how much they
    differ."""
    size = ""
    if verdict_of(interval) == NOT_CONSISTENT:
        size = f"it is {size_change_words(again - difference, again)} there, and "
    differs = differs_text(difference, interval, level=level, units=units)
    return f"It is {verdict_of(interval)} on the Confirmation part: {size}{differs}."


def differs_text(difference: float, interval: tuple[float, float], *, level: float,
                 units: str = "") -> str:
    """By how much an estimate made again and the earlier one differ, `difference` with its
    `interval` at confidence `level`, and whether that is within what chance alone gives."""
    within = f"more than {CHANCE_TEXT}"
    if holds_zero(interval):
        within = f"within what {CHANCE_TEXT}"
    amount = difference_text(difference, interval, level=level, units=units)
    return f"the two differ by {amount}, {within}"


def decimals_for(interval: tuple[float, float]) -> int:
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
                         f"those clustered by {effect.clustered_by.noun}, so it may look "
                         "sturdier than the interval shown.")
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
        sentences.append(f"Only {effect.clustered_by.counted(effect.days)} stand behind this "
                         f"estimate, under the {number_text(FEWEST_DAYS)} that standard errors "
                         f"clustered by {effect.clustered_by.noun} need, so its interval may "
                         "be too narrow.")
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


# --- Whether an effect depends on another column ----------------------------------------------

@dataclass(frozen=True, kw_only=True)
class EffectDependence:
    """Whether one exposure's effect on a Target depends on one other column, the modifier,
    under one Causal graph.

    - `graph`, `node` (the exposure's), `exposure`, `modifier_node`, `modifier`, `target`;
    - `contrast` and `contrast_values`, how the exposure moves, as in `NodeEffect`;
    - `cuts`: where a number modifier is cut into its groups, () for any other;
    - `group_effects`: the Target's change across the contrast in each group of the modifier,
      by the group's name ("grade = B", "moisture above 0.43"), all from the one model;
    - `compared`: the two groups whose effects differ by the most of their difference's
      standard errors, the larger effect first;
      `difference` is the first's effect less the second's, with its `interval` at the run's
      confidence level, in `units` as in `NodeEffect`;
    - `p_value` of the one test of whether the effect changes with the modifier at all, and
      `adjusted_p_value` after Benjamini-Hochberg over every pair tried on the Target;
      `is_found` where that is no larger than the run's level allows;
    - `directions`: how many differences that test asks about at once, 1 for two groups;
    - `detectable`: the true difference between the two groups that the pair's test would find
      at least 80% of the time, were its p-value the smallest of the family's, which
      Benjamini-Hochberg holds to the strictest level, and whatever the other groups' effects;
    - `standard_error_kind`, `days`, `clustered_by` and `n`, as in `NodeEffect`;
      `adjustment`, the columns held fixed, the modifier among them;
    - `listed_with`: for a find whose modifier goes closely with a stronger find's, that
      modifier, so the two are read as one find; else "";
    - `claim`: for a find, what a Report says of it, else "";
    - `why_not_tested`: "" or why the pair wasn't tested, every figure then NaN.
    """

    graph: str
    node: str
    exposure: str
    modifier_node: str
    modifier: str
    target: str
    contrast: str = ""
    contrast_values: tuple[float, float] = (math.nan, math.nan)
    cuts: tuple[float, ...] = ()
    group_effects: dict[str, float] = field(default_factory=dict)
    compared: tuple[str, str] = ("", "")
    difference: float = math.nan
    interval: tuple[float, float] = (math.nan, math.nan)
    units: str = ""
    p_value: float = math.nan
    adjusted_p_value: float = math.nan
    is_found: bool = False
    directions: int = 1
    detectable: float = math.nan
    standard_error_kind: str = ""
    days: int | None = None
    clustered_by: ClusteredBy = BY_DAY
    n: int = 0
    adjustment: list[str] = field(default_factory=list)
    listed_with: str = ""
    claim: str = ""
    why_not_tested: str = ""


@dataclass(frozen=True, kw_only=True)
class _Pair:
    """An exposure and a modifier, each with its Node, and why the graph and the times don't
    show the modifier settled before the exposure, "" where they do."""

    node: Node
    exposure: str
    modifier_node: Node
    modifier: str
    why_not_settled: str


@dataclass(frozen=True, kw_only=True)
class _Groups:
    """A modifier's groups: each one's name, each row's place among them, the places of those
    large enough to compare, and a number's cuts (() for any other). A number's groups are its
    thirds; `numbers` then holds its values from their mean, for the steady change, else
    None."""

    names: list[str]
    places: np.ndarray
    comparable: list[int]
    cuts: tuple[float, ...] = ()
    numbers: np.ndarray | None = None


@dataclass(frozen=True, kw_only=True)
class _Bend:
    """How a number column's own effect may bend in a model: a cubic curve in the column, from
    its `centre` in steps of its `spread`, that may turn at each of `knots`, and a step at each
    of `cuts`."""

    centre: float
    spread: float
    knots: list[float]
    cuts: np.ndarray


class _Term:
    """A model's term worked out from whole columns only for the rows a fit's chunk reads, so a
    model of many terms holds its columns once and not one array a term. `work_out` takes
    the chunk's part of each of `columns`."""

    def __init__(self, work_out: Callable[..., np.ndarray], *columns: np.ndarray) -> None:
        self.work_out = work_out
        self.columns = columns

    def __len__(self) -> int:
        return len(self.columns[0])

    def __getitem__(self, rows: slice) -> np.ndarray:
        return self.work_out(*[column[rows] for column in self.columns])


@dataclass(frozen=True, kw_only=True)
class _GroupEffects:
    """The exposure's effect in each comparable group, in their order, then its steady change
    with a number modifier where there is one; and their covariance. Both are in the Target's
    units, or in percentage points."""

    effects: np.ndarray
    covariance: np.ndarray


def effect_dependences_of(table: pd.DataFrame, graphs: list[CausalGraph], *,
                          targets: list[str], day_columns: dict[str, str],
                          node_times: pd.DataFrame, level: float,
                          units_of: dict[str, str] | None = None) -> list[EffectDependence]:
    """Whether each exposure's effect on each of `targets` depends on each other column that
    was settled before the exposure, under each of `graphs`.

    - `table`, `day_columns`, `level` and `units_of` are as `node_effects_of` takes them;
    - `node_times` has a row per row of `table` and a column per Node with a time, holding when
      each Unit was at the Node (NaT where it wasn't).

    Every column of every measured Node but the Target's is asked about for each exposure. A
    column the exposure may change can't be the modifier, so the two swap: the later column's
    effect is tested by the exposure. A pair that can't be tested is kept, saying why. The pairs
    tested on a Target are one family, adjusted by Benjamini-Hochberg."""
    if units_of is None:
        units_of = {}
    pairs_under = []
    for graph in graphs:
        check_causal_graph(graph)
        pairs_under.append((graph, _pairs_of(graph, node_times)))
    dependences = []
    for target in targets:
        is_yes_no_target = is_yes_no(_target_values_of(table, target))
        units = YES_NO_UNITS if is_yes_no_target else units_of.get(target, "")
        family = []
        for graph, pairs in pairs_under:
            family += [_dependence_of(table, graph, pair, target=target, units=units,
                                      day_columns=day_columns, level=level) for pair in pairs]
        family = _with_finds_marked(family, level)
        dependences += _with_finds_listed(table, family, graphs, level)
    return dependences


def dependences_again_of(table: pd.DataFrame, graphs: list[CausalGraph],
                         earlier: list[EffectDependence], *, day_columns: dict[str, str],
                         level: float) -> list[EffectDependence]:
    """Each of `earlier`, finds that `effect_dependences_of` made on other rows, estimated again
    on `table`, such as the Confirmation part's: the same two groups, cut at the same values,
    over the same contrast, so the two differences compare. Each p-value is that one
    difference's, adjusted over the finds on the same Target, and each `claim` gives this
    estimate first and then the earlier one."""
    graph_named = {graph.version: graph for graph in graphs}
    again = []
    for find in earlier:
        graph = graph_named[find.graph]
        pair = _Pair(node=node_named(graph, find.node), exposure=find.exposure,
                     modifier_node=node_named(graph, find.modifier_node),
                     modifier=find.modifier, why_not_settled="")
        again.append(_dependence_of(table, graph, pair, target=find.target, units=find.units,
                                    day_columns=day_columns, level=level, earlier=find))
    marked = []
    for target in dict.fromkeys(find.target for find in earlier):
        marked += _with_finds_marked([each for each in again if each.target == target], level)
    finds = {_pair_key(find): find for find in earlier}
    listed = [replace(each, listed_with=finds[_pair_key(each)].listed_with) for each in marked]
    return [replace(each, claim=_dependence_claim(each, graph_named[each.graph], level,
                                                  others=_listed_under(each, listed),
                                                  earlier=finds[_pair_key(each)]))
            for each in listed]


def _pair_key(dependence: EffectDependence) -> tuple[str, str, str, str]:
    """What names one pair on one Target under one graph."""
    return (dependence.graph, dependence.exposure, dependence.modifier, dependence.target)


# --- Which pairs are tried --------------------------------------------------------------------

def _pairs_of(graph: CausalGraph, node_times: pd.DataFrame) -> list[_Pair]:
    """Each exposure of `graph` with each other column of a measured Node before the Target's,
    each pair once; and, where the exposure was settled before that column instead, the two the
    other way round."""
    columns = []
    for node in graph.nodes[:-1]:
        columns += [(node, column) for column in _measures_of(node)]
    pairs: dict[tuple[str, str], _Pair] = {}
    for node in graph.nodes[:-1]:
        for exposure in node.exposures:
            for other_node, other in columns:
                if other == exposure:
                    continue
                pair = _pair_of(graph, node_times, node, exposure, other_node, other)
                pairs[exposure, other] = pair
                swapped = _pair_of(graph, node_times, other_node, other, node, exposure)
                if pair.why_not_settled and not swapped.why_not_settled:
                    pairs.setdefault((other, exposure), swapped)
    return list(pairs.values())


def _measures_of(node: Node) -> list[str]:
    """The columns that measure `node`: all of its columns but its Unit key, so none for a
    Node that can't be measured."""
    keys = {dataset.unit_key for dataset in node.datasets}
    return [column for column in columns_of(node) if column not in keys]


def _pair_of(graph: CausalGraph, node_times: pd.DataFrame, node: Node, exposure: str,
             modifier_node: Node, modifier: str) -> _Pair:
    """The pair of `node`'s column `exposure` and `modifier_node`'s column `modifier`."""
    pair = _Pair(node=node, exposure=exposure, modifier_node=modifier_node, modifier=modifier,
                 why_not_settled="")
    return replace(pair, why_not_settled=_why_not_settled(graph, node_times, pair))


def _why_not_settled(graph: CausalGraph, node_times: pd.DataFrame, pair: _Pair) -> str:
    """Why nothing shows that the modifier was settled before the exposure, "" where something
    does: at one Node, that it is marked as recorded before the exposure; at two, an arrow's
    path to the exposure that the times don't contradict, or, with no path either way, its time
    coming first."""
    node, modifier_node = pair.node, pair.modifier_node
    exposure = column_text(graph, pair.exposure)
    modifier = column_text(graph, pair.modifier)
    if modifier_node.name == node.name:
        marked = node.recorded_before_exposure
        if pair.modifier in marked and pair.exposure not in marked:
            return ""
        return (f'both are at "{node.name}", and {graph.version} doesn\'t mark {modifier} as '
                f"recorded before {exposure}, so {exposure} may have changed it.")
    if comes_before(graph, node.name, modifier_node.name):
        return (f"{exposure} comes before {modifier} in {graph.version} and may change it, so "
                f"comparing Units by {modifier} could show a difference that isn't there.")
    return _why_not_by_times(graph, node_times, pair)


def _why_not_by_times(graph: CausalGraph, node_times: pd.DataFrame, pair: _Pair) -> str:
    """`_why_not_settled` for a modifier at another Node, which the exposure's doesn't lead
    to: "" where an arrow's path orders the two and the times don't contradict it, or where no
    path does and the times put the modifier first."""
    node, modifier_node = pair.node, pair.modifier_node
    exposure = column_text(graph, pair.exposure)
    modifier = column_text(graph, pair.modifier)
    timed = units_by_order(node_times, modifier_node.name, node.name)
    if comes_before(graph, modifier_node.name, node.name):
        if timed is None or timed[1] <= SHARE_AGAINST_WARNED * timed[2]:
            return ""
        return (f"{graph.version} draws {modifier} before {exposure}, but "
                f"{number_text(timed[1])} of the {number_text(timed[2])} Units with both times "
                f'were at "{modifier_node.name}" after "{node.name}". {TIMES_AGAINST_ARROW}')
    undrawn = f"{graph.version} draws no path between {modifier} and {exposure}, "
    if timed is None:
        return f"{undrawn}and they have no times that say which came first."
    if timed[2] - timed[0] > SHARE_AGAINST_WARNED * timed[2]:
        return (f"{undrawn}and {modifier} came first for only {number_text(timed[0])} of the "
                f"{number_text(timed[2])} Units with both times.")
    return ""


def units_by_order(node_times: pd.DataFrame, first: str, second: str
                    ) -> tuple[int, int, int] | None:
    """How many Units were at the Node `first` before the Node `second`, how many after it by
    more than clocks disagree, and how many have both times; None where none has. Where either
    Node's times are only dates, the order within a day isn't known, so days are compared."""
    if first not in node_times or second not in node_times:
        return None
    first_times, second_times = (node_times[name].to_numpy() for name in (first, second))
    both = ~np.isnat(first_times) & ~np.isnat(second_times)
    if not both.any():
        return None
    first_times, second_times = first_times[both], second_times[both]
    if holds_only_dates(first_times) or holds_only_dates(second_times):
        first_times = first_times.astype("datetime64[D]")
        second_times = second_times.astype("datetime64[D]")
    late = first_times - second_times > EDGE_TOLERANCE.to_timedelta64()
    return int((first_times < second_times).sum()), int(late.sum()), int(both.sum())


# --- One pair ---------------------------------------------------------------------------------

def _dependence_of(table: pd.DataFrame, graph: CausalGraph, pair: _Pair, *, target: str,
                   units: str, day_columns: dict[str, str], level: float,
                   earlier: EffectDependence | None = None) -> EffectDependence:
    """`pair` tested on `target` under `graph`, or why it wasn't. `earlier` is the same pair's
    find on other rows, whose contrast and two groups are then used again."""
    untested = EffectDependence(graph=graph.version, node=pair.node.name,
                                exposure=pair.exposure, modifier_node=pair.modifier_node.name,
                                modifier=pair.modifier, target=target, units=units)
    why = pair.why_not_settled
    if not why:
        try:
            return _tested_dependence_of(table, graph, untested, day_columns, level, earlier)
        except Refused as refusal:
            why = str(refusal)
    exposure, modifier = (column_text(graph, column)
                          for column in (pair.exposure, pair.modifier))
    return replace(untested,
                   why_not_tested=f"{exposure}'s effect wasn't split by {modifier}: {why}")


def _tested_dependence_of(table: pd.DataFrame, graph: CausalGraph, untested: EffectDependence,
                          day_columns: dict[str, str], level: float,
                          earlier: EffectDependence | None) -> EffectDependence:
    """`untested` with what its one model gives: each group's effect, the difference between
    two of them and the test of whether the effect changes with the modifier at all."""
    exposure, modifier = untested.exposure, untested.modifier
    adjustment = adjustment_set_with(graph, untested.node, exposure, untested.modifier_node,
                                     modifier)
    if adjustment.why_not_estimable is not None:
        refuse(adjustment.why_not_estimable)
    earlier_contrast = None if earlier is None else earlier.contrast_values
    model = _model_of(table, untested.target, exposure, adjustment.columns,
                      _clusters_of(graph, adjustment, day_columns), earlier_contrast, level,
                      graph)
    _check_can_depend(model, untested)
    groups = _groups_of(model, modifier, earlier)
    fit = _dependence_fit_of(model, modifier, groups)
    by_group = _group_effects_of(fit, model, modifier, groups)
    names = [groups.names[place] for place in groups.comparable]
    if earlier is None:
        first, second = _furthest_apart(by_group, len(names))
    else:
        first, second = (names.index(name) for name in earlier.compared)
    contrast = np.zeros(len(by_group.effects))
    contrast[first], contrast[second] = 1.0, -1.0
    difference = float(contrast @ by_group.effects)
    standard_error = math.sqrt(contrast @ by_group.covariance @ contrast)
    distribution = stats.norm if fit.t_df is None else stats.t(fit.t_df)
    reach = float(distribution.ppf(interval_ends_of(level)[1])) * standard_error
    tests = _contrasts_of(len(names), len(by_group.effects))
    if earlier is not None:
        tests = contrast[np.newaxis]
    p_value, directions = _joint_test_of(
        tests @ by_group.effects, tests @ by_group.covariance @ tests.T, fit.t_df)
    claim_wording = _dependence_wording(graph, untested,
                                        is_earlier_contrast=earlier is not None)
    return replace(
        untested, contrast=_contrast_text(model, claim_wording), contrast_values=model.contrast,
        cuts=groups.cuts, group_effects=dict(zip(names, by_group.effects.tolist())),
        compared=(names[first], names[second]), difference=difference,
        interval=(difference - reach, difference + reach),
        p_value=p_value, directions=directions,
        standard_error_kind=fit.standard_error_kind, days=fit.clusters,
        clustered_by=model.clustered_by, n=fit.rows_used,
        adjustment=list(adjustment.columns))


def _dependence_wording(graph: CausalGraph, dependence: EffectDependence, *,
                        is_earlier_contrast: bool) -> _Wording:
    """What sets the words on how `dependence`'s exposure moves apart, as an effect's."""
    node = node_named(graph, dependence.node)
    return _Wording(drawn=graph, event_column=event_column_named(graph, dependence.exposure),
                    is_keyless_exposure=_is_keyless(node),
                    is_earlier_contrast=is_earlier_contrast,
                    reaches_target=comes_before(graph, node.name, graph.nodes[-1].name),
                    has_unmatched_units=False)


def _check_can_depend(model: _Model, untested: EffectDependence) -> None:
    """Refuse a pair whose exposure is a category, whose Target or modifier takes one value, or
    whose standard errors rest on too few days to test many pairs by."""
    if model.exposure in model.levels:
        refuse(f"{model.exposure} is a category, and this test needs an exposure that is a "
               "number or yes/no. Where the run names Segments, its levels are "
               "compared within each one instead.")
    for name, values in ((untested.target, model.target),
                         (untested.modifier, model.predictors[untested.modifier])):
        if len(values) == 0 or np.ptp(values) == 0:
            refuse(f"{name} takes one value on every Unit the model can use.")
    if model.days is not None and len(np.unique(model.days)) < FEWEST_DAYS:
        refuse(f"these Units rest on fewer than {model.clustered_by.counted(FEWEST_DAYS)}, "
               f"too few for standard errors clustered by {model.clustered_by.noun}.")


# --- A modifier's groups ----------------------------------------------------------------------

def _groups_of(model: _Model, modifier: str, earlier: EffectDependence | None) -> _Groups:
    """The groups `modifier`'s rows fall in: a category's levels, yes and no, or a number's
    thirds, cut where `earlier` cut them if given. Refuses fewer than two groups of
    FEWEST_IN_A_GROUP Units, or one of `earlier`'s two with fewer."""
    values = model.predictors[modifier]
    cuts: tuple[float, ...] = ()
    numbers = None
    if modifier in model.levels:
        compared = () if earlier is None else earlier.compared
        names, places = _level_groups_of(values, [f"{modifier} = {name}"
                                                  for name in model.levels[modifier]], compared)
    elif is_yes_no(values):
        names, places = [f"{modifier} = no", f"{modifier} = yes"], values.astype(np.int8)
    else:
        cuts = _third_cuts_of(values) if earlier is None else earlier.cuts
        names = _third_names(modifier, cuts)
        places = np.searchsorted(cuts, values).astype(np.int8)
        numbers = (values - values.mean()) / values.std()
    sizes = np.bincount(places, minlength=len(names))
    other = f"{modifier} = {OTHER_LEVEL}"
    comparable = [place for place, name in enumerate(names)
                  if sizes[place] >= FEWEST_IN_A_GROUP and name != other]
    held = {names[place] for place in comparable}
    if len(comparable) < 2 or (earlier is not None and not held.issuperset(earlier.compared)):
        refuse(f"too few groups of {modifier} have the {FEWEST_IN_A_GROUP} Units or more that "
               "comparing them needs.")
    return _Groups(names=names, places=places, comparable=comparable, cuts=cuts,
                   numbers=numbers)


def _level_groups_of(codes: np.ndarray, names: list[str], kept_first: tuple[str, ...]
                     ) -> tuple[list[str], np.ndarray]:
    """A category's levels as groups: each level that has rows, or, past LEVELS_SHOWN of them,
    `kept_first` and then those with the most rows, the rest as one group, "Other"."""
    sizes = np.bincount(codes, minlength=len(names))
    order = sorted(np.flatnonzero(sizes).tolist(),
                   key=lambda code: (names[code] not in kept_first, -sizes[code]))
    if len(order) <= LEVELS_SHOWN:
        kept = sorted(order)
    else:
        kept = sorted(order[:LEVELS_KEPT])
    place_of = np.full(len(names), len(kept), dtype=np.int8)
    place_of[kept] = np.arange(len(kept))
    shown = [names[code] for code in kept]
    if len(order) > len(kept):
        shown.append(f"{names[0].split(' = ')[0]} = {OTHER_LEVEL}")
    return shown, place_of[codes]


def _third_cuts_of(values: np.ndarray) -> tuple[float, ...]:
    """Where a number is cut into thirds, a value on a cut falling below it. A number with many
    ties has fewer groups; where the most common value would leave only one, it is cut just
    below that value."""
    cuts = np.unique(exact_quantiles(values, [1 / 3, 2 / 3]))
    cuts = cuts[cuts < values.max()]
    if not len(cuts):
        cuts = np.array([values[values < values.max()].max()])
    return tuple(cuts.tolist())


def _third_names(modifier: str, cuts: tuple[float, ...]) -> list[str]:
    """The names of a number's groups, such as "moisture up to 4.1", "moisture above 4.1, up to
    5.2" and "moisture above 5.2"."""
    ends = [number_text(cut) for cut in cuts]
    between = [f"{modifier} above {low}, up to {high}" for low, high in zip(ends, ends[1:])]
    return [f"{modifier} up to {ends[0]}", *between, f"{modifier} above {ends[-1]}"]


# --- The model of one pair --------------------------------------------------------------------

def _dependence_fit_of(model: _Model, modifier: str, groups: _Groups) -> StreamedFit:
    """The pair's one model: every number column's own effect free to bend, and the exposure
    times the modifier, steadily for a number and group by group. Refuses a model that can't
    tell the exposure, or its change with the modifier, from what is held fixed."""
    terms, levels = _dependence_terms(model, modifier, groups, None)
    kinds = {"generated": frozenset(terms), "levels": levels, "level": model.level,
             "clusters": model.days}
    if is_yes_no(model.target):
        fit = glm_fit(LOGIT, model.target, terms, **kinds,
                      standard_errors="HC0" if model.days is None else "clustered")
    else:
        fit = ols_fit(model.target, terms, **kinds,
                      standard_errors="HC3" if model.days is None else "clustered")
    if _own_term(model.exposure) in fit.aliased_terms:
        refuse(f"{model.exposure} is a combination of the columns held fixed, so the model "
               "can't tell them apart.")
    if np.isnan(fit.covariance[0, 0]):
        refuse("one of the model's coefficients rests on a single Unit, so its standard errors "
               "can't be worked out.")
    return fit


def _dependence_terms(model: _Model, modifier: str, groups: _Groups, moved_to: float | None
                      ) -> tuple[dict[str, np.ndarray | _Term], dict[str, list[str]]]:
    """The terms of a pair's model, with the levels of those that are categories. The exposure
    and its products come last, so a term that repeats what is held fixed is the one a fit
    drops. With `moved_to`, the exposure takes that value on every row."""
    steps_cut_on = np.ones(len(model.target), dtype=bool)
    if is_yes_no(model.target):
        # Steps cut on the rarer answer's Units, so no step holds only the other answer, which
        # a Logit can't fit.
        steps_cut_on = model.target == float(model.target.mean() < 0.5)
    terms: dict[str, np.ndarray | _Term] = {}
    levels: dict[str, list[str]] = {}
    held = [column for column in model.predictors if column != model.exposure]
    for column in [*held, model.exposure]:
        values = model.predictors[column]
        if column in model.levels:
            terms[_own_term(column)] = values
            levels[_own_term(column)] = model.levels[column]
            continue
        bend = None if is_yes_no(values) else _bend_of(values, values[steps_cut_on])
        if column == model.exposure and moved_to is not None:
            values = np.broadcast_to(moved_to, len(values))
        _add_own_effect(terms, levels, column, values, bend)
    exposure = model.predictors[model.exposure]
    centre, spread = float(exposure.mean()), float(exposure.std())
    if moved_to is not None:
        exposure = np.broadcast_to(moved_to, len(exposure))
    if groups.numbers is not None:
        terms["steady change"] = _Term(partial(_steady_product, centre, spread), exposure,
                                       groups.numbers)
    for place in range(1, len(groups.names)):
        terms[f"change in group {place}"] = _Term(
            partial(_group_product, centre, spread, place), exposure, groups.places)
    return terms, levels


def _own_term(column: str) -> str:
    """The name of the straight (or only) term of `column`'s own effect."""
    return f"own effect of {column}"


def _bend_of(values: np.ndarray, cut_from: np.ndarray) -> _Bend:
    """Where a number column's own effect may bend: its curve at the column's quartiles, and
    its steps at the tenths of `cut_from`."""
    tenths = [tenth / 10 for tenth in range(1, 10)]
    spread = float(values.std())
    if spread == 0:
        spread = 1.0
    return _Bend(centre=float(values.mean()), spread=spread,
                 knots=np.unique(exact_quantiles(values, [0.25, 0.5, 0.75])).tolist(),
                 cuts=np.unique(exact_quantiles(cut_from, tenths)))


def _add_own_effect(terms: dict[str, np.ndarray | _Term], levels: dict[str, list[str]],
                    column: str, values: np.ndarray, bend: _Bend | None) -> None:
    """Add `column`'s own effect to `terms`: its curve and steps, or, where `bend` is None, the
    column itself."""
    own = _own_term(column)
    if bend is None:
        terms[own] = values
        return
    terms[own] = _Term(partial(_curve_part, bend.centre, bend.spread, 1), values)
    for power in (2, 3):
        terms[f"{own}, power {power}"] = _Term(
            partial(_curve_part, bend.centre, bend.spread, power), values)
    for number, knot in enumerate(bend.knots):
        terms[f"{own}, turn {number}"] = _Term(partial(_turn_part, knot, bend.spread), values)
    steps = f"{own}, step"
    terms[steps] = np.searchsorted(bend.cuts, values).astype(np.int8)
    levels[steps] = [str(number) for number in range(len(bend.cuts) + 1)]


def _curve_part(centre: float, spread: float, power: int, values: np.ndarray) -> np.ndarray:
    """One power of a curve in `values`, measured from `centre` in steps of `spread`."""
    return ((values - centre) / spread) ** power


def _turn_part(knot: float, spread: float, values: np.ndarray) -> np.ndarray:
    """The cube of how far past `knot` each value is, 0 before it: what lets a cubic curve turn
    there."""
    return np.clip((values - knot) / spread, 0.0, None) ** 3


def _steady_product(centre: float, spread: float, exposure: np.ndarray,
                    numbers: np.ndarray) -> np.ndarray:
    """The exposure times a number modifier: how its effect changes steadily with it."""
    return (exposure - centre) / spread * numbers


def _group_product(centre: float, spread: float, place: int, exposure: np.ndarray,
                   places: np.ndarray) -> np.ndarray:
    """The exposure within the modifier's group `place`, 0 in the others."""
    return (exposure - centre) / spread * (places == place)


def _group_effects_of(fit: StreamedFit, model: _Model, modifier: str,
                      groups: _Groups) -> _GroupEffects:
    """The Target's predicted change as the exposure moves across the contrast, taken over each
    comparable group's Units, and its steady change with a number modifier (the slope of the
    Units' own changes on it), with their covariance by the delta method. A Unit's change is
    read on the Target's own scale, so a yes/no Target's is in percentage points."""
    low_value, high_value = model.contrast
    low, levels = _dependence_terms(model, modifier, groups, low_value)
    high, _ = _dependence_terms(model, modifier, groups, high_value)
    sizes = np.bincount(groups.places, minlength=len(groups.names))[groups.comparable]
    effects_count = len(groups.comparable) + (groups.numbers is not None)
    effects = np.zeros(effects_count)
    gradients = np.zeros((effects_count, len(fit.terms)))
    start = 0
    for low_design, high_design in zip(design_chunks(model.target, low, levels=levels),
                                       design_chunks(model.target, high, levels=levels)):
        part = slice(start, start + len(low_design))
        weights = (groups.places[part] == np.array(groups.comparable)[:, np.newaxis]
                   ) / sizes[:, np.newaxis]
        if groups.numbers is not None:
            weights = np.vstack([weights, groups.numbers[part] / len(model.target)])
        low_values, low_slopes = _predicted_with_slopes(fit, low_design)
        high_values, high_slopes = _predicted_with_slopes(fit, high_design)
        effects += weights @ (high_values - low_values)
        gradients += (weights * high_slopes) @ high_design - (weights * low_slopes) @ low_design
        start = part.stop
    # A term the fit dropped has a coefficient of 0 and no covariance.
    covariance = gradients @ np.nan_to_num(fit.covariance) @ gradients.T
    scale = 100.0 if fit.model == LOGIT else 1.0
    return _GroupEffects(effects=scale * effects, covariance=scale ** 2 * covariance)


def _predicted_with_slopes(fit: StreamedFit, design: np.ndarray
                           ) -> tuple[np.ndarray, np.ndarray]:
    """What `fit` predicts for each row of `design`, a share for a Logit, and how fast that
    moves with the row's terms added up."""
    linear = design @ fit.coefficients
    if fit.model != LOGIT:
        return linear, np.ones(len(linear))
    chances = special.expit(linear)
    return chances, chances * (1.0 - chances)


def _contrasts_of(groups_count: int, effects_count: int) -> np.ndarray:
    """What is 0 where the effect doesn't change with the modifier: each group's effect less
    the first's, then the steady change where there is one, a row each."""
    contrasts = np.eye(effects_count)[1:]
    contrasts[:groups_count - 1, 0] = -1.0
    return contrasts


def _furthest_apart(by_group: _GroupEffects, groups_count: int) -> tuple[int, int]:
    """The two of the first `groups_count` effects that differ by the most of their
    difference's standard errors, the larger effect first."""
    effects = by_group.effects[:groups_count]
    variances = np.diag(by_group.covariance)[:groups_count]
    differences = effects[:, np.newaxis] - effects
    spreads = (variances[:, np.newaxis] + variances
               - 2.0 * by_group.covariance[:groups_count, :groups_count])
    np.fill_diagonal(spreads, 1.0)
    if (spreads <= 0).any():
        refuse("the model can't tell its groups' effects apart.")
    first, second = np.unravel_index(np.argmax(differences / np.sqrt(spreads)),
                                     differences.shape)
    if first == second:
        return 0, 1
    return int(first), int(second)


def _joint_test_of(estimates: np.ndarray, covariance: np.ndarray,
                   t_df: int | None) -> tuple[float, int]:
    """The p-value of one test that every one of `estimates` is 0 (Wald's), from the F
    distribution with `t_df` degrees of freedom below, or the chi-square where it is None; and
    how many directions it counts. A direction the model leaves no spread in, such as a dropped
    term's, isn't counted."""
    spreads = np.sqrt(np.diag(covariance))
    varies = spreads > 0
    if not varies.any():
        refuse("with the other columns held fixed, the model can't tell whether the exposure's "
               "effect depends on this column.")
    scaled = estimates[varies] / spreads[varies]
    sizes, directions = np.linalg.eigh(covariance[np.ix_(varies, varies)]
                                       / np.outer(spreads[varies], spreads[varies]))
    counted = sizes > NO_SPREAD_SHARE * sizes.max()
    statistic = float(np.sum((directions[:, counted].T @ scaled) ** 2 / sizes[counted]))
    degrees = int(counted.sum())
    if t_df is None:
        return float(stats.chi2.sf(statistic, degrees)), degrees
    return float(stats.f.sf(statistic / degrees, degrees, t_df)), degrees


# --- The finds, and what is said of them ------------------------------------------------------

def _with_finds_marked(family: list[EffectDependence], level: float) -> list[EffectDependence]:
    """`family`, in its order, each tested pair with its adjusted p-value over the family,
    whether it is found, and the difference it could have detected at the hardest bar the
    family sets, its smallest p-value's."""
    tested = [each for each in family if not each.why_not_tested]
    adjusted = iter(benjamini_hochberg_adjusted([each.p_value for each in tested]))
    bar = significance_level_of(level)
    marked = []
    for each in family:
        if not each.why_not_tested:
            adjusted_p_value = next(adjusted)
            each = replace(each, adjusted_p_value=adjusted_p_value,
                           is_found=adjusted_p_value <= bar,
                           detectable=detectable_difference_of(
                               _half_width_of(each.interval), level=level, days=each.days,
                               judged_at=bar / len(tested), directions=each.directions))
        marked.append(each)
    return marked


def change_from_earlier_of(again: EffectDependence, earlier: EffectDependence,
                           level: float) -> tuple[float, tuple[float, float]]:
    """A find's difference made `again` less the `earlier` one, with the interval at confidence
    `level` of that change (`difference_from_earlier_of`); NaN where it wasn't made again."""
    return difference_from_earlier_of(
        again.difference, again.interval, again.days, earlier_estimate=earlier.difference,
        earlier_interval=earlier.interval, earlier_days=earlier.days, level=level)


def _with_finds_listed(table: pd.DataFrame, family: list[EffectDependence],
                       graphs: list[CausalGraph], level: float) -> list[EffectDependence]:
    """`family` with each find's claim, and each find whose modifier goes closely with a
    stronger find's, for the same exposure under the same graph, listed with that one."""
    finds = sorted([each for each in family if each.is_found],
                   key=lambda each: (each.p_value, -abs(each.difference)))
    leads: list[EffectDependence] = []
    listed_with = {}
    for find in finds:
        for lead in leads:
            if ((lead.graph, lead.exposure) == (find.graph, find.exposure)
                    and _go_together(table, lead, find)):
                listed_with[_pair_key(find)] = lead.modifier
                break
        else:
            leads.append(find)
    graph_named = {graph.version: graph for graph in graphs}
    listed = [replace(each, listed_with=listed_with.get(_pair_key(each), ""))
              for each in family]
    return [replace(each, claim=_dependence_claim(each, graph_named[each.graph], level,
                                                  others=_listed_under(each, listed)))
            if each.is_found else each for each in listed]


def _listed_under(lead: EffectDependence, family: list[EffectDependence]) -> list[str]:
    """The modifiers of the finds of `family` listed with `lead`, on its Target."""
    return [each.modifier for each in family
            if (each.graph, each.exposure, each.target, each.listed_with)
            == (lead.graph, lead.exposure, lead.target, lead.modifier)]


def _go_together(table: pd.DataFrame, lead: EffectDependence, find: EffectDependence) -> bool:
    """Whether two finds' modifiers go closely together: whether some score of one's groups and
    some score of the other's correlate by CLOSE_CORRELATION or more (their first canonical
    correlation, read off the table of Units in each pair of groups)."""
    first, second = (_group_places_of(table, each) for each in (lead, find))
    both = (first >= 0) & (second >= 0)
    width = int(second.max()) + 1
    counts = np.bincount(first[both] * width + second[both],
                         minlength=(int(first.max()) + 1) * width).reshape(-1, width)
    counts = counts[counts.sum(axis=1) > 0][:, counts.sum(axis=0) > 0]
    expected = np.outer(counts.sum(axis=1), counts.sum(axis=0))
    correlations = np.linalg.svd(counts / np.sqrt(expected), compute_uv=False)
    return len(correlations) > 1 and bool(correlations[1] >= CLOSE_CORRELATION)


def _group_places_of(table: pd.DataFrame, dependence: EffectDependence) -> np.ndarray:
    """Each row's group of `dependence`'s modifier: a number's by its cuts, else its value, -1
    where it is missing."""
    values, levels = _column_of(table, dependence.modifier)
    if levels is not None:
        return values
    places = values
    if dependence.cuts:
        places = np.searchsorted(dependence.cuts, values)
    return np.where(np.isnan(values), -1, places).astype(np.int64)


def _dependence_claim(dependence: EffectDependence, graph: CausalGraph, level: float, *,
                      others: list[str], earlier: EffectDependence | None = None) -> str:
    """What a Report says of a find: the two groups' effects and the difference between them,
    inside "If the drawn graph is right and complete, …"; then, for one made again on the
    Confirmation part, the `earlier` difference and whether the two are consistent, by the rule
    the effects themselves are read by; what it doesn't say; and any modifiers in `others` that
    go with this one. What a find asks of the graph is `steps_effects`' to say."""
    modifier = column_text(graph, dependence.modifier)
    sentences = []
    if dependence.why_not_tested:
        sentences.append("It couldn't be estimated again on the Confirmation part: "
                         f"{dependence.why_not_tested}")
    else:
        part = "" if earlier is None else "on the Confirmation part, "
        sentences.append(_difference_sentence(dependence, graph, level, part))
    if earlier is not None:
        if not dependence.why_not_tested and holds_zero(dependence.interval):
            sentences.append("That interval holds 0, so the Confirmation part alone doesn't "
                             "show the difference.")
        amount = difference_text(earlier.difference, earlier.interval, level=level,
                                 units=earlier.units)
        first, second = earlier.compared
        sentences.append("On the Training and Validation parts, where it was found, the change "
                         f"with {first} minus the change with {second} was {amount}.")
        if not dependence.why_not_tested:
            change, interval = change_from_earlier_of(dependence, earlier, level)
            sentences.append(verdict_sentence_of(dependence.difference, change, interval,
                                                 level=level, units=earlier.units))
    sentences.append(f"This doesn't say that changing {modifier} would change these figures: "
                     f"{modifier} may only go with something else that does.")
    if others:
        sentences.append(f"Listed with {modifier} as one find, since they go closely "
                         f"together: {joined_as_list(others)}.")
    if dependence.listed_with:
        sentences.append(f"{modifier} goes closely with {dependence.listed_with}, a stronger "
                         "find, so the two are listed as one.")
    return " ".join(sentences)


def _difference_sentence(dependence: EffectDependence, graph: CausalGraph, level: float,
                         part: str) -> str:
    """The sentence giving the two groups' effects and their difference, then how the exposure
    moves and what is held fixed, `part` saying which part of the Split it was read on, "" for
    none. Under a graph with no path from the exposure to the Target, it says the difference is
    a check of the graph."""
    claim_wording = _dependence_wording(graph, dependence, is_earlier_contrast=bool(part))
    target = dependence.target
    if dependence.units == YES_NO_UNITS:
        target = f"the share of Units where {target} is yes"
    first, second = dependence.compared
    decimals = decimals_for(dependence.interval)
    effects = [number_text(dependence.group_effects[name], decimals=decimals)
               for name in dependence.compared]
    units = f" {dependence.units}" if dependence.units else ""
    amount = estimate_text(dependence.difference, dependence.interval, n=dependence.n,
                           level=level, units=dependence.units, days=dependence.days,
                           clustered_by=dependence.clustered_by)
    changes = (f"{target} changes by {effects[0]}{units} with {first} and by "
               f"{effects[1]}{units} with {second}, a difference of {amount}, "
               f"{_dependence_moved_text(dependence, claim_wording)}, with the columns the "
               "graph calls for held fixed")
    if not claim_wording.reaches_target:
        changes = (f'{target} stays as it is whatever {dependence.exposure} is, since '
                   f'{graph.version} draws no path from "{dependence.node}" to the Target; as '
                   f"a check of that graph, {changes}")
    return graph_conditional_sentence(f"{part}{changes}")


def _dependence_moved_text(dependence: EffectDependence, claim_wording: _Wording) -> str:
    """How `dependence`'s exposure moves, after what it changes: "as temperature goes from 195
    to 209, its 25th to 75th percentile"."""
    if claim_wording.event_column is not None:
        return f"with {event_step_text(claim_wording.event_column)}"
    when = "as"
    if claim_wording.is_keyless_exposure:
        when = "between days as"
    if dependence.contrast == YES_NO_CONTRAST:
        return f"{when} {dependence.exposure} goes from no to yes"
    low, high = dependence.contrast_values
    percentiles = PERCENTILES_TEXT
    if claim_wording.is_earlier_contrast:
        percentiles += " on the Training and Validation parts"
    return (f"{when} {dependence.exposure} goes from {number_text(low)} to "
            f"{number_text(high)}, {percentiles}")


def dependences_table_of(dependences: list[EffectDependence]) -> pd.DataFrame:
    """One row per pair: what was tried, each of the two groups compared with its effect, every
    group's effect in words, the difference with its interval, the p-values, whether it was
    found, what could have been detected, what was held fixed, and, where the pair wasn't
    tested, why (`note`)."""
    rows = []
    for each in dependences:
        effects = [each.group_effects.get(name, math.nan) for name in each.compared]
        cuts = [*each.cuts, math.nan, math.nan]
        rows.append({
            "graph": each.graph, "node": each.node, "exposure": each.exposure,
            "modifier_node": each.modifier_node, "modifier": each.modifier,
            "target": each.target, "contrast": each.contrast,
            "contrast_low": each.contrast_values[0], "contrast_high": each.contrast_values[1],
            "cut_low": cuts[0], "cut_high": cuts[1],
            "group": each.compared[0], "effect_in_group": effects[0],
            "other_group": each.compared[1], "effect_in_other_group": effects[1],
            "every_group": "; ".join(f"{name}: {number_text(effect)}"
                                     for name, effect in each.group_effects.items()),
            "difference": each.difference, "low": each.interval[0], "high": each.interval[1],
            "units": each.units, "n": each.n, "p_value": each.p_value,
            "adjusted_p_value": each.adjusted_p_value, "found": each.is_found,
            "detectable": each.detectable, "standard_error_kind": each.standard_error_kind,
            "days": each.days, "held_fixed": ", ".join(each.adjustment),
            "listed_with": each.listed_with, "claim": each.claim, "note": each.why_not_tested})
    return pd.DataFrame(rows, columns=DEPENDENCE_COLUMNS)


def dependences_found_in(table: pd.DataFrame) -> list[EffectDependence]:
    """The finds of a table `dependences_table_of` made, with what estimating them again on
    other rows needs and what a claim says of them."""
    finds = []
    for row in table[table["found"].astype(bool)].to_dict("records"):
        clustered = row["standard_error_kind"] == "clustered"
        finds.append(EffectDependence(
            graph=row["graph"], node=row["node"], exposure=row["exposure"],
            modifier_node=row["modifier_node"], modifier=row["modifier"], target=row["target"],
            contrast_values=(float(row["contrast_low"]), float(row["contrast_high"])),
            cuts=tuple(float(row[name]) for name in ("cut_low", "cut_high")
                       if not math.isnan(row[name])),
            compared=(row["group"], row["other_group"]), difference=float(row["difference"]),
            interval=(float(row["low"]), float(row["high"])), units=row["units"],
            days=int(row["days"]) if clustered else None, n=int(row["n"]), is_found=True,
            listed_with=row["listed_with"]))
    return finds
