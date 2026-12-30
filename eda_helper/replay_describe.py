"""The steps of a Replay script of describe, kept here as ordinary code to be read and tested.
`replay_script.write_script` copies those a script needs into its functions file, with all they
read in turn: each table is made by the Toolbox's own functions, letter for letter. Nothing in
the Toolbox calls these functions to make a result.

Each step makes one section of the Report again. A script hands these on from step to step:
`columns`, each column by its name, on the rows described alone once `keep_rows_described` has
run; and `numbers` and `tables` (`replay_tables`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .associations import association_matrix
from .cache import stated_sample
from .capability import capability_of
from .clean_dataset import PARTS
from .collinearity import condition_indices, pruning_proposals, vif_table
from .drift import psi_between_parts, psi_between_years
from .replay_tables import add_numbers
from .segments import cluster_segments_of
from .steps_describe import (_capability_table_of, _clusters_table_of,
                             _missing_tables_and_rows_of, _ranked_pairs_of,
                             _row_groups_table_of)
from .suite_control_charts import chart_table_of, weekly_chart_of
from .suite_distributions import (fits_of, fits_table_of, levels_table_of, quantiles_table_of)
from .suite_transforms import numbers_of

# What the result calls the rows described.
DESCRIBED = "rows described"
# What the run log calls an estimate and the ends of its interval.
INTERVAL_NAMES = ("estimate", "low", "high")


def keep_rows_described(columns: dict[str, pd.Series], split: dict[str, np.ndarray], *,
                        parts: list[str], rows_in_the_run: int) -> np.ndarray:
    """Keep in `columns` only the rows of the Split's `parts` that it didn't leave out, and give
    which those are."""
    codes = [PARTS.index(part) for part in parts]
    rows = np.flatnonzero(np.isin(split["part"], codes) & ~split["left_out"])
    for name in columns:
        columns[name] = rows_of_column(columns[name], rows).rename(name)
    compared = "as many as in the run"
    if len(rows) != rows_in_the_run:
        compared = f"where the run had {rows_in_the_run:,}"
    print(f"There are {len(rows):,} rows to describe, {compared}.")
    return rows


def describe_distributions(columns: dict[str, pd.Series],
                           numbers: dict[str, dict[str, dict[str, float]]],
                           tables: dict[str, pd.DataFrame], *,
                           measures: dict[str, dict[str, str]], categories: list[str],
                           seed: int | None) -> None:
    """Make each measure's quantiles, the distributions fitted to it, ranked by AIC, and each
    category's levels. `measures` gives each one's type and the packet's table of its fits."""
    tables["quantiles.csv"] = quantiles_table_of((name, columns[name]) for name in measures)
    for name, read in measures.items():
        fits = fits_of(numbers_of(columns[name]), read["type"], seed)
        tables[read["table"]] = fits_table_of(fits)
        add_numbers(numbers, DESCRIBED, name, {"skew": fits.skew})
        for fit in fits.fits:
            if fits.aic_ranks[fit.distribution] == 1:
                add_numbers(numbers, DESCRIBED, fit_name_of(name, fit.distribution),
                            fit.parameters | {"aic": fit.aic})
    if categories:
        tables["levels.csv"] = levels_table_of((name, columns[name]) for name in categories)


def count_missing(columns: dict[str, pd.Series], rows: np.ndarray,
                  tables: dict[str, pd.DataFrame], *, names: list[str]) -> None:
    """Count the missing values of each of `names`, and which go missing together."""
    counts, patterns, _ = _missing_tables_and_rows_of(
        ((name, columns[name]) for name in names), len(rows))
    tables |= {"missing-by-column.csv": counts, "missing-patterns.csv": patterns}


def measure_pairs(columns: dict[str, pd.Series], rows: np.ndarray,
                  numbers: dict[str, dict[str, dict[str, float]]],
                  tables: dict[str, pd.DataFrame], *, names: list[str], most_rows: int,
                  seed: int, confidence: float, headlines: list[list[str]]) -> None:
    """Measure how strongly each pair of `names` goes together, rank them, and give the
    strongest an interval, made on at most `most_rows` rows. `headlines` are the pairs the
    Report leads with, each with its measure."""
    sample = stated_sample(len(rows), most_rows, seed)

    def estimated(pair: tuple[str, str]) -> pd.DataFrame:
        return association_matrix({name: columns[name] for name in pair}, seed, None)

    def with_interval(pair: tuple[str, str]) -> pd.DataFrame:
        sampled = {name: rows_of_column(columns[name], sample.rows) for name in pair}
        return association_matrix(sampled, seed, confidence)

    table = _ranked_pairs_of(names, estimated, with_interval)
    tables["associations.csv"] = table
    by_pair = {(row["first"], row["second"], row["measure"]): row
               for row in table.to_dict("records")}
    for first, second, measure in headlines:
        if (first, second, measure) in by_pair:
            row = by_pair[first, second, measure]
            add_numbers(numbers, DESCRIBED, pair_name_of(first, second, measure),
                        {name: row[name] for name in INTERVAL_NAMES})


