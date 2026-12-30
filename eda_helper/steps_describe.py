"""The steps of the `describe` Workflow, which describes each column of a Clean dataset and
how the columns relate, with no Target: each a plain function from `StepInputs` to
`StepResult` that writes nothing, in the order its Workflow (`workflows`) lists them.

1. `distributions` shows each column's whole distribution: a measure's quantiles and the
   families fitted to it, ranked by AIC, and a category's levels.
2. `missingness` profiles where values are missing: each column's count, and the patterns
   of columns missing together (`missing_data.missing_patterns`).
3. `associations` measures how strongly each pair of columns is associated, ranked by
   effect size, never by p-value, the 30 strongest with intervals at the run's level.
4. `collinearity` gives each column's VIF, the condition indices, and the clusters of
   columns that overlap.
5. `row_groups` finds groups of rows alike (`segments.cluster_segments_of`'s sampled
   clustering), each described with medians and percentage comparisons against the rest.
6. `unusual_rows_and_drift` is the step for finding unusual rows and measuring drift.
7. `weekly_charts` charts each measure and yes/no column week by week, when the data has a
   date.

**Rows.** Describe uses eligible Training rows unless the researcher selects the whole
eligible population. Only that wider analysis compares drift across parts and years.
The strongest pairs' intervals are made on a
stated sample of at most `INTERVAL_ROWS`; the sampled fits state their own sample sizes.

**Honesty.** describe tests nothing it was asked beforehand, so every finding is exploratory
and worded as an association, never as one column making another happen. Its findings are
description: no step makes a Proposal.

**The run log.** Each step but `missingness`, which only counts, adds what it read, chose and
left out (`steps_describe_run_log`).

**The Clean dataset.** A describe run describes one Clean dataset, the one the Run file's
`inputs.clean_datasets` names. The steps that read the Run file's `inputs` read it there.
`missingness` reads it from what `distributions` wrote
(`PROFILE`). A step opens one column of the part's rows at a time and holds one or two
(`missingness` holds a byte a row of each, where it is missing), except `collinearity` and
`row_groups`, which read their columns together, as their functions do.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of, artifact_of
from .associations import (MATRIX_COLUMNS, association_matrix, interval_holds,
                           strength_sentence_of)
from .capability import Capability, capability_of
from .cache import MEASURE_TYPES, count_levels, read_column_index, stated_sample
from .charts_findings import CONTROL_CHART_WORDS, no_value_sentence
from .clean_dataset import (CONFIRMATION, LEFT_OUT_COLUMN, PART_COLUMN, VALIDATION,
                            data_columns_of, eligible_part_rows, open_clean_dataset,
                            population_parts, read_split_units, rows_in_parts)
from .collinearity import VIF_FLAGS_SENTENCE, condition_indices, pruning_proposals, vif_table
from .graphical_models import gaussian_graphical_model_of
from .missing_data import MOST_PATTERNS, missing_patterns, unlisted_rows_sentence
from .run_log.lineage import read_lineage
from .records import (
    ArtifactData, Claim, LineageEntry, LogRow, Sample, StepInputs, StepResult,
)
from .refusals import refuse
from .report_results import TRANSFORM_PROPOSAL_PREFIX
from .run_file import capability_limits, population_text, whole_population
from .run_summary import weeks_of
from .segments import Segment, cluster_segments_of, row_group_contrasts_of
from .steps_describe_run_log import (
    HeadlinePairs, PairLeftOut, log_adjusted_graph, log_capability, log_chart,
    log_columns_described, log_distribution, log_drift, log_headlines, log_overlap, log_pairs,
    log_row_groups, log_top_terms, log_unusual_rows,
)
from .steps_explore_run_log import log_clean_datasets, log_columns_read, log_versions
from .steps_explore import (
    CATEGORY_TYPES, DATE_TYPES, PREDICTOR_TYPES, PSI_PARTS_ID, UNUSUAL_ROWS_ID, YES_NO_TYPES,
    add_drift_findings, add_unusual_row_findings,
)
from .steps_explore import SEED as EXPLORE_SEED
from .steps_prepare import TEXT_TYPE, WAS_MISSING_PREFIX
from .period_search import mondays_of
from .suite_control_charts import (
    ControlChart, WeeksOfRows, chart_table_of, day_count_columns_of, missing_weeks_sentence,
    weekly_chart_of,
)
from .suite_distributions import (
    DistributionFits,
    fits_of,
    fits_table_of,
    levels_table_of,
    quantiles_table_of,
)
from .suite_models import MOST_LEVELS
from .suite_transforms import numbers_of
from .text import number_text
from .text_features import TEXT_SAMPLE_ROWS
from .text_features import (PRIVACY_ROWS, PRIVACY_UNITS, TOP_TERM_RATIOS, stop_words_of,
                            top_terms_of)
from .wording import joined_as_list, sample_size_text

# The seed of every sample, bootstrap and clustering describe makes, stated with each.
SEED = 41
# What `distributions` writes for the later steps that don't read the Run file's inputs.
PROFILE = "profile:describe"
ASSOCIATIONS_ID = "table:associations"
VIF_ID = "table:collinearity"
GGM_ID = "table:gaussian-graphical-model"
GGM_FIT_ID = "profile:gaussian-graphical-model"
# What names one measure of one pair in the associations table, and its interval.
PAIR_KEYS = ["first", "second", "measure"]
INTERVAL_COLUMNS = ["low", "high", "interval method"]
# The pairs ranked first, measured with intervals.
TOP_PAIRS = 30
# The most pairs the Report leads with as its Principal findings.
MOST_HEADLINE_PAIRS = 5
# The most selected rows the strongest pairs' intervals are made on.
INTERVAL_ROWS = 200_000
# The columns of the types paired and measured for collinearity, every number and category:
# never an identifier, a date or the part.
# The columns charted week by week, as a week's mean or share of yes.
CHARTED_TYPES = (*MEASURE_TYPES, *YES_NO_TYPES)
# The start of a Run file's `suite.add` name that asks for a measure's capability, such as
# `capability:fill_time:7:13`, and the ids of what describe makes of each.
CAPABILITY_PREFIX = "capability:"
CAPABILITY_ID = "table:capability"
CAPABILITY_READ_ID = "profile:capability"
TOP_TERMS_ID = "table:top-terms"
ROW_GROUPS_ID = "table:row-groups"
# Each association measure's Statistics guide entry.
MEASURE_ENTRIES = {"Pearson r": "pearson-r", "Spearman rho": "spearman-rho",
                   "point-biserial r": "point-biserial",
                   "correlation ratio eta, bias-corrected": "correlation-ratio",
                   "Cramér's V, bias-corrected": "cramers-v"}
EXPLORATORY_SENTENCE = ("Exploratory: found by ranking every pair, it says the two columns go "
                        "together, not that either one sets the other.")


def distributions(inputs: StepInputs) -> StepResult:
    """Show each column's whole distribution, on the selected rows: each measure's quantiles
    and the families of distributions fitted to it, the best by AIC ranked first, and each
    category's levels."""
    dataset = _clean_dataset_of(inputs)
    rows = dataset.rows
    measures = _names_of(dataset, MEASURE_TYPES)
    categories = _names_of(dataset, CATEGORY_TYPES)
    result = StepResult(sizes={"p_m": len(measures)})
    result.artifacts.append(ArtifactData(
        id=PROFILE, kind="test result", title="What describe reads",
        caption=f"The Clean dataset {dataset.folder.name}, including its saved Split.",
        n=len(rows), data={"clean_dataset": dataset.folder.name,
                           "population": dataset.population}))
    log_clean_datasets(result.log_rows, inputs)
    log_columns_described(result.log_rows, dataset.folder.name, dataset.parts, len(rows),
                          dataset.types, PROFILE)
    # describe has no Target, so these rows name none.
    log_columns_read(result.log_rows, dataset.folder, [""],
                     dict.fromkeys(dataset.types, "describe describes every column of the "
                                                  "Clean dataset."))
    log_versions(result.log_rows, [""])
    result.artifacts.append(_quantiles_artifact(dataset, measures))
    for name in measures:
        values = numbers_of(_column_at(dataset.folder, name, rows))
        fits = fits_of(values, dataset.types[name], SEED)
        result.artifacts.append(_fits_artifact(name, fits, int(np.isnan(values).sum())))
        log_distribution(result.log_rows, name, fits, SEED, result.artifacts[-1].id)
        result.samples.append(fits.sample)
    if categories:
        result.artifacts.append(_levels_artifact(dataset.folder, rows, categories))
    return result


