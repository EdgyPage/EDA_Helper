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
8. `confirmation` measures the strongest pairs, found on the Training part, once on the
   Confirmation part, each marked "Checked on Confirmation".

**Rows.** The adjusted graph and unusual rows use Training. Drift compares columns across the
Split's parts and years. Only `confirmation` checks how the strongest Training pairs measure
on Confirmation, once, as the runner counts. The strongest pairs' intervals are made on a
stated sample of at most `INTERVAL_ROWS`; the sampled fits state their own sample sizes.

**Honesty.** describe tests nothing it was asked beforehand, so every finding is exploratory
and worded as an association, never as one column making another happen. Its findings are
description: no step makes a Proposal.

**The Clean dataset.** A describe run describes one Clean dataset, the one the Run file's
`inputs.clean_datasets` names. The steps that read the Run file's `inputs` read it there; the
two that don't (`missingness` and `confirmation`) read it from what `distributions` wrote
(`PROFILE`). A step opens one column of the part's rows at a time and holds one or two
(`missingness` holds a byte a row of each, where it is missing), except `collinearity` and
`row_groups`, which read their columns together, as their functions do.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import drift, intervals
from .artifacts import artifact_id_of, artifact_of
from .associations import MATRIX_COLUMNS, association_matrix
from .cache import MEASURE_TYPES, read_column_index, read_levels, stated_sample
from .charts_distributions import left_out_sentence
from .clean_dataset import PART_COLUMN, PARTS, open_clean_dataset, read_split_units
from .collinearity import condition_indices, pruning_proposals, vif_table
from .graphical_models import gaussian_graphical_model_of
from .missing_data import missing_patterns
from .lineage import read_lineage
from .outliers import unusual_rows_of
from .records import ArtifactData, Claim, StepInputs, StepResult
from .refusals import refuse
from .report import TRANSFORM_PROPOSAL_PREFIX
from .run_summary import weeks_of
from .segments import cluster_segments_of, row_group_contrasts_of
from .split import TRAINING as TRAINING_CODE
from .steps_explore import (
    CATEGORY_TYPES,
    CONFIRMATION,
    DATE_TYPES,
    TRAINING,
    YES_NO_TYPES,
)
from .steps_prepare import LEFT_OUT_COLUMN, WEIGHT_COLUMN
from .suite_control_charts import ControlChart, chart_table_of, weekly_chart_of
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
from .wording import sample_size_text

# The seed of every sample, bootstrap and clustering describe makes, stated with each.
SEED = 41
# What `distributions` writes for the later steps that don't read the Run file's inputs.
PROFILE = "profile:describe"
ASSOCIATIONS_ID = "table:associations"
CONFIRMATION_ID = "table:associations-confirmation"
VIF_ID = "table:collinearity"
GGM_ID = "table:gaussian-graphical-model"
GGM_FIT_ID = "profile:gaussian-graphical-model"
UNUSUAL_ROWS_ID = "table:unusual-rows"
UNUSUAL_DIFFERENCES_ID = "table:unusual-row-differences"
PSI_PARTS_ID = "table:psi-between-parts"
PSI_YEARS_ID = "table:psi-between-years"
ADVERSARIAL_ID = "table:adversarial-validation"
DRIFT_READ_ID = "profile:drift-parts-read"
# What names one measure of one pair in the associations table, and its interval.
PAIR_KEYS = ["first", "second", "measure"]
INTERVAL_COLUMNS = ["low", "high", "interval method"]
# The pairs ranked first, measured with intervals and again on the Confirmation part.
TOP_PAIRS = 30
# The most Training rows the strongest pairs' intervals are made on.
INTERVAL_ROWS = 200_000
# The columns of the types paired and measured for collinearity, every number and category:
# never an identifier, a date or the part.
PAIRED_TYPES = (*MEASURE_TYPES, *CATEGORY_TYPES)
# The columns charted week by week, as a week's mean or share of yes.
CHARTED_TYPES = (*MEASURE_TYPES, *YES_NO_TYPES)
# The start of the id of the Decision that makes a missing indicator, such as
# `was_missing:distance_km`.
WAS_MISSING_PREFIX = "was_missing:"
# Each association measure's Statistics guide entry.
MEASURE_ENTRIES = {"Pearson r": "pearson-r", "Spearman rho": "spearman-rho",
                   "point-biserial r": "point-biserial",
                   "correlation ratio eta": "correlation-ratio",
                   "Cramér's V, bias-corrected": "cramers-v"}
