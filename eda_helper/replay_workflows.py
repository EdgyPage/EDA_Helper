"""What the Replay scripts of forecast, periods and describe are made from, read from the run
log alone: one script for each run, named for its Workflow. It gives the same as
`replay_estimates` does for effects and experiment (`Estimates`), and `replay_recipe` puts the
recipe together the same way.

The log holds a few of these runs' numbers and names the packet's table that holds the rest. So
each script makes those tables again too, by the names their rows give as evidence.
"""

from __future__ import annotations

from collections.abc import Iterable

from .artifacts import artifact_id_of
from .forecasting import INTERVAL_COLUMNS, MODEL_COLUMNS
from .period_search import id_name_of_parts
from .records import LogRow
from .refusals import refuse
from .replay_describe import (DESCRIBED, INTERVAL_NAMES, chart_name_of, fit_name_of,
                              group_name_of, pair_name_of, reading_name_of)
from .replay_estimates import (DatasetNeeded, Estimates, _columns_in, _datasets_used_in,
                               _estimates_or_reason, _first_row, _published, _required_of,
                               _rows_of, _step, _StepsAndNumbers, _versions_in)
from .replay_forecast import (BEFORE, EVERY_WEEK, HELD_OUT_WEEKS, NEWER_FILE, interval_name_of,
                              series_name_of)
from .replay_periods import (EVERY_ROW, HELD_OUT_YEAR, ON_VALIDATION, change_name_of,
                             day_groups_name_of, day_name_of, group_numbers_of, lead_name_of,
                             recurring_name_of, recurring_period_name_of, timeline_name_of)
from .run_log.log import standing_rows
from .steps_explore import CATEGORY_TYPES

FORECAST, PERIODS, DESCRIBE = "forecast", "periods", "describe"
# The Workflows whose runs have a script made here.
WORKFLOWS_TABULATING = (FORECAST, PERIODS, DESCRIBE)
_CHANGE_NUMBERS = (*INTERVAL_NAMES, "p_value", "adjusted_p_value")
_LEAD_NUMBERS = ("error_here", "error_overall", "large_miss_share", "low", "high",
                 "large_miss_share_overall", "largest_adjusted_p_value",
                 "gap_closed_by_columns")
# How the id of the table of a held-out year's changes starts, and that of the Leads.
_HELD_OUT_EFFECTS = "table:held-out-effects"
_LEADS = "table:leads"
# What a script of each kind says of itself in its opening.
_FORECAST_GIVEN = (
    "It takes as given what the run was told and chose: how to read each column, how a week is "
    "totalled, the weeks held out, and for each series the method kept and its shape. It works "
    "out again each week, each fit, the scores, the test for a pattern, and the weeks ahead "
    "with their intervals.")
_FORECAST_PARTS = (
    '"earlier" is the weeks before the Confirmation part: a method\'s scores on the '
    "Validation weeks, the test for a pattern, and how many standard errors each interval "
    "reaches (`interval_multiples`). With few Validation weeks the two can be nearly equal, "
    "and far from the 1.28 and 1.96 of a normal curve. "
    '"confirmation" is the held-out weeks, on which the method kept was scored once. '
    '"every week" is the forecast\'s first week, from a fit to all of them. Its `lower_80` to '
    "`upper_95` are the intervals of those multiples. The ones that start with `model_` are "
    "the method's own, which take its misses to follow a normal curve.")
_FORECAST_NOT_COVERED = (
    "the scores of the methods not kept",
    "how each method's shape was chosen")
_PERIODS_GIVEN = (
    "It takes as given what the run was told and found: how to read each column, which "
    "Predictors each search read, and where each Period along the timeline begins. It works "
    "out again each week's distributions, how clear the Periods are, each change between them, "
    "the tests named above, and the Leads.")
_PERIODS_PARTS = (
    "\"every row\" is each row a search read. \"held-out year\" is the last full year, on "
    "which Periods that recur each year are tested. \"validation\" is the Validation part, on "
    "which the Leads are found.")
_PERIODS_NOT_COVERED = (
    "the search along the timeline, with the distances between weeks it rests on, and the "
    "timeline test's p-value, which repeats that whole search on each shuffle",
    "each week's values and spread (the bands), and the control charts",
    "how the models that look for Leads missed each group that isn't a Lead",
    "each Target in each Period of an accepted column, where the run read one")