def missingness(inputs: StepInputs) -> StepResult:
    """Profile where values are missing, on the selected rows: how many in each column, and
    which columns go missing together."""
    dataset = _clean_dataset_of(inputs)
    rows = dataset.rows
    counts, patterns, missing_a_value = _missing_tables_and_rows_of(
        ((name, _column_at(dataset.folder, name, rows)) for name in dataset.types), len(rows))
    return StepResult(artifacts=[
        ArtifactData(
            id="table:missing-by-column", kind="table", title="Missing values in each column",
            caption="Each column's missing values and their share of the selected rows.",
            n=len(rows), data=counts),
        ArtifactData(
            id="table:missing-patterns", kind="table",
            title="Which columns go missing together",
            caption=" ".join(filter(None, [
                f"The most common sets of columns missing together, at most {MOST_PATTERNS}, "
                "most rows first, on the selected rows: a row is counted once, in the one set "
                "made of all the columns it misses.",
                unlisted_rows_sentence(patterns, missing_a_value)])),
            n=len(rows), data=patterns)])


def _missing_tables_and_rows_of(columns: Iterable[tuple[str, pd.Series]], rows: int
                                ) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """How many values each of `columns`, a name with its `rows` values, misses; which go
    missing together; and how many rows miss any."""
    counts = []
    # Each column as a byte a row, missing where it is, which is all `missing_patterns` reads
    # of it: every column is held at once, so never whole.
    marks = {}
    missing_a_value = np.zeros(rows, dtype=bool)
    for name, values in columns:
        missing = values.isna().to_numpy()
        missing_a_value |= missing
        counts.append({"column": name, "missing": int(missing.sum()),
                       "share": int(missing.sum()) / max(len(missing), 1)})
        marks[name] = pd.Series(pd.Categorical.from_codes(-missing.astype(np.int8),
                                                          categories=["present"]))
    return (pd.DataFrame(counts, columns=["column", "missing", "share"]),
            missing_patterns(marks), int(missing_a_value.sum()))