EXPLORATORY_SENTENCE = ("Exploratory: found by ranking every pair, it says the two columns go "
                        "together, not that either one sets the other.")


def distributions(inputs: StepInputs) -> StepResult:
    """Show each column's whole distribution, on the Training rows: each measure's quantiles
    and the families of distributions fitted to it, the best by AIC ranked first, and each
    category's levels."""
    dataset = _clean_dataset_of(inputs)
    rows = _part_rows(dataset.folder, TRAINING)
    measures = _names_of(dataset, MEASURE_TYPES)
    categories = _names_of(dataset, CATEGORY_TYPES)
    result = StepResult(sizes={"p_m": _stated_sizes(dataset)["p_m"]})
    result.artifacts.append(ArtifactData(
        id=PROFILE, kind="test result", title="What describe reads",
        caption=f"The Clean dataset {dataset.folder.name}, including its saved Split.",
        n=len(rows), data={"clean_dataset": dataset.folder.name}))
    result.artifacts.append(_quantiles_artifact(dataset.folder, rows, measures))
    for name in measures:
        values = numbers_of(_column_at(dataset.folder, name, rows))
        fits = fits_of(values, dataset.types[name], SEED)
        result.artifacts.append(_fits_artifact(name, fits))
        result.samples.append(fits.sample)
    if categories:
        result.artifacts.append(_levels_artifact(dataset.folder, rows, categories))
    return result


def missingness(inputs: StepInputs) -> StepResult:
    """Profile where values are missing, on the Training rows: how many in each column, and
    which columns go missing together."""
    dataset = _clean_dataset_of(inputs)
    rows = _part_rows(dataset.folder, TRAINING)
    counts = []
    # Each column as a byte a row, missing where it is, which is all `missing_patterns` reads
    # of it: every column is held at once, so never whole.
    marks = {}
    for name in dataset.types:
        missing = _column_at(dataset.folder, name, rows).isna().to_numpy()
        counts.append({"column": name, "missing": int(missing.sum()),
                       "share": int(missing.sum()) / max(len(missing), 1)})
        marks[name] = pd.Series(pd.Categorical.from_codes(-missing.astype(np.int8),
                                                          categories=["present"]))
    return StepResult(artifacts=[
        ArtifactData(
            id="table:missing-by-column", kind="table", title="Missing values in each column",
            caption="Each column's missing values and their share of the Training rows.",
            n=len(rows), data=pd.DataFrame(counts, columns=["column", "missing", "share"])),
        ArtifactData(
            id="table:missing-patterns", kind="table",
            title="Which columns go missing together",
            caption=("The most common sets of columns missing together, most rows first, on "
                     "the Training rows: a row is counted once, in the set of every column it "
                     "misses."),
            n=len(rows), data=missing_patterns(marks))])


