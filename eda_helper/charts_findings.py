"""The Toolbox's own SVG graphs of findings, drawn in Python so a Report reads with scripts off,
as the graphs of distributions are (`charts_distributions`):

- **Dots with intervals, never bars**, so no finding is washed out by its mean alone: the
  Segments' gaps (`segment_gaps_chart`), each model's error spread on the part scored
  (`model_errors_chart`), each Node's effect under each Causal graph side by side
  (`effects_chart`, in business units) and the effect sizes of each Predictor
  (`effect_sizes_chart`). Each dot is an estimate and its line an interval at the run's
  confidence level. Each Predictor's population stability index in each later part
  (`stability_index_chart`) is drawn as dots too, with no line, as a PSI has no interval.
- **Calibration curves** for a yes/no Target's models (`calibration_chart`), or from a
  run's Data packet, with a second curve after repair where available
  (`calibration_curve_chart`).
- **Control charts** with their limits and the points beyond them (`control_chart`):
  unusual against the process's own spread, never a defect.
- **The Periods' timeline strip** and **the week-by-week distance heatmap**
  (`period_timeline_chart`, `distance_heatmap_chart`).
- **A weekly line**: a measure's mean in each week from Monday, or, where each row already
  holds one week's value, that value (a week's sum, mean or count), one line for each level
  of a group (`weekly_line_chart`).
- **The Causal graph** in the Dashboard's layout, Nodes left to right in time order, each
  carrying its findings (`causal_graph_chart`), with the page module's graph CSS.
- **The undirected graph** in the same layout, its edge widths showing the strengths of
  the adjusted relationships between number columns (`undirected_graph_chart`).

Each function takes a `charts_distributions.DrawnFor`, what the graph is drawn for, and
returns a `charts_distributions.Chart`: its Artifact (id, title in "Y by X" form, caption,
n, the table it draws for the Data packet's CSV file, and its SVG), the method its caption
states, the HTML table of its data for the figure's closed section, the CSS pieces its
classes name, its axis titles, series and legend, and its Source line. A page takes `CSS`,
every piece once, after the page module's; `FRAME_CSS` is in `charts_distributions.CSS`
too, so a page showing both files' graphs takes it once. Shown in a figure:

    page.figure(chart.artifact, page.escaped_text(chart.method), packet_files,
                chart.data_table, chart.source_line)

A graph that sums its rows up (the dots, the timeline, the heatmap) leaves none out of what
it was given, so its Source line says 0 left out; the Causal graph draws no rows.

What every graph keeps, as the graphs of distributions do: marks where the data puts them (a
position is a straight-line map of its value); its sizes stated; readable without colour or a
mouse (`role="img"` named by its figure's caption, a data table, a native
tooltip on every dot, point, Period, cell shade and Node); and the page rules (colours only
through the page module's tokens, by class; no `style=`; every text from the data escaped by
`page.escaped_text`; nothing loaded from outside).

The frame every graph is drawn in (its text, axes, ticks, labels and numbers) is
`charts_distributions`'s, imported from there so the two files draw alike.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import stats

from .artifacts import packet_path_of
from .cache import exact_quantiles
from .charts_distributions import (
    CHARACTER_WIDTH,
    FRAME_CSS,
    SCALE_STEPS,
    SIDE_TITLE_ROOM,
    SIDE_TITLE_X,
    WIDTH,
    Chart,
    DrawnFor,
    axis_title_of,
    in_units_of,
    px,
    cut_text,
    Frame,
    label_width,
    left_out_sentence,
    legend_marks,
    line_mark,
    nice_range,
    no_values_chart,
    row_label,
    side_title,
    source_line_of,
    svg_start,
    text_mark,
    x_axis,
    x_grid,
    x_of,
    y_axis,
    y_of,
    scale_class_of,
)
from .effect_sizes import Effect
from .graph import AttachedDataset, CausalGraph, Node
from .drift import DRIFT_BINS, STABILITY_INDEX_BOUNDS
from .graphical_models import VISIBLE_PARTIAL_CORRELATION
from . import page
from .page import CAUSAL_GRAPH_CSS, escaped_text
from .period_search import MISSING_DAY, TimelinePeriods, TimeTable, days_of, mondays_of
from .paths import PACKET_FOLDER
from .records import ArtifactData, UndirectedEdge
from .segments import FLOOR_ROWS, FLOOR_UNITS
from .text import number_text
from .suite_control_charts import (
    LIMIT_SIGMAS,
    RUN_RULES,
    UNUSUAL,
    ChartPanel,
    ControlChart,
)
from .wording import (joined_as_list, count_of, graph_conditional_sentence, inside_sentence,
                      level_words, sentence_start)

# The most Predictors the stability graph draws, those with the largest PSI.
MOST_PREDICTORS_DRAWN = 30
# A dots graph's row, in px, and the least width of one measure's column of rows.
DOT_ROW_HEIGHT = 22
LEAST_PANEL_WIDTH = 150
# The space between two columns of a dots graph, in px.
PANEL_GAP = 24
# The axis title up the side of the effects graph, whose rows are each Node's exposures.
EXPOSURE_AXIS = "exposure at its Node"
# A calibration curve cuts a model's rows into this many bins of about equal rows, and draws
# each model's panel this many px square.
CALIBRATION_BINS = 10
CALIBRATION_SIDE = 200
# A control chart's panel, in px high, and half a flagged point's diamond, in px.
CONTROL_PANEL_HEIGHT = 150
DIAMOND_HALF = 5
# The control charts whose points are in the column's own units, so their axes say its units,
# and the axis title under every control chart.
MEASURED_CHARTS = ("i_mr", "xbar_r", "xbar_s")
SUBGROUP_AXIS = "subgroup, in time order"
# Each control chart's name as a sentence gives it (`suite_control_charts.CHARTS`).
CONTROL_CHART_WORDS = {"i_mr": "individuals and moving range chart",
                       "xbar_r": "X-bar and R chart", "xbar_s": "X-bar and S chart",
                       "p": "p chart", "np": "np chart", "c": "c chart", "u": "u chart"}


def _run_rule_title(name: str) -> str:
    """A run rule's title in words, from its id `name`, a family and its rule's number:
    western_electric_1 is Western Electric rule 1."""
    family, number = name.rsplit("_", 1)
    return f"{family.replace('_', ' ').title()} rule {number}"


# The run rule that flags a point beyond its limits, always read; how a method line names
# each run rule it read, by its title, never its id, and what it looks for; and what a point's
# tooltip says each run rule saw there, in the same words.
BEYOND_THE_LIMITS = "western_electric_1"
RUN_RULE_METHOD_WORDS = {rule.name: f"{_run_rule_title(rule.name)}, {rule.looks_for}"
                         for rule in RUN_RULES}
RUN_RULE_TOOLTIPS = dict(RUN_RULE_METHOD_WORDS)
RUN_RULE_TOOLTIPS[BEYOND_THE_LIMITS] = f"{RUN_RULE_METHOD_WORDS[BEYOND_THE_LIMITS]}: {UNUSUAL}"
# The distance heatmap's grid: its top left corner and its side, in px, and the most steps it
# draws one cell each; past that, a cell is a block of steps.
HEATMAP_LEFT = 88
HEATMAP_TOP = 16
HEATMAP_SIDE = 400
MOST_HEATMAP_STEPS = 160
# The heatmap's two series of lines, solid and dashed, as its legend names them.
BOUNDARY_SERIES = ("the Periods proposed", "the runner-up")
# The Causal graph's layout, in px: each Node's box, the space between two and round them,
# each line of findings, and how far an edge's arc rises for its first Node and each more;
# and how many findings a box shows, each cut to how many characters, and its name's.
NODE_WIDTH = 170
NODE_GAP = 30
NODE_MARGIN = 16
FINDING_LINE_HEIGHT = 14
ARC_RISE_FIRST = 20
ARC_RISE_EACH = 22
MOST_FINDING_LINES = 4
LONGEST_FINDING = 26
LONGEST_NODE_NAME = 22
# The diagrams' axis titles, under their boxes, and the room they take, in px.
CAUSAL_AXIS = "Node, in time order"
UNDIRECTED_AXIS = "Number column"
DIAGRAM_AXIS_ROOM = 24
# The months' short names, as the timeline's axis writes them.
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
               "Dec"]

# What each of a Segment table's measures (`segments.error_measures_of`) is called on a graph:
# its heading, and its axis's title, where "{target}" is the Target's name, with its units
# where the Objective names them.
SEGMENT_MEASURES = {
    "median_error": ("Median miss", "{target}"),
    "p90_error": ("90th-percentile miss", "{target}"),
    "large_miss_share": ("Share of large misses", "share of rows"),
    "bias": ("Bias", "actual less predicted {target}"),
    "skill": ("Skill against its own median", "skill (1 is perfect)"),
    "auc": ("AUC", "AUC (1 is perfect, 0.5 is chance)"),
    "calibration": ("Calibration", "share of yes less mean chance"),
}

# --- The CSS pieces -------------------------------------------------------------------------

# Dots with intervals: a filled dot for an estimate, hollow where it isn't ranked, its
# interval a line through it, and a dashed reference line (the overall value, the baseline,
# or zero). Drawn at its own width, as wide as its columns need, never stretched.
DOTS_CSS = """\
svg.chart.dots{width:auto;max-width:100%}
.dots .interval{stroke:var(--series-1);stroke-width:2}
.dots .dot{fill:var(--series-1);stroke:var(--surface);stroke-width:1}
.dots .dot.hollow{fill:var(--surface);stroke:var(--series-1);stroke-width:1.5}
.dots .dot-row:hover .dot{stroke:var(--text);stroke-width:1.5}
.dots .reference{stroke:var(--reference);stroke-width:1;stroke-dasharray:4 3}"""
# Calibration curves: each bin's dot and interval, the line through them, and the dashed
# diagonal where chance and share would match.
CALIBRATION_CSS = """\
.calibration .identity{stroke:var(--reference);stroke-width:1;stroke-dasharray:5 4}
.calibration .curve{fill:none;stroke:var(--series-1);stroke-width:1}
.calibration .interval{stroke:var(--series-1);stroke-width:1.5}
.calibration .point{fill:var(--series-1)}
.calibration .curve.after-repair{stroke:var(--series-2);stroke-dasharray:5 3}
.calibration .after-repair .interval{stroke:var(--series-2)}
.calibration .after-repair .point{fill:var(--surface);stroke:var(--series-2)}
.calibration .calibration-bin:hover .point{stroke:var(--text);stroke-width:1.5}"""
# Control charts: the line through the points, the centre line, the dashed limits, a
# point, a ringed point a named run rule flags, and a diamond beyond the limits.
CONTROL_CHART_CSS = """\
.control-chart .series{fill:none;stroke:var(--series-1);stroke-width:1.2}
.control-chart .center{fill:none;stroke:var(--reference);stroke-width:1.5}
.control-chart .limit{fill:none;stroke:var(--limit);stroke-width:1.2;stroke-dasharray:5 4}
.control-chart .point{fill:var(--series-1)}
.control-chart .point.signal{fill:var(--surface);stroke:var(--flagged);stroke-width:2}
.control-chart .point.flagged{fill:var(--flagged);stroke:var(--text);stroke-width:.5}
.control-chart .point:hover{stroke:var(--text);stroke-width:2}"""
# The Periods' timeline strip: each Period a block in its own category colour (and labelled
# under it, so colour is never the only cue), and a boundary that may move.
PERIOD_SHADES = 8
PERIOD_TIMELINE_CSS = "\n".join(
    [f".period-timeline .period-{shade}{{fill:var(--series-{shade})}}"
     for shade in range(1, PERIOD_SHADES + 1)]
    + [".period-timeline .period{stroke:var(--surface);stroke-width:1}",
       ".period-timeline .period:hover{opacity:.8}",
       ".period-timeline .fragile{stroke:var(--flagged);stroke-width:2;"
       "stroke-dasharray:3 2}"])
# A weekly line: each series' line and points in its own category colour, every second
# line dashed, so a line is told from its neighbour without colour too, and named in the
# legend and in each point's tooltip.
WEEKLY_LINE_CSS = "\n".join(
    [f".weekly-line .line-{shade}{{fill:none;stroke:var(--series-{shade});stroke-width:1.5}}"
     f"\n.weekly-line .point-{shade}{{fill:var(--series-{shade})}}"
     for shade in range(1, PERIOD_SHADES + 1)]
    + [".weekly-line .dashed{stroke-dasharray:5 3}",
       ".weekly-line .point:hover{stroke:var(--text);stroke-width:1.5}"])
# The distance heatmap: the boundaries of the Periods proposed, solid, and of the runner-up,
# dashed.
DISTANCE_HEATMAP_CSS = """\
.distance-heatmap .cells:hover{opacity:.85}
.distance-heatmap .boundary{stroke:var(--text);stroke-width:1.5}
.distance-heatmap .boundary.runner-up{stroke:var(--surface);stroke-width:1.5;\
stroke-dasharray:4 3}"""
# Both diagrams use the page module's graph CSS and are drawn at the width of their boxes.
# The undirected graph's edges inherit the widths set on their groups.
GRAPH_SIZE_CSS = """\
svg.chart.causal-graph,svg.chart.undirected-graph{width:auto;max-width:100%}
.undirected-graph .edge{stroke-width:inherit}"""
# Every piece, each once, in the order a page takes them. A page that takes this list needs
# no second copy of the page module's CAUSAL_GRAPH_CSS.
CSS = [FRAME_CSS, DOTS_CSS, CALIBRATION_CSS, CONTROL_CHART_CSS, PERIOD_TIMELINE_CSS,
       WEEKLY_LINE_CSS, DISTANCE_HEATMAP_CSS, CAUSAL_GRAPH_CSS, GRAPH_SIZE_CSS]




# --- Dots with intervals ------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class DotPanel:
    """One column of a dots graph: its heading, the name a tooltip gives it and its axis
    title; each row's estimate and interval (NaN where it has none) and what its tooltip
    adds; the value its dashed reference line marks, with that line's name (NaN for no
    line); and what a row's tooltip says where it has an estimate and no interval."""

    heading: str
    name: str
    axis_title: str
    estimates: list[float]
    lows: list[float]
    highs: list[float]
    notes: list[str]
    reference: float
    reference_name: str
    no_interval: str = "no interval: rows of one Unit"