def associations(inputs: StepInputs) -> StepResult:
    """Measure how strongly each pair of columns is associated, on every selected row,
    ranked by effect size, never by p-value; the 30 strongest with intervals at the run's
    confidence level, made on a stated sample, each an exploratory claim."""
    level = intervals.confidence_of(inputs.run_file)
    dataset = _clean_dataset_of(inputs)
    rows = dataset.rows
    paired = [name for name in _names_of(dataset, PREDICTOR_TYPES)
              if name not in dataset.transformed]
    sample = stated_sample(len(rows), INTERVAL_ROWS, SEED)
    sampled_rows = rows[sample.rows]

    def estimated(pair: tuple[str, str]) -> pd.DataFrame:
        return _pair_matrix(dataset.folder, rows, pair, level=None)

    def with_interval(pair: tuple[str, str]) -> pd.DataFrame:
        return _pair_matrix(dataset.folder, sampled_rows, pair, level)

    table = _ranked_pairs_of(paired, estimated, with_interval)
    with_intervals = len(_strongest_rows(table))
    widest = max((count_levels(dataset.folder, name, rows) for name in paired
                  if dataset.types[name] in CATEGORY_TYPES), default=0)
    log: list[LogRow] = []
    log_pairs(log, table, _why_not_paired(dataset, paired), with_intervals=with_intervals,
              interval_rows=sample.size, level=level, seed=SEED, evidence=ASSOCIATIONS_ID)
    log_headlines(log, _headline_pairs(table, dataset.lineage), level, ASSOCIATIONS_ID)
    return StepResult(
        log_rows=log,
        artifacts=[ArtifactData(
            id=ASSOCIATIONS_ID, kind="table",
            title="How strongly each pair of columns goes together",
            caption=("Every pair of the number and category columns, each measured as its "
                     "two types call for, on every selected row it has both values in, ranked "
                     "by the size of its measure, never by a p-value; a column prepare made by "
                     "transforming another is left out, since it pairs as that column "
                     "does. The "
                     f"{number_text(TOP_PAIRS)} strongest pairs have a "
                     f"{intervals.level_text(level)} interval, made on "
                     f"{sample_size_text(sample)}. {EXPLORATORY_SENTENCE}"),
            n=len(rows), data=table)],
        claims=[_pair_claim(row, level, part=dataset.population)
                for row in _strongest_rows(table).to_dict("records")],
        samples=[sample], sizes={"p": len(paired), "k": widest, "n_selected": len(rows),
                                 "interval_pairs": with_intervals, "m_a": sample.size})


def _ranked_pairs_of(paired: list[str],
                     estimated: Callable[[tuple[str, str]], pd.DataFrame],
                     with_interval: Callable[[tuple[str, str]], pd.DataFrame]) -> pd.DataFrame:
    """Every pair of the columns `paired`, each measured by `estimated`, ranked by the size of
    its measure, the `TOP_PAIRS` strongest with the interval `with_interval` gives them."""
    estimates = _matrices_as_one([estimated(pair)
                                  for pair in itertools.combinations(paired, 2)])
    order = np.argsort(-estimates["estimate"].abs().to_numpy(dtype=float), kind="stable")
    estimates = estimates.iloc[order].drop(columns=INTERVAL_COLUMNS)
    measured = _matrices_as_one([with_interval((row["first"], row["second"]))
                                 for row in _strongest_rows(estimates).to_dict("records")])
    table = estimates.merge(measured[[*PAIR_KEYS, *INTERVAL_COLUMNS]], on=PAIR_KEYS,
                            how="left")[MATRIX_COLUMNS]
    table["interval method"] = table["interval method"].fillna("")
    return table


def collinearity(inputs: StepInputs) -> StepResult:
    """Find clusters of columns that overlap (collinearity), with each column's variance
    inflation factor (VIF) and the condition indices, on the selected rows. Its terms (`q`)
    are its design's: the constant, and each column's own (a category's levels but one).
    A missing indicator is left out, since it holds one value wherever its column has one,
    so on every row the overlap is measured on; so is a category of more than `MOST_LEVELS`
    levels, whose levels would take most of the design."""
    dataset = _clean_dataset_of(inputs)
    rows = dataset.rows
    columns = {}
    left_out = _why_type_not_read(dataset)
    for name in _names_of(dataset, PREDICTOR_TYPES):
        if name in dataset.indicators:
            source = joined_as_list(dataset.indicators[name])
            left_out[name] = (f"It marks where {source} is missing, so it holds one value on "
                              "every row the overlap is measured on.")
            continue
        if (dataset.types[name] in CATEGORY_TYPES
                and count_levels(dataset.folder, name, rows) > MOST_LEVELS):
            left_out[name] = (f"It has more than {number_text(MOST_LEVELS)} levels, too many "
                              "to measure beside the other columns.")
            continue
        columns[name] = _column_at(dataset.folder, name, rows)
    overlapping = list(columns)
    vifs = vif_table(columns, overlapping)
    overlaps = [proposal.columns
                for proposal in pruning_proposals(columns, overlapping, [], VIF_ID)]
    used = int(vifs["n"].iloc[0])
    log: list[LogRow] = []
    log_overlap(log, overlapping, left_out, overlaps, used, VIF_ID)
    return StepResult(log_rows=log, artifacts=[
        ArtifactData(
            id=VIF_ID, kind="table", title="Each column's variance inflation factor (VIF)",
            caption=("How many times each column's overlap with the other number and category "
                     "columns multiplies the variance of its estimated effect, on the selected "
                     f"rows that have every one. {VIF_FLAGS_SENTENCE}"),
            n=used, data=vifs),
        ArtifactData(
            id="table:condition-indices", kind="table", title="The condition indices",
            caption=("The condition indices of the columns, each scaled: over 30, with two or "
                     "more columns holding over half their variance on it, some columns nearly "
                     "cancel out."),
            n=used, data=condition_indices(columns, overlapping)),
        ArtifactData(
            id="table:collinear-clusters", kind="table",
            title="Clusters of columns that overlap",
            caption=("Each cluster holds columns flagged over a VIF of 5 that overlap each "
                     "other, around a column whose VIF is 10 or more: a model given them all "
                     "finds their effects hard to tell apart."),
            n=used, data=_clusters_table_of(overlaps))],
        sizes={"q": 1 + int(vifs["df"].sum())})