_DESCRIBE_GIVEN = (
    "It takes as given what the run was told and chose: how to read each column, which rows "
    "are described, which columns each section reads, and the seed of each random draw. It "
    "works out the tables again, a section of the Report at a time.")
_DESCRIBE_PARTS = (f"\"{DESCRIBED}\" is the rows of the parts the run described: the Training "
                   "part, unless the Run file asked for every part.")
_DESCRIBE_NOT_COVERED = (
    "the unusual rows",
    "the adjusted graph of the number columns",
    "adversarial validation, which asks a model to tell the parts apart, where the run did it",
    "the top terms of each text column, where there is one")
_TABLES_TOO = ("the Data packet's tables that hold these numbers, which are written beside "
               "this script and compared cell by cell")


def workflow_estimates_in(rows: list[LogRow]) -> dict[str, Estimates | str]:
    """What the script of a run of forecast, periods or describe is made from, by its name, from
    the run log's `rows`, or why it can't be made, as the end of a sentence. None for a run of
    another Workflow."""
    standing = standing_rows(rows)
    for action, name, make in (("series_built", FORECAST, _forecast_of),
                               ("periods_searched", PERIODS, _periods_of),
                               ("columns_described", DESCRIBE, _describe_of)):
        if any(row.action == action for row in standing):
            return {name: _estimates_or_reason(make, standing)}
    return {}


def _table_of(row: LogRow) -> str:
    """The name of the packet's table that `row` gives as evidence."""
    return _file_of(row.evidence)


def _file_of(artifact_id: str) -> str:
    """The name of the packet's file of the table with this id."""
    return f"{artifact_id.partition(':')[2]}.csv"


def _about(name: str, given: str, parts: str, covered: Iterable[str],
           not_covered: Iterable[str], **more: object) -> dict[str, object]:
    """What the script `name` says of itself, with where it writes its tables."""
    return {"makes": f"Make numbers of a {name} run again, and compare each with the run's. "
                     "They are listed under \"It makes these again\". This script is named "
                     "for the Workflow:",
            "given": given, "parts": parts,
            "covered": [each for each in covered if each],
            "not_covered": list(not_covered), "tables_folder": f"{name}-tables", **more}


def _dataset_needed(rows: list[LogRow], name: str, wanted: Iterable[str | None],
                    steps: list[dict[str, object]], **more: object) -> DatasetNeeded:
    """What a script reads of the Clean dataset `name`: the columns `wanted`, each once, for its
    `steps`. Refused for a column the dataset doesn't hold."""
    used = _datasets_used_in(rows)
    if name not in used:
        refuse(f"the run log doesn't say how {name} was read. Make a new run")
    columns = _columns_in(rows).get(name, {})
    needed = [each for each in dict.fromkeys(wanted) if each is not None]
    for each in needed:
        if each not in columns:
            refuse(f"the run log doesn't say how the column {each} of {name} was read. Make a "
                   "new run")
        if not columns[each]["is_in_dataset"]:
            refuse(f"it needs {each}, which a script can't make yet: {name} doesn't hold it, "
                   "so it was made after prepare. To get a script, make a new run without that "
                   "column")
    return DatasetNeeded(name=name, used=used[name], columns=columns, wanted=needed,
                         steps=steps, **more)


# --- forecast ---------------------------------------------------------------------------------