@dataclass(frozen=True, kw_only=True)
class DotBlock:
    """A block of a dots graph's rows: each row's label and whether its dot is hollow, and
    the block's panels side by side. A graph stacks its blocks one under another."""

    labels: list[str]
    hollow: list[bool]
    panels: list[DotPanel]


def largest_drawn(order: pd.Series, most: int, things: str, by: str) -> tuple[list[str], str]:
    """The first `most` names of `order`, a measure by name sorted largest first, that a dots
    graph draws as its rows, and its caption's sentence saying so where it leaves some out:
    the `things` (a plural) with the largest `by` are drawn, the table's file holds every one.
    """
    drawn = list(order.index[:most])
    if len(order) <= len(drawn):
        return drawn, ""
    return drawn, (f" The {number_text(len(drawn))} of {number_text(len(order))} {things} "
                   f"with the largest {by} are drawn; the table's file holds every one.")


def segment_gaps_chart(table: pd.DataFrame, measures: list[str], target: str,
                       artifact_id: str, *, drawn_for: DrawnFor,
                       part: str = "Validation", reference_preview: bool = False) -> Chart:
    """The Segments' gaps: `table` is one model's Segment table (`segments.segment_table_of`),
    and each of `measures` (its columns, such as "p90_error") is drawn side by side, each
    Segment a dot at its estimate with its interval resampling whole Units, from the columns
    `<measure>`, `<measure>_low` and `<measure>_high`. The overall row is each column's dashed
    reference line; the Segments keep the table's order, the largest gap first. A Segment that
    isn't ranked (under the floors, or one found by grouping rows with similar Predictor values)
    is a hollow dot, its tooltip saying why. `target` is the Target's name, for the axes, and
    `part` the part the rows were scored on ("Validation" or "Confirmation"), for the caption
    and tooltips. With `reference_preview` the HTML table gives the overall row and the
    graph CSV still gives all plotted values."""
    _check_measures(table, measures)
    overall = table.iloc[0]
    shown = table.iloc[1:]
    notes = _rows_and_units_texts(shown, part)
    target_title = axis_title_of(target, drawn_for)
    panels = [_measure_panel(shown, measure, target_title, float(overall[measure]), "overall",
                             notes) for measure in measures]
    block = DotBlock(labels=shown["segment"].tolist(),
                     hollow=[not ranked for ranked in shown["ranked"]], panels=panels)
    title = f"{sentence_start(_headings_text(panels))} of {target} by Segment"
    source = source_line_of(drawn_for, [target], int(overall["rows"]), 0, artifact_id)
    caption = (f"Each dot is one Segment's {_headings_text(panels)}, and its line the "
               f"{level_words(drawn_for.level, 'interval')} from resampling whole Units; the "
               "dashed line is the overall value, "
               f"over every {part} row. A hollow dot is a Segment that isn't ranked: under "
               f"the floors of {FLOOR_ROWS} rows and {FLOOR_UNITS} Units, or a Segment found "
               "by grouping rows with similar Predictor values, not by how the models miss "
               "them, so it describes those rows and isn't ranked. Each measure has its own "
               "axis.")
    order = ("the ranked Segments first, the one missed by most beyond the overall "
             "90th-percentile miss first, then those not ranked")
    if "auc" in table.columns:
        order = ("the ranked Segments first, the one whose AUC falls furthest below overall "
                 "first, then those not ranked")
    method = f"Segments in the Segment table's order, {order}; intervals resample whole Units"
    columns = ["segment", "kind", "rows", "units", "ranked", "note"]
    for measure in measures:
        columns += [measure, f"{measure}_low", f"{measure}_high"]
    data = table[columns].reset_index(drop=True)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=int(overall["rows"]), data=data,
                            svg=dots_svg("segment-gaps", artifact_id, (title, source),
                                         drawn_for.level, [block], shared_axis=False,
                                         y_title="Segment"))
    preview, note, inline_svg = data, "", None
    if reference_preview:
        preview = data.iloc[:1].drop(columns=["kind", "ranked", "note"])
        note = _every_segment_note(artifact)
        short = _rows_and_units_texts(shown, part, include_note=False)
        preview_block = replace(block, panels=[replace(panel, notes=short) for panel in panels])
        inline_svg = dots_svg("segment-gaps", artifact_id, (title, source),
                              drawn_for.level, [preview_block], shared_axis=False,
                              y_title="Segment")
    data_table = page.data_table(preview, note=note)
    return Chart(artifact=artifact, method=method, data_table=data_table,
                 css=[FRAME_CSS, DOTS_CSS], x_title=_axis_titles_text(panels),
                 y_title="Segment", series=[target], legend=[], source_line=source,
                 inline_svg=inline_svg)


def _every_segment_note(artifact: ArtifactData) -> str:
    """Where the Segments a page's table leaves out are, by the graph's file, which a table of
    the same name could be taken for."""
    return ("This table shows only the row for all the rows together. The scores, intervals "
            "and full notes of every Segment drawn above are in "
            f"{packet_path_of(artifact, PACKET_FOLDER)[-1]}, one row for each.")


def model_errors_chart(tables: dict[str, pd.DataFrame], baseline: str, target: str,
                       artifact_id: str, *, drawn_for: DrawnFor, yes_no: bool = False,
                       part: str = "Validation") -> Chart:
    """Each model's misses on the part scored, `part` ("Validation" or "Confirmation"), by its
    spread and never one mean score: `tables` holds each model's Segment table by the model's
    name (`segments.segment_table_of`; only its overall row is read), and each model is a row
    with its median and its 90th-percentile miss side by side, each a dot with its interval
    resampling whole Units. The model named `baseline` is each column's dashed reference line.
    For a `yes_no` Target, the columns are AUC and calibration. Name the full and the pruned
    model apart, such as "OLS, full" and "OLS, pruned", and both are shown."""
    if baseline not in tables:
        raise ValueError(f"The baseline {baseline} isn't among the models: "
                         f"{', '.join(tables)}.")
    measures = ["median_error", "p90_error"]
    if yes_no:
        measures = ["auc", "calibration"]
    overall = pd.DataFrame([table.iloc[0] for table in tables.values()]).reset_index(drop=True)
    overall.insert(0, "model", list(tables))
    _check_measures(overall, measures)
    base = tables[baseline].iloc[0]
    notes = _rows_and_units_texts(overall, part)
    panels = [_measure_panel(overall, measure, axis_title_of(target, drawn_for),
                             float(base[measure]), "baseline", notes) for measure in measures]
    block = DotBlock(labels=list(tables), hollow=[False] * len(tables), panels=panels)
    title = f"{sentence_start(_headings_text(panels))} of {target} by model, on the {part} part"
    source = source_line_of(drawn_for, [target], int(base["rows"]), 0, artifact_id)
    caption = (f"Each dot is one model's {_headings_text(panels)} on the {part} part, and "
               f"its line the {level_words(drawn_for.level, 'interval')} from resampling "
               "whole Units; the dashed line is "
               f"the baseline's ({baseline}). Each model is read by both together, never by "
               "one mean score. Each measure has its own axis.")
    columns = ["model", "rows", "units"]
    for measure in measures:
        columns += [measure, f"{measure}_low", f"{measure}_high"]
    data = overall[columns]
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=int(base["rows"]), data=data,
                            svg=dots_svg("model-errors", artifact_id, (title, source),
                                         drawn_for.level, [block], shared_axis=False,
                                         y_title="model"))
    return Chart(artifact=artifact, method=f"Scored on the {part} part; intervals "
                                          "resample whole Units",
                 data_table=page.data_table(data), css=[FRAME_CSS, DOTS_CSS],
                 x_title=_axis_titles_text(panels), y_title="model", series=[target],
                 legend=[], source_line=source)


def _check_measures(table: pd.DataFrame, measures: list[str]) -> None:
    """A ValueError, a bug in the step that asked, where `table` lacks one of `measures` or
    its interval."""
    for measure in measures:
        needed = [measure, f"{measure}_low", f"{measure}_high"]
        if measure not in SEGMENT_MEASURES or not set(needed) <= set(table.columns):
            known = [name for name in SEGMENT_MEASURES if name in table.columns]
            raise ValueError(f"The table has no measure {measure} with its interval; it has "
                             f"{', '.join(known)}.")


def _measure_panel(rows: pd.DataFrame, measure: str, target_title: str, reference: float,
                   reference_name: str, notes: list[str]) -> DotPanel:
    """The panel of one of a Segment table's measures over `rows`, each row's estimate and
    interval from the columns `<measure>`, `<measure>_low` and `<measure>_high`;
    `target_title` is the Target as an axis titles it, with its units."""
    heading, axis_title = SEGMENT_MEASURES[measure]
    return DotPanel(heading=heading, name=_in_a_sentence(heading),
                    axis_title=axis_title.format(target=target_title),
                    estimates=rows[measure].astype(float).tolist(),
                    lows=rows[f"{measure}_low"].astype(float).tolist(),
                    highs=rows[f"{measure}_high"].astype(float).tolist(), notes=notes,
                    reference=reference, reference_name=reference_name)


def _rows_and_units_texts(table: pd.DataFrame, part: str, *,
                          include_note: bool = True) -> list[str]:
    """What each Segment's or model's tooltip adds after its measure, one for each row of
    `table`, a summary table of Segments or models: its rows of the part scored, `part`, and
    its Units, and its note where it has one."""
    texts = []
    for row in table.itertuples(index=False):
        units = count_of(int(row.units), "Unit")
        text = f"{number_text(int(row.rows))} {part} rows from {units}"
        note = getattr(row, "note", "") if include_note else ""
        if note:
            text += f". {note}"
        texts.append(text)
    return texts


def effects_chart(effects: pd.DataFrame, target: str, unit: str, artifact_id: str, *,
                  drawn_for: DrawnFor) -> Chart:
    """Each Node's effect on the Target under each Causal graph side by side, in business
    units: `effects` has a row per graph, Node and exposure,
    with the columns `graph` (its version), `node`, `exposure`, `contrast` (how the exposure
    moves, such as "from 8 to 14 staff, its 25th to 75th percentile"), `estimate`, `low` and
    `high` (the Target's change across the contrast, in `unit`, and its interval), `n`
    (the rows the model was fitted on), `rows_left_out` (the rows of its table it couldn't
    use), and optionally `note` (such as why an effect couldn't be estimated, its estimate
    NaN). Each graph is a column and every column takes one axis, so each exposure's estimate
    compares across the graphs; a dashed line marks 0. The Source line counts the rows of the
    model that used the most, and those it left out."""
    needed = ["graph", "node", "exposure", "contrast", "estimate", "low", "high", "n",
              "rows_left_out"]
    missing = [column for column in needed if column not in effects.columns]
    if missing:
        raise ValueError(f"The effects table lacks the columns {', '.join(missing)}.")
    keys = list(dict.fromkeys(zip(effects["node"], effects["exposure"], strict=True)))
    panels = [_graph_panel(effects, graph, keys, target, unit)
              for graph in dict.fromkeys(effects["graph"])]
    block = DotBlock(labels=[f"{exposure} at {node}" for node, exposure in keys],
                     hollow=[False] * len(keys), panels=panels)
    title = f"Change in {target} by Node's exposure, by Causal graph"
    exposures = list(dict.fromkeys(effects["exposure"]))
    widest = effects.loc[effects["n"].idxmax()]
    source = source_line_of(drawn_for, [target, *exposures], int(widest["n"]),
                            int(widest["rows_left_out"]), artifact_id,
                            left_out_because=(f"by the model that used the most rows: "
                                              f"missing {target} or another of its columns"))
    claim = (f"each dot is how much {target} would change, in {unit}, as a Node's exposure "
             "moves across its contrast (for a number, from its 25th to its 75th "
             f"percentile), and its line is the {level_words(drawn_for.level, 'interval')}")
    caption = (f"{graph_conditional_sentence(claim)} Each Causal graph is a column, all on "
               "one axis, so each exposure's estimate under each graph sits side by side. The "
               "dashed line marks 0. A row with no dot wasn't estimated under that graph, and "
               "its tooltip says why.")
    data = effects.reset_index(drop=True)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=int(effects["n"].max()), data=data,
                            svg=dots_svg("effects", artifact_id, (title, source),
                                         drawn_for.level, [block], shared_axis=True,
                                         y_title=EXPOSURE_AXIS))
    return Chart(artifact=artifact, method=f"One model for each exposure under each graph; "
                                           f"one axis, in {unit}",
                 data_table=page.data_table(data, p_value_columns=page.P_VALUE_COLUMNS),
                 css=[FRAME_CSS, DOTS_CSS],
                 x_title=_axis_titles_text(panels), y_title=EXPOSURE_AXIS, series=[target],
                 legend=[], source_line=source)