def associations(inputs: StepInputs) -> StepResult:
    """Measure how strongly each pair of columns is associated, on every Training row,
    ranked by effect size, never by p-value; the 30 strongest with intervals at the run's
    confidence level, made on a stated sample, each an exploratory claim."""
    level = intervals.confidence_of(inputs.run_file)
    dataset = _clean_dataset_of(inputs)
    rows = _part_rows(dataset.folder, TRAINING)
    paired = [name for name in _names_of(dataset, PAIRED_TYPES)
              if name not in dataset.transformed]
    estimates = _matrices_as_one([_pair_matrix(dataset.folder, rows, pair, level=None)
                                  for pair in itertools.combinations(paired, 2)])
    order = np.argsort(-estimates["estimate"].abs().to_numpy(dtype=float), kind="stable")
    estimates = estimates.iloc[order].drop(columns=INTERVAL_COLUMNS)
    sample = stated_sample(len(rows), INTERVAL_ROWS, SEED)
    strongest = _strongest_rows(estimates)
    sampled_rows = rows[sample.rows]
    measured = _matrices_as_one([
        _pair_matrix(dataset.folder, sampled_rows, (row["first"], row["second"]), level)
        for row in strongest.to_dict("records")])
    table = estimates.merge(measured[[*PAIR_KEYS, *INTERVAL_COLUMNS]], on=PAIR_KEYS,
                            how="left")[MATRIX_COLUMNS]
    table["interval method"] = table["interval method"].fillna("")
    sizes = _stated_sizes(dataset)
    return StepResult(
        artifacts=[ArtifactData(
            id=ASSOCIATIONS_ID, kind="table",
            title="How strongly each pair of columns goes together",
            caption=("Every pair of the number and category columns, each measured as its "
                     "two types call for, on every Training row it has both values in, ranked "
                     "by the size of its measure, never by a p-value; a column prepare made by "
                     "transforming another is left out, since it pairs as that column "
                     "does. The "
                     f"{number_text(TOP_PAIRS)} strongest pairs have a "
                     f"{intervals.level_text(level)} interval, made on "
                     f"{sample_size_text(sample)}. {EXPLORATORY_SENTENCE}"),
            n=len(rows), data=table)],
        claims=[_pair_claim(row, level, checked=False)
                for row in _strongest_rows(table).to_dict("records")],
        samples=[sample], sizes={"p": len(paired), "k": sizes["k"],
                                 "interval_pairs": len(strongest), "m_a": sample.size})


def collinearity(inputs: StepInputs) -> StepResult:
    """Find clusters of columns that overlap (collinearity), with each column's variance
    inflation factor (VIF) and the condition indices, on the Training rows. Its terms (`q`)
    are its design's: the constant, and each column's own (a category's levels but one).
    A missing indicator is left out, since it holds one value wherever its column has one,
    so on every row the overlap is measured on; so is a category of more than `MOST_LEVELS`
    levels, whose levels would take most of the design."""
    dataset = _clean_dataset_of(inputs)
    rows = _part_rows(dataset.folder, TRAINING)
    overlapping = [name for name in _names_of(dataset, PAIRED_TYPES)
                   if name not in dataset.indicators
                   and dataset.levels.get(name, 0) <= MOST_LEVELS]
    columns = {name: _column_at(dataset.folder, name, rows) for name in overlapping}
    vifs = vif_table(columns, overlapping)
    clusters = []
    for number, proposal in enumerate(pruning_proposals(columns, overlapping, [], VIF_ID),
                                      start=1):
        clusters += [{"cluster": number, "column": name} for name in proposal.columns]
    used = int(vifs["n"].iloc[0])
    return StepResult(artifacts=[
        ArtifactData(
            id=VIF_ID, kind="table", title="Each column's variance inflation factor (VIF)",
            caption=("How many times each column's overlap with the other number and category "
                     "columns multiplies the variance of its estimated effect, on the Training "
                     "rows that have every one: over 5 is flagged."),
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
            n=used, data=pd.DataFrame(clusters, columns=["cluster", "column"]))],
        sizes={"q": 1 + int(vifs["df"].sum())})


def row_groups(inputs: StepInputs) -> StepResult:
    """Find groups of Training rows alike in their measures and compare each group's
    medians and shares with the other complete Training rows."""
    dataset = _clean_dataset_of(inputs)
    measures = _names_of(dataset, MEASURE_TYPES)
    result = StepResult(sizes={"p_m": _stated_sizes(dataset)["p_m"]})
    if not measures:
        return result
    rows = _part_rows(dataset.folder, TRAINING)
    table = pd.DataFrame({name: _column_at(dataset.folder, name, rows) for name in measures})
    groups, sample = cluster_segments_of(table, measures, SEED)
    result.samples.append(sample)
    if not groups:
        return result
    complete = table.notna().all(axis=1).to_numpy()
    described = []
    for number, group in enumerate(groups, start=1):
        contrast = row_group_contrasts_of(table, measures, group.rows, complete)
        contrast.insert(0, "rows", len(group.rows))
        contrast.insert(0, "group", number)
        described.append(contrast)
    result.artifacts.append(ArtifactData(
        id="table:row-groups", kind="table", title="Groups of rows alike",
        caption=("Groups of Training rows alike in their measures, found by k-means on "
                 f"{sample_size_text(sample)} (seed {SEED}). Each group's medians and shares "
                 "describe how it differs from the other Training rows. "
                 "A row missing any measure is in no group."),
        n=sample.population, data=pd.concat(described, ignore_index=True)))
    return result