def _forecast_of(rows: list[LogRow]) -> Estimates:
    """What the script of a forecast is made from."""
    built = _rows_of(rows, "series_built")
    after: list[dict[str, object]] = []
    published: list[dict[str, object]] = []
    wanted: list[str | None] = []
    horizon = 0
    for row in built:
        how, date, grouping, horizon, unit_key = _required_of(
            row, "how", "date_column", "grouping_column", "horizon", "unit_key")
        # The Unit key only tells which newer rows the run has.
        wanted += [date, row.target, grouping, unit_key]
        after.append(_step("build_weekly_series", measure=row.target, how=how, date=date,
                           grouping=grouping, horizon=horizon, table=_table_of(row)))
        steps, numbers = _series_steps_and_numbers_of(rows, row.target)
        after += steps
        published += numbers
    after += [_step("forecast_from_newer_weeks"),
              _step("write_tables", folder=f"{FORECAST}-tables")]
    return Estimates(
        name=FORECAST, before=[_step("start_forecasts")],
        datasets=[_dataset_needed(rows, built[0].dataset, wanted, [], takes_newer_rows=True)],
        after=after, published=published, versions=_versions_in(rows),
        about=_about(
            FORECAST, _FORECAST_GIVEN, _FORECAST_PARTS, [
                "each measure's weekly series",
                "for each series, the scores of the method kept on the Validation and the "
                "Confirmation weeks, how many Confirmation weeks fell inside each interval, "
                "and the test for a pattern",
                f"the {horizon} weeks ahead of each series, with their intervals", _TABLES_TOO],
            _FORECAST_NOT_COVERED, reads_newer_rows=True, also=[
                "It can also forecast on from newer weeks. Name a CSV file of the newer rows, "
                "with the columns that `types` lists in the steps below, written as the Raw "
                "data has them:",
                f"    python {FORECAST}.py newer.csv",
                "If the run's last week wasn't over, it is made again from the Study's rows "
                "and the newer ones, and a row that is in both counts once. A week whose rows "
                "don't make it whole, such as the file's newest one before it is over, is "
                "left out: the script names it first, with how many rows that leaves out. "
                "Newer rows in earlier weeks aren't read. The script says how many weeks came "
                "in, warns of a week with no row, in the file or in one series, fits each "
                "method to every week in the shape it had, and writes the weeks ahead to "
                f"{NEWER_FILE}. The method isn't chosen again, so make a new run once much has "
                "come in. After the verdict, the last line says whether the newer weeks were "
                "used, and if not, why."]))


def _series_steps_and_numbers_of(rows: list[LogRow], measure: str) -> _StepsAndNumbers:
    """The step that forecasts each series of `measure` again, and what each published."""
    steps, published = [], []
    scored = {_required_of(row, "series")[0]: row for row in _rows_of(rows, "forecast_scored")
              if row.target == measure}
    made = {_required_of(row, "series")[0]: row for row in _rows_of(rows, "forecast_made")
            if row.target == measure}
    for row in _rows_of(rows, "forecast_method_kept"):
        if row.target != measure:
            continue
        series, kept, scores, shape, pairs = _required_of(row, "series", "kept", "scores",
                                                          "shape", "fourier_pairs")
        if series not in scored or series not in made:
            refuse(f"the run log doesn't hold the scores and the forecast of {measure}, "
                   f"{series}. Make a new run")
        about = series_name_of(measure, series)
        horizon, multiples, first = _required_of(made[series], "horizon", "interval_multiples",
                                                 "first_week_ahead")
        steps.append(_step("forecast_series", measure=measure, series=series, method=kept,
                           shape=shape, fourier_pairs=pairs, horizon=horizon,
                           table=_table_of(made[series])))
        published += _published(scores[kept], ("mae", "mase"), BEFORE, about)
        published += _published(row.parameters, ("pattern_p_value",), BEFORE, about)
        for level, multiple in multiples.items():
            published += _published({"interval_multiples": multiple}, ("interval_multiples",),
                                    BEFORE, interval_name_of(measure, series, level))
        published += _published(scored[series].parameters,
                                ("mae", "mase", "inside_80", "inside_95"), HELD_OUT_WEEKS,
                                about)
        published += _published(first, (*INTERVAL_COLUMNS, *MODEL_COLUMNS), EVERY_WEEK, about)
    return steps, published


# --- periods ----------------------------------------------------------------------------------