def _graph_panel(effects: pd.DataFrame, graph: str, keys: list[tuple[str, str]],
                 target: str, unit: str) -> DotPanel:
    """One Causal graph's column of the effects graph: a row for each (Node, exposure) of
    `keys`, NaN where the graph has none."""
    by_key = {}
    for row in effects[effects["graph"] == graph].to_dict("records"):
        by_key[(row["node"], row["exposure"])] = row
    estimates, lows, highs, notes = [], [], [], []
    for key in keys:
        row = by_key.get(key)
        if row is None:
            row = {"estimate": math.nan, "low": math.nan, "high": math.nan, "contrast": "",
                   "note": "not drawn in this graph"}
        estimates.append(float(row["estimate"]))
        lows.append(float(row["low"]))
        highs.append(float(row["high"]))
        notes.append(_effect_note(row, unit))
    return DotPanel(heading=graph, name=f"under {graph}", axis_title=f"change in {target}, "
                                                                      f"in {unit}",
                    estimates=estimates, lows=lows, highs=highs, notes=notes,
                    reference=0.0, reference_name="")


def _effect_note(row: dict[str, object], unit: str) -> str:
    """What an effect's tooltip adds after its estimate: its units and contrast, and its
    note where it has one."""
    note = ""
    if isinstance(row.get("note"), str):
        note = row["note"]
    if not row["contrast"]:
        return note
    text = f"in {unit}, {row['contrast']}"
    if note:
        text += f". {note}"
    return text


@dataclass(frozen=True, kw_only=True)
class RowsDrawn:
    """What an effect sizes graph's rows are: the graph's `title`, the `row_axis` title its
    rows' axis takes, and the `columns` its Source line names. By default each row is a
    Predictor."""

    title: str
    row_axis: str
    columns: tuple[str, ...]


def effect_sizes_chart(labels: list[str], effects: list[Effect], unit: str,
                       artifact_id: str, *, drawn_for: DrawnFor,
                       rows_drawn: RowsDrawn | None = None) -> Chart:
    """Each Predictor's effect size on a Target with its interval: `labels` names each row,
    and `effects` holds each row's (`effect_sizes`' functions give them). Effects of one measure
    share an axis, those in the Target's own units, `unit`, first (business units first,
    standardized second; a Target with no units, such as an ordered category, has only
    standardized ones, and the caption says so), each measure in its own block with its
    dashed line where the groups would match (0 for a difference, 1 for an odds ratio), and
    the rows largest first within it. Each row is a Predictor by default; where they aren't,
    `rows_drawn` gives the graph's title, its row axis's title and the columns its Source line
    names."""
    if len(labels) != len(effects):
        raise ValueError(f"{len(labels)} rows for {len(effects)} effects: give one effect for "
                         "each row.")
    first_of_measure = {}
    for effect in effects:
        first_of_measure.setdefault(effect.measure, effect)
    measures = sorted(first_of_measure, key=lambda measure:
                      first_of_measure[measure].standardized)
    blocks, rows = [], []
    for measure in measures:
        pairs = [pair for pair in zip(labels, effects, strict=True)
                 if pair[1].measure == measure]
        pairs.sort(key=lambda pair: -_size_of(pair[1]))
        blocks.append(_effect_size_block(pairs, unit))
        rows += [_effect_size_row(name, effect) for name, effect in pairs]
    data = pd.DataFrame(rows)
    if rows_drawn is None:
        rows_drawn = RowsDrawn(title="Effect size by Predictor", row_axis="Predictor",
                           columns=tuple(labels))
    title, y_title = rows_drawn.title, rows_drawn.row_axis
    most = max(effect.n for effect in effects)
    source = source_line_of(drawn_for, list(rows_drawn.columns), most, 0, artifact_id)
    units_text = "Every measure here is free of units"
    if not all(effect.standardized for effect in effects):
        units_text = (f"Measures in the Target's own units ({unit}) come first, then those "
                      "free of units")
    caption = ("Each dot is one Predictor's effect size, and its line the "
               f"{level_words(drawn_for.level, 'interval')}. "
               f"{units_text}; each measure has its own axis, its Predictors largest first. "
               "The dashed line is where the groups would match: 0 for a difference, 1 for a "
               "ratio.")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=most, data=data,
                            svg=dots_svg("effect-sizes", artifact_id, (title, source),
                                         drawn_for.level, blocks, shared_axis=False,
                                         y_title=y_title))
    panels = []
    for block in blocks:
        panels += block.panels
    return Chart(artifact=artifact, method="Each interval by its measure's own method, named "
                                          "in its tooltip and the table; n is the most rows "
                                          "behind one effect, each one's own in its tooltip",
                 data_table=page.data_table(data), css=[FRAME_CSS, DOTS_CSS],
                 x_title=_axis_titles_text(panels), y_title=y_title,
                 series=["effect size"], legend=[], source_line=source)


# The measures whose groups match at 1, not 0, and are sized by how far their log is from 0.
RATIO_MEASURES = ("odds ratio",)


def _size_of(effect: Effect) -> float:
    """How far an effect lies from where the groups would match, to order a block by: its
    distance from 0, or for a ratio its log's."""
    if effect.measure in RATIO_MEASURES:
        if effect.estimate <= 0 or math.isinf(effect.estimate):
            return math.inf
        return abs(math.log(effect.estimate))
    return abs(effect.estimate)


def _effect_size_block(pairs: list[tuple[str, Effect]], unit: str) -> DotBlock:
    """One measure's block of the effect sizes graph: a row for each Predictor of `pairs`."""
    measure = pairs[0][1].measure
    axis_title = measure
    if not pairs[0][1].standardized:
        axis_title = f"{measure}, in {unit}"
    reference = 0.0
    if measure in RATIO_MEASURES:
        reference = 1.0
    panel = DotPanel(heading=sentence_start(measure), name=measure,
                     axis_title=axis_title,
                     estimates=[effect.estimate for _, effect in pairs],
                     lows=[effect.interval[0] for _, effect in pairs],
                     highs=[effect.interval[1] for _, effect in pairs],
                     notes=[f"n = {number_text(effect.n)}; {effect.interval_method}"
                            for _, effect in pairs],
                     reference=reference, reference_name="")
    return DotBlock(labels=[name for name, _ in pairs], hollow=[False] * len(pairs),
                    panels=[panel])


def _effect_size_row(predictor: str, effect: Effect) -> dict[str, object]:
    """A Predictor's effect size as a row of the graph's table."""
    return {"predictor": predictor, "measure": effect.measure, "estimate": effect.estimate,
            "low": effect.interval[0], "high": effect.interval[1],
            "interval method": effect.interval_method, "standardized": effect.standardized,
            "n": effect.n}


def _in_a_sentence(heading: str) -> str:
    """A heading as a sentence gives it: its first letter small, unless its first word is
    all capitals, as "AUC" is."""
    first_word = heading.split()[0]
    if first_word.isupper():
        return heading
    return inside_sentence(heading)


def _headings_text(panels: list[DotPanel]) -> str:
    """The panels' names as a caption lists them: "median miss and 90th-percentile miss"."""
    return joined_as_list([panel.name for panel in panels])


def _axis_titles_text(panels: list[DotPanel]) -> str:
    """The titles of a dots graph's axes across, each once, in order, as a chart's record
    gives them: "minutes, in minutes; share of rows"."""
    return "; ".join(dict.fromkeys(panel.axis_title for panel in panels))


def dots_svg(kind: str, artifact_id: str, heading: tuple[str, str], level: float,
             blocks: list[DotBlock], *, shared_axis: bool, y_title: str) -> str:
    """A dots graph's SVG, under `heading`, its title and Source line: its blocks one under
    another, each row's label on the left of its block's panels, its tooltips naming each
    interval at the run's confidence `level`, and what the rows are,
    `y_title`, up the left side. With `shared_axis` every panel takes one axis, so dots
    compare across panels; otherwise each its own."""
    labels, panels = [], []
    for block in blocks:
        labels += block.labels
        panels += block.panels
    left = SIDE_TITLE_ROOM + label_width(labels) + 16
    columns = max(len(block.panels) for block in blocks)
    panel_width = max(LEAST_PANEL_WIDTH,
                      (WIDTH - left - 16 - PANEL_GAP * (columns - 1)) / columns)
    width = max(WIDTH, left + columns * panel_width + PANEL_GAP * (columns - 1) + 16)
    shared = None
    if shared_axis:
        shared = nice_range(*_range_of(panels))
    parts = []
    top = 0.0
    for block in blocks:
        parts += _dot_block_marks(block, left, top, panel_width, shared, level)
        top += 36 + DOT_ROW_HEIGHT * len(block.labels) + 52
    title, source = heading
    start = svg_start(f"dots {kind}", width, top, artifact_id, title, source)
    side = side_title(SIDE_TITLE_X, top / 2, y_title, top)
    return f"{start}{side}{''.join(parts)}</svg>"


def _range_of(panels: list[DotPanel]) -> tuple[float, float]:
    """The lowest and highest value the panels draw: their estimates, interval ends and
    reference lines."""
    values = []
    for panel in panels:
        values += [*panel.estimates, *panel.lows, *panel.highs, panel.reference]
    present = [value for value in values if not math.isnan(value)]
    if not present:
        return 0.0, 1.0
    return min(present), max(present)


def _dot_block_marks(block: DotBlock, left: float, top: float, panel_width: float,
                     shared: tuple[float, float, list[float]] | None,
                     level: float) -> list[str]:
    """One block of a dots graph from `top`: each row's label, then each panel, on the
    `shared` axis where one is given (its low, high and ticks), its intervals at confidence
    `level`."""
    plot_top = top + 36
    parts = []
    for position, label in enumerate(block.labels):
        parts.append(row_label(label, left - 8,
                                plot_top + (position + 0.5) * DOT_ROW_HEIGHT + 4))
    for position, panel in enumerate(block.panels):
        axis = shared
        if axis is None:
            axis = nice_range(*_range_of([panel]))
        low, high, ticks = axis
        frame = Frame(left=left + position * (panel_width + PANEL_GAP), top=plot_top,
                       width=panel_width, height=DOT_ROW_HEIGHT * len(block.labels),
                       x_low=low, x_high=high)
        parts += _dot_panel_marks(panel, frame, ticks, block, level)
    return parts


def _dot_panel_marks(panel: DotPanel, frame: Frame, ticks: list[float],
                     block: DotBlock, level: float) -> list[str]:
    """One panel of a dots graph: its heading, grid, reference line, a row for each of the
    block's labels, its intervals at confidence `level`, and its axis."""
    parts = [text_mark(frame.left, frame.top - 22,
                   cut_text(panel.heading, int(frame.width / CHARACTER_WIDTH)), "heading")]
    parts += x_grid(frame, ticks)
    if not math.isnan(panel.reference):
        across = x_of(frame, panel.reference)
        parts.append(line_mark("reference", across, frame.top - 4, across,
                           frame.top + frame.height))
        reference_text = f"{panel.reference_name} {number_text(panel.reference)}".strip()
        parts.append(text_mark(across, frame.top - 7, reference_text, anchor="middle"))
    for position, label in enumerate(block.labels):
        middle = frame.top + (position + 0.5) * DOT_ROW_HEIGHT
        parts.append(_dot_row(panel, position, frame, middle, f"{label}: {panel.name} ",
                              block.hollow[position], level))
    parts += x_axis(frame, _thinned(ticks, frame.width), panel.axis_title)
    return parts


def _thinned(ticks: list[float], width: float) -> list[float]:
    """An axis's ticks, every other one left out until their labels fit `width` px."""
    longest = max(len(number_text(tick)) for tick in ticks)
    every = 1
    while len(ticks[::every]) * (longest + 2) * CHARACTER_WIDTH > width and every < len(ticks):
        every += 1
    return ticks[::every]


def _dot_row(panel: DotPanel, position: int, frame: Frame, middle: float, opening: str,
             hollow: bool, level: float) -> str:
    """One row of a panel at the height `middle`: a group holding its tooltip, its interval
    at confidence `level` and its line where it has one, and its dot; or, where it has no
    estimate, "no value"."""
    estimate = panel.estimates[position]
    low, high = panel.lows[position], panel.highs[position]
    note = panel.notes[position]
    if math.isnan(estimate):
        words = f"{opening}no estimate; {note}"
        no_estimate = text_mark(frame.left + 4, middle + 4, "no estimate")
        return f'<g class="dot-row"><title>{escaped_text(words)}</title>{no_estimate}</g>'
    words = f"{opening}{number_text(estimate)}"
    marks = []
    if math.isnan(low) or math.isnan(high):
        words += f" ({panel.no_interval})"
    else:
        words += (f" ({level_words(level, 'interval')} {number_text(low)} to "
                  f"{number_text(high)})")
        marks.append(line_mark("interval", x_of(frame, low), middle, x_of(frame, high), middle))
    dot_class = "dot"
    if hollow:
        dot_class = "dot hollow"
    marks.append(f'<circle class="{dot_class}" cx="{px(x_of(frame, estimate))}" '
                 f'cy="{px(middle)}" r="4"/>')
    if note:
        words += f"; {note}"
    return f'<g class="dot-row"><title>{escaped_text(words)}</title>{"".join(marks)}</g>'