def _clusters_table_of(overlaps: list[list[str]]) -> pd.DataFrame:
    """Each cluster of columns that overlap, numbered from 1, a row for each column."""
    rows = []
    for number, names in enumerate(overlaps, start=1):
        rows += [{"cluster": number, "column": name} for name in names]
    return pd.DataFrame(rows, columns=["cluster", "column"])


def row_groups(inputs: StepInputs) -> StepResult:
    """Find groups of selected rows alike in their measures and compare each group's
    medians and shares with the other complete selected rows. Then, for each free-text
    column and each Grouping column, find the top terms of each level."""
    dataset = _clean_dataset_of(inputs)
    measures = _names_of(dataset, MEASURE_TYPES)
    result = StepResult(sizes={"p_m": len(measures)})
    result.artifacts.extend(_top_terms_artifacts(inputs, dataset, result.log_rows))
    if not measures:
        return result
    rows = dataset.rows
    table = pd.DataFrame({name: _column_at(dataset.folder, name, rows) for name in measures})
    groups, sample = cluster_segments_of(table, measures, SEED)
    result.sizes["m_groups"] = sample.size
    result.samples.append(sample)
    log_row_groups(result.log_rows, measures, [len(group.rows) for group in groups],
                   sample.size, SEED, ROW_GROUPS_ID if groups else "")
    if not groups:
        return result
    result.artifacts.append(ArtifactData(
        id=ROW_GROUPS_ID, kind="table", title="Groups of rows alike",
        caption=("Groups of selected rows alike in their measures, found by k-means on "
                 f"{sample_size_text(sample)} (seed {SEED}). Each group's medians and shares "
                 "describe how it differs from the other selected rows. "
                 "A row missing any measure is in no group."),
        n=sample.population, data=_row_groups_table_of(table, measures, groups)))
    return result


def _row_groups_table_of(table: pd.DataFrame, measures: list[str], groups: list[Segment]
                         ) -> pd.DataFrame:
    """Each of `groups` of the rows of `table` compared with the other complete rows, measure
    by measure."""
    complete = table.notna().all(axis=1).to_numpy()
    described = []
    for number, group in enumerate(groups, start=1):
        contrast = row_group_contrasts_of(table, measures, group.rows, complete)
        contrast.insert(0, "rows", len(group.rows))
        contrast.insert(0, "group", number)
        described.append(contrast)
    return pd.concat(described, ignore_index=True)


def unusual_rows_and_drift(inputs: StepInputs) -> StepResult:
    """Fit the adjusted graph and rank unusual selected rows, then compare parts and years.

    Use the source number and category columns and leave out copies made from other columns.
    Compare the rows of each assigned Split part.
    """
    dataset = _clean_dataset_of(inputs)
    predictors = [
        name for name in _names_of(dataset, PREDICTOR_TYPES)
        if name not in dataset.derived
    ]
    measures = [name for name in predictors if dataset.types[name] in MEASURE_TYPES]
    rows = dataset.rows
    columns = {name: _column_at(dataset.folder, name, rows) for name in predictors}
    # `rows` holds only the selected population's rows, so the scorer fits on every one.
    fit_rows = np.ones(len(rows), dtype=bool)
    result = StepResult(sizes={"p": len(predictors), "p_m": len(measures),
                               "n_selected": len(rows)})
    _add_adjusted_graph(result, dataset.folder, columns, measures, rows)
    named_methods = inputs.run_file.get("suite", {}).get("add", [])
    method = "mahalanobis" if "mahalanobis" in named_methods else "isolation_forest"
    found = add_unusual_row_findings(result, columns, predictors, fit_rows, method,
                                     positions=rows,
                                     whole_population=dataset.whole_population)
    log_unusual_rows(result.log_rows, found, method, is_named=method in named_methods,
                     seed=EXPLORE_SEED, evidence=UNUSUAL_ROWS_ID)
    if dataset.whole_population:
        dates = _names_of(dataset, DATE_TYPES)
        date = dates[0] if dates else None
        if date is not None:
            columns[date] = _column_at(dataset.folder, date, rows)
        part = open_clean_dataset(dataset.folder, [PART_COLUMN])[PART_COLUMN].array.codes[rows]
        level = intervals.confidence_of(inputs.run_file)
        add_drift_findings(result, columns, predictors, part, date, level)
        log_drift(result.log_rows, artifact_of(result, PSI_PARTS_ID), dataset.parts, date,
                  EXPLORE_SEED, level)
    return result


def _add_adjusted_graph(result: StepResult, folder: Path, columns: dict[str, pd.Series],
                        measures: list[str], rows: np.ndarray) -> None:
    """Save the adjusted associations and the information the Report needs to draw them."""
    units = _split_units_of(folder)
    fit = gaussian_graphical_model_of(
        {name: numbers_of(columns[name]) for name in measures},
        unit_codes=None if units is None else units[rows], seed=SEED,
    )
    caption = (f"Sample: {sample_size_text(fit.sample)}. "
               f"Rows with usable numbers in every column considered for the fit: "
               f"{number_text(fit.rows)}.")
    if fit.penalties_tried is not None:
        caption += (f" Cross-validation tried {number_text(fit.penalties_tried)} candidate "
                    "penalty settings. The Run summary estimates work using up to "
                    f"{number_text(fit.iteration_limit)} solver iterations per fit.")
    if fit.final_iterations is not None:
        caption += (f" The final fit took {number_text(fit.final_iterations)} solver "
                    "iterations.")
    edges = pd.DataFrame(
        [(edge.first, edge.second, edge.partial_correlation) for edge in fit.edges],
        columns=["first column", "second column", "partial correlation"],
    )
    result.artifacts.extend([
        ArtifactData(id=GGM_ID, kind="table", title="Adjusted associations of number columns",
                     caption=caption, n=fit.rows, data=edges),
        ArtifactData(id=GGM_FIT_ID, kind="test result", title="Gaussian graphical model fit",
                     caption=caption, n=fit.rows,
                     data={"columns": fit.columns, "selected rows": fit.sample.population,
                           "sample rows": fit.sample.size, "penalty": fit.penalty,
                           "reason": fit.why_not_fitted,
                           "penalties tried": fit.penalties_tried,
                           "iteration limit": fit.iteration_limit,
                           "final iterations": fit.final_iterations}),
    ])
    log_adjusted_graph(result.log_rows, fit, SEED, GGM_ID)
    result.samples.append(fit.sample)
    result.sizes.update(m_graphical=fit.rows,
                        graphical_lasso_calls=int(fit.penalties_tried is not None))
    if fit.penalties_tried is not None:
        # The shared formula uses one iteration factor for both CV and the final fit.
        result.sizes.update(graphical_lasso_penalties=fit.penalties_tried,
                            graphical_lasso_iterations=fit.iteration_limit)