def _periods_of(rows: list[LogRow]) -> Estimates:
    """What the script of a periods run is made from."""
    searches = _rows_of(rows, "periods_searched")
    counted = {_required_of(row, "search")[0]: row
               for row in _rows_of(rows, "period_count_chosen")}
    names = list(dict.fromkeys(row.dataset for row in searches))
    datasets, published = [], []
    for name in names:
        steps: list[dict[str, object]] = []
        wanted: list[str | None] = []
        for row in searches:
            key, date, predictors, grouping = _required_of(row, "search", "date_column",
                                                           "predictors", "grouping_column")
            if row.dataset != name or key not in counted:
                continue
            wanted += [date, *predictors, grouping]
            made, numbers = _search_steps_and_numbers_of(
                rows, row, counted[key], _name_of_search(row, is_one_of_several=len(names) > 1))
            steps += made
            published += numbers
        made, numbers, read = _lead_steps_numbers_and_columns_of(rows, name)
        steps += made
        published += numbers
        if steps:
            datasets.append(_dataset_needed(rows, name, [*wanted, *read], steps))
    if not published:
        refuse("no search had enough weeks to find Periods in, so the run gives it no number "
               "to check")
    leads = "each Lead, with how far the models miss its rows and how far they miss all rows"
    return Estimates(
        name=PERIODS, before=[_step("start_searches")], datasets=datasets,
        after=[_step("write_tables", folder=f"{PERIODS}-tables")], published=published,
        versions=_versions_in(rows),
        about=_about(PERIODS, _PERIODS_GIVEN, _PERIODS_PARTS, [
            "how clear the Periods along each timeline are, and each change between two that "
            "were kept, with its interval",
            "the Periods that recur each year and the groups of days of the week, where the "
            "run found any, with the test of each that had enough data for one",
            leads if _rows_of(rows, "lead_offered") else "", _TABLES_TOO],
            _PERIODS_NOT_COVERED))


def _name_of_search(row: LogRow, *, is_one_of_several: bool) -> str:
    """What the script calls the search of `row`, with its Clean dataset where the run read
    several."""
    date, segment = _required_of(row, "date_column", "segment")
    name = f"{row.target} along {date}"
    if segment is not None:
        name += f", {segment}"
    return f"{row.dataset}: {name}" if is_one_of_several else name


def _search_steps_and_numbers_of(rows: list[LogRow], search: LogRow, counted: LogRow, name: str
                                 ) -> _StepsAndNumbers:
    """The steps that read one `search`'s weeks and check what it found, called `name`, and each
    number published of it."""
    key, date, predictors, segment, grouping = _required_of(
        search, "search", "date_column", "predictors", "segment", "grouping_column")
    grain, first_steps = _required_of(counted, "grain", "first_steps")
    group = {} if segment is None else {"segment": segment, "grouping": grouping}
    steps = [_step("build_time_table", search=name, date=date, predictors=predictors,
                   grain=grain, **group)]
    changes = [row for row in _rows_of(rows, "period_change_measured")
               if _required_of(row, "search") == [key]]
    published = []
    for row in changes:
        earlier, later, measure = _required_of(row, "earlier", "later", "measure")
        published += _published(row.parameters, _CHANGE_NUMBERS, _part_of_change(row),
                                change_name_of(name, row.column, earlier, later, measure))
    tables = {_part_of_change(row): _table_of(row) for row in changes}
    for row in _rows_of(rows, "periods_tested"):
        kind, tested, kept, confidence = _required_of(row, "kind", "tested", "kept",
                                                      "confidence")
        if _required_of(row, "search") != [key]:
            continue
        judged = {"search": name, "seed": _required_of(row, "seed")[0],
                  "confidence": confidence}
        if kind == "timeline":
            steps.append(_step("measure_timeline", first_steps=first_steps, kept=kept, **judged,
                               table=tables.get(EVERY_ROW)))
            published += _published(row.parameters, ("share_removed",), EVERY_ROW,
                                    timeline_name_of(name))
        elif kind == "recurring":
            first_weeks = row.parameters.get("first_weeks") or []
            if first_weeks:
                steps.append(_step("find_recurring", **judged,
                                   table=tables.get(HELD_OUT_YEAR)))
            for number, week in enumerate(first_weeks, start=1):
                published += _published(
                    {"first_weeks": week}, ("first_weeks",), EVERY_ROW,
                    recurring_period_name_of(name, number, len(first_weeks)))
            published += _published(row.parameters, ("share_removed", "p_value"),
                                    HELD_OUT_YEAR, recurring_name_of(name))
        elif tested:
            steps.append(_step("group_days", **judged))
            for day, number in group_numbers_of(row.parameters.get("day_groups") or []).items():
                published += _published({"day_groups": number}, ("day_groups",), EVERY_ROW,
                                        day_name_of(name, day))
            published += _published(row.parameters, ("share_removed", "p_value"), EVERY_ROW,
                                    day_groups_name_of(name))
    return steps, published