# --- Each Predictor's stability -----------------------------------------------------------


def stability_index_chart(table: pd.DataFrame, rows: int, artifact_id: str, *,
                          drawn_for: DrawnFor) -> Chart:
    """Each Predictor's population stability index (PSI) between the Training part and each
    later part, from `drift.psi_between_parts`' table `table` (its columns `reference`,
    `comparison`, `predictor`, `psi`, `reading` and `reason`), read on `rows` rows: a panel
    for each later part, all on one axis, a dashed line where a PSI reads as large. The
    `MOST_PREDICTORS_DRAWN` Predictors with the largest PSI in any part are drawn, largest
    first; one with no PSI, its reading large, counts as the largest. A PSI has no interval."""
    largest = table["psi"].mask(table["psi"].isna() & table["reading"].eq("large"), math.inf)
    order = largest.groupby(table["predictor"], sort=False).max().sort_values(
        ascending=False, kind="stable")
    drawn, cut = largest_drawn(order, MOST_PREDICTORS_DRAWN, "Predictors", "PSI")
    moderate, large = STABILITY_INDEX_BOUNDS
    panels = []
    for (reference, comparison), part in table.groupby(["reference", "comparison"],
                                                       sort=False):
        by_predictor = {row["predictor"]: row for row in part.to_dict("records")}
        estimates, notes = [], []
        for predictor in drawn:
            row = by_predictor.get(predictor)
            if row is None:
                estimates.append(math.nan)
                notes.append("not compared in this part")
                continue
            estimates.append(float(row["psi"]))
            reason = row["reason"] if isinstance(row["reason"], str) else ""
            notes.append("; ".join(filter(None, [f"read as {row['reading']}", reason])))
        heading = f"{str(comparison).capitalize()} against {str(reference).capitalize()}"
        panels.append(DotPanel(heading=heading, name=heading, axis_title="PSI",
                               estimates=estimates, lows=[math.nan] * len(drawn),
                               highs=[math.nan] * len(drawn), notes=notes, reference=large,
                               reference_name="large above",
                               no_interval="a PSI has no interval"))
    block = DotBlock(labels=drawn, hollow=[False] * len(drawn), panels=panels)
    title = "Population stability index by Predictor, by part"
    source = source_line_of(drawn_for, drawn, rows, 0, artifact_id)
    caption = ("Each dot is how far a Predictor's values in another part of the Split lie "
               "from its Training values, its PSI; larger is further. Below "
               f"{number_text(moderate)} reads as stable, {number_text(moderate)} to "
               f"{number_text(large)} as moderate and above {number_text(large)}, the dashed "
               "line, as large. Every part is on one axis, the Predictors largest first. A "
               "Predictor with no PSI reads \"no estimate\" there, and its tooltip says "
               f"why.{cut}")
    data = table[table["predictor"].isin(drawn)].reset_index(drop=True)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=rows, data=data,
                            svg=dots_svg("stability", artifact_id, (title, source),
                                         drawn_for.level, [block], shared_axis=True,
                                         y_title="Predictor"))
    method = (f"PSI over a number's {DRIFT_BINS} Training quantile bins or a category's "
              "levels; one axis")
    return Chart(artifact=artifact, method=method,
                 data_table=page.data_table(data), css=[FRAME_CSS, DOTS_CSS], x_title="PSI",
                 y_title="Predictor", series=["PSI"], legend=[], source_line=source)


# --- Calibration curves -------------------------------------------------------------------


def calibration_chart(actual: np.ndarray, chances: dict[str, np.ndarray], target: str,
                      artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """How well each model's chances of a yes match how often yes happens, for a yes/no
    Target: `actual` holds each Validation row's Target, 0 or 1, and
    `chances` each model's chance of a yes for those rows, by the model's name. Each model
    has its own square panel: its rows cut into `CALIBRATION_BINS` bins of about equal rows
    at the exact quantiles of its chances, each bin a dot at its mean chance across and its
    share of yes up, with the share's Wilson interval at the run's confidence level, and the
    dashed diagonal where the two would match."""
    actual = np.asarray(actual, dtype=np.float64)
    if not np.isin(actual, (0.0, 1.0)).all():
        raise ValueError("A calibration curve's Target is yes or no: each row 0 or 1.")
    rows = []
    for model, chance in chances.items():
        chance = np.asarray(chance, dtype=np.float64)
        if chance.shape != actual.shape or not ((chance >= 0) & (chance <= 1)).all():
            raise ValueError(f"{model}'s chances must be one for each row, each between 0 "
                             "and 1.")
        rows += _calibration_rows(model, actual, chance, drawn_for.level)
    data = pd.DataFrame(rows)
    title = f"Share of yes in {target} by chance of a yes, by model"
    source = source_line_of(drawn_for, [target], len(actual), 0, artifact_id)
    caption = ("In each model's panel, its Validation rows are cut into bins of about equal "
               "rows by the model's chance of a yes. Each dot is a bin's mean chance, across, "
               "against its share of yes, up, and its line that share's "
               f"{level_words(drawn_for.level, 'interval')}. Dots on the dashed diagonal "
               "mean the chances match how often yes happens; dots below it, that the "
               "chances run too high there, and above it, too low.")
    method = (f"{CALIBRATION_BINS} bins of about equal rows, cut at the exact quantiles of "
              "each model's chances; Wilson score intervals, which treat the rows as "
              "independent, so they may be narrower than intervals resampling whole Units")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=len(actual), data=data,
                            svg=_calibration_svg(data, list(chances), artifact_id, title,
                                                 source, drawn_for.level))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, CALIBRATION_CSS], x_title="chance of a yes",
                 y_title="share of yes", series=[target], legend=[], source_line=source)


def _calibration_rows(model: str, actual: np.ndarray, chance: np.ndarray, level: float
                      ) -> list[dict[str, object]]:
    """One model's bins: each bin's range of chances, rows, mean chance, share of yes and
    that share's Wilson interval at confidence `level`. A bin runs up to its upper edge, and
    the first takes its lower edge too."""
    probabilities = np.linspace(0, 1, CALIBRATION_BINS + 1).tolist()
    edges = np.unique(exact_quantiles(chance, probabilities))
    bin_of_row = np.searchsorted(edges[1:-1], chance, side="left")
    rows = []
    for position in range(max(len(edges) - 1, 1)):
        inside = bin_of_row == position
        size = int(inside.sum())
        yes = int(actual[inside].sum())
        low, high = wilson_interval(yes, size, level)
        rows.append({"model": model, "chance from": float(edges[position]),
                     "chance to": float(edges[min(position + 1, len(edges) - 1)]),
                     "rows": size, "mean chance": float(chance[inside].mean()),
                     "share of yes": yes / size, "low": low, "high": high})
    return rows


def wilson_interval(yes: int, rows: int, level: float) -> tuple[float, float]:
    """The Wilson score interval, at confidence `level`, of the share of yes among `rows` rows
    of which `yes` were yes."""
    interval = stats.binomtest(yes, rows).proportion_ci(confidence_level=level,
                                                         method="wilson")
    return float(interval.low), float(interval.high)


def calibration_curve_chart(curve: pd.DataFrame, name: str, artifact_id: str, *,
                            drawn_for: DrawnFor,
                            after_repair: pd.DataFrame | None = None) -> Chart:
    """A calibration curve a run wrote to its Data packet (`suite_models.calibration_curve_of`'s
    table, with each bin's `rows`, `chance_low`, `chance_high`, `predicted_share` and
    `actual_share`), drawn as `calibration_chart` draws a model's panel, headed `name`, the
    table's name: each bin a dot at its mean chance across and its share of yes up, with the
    share's Wilson interval at the run's confidence level, read from the bin's rows and its
    share of yes, and the straight diagonal from 0 to 1 where the two would match.
    With `after_repair`, supply summaries of the same Validation rows before and after
    calibration repair. Each summary groups those rows by its own predicted chances.
    The curves share one panel and a legend."""
    total_rows = curve["rows"].sum()
    rows = int(total_rows)
    title = "Share of yes by chance of a yes"
    legend: list[str] = []
    shared_heading = None
    grouping = ("The rows are grouped by predicted chance of a yes into bins of roughly "
                "equal size, rows with the same chance always in one bin.")
    bin_method = f"{count_of(len(curve), 'bin')} of about equal rows"
    if after_repair is None:
        data = _read_calibration_bins(curve, name, drawn_for.level)
        series = [name]
    else:
        after_rows = after_repair["rows"].sum()
        if after_rows != total_rows:
            raise ValueError(f"Calibration has {number_text(total_rows)} Validation rows "
                             f"before repair and {number_text(after_rows)} after repair. "
                             "Both curves must use the same Validation rows.")
        series = legend = ["Before repair", "After repair"]
        data = pd.concat([_read_calibration_bins(curve, series[0], drawn_for.level),
                          _read_calibration_bins(after_repair, series[1], drawn_for.level)],
                         ignore_index=True)
        shared_heading = name
        grouping = ("Each curve groups the same Validation rows by its own predicted chances. "
                    "Corresponding dots can summarize different rows.")
        bin_method = (f"{count_of(len(curve), 'bin')} of about equal rows before repair and "
                      f"{number_text(len(after_repair))} after repair")
    source = source_line_of(drawn_for, ["actual_share", "predicted_share"], rows, 0,
                            artifact_id)
    caption = (f"{grouping} Each dot shows the group's mean predicted chance across and "
               f"its observed share of yes up. The vertical line shows that share's "
               f"{level_words(drawn_for.level, 'interval')}. On the straight diagonal from 0 "
               "to 1 the two shares match. Below it the predicted chance is too high for "
               "that group. Above it the predicted chance is too low.")
    method = (f"{bin_method}, read from {name}; Wilson score "
              "intervals from each bin's rows and share of yes, which treat the rows as "
              "independent")
    if after_repair is not None:
        caption += " The solid curve is before repair and the dashed curve is after repair."
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=rows, data=data,
                            svg=_calibration_svg(data, series, artifact_id, title, source,
                                                 drawn_for.level,
                                                 shared_heading=shared_heading))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, CALIBRATION_CSS], x_title="chance of a yes",
                 y_title="share of yes", series=series, legend=legend, source_line=source)


def _read_calibration_bins(curve: pd.DataFrame, name: str, level: float) -> pd.DataFrame:
    """Read a saved curve's bins into the chart table, adding Wilson intervals."""
    yes = np.rint(curve["actual_share"].to_numpy() * curve["rows"].to_numpy()).astype(int)
    intervals = [wilson_interval(int(bin_yes), int(rows), level)
                 for bin_yes, rows in zip(yes, curve["rows"].to_numpy(), strict=True)]
    return pd.DataFrame({"model": name, "chance from": curve["chance_low"].to_numpy(),
                         "chance to": curve["chance_high"].to_numpy(),
                         "rows": curve["rows"].to_numpy(),
                         "mean chance": curve["predicted_share"].to_numpy(),
                         "share of yes": curve["actual_share"].to_numpy(),
                         "low": [low for low, _ in intervals],
                         "high": [high for _, high in intervals]})