def weekly_charts(inputs: StepInputs) -> StepResult:
    """Chart each measure and yes/no column week by week (control charts), on the selected
    rows, when the data has a date: the first of the Run file's period columns that is a date
    of the Clean dataset. Its weeks (`W`) are the weeks that date holds, or 0 with none. A
    column that counts the days since a date's first follows the calendar and isn't charted.
    Then read the capability of each measure the Run file's `suite.add` names a
    `capability:<column>:<LSL>:<USL>[:<target>]` for, against its spec limits."""
    dataset = _clean_dataset_of(inputs)
    sizes = {"p": len(dataset.types), "W": 0}
    dates = [name for name in inputs.run_file["columns"]["period_columns"]
             if dataset.types.get(name) in DATE_TYPES]
    date = dates[0] if dates else None
    rows = dataset.rows
    artifacts = []
    log: list[LogRow] = []
    if date is not None:
        days = _column_at(dataset.folder, date, rows)
        sizes["W"] = weeks_of(days)
        weeks = _weeks_by_part_of(dataset.folder, date, rows)
        day_counts = day_count_columns_of(dataset.lineage)
        for name in _names_of(dataset, CHARTED_TYPES):
            if name in day_counts:
                continue
            chart = weekly_chart_of(_column_at(dataset.folder, name, rows), days, [])
            if chart is not None:
                artifacts.append(_weekly_chart_artifact(
                    artifact_id_of("table:control-chart", name), name, chart, weeks,
                    rows_read="the selected rows"))
                log_chart(log, dataset.folder.name, name, chart, date, artifacts[-1].id)
    level = intervals.confidence_of(inputs.run_file)
    for name in inputs.run_file["suite"]["add"]:
        if name.startswith(CAPABILITY_PREFIX):
            table, request = _capability_artifacts(dataset, name, date, level)
            artifacts += [table, request]
            log_capability(log, table, request.data, level, SEED,
                           has_split_units=_split_units_of(dataset.folder) is not None)
    return StepResult(artifacts=artifacts, log_rows=log, sizes=sizes)


def _capability_reading_of(folder: Path, request: dict[str, object], level: float
                          ) -> tuple[np.ndarray, Capability]:
    """The selected values of the measure a capability request `request` (a
    `CAPABILITY_READ_ID` Artifact's data) names in the Clean dataset in `folder`, and their
    capability against its limits at confidence `level`: by weeks of its date where it names
    one, its share outside spec resampling the Split's Units where it has them. The one
    reading of capability, the step's and the Report's graph's."""
    rows = _population_rows(folder, request["parts"])
    values = numbers_of(_column_at(folder, str(request["column"]), rows))
    days = None
    if request["date"] is not None:
        days = _column_at(folder, str(request["date"]), rows)
    units = _split_units_of(folder)
    if units is not None:
        units = units[rows]
    return values, capability_of(values, lower=request["lower"], upper=request["upper"],
                                 target=request["target"], dates=days, units=units, seed=SEED,
                                 level=level)


def _capability_artifacts(dataset: _CleanDataset, name: str, date: str | None,
                          level: float) -> list[ArtifactData]:
    """The capability of the measure the `capability:` name `name` asks for, read on the
    selected rows with a value (and, with the period column `date`, a date): its table, the
    share outside spec first, and the request the Report reads to draw it."""
    column = name.split(":")[1]
    if dataset.types.get(column) not in MEASURE_TYPES:
        refuse(f"{name} asks for the capability of {column}, which isn't a number column (a "
               f"measure) of the Clean dataset {dataset.folder.name}. Name a number column, or "
               f"take {name} out of the Run file's suite.add, and call run.go() again.")
    lower, upper, target = capability_limits(name)
    request = {"column": column, "date": date, "lower": lower, "upper": upper,
               "target": target, "parts": dataset.parts}
    _, reading = _capability_reading_of(dataset.folder, request, level)
    rows_read = "selected rows with a value."
    if date is not None:
        rows_read = f"selected rows with a value and a date in {date}."
    caption = " ".join([f"The capability of {column} against its spec limits, on the "
                        f"{rows_read}", *reading.lines])
    return [ArtifactData(id=artifact_id_of(CAPABILITY_ID, column), kind="table",
                         title=f"Capability of {column}", caption=caption, n=reading.n,
                         data=_capability_table_of(reading)),
            ArtifactData(id=artifact_id_of(CAPABILITY_READ_ID, column), kind="test result",
                         title=f"What the capability of {column} read", caption=caption,
                         n=reading.n, data=request)]