def unusual_rows_and_drift(inputs: StepInputs) -> StepResult:
    """Fit the adjusted graph and rank unusual Training rows, then compare parts and years.

    Use the source number and category columns and leave out Split bookkeeping and copies
    made from other columns. Compare the rows of each assigned Split part.
    """
    dataset = _clean_dataset_of(inputs)
    predictors = [
        name for name in _names_of(dataset, PAIRED_TYPES)
        if name not in dataset.derived and name not in (LEFT_OUT_COLUMN, WEIGHT_COLUMN)
    ]
    measures = [name for name in predictors if dataset.types[name] in MEASURE_TYPES]
    dates = _names_of(dataset, DATE_TYPES)
    date = dates[0] if dates else None
    names = [*predictors, PART_COLUMN]
    if date is not None:
        names.append(date)
    columns = open_clean_dataset(dataset.folder, names)
    part = columns.pop(PART_COLUMN).array.codes
    training = part == TRAINING_CODE
    result = StepResult(sizes={"p": len(predictors), "p_m": len(measures),
                               "n_tr": int(training.sum())})
    _add_adjusted_graph(result, dataset.folder, columns, measures, np.flatnonzero(training),
                        len(part))
    named_methods = inputs.run_file.get("suite", {}).get("add", [])
    method = "mahalanobis" if "mahalanobis" in named_methods else "isolation_forest"
    _add_unusual_rows(result, columns, predictors, training, method)
    level = intervals.confidence_of(inputs.run_file)
    _add_drift(result, columns, predictors, part, date, level)
    return result


def _add_adjusted_graph(result: StepResult, folder: Path, columns: dict[str, pd.Series],
                        measures: list[str], training: np.ndarray, rows: int) -> None:
    """Save the adjusted associations and the information the Report needs to draw them."""
    fit = gaussian_graphical_model_of(
        {name: numbers_of(columns[name]) for name in measures}, training=training,
        unit_codes=read_split_units(folder, rows), seed=SEED,
    )
    caption = (f"Training draw: {sample_size_text(fit.sample)}. "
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
                     data={"columns": fit.columns, "training rows": fit.sample.population,
                           "sample rows": fit.sample.size, "penalty": fit.penalty,
                           "reason": fit.why_not_fitted,
                           "penalties tried": fit.penalties_tried,
                           "iteration limit": fit.iteration_limit,
                           "final iterations": fit.final_iterations}),
    ])
    result.samples.append(fit.sample)
    result.sizes.update(m_graphical=fit.rows,
                        graphical_lasso_calls=int(fit.penalties_tried is not None))
    if fit.penalties_tried is not None:
        # The shared formula uses one iteration factor for both CV and the final fit.
        result.sizes.update(graphical_lasso_penalties=fit.penalties_tried,
                            graphical_lasso_iterations=fit.iteration_limit)