def _calibration_svg(data: pd.DataFrame, models: list[str], artifact_id: str,
                     title: str, source: str, level: float, *,
                     shared_heading: str | None = None) -> str:
    """Calibration curves in a square panel per model, or one panel with a legend when the
    curves compare the same model before and after repair."""
    panels = [(model, [model]) for model in models]
    if shared_heading is not None:
        panels = [(shared_heading, models)]
    side = CALIBRATION_SIDE
    across = side + 96
    down = side + 88
    width = max(WIDTH, 72 + min(len(panels), 2) * across)
    height = 32 + math.ceil(len(panels) / 2) * down
    parts = [svg_start("calibration", width, height, artifact_id, title, source)]
    for position, (heading, labels) in enumerate(panels):
        frame = Frame(left=64 + (position % 2) * across, top=32 + (position // 2) * down,
                       width=side, height=side)
        curves = {label: data[data["model"] == label] for label in labels}
        parts += _calibration_panel(frame, heading, curves, level)
    parts.append("</svg>")
    return "".join(parts)


def _calibration_panel(frame: Frame, heading: str, curves: dict[str, pd.DataFrame],
                       level: float) -> list[str]:
    """One set of probability axes and diagonal, with a legend when two curves share it."""
    ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    labels = list(curves)
    rows = number_text(int(curves[labels[0]]["rows"].sum()))
    heading = cut_text(f"{heading}, n = {rows}", int(frame.width / CHARACTER_WIDTH))
    parts = [text_mark(frame.left, frame.top - 12, heading, "heading")]
    parts += y_axis(frame, ticks, "share of yes")
    parts.append(line_mark("identity", x_of(frame, 0.0), y_of(frame, 0.0), x_of(frame, 1.0),
                           y_of(frame, 1.0)))
    legend = []
    for position, (label, bins) in enumerate(curves.items()):
        repair_class = " after-repair" if position == 1 else ""
        parts += _calibration_marks(bins, frame, label, level, repair_class)
        legend.append((line_mark(f"curve{repair_class}", 0, 0, 24, 0), label))
    parts += x_axis(frame, ticks, "chance of a yes")
    if len(legend) > 1:
        parts.append(legend_marks(frame.left + frame.width + 24, frame.top + 12, legend))
    return parts


def _calibration_marks(bins: pd.DataFrame, frame: Frame, model: str,
                       level: float, repair_class: str) -> list[str]:
    """One model's curve: a line through its bins' dots, and each bin's dot and interval at
    confidence `level` with its tooltip."""
    points = " ".join(f"{px(x_of(frame, chance))},{px(y_of(frame, share))}"
                      for chance, share in zip(bins["mean chance"], bins["share of yes"],
                                               strict=True))
    parts = [f'<polyline class="curve{repair_class}" points="{points}"/>']
    for row in bins.to_dict("records"):
        across = x_of(frame, row["mean chance"])
        words = (f"{model}, chances {number_text(row['chance from'])} to "
                 f"{number_text(row['chance to'])}: {number_text(row['rows'])} rows, mean "
                 f"chance {number_text(row['mean chance'])}, share of yes "
                 f"{number_text(row['share of yes'])} ({level_words(level, 'interval')} "
                 f"{number_text(row['low'])} "
                 f"to {number_text(row['high'])})")
        interval = line_mark("interval", across, y_of(frame, row["low"]), across,
                             y_of(frame, row["high"]))
        parts.append(f'<g class="calibration-bin{repair_class}">'
                     f'<title>{escaped_text(words)}</title>'
                     f'{interval}<circle class="point" cx="{px(across)}" '
                     f'cy="{px(y_of(frame, row["share of yes"]))}" r="3.5"/></g>')
    return parts


# --- Control charts -----------------------------------------------------------------------


def control_chart(chart: ControlChart, column: str, artifact_id: str, *,
                  drawn_for: DrawnFor, reference_preview: bool = False) -> Chart:
    """A control chart of `column` (`suite_control_charts`' `ControlChart`): each
    panel, one under the other, draws one point per subgroup in time order, joined by a line,
    with its centre line and its limits, each a step for each subgroup, since a subgroup of
    another size takes its own. A point beyond its limits (rule 1, always read) is a
    diamond, unusual against the process's own spread and never a defect; a point a named
    run rule flags is ringed, its tooltip saying what the rule looks for. A panel whose points
    are in `column`'s own units (an individual value, a mean, a range) says its units. Where
    subgroups are missing between two (the chart's `places`), the lines break and the gap keeps
    its width; a panel with no point, or a chart with no limits, draws none."""
    words = CONTROL_CHART_WORDS.get(chart.chart, chart.chart)
    title = f"{column} by subgroup: {words}"
    source = source_line_of(drawn_for, [column], chart.n, chart.rows_missing, artifact_id)
    drawn = [panel for panel in chart.panels if not np.isnan(panel.points).all()]
    height = 24 + len(drawn) * (CONTROL_PANEL_HEIGHT + 64)
    parts = [svg_start("control-chart", WIDTH, height, artifact_id, title, source)]
    labels = [str(label) for label in chart.subgroups]
    places = chart.places
    if places is None:
        places = np.arange(len(labels))
    y_titles = []
    for position, panel in enumerate(drawn):
        y_title = panel.statistic
        if chart.chart in MEASURED_CHARTS:
            y_title = in_units_of(panel.statistic, column, drawn_for)
        y_titles.append(y_title)
        parts += _control_panel_marks(panel, 24 + position * (CONTROL_PANEL_HEIGHT + 64),
                                      labels, places, chart.sizes, y_title)
    parts.append("</svg>")
    rows = []
    rules = []
    for panel in chart.panels:
        rows += _control_rows(panel, labels, chart.sizes)
        rules += [rule for rule in panel.signals if rule not in rules]
    data = pd.DataFrame(rows)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title,
                            caption=_control_caption(chart), n=chart.n, data=data,
                            svg="".join(parts))
    method = (f"The {words}, limits at {LIMIT_SIGMAS} sigma from the data in hand. Its points "
              "are read against these run rules: "
              f"{'; '.join(RUN_RULE_METHOD_WORDS[rule] for rule in rules)}")
    if not chart.has_limits:
        method = f"The {words}, with no limits, so no run rule reads its points"
    table = page.data_preview(data) if reference_preview else page.data_table(data)
    return Chart(artifact=artifact, method=method, data_table=table,
                 css=[FRAME_CSS, CONTROL_CHART_CSS], x_title=SUBGROUP_AXIS,
                 y_title="; ".join(y_titles), series=[column], legend=[],
                 source_line=source)


def _control_caption(chart: ControlChart) -> str:
    """How to read a control chart, with what its notes say of its limits and its gaps, and the
    rows it left out."""
    limits = (f"with the centre line and the dashed limits {LIMIT_SIGMAS} sigma from it, which "
              f"come from this data itself, not from specification limits. A diamond marks a "
              f"point beyond its limits: {UNUSUAL}, a subgroup worth a look, not a verdict on "
              f"the work. A ringed point completes a pattern a named run rule looks for, its "
              f"tooltip saying which.")
    if not chart.has_limits:
        limits = "with the centre line."
    gap = ""
    if chart.places is not None and chart.places[-1] + 1 > len(chart.places):
        gap = "Where the line breaks, the subgroups between are missing."
    caption = (f"One point for each subgroup of rows, in time order, {limits} {gap} "
               f"{' '.join(chart.notes)} "
               f"{no_value_sentence(chart)}")
    return " ".join(caption.split())


def no_value_sentence(chart: ControlChart) -> str:
    """A control chart's sentence on the rows left out for having no value. Where there are
    none it says only that, since a chart can also miss weeks whose rows weren't read."""
    if chart.rows_missing == 0:
        return "Every row read has a value."
    return left_out_sentence(chart.rows_missing, "with no value")


def _control_panel_marks(panel: ChartPanel, top: float, labels: list[str],
                         places: np.ndarray, sizes: np.ndarray, y_title: str) -> list[str]:
    """One panel of a control chart from `top`: its heading, axis titled `y_title`, limits,
    centre line, the line through its points, its points, and its subgroups' labels under it.
    Each subgroup has its place across, of `places`, in time order; up, the panel's points and
    lines share one axis."""
    values = np.concatenate([panel.points, panel.center, panel.lower, panel.upper])
    low, high, ticks = nice_range(float(np.nanmin(values)), float(np.nanmax(values)))
    frame = Frame(left=64, top=top, width=WIDTH - 88, height=CONTROL_PANEL_HEIGHT,
                   x_low=-0.5, x_high=float(places[-1]) + 0.5, y_low=low, y_high=high)
    statistic = panel.statistic
    parts = [text_mark(frame.left, frame.top - 8, sentence_start(statistic), "heading")]
    parts += y_axis(frame, ticks, y_title)
    parts += _steps(panel.upper, places, frame, "limit", "upper limit")
    parts += _steps(panel.lower, places, frame, "limit", "lower limit")
    parts += _steps(panel.center, places, frame, "center", "centre line")
    parts += _series_lines(panel.points, places, frame)
    flags = _flags_by_point(panel)
    for position, label in enumerate(labels):
        if not math.isnan(panel.points[position]):
            parts.append(_control_point(panel, position, label, int(sizes[position]),
                                        flags.get(position, []), int(places[position]), frame))
    parts += _subgroup_axis(frame, labels, places)
    return parts


def _steps(values: np.ndarray, places: np.ndarray, frame: Frame, line_class: str,
           name: str) -> list[str]:
    """A line that is flat across each subgroup's place at its value, as one polyline for each
    run of neighbours with a value, its tooltip naming it."""
    parts = []
    for run in _runs_with_values(values, places):
        points = []
        for position in run:
            down = px(y_of(frame, float(values[position])))
            points.append(f"{px(x_of(frame, places[position] - 0.5))},{down} "
                          f"{px(x_of(frame, places[position] + 0.5))},{down}")
        parts.append(f'<polyline class="{line_class}" points="{" ".join(points)}">'
                     f"<title>{name}</title></polyline>")
    return parts


def _series_lines(values: np.ndarray, places: np.ndarray, frame: Frame) -> list[str]:
    """The line through a panel's points, as one polyline for each run of neighbours with a
    value."""
    parts = []
    for run in _runs_with_values(values, places):
        points = " ".join(f"{px(x_of(frame, places[position]))},"
                          f"{px(y_of(frame, float(values[position])))}" for position in run)
        parts.append(f'<polyline class="series" points="{points}"/>')
    return parts


def _runs_with_values(values: np.ndarray, places: np.ndarray) -> list[list[int]]:
    """The positions of `values` that have a value, in runs whose `places` follow one
    another."""
    runs: list[list[int]] = []
    for position in np.flatnonzero(~np.isnan(values)).tolist():
        if runs and places[position] == places[runs[-1][-1]] + 1:
            runs[-1].append(position)
        else:
            runs.append([position])
    return runs


def _flags_by_point(panel: ChartPanel) -> dict[int, list[str]]:
    """The run rules that flag each point of a panel, by the point's position."""
    flags = {}
    for rule, positions in panel.signals.items():
        for position in positions:
            flags.setdefault(position, []).append(rule)
    return flags


def _control_point(panel: ChartPanel, position: int, label: str, size: int,
                   rules: list[str], place: int, frame: Frame) -> str:
    """One point of a control chart, at `place` across, with its tooltip: a diamond where it
    lies beyond its limits, a ringed dot where another run rule flags it, else a dot."""
    value = float(panel.points[position])
    across = x_of(frame, place)
    down = y_of(frame, value)
    words = f"{label}: {panel.statistic} {number_text(value)}, {count_of(size, 'row')}"
    if not math.isnan(panel.upper[position]):
        words += (f"; limits {number_text(float(panel.lower[position]))} to "
                  f"{number_text(float(panel.upper[position]))}")
    for rule in rules:
        words += f"; {RUN_RULE_TOOLTIPS[rule]}"
    tooltip = f"<title>{escaped_text(words)}</title>"
    if BEYOND_THE_LIMITS in rules:
        half = DIAMOND_HALF
        return (f'<path class="point flagged" d="M{px(across)} {px(down - half)}'
                f'l{half} {half}l-{half} {half}l-{half} -{half}z">{tooltip}</path>')
    point_class = "point"
    radius = 2.5
    if rules:
        point_class = "point signal"
        radius = 4.5
    return (f'<circle class="{point_class}" cx="{px(across)}" cy="{px(down)}" '
            f'r="{radius}">{tooltip}</circle>')


def _subgroup_axis(frame: Frame, labels: list[str], places: np.ndarray) -> list[str]:
    """The axis under a control chart's panel: about six of its subgroups' labels, the first
    among them, each at its place and, but for the gaps, evenly spaced."""
    bottom = frame.top + frame.height
    parts = [line_mark("axis", frame.left, bottom, frame.left + frame.width, bottom)]
    last = int(places[-1])
    step = max(1, math.ceil(last / 5))
    targets = list(range(0, last + 1, step))
    if targets[-1] != last and last - targets[-1] < step / 2:
        targets[-1] = last
    shown: list[int] = []
    for target in targets:
        # The subgroup nearest an even spacing, unless a gap brings two too close to read.
        nearest = int(np.abs(places - target).argmin())
        if not shown or places[nearest] - places[shown[-1]] > step / 2:
            shown.append(nearest)
    for position in shown:
        parts.append(text_mark(x_of(frame, places[position]), bottom + 15,
                               cut_text(labels[position], 12), anchor="middle"))
    parts.append(text_mark(frame.left + frame.width / 2, bottom + 34, SUBGROUP_AXIS,
                       "axis-title", anchor="middle"))
    return parts


def _control_rows(panel: ChartPanel, labels: list[str], sizes: np.ndarray
                  ) -> list[dict[str, object]]:
    """One panel's rows of the chart's table: each subgroup's label, rows, point, centre,
    limits, and the rules that flag it."""
    flags = _flags_by_point(panel)
    return [{"panel": panel.statistic, "subgroup": label, "rows": int(sizes[position]),
             "point": float(panel.points[position]), "centre": float(panel.center[position]),
             "lower limit": float(panel.lower[position]),
             "upper limit": float(panel.upper[position]),
             "flagged by": ", ".join(flags.get(position, []))}
            for position, label in enumerate(labels)]


# --- The Periods' timeline strip ----------------------------------------------------------