def _capability_table_of(reading: Capability) -> pd.DataFrame:
    """A capability reading as a table, one measure a row with its interval and how it was
    read: the observed share outside spec first, in percent and parts per million, then each
    index."""
    rows = [("share outside spec (%)", "observed", reading.outside_percent),
            ("outside spec (parts per million)", "observed", reading.outside_ppm)]
    rows += [(name, "normal", estimate) for name, estimate in reading.indices.items()]
    if reading.z_bench is not None:
        rows.append(("Z.bench", "normal", reading.z_bench))
    if reading.percentile is not None:
        method = f"percentile method ({reading.percentile.source})"
        rows += [(name, method, estimate)
                 for name, estimate in reading.percentile.indices.items()]
    return pd.DataFrame({"measure": [name for name, _, _ in rows],
                         "method": [method for _, method, _ in rows],
                         "estimate": [estimate.estimate for _, _, estimate in rows],
                         "low": [estimate.low for _, _, estimate in rows],
                         "high": [estimate.high for _, _, estimate in rows]})


def _top_terms_artifacts(inputs: StepInputs, dataset: _CleanDataset, log: list[LogRow]
                         ) -> list[ArtifactData]:
    """For each free-text column and each Grouping column that is a category of the Clean
    dataset, the top terms of each level (`text_features.top_terms_of`), limited to selected
    rows and terms past the privacy floor. Each has a row in the `log`, which holds no term."""
    texts = _names_of(dataset, (TEXT_TYPE,))
    groupings = [name for name in inputs.run_file["columns"]["grouping_columns"]
                 if dataset.types.get(name) in CATEGORY_TYPES]
    if not texts or not groupings:
        return []
    level = intervals.confidence_of(inputs.run_file)
    training = np.arange(len(dataset.rows))
    units = _split_units_of(dataset.folder)
    if units is not None:
        units = units[dataset.rows]
    stop_words = stop_words_of(inputs.study_folder)
    tables = []
    for text in texts:
        # A Clean dataset holds its text as a category; the terms are read from its values.
        values = _column_at(dataset.folder, text, dataset.rows).astype(object)
        for grouping in groupings:
            groups = _column_at(dataset.folder, grouping, dataset.rows)
            if units is None:
                units = np.arange(len(groups))
            terms = top_terms_of(values, groups, units, training, level=level,
                                 stop_words=stop_words)
            rows_read = int(min(groups.iloc[training].notna().sum(), TEXT_SAMPLE_ROWS))
            floor = (f"at least {number_text(PRIVACY_ROWS)} rows of at least "
                     f"{number_text(PRIVACY_UNITS)} Units hold it")
            found = (f"The words of {text} that set each level of {grouping} apart: each "
                     "word's log-odds ratio, with its "
                     f"{intervals.level_text(level)} interval, found on "
                     f"{number_text(rows_read)} selected rows. {TOP_TERM_RATIOS} "
                     "A word shows only where its "
                     f"interval lies above 0 and {floor}, and digits, emails and web "
                     "addresses are masked first, so no text is shown as written. "
                     "Exploratory: a word goes with a level; it says nothing of why.")
            none = (f"No word of {text} set a level of {grouping} apart on the "
                    f"{number_text(rows_read)} selected rows read: a word shows only where "
                    f"its {intervals.level_text(level)} interval lies above 0 and {floor}.")
            tables.append(ArtifactData(
                id=artifact_id_of(TOP_TERMS_ID, f"{text}-by-{grouping}"), kind="table",
                title=f"The top terms of {text} by {grouping}",
                caption=found if len(terms) else none, n=rows_read, data=terms))
            log_top_terms(log, text, grouping, tables[-1], level)
    return tables


@dataclass(frozen=True, kw_only=True)
class _CleanDataset:
    """The Clean dataset a describe run reads: its folder; whether it reads the whole eligible
    population or the eligible Training rows, and those rows; each column's type, by name, every
    column but the Split's own (`clean_dataset.data_columns_of`), in its order, and the
    columns prepare made by transforming another, such as `distance_km_log`, and to mark
    where another is missing, such as `distance_km_was_missing`, each with the columns it was
    made from; and its Lineage."""

    folder: Path
    whole_population: bool
    rows: np.ndarray
    types: dict[str, str]
    transformed: dict[str, list[str]]
    indicators: dict[str, list[str]]
    derived: set[str]
    lineage: list[LineageEntry]

    @property
    def population(self) -> str:
        """The rows read, in words."""
        return population_text(self.whole_population)

    @property
    def parts(self) -> list[str]:
        """The Split's parts whose eligible rows are read."""
        return population_parts(self.whole_population)


def _clean_dataset_of(inputs: StepInputs) -> _CleanDataset:
    """The Clean dataset the run describes: the one the Run file's `inputs.clean_datasets`
    names, refused unless it names one; or, for a step that doesn't read the Run file's
    inputs, the one `distributions` read (`PROFILE`)."""
    if "inputs" in inputs.run_file:
        names = inputs.run_file["inputs"]["clean_datasets"]
        if len(names) != 1:
            refuse(f"A describe run describes one Clean dataset, and this Run file names "
                   f"{number_text(len(names))}. Name one in the Run file's "
                   'inputs.clean_datasets, such as ["clean-orders-1"], and call run.go() '
                   "again.")
        name = names[0]
    else:
        name = artifact_of(inputs.earlier["distributions"], PROFILE).data["clean_dataset"]
    folder = inputs.study_folder / name
    lineage, _ = read_lineage(folder)
    decided = {entry.column: entry for entry in lineage if entry.decision_id is not None}
    held = {entry["name"]: entry["type"] for entry in read_column_index(folder)["columns"]}
    types = {name: held[name] for name in data_columns_of(held)}
    whole = whole_population(inputs.run_file)
    rows = _population_rows(folder, population_parts(whole))
    return _CleanDataset(
        rows=rows, whole_population=whole,
        folder=folder, types=types,
        transformed={column: entry.raw_columns for column, entry in decided.items()
                     if entry.decision_id.startswith(TRANSFORM_PROPOSAL_PREFIX)},
        indicators={column: entry.raw_columns for column, entry in decided.items()
                    if entry.decision_id.startswith(WAS_MISSING_PREFIX)},
        lineage=lineage,
        derived={entry.column for entry in lineage
                 if not entry.left_as_it_was and entry.column not in entry.raw_columns})