def _add_unusual_rows(result: StepResult, columns: dict[str, pd.Series], predictors: list[str],
                      training: np.ndarray, method: str) -> None:
    """Save original Clean dataset row numbers and comparisons with other scored rows."""
    table = pd.DataFrame({name: columns[name] for name in predictors},
                         index=pd.RangeIndex(len(training)), copy=False)
    found = unusual_rows_of(table, predictors, training, SEED, method=method)
    named = ("Robust Mahalanobis distance" if method == "mahalanobis" else "Isolation forest")
    caption = found.note
    if not found.note:
        caption = (
            f"{named} marked the highest-scoring 1% of eligible Training rows, rounded up. "
            f"It scored {number_text(found.scored_rows)} rows and left out "
            f"{number_text(found.left_out_rows)} with unusable values. The row numbers "
            "count from 1 in the Clean dataset. All rows remain in that dataset."
        )
    result.artifacts.append(ArtifactData(
        id=UNUSUAL_ROWS_ID, kind="table", title="Unusual Training rows",
        caption=caption, n=found.scored_rows,
        data=pd.DataFrame({"row number": found.rows + 1}),
    ))
    if len(found.rows):
        result.artifacts.append(ArtifactData(
            id=UNUSUAL_DIFFERENCES_ID, kind="table", title="How the unusual rows differ",
            caption="Unusual rows compared with the other scored Training rows.",
            n=found.scored_rows, data=found.description,
        ))
    result.samples.extend(found.fit_samples)
    ran = int(bool(found.fit_samples))
    result.sizes.update(
        isolation_forest_calls=ran if method == "isolation_forest" else 0,
        min_cov_det_calls=ran if method == "mahalanobis" else 0,
    )
    if found.fit_samples:
        draw_rows = found.fit_samples[0].size
        if method == "mahalanobis":
            result.sizes.update(m_robust_covariance=draw_rows,
                                robust_covariance_predictors=len(found.predictors))
        else:
            result.sizes["m_isolation_tree"] = draw_rows


def _add_drift(result: StepResult, columns: dict[str, pd.Series], predictors: list[str],
               part: np.ndarray, date: str | None, level: float) -> None:
    """Save PSI and held-out part comparisons with the Predictor read record."""
    by_part = drift.psi_between_parts(columns, predictors, part)
    between = drift.adversarial_validation_of(columns, predictors, part, seed=SEED, level=level)
    parts_read = set(by_part.parts_read) | set(between.parts_read)
    included = part >= 0
    included_rows = int(included.sum())
    result.artifacts.extend([
        ArtifactData(id=PSI_PARTS_ID, kind="table", title="Population stability index by part",
                     caption="Training compared with Validation and Confirmation.",
                     n=included_rows, data=by_part.table),
        ArtifactData(id=ADVERSARIAL_ID, kind="table", title="Adversarial validation",
                     caption="A model uses Predictor values to tell each part from Training. "
                             "The AUC uses rows held aside from that model's fit.",
                     n=int(between.table["score_rows"].sum()), data=between.table),
    ])
    calls = int(bool(by_part.parts_read))
    if date is not None:
        dates = columns[date] if included.all() else columns[date].where(included)
        by_year = drift.psi_between_years(columns, predictors, dates)
        result.artifacts.append(ArtifactData(
            id=PSI_YEARS_ID, kind="table", title="Population stability index by year",
            caption=f"Calendar years in {date} compared with the earliest year. "
                    + " ".join(by_year.sentences),
            n=int(dates.notna().sum()), data=by_year.table,
        ))
        if not by_year.table.empty:
            parts_read.update(PARTS[index] for index in np.unique(part[dates.notna()]))
            calls += 1
    result.artifacts.append(ArtifactData(
        id=DRIFT_READ_ID, kind="test result", title="Parts read for drift",
        caption="Parts whose Predictor values the drift checks read.", n=included_rows,
        data={"parts": [name for name in PARTS if name in parts_read]},
    ))
    result.samples.extend(between.samples.values())
    importance_samples = between.importance_samples.values()
    result.samples.extend(importance_samples)
    result.sizes.update(
        drift_rows=included_rows, population_stability_index_calls=calls,
        adversarial_validation_calls=len(between.samples),
        m_adversarial=max((sample.size for sample in between.samples.values()), default=0),
        adversarial_permutation_importance_calls=len(importance_samples),
        m_adversarial_importance=max((sample.size for sample in importance_samples), default=0),
    )


def weekly_charts(inputs: StepInputs) -> StepResult:
    """Chart each measure and yes/no column week by week (control charts), on the Training
    rows, when the data has a date: the first of the Run file's period columns that is a date
    of the Clean dataset. Its weeks (`W`) are the weeks that date holds, or 0 with none."""
    dataset = _clean_dataset_of(inputs)
    sizes = {"p": _stated_sizes(dataset)["p"], "W": 0}
    dates = [name for name in inputs.run_file["columns"]["period_columns"]
             if dataset.types.get(name) in DATE_TYPES]
    if not dates:
        return StepResult(sizes=sizes)
    rows = _part_rows(dataset.folder, TRAINING)
    days = _column_at(dataset.folder, dates[0], rows)
    sizes["W"] = weeks_of(days)
    artifacts = []
    for name in _names_of(dataset, CHARTED_TYPES):
        chart = weekly_chart_of(_column_at(dataset.folder, name, rows), days, [])
        if chart is not None:
            artifacts.append(_chart_artifact(name, chart))
    return StepResult(artifacts=artifacts, sizes=sizes)