def period_timeline_chart(table: TimeTable, periods: TimelinePeriods,
                          artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """The Periods the search proposes on a timeline (the strip a periods Report opens
    on): `table` is `period_search.time_table`'s and `periods`
    `period_search.timeline_periods`'s. Each Period is a block from its first week's Monday
    to the next Period's, on a straight-line map of the days, labelled under the strip; a
    boundary the cross-check puts more than a week away is marked, since it may move."""
    step_days = _days_a_step(table)
    firsts = periods.starts[periods.count]
    day_of_step = (table.starts - table.starts[0]).astype(np.int64)
    total_days = int(day_of_step[-1]) + step_days
    frame = Frame(left=24 + SIDE_TITLE_ROOM, top=24, width=WIDTH - 48 - SIDE_TITLE_ROOM,
                   height=28, x_low=0.0, x_high=float(total_days))
    rows = _period_rows(table, firsts, periods.fragile)
    title = f"Period by {table.grain}: the {len(firsts)} proposed"
    x_title = f"{table.grain}, in time order"
    source = source_line_of(drawn_for, table.predictors, int(table.rows.sum()), 0,
                            artifact_id)
    parts = [svg_start("period-timeline", WIDTH, 136, artifact_id, title, source),
             side_title(SIDE_TITLE_X, frame.top + frame.height / 2, "Period", 60.0)]
    for position, row in enumerate(rows):
        parts += _period_block(row, table.grain, position, firsts, day_of_step, total_days,
                               frame)
    parts += _month_axis(table.starts[0], total_days, frame, below=28)
    parts.append(text_mark(frame.left + frame.width / 2, frame.top + frame.height + 76,
                           x_title, "axis-title", anchor="middle"))
    parts.append("</svg>")
    grain = "Weeks start on Monday"
    if table.grain == "day":
        grain = "Each day stands alone"
    caption = (f"Each block is one Period the search proposes, from its first {table.grain} to "
               f"the next Period's, its length to scale. {grain}, since the calendar the "
               f"business keeps isn't known. A dashed line marks a boundary that a "
               f"second method, clustering neighbouring {table.grain}s, puts more than a week "
               f"away, so it may move. {_dropped_sentence(table)}")
    data = pd.DataFrame(rows)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title,
                            caption=caption.strip(), n=int(table.rows.sum()), data=data,
                            svg="".join(parts))
    method = (f"The exact search's best {len(firsts)} Periods of at least 3 {table.grain}s; "
              f"the runner-up count is {periods.runner_up} Periods")
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, PERIOD_TIMELINE_CSS], x_title=x_title, y_title="Period",
                 series=["Period"], legend=[], source_line=source)


def _days_a_step(table: TimeTable) -> int:
    """How many days one step of the time table spans: 7 for a week, 1 for a day."""
    if table.grain == "day":
        return 1
    return 7


def _period_rows(table: TimeTable, firsts: list[int], fragile: list[int]
                 ) -> list[dict[str, object]]:
    """Each Period's row of the timeline's table: its name, the first day of its first and
    last week (or its first and last day), its weeks (or days), its rows, and whether the
    cross-check moves its first boundary."""
    grain = table.grain
    ends = [*firsts[1:], len(table.starts)]
    rows = []
    for position, (first, end) in enumerate(zip(firsts, ends, strict=True)):
        rows.append({"period": f"Period {position + 1}",
                     f"first {grain}": str(table.starts[first]),
                     f"last {grain}": str(table.starts[end - 1]),
                     f"{grain}s": end - first,
                     "rows": int(table.rows[first:end].sum()),
                     "boundary moves in the cross-check": first in fragile and first > 0})
    return rows


def _period_block(row: dict[str, object], grain: str, position: int, firsts: list[int],
                  day_of_step: np.ndarray, total_days: int, frame: Frame) -> list[str]:
    """One Period's block on the strip, its label under it, and its boundary's mark where the
    cross-check moves it."""
    start = int(day_of_step[firsts[position]])
    end = total_days
    if position + 1 < len(firsts):
        end = int(day_of_step[firsts[position + 1]])
    left = x_of(frame, start)
    width = x_of(frame, end) - left
    words = (f"{row['period']}: from the {grain} of {row[f'first {grain}']} to the {grain} of "
             f"{row[f'last {grain}']}, {row[f'{grain}s']} {grain}s, "
             f"{count_of(int(row['rows']), 'row')}")
    shade = f"period-{position % PERIOD_SHADES + 1}"
    parts = [f'<rect class="period {shade}" x="{px(left)}" y="{px(frame.top)}" '
             f'width="{px(width)}" height="{px(frame.height)}">'
             f"<title>{escaped_text(words)}</title></rect>"]
    if width >= 20:
        parts.append(text_mark(left + width / 2, frame.top + frame.height + 16,
                               f"P{position + 1}", "label", anchor="middle"))
    if row["boundary moves in the cross-check"]:
        parts.append(f'<line class="fragile" x1="{px(left)}" y1="{px(frame.top - 8)}" '
                     f'x2="{px(left)}" y2="{px(frame.top + frame.height + 4)}"><title>The '
                     "cross-check puts this boundary more than a week away: it may move."
                     "</title></line>")
    return parts


def _month_axis(first_day: np.datetime64, total_days: int, frame: Frame, *, below: float
                ) -> list[str]:
    """A time axis `below` px under `frame`, whose x counts the days from `first_day`: a tick
    and label at the first day of each month, or of every third or sixth month for a longer
    time."""
    bottom = frame.top + frame.height + below
    parts = [line_mark("axis", frame.left, bottom, frame.left + frame.width, bottom)]
    first_month = first_day.astype("datetime64[M]")
    last_month = (first_day + np.timedelta64(total_days - 1, "D")).astype("datetime64[M]")
    one_month = np.timedelta64(1, "M")
    months = np.arange(first_month + one_month, last_month + one_month)
    every = 1
    if len(months) > 12:
        every = 3
    if len(months) > 36:
        every = 6
    for month in months[::every]:
        across = x_of(frame, int((month.astype("datetime64[D]") - first_day).astype(int)))
        parts.append(line_mark("axis", across, bottom, across, bottom + 4))
        number_of_month = int(month.astype(int)) % 12
        year = 1970 + int(month.astype(int)) // 12
        parts.append(text_mark(across, bottom + 16, f"{MONTH_NAMES[number_of_month]} {year}",
                           anchor="middle"))
    return parts


def _dropped_sentence(table: TimeTable) -> str:
    """A caption's sentence naming the steps left out for being cut by the data's first or
    last date."""
    if not table.dropped:
        return ""
    names = ", ".join(str(start) for start in table.dropped)
    return (f"Left out, cut by the data's first or last date: the {table.grain}s starting "
            f"{names}.")


# --- A weekly line --------------------------------------------------------------------------


def weekly_line_chart(dates: pd.Series, values: pd.Series, artifact_id: str, *,
                      drawn_for: DrawnFor, group: pd.Series | None = None,
                      taken_by: str | None = None) -> Chart:
    """A line through one point for each week of the dates `dates`, weeks running from Monday
    to Sunday: by default the mean of the measure `values` over the week's rows. It is drawn
    on a time axis where equal spans of days take equal widths; a week with no rows breaks
    the line. With `group`, a category as a pandas Categorical of at most 8 levels holding
    rows, one for each of the `PERIOD_SHADES` line shades the Periods' graphs also use (a
    caller groups the rest first), one line for each level that holds rows, in its levels'
    order, with a legend.
    Each Series is named for its column; a row missing any of them is left out. Where each
    row is already a week's value, `taken_by` says how the week's rows were taken into it
    (one of `forecasting.WAYS`: "sum", "mean" or "count"). The title, axis, method and table
    then name that, not a mean of the week's rows, and the table counts no rows."""
    days = days_of(dates, str(dates.name))
    measured = values.to_numpy(dtype=np.float64, na_value=np.nan)
    columns = [str(values.name), str(dates.name)]
    codes = np.zeros(len(values), dtype=np.int64)
    names = [str(values.name)]
    point = _week_point_of(str(values.name), taken_by)
    title = f"{sentence_start(point.axis_title)} by week of {dates.name}"
    if group is not None:
        codes = group.cat.codes.to_numpy().astype(np.int64)
        columns.append(str(group.name))
        names = [str(level) for level in group.cat.categories]
        title = f"{title}, by {group.name}"
    present = (days != MISSING_DAY) & ~np.isnan(measured) & (codes >= 0)
    rows = int(present.sum())
    source = source_line_of(drawn_for, columns, rows, len(values) - rows, artifact_id)
    x_title = f"week of {dates.name}, from Monday"
    y_title = in_units_of(point.axis_title, str(values.name), drawn_for)
    left_out = left_out_sentence(len(values) - rows, f"lacking {' or '.join(columns)}")
    if rows == 0:
        data = pd.DataFrame(columns=[*columns[2:], *point.columns])
        return no_values_chart("weekly-line", artifact_id, title, data, left_out,
                               [FRAME_CSS, WEEKLY_LINE_CSS], x_title=x_title, y_title=y_title,
                               source=source, series=names[:1])
    counts, means, mondays = _weekly_means(days[present], measured[present], codes[present],
                                           len(names))
    drawn = np.flatnonzero(counts.sum(axis=1) > 0)
    if len(drawn) > PERIOD_SHADES:
        raise ValueError(f"A weekly line draws at most {PERIOD_SHADES} lines, one for each "
                         "level of its group: group the rest first.")
    names = [names[level] for level in drawn]
    counts, means = counts[drawn], means[drawn]
    line, week = np.nonzero(counts)
    data = pd.DataFrame({"week": mondays[week].astype(str), "rows": counts[line, week],
                         point.column: means[line, week]})[point.columns]
    if group is not None:
        data.insert(0, str(group.name), np.array(names, dtype=object)[line])
    caption = (f"Each point is {point.caption}, weeks running from Monday to Sunday, and its "
               "line joins neighbouring weeks; a week with no rows breaks the line."
               f"{_lines_sentence(group, names)}")
    method = (f"{count_of(len(mondays), 'week')} from Monday {mondays[0]}; each point "
              f"{point.method}")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title,
                            caption=f"{caption} {left_out}", n=rows, data=data,
                            svg=_weekly_line_svg(means, counts, names, mondays[0], artifact_id,
                                                 title=title, source=source, x_title=x_title,
                                                 y_title=y_title, point=point))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, WEEKLY_LINE_CSS], x_title=x_title, y_title=y_title,
                 series=names, legend=names if group is not None else [], source_line=source)


@dataclass(frozen=True, kw_only=True)
class WeekPoint:
    """What a weekly line's point is, as `_week_point_of` words it.

    `column` names its data column, and its tooltip names it the same; `axis_title` is what
    its value axis, and its title, call it. `caption` says what a point is, and `method` what
    it holds. `counts_rows` is whether its tooltip and table give the week's rows it was
    taken from."""

    column: str
    axis_title: str
    caption: str
    method: str
    counts_rows: bool

    @property
    def columns(self) -> list[str]:
        """The weekly line's table's columns after any group's: the week, the week's rows
        where it counts them, and the point's value."""
        return ["week", *(["rows"] if self.counts_rows else []), self.column]


def _week_point_of(name: str, taken_by: str | None) -> WeekPoint:
    """A weekly line's point for the measure `name`: a week's `taken_by` of it where each row
    is already a week's value, or the mean of the week's rows where `taken_by` is None."""
    if taken_by is None:
        return WeekPoint(column="mean", axis_title=f"mean {name}",
                         caption=f"the mean {name} of a week's rows",
                         method="the mean of its week's rows", counts_rows=True)
    return WeekPoint(column=taken_by, axis_title=f"{taken_by} of {name}",
                     caption=f"a week's {taken_by} of {name}", method=f"its week's {taken_by}",
                     counts_rows=False)


def _lines_sentence(group: pd.Series | None, names: list[str]) -> str:
    """What a weekly line's caption says of the lines of `group`, whose drawn levels are
    `names`: one line for each, and where the last is "Other", which levels it holds."""
    if group is None:
        return ""
    if names[-1].startswith("Other ("):
        return (f" The {len(names) - 1} levels of {group.name} with the most rows each have "
                f"their own line, and the rest are counted together as {names[-1]}.")
    return f" Each level of {group.name} has its own line."