def _part_of_change(row: LogRow) -> str:
    """The rows the change of `row` was measured on: a held-out year's, or the search's own."""
    return HELD_OUT_YEAR if row.evidence.startswith(_HELD_OUT_EFFECTS) else EVERY_ROW


def _lead_steps_numbers_and_columns_of(
        rows: list[LogRow], dataset: str
        ) -> tuple[list[dict[str, object]], list[dict[str, object]], list[str | None]]:
    """The step that finds each Target's Leads by each Grouping column of `dataset` again, each
    number published of them, and the columns they read."""
    steps: dict[str, dict[str, object]] = {}
    published, read = [], []
    searches = [row for row in _rows_of(rows, "periods_searched") if row.dataset == dataset]
    dates = list(dict.fromkeys(_required_of(row, "date_column")[0] for row in searches))
    predictors = {row.target: _required_of(row, "predictors")[0] for row in searches}
    types = _columns_in(rows).get(dataset, {})
    for row in _rows_of(rows, "lead_offered"):
        if row.evidence != artifact_id_of(_LEADS, id_name_of_parts(dataset, row.target,
                                                                   row.column)):
            continue
        segment, models, unit_key, seed, confidence = _required_of(
            row, "segment", "models", "unit_key", "seed", "confidence")
        published += _published(row.parameters, _LEAD_NUMBERS, ON_VALIDATION,
                                lead_name_of(row.target, segment))
        if row.evidence in steps or row.target not in types:
            continue
        read += [row.target, *predictors[row.target], row.column, unit_key, *dates]
        steps[row.evidence] = _step(
            "find_leads", note=_sizes_of_leads_of(rows, row.evidence), target=row.target,
            target_type=types[row.target]["read_as"],
            predictors=predictors[row.target], grouping=row.column, unit_key=unit_key,
            dates=dates, models=models, seed=seed, confidence=confidence, table=_table_of(row))
    return list(steps.values()), published, read


def _sizes_of_leads_of(rows: list[LogRow], evidence: str) -> str:
    """How far the models miss each Lead of the table `evidence`, with its interval."""
    sentences = []
    for row in _rows_of(rows, "lead_offered"):
        if row.evidence != evidence:
            continue
        segment, share, low, high, overall, confidence = _required_of(
            row, "segment", "large_miss_share", "low", "high", "large_miss_share_overall",
            "confidence")
        sentences.append(
            f"{share:.1%} of the rows of {segment} were large misses ({confidence:.0%} "
            f"interval {low:.1%} to {high:.1%}), and {overall:.1%} of all rows.")
    return (f"In the run, {' '.join(sentences)} A large miss is one past the error that 90% of "
            "all rows stay under. These are for the model the Report shows.")


# --- describe ---------------------------------------------------------------------------------


def _describe_of(rows: list[LogRow]) -> Estimates:
    """What the script of a describe run is made from."""
    described = _first_row(rows, "columns_described")
    parts, count, types = _required_of(described, "parts", "rows", "types")
    after = [_step("start_results"),
             _step("keep_rows_described", parts=parts, rows_in_the_run=count)]
    published = []
    for make in (_distributions_of, _missing_of, _pairs_of, _overlap_of, _row_groups_of,
                 _drift_of, _charts_of, _capability_of):
        steps, numbers = make(rows, types)
        after += steps
        published += numbers
    after.append(_step("write_tables", folder=f"{DESCRIBE}-tables"))
    has_split_units = any(_required_of(row, "has_split_units")[0]
                          for row in _rows_of(rows, "capability_read"))
    return Estimates(
        name=DESCRIBE, before=[], datasets=[_dataset_needed(
            rows, described.dataset, types, [], has_split_units=has_split_units)],
        after=after, published=published, versions=_versions_in(rows),
        about=_about(DESCRIBE, _DESCRIBE_GIVEN, _DESCRIBE_PARTS, [
            "each measure's quantiles and the distributions fitted to it, and each category's "
            "levels",
            "how many values each column misses, and which go missing together",
            "how strongly each two columns go together, the pairs the Report leads with among "
            "them",
            "how much the columns overlap (VIF)",
            "the groups of rows alike" if _rows_of(rows, "row_groups_found") else "",
            "how each column's distribution differs between the parts and the years"
            if _rows_of(rows, "drift_compared") else "",
            "each weekly chart" if _rows_of(rows, "column_charted") else "",
            "each capability asked for" if _rows_of(rows, "capability_read") else "",
            _TABLES_TOO], _DESCRIBE_NOT_COVERED))