def confirmation(inputs: StepInputs) -> StepResult:
    """Measure the strongest pairs, found on the Training part, once on the Confirmation
    part, each at the run's confidence level and marked "Checked on Confirmation"."""
    level = intervals.confidence_of(inputs.run_file)
    dataset = _clean_dataset_of(inputs)
    rows = _part_rows(dataset.folder, CONFIRMATION)
    strongest = _strongest_rows(artifact_of(inputs.earlier["associations"],
                                            ASSOCIATIONS_ID).data)
    tables = []
    claims = []
    for row in strongest.to_dict("records"):
        measured = _pair_matrix(dataset.folder, rows, (row["first"], row["second"]), level)
        tables.append(measured)
        checked = measured[measured["measure"] == row["measure"]].iloc[0].to_dict()
        claims.append(_pair_claim(checked, level, checked=True))
    return StepResult(
        artifacts=[ArtifactData(
            id=CONFIRMATION_ID, kind="table",
            title="The strongest pairs, checked on Confirmation",
            caption=(f"The {number_text(len(strongest))} strongest pairs the Training rows "
                     "ranked, each measured once on every Confirmation row it has both values "
                     f"in, with a {intervals.level_text(level)} interval. "
                     f"{EXPLORATORY_SENTENCE}"),
            n=len(rows), data=_matrices_as_one(tables))],
        claims=claims, sizes={"strongest_pairs": len(strongest)})


@dataclass(frozen=True, kw_only=True)
class _CleanDataset:
    """The Clean dataset a describe run reads: its folder; each column's type, by name, every
    column but the Split's part, in its order; each category's count of levels; and the
    columns prepare made by transforming another, such as `distance_km_log`, and to mark
    where another is missing, such as `distance_km_was_missing`."""

    folder: Path
    types: dict[str, str]
    levels: dict[str, int]
    transformed: set[str]
    indicators: set[str]
    derived: set[str]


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
    decided = {entry.column: entry.decision_id for entry in lineage
               if entry.decision_id is not None}
    types = {entry["name"]: entry["type"] for entry in read_column_index(folder)["columns"]
             if entry["name"] != PART_COLUMN}
    return _CleanDataset(
        folder=folder, types=types,
        levels={column: len(read_levels(folder, column)) for column, kind in types.items()
                if kind in CATEGORY_TYPES},
        transformed={column for column, decision in decided.items()
                     if decision.startswith(TRANSFORM_PROPOSAL_PREFIX)},
        indicators={column for column, decision in decided.items()
                    if decision.startswith(WAS_MISSING_PREFIX)},
        derived={entry.column for entry in lineage
                 if not entry.left_as_it_was and entry.column not in entry.raw_columns})


def _names_of(dataset: _CleanDataset, kinds: tuple[str, ...]) -> list[str]:
    """The columns of `dataset` of the types `kinds`, in its order."""
    return [name for name, kind in dataset.types.items() if kind in kinds]


def _stated_sizes(dataset: _CleanDataset) -> dict[str, float]:
    """The sizes of the columns described by the stated costs' names: the columns (`p`), the
    measures among them (`p_m`), and the levels of the widest category (`k`)."""
    return {"p": len(dataset.types), "p_m": len(_names_of(dataset, MEASURE_TYPES)),
            "k": max(dataset.levels.values(), default=0)}


def _part_rows(folder: Path, part: str) -> np.ndarray:
    """The positions of the rows of the Split's `part` in the Clean dataset in `folder`."""
    column = open_clean_dataset(folder, [PART_COLUMN])[PART_COLUMN]
    codes = np.flatnonzero(column.cat.categories == part)
    return np.flatnonzero(np.isin(column.array.codes, codes))


