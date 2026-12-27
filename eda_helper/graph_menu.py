"""The Graph menu: every kind of graph a person may ask a run's Report for in a Graph request,
with the column types it takes or the run table it draws from, and the drawing of each.

The menu is the shared rule data's `graph_menu` section (`rules.json`), so the Dashboard
offers the same kinds and computes a request's Artifact id by the same rule (its
`request_id`: the id's prefix, the order of the pieces it is built from, the word before
each and the prefix a table's id drops). Each kind takes a `y` column and maybe an `x`, each
a "number", a "category" or a "date" column as the Clean dataset opens it (`column_type_of`),
or draws from a Data packet table, by the start of its id, such as `table:calibration`. A kind
that takes a group splits its graph by a category's levels: up to `MOST_GROUP_LEVELS` levels,
and past that the `MOST_GROUP_LEVELS - 1` levels with the most rows (the top 7 of 8) and the
rest together as "Other". An experiment kind's group is instead the second Factor of a
designed experiment, drawn whole with all its levels.

`request_of` reads a Run file's `graphs` item as a Graph request with its Artifact id, made
by that rule from what it asks for, never its place in the list; a request naming the
Confirmation part is refused. `graph_chart` draws one request with the chart functions, from
the columns it names or from its run table, after the fit check: a kind that doesn't fit what
the request names is refused, naming the kinds that do. `request_problems` makes the same
checks before any step runs, from the column index's types, so `go()` refuses every request
the data can't draw at once, with no work lost; `datasets_requests_read` names the datasets a
run's requests read their columns from.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of, id_name_of, packet_files_of
from .cache import DATE_TYPES, MEASURE_TYPES, stated_sample
from .charts_distributions import (
    Chart,
    DrawnFor,
    box_plot_chart,
    groups_of,
    hexbin_chart,
    histogram_chart,
    level_counts_chart,
    qq_chart,
    quantile_bands_chart,
    two_category_heatmap_chart,
)
from .charts_experiment import (
    effects_pareto_chart,
    half_normal_chart,
    interaction_chart,
    main_effects_chart,
    term_effects_of,
)
from .charts_findings import calibration_curve_chart, effects_chart, weekly_line_chart
from .charts_models import model_curve_chart
from .charts_quality import pareto_chart
from .designs import Design, DesignEffects, design_of, effects_of
from .records import GraphRequest, ModelCurve
from .refusals import Refused, refuse
from .rules import RULES, sentence_of
from .run_file import MODEL_GRAPH_KIND, PARTS_NO_GRAPH_DRAWS, graph_model_parts
from .suite_distributions import FEWEST_VALUES, FITTED_ROWS, fit_normal
from .suite_models import model_name_of
from .suite_transforms import numbers_of

# The columns of a table of effects that its dot plot draws, as `effects_chart` takes them.
EFFECTS_COLUMNS = ("graph", "node", "exposure", "contrast", "estimate", "low", "high", "n",
                   "rows_left_out", "note")


@dataclass(frozen=True, kw_only=True)
class MenuKind:
    """One kind of the Graph menu: its `name`, as a Graph request names it, such as "box";
    its `title`, as a page shows it; its `purpose`, what it shows, in a sentence; the types
    of its `y` and `x` columns ("number", "category" or "date"; `x` None for a kind of one
    column, both None for a kind drawn from a run table), and whether its `x` may be left
    out (`x_optional`, as a Pareto counts a category's rows or, given a number `x`, sums it
    for each of the category's levels); whether
    it takes a `group`, and whether it needs one (`group_required`, as an interaction plot
    needs its second Factor); and the start of the id of the Data packet table it draws
    from, such as `table:calibration`, None for a kind drawn from columns. The Statistics
    guide's entry is named by `guide`, where the menu includes one."""

    name: str
    title: str
    purpose: str
    y: str | None
    x: str | None
    group: bool
    table: str | None
    x_optional: bool = False
    group_required: bool = False
    guide: str = ""


@dataclass(frozen=True, kw_only=True)
class ModelCurveDrawing:
    """A model curve and the counts for its Validation sample's Source line."""

    curve: ModelCurve
    rows_drawn: int
    rows_left_out: int
    yes_no: bool


# The Data packet's folder of tables, which a table's id starts with before its colon.
TABLE_FOLDER = "table"
# The shared rule data's Graph menu section.
MENU_RULES = RULES["graph_menu"]
# Every kind of the menu, in its order.
MENU = tuple(MenuKind(**row) for row in MENU_RULES["kinds"])
# The most levels a group draws: past this, the levels with the most rows, one fewer than
# this many (the top 7 of 8), and the rest together as "Other".
MOST_GROUP_LEVELS: int = MENU_RULES["most_group_levels"]
# How a request's Artifact id is made, which the Dashboard reads too: its prefix, the pieces
# it is built from in order (the kind first), the word before each that has one, and the
# prefix a run table's id drops.
_REQUEST_ID: dict[str, object] = MENU_RULES["request_id"]
REQUEST_ID_PREFIX: str = _REQUEST_ID["prefix"]
REQUEST_ID_ORDER: list[str] = _REQUEST_ID["order"]
REQUEST_ID_WORD_BEFORE: dict[str, str] = _REQUEST_ID["word_before"]
REQUEST_ID_TABLE_PREFIX: str = _REQUEST_ID["table_prefix"]


def request_of(item: dict[str, object], *, label: str = "graphs item") -> GraphRequest:
    """The Run file's `graphs` item `item`, which has already passed the Run file check, as a
    Graph request with its Artifact id. The id joins, through `artifacts.artifact_id_of`, in
    this order: the kind; the run table's id without its `table:`, for a request drawn from
    one; the `y` column; "by" and the `x` column; "by" and the group; the fitted model, where
    named; and the part drawn, where only one is. So a box graph of `delivery_days` by `site` is
    `graph:box-delivery_days-by-site`, and a calibration graph drawn from
    `table:calibration-late-logit` starts `graph:calibration-calibration-late-logit-`, the kind
    and then the table. Its parts in either order give one id, and moving it in the list
    keeps it. Model curves use Validation where included, even when both parts are named.
    A request naming Confirmation is refused, `label` naming it, such as "graphs item 2"."""
    parts = [str(part) for part in item["parts"]]
    if any(part in PARTS_NO_GRAPH_DRAWS for part in parts):
        refuse(sentence_of("run_file", "confirmation_part", label=label))
    kind = str(item["kind"])
    y, x, group, table = (_text_or_none(item[key]) for key in ("y", "x", "group", "table"))
    model = _text_or_none(item.get("model"))
    fit = graph_model_parts(model) if model else None
    id_table = None
    if table:
        id_table = table.removeprefix(REQUEST_ID_TABLE_PREFIX)
    one_part = None
    if len(set(parts)) == 1:
        one_part = parts[0]
    if kind == MODEL_GRAPH_KIND and "validation" in parts:
        one_part = "validation"
    pieces = {"kind": kind, "table": id_table, "y": y, "x": x, "group": group,
              "model": model_name_of(*fit) if fit else model, "part": one_part}
    first, *rest = REQUEST_ID_ORDER
    words: list[str] = []
    for slot in rest:
        if pieces[slot]:
            words += [REQUEST_ID_WORD_BEFORE.get(slot, ""), str(pieces[slot])]
    artifact_id = artifact_id_of(REQUEST_ID_PREFIX + id_name_of(str(pieces[first])), *words)
    return GraphRequest(kind=kind, y=y, x=x, group=group, parts=parts, table=table,
                        artifact_id=artifact_id, model=model)


def _text_or_none(value: object) -> str | None:
    """A `graphs` item's value `value` as text, or None where it names nothing."""
    if value is None:
        return None
    return str(value)


def datasets_requests_read(run_file: dict[str, object]) -> list[str]:
    """The folder names a run's Graph requests read their columns from: the first Clean
    dataset its Run file's `inputs` names, then its Derived sets; none where it names no
    Clean dataset."""
    inputs = run_file.get("inputs", {})
    if not inputs.get("clean_datasets"):
        return []
    return [str(name) for name in [*inputs["clean_datasets"][:1],
                                   *inputs.get("derived_sets", [])]]


def request_problems(item: dict[str, object], label: str,
                     column_types: dict[str, str] | None, read_from: str = "") -> list[str]:
    """Why the Run file's `graphs` item `item` can't be drawn, found before any step runs,
    each a sentence that starts with `label`, such as "graphs item 2": a request naming the
    Confirmation part, a kind off the menu, or a run table its kind doesn't draw from; and,
    where `column_types` gives the columns the requests read by their type in the column
    index (None before a Clean dataset is written), a column none holds (`read_from` saying
    of what, such as "of clean-orders-1"), a kind that doesn't take its columns' types, or a
    group its kind doesn't take, that isn't a category column or that its kind needs and the
    request leaves out. Whether a step writes a run table, its columns, and whether a model
    uses the requested Predictor are checked when the Report draws the request."""
    try:
        request = request_of(item, label=label)
        kind = _menu_kind(request.kind)
        if request.table:
            _check_table_fits(kind, request.table)
        elif column_types is not None and kind.name != MODEL_GRAPH_KIND:
            missing = [column for column in columns_of(request) if column not in column_types]
            if missing:
                refuse(sentence_of("graph_menu", "no_column", column=missing[0],
                                   read_from=read_from, columns=", ".join(column_types)))
            _check_columns_fit(kind, request, {column: menu_type_of(column_types[column])
                                               for column in columns_of(request)})
    except Refused as refused:
        return [f"{label}: {refused}"]
    return []


def menu_type_of(column_type: str) -> str:
    """The type the menu reads a column of the column index's type `column_type` as, as
    `column_type_of` reads the column the Clean dataset opens: a date or timestamp as "date",
    a number or whole number as "number", and the rest, yes/no too, as "category"."""
    if column_type in DATE_TYPES:
        return "date"
    if column_type in MEASURE_TYPES:
        return "number"
    return "category"


def columns_of(request: GraphRequest) -> list[str]:
    """The columns `request` names, its `y`, `x` and group in that order, each once; for a
    request drawn from a run table, these are columns of that table, not all of them."""
    return list(dict.fromkeys(column for column in (request.y, request.x, request.group)
                              if column))


def kinds_that_fit(y_type: str, x_type: str | None) -> list[str]:
    """The kinds of the menu, in its order, drawn from a `y` column of the type `y_type` by an
    `x` column of the type `x_type` (None for no `x`, which a kind whose `x` is optional
    takes too)."""
    return [kind.name for kind in MENU
            if kind.table is None and kind.y == y_type
            and (kind.x == x_type or (x_type is None and kind.x_optional))]


def kinds_drawn_from(table_id: str) -> list[str]:
    """The kinds of the menu, in its order, drawn from the Data packet table `table_id`, such
    as `table:calibration-late-logit`."""
    return [kind.name for kind in MENU
            if kind.table is not None
            and (table_id == kind.table or table_id.startswith(f"{kind.table}-"))]


def run_tables_in(packet_folder: Path) -> list[dict[str, str]]:
    """Each table in the Data packet at `packet_folder` that a kind of the menu draws from,
    in id order, as the take-away Dashboard offers it: its id and a title naming the kind
    and the rest of the id, such as "Calibration curve table: late-logit"; none of its rows.
    None where the packet holds no such table, as before a run's first `go()`."""
    tables = []
    for path in sorted((packet_folder / TABLE_FOLDER).glob("*.csv")):
        table_id = f"{TABLE_FOLDER}:{path.stem}"
        if packet_files_of(table_id, packet_folder) != [path]:
            continue
        for kind in MENU:
            if kind.name in kinds_drawn_from(table_id):
                rest = table_id.removeprefix(kind.table).removeprefix("-")
                title = f"{kind.title} table: {rest}" if rest else f"{kind.title} table"
                tables.append({"id": table_id, "title": title})
                break
    return tables


def column_type_of(series: pd.Series) -> str:
    """The type the menu reads `series` as, a column as the Clean dataset opens it: "date"
    for dates and times, "number" for numbers, and "category" for the rest, a pandas
    Categorical (a yes/no column too), text or yes/no values."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_bool_dtype(series) or not pd.api.types.is_numeric_dtype(series):
        return "category"
    return "number"


def graph_chart(request: GraphRequest,
                data: dict[str, pd.Series] | pd.DataFrame | ModelCurveDrawing, *,
                drawn_for: DrawnFor, seed: int) -> Chart:
    """The graph `request` asks for, drawn with its Artifact id. Where it names no `table`,
    `data` maps each column name to its column as the Clean dataset opens it; where it names a
    `table`, `data` is that Data packet table, a DataFrame. A saved model supplies
    `ModelCurveDrawing` instead. It draws the evidence as given. `seed` seeds whatever it
    samples, such as a hexbin's dots. A kind off the menu, a kind that doesn't fit its columns
    or table, a missing column, or an invalid group is refused. A type misfit names the kinds
    that do fit."""
    kind = _menu_kind(request.kind)
    if kind.name == MODEL_GRAPH_KIND:
        if not isinstance(data, ModelCurveDrawing):
            refuse("A model curve needs a saved fit and its original Validation rows.")
        return model_curve_chart(data.curve, str(request.y), request.artifact_id,
                                 drawn_for=drawn_for, rows_drawn=data.rows_drawn,
                                 rows_left_out=data.rows_left_out, yes_no=data.yes_no)
    named = columns_of(request)
    read_from = "of the Clean dataset"
    if request.table:
        read_from = f"of {request.table}"
    missing = [column for column in named if column not in data]
    if missing:
        refuse(sentence_of("graph_menu", "no_column", column=missing[0], read_from=read_from,
                           columns=", ".join(str(column) for column in data)))
    if request.table:
        _check_table_fits(kind, request.table)
    else:
        _check_columns_fit(kind, request, {column: column_type_of(data[column])
                                           for column in named})
    return DRAWINGS[kind.name](kind, request, data, drawn_for, seed)


# --- The fit check ----------------------------------------------------------------------------


def _menu_kind(name: str) -> MenuKind:
    """The kind of the menu named `name`, refused where there is none."""
    for kind in MENU:
        if kind.name == name:
            return kind
    refuse(sentence_of("graph_menu", "unknown_kind", kind=name,
                       kinds=", ".join(kind.name for kind in MENU)))


def guide_entry_of(request: GraphRequest) -> str:
    """The Statistics guide entry for the requested graph, where the menu names one."""
    return _menu_kind(request.kind).guide


def _fitting_sentence(fitting: list[str]) -> str:
    """The sentence of a refusal naming the kinds that fit, or saying none does."""
    if not fitting:
        return sentence_of("graph_menu", "no_kind_fits")
    return sentence_of("graph_menu", "kinds_that_fit", kinds=", ".join(fitting))


def model_curve_alternatives(request: GraphRequest, column_types: dict[str, str]) -> str:
    """The kinds that can draw the request's columns without the fitted model."""
    fitting = []
    if request.y in column_types and request.x in column_types:
        fitting = kinds_that_fit(menu_type_of(column_types[request.y]),
                                 menu_type_of(column_types[request.x]))
    if fitting:
        return sentence_of("graph_menu", "model_curve_alternatives", kinds=", ".join(fitting))
    return sentence_of("graph_menu", "model_curve_no_alternative")


def _takes_text(kind: MenuKind) -> str:
    """What `kind` draws, as a refusal says it: "a number column by a category column", or
    "from the run table table:calibration-…"."""
    if kind.table is not None:
        return f"from the run table {kind.table}-…"
    if kind.x is None:
        return f"a {kind.y} column"
    if kind.x_optional:
        return f"a {kind.y} column, alone or by a {kind.x} column"
    return f"a {kind.y} column by a {kind.x} column"


def _check_table_fits(kind: MenuKind, table: str) -> None:
    """Refuse `kind` drawn from the run table `table` where it doesn't draw from it."""
    fitting = kinds_drawn_from(table)
    if kind.name not in fitting:
        refuse(sentence_of("graph_menu", "table_misfit", kind=kind.name, table=table,
                           fitting=_fitting_sentence(fitting)))


def _check_columns_fit(kind: MenuKind, request: GraphRequest, types: dict[str, str]) -> None:
    """Refuse `kind` drawn from the request's columns, of the menu's `types` by their names,
    where it doesn't take their types, and a group its kind doesn't take or that isn't a
    category column, and no group where its kind needs one."""
    y_type = types[request.y]
    given = f"{request.y} is a {y_type} column"
    x_type = None
    if request.x:
        x_type = types[request.x]
        given = f"{given} and {request.x} a {x_type} column"
    fitting = kinds_that_fit(y_type, x_type)
    if kind.name not in fitting:
        refuse(sentence_of("graph_menu", "misfit", kind=kind.name, takes=_takes_text(kind),
                           given=given, fitting=_fitting_sentence(fitting)))
    if not request.group:
        if kind.group_required:
            refuse(sentence_of("graph_menu", "needs_group", kind=kind.name))
        return
    if not kind.group:
        refuse(sentence_of("graph_menu", "takes_no_group", kind=kind.name,
                           group=request.group))
    group_type = types[request.group]
    if group_type != "category":
        refuse(sentence_of("graph_menu", "group_not_category", group=request.group,
                           column_type=group_type))


# --- Drawing ----------------------------------------------------------------------------------


def _categorical_of(series: pd.Series) -> pd.Series:
    """A category column as a pandas Categorical, as the Clean dataset opens one."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return series
    return series.astype("category")


def _codes_and_levels(series: pd.Series) -> tuple[np.ndarray, list[str], bool]:
    """A category column's codes (-1 where missing), its levels' names and whether its levels
    have an order."""
    categorical = _categorical_of(series)
    levels = [str(level) for level in categorical.cat.categories]
    return categorical.cat.codes.to_numpy(), levels, bool(categorical.cat.ordered)


def _capped_group(series: pd.Series) -> pd.Series:
    """A group's column with at most `MOST_GROUP_LEVELS` levels, those holding rows: past
    that, its `MOST_GROUP_LEVELS - 1` levels with the most rows, then "Other (k levels)" for
    the rest, as `groups_of` groups a category's levels."""
    codes, levels, ordered = _codes_and_levels(series)
    names, group_of_level = groups_of(levels, np.bincount(codes[codes >= 0],
                                                          minlength=len(levels)),
                                      ordered, most=MOST_GROUP_LEVELS - 1)
    capped = np.where(codes >= 0, group_of_level[np.maximum(codes, 0)], -1)
    return pd.Series(pd.Categorical.from_codes(capped, names), name=series.name)


# Each drawing takes the kind, the request, its columns by name or its run table, what it is
# drawn for and the seed of whatever it samples, and returns the request's graph; each is
# called after the fit check, so its columns or table fit its kind.


def _histogram(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
               drawn_for: DrawnFor, seed: int) -> Chart:
    """A histogram of the request's number column `y`."""
    return histogram_chart(numbers_of(data[request.y]), request.y, request.artifact_id,
                           drawn_for=drawn_for)


def _bar(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
         drawn_for: DrawnFor, seed: int) -> Chart:
    """The rows at each level of the request's category column `y`."""
    codes, levels, ordered = _codes_and_levels(data[request.y])
    return level_counts_chart(codes, levels, request.y, request.artifact_id,
                              drawn_for=drawn_for, ordered=ordered)


def _box(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
         drawn_for: DrawnFor, seed: int) -> Chart:
    """A box plot of the request's number column `y` for each level of its category `x`."""
    codes, levels, ordered = _codes_and_levels(data[request.x])
    return box_plot_chart(numbers_of(data[request.y]), codes, levels, request.y, request.x,
                          request.artifact_id, drawn_for=drawn_for, ordered=ordered)


def _weekly_line(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
                 drawn_for: DrawnFor, seed: int) -> Chart:
    """The weekly mean of the request's number column `y` by its date column `x`, a line for
    each level of its group where it names one, capped as `_capped_group` caps it."""
    group = None
    if request.group:
        group = _capped_group(data[request.group])
    return weekly_line_chart(data[request.x], data[request.y], request.artifact_id,
                             drawn_for=drawn_for, group=group)


def _binned_scatter(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
                    drawn_for: DrawnFor, seed: int) -> Chart:
    """The quantile bands of the request's number column `y` across bins of its number `x`."""
    return quantile_bands_chart(numbers_of(data[request.x]), numbers_of(data[request.y]),
                                request.x, request.y, request.artifact_id,
                                drawn_for=drawn_for)


def _hexbin(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
            drawn_for: DrawnFor, seed: int) -> Chart:
    """A hexbin of the request's number column `y` by its number `x`, with seeded dots."""
    return hexbin_chart(numbers_of(data[request.x]), numbers_of(data[request.y]), request.x,
                        request.y, request.artifact_id, seed, drawn_for=drawn_for)


def _heatmap(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
             drawn_for: DrawnFor, seed: int) -> Chart:
    """The rows at each pair of levels of the request's category columns `y` and `x`."""
    return two_category_heatmap_chart(_categorical_of(data[request.y]),
                                      _categorical_of(data[request.x]), request.artifact_id,
                                      drawn_for=drawn_for)


def _qq(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
        drawn_for: DrawnFor, seed: int) -> Chart:
    """The Q–Q plot of a normal distribution fitted to a seeded sample of the request's number
    column `y`'s values, as the distributions step samples a column; refused where it has
    fewer values than a fit needs."""
    column = data[request.y]
    sample = stated_sample(len(column), FITTED_ROWS, seed)
    sampled = numbers_of(column)[sample.rows]
    present = sampled[~np.isnan(sampled)]
    if len(present) < FEWEST_VALUES:
        refuse(sentence_of("graph_menu", "too_few_values", kind=kind.name, column=request.y,
                           least=FEWEST_VALUES, count=len(present)))
    return qq_chart(fit_normal(present), sample, request.y, request.artifact_id,
                    drawn_for=drawn_for)


def _calibration(kind: MenuKind, request: GraphRequest, data: pd.DataFrame,
                 drawn_for: DrawnFor, seed: int) -> Chart:
    """The calibration curve of the request's run table, headed by the table's name."""
    return calibration_curve_chart(data, request.table.removeprefix("table:"),
                                   request.artifact_id, drawn_for=drawn_for)


def _effects(kind: MenuKind, request: GraphRequest, data: pd.DataFrame,
             drawn_for: DrawnFor, seed: int) -> Chart:
    """The effects dot plot of the request's run table, its Target read from the table's id
    and its unit from the table's `units`."""
    target = request.table.removeprefix(f"{kind.table}-")
    units = data.get("units", pd.Series(dtype=object)).dropna().astype(str)
    units = units[units != ""]
    unit = f"the units of {target}"
    if len(units):
        unit = str(units.iloc[0])
    drawn = data[[column for column in EFFECTS_COLUMNS if column in data.columns]]
    return effects_chart(drawn.reset_index(drop=True), target, unit, request.artifact_id,
                         drawn_for=drawn_for)


def _pareto(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
            drawn_for: DrawnFor, seed: int) -> Chart:
    """The Pareto of the request's category column `y`: each level's rows, or, where it names
    a number column `x`, each level's sum of it."""
    codes, levels, _ = _codes_and_levels(data[request.y])
    if not request.x:
        return pareto_chart(codes, levels, request.y, request.artifact_id, drawn_for=drawn_for)
    return pareto_chart(codes, levels, request.y, request.artifact_id, drawn_for=drawn_for,
                        weights=numbers_of(data[request.x]), weight_column=request.x)


def _design_of(request: GraphRequest, data: dict[str, pd.Series]) -> Design:
    """The design of an experiment request's Factors: its `x`, and its group as the second
    where it names one, drawn with all their levels, never capped as a group of another kind
    is."""
    return design_of(data, [factor for factor in (request.x, request.group) if factor])


def _main_effects(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
                  drawn_for: DrawnFor, seed: int) -> Chart:
    """The main effects plot of the request's number Target `y` by its one or two Factors."""
    design = _design_of(request, data)
    return main_effects_chart(data, design, request.y, request.artifact_id,
                              drawn_for=drawn_for)


def _interaction(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
                 drawn_for: DrawnFor, seed: int) -> Chart:
    """The interaction plot of the request's number Target `y`: its Factor `x` across and a
    line for each level of its group, the second Factor."""
    design = _design_of(request, data)
    return interaction_chart(data, design, request.y, request.x, request.group,
                             request.artifact_id, drawn_for=drawn_for)


def _design_effects(request: GraphRequest, data: dict[str, pd.Series],
                    drawn_for: DrawnFor) -> DesignEffects:
    """The effects of the request's one or two Factors on its number Target `y`, each with
    its interval at the run's confidence level."""
    return effects_of(data, _design_of(request, data), request.y, level=drawn_for.level)


def _effects_pareto(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
                    drawn_for: DrawnFor, seed: int) -> Chart:
    """The Pareto of standardized effects of the request's Factors on its Target `y`."""
    return effects_pareto_chart(term_effects_of(_design_effects(request, data, drawn_for)),
                                request.artifact_id, drawn_for=drawn_for)


def _half_normal(kind: MenuKind, request: GraphRequest, data: dict[str, pd.Series],
                 drawn_for: DrawnFor, seed: int) -> Chart:
    """The half-normal plot of the effects of the request's Factors on its Target `y`,
    refused by `half_normal_chart` where the design isn't an unreplicated 2-level one."""
    return half_normal_chart(term_effects_of(_design_effects(request, data, drawn_for)),
                             request.artifact_id, drawn_for=drawn_for)


# The drawing of each kind of the menu, by its name.
DRAWINGS = {"histogram": _histogram, "box": _box, "bar": _bar, "weekly_line": _weekly_line,
            "binned_scatter": _binned_scatter, "hexbin": _hexbin, "heatmap": _heatmap,
            "qq": _qq, "calibration": _calibration, "effects": _effects, "pareto": _pareto,
            "main_effects": _main_effects, "interaction": _interaction,
            "effects_pareto": _effects_pareto, "half_normal": _half_normal}