def _in_order(types: dict[str, str], names: Iterable[str]) -> list[str]:
    """Those of `names` that are columns of the Clean dataset, in its order."""
    wanted = set(names)
    return [name for name in types if name in wanted]


def _distributions_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that makes the distributions and levels again, and what each fit published."""
    measures, published = {}, []
    seed = None
    for row in _rows_of(rows, "distribution_chosen"):
        kept, seed = _required_of(row, "kept", "seed")
        measures[row.column] = {"type": types[row.column], "table": _table_of(row)}
        published += _published(row.parameters, ("skew",), DESCRIBED, row.column)
        for distribution, fit in kept.items():
            numbers = fit["parameters"] | {"aic": fit["aic"]}
            published += _published(numbers, tuple(numbers), DESCRIBED,
                                    fit_name_of(row.column, distribution))
    categories = [name for name, kind in types.items() if kind in CATEGORY_TYPES]
    return [_step("describe_distributions", measures=measures, categories=categories,
                  seed=seed)], published


def _missing_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that counts the missing values again, of which the log holds no number."""
    return [_step("count_missing", names=list(types))], []


def _pairs_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that measures the pairs again, and what each Headline pair published."""
    names, most_rows, seed, confidence = _required_of(
        _first_row(rows, "pairs_ranked"), "columns", "interval_rows", "seed", "confidence")
    headlines, published = [], []
    for row in _rows_of(rows, "headline_chosen"):
        pair = _required_of(row, "first", "second", "measure")
        headlines.append(pair)
        published += _published(row.parameters, INTERVAL_NAMES, DESCRIBED, pair_name_of(*pair))
    return [_step("measure_pairs", names=_in_order(types, names), most_rows=most_rows,
                  seed=seed, confidence=confidence, headlines=headlines)], published


def _overlap_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that measures the columns' overlap again, of which the log holds no number."""
    (names,) = _required_of(_first_row(rows, "collinearity_measured"), "columns")
    return [_step("measure_overlap", names=_in_order(types, names))], []


def _row_groups_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that groups the rows again, and how many each group had."""
    steps, published = [], []
    for row in _rows_of(rows, "row_groups_found"):
        measures, sizes, seed = _required_of(row, "columns", "group_rows", "seed")
        steps.append(_step("group_rows", measures=_in_order(types, measures), seed=seed))
        for number, size in enumerate(sizes, start=1):
            published += _published({"group_rows": size}, ("group_rows",), DESCRIBED,
                                    group_name_of(number))
    return steps, published


def _drift_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that compares the parts and the years again, of which the log holds no
    number."""
    steps = []
    for row in _rows_of(rows, "drift_compared"):
        names, date = _required_of(row, "columns", "date_column")
        steps.append(_step("compare_parts_and_years", names=_in_order(types, names), date=date))
    return steps, []


def _charts_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that charts each column again, and how many weeks the other limits left out."""
    charts, published = {}, []
    date = None
    for row in _rows_of(rows, "column_charted"):
        (date,) = _required_of(row, "date_column")
        charts[row.column] = _table_of(row)
        published += _published(row.parameters, ("outside_within_limits",), DESCRIBED,
                                chart_name_of(row.column))
    return [_step("chart_by_week", date=date, charts=charts)] if charts else [], published


def _capability_of(rows: list[LogRow], types: dict[str, str]) -> _StepsAndNumbers:
    """The step that reads each capability again, and each number of it."""
    steps, published = [], []
    for row in _rows_of(rows, "capability_read"):
        lower, upper, target, date, seed, confidence, readings = _required_of(
            row, "lower", "upper", "target", "date_column", "seed", "confidence", "readings")
        steps.append(_step("measure_capability", column=row.column, lower=lower, upper=upper,
                           target=target, date=date, seed=seed, confidence=confidence,
                           table=_table_of(row)))
        for reading in readings:
            published += _published(reading, INTERVAL_NAMES, DESCRIBED, reading_name_of(
                row.column, reading["measure"], reading["method"]))
    return steps, published