def rows_of_column(column: pd.Series, places: np.ndarray) -> pd.Series:
    """The rows of `column` at `places`, with no level that none of them has."""
    values = column.iloc[places].reset_index(drop=True)
    if isinstance(values.dtype, pd.CategoricalDtype):
        return values.cat.remove_unused_categories()
    return values


def measure_overlap(columns: dict[str, pd.Series], tables: dict[str, pd.DataFrame], *,
                    names: list[str]) -> None:
    """Measure how much each of `names` overlaps with the others together: its VIF, the
    condition indices, and the clusters of those that overlap."""
    read = {name: columns[name] for name in names}
    overlaps = [proposal.columns for proposal in pruning_proposals(read, names, [], "")]
    tables |= {"collinearity.csv": vif_table(read, names),
               "condition-indices.csv": condition_indices(read, names),
               "collinear-clusters.csv": _clusters_table_of(overlaps)}


def group_rows(columns: dict[str, pd.Series], numbers: dict[str, dict[str, dict[str, float]]],
               tables: dict[str, pd.DataFrame], *, measures: list[str], seed: int) -> None:
    """Group the rows alike in their `measures`, by k-means, and compare each group with the
    other rows."""
    table = pd.DataFrame({name: columns[name] for name in measures})
    groups, _ = cluster_segments_of(table, measures, seed)
    for number, group in enumerate(groups, start=1):
        add_numbers(numbers, DESCRIBED, group_name_of(number), {"group_rows": len(group.rows)})
    if groups:
        tables["row-groups.csv"] = _row_groups_table_of(table, measures, groups)


def compare_parts_and_years(columns: dict[str, pd.Series], split: dict[str, np.ndarray],
                            rows: np.ndarray, tables: dict[str, pd.DataFrame], *,
                            names: list[str], date: str | None) -> None:
    """Compare how each of `names` is distributed in the Validation and Confirmation parts with
    Training, and in each later year of `date` with the first, by the population stability index
    (PSI)."""
    part = split["part"][rows]
    tables["psi-between-parts.csv"] = psi_between_parts(columns, names, part).table
    if date is not None:
        tables["psi-between-years.csv"] = psi_between_years(columns, names, columns[date]).table


def chart_by_week(columns: dict[str, pd.Series],
                  numbers: dict[str, dict[str, dict[str, float]]],
                  tables: dict[str, pd.DataFrame], *, date: str, charts: dict[str, str]
                  ) -> None:
    """Chart each column of `charts` week by week along `date`: each week's mean, with limits
    from how far the means move from week to week, the packet's table that `charts` gives."""
    for name, table in charts.items():
        chart = weekly_chart_of(columns[name], columns[date], [])
        if chart is None:
            raise ValueError(f"{name} has a value in fewer than 2 weeks here, so it can't be "
                             "charted again.")
        tables[table] = chart_table_of(chart)
        if chart.outside_within_limits is not None:
            add_numbers(numbers, DESCRIBED, chart_name_of(name),
                        {"outside_within_limits": chart.outside_within_limits})


def measure_capability(columns: dict[str, pd.Series], split: dict[str, np.ndarray],
                       rows: np.ndarray, numbers: dict[str, dict[str, dict[str, float]]],
                       tables: dict[str, pd.DataFrame], *, column: str, lower: float | None,
                       upper: float | None, target: float | None, date: str | None,
                       seed: int, confidence: float, table: str) -> None:
    """Compare the measure `column` with its spec limits. The interval of the share outside them
    draws whole Units again, where the Split kept each in one part."""
    units = split.get("split_units")
    reading = capability_of(numbers_of(columns[column]), lower=lower, upper=upper,
                            target=target, dates=None if date is None else columns[date],
                            units=None if units is None else units[rows], seed=seed,
                            level=confidence)
    tables[table] = _capability_table_of(reading)
    for row in tables[table].to_dict("records"):
        add_numbers(numbers, DESCRIBED, reading_name_of(column, row["measure"], row["method"]),
                    {name: row[name] for name in INTERVAL_NAMES})


# --- Beside what the run published ------------------------------------------------------------


def fit_name_of(column: str, distribution: str) -> str:
    """What the result calls the `distribution` fitted to a column."""
    return f"{column}, {distribution}"


def pair_name_of(first: str, second: str, measure: str) -> str:
    """What the result calls a pair of columns as one `measure` gives it."""
    return f"{first} and {second}, {measure}"


def group_name_of(number: int) -> str:
    """What the result calls the group of rows of this `number`."""
    return f"group {number}"


def chart_name_of(column: str) -> str:
    """What the result calls the weekly chart of a column."""
    return f"{column}, week by week"


def reading_name_of(column: str, measure: str, method: str) -> str:
    """What the result calls one `measure` of a column's capability, read by `method`."""
    return f"{column}, {measure}, {method}"