def _weekly_means(days: np.ndarray, values: np.ndarray, codes: np.ndarray, line_count: int
                  ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each line's rows and mean in each week from the first week of `days` to the last, weeks
    running from Monday, from each row's day number, value and line's code: the rows and the
    means (NaN for a week with none) as arrays of a row for each line and a column for each
    week, and each week's Monday as a date."""
    mondays = mondays_of(days)
    first_monday = int(mondays.min())
    weeks = (mondays - first_monday) // 7
    week_count = int(weeks.max()) + 1
    keys = codes * week_count + weeks
    size = line_count * week_count
    counts = np.bincount(keys, minlength=size).reshape(line_count, week_count)
    sums = np.bincount(keys, weights=values, minlength=size).reshape(counts.shape)
    means = np.full(counts.shape, np.nan)
    np.divide(sums, counts, out=means, where=counts > 0)
    every_monday = (first_monday + 7 * np.arange(week_count)).astype("datetime64[D]")
    return counts, means, every_monday


def _weekly_line_svg(means: np.ndarray, counts: np.ndarray, names: list[str],
                     first_monday: np.datetime64, artifact_id: str, *, title: str,
                     source: str, x_title: str, y_title: str, point: WeekPoint) -> str:
    """A weekly line's SVG, headed `title` and its Source line `source`: each line of `means`
    (a row of weekly means for each of `names`) through its weeks' points, each point at the
    middle of its week with its tooltip, a month axis under the plot titled `x_title`, the
    y axis titled `y_title`, and a legend to its right where there are two lines or more.
    Each point's tooltip names its value as `point` says, and counts its rows where `point`
    does."""
    legend_width = 0.0
    if len(names) > 1:
        legend_width = 30 + label_width(names) + 16
    total_days = means.shape[1] * 7
    low, high, ticks = nice_range(float(np.nanmin(means)), float(np.nanmax(means)))
    frame = Frame(left=64, top=16, width=WIDTH - 80 - legend_width, height=240, x_low=0.0,
                  x_high=float(total_days), y_low=low, y_high=high)
    height = frame.top + frame.height + 64
    parts = [svg_start("weekly-line", WIDTH, height, artifact_id, title, source)]
    parts += y_axis(frame, ticks, y_title)
    entries = []
    for line, name in enumerate(names):
        shade = line % PERIOD_SHADES + 1
        dashed = ""
        if line % 2:
            dashed = " dashed"
        across = x_of(frame, np.arange(means.shape[1]) * 7 + 3.5)
        down = y_of(frame, np.nan_to_num(means[line]))
        for run in _runs_with_values(means[line], np.arange(len(means[line]))):
            points = " ".join(f"{px(across[week])},{px(down[week])}" for week in run)
            parts.append(f'<polyline class="line line-{shade}{dashed}" points="{points}">'
                         f"<title>{escaped_text(name)}</title></polyline>")
        for week in np.flatnonzero(counts[line]):
            monday = first_monday + np.timedelta64(7 * int(week), "D")
            words = (f"{name}, week of {monday}: {point.column} "
                     f"{number_text(float(means[line, week]))}")
            if point.counts_rows:
                words += f", {count_of(int(counts[line, week]), 'row')}"
            parts.append(f'<circle class="point point-{shade}" cx="{px(across[week])}" '
                         f'cy="{px(down[week])}" r="2.5"><title>{escaped_text(words)}</title>'
                         "</circle>")
        entries.append((f'<line class="line line-{shade}{dashed}" x1="0" y1="0" x2="24" '
                        'y2="0"/>', cut_text(name)))
    parts += _month_axis(first_monday, total_days, frame, below=0)
    parts.append(f'<text class="axis-title" x="{px(frame.left + frame.width / 2)}" '
                 f'y="{px(frame.top + frame.height + 50)}" text-anchor="middle">'
                 f"{escaped_text(cut_text(x_title, int(frame.width / CHARACTER_WIDTH)))}"
                 "</text>")
    if len(names) > 1:
        parts.append(legend_marks(frame.left + frame.width + 16, frame.top + 8, entries))
    parts.append("</svg>")
    return "".join(parts)


# --- The week-by-week distance heatmap ----------------------------------------------------


def distance_heatmap_chart(table: TimeTable, periods: TimelinePeriods,
                           artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """How differently the Predictors are distributed in every two weeks: the
    search's distance matrix, each cell shaded in 7 even steps from 0 to the largest
    distance, darker for further apart, with the proposed Periods' boundaries drawn solid and
    the runner-up count's dashed. Each shade is one path. Past `MOST_HEATMAP_STEPS` steps (a
    long run at day grain), each cell is the median of a block of neighbouring steps, and
    the method says so. The data table gives the median distance between each two Periods;
    the Data packet's file holds every distance."""
    size = len(table.starts)
    block = math.ceil(size / MOST_HEATMAP_STEPS)
    pooled = _pooled(periods.distances, block)
    largest = float(pooled.max())
    cell = HEATMAP_SIDE / len(pooled)
    title = f"Distance by {table.grain}, by other {table.grain}"
    source = source_line_of(drawn_for, table.predictors, int(table.rows.sum()), 0,
                            artifact_id)
    parts = [svg_start("distance-heatmap", WIDTH, HEATMAP_TOP + HEATMAP_SIDE + 150,
                        artifact_id, title, source)]
    parts += _distance_cells(pooled, largest, cell)
    for count, line_class in ((periods.count, "boundary"),
                              (periods.runner_up, "boundary runner-up")):
        for first in periods.starts[count][1:]:
            parts += _boundary_lines(first / block * cell, line_class)
    parts += _heatmap_dates(table, block, cell, len(pooled))
    parts += _distance_key(largest, HEATMAP_TOP + HEATMAP_SIDE + 52)
    parts.append("</svg>")
    caption = (f"Each cell shades how differently the Predictors are distributed in one pair "
               f"of {table.grain}s, darker for further apart, from 0 to the largest distance: "
               "each Predictor's Wasserstein distance in its own standard deviations, summed "
               "over the Predictors. "
               f"Solid lines are the boundaries of the {periods.count} Periods proposed; "
               f"dashed, of the runner-up, {periods.runner_up} Periods. Light blocks along "
               f"the diagonal show runs of {table.grain}s whose distributions lie close.")
    method = "Summed Wasserstein distances of every Predictor, shaded in 7 even steps"
    if block > 1:
        method = (f"Summed Wasserstein distances of every Predictor, each cell the median of a "
                  f"block of {block} {table.grain}s, shaded in 7 even steps")
    data = _distance_table(table, periods.distances)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=int(table.rows.sum()), data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=method,
                 data_table=_period_distances_table(periods, size, table.grain),
                 css=[FRAME_CSS, DISTANCE_HEATMAP_CSS],
                 x_title=f"{table.grain}, from its first day",
                 y_title=f"other {table.grain}, from its first day",
                 series=list(BOUNDARY_SERIES), legend=list(BOUNDARY_SERIES),
                 source_line=source)


def _pooled(distances: np.ndarray, block: int) -> np.ndarray:
    """`distances` as drawn: as they are where `block` is 1, else each cell the median of a
    `block` by `block` square of them (the last ones smaller)."""
    if block == 1:
        return distances
    cells = math.ceil(len(distances) / block)
    pooled = np.zeros((cells, cells))
    for row in range(cells):
        for column in range(cells):
            square = distances[row * block:(row + 1) * block,
                               column * block:(column + 1) * block]
            pooled[row, column] = exact_quantiles(square.ravel(), [0.5])[0]
    return pooled


def _distance_cells(distances: np.ndarray, largest: float, cell: float) -> list[str]:
    """The heatmap's cells as one path per shade, each row's run of cells of one shade one
    rectangle, with a tooltip of the shade's range and its cells."""
    steps = np.ones(distances.shape, dtype=np.int64)
    if largest > 0:
        steps = np.minimum(SCALE_STEPS, 1 + np.floor(distances / largest * SCALE_STEPS)).astype(
            np.int64)
    runs = {step: [] for step in range(1, SCALE_STEPS + 1)}
    for row in range(len(distances)):
        start = 0
        for column in range(1, len(distances) + 1):
            if column == len(distances) or steps[row, column] != steps[row, start]:
                runs[int(steps[row, start])].append(
                    f"M{px(HEATMAP_LEFT + start * cell)} {px(HEATMAP_TOP + row * cell)}"
                    f"h{px((column - start) * cell)}v{px(cell)}"
                    f"h-{px((column - start) * cell)}z")
                start = column
    parts = []
    for step, rectangles in runs.items():
        if rectangles:
            reach = (f"{number_text(largest * (step - 1) / SCALE_STEPS)} to "
                     f"{number_text(largest * step / SCALE_STEPS)}")
            cells = int((steps == step).sum())
            parts.append(f'<path class="cells {scale_class_of(step)}" '
                         f'd="{"".join(rectangles)}"><title>Distance {reach}: '
                         f"{number_text(cells)} cells</title></path>")
    return parts


def _boundary_lines(at: float, line_class: str) -> list[str]:
    """A Period boundary `at` px into the grid, drawn down it and across it."""
    return [line_mark(line_class, HEATMAP_LEFT + at, HEATMAP_TOP, HEATMAP_LEFT + at,
                  HEATMAP_TOP + HEATMAP_SIDE),
            line_mark(line_class, HEATMAP_LEFT, HEATMAP_TOP + at, HEATMAP_LEFT + HEATMAP_SIDE,
                  HEATMAP_TOP + at)]


def _heatmap_dates(table: TimeTable, block: int, cell: float, cells: int) -> list[str]:
    """About five steps' first days along the grid's left and under it."""
    parts = []
    every = max(1, math.ceil(cells / 5))
    for position in range(0, cells, every):
        label = str(table.starts[position * block])
        middle = (position + 0.5) * cell
        parts.append(text_mark(HEATMAP_LEFT - 6, HEATMAP_TOP + middle + 4, label, anchor="end"))
        parts.append(text_mark(HEATMAP_LEFT + middle, HEATMAP_TOP + HEATMAP_SIDE + 16, label,
                           anchor="middle"))
    parts.append(text_mark(HEATMAP_LEFT + HEATMAP_SIDE / 2, HEATMAP_TOP + HEATMAP_SIDE + 34,
                       f"{table.grain}, from its first day", "axis-title", anchor="middle"))
    parts.append(side_title(SIDE_TITLE_X, HEATMAP_TOP + HEATMAP_SIDE / 2,
                            f"other {table.grain}, from its first day", HEATMAP_SIDE))
    return parts


def _distance_key(largest: float, top: float) -> list[str]:
    """The heatmap's key: each shade's range of distance, and what the lines are."""
    parts = [text_mark(HEATMAP_LEFT, top, "Distance, darker for further apart:", "label")]
    for step in range(1, SCALE_STEPS + 1):
        across = HEATMAP_LEFT + (step - 1) * 64
        parts.append(f'<rect class="swatch {scale_class_of(step)}" x="{px(across)}" '
                     f'y="{px(top + 8)}" width="14" height="12"/>')
        parts.append(text_mark(across + 18, top + 18,
                           f"{number_text(largest * step / SCALE_STEPS)}"))
    parts.append(text_mark(HEATMAP_LEFT, top + 40, "Each swatch's number is the top of its "
                                               "range."))
    parts.append(legend_marks(HEATMAP_LEFT, top + 58, [
        (line_mark("boundary", 0, 0, 24, 0), BOUNDARY_SERIES[0]),
        (line_mark("boundary runner-up", 0, 0, 24, 0), BOUNDARY_SERIES[1])]))
    return parts


def _distance_table(table: TimeTable, distances: np.ndarray) -> pd.DataFrame:
    """Every two steps' distance, the Data packet's table: each step's first day, and the
    other's."""
    labels = [str(start) for start in table.starts]
    size = len(labels)
    return pd.DataFrame({table.grain: np.repeat(labels, size),
                         f"other {table.grain}": np.tile(labels, size),
                         "distance": distances.ravel()})


def _period_distances_table(periods: TimelinePeriods, size: int, grain: str) -> str:
    """The HTML table of the median distance between the weeks (or days, at `grain` "day")
    of each two Periods, for the figure's closed section."""
    firsts = [*periods.starts[periods.count], size]
    names = [f"Period {position + 1}" for position in range(len(firsts) - 1)]
    rows = []
    for row in range(len(names)):
        medians = {"Period": names[row]}
        for column, name in enumerate(names):
            square = periods.distances[firsts[row]:firsts[row + 1],
                                       firsts[column]:firsts[column + 1]]
            medians[name] = exact_quantiles(square.ravel(), [0.5])[0]
        rows.append(medians)
    return page.data_table(pd.DataFrame(rows), f"The median distance between the {grain}s of "
                                              "each two Periods. Every distance is in the Data "
                                              "packet's file.")


# --- The Causal graph ---------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _DiagramLayout:
    """The dimensions and edge coordinates shared by the two diagrams."""

    width: float
    height: float
    top: float
    spans: list[int]
    ends: dict[tuple[str, str], tuple[float, float, float, float]]


def causal_graph_chart(graph: CausalGraph, findings: dict[str, list[str]],
                       artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """The Causal graph `graph` drawn as the Dashboard lays it out, each Node
    carrying its findings: the Nodes left to right in time order, each a box with its name,
    whether it holds the Target, has no Unit key or can't be measured, and the short lines of
    `findings` for it, by Node name (such as each exposure's effect under this graph); each
    edge an arc with its arrowhead, over the Nodes where it runs forward in time and under
    them where it runs against. A box shows its first `MOST_FINDING_LINES` findings, each cut
    to `LONGEST_FINDING` characters; its tooltip and the data table give them whole. The
    classes are the page module's `CAUSAL_GRAPH_CSS`. A diagram, it has one axis, across;
    its Source line names the graph's version with the data and draws no rows, since it
    draws the Nodes and the findings it is given."""
    names = [node.name for node in graph.nodes]
    unknown = [name for name in findings if name not in names]
    if unknown:
        raise ValueError(f"{graph.version} has no Node named {', '.join(unknown)}: findings "
                         f"are given for its Nodes, {', '.join(names)}.")
    heights = [_node_height(node, findings.get(node.name, []), graph) for node in graph.nodes]
    layout = _diagram_layout(names, graph.edges, heights)
    title = f"Node by time order: the Causal graph {graph.version}, with its findings"
    source = _causal_graph_source(graph, drawn_for, artifact_id)
    parts = [svg_start("causal-graph", layout.width, layout.height, artifact_id, title, source)]
    for (cause, effect), span in zip(graph.edges, layout.spans, strict=True):
        parts += _edge_marks(cause, effect, layout.ends[(cause, effect)], span)
    for position, node in enumerate(graph.nodes):
        parts.append(_node_marks(node, position, layout.top, heights[position],
                                 findings.get(node.name, []), graph))
    parts += _diagram_end(layout, CAUSAL_AXIS)
    caption = (f"{graph.version}, as drawn: each box is a Node, left to right in time order, "
               "the last holding the Target, and each arrow an edge from a Node to one it may "
               "affect. An arrow over the boxes runs forward in time; one under them runs "
               "against the order the Nodes are drawn in. Each box lists its findings; its "
               "tooltip and the table below give them whole.")
    data = pd.DataFrame([_node_row(node, position, graph, findings.get(node.name, []))
                         for position, node in enumerate(graph.nodes)])
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=len(names), data=data, svg="".join(parts))
    return Chart(artifact=artifact, method="Drawn as the Dashboard lays it out; n counts the "
                                          "Nodes",
                 data_table=page.data_table(data),
                 css=[FRAME_CSS, CAUSAL_GRAPH_CSS, GRAPH_SIZE_CSS],
                 x_title=CAUSAL_AXIS, y_title="", series=[graph.version], legend=[],
                 source_line=source)


def undirected_graph_chart(columns: list[str], edges: list[UndirectedEdge],
                           artifact_id: str, *, drawn_for: DrawnFor, rows_drawn: int,
                           rows_left_out: int) -> Chart:
    """Draw estimated partial correlations between number `columns` as undirected arcs.

    Each estimate holds the other number columns fixed. Thicker arcs show greater strength
    of either sign, with the magnitude at least `VISIBLE_PARTIAL_CORRELATION`. The chart's
    rows are the rows used for the fit.
    """
    positions = {name: position for position, name in enumerate(columns)}
    strengths = {}
    for edge in edges:
        if abs(edge.partial_correlation) >= VISIBLE_PARTIAL_CORRELATION:
            first, second = sorted((edge.first, edge.second), key=positions.__getitem__)
            strengths[first, second] = edge.partial_correlation
    pairs = list(strengths)
    box_height = _box_height(0)
    layout = _diagram_layout(columns, pairs, [box_height] * len(columns))
    title = "Partial correlations by number column"
    source = source_line_of(drawn_for, columns, rows_drawn, rows_left_out, artifact_id,
                            left_out_because="outside the rows used for the fit")
    parts = [svg_start("undirected-graph", layout.width, layout.height, artifact_id,
                       title, source)]
    for pair, span in zip(pairs, layout.spans, strict=True):
        first, second = pair
        correlation = strengths[pair]
        tooltip = f"{first} and {second}: partial correlation {number_text(correlation)}"
        width = 1 + 4 * abs(correlation)
        parts.append(_edge_arc(layout.ends[pair], span, tooltip, width=width))
    for position, column in enumerate(columns):
        parts += _node_box(column, position, layout.top, box_height, column)
        parts.append("</g>")
    parts += _diagram_end(layout, UNDIRECTED_AXIS)
    threshold = number_text(VISIBLE_PARTIAL_CORRELATION)
    caption = ("An arc shows an estimated association between two number columns while "
               "holding the others fixed. Thicker arcs show stronger associations "
               "of either sign. The chart draws values of "
               f"-{threshold} or lower and {threshold} or higher.")
    data = pd.DataFrame([(first, second, strengths[first, second]) for first, second in pairs],
                        columns=["first column", "second column", "partial correlation"])
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=rows_drawn, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method="Edges weighted by absolute partial correlation",
                 data_table=page.data_table(data), css=[FRAME_CSS, CAUSAL_GRAPH_CSS,
                                                       GRAPH_SIZE_CSS],
                 x_title=UNDIRECTED_AXIS, y_title="", series=["partial correlation"], legend=[],
                 source_line=source)