def _names_of(dataset: _CleanDataset, kinds: tuple[str, ...]) -> list[str]:
    """The columns of `dataset` of the types `kinds`, in its order."""
    return [name for name, kind in dataset.types.items() if kind in kinds]


def _why_type_not_read(dataset: _CleanDataset) -> dict[str, str]:
    """Why each column of `dataset` that is neither a number nor a category isn't compared with
    the others."""
    return {name: f"It is typed {kind}, and only numbers and categories are compared."
            for name, kind in dataset.types.items() if kind not in PREDICTOR_TYPES}


def _why_not_paired(dataset: _CleanDataset, paired: list[str]) -> dict[str, str]:
    """Why each column of `dataset` is in no pair, given those `paired`."""
    left_out = _why_type_not_read(dataset)
    for name, sources in dataset.transformed.items():
        if name in dataset.types and name not in left_out:
            left_out[name] = (f"Prepare made it by transforming {joined_as_list(sources)}, so "
                              "it pairs as that column does.")
    if len(paired) == 1:
        left_out[paired[0]] = "There is no other number or category column to pair it with."
    return left_out


def _population_rows(folder: Path, parts: list[str]) -> np.ndarray:
    """Original positions of the eligible rows of the Split's `parts`."""
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    return np.flatnonzero(rows_in_parts(split, parts))


def _split_units_of(folder: Path) -> np.ndarray | None:
    """Each row's Split Unit in the Clean dataset in `folder`, where it carries them."""
    return read_split_units(folder, len(open_clean_dataset(folder, [PART_COLUMN])[PART_COLUMN]))


def _column_at(folder: Path, name: str, rows: np.ndarray) -> pd.Series:
    """The column `name` of the Clean dataset in `folder` on the rows at positions `rows`
    only, numbered from 0: the one copy of it a step holds."""
    values = open_clean_dataset(folder, [name])[name].iloc[rows].reset_index(drop=True)
    if isinstance(values.dtype, pd.CategoricalDtype):
        return values.cat.remove_unused_categories()
    return values


def _quantiles_artifact(dataset: _CleanDataset, measures: list[str]) -> ArtifactData:
    """Each measure on the selected population."""
    folder, rows = dataset.folder, dataset.rows
    return ArtifactData(
        id="table:quantiles", kind="table", title="The quantiles of each measure",
        caption=(f"Each measure's median and quantiles from the {dataset.population}. A "
                 "skewed measure is read by these, not by its mean."),
        n=len(rows),
        data=quantiles_table_of((name, _column_at(folder, name, rows)) for name in measures))


def _fitted_on_text(sample: Sample, missing: int) -> str:
    """The rows describe's or explore's distribution fits read of a column, of the `sample`
    drawn for them: those with a value, where `missing` of the column's rows have none."""
    if not missing:
        return sample_size_text(sample)
    if sample.size < sample.population:
        return f"the rows with a value among {sample_size_text(sample)}"
    return (f"n = {number_text(sample.size - missing)} rows (those with a value, of the "
            f"{number_text(sample.size)} read)")


def _fits_artifact(name: str, fits: DistributionFits, missing: int) -> ArtifactData:
    """One measure's distribution fits, each with its AIC and Anderson-Darling misfit, and
    why each distribution not fitted wasn't, as explore's steps tabulate them. A fit reads no
    row with no value, and `missing` rows have none."""
    return ArtifactData(
        id=artifact_id_of("table:fits", name), kind="table",
        title=f"Distributions fitted to {name}",
        caption=(f"Each distribution fitted to {name} by maximum likelihood, on "
                 f"{_fitted_on_text(fits.sample, missing)} of the selected "
                 f"population; its skew is {number_text(fits.skew)}. The lower a "
                 "fit's AIC, the better it fits among fits of its kind."),
        n=fits.sample.size, data=fits_table_of(fits))


def _levels_artifact(folder: Path, rows: np.ndarray, categories: list[str]) -> ArtifactData:
    """Each category's levels, with their selected rows (`rows`) and share."""
    return ArtifactData(
        id="table:levels", kind="table", title="The levels of each category column",
        caption="Each level's rows and share of the selected rows with a value.",
        n=len(rows),
        data=levels_table_of((name, _column_at(folder, name, rows)) for name in categories))


def _pair_matrix(folder: Path, rows: np.ndarray, pair: tuple[str, str],
                 level: float | None) -> pd.DataFrame:
    """The association matrix of one pair of the Clean dataset's columns in `folder`, on the
    rows at positions `rows`, with intervals when `level` is given. Only the pair's two columns
    are held while it is measured."""
    first, second = pair
    return association_matrix({first: _column_at(folder, first, rows),
                               second: _column_at(folder, second, rows)}, SEED, level)


def _matrices_as_one(tables: list[pd.DataFrame]) -> pd.DataFrame:
    """The association matrices `tables` as one, which has no rows when there are none."""
    if not tables:
        return pd.DataFrame(columns=MATRIX_COLUMNS)
    return pd.concat(tables, ignore_index=True)