def _column_at(folder: Path, name: str, rows: np.ndarray) -> pd.Series:
    """The column `name` of the Clean dataset in `folder` on the rows at positions `rows`
    only, numbered from 0: the one copy of it a step holds."""
    return open_clean_dataset(folder, [name])[name].iloc[rows].reset_index(drop=True)


def _quantiles_artifact(folder: Path, rows: np.ndarray, measures: list[str]) -> ArtifactData:
    """Each measure's quantiles, exact, from every Training row (`rows`)."""
    return ArtifactData(
        id="table:quantiles", kind="table", title="The quantiles of each measure",
        caption=("Each measure's median and quantiles, exact, from every Training row: a "
                 "skewed measure is read by these, not by its mean."),
        n=len(rows),
        data=quantiles_table_of((name, _column_at(folder, name, rows)) for name in measures))


def _fits_artifact(name: str, fits: DistributionFits) -> ArtifactData:
    """One measure's distribution fits, each with its AIC and Anderson-Darling misfit, and
    why each distribution not fitted wasn't, as explore's steps tabulate them."""
    return ArtifactData(
        id=artifact_id_of("table:fits", name), kind="table",
        title=f"Distributions fitted to {name}",
        caption=(f"Each distribution fitted to {name} by maximum likelihood, on "
                 f"{sample_size_text(fits.sample)} of the Training part; its skew is "
                 f"{number_text(fits.skew)}. The lower a fit's AIC, the better it fits among "
                 "fits of its kind."),
        n=fits.sample.size, data=fits_table_of(fits))


def _levels_artifact(folder: Path, rows: np.ndarray, categories: list[str]) -> ArtifactData:
    """Each category's levels, with their Training rows (`rows`) and share."""
    return ArtifactData(
        id="table:levels", kind="table", title="The levels of each category column",
        caption="Each level's rows and share of the Training rows with a value.",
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


def _pair_claim(row: dict[str, object], level: float, *, checked: bool) -> Claim:
    """The exploratory claim of one pair's measure in `row`: found on the Training part,
    citing the associations table, or, `checked`, measured on the Confirmation part, citing
    its table and marked so."""
    low, high = float(row["low"]), float(row["high"])
    part, citation, opening = "Training", ASSOCIATIONS_ID, ""
    if checked:
        part, citation, opening = "Confirmation", CONFIRMATION_ID, "Checked on Confirmation: "
    estimate, n = float(row["estimate"]), int(row["n"])
    if np.isfinite(estimate):
        text = (f"{opening}{row['first']} and {row['second']} are associated: "
                f"{row['measure']} {number_text(estimate)} "
                f"({intervals.level_text(level)} interval {number_text(low)} to "
                f"{number_text(high)}) on {number_text(n)} {part} rows. "
                f"{EXPLORATORY_SENTENCE}")
    else:
        text = (f"{opening}{row['measure']} for {row['first']} and {row['second']} "
                f"could not be estimated on {number_text(n)} {part} rows.")
        return Claim(text=text, n=n, primary=False, citations=[citation],
                     guide_entries=[MEASURE_ENTRIES[row["measure"]]],
                     greyed_reason=row["note"], checked_on_confirmation=checked)
    return Claim(
        text=text, n=n, primary=False, citations=[citation], estimate=estimate,
        interval=(low, high), effect_standardized=estimate,
        standardized_measure=row["measure"], guide_entries=[MEASURE_ENTRIES[row["measure"]]],
        checked_on_confirmation=checked)


def _chart_artifact(name: str, chart: ControlChart) -> ArtifactData:
    """A weekly control chart as its table (`suite_control_charts.chart_table_of`)."""
    return ArtifactData(
        id=artifact_id_of("table:control-chart", name), kind="table",
        title=f"{name} week by week",
        caption=" ".join([f"{name} each week on the {chart.chart} chart, the week's mean (for "
                          "yes/no, its share of yes) as one point, from the Training rows, "
                          "with limits at 3 sigma.", *chart.notes,
                          left_out_sentence(chart.rows_missing, "with no value")]),
        n=chart.n, data=chart_table_of(chart))