def _diagram_layout(names: list[str], edges: list[tuple[str, str]],
                    heights: list[float]) -> _DiagramLayout:
    """Place boxes in order, leaving room above and below them for their longest arcs."""
    positions = {name: position for position, name in enumerate(names)}
    spans = [positions[second] - positions[first] for first, second in edges]
    top = NODE_MARGIN + _arc_rise(max(spans, default=0))
    bottom = top + max(heights, default=0)
    below = _arc_rise(-min(spans, default=0))
    width = _node_left(max(len(names) - 1, 0)) + NODE_WIDTH + NODE_MARGIN
    height = bottom + below + NODE_MARGIN + DIAGRAM_AXIS_ROOM
    return _DiagramLayout(width=width, height=height, top=top, spans=spans,
                          ends=_edge_ends(edges, positions, top, heights))


def _diagram_end(layout: _DiagramLayout, axis: str) -> list[str]:
    """The diagram's axis title and closing SVG tag."""
    return [text_mark(layout.width / 2, layout.height - 8, axis, "axis-title",
                      anchor="middle"), "</svg>"]


def _causal_graph_source(graph: CausalGraph, drawn_for: DrawnFor, artifact_id: str) -> str:
    """The Causal graph's Source line: the graph's version after the data the run read, and
    every column attached to its Nodes; it draws no rows."""
    columns: list[str] = []
    for node in graph.nodes:
        for dataset in node.datasets:
            columns += [column for column in dataset.columns if column not in columns]
    datasets = list(drawn_for.datasets)
    if graph.version not in datasets:
        datasets.append(graph.version)
    return source_line_of(replace(drawn_for, datasets=datasets), columns, None, 0, artifact_id)


def _status_of(node: Node, graph: CausalGraph) -> str:
    """What a Node's box says under its name: that it holds the Target, can't be measured,
    or has no Unit key; empty for none of these."""
    if node is graph.nodes[-1]:
        return "Target"
    if not node.can_be_measured:
        return "can't be measured"
    if _is_keyless(node):
        return "no Unit key: joined by day"
    return ""


def _is_keyless(node: Node) -> bool:
    """Whether a measured Node has no Unit key in any of its datasets."""
    return bool(node.datasets) and all(dataset.unit_key is None for dataset in node.datasets)


def _box_lines(node: Node, findings: list[str], graph: CausalGraph) -> list[str]:
    """The lines a Node's box shows under its name: its status where it has one, then its
    first findings, cut short, and how many more there are."""
    lines = []
    status = _status_of(node, graph)
    if status:
        lines.append(status)
    lines += [cut_text(finding, LONGEST_FINDING) for finding in findings[:MOST_FINDING_LINES]]
    if len(findings) > MOST_FINDING_LINES:
        lines.append(f"and {len(findings) - MOST_FINDING_LINES} more")
    return lines


def _node_height(node: Node, findings: list[str], graph: CausalGraph) -> float:
    """How tall a Node's box is drawn: its name, then a line for each of its box's lines."""
    return _box_height(len(_box_lines(node, findings, graph)))


def _box_height(lines: int) -> float:
    """The diagram box's height including its name and additional lines."""
    return 34 + FINDING_LINE_HEIGHT * lines


def _arc_rise(span: int) -> float:
    """How far above the boxes (or below them) an edge's arc reaches, in px, for an edge
    `span` Nodes long: its control points sit a third further out than its peak."""
    if span <= 0:
        return 0.0
    return 0.75 * (ARC_RISE_FIRST + ARC_RISE_EACH * span)


def _node_left(position: int) -> float:
    """Where the box at `position` starts, in px."""
    return NODE_MARGIN + position * (NODE_WIDTH + NODE_GAP)


def _edge_ends(edges: list[tuple[str, str]], positions: dict[str, int], top: float,
               heights: list[float]
               ) -> dict[tuple[str, str], tuple[float, float, float, float]]:
    """Each arc's endpoints (x1, y1, x2, y2). Left-to-right arcs meet the tops of the boxes,
    with shorter arcs inside longer ones. Right-to-left arcs meet the bottoms."""
    leaving = {name: [] for name in positions}
    arriving = {name: [] for name in positions}
    for first, second in edges:
        span = positions[second] - positions[first]
        if span > 0:
            leaving[first].append((span, second))
            arriving[second].append((span, first))
    leaving_x = _slot_positions(leaving, positions, offset=0.95, spread=-0.4)
    arriving_x = _slot_positions(arriving, positions, offset=0.05, spread=0.4)
    ends = {}
    for first, second in edges:
        start, end = positions[first], positions[second]
        span = end - start
        if span > 0:
            x1 = leaving_x[first][second]
            x2 = arriving_x[second][first]
            ends[(first, second)] = (x1, top, x2, top)
        else:
            ends[(first, second)] = (_node_left(start) + 0.4 * NODE_WIDTH,
                                     top + heights[start],
                                     _node_left(end) + 0.6 * NODE_WIDTH, top + heights[end])
    return ends


def _slot_positions(slots: dict[str, list[tuple[int, str]]], positions: dict[str, int], *,
                    offset: float, spread: float) -> dict[str, dict[str, float]]:
    """Rank the forward arcs once per box, shortest first, and place their top endpoints.

    Outgoing arcs run from the rightmost slot inward. Incoming arcs run from the leftmost
    slot inward. The coordinates are keyed by box and the name at the arc's other end.
    """
    coordinates = {}
    for name, neighbors in slots.items():
        left = _node_left(positions[name])
        slot_x = {}
        for rank, (_, other) in enumerate(sorted(neighbors), start=1):
            share = rank / (len(neighbors) + 1)
            slot_x.setdefault(other, left + NODE_WIDTH * (offset + spread * share))
        coordinates[name] = slot_x
    return coordinates


def _edge_marks(cause: str, effect: str, ends: tuple[float, float, float, float],
                span: int) -> list[str]:
    """An edge's arc, from its cause's box to its effect's, and its arrowhead, each a path,
    with its tooltip: over the boxes where `span`, how many Nodes on the effect lies, is
    above 0, and under them where it runs against the time order."""
    _, _, x2, y2 = ends
    head_down = 8
    if span < 0:
        head_down = -8
    tooltip = f"An edge drawn from {cause} to {effect}"
    arc = _edge_arc(ends, span, tooltip)
    head = (f'<path class="arrowhead" d="M{px(x2)} {px(y2)}l-4 {-head_down}h8z">'
            f"<title>{escaped_text(tooltip)}</title></path>")
    return [arc, head]


def _edge_arc(ends: tuple[float, float, float, float], span: int, tooltip: str, *,
              width: float | None = None) -> str:
    """The path between two boxes, rising above them for a positive span."""
    x1, y1, x2, y2 = ends
    rise = ARC_RISE_FIRST + ARC_RISE_EACH * abs(span)
    control = min(y1, y2) - rise
    if span < 0:
        control = max(y1, y2) + rise
    arc = (f'<path class="edge" d="M{px(x1)} {px(y1)}C'
           f'{px(x1)} {px(control)} {px(x2)} {px(control)} {px(x2)} {px(y2)}">'
           f"<title>{escaped_text(tooltip)}</title></path>")
    if width is not None:
        return f'<g stroke-width="{px(width)}">{arc}</g>'
    return arc


def _node_marks(node: Node, position: int, top: float, height: float, findings: list[str],
                graph: CausalGraph) -> str:
    """A Node's group: its tooltip, its box, its name, and its box's lines."""
    classes = ["node"]
    if node is graph.nodes[-1]:
        classes.append("target")
    if _is_keyless(node):
        classes.append("keyless")
    tooltip = "\n".join([node.name, *_node_facts(node, graph), *findings])
    parts = _node_box(node.name, position, top, height, tooltip, classes=" ".join(classes))
    left = _node_left(position)
    for line, text in enumerate(_box_lines(node, findings, graph)):
        parts.append(text_mark(left + 8, top + 38 + FINDING_LINE_HEIGHT * line, text,
                           "findings"))
    parts.append("</g>")
    return "".join(parts)


def _node_box(name: str, position: int, top: float, height: float, tooltip: str, *,
              classes: str = "node") -> list[str]:
    """Start a diagram box's group with its tooltip, rectangle and name."""
    left = _node_left(position)
    return [f'<g class="{classes}"><title>{escaped_text(tooltip)}</title>',
            f'<rect x="{px(left)}" y="{px(top)}" width="{NODE_WIDTH}" '
            f'height="{px(height)}" rx="6"/>',
            text_mark(left + 8, top + 19, cut_text(name, LONGEST_NODE_NAME))]


def _node_facts(node: Node, graph: CausalGraph) -> list[str]:
    """What a Node's tooltip says of it before its findings: its status and its datasets."""
    facts = []
    status = _status_of(node, graph)
    if status:
        facts.append(status)
    facts += [_dataset_text(dataset) for dataset in node.datasets]
    return facts


def _dataset_text(dataset: AttachedDataset) -> str:
    """A dataset attached to a Node, as its tooltip and table say it."""
    key = "no Unit key"
    if dataset.unit_key is not None:
        key = f"Unit key {dataset.unit_key}"
    return f"{dataset.dataset}: {', '.join(dataset.columns)} ({key})"


def _node_row(node: Node, position: int, graph: CausalGraph, findings: list[str]
              ) -> dict[str, object]:
    """A Node's row of the graph's table: its place in time order, name, datasets, the Nodes
    with an edge drawn into it, and its findings whole."""
    causes = [cause for cause, effect in graph.edges if effect == node.name]
    return {"position": position + 1, "node": node.name,
            "can be measured": node.can_be_measured,
            "datasets": "; ".join(_dataset_text(dataset) for dataset in node.datasets),
            "edges drawn from": ", ".join(causes), "findings": "; ".join(findings)}