def _strongest_rows(table: pd.DataFrame) -> pd.DataFrame:
    """The `TOP_PAIRS` strongest pairs of the ranked associations `table` that could be
    measured, each by its first row, its strongest measure, in rank order. A pair's columns
    are in the same order in each of its rows, as `association_matrix` gives them."""
    firsts = table[~table.duplicated(["first", "second"])]
    return firsts[firsts["estimate"].notna()].head(TOP_PAIRS)


def _headline_pairs(table: pd.DataFrame, lineage: list[LineageEntry]) -> HeadlinePairs:
    """The pairs of the ranked associations `table` the Report leads with, and the stronger ones
    it leaves out: the `MOST_HEADLINE_PAIRS` strongest, strongest first, whose interval was
    measured and holds the pair's estimate (an interval made on a sample of the rows can leave
    out the estimate made on all of them, and states no finding), and whose columns don't go
    together by construction, by the Clean dataset's `lineage` (`_tied_by_construction`), as a
    column and the column made from it do: such a pair would lead with a strength the Study put
    there, so the next strongest pair takes its place. The pairs are read strongest first only
    until that many are found."""
    strongest = _strongest_rows(table)
    tied = _tied_by_construction(lineage)
    leading: list[int] = []
    left_out: list[PairLeftOut] = []
    for position, row in enumerate(strongest.to_dict("records")):
        if len(leading) == MOST_HEADLINE_PAIRS:
            break
        first, second = str(row["first"]), str(row["second"])
        holds_estimate = interval_holds(row["estimate"], row["low"], row["high"])
        if holds_estimate and not tied(first, second):
            leading.append(position)
        else:
            left_out.append(PairLeftOut(position=position, first=first, second=second,
                                        is_made_together=holds_estimate,
                                        has_interval=not np.isnan(row["low"])))
    if leading:
        left_out = [pair for pair in left_out if pair.position < leading[-1]]
    return HeadlinePairs(leading=strongest.iloc[leading], left_out=left_out)


def _tied_by_construction(lineage: list[LineageEntry]) -> Callable[[str, str], bool]:
    """Whether two columns go together by construction, by the `lineage` of the Clean dataset
    they are in: one made from the other, or both made from one Raw column (a column only cast
    or cleaned is made from itself), or both counts of the days since a date's first
    (`suite_control_charts.day_count_columns_of`), as the dates of one order go together."""
    made: dict[str, set[str]] = {}
    day_counts = day_count_columns_of(lineage)
    for entry in lineage:
        if entry.left_as_it_was:
            continue
        if entry.column not in entry.raw_columns:
            made.setdefault(entry.column, set()).update(entry.raw_columns)

    def tied(first: str, second: str) -> bool:
        if {first, second} <= day_counts:
            return True
        return bool(made.get(first, {first}) & made.get(second, {second}))
    return tied


def _pair_claim(row: dict[str, object], level: float, *, part: str) -> Claim:
    """An exploratory association measured on the selected population."""
    low, high = float(row["low"]), float(row["high"])
    estimate, n = float(row["estimate"]), int(row["n"])
    text = (f"{row['first']} and {row['second']} are associated: "
            f"{row['measure']} {number_text(estimate)} "
            f"({intervals.level_text(level)} interval {number_text(low)} to "
            f"{number_text(high)}) on {number_text(n)} rows from the {part}. "
            f"{strength_sentence_of(estimate, low, high)} {EXPLORATORY_SENTENCE}")
    return Claim(
        text=text, n=n, primary=False, citations=[ASSOCIATIONS_ID], estimate=estimate,
        interval=(low, high), effect_standardized=estimate,
        standardized_measure=row["measure"], guide_entries=[MEASURE_ENTRIES[row["measure"]]])


def _weeks_by_part_of(folder: Path, date: str, rows: np.ndarray) -> WeeksOfRows:
    """The weeks, by the date `date`, of the Clean dataset in `folder`: those of the rows at
    positions `rows`, which a chart reads, and those of the others, by their part of the Split
    or, where the Split left them out, by `LEFT_OUT_COLUMN`."""
    columns = open_clean_dataset(folder, [date, PART_COLUMN, LEFT_OUT_COLUMN])
    days = columns[date].to_numpy().astype("datetime64[D]")
    is_read = np.zeros(len(days), dtype=bool)
    is_read[rows] = True

    def weeks_of_rows(marks: np.ndarray) -> np.ndarray:
        return np.unique(mondays_of(days[marks & ~np.isnat(days)].astype(np.int64)))

    not_read = {part: weeks_of_rows(eligible_part_rows(columns, part) & ~is_read)
                for part in (VALIDATION, CONFIRMATION)}
    if LEFT_OUT_COLUMN in columns:
        not_read[LEFT_OUT_COLUMN] = weeks_of_rows(
            columns[LEFT_OUT_COLUMN].isin([True]).to_numpy())
    return WeeksOfRows(read=weeks_of_rows(is_read), not_read=not_read)


def _weekly_chart_artifact(artifact_id: str, name: str, chart: ControlChart, weeks: WeeksOfRows,
                           *, rows_read: str) -> ArtifactData:
    """The weekly control chart of the column `name`, describe's or explore's, as its table
    (`suite_control_charts.chart_table_of`), made from `rows_read`, whose caption says why
    weeks are missing, by the dataset's `weeks`."""
    limits = ", with limits at 3 sigma" if chart.has_limits else ""
    caption = (f"{name} each week on the {CONTROL_CHART_WORDS[chart.chart]}, the week's mean "
               f"(for yes/no, its share of yes) as one point, from {rows_read}{limits}.")
    return ArtifactData(
        id=artifact_id, kind="table", title=f"{name} week by week",
        caption=" ".join(filter(None, [
            caption, *chart.notes, missing_weeks_sentence(chart, weeks),
            no_value_sentence(chart)])),
        n=chart.n, data=chart_table_of(chart))
