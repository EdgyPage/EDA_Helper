"""explore's steps, in the order its Workflow (`workflows`) lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

**What flows from step to step.** The Run plan, the dataset and Objective step, pruning and
models read the Objective together. The other steps run in pieces, one for each Target.

1. `run_plan_proposal`: the Run plan (`run_plan.run_plan_result`); no later step runs before
   its Decision.
2. `clean_dataset_and_objective` finds, for each Target, the Clean dataset that holds it and
   its Predictors, and writes what the later steps read about it in its
   `profile:explore-<target>` Artifact: the dataset, each column's type, the Unit key and the
   date prepare's Split used, the transforms prepare made, the top levels prepare's Decisions
   kept, and the years of history. The Target's spread in the Training and Validation parts
   is shown, its balance across them once the Target is known. Each Clean dataset gets one
   Gaussian graphical model of the number Targets and their kept number Predictors.
3. `distributions`: each Predictor's whole distribution, the Target's too: quantiles, the
   distribution fits before and after its transform, box plots per level, and a weekly control
   chart for each Target with a date and each Predictor the suite names.
4. `unusual_rows_and_drift`: the step for finding unusual rows and measuring drift.
5. `predictors_against_targets`: the test grid, the association matrix, the tests the
   suite names, and, for a number or yes/no Target, its difference where each Predictor is
   missing on 1% of its rows or more (`missing_data.missing_differences`).
6. `collinearity_and_pruning` (a Decision): each Target's VIFs and condition indices, and its
   pruning Proposals, `prune:<target>:<members>`.
7. `models` (a Decision): the models on every Predictor offered ("full") and on those the
   pruning Decisions keep ("pruned"), scored on the Validation part (each model's confusion
   matrix for a Target of classes, its error distribution for a number Target), each view's
   leaderboard of every compared model with its family (`segments.leaderboard_of`), with the
   checks that propose more models (`model:<target>:<row>`), whose accepted Decisions add them
   when the step runs again. Segments and the Confirmation part wait on these Decisions, so
   answering one never opens the Confirmation part a second time. The Run file's
   `suite.only` narrows the models: a list keeps only the models it names (and those added),
   each for the Targets whose type it reads, and one that reads no Target of the run is left
   out with a warning; "best" fits the best of each family in the latest finished explore
   run's leaderboards (`run_plan.best_of_latest_run`). The baseline is always fitted. The
   models read the fills the Run file's `columns.fills` names, and a category's missing
   values as its own level; where the complete rows would still leave out more than 10% of
   the Training part, `fill:<target>` proposes the median fill of the number Predictors that
   cost the rows (`missing_data.fill_proposal_of`), which its accepted Decision adds when the
   step runs again. Each fitted model has its Model card (`model_cards.model_card_of`), whose
   JSON copy travels in the step's result.
8. `segments_and_leads`: the Segments on the large misses of the model chosen best overall,
   every model's Segment table, the best model per Segment, and the Leads where the
   Confirmation part can't test their persistence (under three years of history).
9. `confirmation`: the checked models (each leaderboard's winner and the best of each other
   family in its top `suite.leaderboard` slots, and each Segment's best model) scored once on
   the Confirmation part, together on one set of resamples, with their
   confusion matrices or error distributions, the found and worst-looking Segments scored
   there again, and, with three years or more, the Leads, whose persistence the Confirmation
   part tests: with three whole years prepare's Split puts the latest year in the
   Confirmation part, so a gap there is a gap that lasted; with fewer, the parts
   share the same months, and every Lead says its persistence wasn't testable.

Segments and Confirmation fit the models again with the same rows, lists and seed: a fit
costs far less than a score, and no step hands another a model.

**Rows.** The early steps use Training and Validation. The unusual-row and drift
step can read Confirmation Predictor values for marking unusual rows and comparing parts.
`confirmation` opens the Confirmation part to score Targets once
per Target, as the runner counts. The models leave out the rows the Split left out (its
buffers and held-out Units' rows, `split_left_out`), and where the Clean dataset carries the
Split's stratum weights (`split_stratum_weight`), every overall score is weighted by them, so
it estimates the real mix; a Segment's score isn't. A Predictor whose top levels prepare's
`top_levels:` Decision kept is read with its other levels as one, as that Decision says, with
a Lineage entry.

**The suite's names.** The Run file's `suite.add` names what explore runs beyond its defaults,
each name checked against the suite's tables:
- a model's name, such as `naive_bayes`, fitted for every Target whose type it reads;
- a run rule, such as `western_electric_2`, read on every control chart;
- `control_chart:<column>`, a control chart of that Predictor;
- `one_proportion:<Target>:<share>` or `one_variance:<Target>:<standard deviation>`, a
  Target against a standard value;
- `two_way_anova:<first>:<second>`, or with `:interaction` after them, the two-way ANOVA of
  each number Target offered both Predictors.

**Multiplicity.** The grid's claims are exploratory, with Benjamini–Hochberg across a
Target's Predictors and its differences where a Predictor is missing, together. A Predictor a
declared hypothesis names is tested apart: its claim is primary, and its tests take Holm's
adjustment across the Target's declared hypotheses. A
hypothesis declared "greater" or "less" runs one-sided each of its tests with a one-sided form
(`suite_tests.grid_of`'s `directions_of`); every exploratory test stays two-sided. A
chosen model's score on the Confirmation part is an exploratory claim marked "Checked on
Confirmation", never primary: the run chose the model itself, on the Validation part, where
only a hypothesis the Objective declared before the run can be primary.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field, replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network, data_quality, encodings, features, group_features, intervals
from . import drift, interactions, understanding
from .outliers import UnusualRows, unusual_rows_of
from .artifacts import artifact_id_of, artifact_of, json_number_of, packet_files_of
from .associations import association_matrix
from .cache import exact_quantiles, read_column_index
from .charts_distributions import left_out_sentence
from .charts_winner import prediction_points_of
from .clean_dataset import (
    LEFT_OUT_COLUMN,
    PART_COLUMN,
    PARTS,
    eligible_part_rows,
    open_clean_dataset,
    read_split_units,
)
from .collinearity import condition_indices, pruning_proposals, vif_table
from .graph import CausalGraph, read_causal_graph
from .graphical_models import gaussian_graphical_model_of
from .leakage import after_outcome_findings
from .leads import GAP_CLOSED_WORDS, Lead, lead_sentence_of, leads_of
from .lineage import decision_in, lineage_of, raw_columns_of, read_lineage
from .missing_data import (
    FILL_PROPOSAL_PREFIX,
    MissingDifference,
    fill_costs_of,
    fill_proposal_of,
    filled_n_text,
    fitted_fill,
    missing_difference_sentence,
    missing_differences,
)
from .model_cards import card_id_of, model_card_of
from .paths import PACKET_FOLDER, RUN_FILE, RUN_PREFIX
from .records import ArtifactData, Claim, LedgerEntry, LineageEntry, ModelToWrite, Proposal
from .records import Sample
from .records import StepInputs, StepResult
from .refusals import Refused, refuse
from .run_file import (FILLS, OUT, combination_needs_training, read_run_file,
                       suite_add_name_problems, target_units_of)
from .run_plan import (
    BASELINE_ROW,
    BEST,
    LEAVE_OUT_PREFIX,
    add_result,
    best_of_latest_run,
    column_types_of,
    is_period_set,
    may_have_kept_copies,
    prepared_split_unit,
    run_plan_result,
    unit_keys_of,
)
from .run_summary import (DRIFT_READ_ID, gathered_sizes, model_sizes_of, segment_sizes_of,
                          weeks_of)
from .segments import (
    PeriodReader,
    Segment,
    best_models_of,
    cluster_segments_of,
    error_statistics_of,
    interaction_misses_of,
    large_misses_of,
    leaderboard_of,
    leaderboard_slots_of,
    ranking_measures_of,
    ranking_values_of,
    ranking_rule_of,
    naive_segments_of,
    scan_segments_of,
    rows_meeting,
    segment_table_of,
    segment_tests_of,
    tree_segments_of,
    unusual_segment_of,
    winners_curse_sentence,
)
from .split import unit_codes_for
from .steps_prepare import (DATA_QUALITY_ID, SPLIT_PROPOSAL_ID,
                            TYPED_COLUMNS, WAS_MISSING_SHARE, WEIGHT_COLUMN)
from .steps_prepare import _kept_change
from .suite_control_charts import RUN_RULES, ControlChart, chart_table_of, weekly_chart_of
from .suite_distributions import (
    DistributionFits,
    fits_of,
    fits_table_of,
    levels_table_of,
    quantiles_table_of,
)
from .suite_models import (
    CLASS_TYPES,
    EXPLANATORY_ROWS,
    MODEL_PROPOSAL_PREFIX,
    MODELS,
    NUMBER_TYPES,
    QUANTILE_ROWS,
    TARGET_TYPES,
    FeatureValidation,
    FittedModel,
    ModelFits,
    ModelRows,
    ModelScores,
    compare_feature_on_validation,
    complete_rows_sentence,
    confirmation_scores_of,
    elastic_net_inference_of,
    feature_validation_of,
    fill_lineage_of,
    fill_training_rows_of,
    fills_table_of,
    fit_with_warnings,
    fitted_models_of,
    model_checks_of,
    model_name_of,
    model_proposals_of,
    model_row,
    model_rows_of,
    pooling_lineage_of,
    predictions_of,
    rows_for,
    target_numbers_of,
    validation_scores_of,
)
from .suite_tests import STANDARD_TESTS, TESTS, Outcome, grid_of, ledger_id_of, two_way_anova
from .suite_transforms import numbers_of
from .text import number_text
from .winner_checks import PartPredictions, checks_of
from .wording import count_of, joined_as_list, sample_size_text

# The seed of every sample, bootstrap and model fit explore makes, stated with each.
SEED = 41
STEP_TWO = "clean_dataset_and_objective"
PRUNING_STEP = "collinearity_and_pruning"
MODEL_CURVE_DATA = "test:model-curve"
LEARNING_CURVE_DATA = "test:learning-curve"
INTERACTION_SCREEN = "table:interaction-screen"
INTERACTION_TESTS = "table:interaction-candidates"
ACCEPTED_INTERACTIONS = "table:accepted-interactions"
INTERACTION_SEGMENTS = "table:interaction-segments"
WITH_INTERACTIONS = "with interactions"
OPTIONAL_MODEL_PROPOSAL_PREFIXES = (MODEL_PROPOSAL_PREFIX, FILL_PROPOSAL_PREFIX)
FEATURE_PROPOSAL_PREFIX = "feature:"
FEATURE_TABLE = "table:made-features"
# A Target's profile, which step 2 writes and every later step reads.
PROFILE = "profile:explore"
NUMBER_GRAPH_FIT = "record:number-graph"
# A Target's lists of Predictors, the models added and those suite.only chose, which models
# writes for 7 and 8.
MODELS_PROFILE = "profile:models"
# A Target's Grouping columns, which segments_and_leads writes for confirmation.
SEGMENTS_PROFILE = "profile:segments"
# The parts of the Split, as the Clean dataset's `part` column names them.
TRAINING, VALIDATION, CONFIRMATION = "training", "validation", "confirmation"
BOX_QUANTILES = [0.0, 0.25, 0.5, 0.75, 1.0]
BOX_NAMES = ["minimum", "lower quartile", "median", "upper quartile", "maximum"]
# The types each kind of column is read as.
MEASURE_TYPES = ("numeric", "integer")
YES_NO_TYPES = ("boolean",)
CATEGORY_TYPES = ("boolean", "categorical", "ordinal")
DATE_TYPES = ("date", "timestamp")
PREDICTOR_TYPES = (*MEASURE_TYPES, *CATEGORY_TYPES)
# The pairs of a Target and a Predictor the test grid tests, by kind, as the stated costs
# name them: both numbers, a number and a category of two levels or of more, both categories.
NUMBER_PAIRS, TWO_GROUP_PAIRS, MANY_GROUP_PAIRS, TABLE_PAIRS = (
    "number_pairs", "two_group_pairs", "many_group_pairs", "table_pairs")
# The suite's names that take arguments after a colon.
CONTROL_CHART = "control_chart"
TWO_WAY_ANOVA = "two_way_anova"
# The model left out of choosing the best: its 90th-percentile prediction misses the middle
# on purpose, so its median miss isn't comparable.
NOT_COMPARED_ROWS = ("quantile_p90",)
MOST_LEAD_PREDICTORS = 5
LEAD_PREDICTOR_BINS = 5
# The years of history from which a Lead's persistence is tested on the Confirmation part.
YEARS_TO_TEST_PERSISTENCE = 3
DAYS_A_YEAR = 365.25
GOING_AHEAD = ("accept", "change")
# The captions of the collinearity tables.
VIF_CAPTION = ("Each Predictor's variance inflation factor (VIF), from the Training and "
               "Validation rows: how much its coefficient's variance grows because the other "
               "Predictors overlap it. Over 5 is worth a look; where several overlap over 10, "
               "the pruning Proposal drops one at a time from the pruned models until none "
               "is, and the full models keep them all.")
CONDITION_CAPTION = ("The condition indices of the Predictors' correlations: over 30, one "
                     "Predictor is nearly a weighted sum of others, so their coefficients are "
                     "imprecise and hard to tell apart.")
# What the models' scores captions, and explore's Report where the scores show, say where the
# Clean dataset carries the Split's stratum weights.
WEIGHTS_SENTENCE = (f"Every overall score is weighted by {WEIGHT_COLUMN}, each row's stratum's "
                    "share of all the data over its share in its part, so it estimates the mix "
                    "of strata in all the data; a Segment's score is not weighted.")
# What the Confirmation part's scores say of its openings, which a step can't count: the
# runner counts each, and explore's Report says how many there were.
OPENINGS_SENTENCE = ("The Confirmation part is meant to be opened once, after every choice is "
                     "made on the Validation part; the runner counts each opening, and the "
                     "Report says how many there were.")
# The Statistics guide entries of a Confirmation score's claim.
CONFIRMATION_ENTRIES = ["skill-against-baseline", "unit-resampled-interval"]
# The Test ledger's method for a Target's difference where a Predictor is missing, and the
# Statistics guide entry its ledger row links.
MISSINGNESS = "missingness"
MISSINGNESS_ENTRY = "missingness-and-the-target"
# The table of the Training rows each Predictor costs, which a fill Proposal cites.
FILL_COSTS = "table:fill-costs"


@dataclass(frozen=True, kw_only=True)
class ScoreDetailIds:
    """How the ids of what the scores' table can't show in one number begin, on one part,
    each followed by the Target (and a confusion matrix's model): each model's confusion
    matrix, its errors' percentiles and its histogram's bins, and the histogram explore's
    Report draws from those bins."""

    confusion: str
    error_percentiles: str
    error_bins: str
    error_histogram: str


# Each part the models are scored on, as `ModelScores.part` names it, and its score details'
# ids.
SCORE_DETAIL_IDS = {
    "validation": ScoreDetailIds(
        confusion="table:confusion", error_percentiles="table:error-percentiles",
        error_bins="table:error-bins", error_histogram="graph:error-bins"),
    "confirmation": ScoreDetailIds(
        confusion="table:confirmation-confusion",
        error_percentiles="table:confirmation-error-percentiles",
        error_bins="table:confirmation-error-bins",
        error_histogram="graph:confirmation-error-bins")}
# The Statistics guide entry of the two-way ANOVA, a named test no tests table has a row for.
TWO_WAY_ANOVA_ENTRY = "two-way-anova"
# The Leads table's columns.
LEAD_COLUMNS = ["segment", "sentence", "error_here", "error_overall", "gap_closed_by_columns",
                "not_passed", "data_problems"]


# --- The steps --------------------------------------------------------------------------------


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    return run_plan_result(inputs, "explore")


def clean_dataset_and_objective(inputs: StepInputs) -> StepResult:
    """Read the Clean dataset and the Objective: for each Target, the Clean dataset holding
    it and its Predictors, each column's type, its Unit key, date and transforms, and the
    Target's spread in the Training and Validation parts. Fit one Gaussian graphical model
    for the number columns used in each Clean dataset."""
    clean_datasets = inputs.run_file["inputs"]["clean_datasets"]
    if len(clean_datasets) == 0:
        refuse("This explore run names no Clean dataset, so there is nothing to read. Name "
               'one in the Run file\'s inputs.clean_datasets, such as "clean-orders-1", and '
               "call run.go() again.")
    result = StepResult()
    by_dataset: dict[str, list[dict[str, object]]] = {}
    for target in _targets_of(inputs):
        profile = _profile_of_target(inputs, target)
        by_dataset.setdefault(profile["dataset"], []).append(profile)
        _check_hypotheses(inputs.run_file, target, profile["predictors"])
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(PROFILE, target), kind="test result",
            title=f"What explore reads for {target}",
            caption=(f"The Clean dataset {profile['dataset']} holds {target} and its "
                     "Predictors; each column's type, the Unit key, the date and the years of "
                     "history the later steps read."),
            n=profile["rows"], data=profile))
        result.artifacts.append(_target_by_part_artifact(inputs.study_folder, profile))
        result.lineage_entries.extend(_top_levels_entries(profile))
    for profiles in by_dataset.values():
        fit = _number_graph_fit(inputs.study_folder, profiles)
        result.artifacts.append(fit)
        result.lineage_entries.extend(_number_graph_lineage(inputs.study_folder, fit))
    return result


def _number_graph_fit(study_folder: Path, profiles: list[dict[str, object]]) -> ArtifactData:
    """Fit the number columns offered across the Targets sharing one Clean dataset."""
    profile = profiles[0]
    dataset = profile["dataset"]
    sources: dict[str, str] = {}
    for item in profiles:
        for name in [item["target"], *item["predictors"]]:
            if item["types"][name] in MEASURE_TYPES:
                sources[name] = item["column_sources"][name]
    unit = profile["split_unit"]
    split_names = [PART_COLUMN, LEFT_OUT_COLUMN]
    if unit is not None:
        split_names.append(unit)
    folder = study_folder / dataset
    split = open_clean_dataset(folder, split_names)
    training = np.flatnonzero(eligible_part_rows(split, TRAINING))
    units, _ = _rote_unit_codes(folder, profile, split, unit, len(split[PART_COLUMN]))
    data = {"dataset": dataset, "first_target": profile["target"], "column_sources": sources,
            "marked_left_out": int((split[PART_COLUMN] == TRAINING).sum()) - len(training)}
    rows = 0
    if units is None:
        data.update(columns=[], edges=[], penalty=None, sample=None,
                    unsampled=None, incomplete=None,
                    why_not_fitted=("The graph needs the saved Unit groups for the Training "
                                    "rows. Export the Clean dataset again from Prepare to "
                                    "save them."))
    else:
        columns = _opened_columns(study_folder, profile, list(sources))
        fit = gaussian_graphical_model_of(
            {name: numbers_of(columns[name]) for name in sources}, training=training,
            unit_codes=units, seed=SEED)
        rows = fit.rows
        data.update(columns=fit.columns, edges=[asdict(edge) for edge in fit.edges],
                    penalty=fit.penalty, unsampled=fit.sample.population - fit.sample.size,
                    incomplete=fit.sample.size - rows, sample=sample_size_text(fit.sample),
                    why_not_fitted=fit.why_not_fitted)
    return ArtifactData(
        id=artifact_id_of(NUMBER_GRAPH_FIT, dataset), kind="test result",
        title=f"Gaussian graphical model for {dataset}",
        caption="Adjusted relationships between number columns on the Training sample.",
        n=rows, data=data)


def _number_graph_lineage(study_folder: Path, fit: ArtifactData) -> list[LineageEntry]:
    """Attach evidence for named Derived sets that supply fitted number columns."""
    dataset = fit.data["dataset"]
    by_source: dict[str, list[str]] = {}
    for name in fit.data["columns"]:
        source = fit.data["column_sources"][name]
        if source != dataset:
            by_source.setdefault(source, []).append(name)
    lineage = []
    for source, names in by_source.items():
        raw = _feature_origins(study_folder, study_folder / dataset, [source], names)
        for name in names:
            if not raw[name]:
                continue
            lineage.append(LineageEntry(
                column=name, step=STEP_TWO, raw_columns=raw[name], artifact_id=fit.id,
                reason=f"The number graph read this column from {source}", left_as_it_was=True))
    return lineage


def distributions(inputs: StepInputs) -> StepResult:
    """Each Predictor's whole distribution, with fits before and after its transform."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    return _for_each_target(inputs, _distributions_of)


UNUSUAL_ROWS_ID = "table:unusual-rows"
UNUSUAL_DIFFERENCES_ID = "table:unusual-row-differences"
PSI_PARTS_ID = "table:psi-between-parts"
PSI_YEARS_ID = "table:psi-between-years"
ADVERSARIAL_ID = "table:adversarial-validation"


def unusual_rows_and_drift(inputs: StepInputs) -> StepResult:
    """Compare each Clean dataset once using its offered Predictors and Split."""
    targets = _targets_of(inputs)
    offered = {}
    for target in targets:
        profile = _profile_of(inputs.earlier, target)
        offered.setdefault(profile["dataset"], []).append(profile)
    result = StepResult()
    met = []
    for dataset, profiles in offered.items():
        found = _unusual_and_drift_of(inputs, dataset, profiles, set(targets))
        add_result(result, found)
        met.append(found.sizes)
    return replace(result, sizes=gathered_sizes(met))


def _unusual_and_drift_of(inputs: StepInputs, dataset: str, profiles: list[dict[str, object]],
                           targets: set[str]) -> StepResult:
    """Read only offered Predictor values, the Split and the date of this dataset."""
    profile, names = _drift_predictors_of(inputs.study_folder, profiles, targets)
    date = profile["date_column"]
    metadata = [PART_COLUMN, LEFT_OUT_COLUMN]
    if date is not None:
        metadata.append(date)
    columns = _opened_columns(inputs.study_folder, profile, [*names, *metadata])
    codes = columns.pop(PART_COLUMN).cat.codes.to_numpy(copy=True)
    marked = columns.pop(LEFT_OUT_COLUMN, None)
    if marked is not None:
        codes[marked.isin([True]).to_numpy()] = -1
    training = codes == PARTS.index(TRAINING)
    method = "isolation_forest"
    if "mahalanobis" in inputs.run_file["suite"]["add"]:
        method = "mahalanobis"
    result = StepResult(sizes={"p": len(names), "n_tr": int(training.sum())})
    add_unusual_row_findings(result, columns, names, training, method,
                             dataset=dataset, part=codes)
    add_drift_findings(result, columns, names, codes, date,
                       intervals.confidence_of(inputs.run_file), dataset=dataset)
    return result


def _drift_predictors_of(study: Path, profiles: list[dict[str, object]], targets: set[str]
                         ) -> tuple[dict[str, object], list[str]]:
    """Merge saved pooling Decisions and keep columns independent of outcome Lineage."""
    profile = profiles[0]
    top_levels = {}
    offered = set()
    reserved = {PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN}
    for view in profiles:
        top_levels.update(view["top_levels"])
        offered.update(name for name in view["predictors"]
                       if view["types"].get(name) in PREDICTOR_TYPES)
    candidates = sorted(offered - targets - reserved)
    origins = _feature_origins(study, study / profile["dataset"], profile["derived_sets"],
                               [*candidates, *sorted(targets | reserved)])
    blocked = targets | reserved
    for name in targets | reserved:
        blocked |= set(origins[name])
    kept = [name for name in candidates if origins[name] and blocked.isdisjoint(origins[name])]
    return profile | {"top_levels": top_levels}, kept


def add_unusual_row_findings(
    result: StepResult, columns: dict[str, pd.Series], predictors: list[str],
    training: np.ndarray, method: str, *, dataset: str = "", part: np.ndarray | None = None,
) -> None:
    """Save original Clean dataset row numbers and comparisons with other scored rows."""
    table = pd.DataFrame({name: columns[name] for name in predictors},
                         index=pd.RangeIndex(len(training)), copy=False)
    compare = None if part is None else (part >= 0) & ~training
    found = unusual_rows_of(table, predictors, training, SEED, method=method,
                            compare=compare)
    result.artifacts.append(_unusual_rows_artifact(found, method, dataset, part))
    if len(found.rows):
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(UNUSUAL_DIFFERENCES_ID, dataset), kind="table",
            title="How the unusual rows differ",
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


def _unusual_rows_artifact(found: UnusualRows, method: str, dataset: str,
                           part: np.ndarray | None) -> ArtifactData:
    """Label the scorer's marks with the original row number and Split part."""
    named = ("Robust Mahalanobis distance" if method == "mahalanobis" else "Isolation forest")
    caption = found.note
    if not found.note:
        caption = (
            f"{named} marked the highest-scoring 1% of eligible Training rows, rounded up. "
            f"It scored {number_text(found.scored_rows)} Training rows and left out "
            f"{number_text(found.left_out_rows)} with unusable values. The row numbers "
            "count from 1 in the Clean dataset. All rows remain in that dataset."
        )
    shown = pd.DataFrame({"row number": found.rows + 1})
    title = "Unusual Training rows"
    if part is not None:
        positions = found.rows if found.later_rows is None else np.sort(
            np.concatenate((found.rows, found.later_rows)))
        shown = pd.DataFrame({"row number": positions + 1,
                              "part": np.asarray(PARTS)[part[positions]]})
        title = f"Unusual rows in {dataset}"
        if found.scored_rows:
            caption += (f" It scored {number_text(found.compared_rows)} later rows. "
                        "Validation and Confirmation marks use the same scorer and the "
                        "Training score cutoff. A later row at the cutoff is marked if that "
                        "score is above the lowest Training score. The description below "
                        "compares Training rows.")
    return ArtifactData(
        id=artifact_id_of(UNUSUAL_ROWS_ID, dataset), kind="table", title=title,
        caption=caption, n=found.scored_rows + found.compared_rows, data=shown,
    )


def add_drift_findings(result: StepResult, columns: dict[str, pd.Series], predictors: list[str],
                       part: np.ndarray, date: str | None, level: float, *,
                       dataset: str = "") -> None:
    """Save PSI and held-out part comparisons with the Predictor read record."""
    by_part = drift.psi_between_parts(columns, predictors, part)
    between = drift.adversarial_validation_of(columns, predictors, part, seed=SEED, level=level)
    parts_read = set(by_part.parts_read) | set(between.parts_read)
    included = part >= 0
    included_rows = int(included.sum())
    result.artifacts.extend([
        ArtifactData(id=artifact_id_of(PSI_PARTS_ID, dataset), kind="table",
                     title="Population stability index by part",
                     caption="Training compared with Validation and Confirmation.",
                     n=included_rows, data=by_part.table),
        ArtifactData(id=artifact_id_of(ADVERSARIAL_ID, dataset), kind="table",
                     title="Adversarial validation",
                     caption="A model uses Predictor values to tell each part from Training. "
                             "The AUC uses rows held aside from that model's fit.",
                     n=int(between.table["score_rows"].sum()), data=between.table),
    ])
    calls = int(bool(by_part.parts_read))
    if date is not None:
        dates = columns[date] if included.all() else columns[date].where(included)
        by_year = drift.psi_between_years(columns, predictors, dates)
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(PSI_YEARS_ID, dataset), kind="table",
            title="Population stability index by year",
            caption=f"Calendar years in {date} compared with the earliest year. "
                    + " ".join(by_year.sentences),
            n=int(dates.notna().sum()), data=by_year.table,
        ))
        if not by_year.table.empty:
            parts_read.update(PARTS[index] for index in np.unique(part[dates.notna()]))
            calls += 1
    result.artifacts.append(ArtifactData(
        id=artifact_id_of(DRIFT_READ_ID, dataset), kind="test result",
        title="Parts read for drift",
        caption="Parts whose Predictor values the drift checks read.", n=included_rows,
        data={"parts": [name for name in PARTS if name in parts_read],
              "adversarial parts": list(between.parts_read)},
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


def predictors_against_targets(inputs: StepInputs) -> StepResult:
    """Each Predictor against each Target: the test grid, the association matrix, and the
    Target's difference where each Predictor is missing, each interval and test at the run's
    confidence level. The grid's exploratory tests and the missingness findings of a Target
    are one family, adjusted together."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    level = intervals.confidence_of(inputs.run_file)
    result = StepResult()
    met = []
    for target in _targets_of(inputs):
        profile = _profile_of(inputs.earlier, target)
        predictors = profile["predictors"]
        names = [target, *predictors]
        if profile["unit_key"] is not None:
            names.append(profile["unit_key"])
        columns = _analysis_columns(inputs.study_folder, profile, names)
        met.append(_pair_sizes_of(columns, profile))
        declared = _declared_predictors(inputs.run_file["objective"], target)
        rest = [name for name in predictors if name not in declared]
        units_of = {target: profile["units"]}
        exploratory = StepResult()
        if rest:
            exploratory = grid_of(columns, {target: rest}, SEED, profile["unit_key"],
                                  level=level, units_of=units_of)
        add_result(exploratory, _missingness_of(columns, profile, level))
        add_result(result, _adjusted_as_one_family(exploratory, target))
        if declared:
            directions = _declared_directions(inputs.run_file["objective"], target)
            tested = grid_of(columns, {target: declared}, SEED, profile["unit_key"],
                             level=level, units_of=units_of,
                             directions_of={target: directions})
            add_result(result, _as_declared(tested, inputs.run_file["objective"], target))
        result.artifacts.append(_associations_artifact(columns, target, predictors, level))
        add_result(result, _named_tests_of(inputs.run_file["suite"]["add"], profile,
                                           columns, level))
    return replace(result, sizes=gathered_sizes(met))


def collinearity_and_pruning(inputs: StepInputs) -> StepResult:
    """Collinearity, and the VIF pruning Proposal (a Decision), for each Target of two
    Predictors or more; the most terms of one Target's design (`q`), 0 where none has."""
    result = StepResult()
    met: list[dict[str, float]] = [{"q": 0}]
    for target in _targets_of(inputs):
        profile = _profile_of(inputs.earlier, target)
        predictors = profile["predictors"]
        if len(predictors) < 2:
            continue
        columns = _analysis_columns(inputs.study_folder, profile, predictors)
        vif_id = artifact_id_of("table:collinearity", target)
        vifs = vif_table(columns, predictors)
        # The design's terms: the constant, and the columns each Predictor takes.
        met.append({"q": 1 + int(vifs["df"].sum())})
        result.artifacts.extend([
            ArtifactData(id=vif_id, kind="table",
                         title=f"How much {target}'s Predictors overlap",
                         caption=VIF_CAPTION, n=len(columns[predictors[0]]),
                         data=vifs),
            ArtifactData(id=artifact_id_of("table:condition-indices", target), kind="table",
                         title=f"{target}'s Predictors: combinations that nearly cancel out",
                         caption=CONDITION_CAPTION, n=len(columns[predictors[0]]),
                         data=condition_indices(columns, predictors))])
        for proposal in pruning_proposals(columns, predictors, [], vif_id):
            result.proposals.append(replace(
                proposal, id=_pruning_id(target, proposal.id)))
    return replace(result, sizes=gathered_sizes(met))


def models(inputs: StepInputs) -> StepResult:
    """The full and pruned models, scored on the Validation part: every default, or only
    those the Run file's `suite.only` chooses."""
    result = StepResult()
    for _, found in _model_results_of(inputs):
        add_result(result, found)
    return result


def _model_results_of(inputs: StepInputs) -> Iterator[tuple[str, StepResult]]:
    """Yield one Target's fits and scores at a time so the runner can release each fit."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    only, best_from = _chosen_models_of(inputs)
    for target in _targets_of(inputs):
        yield target, _models_of(inputs, target, only=only, best_from=best_from)


def segments_and_leads(inputs: StepInputs) -> StepResult:
    """Segments and Leads, with the best model per Segment."""
    return _for_each_target(inputs, _segments_of)


def confirmation(inputs: StepInputs) -> StepResult:
    """The chosen models scored once on the Confirmation part."""
    return _for_each_target(inputs, _confirmation_of)


def _for_each_target(inputs: StepInputs,
                     result_of: Callable[[StepInputs, str], StepResult]) -> StepResult:
    """`result_of` each Target of the piece, gathered into one result, whose sizes are
    those of each Target's result gathered (`gathered_sizes`): their counts summed, the
    rest the most of them."""
    result = StepResult()
    met = []
    for target in _targets_of(inputs):
        found = result_of(inputs, target)
        add_result(result, found)
        met.append(found.sizes)
    return replace(result, sizes=gathered_sizes(met))


# --- Reading the Objective and the Clean dataset ----------------------------------------------


def _targets_of(inputs: StepInputs) -> list[str]:
    """The Targets this call of a step reads."""
    return [entry["target"] for entry in inputs.run_file["objective"]["targets"]]


def _left_out_of(run_file: dict[str, object], target: str) -> set[str]:
    """The Predictors of `target` a Decision on the Run plan's `leave_out:<Target>:<column>`
    Proposal accepted leaving out."""
    prefix = f"{LEAVE_OUT_PREFIX}{target}:"
    return {proposal_id.removeprefix(prefix)
            for proposal_id, decision in run_file.get("decisions", {}).items()
            if proposal_id.startswith(prefix) and decision["answer"] in GOING_AHEAD
            and not decision["stale"]}


def _predictors_named(run_file: dict[str, object], target: str) -> list[str]:
    """The Predictors the Objective offers `target`, less each one a Decision left out."""
    left_out = _left_out_of(run_file, target)
    for entry in run_file["objective"]["targets"]:
        if entry["target"] == target:
            return [name for name in entry["predictors"] if name not in left_out]
    refuse(f"The Objective has no Target named {target!r}. Check the Target's name in the Run "
           "file's objective.targets.")


def _profile_of_target(inputs: StepInputs, target: str) -> dict[str, object]:
    """What explore reads for `target`: the first Clean dataset named that holds it and every
    Predictor offered, each column's type, its Unit key, date, transforms, top levels and raw
    columns, its rows by part, its years of history, and the units the Objective names for it
    ("" for none); refused where no dataset holds them all, or where a column's type can't
    take its role."""
    predictors = _predictors_named(inputs.run_file, target)
    names = [target, *predictors]
    named = inputs.run_file["inputs"]
    for dataset in named["clean_datasets"]:
        types, derived, sources = _column_types_of(
            inputs.study_folder, dataset, named["derived_sets"])
        if all(name in types for name in names):
            _check_types(target, predictors, types)
            profile = _profile_of_dataset(inputs.study_folder, dataset, derived, target,
                                          predictors, types)
            profile["feature_types"] = types
            profile["column_sources"] = {name: sources[name] for name in names}
            profile["units"] = target_units_of(inputs.run_file["objective"]).get(target, "")
            return profile
    refuse(f"No Clean dataset named in the Run file holds {target} and every Predictor offered "
           f"for it ({', '.join(predictors)}). Check their names against the Clean dataset's "
           "columns, or name the Clean dataset that holds them in inputs.clean_datasets.")


def _column_types_of(study_folder: Path, dataset: str,
                     derived_sets: list[str]
                     ) -> tuple[dict[str, str], list[str], dict[str, str]]:
    """Each column's type in the Clean dataset `dataset` and the Derived sets named that were
    made from it, the names of those Derived sets and the source of each column."""
    types = column_types_of(read_column_index(study_folder / dataset))
    sources = dict.fromkeys(types, dataset)
    derived = []
    for name in derived_sets:
        index = read_column_index(study_folder / name)
        if index.get("clean_dataset") == dataset:
            derived.append(name)
            added = column_types_of(index)
            types.update(added)
            sources.update(dict.fromkeys(added, name))
    return types, derived, sources


def _check_types(target: str, predictors: list[str], types: dict[str, str]) -> None:
    """Refuse a Target or a Predictor whose type explore can't read in that role: a date, an
    identifier or free text."""
    if types[target] not in TARGET_TYPES:
        refuse(f"{target} is a {types[target]} column, and a Target must be a number, yes/no, "
               "a category or an ordered category. Offer a column of one of those types as "
               "the Target.")
    for name in predictors:
        if types[name] in DATE_TYPES:
            made = ", ".join(column for column in types if column.startswith(f"{name}_"))
            instead = f"Offer the Predictors prepare made from it instead: {made}."
            if not made:
                instead = ("prepare made no Predictor from it: propose its day of the week or "
                           "its days since the first date in prepare, then offer those.")
            refuse(f"{name} is a date, which the tests and models don't read as a Predictor. "
                   f"{instead}")
        if types[name] not in PREDICTOR_TYPES:
            refuse(f"{name} is a {types[name]} column, which the tests and models don't read "
                   "as a Predictor. Take it out of the Predictors offered.")


def _profile_of_dataset(study_folder: Path, dataset: str, derived: list[str], target: str,
                        predictors: list[str], types: dict[str, str]) -> dict[str, object]:
    """`_profile_made`'s profile, from the Clean dataset `dataset` that holds the Target."""
    folder = study_folder / dataset
    prepare_run_file = read_run_file(folder / RUN_FILE)
    lineage, _ = read_lineage(folder)
    columns = open_clean_dataset(folder)
    unit_keys = [key for key in unit_keys_of(prepare_run_file) if key in columns]
    unit_key = None
    if unit_keys:
        unit_key = unit_keys[0]
    split_unit, known_split_unit = prepared_split_unit(prepare_run_file)
    if known_split_unit and split_unit in columns:
        unit_key = split_unit
    date_column = _date_column_of(prepare_run_file, types)
    names = [target, *predictors]
    transforms = _transforms_of(lineage, names)
    parts = pd.Series(columns[PART_COLUMN]).value_counts()
    return {"target": target, "dataset": dataset, "derived_sets": derived,
            "target_type": types[target], "predictors": predictors,
            "types": {name: types[name] for name in [*names, *transforms] if name in types},
            "unit_key": unit_key, "date_column": date_column,
            "split_date": prepare_run_file["split"]["date_column"],
            "split_unit": split_unit,
            "known_split_unit": known_split_unit,
            "split_method": _prepared_split_method(prepare_run_file),
            "minimum_bin_units": (prepare_run_file["split"].get("floors") or {}).get(
                "units", 1),
            "kept_copies": may_have_kept_copies(prepare_run_file),
            "years_of_history": _years_of(columns, date_column),
            "transforms": {name: other for name, other in transforms.items()
                           if other in types},
            "transform_changes": _transform_changes_of(prepare_run_file, lineage),
            "top_levels": _top_levels_of(prepare_run_file, predictors),
            "raw_columns": {name: _raw_columns_of(lineage, name) for name in names},
            "rows": len(columns[PART_COLUMN]),
            "rows_by_part": {part: int(parts.get(part, 0))
                             for part in (TRAINING, VALIDATION, CONFIRMATION)}}


def _prepared_split_method(prepare: dict[str, object]) -> str:
    """The method Prepare used when it is recorded on the saved Split Proposal."""
    for item in prepare["proposals"]:
        if item["id"] == SPLIT_PROPOSAL_ID:
            return item["change"]["method"]
    return prepare["split"]["method"]


def _raw_columns_of(lineage: list[LineageEntry], name: str) -> list[str]:
    """The Raw data columns `name` was made from, or the column itself where it is one."""
    raw = raw_columns_of(lineage, name)
    if not raw:
        return [name]
    return raw


def _date_column_of(prepare_run_file: dict[str, object], types: dict[str, str]) -> str | None:
    """The date the Clean dataset's Split cut on, or else its first date column, or None."""
    date_column = prepare_run_file["split"]["date_column"]
    if date_column in types:
        return date_column
    dates = [name for name, column_type in types.items() if column_type in DATE_TYPES]
    if dates:
        return dates[0]
    return None


def _years_of(columns: dict[str, pd.Series], date_column: str | None) -> float:
    """The years the date column spans, from its first day to its last; 0 without one."""
    if date_column is None:
        return 0.0
    days = columns[date_column].to_numpy().astype("datetime64[D]")
    days = days[~np.isnat(days)]
    if len(days) == 0:
        return 0.0
    return round(float((days.max() - days.min()).astype(int) + 1) / DAYS_A_YEAR, 3)


def _transforms_of(lineage: list[LineageEntry], names: list[str]) -> dict[str, str]:
    """For each of `names` that is a transform prepare made, or that prepare transformed, the
    other column of the pair: the before beside the after."""
    pairs = {}
    for entry in lineage:
        if entry.decision_id is not None and entry.decision_id.startswith("transform:"):
            raw = entry.decision_id.removeprefix("transform:")
            if entry.column in names or raw in names:
                pairs[entry.column] = raw
                pairs[raw] = entry.column
    return pairs


def _transform_changes_of(prepare_run_file: dict[str, object],
                          lineage: list[LineageEntry]) -> dict[str, dict[str, object]]:
    """The change each transform prepare made kept, by the column it made: its Proposal's,
    or as its Decision changed it, such as `{"transform": "box_cox", "lambda": 0.0}`, which a
    Model card shows beside the Predictor."""
    proposals = {entry["id"]: entry for entry in prepare_run_file["proposals"]}
    changes = {}
    for entry in lineage:
        made = (entry.decision_id is not None and entry.decision_id.startswith("transform:")
                and not entry.left_as_it_was and entry.decision_id in proposals)
        if not made:
            continue
        decision = decision_in(prepare_run_file["decisions"], entry.decision_id)
        if decision is not None:
            changes[entry.column] = _kept_change(Proposal(**proposals[entry.decision_id]),
                                                 decision)
    return changes


def _top_levels_of(prepare_run_file: dict[str, object],
                   predictors: list[str]) -> dict[str, dict[str, object]]:
    """Each Predictor whose `top_levels:` Proposal prepare's Decision accepted or changed: the
    levels kept, and the level the rest are read as."""
    proposals = {entry["id"]: entry for entry in prepare_run_file["proposals"]}
    kept = {}
    for name in predictors:
        proposal_id = f"top_levels:{name}"
        decision = prepare_run_file["decisions"].get(proposal_id)
        if proposal_id not in proposals or decision is None:
            continue
        if decision["answer"] not in GOING_AHEAD or decision["stale"]:
            continue
        change = proposals[proposal_id]["change"]
        if decision["answer"] == "change" and isinstance(decision["new_value"], dict):
            change = change | decision["new_value"]
        if decision["answer"] == "change" and isinstance(decision["new_value"], list):
            change = change | {"top_levels": decision["new_value"]}
        kept[name] = {"levels": [str(level) for level in change["top_levels"]],
                      "other": str(change["other"]), "decision": proposal_id,
                      "in_bulk": bool(decision["made_in_bulk"])}
    return kept


def _top_levels_entries(profile: dict[str, object]) -> list[LineageEntry]:
    """A Lineage entry for each Predictor read with only its top levels, for this Target."""
    entries = []
    for name, kept in profile["top_levels"].items():
        entries.append(LineageEntry(
            column=name, step=STEP_TWO,
            reason=(f"Read with its {count_of(len(kept['levels']), 'most common level')} and "
                    f"the rest as \"{kept['other']}\" in {profile['target']}'s tests and "
                    f"models, as prepare's Decision on {kept['decision']} kept them; the Clean "
                    "dataset keeps every level."),
            raw_columns=profile["raw_columns"][name],
            artifact_id=artifact_id_of(PROFILE, profile["target"]),
            decision_id=kept["decision"],
            accepted_in_bulk=kept["in_bulk"]))
    return entries


def _check_hypotheses(run_file: dict[str, object], target: str,
                      predictors: list[str]) -> None:
    """Refuse a declared hypothesis on `target` naming a Predictor a Decision left out or it
    isn't offered, and two declared hypotheses naming one Predictor in different directions."""
    directions: dict[str, set[str]] = {}
    left_out = _left_out_of(run_file, target)
    for hypothesis in run_file["objective"]["hypotheses"]:
        if hypothesis["target"] != target:
            continue
        dropped = [name for name in hypothesis["predictors"] if name in left_out]
        if dropped:
            refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names "
                   f"{', '.join(dropped)}, which a Decision on the Run plan left out of "
                   f"{target}'s Predictors. Take {', '.join(dropped)} out of the hypothesis, "
                   f"or keep it by rejecting the Proposal "
                   f"{LEAVE_OUT_PREFIX}{target}:{dropped[0]}, and call run.go() again.")
        absent = [name for name in hypothesis["predictors"] if name not in predictors]
        if absent:
            refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names Predictors "
                   f"{target} isn't offered: {', '.join(absent)}. Offer them for {target}, "
                   "or take them out of the hypothesis.")
        for name in hypothesis["predictors"]:
            directions.setdefault(name, set()).add(hypothesis["direction"])
    for name, named in directions.items():
        if len(named) > 1:
            refuse(f"The declared hypotheses on {target} name {name} in different directions: "
                   f"{', '.join(sorted(named))}. Give {name} one direction in every "
                   "hypothesis that names it.")


def _profile_of(earlier: dict[str, StepResult], target: str) -> dict[str, object]:
    """What step 2 wrote about `target`."""
    return artifact_of(earlier[STEP_TWO], artifact_id_of(PROFILE, target)).data


def _opened_columns(study_folder: Path, profile: dict[str, object],
                    names: list[str]) -> dict[str, pd.Series]:
    """The columns `names` of the Target's Clean dataset and its Derived sets, mapped from
    their files, each Predictor with top levels read as its Decision kept them."""
    names = list(dict.fromkeys(names))
    folder = study_folder / profile["dataset"]
    held = [entry["name"] for entry in read_column_index(folder)["columns"]]
    columns = open_clean_dataset(folder, [name for name in names if name in held])
    for derived in profile["derived_sets"]:
        derived_folder = study_folder / derived
        in_set = [entry["name"] for entry in read_column_index(derived_folder)["columns"]]
        columns |= open_clean_dataset(derived_folder,
                                      [name for name in names if name in in_set])
    for name, kept in profile["top_levels"].items():
        if name in columns:
            columns[name] = _with_top_levels(columns[name], kept["levels"], kept["other"])
    return columns


def _with_top_levels(series: pd.Series, levels: list[str], other: str) -> pd.Series:
    """`series`, a category, with every level but `levels` read as one level, `other`."""
    old_levels = [str(level) for level in series.dtype.categories]
    new_levels = [level for level in old_levels if level in levels] + [other]
    position = {level: number for number, level in enumerate(new_levels)}
    mapping = np.array([position.get(level, len(new_levels) - 1) for level in old_levels],
                       dtype=np.int64)
    codes = np.asarray(series.array.codes)
    new_codes = np.full(len(codes), -1, dtype=np.int64)
    present = codes >= 0
    new_codes[present] = mapping[codes[present]]
    return pd.Series(pd.Categorical.from_codes(new_codes, new_levels), name=series.name)


def _columns_at(study_folder: Path, profile: dict[str, object], names: list[str],
                positions: np.ndarray) -> dict[str, pd.Series]:
    """The columns `names` on the Clean dataset's rows at `positions` only, renumbered from
    0."""
    columns = _opened_columns(study_folder, profile, names)
    return {name: series.iloc[positions].reset_index(drop=True)
            for name, series in columns.items()}


def _analysis_columns(study_folder: Path, profile: dict[str, object],
                      names: list[str]) -> dict[str, pd.Series]:
    """The columns `names` on the Training and Validation parts' rows only: what every step
    before the last reads, so the Confirmation part stays unopened."""
    part = open_clean_dataset(study_folder / profile["dataset"], [PART_COLUMN])[PART_COLUMN]
    positions = np.flatnonzero(np.isin(np.asarray(part.astype(str)), [TRAINING, VALIDATION]))
    return _columns_at(study_folder, profile, names, positions)


def _target_by_part_artifact(study_folder: Path, profile: dict[str, object]) -> ArtifactData:
    """The Target's spread in the Training and Validation parts, side by side: the Split's
    balance on the Target, once it is known (prepare's checks never read a Target)."""
    target = profile["target"]
    columns = _analysis_columns(study_folder, profile, [target, PART_COLUMN])
    part = np.asarray(columns[PART_COLUMN].astype(str))
    rows = []
    for name in (TRAINING, VALIDATION):
        in_part = columns[target][part == name]
        rows.append({"part": name} | _summary_of(in_part, profile["target_type"]))
    return ArtifactData(
        id=artifact_id_of("table:target-by-part", target), kind="table",
        title=f"{target} in the Training and Validation parts",
        caption=(f"{target}'s quantiles (or each level's share) in the Training and the "
                 "Validation part: parts drawn alike should hold it alike, so compare them. "
                 "The Confirmation part "
                 "stays unopened until the last step."),
        n=len(part), data=pd.DataFrame(rows))


def _summary_of(series: pd.Series, column_type: str) -> dict[str, object]:
    """A column's rows, missing values, and its five quantiles (a measure) or each level's
    share of the rows with a value (any other type)."""
    summary = {"rows": len(series), "missing": int(series.isna().sum())}
    if column_type in MEASURE_TYPES:
        quantiles = exact_quantiles(numbers_of(series), BOX_QUANTILES)
        return summary | dict(zip(BOX_NAMES, quantiles, strict=True))
    shares = series.value_counts(normalize=True, sort=False)
    return summary | {f"share {level}": float(share) for level, share in shares.items()}


# --- Small shared pieces ----------------------------------------------------------------------


def _pruning_id(target: str, proposal_id: str) -> str:
    """A pruning Proposal's id for one Target, `prune:<target>:<members>`, since each Target
    has its own Predictors and its own pruning Decision."""
    return f"prune:{target}:{proposal_id.removeprefix('prune:')}"


def _interval_of(low: float, high: float) -> tuple[float, float] | None:
    """An interval, or None where either end is missing."""
    if json_number_of(low) is None or json_number_of(high) is None:
        return None
    return (float(low), float(high))


def _check_suite_names(names: list[str]) -> None:
    """Check the suite additions when a step is called with its own inputs."""
    for name in names:
        problems = suite_add_name_problems(name)
        if problems:
            refuse(problems[0])


def _arguments_of(names: list[str], kind: str) -> list[list[str]]:
    """The `suite.add` names of `kind` that take arguments, each split at its colons."""
    return [name.split(":") for name in names if name.split(":")[0] == kind]


# --- Step 3: distributions --------------------------------------------------------------------


def _distributions_of(inputs: StepInputs, target: str) -> StepResult:
    """One Target's distributions: its and its Predictors' quantiles or levels, the fits of
    each measure and the column its transform pairs it with, box plots per level, and the
    weekly control charts."""
    profile = _profile_of(inputs.earlier, target)
    shown = list(dict.fromkeys([target, *profile["predictors"], *_partners_of(profile)]))
    measures = [name for name in shown if profile["types"][name] in MEASURE_TYPES]
    categories = [name for name in shown if profile["types"][name] in CATEGORY_TYPES]
    names = list(shown)
    if profile["date_column"] is not None:
        names.append(profile["date_column"])
    columns = _analysis_columns(inputs.study_folder, profile, names)
    result = StepResult(sizes={"p_m": len(measures), "W": 0})
    if profile["date_column"] is not None:
        result.sizes["W"] = weeks_of(columns[profile["date_column"]])
    result.artifacts.append(_quantiles_artifact(target, columns, measures))
    if categories:
        result.artifacts.append(_levels_artifact(target, columns, categories))
    for name in measures:
        fits = fits_of(numbers_of(columns[name]), profile["types"][name], SEED)
        result.artifacts.append(_fits_artifact(target, name, fits))
        result.samples.append(fits.sample)
    result.artifacts.extend(_box_artifacts(profile, columns))
    result.artifacts.extend(_chart_artifacts(inputs.run_file["suite"]["add"], profile, columns))
    return result


def _partners_of(profile: dict[str, object]) -> list[str]:
    """The column each offered column's transform pairs it with, the before or the after."""
    offered = [profile["target"], *profile["predictors"]]
    return [profile["transforms"][name] for name in offered if name in profile["transforms"]]


def _quantiles_artifact(target: str, columns: dict[str, pd.Series],
                        measures: list[str]) -> ArtifactData:
    """Each measure's quantiles, from every Training and Validation row."""
    return ArtifactData(
        id=artifact_id_of("table:quantiles", target), kind="table",
        title=f"The quantiles of {target} and its measured Predictors",
        caption=("Each measure's median and quantiles, exact, from every Training and "
                 "Validation row: a skewed measure is read by these, not by its mean."),
        n=len(next(iter(columns.values()))),
        data=quantiles_table_of((name, columns[name]) for name in measures))


def _levels_artifact(target: str, columns: dict[str, pd.Series],
                     categories: list[str]) -> ArtifactData:
    """Each category's levels, with their rows and share."""
    return ArtifactData(
        id=artifact_id_of("table:levels", target), kind="table",
        title=f"The levels of {target}'s category columns",
        caption=("Each level's rows and share of the rows with a value, in the Training and "
                 "Validation parts. A Predictor read with only its top levels shows them so."),
        n=len(next(iter(columns.values()))),
        data=levels_table_of((name, columns[name]) for name in categories))


def _fits_artifact(target: str, name: str, fits: DistributionFits) -> ArtifactData:
    """One measure's distribution fits, each with its AIC and Anderson-Darling misfit, and
    why each distribution not fitted wasn't."""
    return ArtifactData(
        id=artifact_id_of("table:fits", target, name), kind="table",
        title=f"Distributions fitted to {name}",
        caption=(f"Each distribution fitted to {name} by maximum likelihood, on "
                 f"{sample_size_text(fits.sample)}; its skew is {number_text(fits.skew)}. "
                 "The lower a fit's AIC, the better it fits among fits of its kind; a column "
                 "and its transform are fitted on the same rows."),
        n=fits.sample.size, data=fits_table_of(fits))


def _box_artifacts(profile: dict[str, object],
                   columns: dict[str, pd.Series]) -> list[ArtifactData]:
    """A box plot's five numbers per level: the Target's by each category Predictor, or each
    measured Predictor's by each level of a category Target."""
    target = profile["target"]
    target_is_measure = profile["types"][target] in MEASURE_TYPES
    artifacts = []
    for name in profile["predictors"]:
        predictor_is_measure = profile["types"][name] in MEASURE_TYPES
        if target_is_measure == predictor_is_measure:
            continue
        measure, groups = name, target
        if target_is_measure:
            measure, groups = target, name
        artifacts.append(ArtifactData(
            id=artifact_id_of("table:box", target, name), kind="table",
            title=f"{measure} by each level of {groups}",
            caption=(f"A box plot's five numbers of {measure} at each level of {groups}: "
                     "minimum, quartiles, median and maximum, exact, from the Training and "
                     "Validation rows. Brown-Forsythe's test of their spreads is in the test "
                     "grid."),
            n=len(columns[measure]), data=_box_table(columns[measure], columns[groups])))
    return artifacts


def _box_table(measure: pd.Series, groups: pd.Series) -> pd.DataFrame:
    """`measure`'s rows and five numbers at each level of the category `groups`."""
    values = numbers_of(measure)
    codes = np.asarray(groups.array.codes)
    rows = []
    for code, level in enumerate(groups.dtype.categories):
        here = values[codes == code]
        rows.append({"level": str(level), "n": int((~np.isnan(here)).sum())}
                    | dict(zip(BOX_NAMES, exact_quantiles(here, BOX_QUANTILES), strict=True)))
    return pd.DataFrame(rows)


def _chart_artifacts(added: list[str], profile: dict[str, object],
                     columns: dict[str, pd.Series]) -> list[ArtifactData]:
    """The weekly control chart of a number or yes/no Target, and of each Predictor
    `control_chart:` names, where the Target has a date; none without one."""
    date = profile["date_column"]
    if date is None:
        return []
    target = profile["target"]
    chartable = (*MEASURE_TYPES, *YES_NO_TYPES)
    rule_names = [rule.name for rule in RUN_RULES]
    rules = [name for name in added if name in rule_names]
    charted = []
    if profile["types"][target] in chartable:
        charted.append((target, artifact_id_of("table:control-chart", target)))
    for parts in _arguments_of(added, CONTROL_CHART):
        if parts[1] in profile["predictors"]:
            charted.append((parts[1], artifact_id_of("table:control-chart", target, parts[1])))
    artifacts = []
    for name, artifact_id in charted:
        if profile["types"][name] not in chartable:
            refuse(f"A control chart charts a number or yes/no column, and {name} is a "
                   f"{profile['types'][name]} column. Take control_chart:{name} out of "
                   "suite.add.")
        chart = weekly_chart_of(columns[name], columns[date], rules)
        if chart is not None:
            artifacts.append(_chart_artifact(artifact_id, name, chart))
    return artifacts


def _chart_artifact(artifact_id: str, name: str, chart: ControlChart) -> ArtifactData:
    """A weekly control chart as its table (`suite_control_charts.chart_table_of`)."""
    each_week = "the week's mean (for yes/no, its share of yes) as one point"
    return ArtifactData(
        id=artifact_id, kind="table", title=f"{name} week by week",
        caption=" ".join([f"{name} each week on the {chart.chart} chart, {each_week}, from the "
                          "Training and Validation rows, with limits at 3 sigma.",
                          *chart.notes, left_out_sentence(chart.rows_missing,
                                                          "with no value")]),
        n=chart.n, data=chart_table_of(chart))


# --- Predictors against Targets ---------------------------------------------------------------


def _declared_predictors(objective: dict[str, object], target: str) -> list[str]:
    """The Predictors of `target` a declared hypothesis names, in the order named."""
    named = []
    for hypothesis in objective["hypotheses"]:
        if hypothesis["target"] == target:
            named += hypothesis["predictors"]
    return list(dict.fromkeys(named))


def _declared_directions(objective: dict[str, object], target: str) -> dict[str, str]:
    """Each Predictor of `target` a declared hypothesis names, with the direction its
    hypothesis declares ("two-sided", "greater" or "less"), which `_check_hypotheses` holds
    to one a Predictor."""
    directions = {}
    for hypothesis in objective["hypotheses"]:
        if hypothesis["target"] == target:
            for name in hypothesis["predictors"]:
                directions.setdefault(name, hypothesis["direction"])
    return directions


def _as_declared(tested: StepResult, objective: dict[str, object], target: str) -> StepResult:
    """The grid's result on the Predictors declared hypotheses name, made the declared family:
    its ranking table's p-values adjusted by Holm across them, its ledger entries "declared",
    and its claims primary, each saying the hypothesis it answers."""
    ranked_id = artifact_id_of("table:tests-ranked", target)
    artifacts = []
    holm = {}
    for artifact in tested.artifacts:
        if artifact.id == ranked_id:
            ranking = _with_holm(artifact.data)
            holm = {str(predictor): json_number_of(adjusted) for predictor, adjusted in zip(
                ranking["predictor"], ranking["adjusted p-value"], strict=True)}
            artifact = replace(
                artifact, id=artifact_id_of(ranked_id, "declared"), data=ranking,
                caption=(f"Each Predictor a declared hypothesis on {target} names, ranked by "
                         "the size of its effect, with Holm's adjusted p-value across the "
                         "declared hypotheses' tests."))
        artifacts.append(artifact)
    entries = [replace(entry, family="declared") if entry.adjusted_p_value is None
               else replace(entry, family="declared", adjusted_p_value=holm[entry.columns[0]])
               for entry in tested.ledger_entries]
    claims = []
    declared = _declared_predictors(objective, target)
    for claim, predictor in zip(tested.claims, declared, strict=True):
        text = claim.text
        for hypothesis in objective["hypotheses"]:
            if hypothesis["target"] == target and predictor in hypothesis["predictors"]:
                text += f" Declared before the run as: \"{hypothesis['claim']}\""
        claims.append(replace(claim, primary=True, text=text))
    return replace(tested, artifacts=artifacts, ledger_entries=entries, claims=claims)


def _missingness_of(columns: dict[str, pd.Series], profile: dict[str, object],
                    level: float) -> StepResult:
    """For a number or yes/no Target, its difference where each Predictor is missing on 1%
    of its rows or more (`missing_data.missing_differences`, resampling the Unit key, or rows
    where there is none, at confidence `level`): each an Artifact, a Test ledger entry and an
    exploratory claim. Each entry carries its p-value as its adjusted one until
    `_adjusted_as_one_family` adjusts it with the grid's."""
    target = str(profile["target"])
    if profile["target_type"] not in (*MEASURE_TYPES, *YES_NO_TYPES):
        return StepResult()
    yes_no = profile["target_type"] in YES_NO_TYPES
    row_units = np.arange(len(columns[target]))
    if profile["unit_key"] is not None:
        key = columns[profile["unit_key"]]
        row_units = key.to_numpy()
        if isinstance(key.dtype, pd.CategoricalDtype):
            row_units = np.asarray(key.array.codes)
    differences = missing_differences(columns, target, profile["predictors"], row_units,
                                      yes_no=yes_no, seed=SEED, level=level)
    bases = [artifact_id_of("test:missingness", target, item.predictor)
             for item in differences]
    ids = _distinct_test_ids(bases, [(item.predictor, 0) for item in differences])
    result = StepResult()
    for difference, artifact_id in zip(differences, ids, strict=True):
        add_result(result, _missingness_result(difference, artifact_id,
                                               str(profile["units"]), level))
    return result


def _missingness_result(difference: MissingDifference, artifact_id: str,
                        target_units: str, level: float) -> StepResult:
    """One missingness finding as an Artifact, a Test ledger entry and an exploratory claim,
    whose sentence writes the Target's `target_units` after a mean difference, points after a
    difference in rate."""
    rows = difference.rows_missing + difference.rows_present
    interval = _interval_of(*difference.interval)
    p_value = json_number_of(difference.p_value)
    sentence = missing_difference_sentence(difference, units=target_units)
    text = (f"{sentence} Of the {count_of(rows, 'row')} holding {difference.target}, "
            f"{number_text(difference.rows_missing)} miss {difference.predictor}; the "
            f"interval resamples whole Units.")
    note = ("Counted with the grid's tests of the Target in the Benjamini-Hochberg "
            "adjustment. The p-value is read from the interval's resamples.")
    return StepResult(
        artifacts=[ArtifactData(
            id=artifact_id, kind="test result",
            title=f"{difference.target} where {difference.predictor} is missing",
            caption=(f"{difference.target}'s {difference.measure} between the rows missing "
                     f"{difference.predictor} and the rows holding it, with its "
                     f"{intervals.level_text(level)} interval resampling whole Units (seed "
                     f"{SEED}). {note}"),
            n=rows,
            data={"target": difference.target, "predictor": difference.predictor,
                  "measure": difference.measure,
                  "estimate": json_number_of(difference.estimate),
                  "interval": [json_number_of(bound) for bound in difference.interval],
                  "p-value": p_value, "rows missing": difference.rows_missing,
                  "rows present": difference.rows_present})],
        ledger_entries=[LedgerEntry(
            method=MISSINGNESS, family="exploratory", shown=True, target=difference.target,
            columns=[difference.predictor], n=rows,
            estimate=json_number_of(difference.estimate), interval=interval,
            p_value=p_value, adjusted_p_value=p_value, artifact_id=artifact_id, note=note)],
        claims=[Claim(text=text, n=rows, primary=False, citations=[artifact_id],
                      target=difference.target, estimate=json_number_of(difference.estimate),
                      interval=interval,
                      guide_entries=[MISSINGNESS_ENTRY, "benjamini-hochberg"],
                      ledger_id=artifact_id if p_value is not None else None)])


def _adjusted_as_one_family(tested: StepResult, target: str) -> StepResult:
    """`tested`, the grid's exploratory tests of `target` and its missingness findings, with
    Benjamini-Hochberg's adjustment made across them together: every ledger entry that
    carries an adjusted p-value (each pair's main test, each finding) adjusted again with the
    rest, and the ranking table's adjusted p-values set to its Predictors' entries'."""
    entries = list(tested.ledger_entries)
    members = [index for index, entry in enumerate(entries)
               if entry.adjusted_p_value is not None]
    adjusted = intervals.benjamini_hochberg_adjusted([entries[index].p_value
                                                      for index in members])
    for index, adjusted_p_value in zip(members, adjusted, strict=True):
        entries[index] = replace(entries[index], adjusted_p_value=adjusted_p_value)
    findings = [entry for entry in entries if entry.method == MISSINGNESS]
    if not findings:
        return tested
    by_predictor = {entry.columns[0]: entry.adjusted_p_value for entry in entries
                    if entry.method != MISSINGNESS and entry.adjusted_p_value is not None}
    ranked_id = artifact_id_of("table:tests-ranked", target)
    artifacts = []
    for artifact in tested.artifacts:
        if artifact.id == ranked_id:
            ranking = artifact.data.copy()
            ranking["adjusted p-value"] = [by_predictor.get(str(predictor), math.nan)
                                           for predictor in ranking["predictor"]]
            artifact = replace(artifact, data=ranking, caption=(
                f"{artifact.caption} The adjustment also counts "
                f"{count_of(len(findings), 'difference')} in {target} where a Predictor is "
                "missing."))
        artifacts.append(artifact)
    return replace(tested, artifacts=artifacts, ledger_entries=entries)


def _with_holm(ranking: pd.DataFrame) -> pd.DataFrame:
    """A copy of the ranking, its adjusted p-values Holm's across its tested Predictors."""
    ranking = ranking.copy()
    tested = ranking["p-value"].notna()
    ranking.loc[tested, "adjusted p-value"] = intervals.holm_adjusted(
        ranking.loc[tested, "p-value"].to_list())
    return ranking


def _pair_sizes_of(columns: dict[str, pd.Series], profile: dict[str, object]
                   ) -> dict[str, float]:
    """The pairs of the Target and each of its Predictors the test grid tests, by kind (both
    numbers, a number and a category of two levels or of more, both categories), and the
    levels of the widest category among them (`k`), as `columns` give them."""
    target = profile["target"]
    levels = {name: int(columns[name].nunique()) for name in [target, *profile["predictors"]]
              if profile["types"][name] in CATEGORY_TYPES}
    sizes: dict[str, float] = dict.fromkeys(
        [NUMBER_PAIRS, TWO_GROUP_PAIRS, MANY_GROUP_PAIRS, TABLE_PAIRS], 0)
    for predictor in profile["predictors"]:
        grouped = [levels[name] for name in (target, predictor) if name in levels]
        if len(grouped) == 0:
            sizes[NUMBER_PAIRS] += 1
        elif len(grouped) == 2:
            sizes[TABLE_PAIRS] += 1
        elif grouped[0] <= 2:
            sizes[TWO_GROUP_PAIRS] += 1
        else:
            sizes[MANY_GROUP_PAIRS] += 1
    sizes["k"] = max(levels.values(), default=0)
    return sizes


def _associations_artifact(columns: dict[str, pd.Series], target: str,
                           predictors: list[str], level: float) -> ArtifactData:
    """The association matrix of the Target and its Predictors, every pair measured, each
    interval at confidence `level`."""
    names = [target, *predictors]
    matrix = association_matrix({name: columns[name] for name in names}, SEED, level)
    return ArtifactData(
        id=artifact_id_of("table:associations", target), kind="table",
        title=f"How {target} and its Predictors go together, pair by pair",
        caption=(f"Every pair of {target} and its Predictors, each measured as its two types "
                 f"call for, with a {intervals.level_text(level)} interval (seed {SEED}), on "
                 "the Training and Validation rows."),
        n=len(columns[target]), data=matrix)


def _named_tests_of(added: list[str], profile: dict[str, object],
                    columns: dict[str, pd.Series], level: float) -> StepResult:
    """The tests `suite.add` names for this Target: a standard value's test, or the two-way
    ANOVA of a number Target offered both its Predictors, each interval at confidence
    `level`."""
    target = profile["target"]
    outcomes = []
    added = list(dict.fromkeys(added))
    for row in STANDARD_TESTS:
        for parts in _arguments_of(added, row.name):
            if parts[1] == target:
                outcome = row.function(columns[target], float(parts[2]), level)
                outcomes.append((outcome, [], (":".join(parts), 0)))
    for parts in _arguments_of(added, TWO_WAY_ANOVA):
        if _takes_two_way_anova(profile, parts[1:3]):
            terms = two_way_anova(columns[target], columns[parts[1]], columns[parts[2]],
                                  interaction=len(parts) == 4)
            outcomes += [(outcome, parts[1:3], (":".join(parts), ordinal))
                         for ordinal, outcome in enumerate(terms)]
    bases = [artifact_id_of("test:named", target, outcome.test, outcome.predictor)
             for outcome, _, _ in outcomes]
    ids = _distinct_test_ids(bases, [key for _, _, key in outcomes])
    result = StepResult()
    for (outcome, read, _), artifact_id in zip(outcomes, ids, strict=True):
        add_result(result, _named_test_result(outcome, read, artifact_id))
    return result


def _distinct_test_ids(bases: list[str], keys: list[tuple[str, int]]) -> list[str]:
    """Keep an unambiguous test ID, and number colliding IDs in identity order."""
    available = Counter(base.casefold() for base in bases)
    taken = set(available)
    numbers: Counter[str] = Counter()
    ids = bases.copy()
    for index in sorted(range(len(bases)), key=keys.__getitem__):
        base = bases[index]
        folded = base.casefold()
        if available[folded] == 1:
            continue
        number = numbers[folded] + 1
        candidate = f"{base}-{number}"
        while candidate.casefold() in taken:
            number += 1
            candidate = f"{base}-{number}"
        taken.add(candidate.casefold())
        numbers[folded] = number
        ids[index] = candidate
    return ids


def _takes_two_way_anova(profile: dict[str, object], pair: list[str]) -> bool:
    """Whether the Target is a number offered both of `pair` as category Predictors."""
    if profile["types"][profile["target"]] not in MEASURE_TYPES:
        return False
    return all(name in profile["predictors"] and profile["types"][name] in CATEGORY_TYPES
               for name in pair)


def _named_test_result(outcome: Outcome, read: list[str], artifact_id: str) -> StepResult:
    """A named test's outcome as an Artifact, a Test ledger entry and an exploratory claim,
    grouped apart from the grid's tests."""
    effect = outcome.in_units
    if effect is None:
        effect = outcome.standardized
    data = {"test": outcome.test, "target": outcome.target, "predictor": outcome.predictor,
            "statistic": json_number_of(outcome.statistic),
            "df": [json_number_of(df) for df in outcome.df],
            "p-value": json_number_of(outcome.p_value), "n": outcome.n,
            "measure": effect.measure, "estimate": json_number_of(effect.estimate),
            "95% interval": [json_number_of(bound) for bound in effect.interval],
            "note": outcome.note}
    interval = _interval_of(*effect.interval)
    note = "Named in the Run file's suite.add; not adjusted with the grid's tests."
    text = (f"{outcome.test} of {outcome.target} against {outcome.predictor}: "
            f"{effect.measure}. {note}")
    p_value = json_number_of(outcome.p_value)
    return StepResult(
        artifacts=[ArtifactData(id=artifact_id, kind="test result",
                                title=f"{outcome.test}: {outcome.target}, {outcome.predictor}",
                                caption=note, n=outcome.n, data=data)],
        ledger_entries=[LedgerEntry(
            method=outcome.test, family="exploratory", shown=True, target=outcome.target,
            columns=read, n=outcome.n, estimate=json_number_of(effect.estimate),
            interval=interval, p_value=p_value,
            artifact_id=artifact_id, note=note)],
        claims=[Claim(text=text, n=outcome.n, primary=False, citations=[artifact_id],
                      target=outcome.target, estimate=json_number_of(effect.estimate),
                      interval=interval, guide_entries=[_guide_entry_of(outcome.test)],
                      ledger_id=artifact_id if p_value is not None else None)])


def _guide_entry_of(test: str) -> str:
    """The Statistics guide entry of a test explore runs, by its name: a row of the tests
    tables', or the two-way ANOVA's."""
    entries = [row.guide_entry for row in [*TESTS, *STANDARD_TESTS] if row.name == test]
    if entries:
        return entries[0]
    return TWO_WAY_ANOVA_ENTRY


# --- Models -----------------------------------------------------------------------------------


def _chosen_models_of(inputs: StepInputs) -> tuple[dict[str, list[str]] | None, str | None]:
    """The models the Run file's `suite.only` chooses for each Target, by their Run file
    names, and the earlier run "best" read them from: None and None where it is null, so every
    default runs. A list gives each Target the models it names that read the Target's type,
    and each that reads no Target of the run, which the fit leaves out with a warning."""
    only = inputs.run_file["suite"]["only"]
    if only is None:
        return None, None
    if only == BEST:
        best = best_of_latest_run(inputs.run_file, inputs.study_folder)
        return best.models, best.run
    types = {target: _profile_of(inputs.earlier, target)["target_type"]
             for target in _targets_of(inputs)}
    chosen = {target: [] for target in types}
    for name in only:
        row = model_row(name)
        if row.tier == OUT:
            continue
        reads = set(row.target_types)
        reads_no_target = not reads & set(types.values())
        for target, target_type in types.items():
            if target_type in reads or reads_no_target:
                chosen[target].append(name)
    return chosen, None


def _models_of(inputs: StepInputs, target: str, *, only: dict[str, list[str]] | None,
               best_from: str | None) -> StepResult:
    """One Target's models, on every Predictor offered and on those its pruning Decisions
    keep, scored on the Validation part, with their checks and Proposals: every default, or,
    where `only` gives the Target's list, only those (`best_from` naming the earlier run
    "best" read them from)."""
    profile = _profile_of(inputs.earlier, target)
    pruning = [proposal for proposal in inputs.earlier[PRUNING_STEP].proposals
               if proposal.id.startswith(f"prune:{target}:")]
    sets, entries = _predictor_sets_of(inputs, profile, pruning)
    added = _added_models_of(inputs.run_file, target)
    chosen = None if only is None else only[target]
    settings = inputs.run_file["suite"]["settings"]
    columns = _model_columns_of(inputs.study_folder, profile, sets)
    fill_proposal = _fill_proposal_of(inputs.run_file, profile, sets, columns)
    proposed_fill = None if fill_proposal is None else fill_proposal.proposal
    fills, filled_by = _fills_of(inputs.run_file, proposed_fill)
    made = _rote_features_of(inputs, profile, sets, columns, chosen=chosen, added=added,
                             fills=fills)
    sets = _with_rote_features(sets, made.features)
    saved_features = [feature.saved() for feature in made.features]
    unpooled = _saved_feature_names(saved_features, "quantile bins")
    level = intervals.confidence_of(inputs.run_file)
    network = _named_network_of(inputs.study_folder, profile, added, chosen, level, settings)
    rows = _model_rows_from(columns, profile, sets, level, settings, fills, seed=SEED,
                            generated=_saved_feature_names(saved_features), unpooled=unpooled)
    result = StepResult(lineage_entries=entries)
    add_result(result, made.result)
    setup = {"target": target, "predictor_sets": sets, "added": added, "only": chosen,
             "best_from": best_from, "weights": _weight_column_of(rows), "settings": settings,
             "fills": fills, "features": saved_features}
    rows, fits = _with_interaction_fits(
        inputs, profile, columns, rows, setup, result, network)
    result.sizes.update(model_sizes_of(rows, fits.fits))
    result.sizes.update(network.sizes)
    if rows.graph_rows is not None:
        setup["causal_graph"] = network.version
    return _scored_models_of(inputs, profile, rows, fits, setup, result, pruning,
                             fill_proposal, filled_by, network)


def _scored_models_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                      fits: ModelFits, setup: dict[str, object], result: StepResult,
                      pruning: list[Proposal], fill_proposal: _FillProposal | None,
                      filled_by: str | None, network: _ExploreNetwork) -> StepResult:
    """Score the surviving fits and save the evidence and settings later steps replay."""
    target = rows.target
    scores = validation_scores_of(fits.fits, rows, SEED, keep_ranking_draws=True)
    leaderboards = _leaderboard_artifacts(leaderboard_slots_of(inputs.run_file), rows, scores)
    if setup.get("interaction_models"):
        leaderboards = [_check_plain_alongside(board, setup["interaction_models"])
                        for board in leaderboards]
    mapped = _mapped_model_names_of(scores, [artifact.data for artifact in leaderboards])
    setup["ranking_draws"] = _saved_ranking_draws(scores, mapped)
    result.artifacts.append(_model_setup_artifact(rows, setup))
    result.artifacts.append(_model_score_table_of(target, rows, scores, rows.predictor_sets))
    result.artifacts.extend(_score_details_of(rows, scores))
    result.artifacts.extend(leaderboards)
    add_result(result, _model_details_of(inputs.run_file, rows, fits, scores))
    add_result(result, _fills_result(rows, fill_proposal, filled_by))
    result.artifacts.extend(_model_evidence_of(
        inputs, profile, rows, fits, chosen=setup["only"], entries=result.lineage_entries,
        leaderboard=leaderboards[0], clusters=[proposal.columns for proposal in pruning]))
    result.artifacts.extend(_learning_evidence_of(inputs, profile, rows, fits, network))
    result.study_items.extend(ModelToWrite(target=target, fit=fit) for fit in fits.fits)
    return result


def _with_interaction_fits(inputs: StepInputs, profile: dict[str, object],
                           columns: dict[str, pd.Series], rows: ModelRows,
                           setup: dict[str, object], result: StepResult,
                           network: _ExploreNetwork
                           ) -> tuple[ModelRows, ModelFits]:
    """Fit the suite once on shared rows and keep only improved interaction models."""
    named = _saved_interactions_for(inputs.run_file, rows.target)
    plain_sets = setup["predictor_sets"]
    expanded, entries, warnings = rows, [], []
    if named:
        _read_interaction_sources(inputs.study_folder, profile, columns, named)
        expanded, entries, warnings = _expanded_interaction_rows(
            columns, profile, rows, setup, named)
    scored, fits = _fit_model_rows(expanded, setup["added"], setup["only"], None, network)
    if inputs.run_file["suite"].get("interactions", interactions.DEFAULT_INTERACTIONS):
        screen_fits = _interaction_screen_fits(rows, expanded, fits)
        add_result(result, _interaction_evidence_of(
            inputs, profile, columns, rows, screen_fits, plain_sets))
    if named:
        lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0],
                   *result.lineage_entries]
        matched, history = _accepted_interaction_evidence(rows.target, named, result.proposals)
        if history is not None:
            result.artifacts.append(history)
        result.lineage_entries.extend(
            _interaction_lineage(entries, lineage, inputs, matched, history))
    if expanded is not rows:
        kept = _better_interaction_fits(scored, fits.fits)
        setup["interaction_models"] = [fit.name for fit in kept]
    return scored, _keep_interaction_models(
        replace(fits, warnings=[*fits.warnings, *warnings]), setup)


def _expanded_interaction_rows(
    columns: dict[str, pd.Series], profile: dict[str, object], rows: ModelRows,
    setup: dict[str, object], named: list[dict[str, object]],
) -> tuple[ModelRows, list[LineageEntry], list[str]]:
    """Prepare common rows before fitting any plain or augmented comparison model."""
    replay = _replayed_interactions(columns, rows, named)
    added = replay.columns
    if not added:
        return rows, replay.lineage, replay.warnings
    plain = setup["predictor_sets"]
    sets = {**plain, WITH_INTERACTIONS: [*plain["full"], *added]}
    saved = setup["features"]
    try:
        expanded = _model_rows_from(
            columns | added, profile, sets, rows.level, setup["settings"], setup["fills"],
            seed=SEED, generated=_saved_feature_names(saved).union(added),
            unpooled=_saved_feature_names(saved, "quantile bins"))
    except Refused as failure:
        warning = f"The Predictor list with interactions could not be fitted. {failure}"
        return rows, replay.lineage, [*replay.warnings, warning]
    setup.update(predictor_sets=sets, interactions=replay.recipes,
                 interaction_names=list(added))
    return expanded, replay.lineage, replay.warnings


def _interaction_screen_fits(plain: ModelRows, expanded: ModelRows, fits: ModelFits
                             ) -> ModelFits:
    """Use plain trees for screening; refit just those trees if their inputs changed."""
    trees = [fit for fit in fits.fits if fit.predictor_set != WITH_INTERACTIONS
             and fit.row in ("shallow_tree", "gradient_boosting")]
    same = (plain is expanded or
            (np.array_equal(plain.part, expanded.part)
             and all(name in expanded.predictors
                     and plain.levels.get(name) == expanded.levels.get(name)
                     and np.array_equal(values, expanded.predictors[name], equal_nan=True)
                     for name, values in plain.predictors.items())))
    if same:
        return replace(fits, fits=trees)
    refitted = [fit_with_warnings(model_row(fit.row), plain, fit.predictor_set)[0]
                for fit in trees]
    return replace(fits, fits=[fit for fit in refitted if fit is not None])


def _interaction_lineage(entries: list[LineageEntry], lineage: list[LineageEntry],
                         inputs: StepInputs, matched: set[str],
                         history: ArtifactData | None) -> list[LineageEntry]:
    """Trace the combination's inputs back to Raw columns, and mark its accepted Decision."""
    found = []
    for entry in entries:
        names = {}
        for name in entry.raw_columns:
            names.update(dict.fromkeys(_raw_columns_of(lineage, name)))
        decision = decision_in(inputs.run_file.get("decisions", {}), entry.decision_id)
        artifact = entry.artifact_id
        if entry.decision_id not in matched:
            artifact = history.id if entry.decision_id and history is not None else None
        found.append(replace(entry, raw_columns=list(names), artifact_id=artifact,
                              accepted_in_bulk=decision is not None and decision.made_in_bulk))
    return found


def _accepted_interaction_evidence(
    target: str, named: list[dict[str, object]], proposals: list[Proposal],
) -> tuple[set[str], ArtifactData | None]:
    """Keep the original evidence when this screen did not reproduce an accepted Proposal."""
    current = {item.id: item.evidence for item in proposals
               if item.id.startswith("interaction:")}
    matched = set()
    old = []
    for item in named:
        decision = item.get("parameters", {}).get("decision_id")
        if decision is None:
            continue
        if current.get(decision) == item["notes"]:
            matched.add(decision)
            continue
        old.append({"name": item["name"], "operation": item["operation"],
                    "predictors": joined_as_list(item["columns"]), "decision": decision,
                    "accepted_validation_evidence": item["notes"]})
    if not old:
        return matched, None
    return matched, ArtifactData(
        id=artifact_id_of(ACCEPTED_INTERACTIONS, target), kind="table",
        title=f"Accepted interactions from an earlier screen for {target}",
        caption=("Each row preserves the candidate rank, Validation comparison and Decision "
                 "recorded when the interaction was accepted."),
        n=len(old), data=pd.DataFrame(old))


def _saved_interactions_for(run_file: dict[str, object],
                            target: str) -> list[dict[str, object]]:
    """Read named Training combinations and accepted ratios for this Target."""
    found = []
    for item in run_file["combinations"]:
        parameters = item.get("parameters", {})
        if parameters.get("target", target) != target:
            continue
        if combination_needs_training(item):
            found.append(item)
    return found


def _read_interaction_sources(study_folder: Path, profile: dict[str, object],
                              columns: dict[str, pd.Series], named: list[dict[str, object]]
                              ) -> None:
    """Open a saved combination's sources if they were not already opened for the models."""
    sources = set()
    for item in named:
        sources.update(item["columns"])
    missing = sorted(sources.difference(columns))
    if missing:
        columns.update(_opened_columns(study_folder, profile, missing))


@dataclass(frozen=True, kw_only=True)
class _ReplayedInteractions:
    """The materialized interaction columns and the recipes that produced them."""

    columns: dict[str, pd.Series]
    lineage: list[LineageEntry]
    warnings: list[str]
    recipes: list[dict[str, object]]


def _replayed_interactions(columns: dict[str, pd.Series], rows: ModelRows,
                           named: list[dict[str, object]]) -> _ReplayedInteractions:
    """Replay saved formulas on the same Training eligibility and prepared tree inputs."""
    training = eligible_part_rows(columns, TRAINING) & np.isfinite(rows.values)
    target = np.where(training, rows.values, np.nan)
    units = interactions.interaction_units_of(len(target), rows.units)
    fill_sources = {fill.indicator: fill.column for fill in rows.fills
                    if fill.indicator is not None}
    added = {}
    entries = []
    warnings = []
    recipes = []
    for item in named:
        parameters = item.get("parameters", {})
        name = item["name"]
        change = {"name": name, "operation": item["operation"], **parameters}
        origin = parameters.get("decision_id")
        proposal = Proposal(id=origin or f"combination:{name}", step="models",
                            columns=item["columns"], change=change, evidence=item["notes"])
        try:
            made = interactions.replay_interaction_of(
                columns | added, proposal, change, training_rows=training,
                target=target, units=units, model_rows=rows)
        except Refused as failure:
            warnings.append(f"The interaction {name!r} was skipped. {failure}")
            continue
        if not made:
            warnings.append(f"Interaction {name!r} no longer meets its Training conditions.")
            continue
        recipes.append(item)
        sources = [fill_sources.get(name, name) for name in item["columns"]]
        for output, values in made.items():
            added[output] = pd.Series(values, index=columns[rows.target].index, name=output)
            entries.append(LineageEntry(
                column=output, step="models", raw_columns=sources,
                reason=item["notes"] or f"{item['operation']} fitted on Training rows.",
                decision_id=origin,
                artifact_id=artifact_id_of(INTERACTION_TESTS, rows.target) if origin else None))
    return _ReplayedInteractions(columns=added, lineage=entries, warnings=warnings,
                                 recipes=recipes)


def _better_interaction_fits(rows: ModelRows, tried: list[FittedModel]) -> list[FittedModel]:
    """Keep each augmented fit that outranks its plain fit on Validation."""
    if rows.target_type not in NUMBER_TYPES and rows.target_type != "boolean":
        return []
    positions = np.flatnonzero(rows.part == PARTS.index(VALIDATION))
    if not len(positions):
        return []
    yes_no = rows.target_type == "boolean"
    leading, breaker = ranking_measures_of(yes_no)
    actual = rows.values[positions]
    weights = None if rows.weights is None else rows.weights[positions]
    units = positions if rows.units is None else rows.units[positions]
    counts = np.ones((1, len(np.unique(units))), dtype=np.int32)
    baseline = {fit.row: fit for fit in tried if fit.predictor_set == "full"
                and fit.row not in (BASELINE_ROW, *NOT_COMPARED_ROWS)}
    kept = []
    for fit in tried:
        if fit.predictor_set != WITH_INTERACTIONS or fit.row not in baseline:
            continue
        original = predictions_of(baseline[fit.row], rows, positions)
        augmented = predictions_of(fit, rows, positions)
        before = error_statistics_of(actual, original, units, yes_no=yes_no,
                                     weights=weights)(counts)
        after = error_statistics_of(actual, augmented, units, yes_no=yes_no,
                                    weights=weights)(counts)
        plain_key = ranking_values_of(before[leading][0], before[breaker][0], yes_no=yes_no)
        new_key = ranking_values_of(after[leading][0], after[breaker][0], yes_no=yes_no)
        if new_key < plain_key:
            kept.append(fit)
    return kept


def _keep_interaction_models(fits: ModelFits, setup: dict[str, object]) -> ModelFits:
    """Retain the model names that beat their plain fits on the original Validation run."""
    names = set(setup.get("interaction_models", []))
    kept = [fit for fit in fits.fits
            if fit.predictor_set != WITH_INTERACTIONS or fit.name in names]
    return replace(fits, fits=kept)


def _check_plain_alongside(leaderboard: ArtifactData, names: list[str]) -> ArtifactData:
    """Check every surviving augmented fit beside its plain full fit on Confirmation."""
    companions = [name.replace(f"({WITH_INTERACTIONS})", "(full)") for name in names]
    board = leaderboard.data
    board.loc[board["model"].isin([*names, *companions]), "checked_on_confirmation"] = True
    caption = (f"{leaderboard.caption} The Confirmation part also scores each kept model "
               "with interactions beside its corresponding plain fit.")
    return replace(leaderboard, caption=caption)


def _interaction_evidence_of(inputs: StepInputs, profile: dict[str, object],
                             columns: dict[str, pd.Series], rows: ModelRows,
                             fits: ModelFits, sets: dict[str, list[str]]) -> StepResult:
    """Screen eligible Training rows and audit the whole tested family on Validation."""
    suite = inputs.run_file["suite"]
    keep = suite.get("interactions", interactions.DEFAULT_INTERACTIONS)
    if not keep:
        return StepResult()
    training = eligible_part_rows(columns, TRAINING)
    validation = eligible_part_rows(columns, VALIDATION)
    names = sets["full"]
    main = _interaction_main_effects(columns, rows, profile["predictors"], training,
                                     profile["unit_key"])
    screen = interactions.screen_of(
        columns, rows.target, names, main_effect_intervals=main, fits=fits.fits,
        seed=rows.seed, keep=keep, model_rows=rows, training_eligible=training)
    screen_id = artifact_id_of(INTERACTION_SCREEN, rows.target)
    tests_id = artifact_id_of(INTERACTION_TESTS, rows.target)
    result = StepResult(artifacts=[ArtifactData(
        id=screen_id, kind="table", title=f"Interaction screen for {rows.target}",
        caption=("Every pair screened on Training and the tree rules eligible for testing. "
                 "The rank comes from the Training screen. An empty rank marks a "
                 "candidate that did not qualify. "
                 f"{sample_size_text(screen.sample)}. {' '.join(screen.warnings)}").strip(),
        n=screen.sample.size, data=screen.table)], samples=[screen.sample])
    tested = interactions.test_interactions_of(
        columns, rows.target, rows.target_type, screen.kept, seed=rows.seed, level=rows.level,
        artifact_id=tests_id, training_eligible=training, validation_eligible=validation,
        model_rows=rows, unit_key=profile["unit_key"])
    result.artifacts.append(ArtifactData(
        id=tests_id, kind="table", title=f"Tested interactions for {rows.target}",
        caption=("Each candidate compared with the same original Predictors on Validation. "
                 "The prediction-gain interval compares paired Unit resamples. "
                 "The separate slope contrast uses an unweighted fit and a Unit-clustered "
                 "interval on Validation rows from the two levels selected on Training. "
                 "The table records the Benjamini–Hochberg adjustment for prediction gains "
                 "over the tested family."),
        n=int(tested.table["n"].max()) if not tested.table.empty else 0, data=tested.table))
    result.ledger_entries.extend(tested.ledger_entries)
    result.claims.extend(_interaction_claims(tested, rows, profile["units"]))
    result.proposals.extend(replace(proposal, change={**proposal.change, "target": rows.target},
                                    artifact_ids=[tests_id, screen_id])
                            for proposal in tested.proposals)
    return result


def _interaction_main_effects(columns: dict[str, pd.Series], rows: ModelRows,
                              names: list[str], training: np.ndarray,
                              unit_key: str | None) -> dict[str, list[tuple[float, float]]]:
    """Read weak heredity in a grid of the offered Predictors on Training alone."""
    found = {name: [] for name in names}
    if not np.any(training) or rows.target_type not in (*NUMBER_TYPES, "boolean"):
        return found
    selected = {name: columns[name][training] for name in [rows.target, *names]}
    if unit_key is not None:
        selected[unit_key] = columns[unit_key][training]
    grid = grid_of(selected, {rows.target: names}, rows.seed, unit_key, level=rows.level)
    for entry in grid.ledger_entries:
        if entry.target != rows.target or entry.interval is None:
            continue
        for name in entry.columns:
            if name in found:
                found[name].append(entry.interval)
    return found


def _interaction_claims(tested: interactions.InteractionTests, rows: ModelRows,
                        units: str) -> list[Claim]:
    """Read each measured gain in business units and link its own ledger entry."""
    claims = []
    unit = f" {units}" if units and rows.target_type in NUMBER_TYPES else ""
    measure = "mean absolute miss" if rows.target_type in NUMBER_TYPES else "log loss"
    if rows.weights is not None:
        measure = f"weighted {measure}"
    operations = tested.table.loc[tested.table["operation"].ne(""), "operation"]
    for entry, operation in zip(tested.ledger_entries, operations, strict=True):
        if entry.p_value is None or entry.interval is None:
            continue
        predictors = joined_as_list(entry.columns)
        gain = entry.estimate
        change = "the same"
        if gain > 0:
            change = f"{number_text(gain)}{unit} lower"
        if gain < 0:
            text = (f"The Validation gain in {measure} for {rows.target} from the interaction "
                    f"between {predictors} was {number_text(gain)}{unit}.")
        else:
            text = (f"The model's {measure} for {rows.target} was {change} on Validation "
                    f"with the interaction between {predictors}.")
        slopes = tested.slope_comparisons.get(entry.note)
        recipe = interactions.interaction_operation_of(operation)
        if slopes is not None:
            predictor, group = entry.columns
            low, high = slopes.interval
            confidence = intervals.level_text(rows.level)
            text = (f"Validation slope contrast. Each extra unit of {predictor} was associated "
                    f"with {number_text(slopes.first_slope)}{unit} at {group} = {slopes.first} "
                    f"and {number_text(slopes.second_slope)}{unit} at {group} = "
                    f"{slopes.second}. The first slope minus the second was "
                    f"{number_text(slopes.difference)}{unit} per extra unit of {predictor} "
                    f"({confidence} Unit-clustered interval {number_text(low)} to "
                    f"{number_text(high)}{unit} per extra unit, on {number_text(slopes.n)} "
                    "Validation rows from those two levels, without stratum weights). "
                    f"{text} The paired prediction-gain interval below is for this change "
                    "in Validation miss.")
            if predictor in rows.generated:
                text += " One unit means one unit on the scale of this derived Predictor."
        elif operation == "slope by level":
            text += " A held-out interval for the slope difference was unavailable."
        text += f" Recipe used: {recipe}."
        claims.append(Claim(text=text, n=entry.n, target=rows.target, primary=False,
                            interval=entry.interval, estimate=gain, units=unit.strip(),
                            effect_in_units=gain, citations=[entry.artifact_id],
                            ledger_id=ledger_id_of(entry.artifact_id, entry.note),
                            guide_entries=["interaction-features"]))
    return claims


def _model_setup_artifact(rows: ModelRows, setup: dict[str, object]) -> ArtifactData:
    """The model and feature settings the later steps need to reproduce the fits."""
    target = rows.target
    return ArtifactData(
        id=artifact_id_of(MODELS_PROFILE, target), kind="test result",
        title=f"The models of {target}: their Predictors and the models added",
        caption=("The Predictor lists, the settings for their features and missing value "
                 "fills, the model choices and settings, and the weight column when used. "
                 "Later steps use these to reproduce the fits and check the ranking using "
                 "the saved scores from Validation resamples."),
        n=int((rows.part >= 0).sum()), data=setup)


def _model_score_table_of(target: str, rows: ModelRows, scores: ModelScores,
                          sets: dict[str, list[str]]) -> ArtifactData:
    """The Validation scores and the row, weighting and Predictor choices behind them."""
    return ArtifactData(
        id=artifact_id_of("table:model-scores", target), kind="table",
        title=f"Each model of {target}, scored on the Validation part",
        caption=" ".join(sentence for sentence in [
            f"Each model scored on the Validation part's complete rows, with "
            f"{intervals.level_text(rows.level)} intervals resampling whole Units "
            f"({number_text(intervals.resamples_of(rows.level))} resamples, seed {SEED}).",
            complete_rows_sentence(rows), _filled_n_sentence_of(rows, scores),
            "Rows the Split left out are left out.",
            _weights_sentence_of(rows), _pruned_sentence_of(sets)] if sentence),
        n=len(scores.positions), data=scores.table)


def _model_evidence_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                       fits: ModelFits, *, chosen: list[str] | None,
                       entries: list[LineageEntry], leaderboard: ArtifactData,
                       clusters: list[list[str]]) -> list[ArtifactData]:
    """Build the cards and best model's curves, reading one model's importance at a time."""
    lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0], *entries]
    graph_pool = _pooled_levels_id(rows.target, bayesian_network.MODEL)
    suite_pool = _pooled_levels_id(rows.target)
    artifacts = []
    board = leaderboard.data
    best = "" if board.empty else str(board.iloc[0]["model"])
    for fit in fits.fits:
        fitted_rows, excluded = rows, graph_pool
        if fit.row == bayesian_network.MODEL:
            fitted_rows, excluded = rows.graph_rows, suite_pool
        steps = {}
        for name in fit.predictors:
            steps[name] = [entry.reason for entry in lineage_of(lineage, name)
                           if entry.artifact_id != excluded]
        importance = understanding.permutation_importances_of(
            fit, fitted_rows, clusters=clusters)
        artifacts.append(model_card_of(
            fit, fitted_rows, chosen_by_only=chosen is not None and fit.row in chosen,
            lineage=steps, transforms=profile["transform_changes"], importances=importance))
        if fit.name == best:
            artifacts.extend(_model_curves_of(fit, fitted_rows, importance))
    return artifacts


def _model_curves_of(fit: FittedModel, rows: ModelRows,
                    importance: understanding.Importances) -> list[ArtifactData]:
    """Rank supported single Predictors by score drop, keeping their order on a tie."""
    if rows.target_type not in NUMBER_TYPES and rows.target_type != "boolean":
        return []
    ranked = importance.table.sort_values("importance", ascending=False, kind="stable")
    singles = ranked.loc[ranked["predictors"].str.len() == 1]
    eligible = [names[0] for names in singles["predictors"]]
    names = [name for name in eligible if name not in rows.levels]
    n = min(importance.sample.population, understanding.MODEL_CURVE_ROWS)
    curves = []
    for name in names[:understanding.MODEL_CURVE_PREDICTORS]:
        curve = understanding.model_curve_of(fit, rows, name)
        curves.append(ArtifactData(
            id=artifact_id_of(MODEL_CURVE_DATA, rows.target, fit.name, name),
            kind="test result",
            title=f"{fit.name}'s predictions by {name}",
            caption="Predictions on the same Validation sample at each Predictor value.",
            n=n, data={"target": rows.target, "curve": asdict(curve),
                       "population": importance.sample.population, "seed": rows.seed}))
    return curves


def _learning_evidence_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          fits: ModelFits, network: _ExploreNetwork) -> list[ArtifactData]:
    """Use one existing fit per default or requested model, or fit just the named curve."""
    added = inputs.run_file["suite"]["add"]
    requested = [name.removeprefix("learning_curve:") for name in added
                 if name.startswith("learning_curve:")]
    defaults = [EXPLANATORY_ROWS[rows.target_type], "gradient_boosting"]
    wanted = dict.fromkeys([*defaults, *requested])
    selected = {}
    for fit in fits.fits:
        if fit.row in wanted and (fit.row not in selected or fit.predictor_set == "full"):
            selected[fit.row] = fit
    artifacts = []
    for name in wanted:
        fit = selected.get(name)
        if fit is not None and name != bayesian_network.MODEL:
            artifacts.append(_learning_curve_artifact(fit, rows, profile["units"]))
        elif name in requested:
            artifacts.append(_named_learning_curve(inputs, profile, rows, network, name))
    return artifacts


def _named_learning_curve(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          network: _ExploreNetwork, name: str) -> ArtifactData:
    """Fit an extra curve on Training while leaving the compared models as chosen."""
    model = model_row(name)
    if model.out_reason is not None:
        return _unavailable_learning_curve(rows.target, name, model.out_reason)
    if rows.target_type not in model.target_types:
        reason = f"{model.title} does not fit Targets of type {rows.target_type}."
        return _unavailable_learning_curve(rows.target, name, reason)
    if name != bayesian_network.MODEL:
        return _learning_curve_artifact(name, rows, profile["units"])
    if network.fit is None and not network.warnings:
        network = _named_network_of(inputs.study_folder, profile, [name], None,
                                    rows.level, inputs.run_file["suite"]["settings"])
    if network.fit is None or network.rows is None:
        reason = " ".join(network.warnings) or "The graph's Target regression was unavailable."
        return _unavailable_learning_curve(rows.target, name, reason)
    fit = replace(network.fit, name=model_name_of(name, "full"))
    return _learning_curve_artifact(fit, network.rows, profile["units"])


def _unavailable_learning_curve(target: str, model: str, reason: str) -> ArtifactData:
    """Keep the reason a named curve could not be drawn with the requested Target."""
    title = f"Learning curve for {model}"
    return ArtifactData(id=artifact_id_of(LEARNING_CURVE_DATA, target, model),
                        kind="test result", title=title, caption=reason, n=0,
                        data={"target": target, "unavailable_reason": f"{title}. {reason}"})


def _learning_curve_artifact(fit: FittedModel | str, rows: ModelRows,
                             units: str) -> ArtifactData:
    """Save the scores and paired reading from refits, including unavailable intervals."""
    read = understanding.learning_curve_of(fit, rows, unit=units)
    curve = asdict(read.curve)
    curve["validation_intervals"] = [[json_number_of(low), json_number_of(high)]
                                     for low, high in read.curve.validation_intervals]
    curve["validation_scores"] = [
        json_number_of(score) for score in read.curve.validation_scores]
    interval = None
    if read.last_step_interval is not None:
        interval = [json_number_of(bound) for bound in read.last_step_interval]
    return ArtifactData(
        id=artifact_id_of(LEARNING_CURVE_DATA, rows.target, read.curve.model),
        kind="test result",
        title=f"{read.curve.model}'s Validation scores by Training size",
        caption="Validation scores and intervals from the Training sizes fitted.",
        n=read.validation_rows,
        data={"target": rows.target, "curve": curve, "measure": read.measure,
              "validation_rows": read.validation_rows,
              "training_population": read.training_population,
              "planned_training_rows": read.planned_training_rows, "training_seed": read.seed,
              "last_step_gain": json_number_of(read.last_step_gain),
              "last_step_interval": interval, "sentence": read.sentence,
              "warnings": read.warnings})


def _filled_n_sentence_of(rows: ModelRows, scores: ModelScores) -> str:
    """The scores' captions' sentence on their n, where any row they read holds a filled
    value: "The scores read n = 1,200 rows (80 with a filled value)."; empty where none
    does."""
    filled = int(rows.filled[scores.positions].sum())
    if filled == 0:
        return ""
    return f"The scores read {filled_n_text(len(scores.positions), filled)}."


def _model_columns_of(study_folder: Path, profile: dict[str, object],
                      sets: dict[str, list[str]]) -> dict[str, pd.Series]:
    """The columns the Target's models read from its Clean dataset: the Target, every
    Predictor of the lists `sets`, the part, the Split's left-out marks and weights where it
    has them, and the Unit key."""
    names = [profile["target"], *_every_predictor_in(sets), PART_COLUMN, LEFT_OUT_COLUMN,
             WEIGHT_COLUMN]
    if profile["unit_key"] is not None:
        names.append(profile["unit_key"])
    return _opened_columns(study_folder, profile, names)


@dataclass(frozen=True, kw_only=True)
class _RoteFeature:
    """A fitted catalog feature, with the original columns and the names models read."""

    kind: str
    sources: tuple[str, ...]
    names: tuple[str, ...]
    parameters: dict[str, object]

    def saved(self) -> dict[str, object]:
        """The stored recipe, sharing the parameter payload until it is written."""
        return {"kind": self.kind, "sources": self.sources, "names": self.names,
                "parameters": self.parameters}


def _with_source_fill(feature: _RoteFeature, value: float | None) -> _RoteFeature:
    """Keep the model's fitted source fill for application of the feature and its replay."""
    if value is None:
        return feature
    return replace(feature, parameters=feature.parameters | {"source_fill": value})


def _saved_feature_recipes(setup: dict[str, object]) -> list[_RoteFeature]:
    """Read feature recipes from a models profile, including profiles from older runs."""
    return [_RoteFeature(kind=item["kind"], sources=tuple(item["sources"]),
                         names=tuple(item["names"]), parameters=item["parameters"])
            for item in setup.get("features", [])]


@dataclass(frozen=True, kw_only=True)
class _RoteInputs:
    """Row-aligned source columns and masks shared by catalog feature fits."""

    columns: dict[str, pd.Series]
    profile: dict[str, object]
    training: np.ndarray
    eligible: np.ndarray
    units: np.ndarray | None
    bin_units: np.ndarray | pd.arrays.IntegerArray | None = None


@dataclass(frozen=True, kw_only=True)
class _RoteResult:
    features: list[_RoteFeature]
    result: StepResult


@dataclass(frozen=True, kw_only=True)
class _FeatureSources:
    predictors: list[str]
    dates: list[str]
    pairs: list[tuple[str, str]]
    groups: list[str]
    history: list[str]
    text: list[str]
    outcome_date: str | None

    def columns(self, *, include_outcome: bool = True) -> list[str]:
        """Every source the models step needs to open for the catalog."""
        names = [*self.predictors, *self.dates, *self.groups, *self.history, *self.text]
        if include_outcome and self.outcome_date is not None:
            names.append(self.outcome_date)
        return list(dict.fromkeys(names))


_FEATURE_CATALOG = {item.name: item for item in features.FEATURE_CATALOG}
_BIN_CANDIDATE_COUNTS = (2, 3, 4, 6, 8)


def _rote_features_of(inputs: StepInputs, profile: dict[str, object],
                      sets: dict[str, list[str]], columns: dict[str, pd.Series], *,
                      chosen: list[str] | None, added: list[str],
                      fills: dict[str, str]) -> _RoteResult:
    """Fit catalog features on Training and add only defaults, requests and accepted choices."""
    config = inputs.run_file["columns"].get("features", {})
    sources = _feature_sources(inputs, profile, _every_predictor_in(sets))
    context = _rote_inputs(inputs.study_folder, profile, columns, sources.columns())
    _check_feature_sources(context, sources.pairs, sources.history)
    result = _RoteResult(features=[], result=StepResult())
    sources = _traceable_feature_sources(context, result, sources)
    blocked = _blocked_feature_dates(context, result, sources.dates, sources.outcome_date)
    dates = [date for date in sources.dates if date not in blocked]
    pairs = [pair for pair in sources.pairs if not blocked.intersection(pair)]
    calendar = None
    if config.get("holidays") is not None:
        calendar = features.read_holidays(inputs.study_folder, config["holidays"])
    _add_default_features(context, result, columns, sources.predictors, dates, pairs,
                          sources.groups, calendar)
    if profile.get("split_date") not in blocked:
        _add_history_features(inputs.study_folder, context, result, columns, sources.history)
    _feature_proposals(inputs, context, result, columns, sources.predictors, sources.groups,
                       sources.text, chosen=chosen, added=added, fills=fills)
    _record_made_features(context, result)
    return result


def _traceable_feature_sources(context: _RoteInputs, result: _RoteResult,
                               sources: _FeatureSources) -> _FeatureSources:
    """Keep supplied legacy columns available while requiring Raw Lineage for new features."""
    origins = context.profile["raw_columns"]
    missing = {name for name in sources.columns(include_outcome=False)
               if origins.get(name) == []}
    if not missing:
        return sources
    for name in sorted(missing):
        _feature_warning(context, result, f"Catalog features that read {name} need Raw data "
                         "Lineage from its Derived set. The run keeps the supplied column "
                         "wherever it was offered.")

    def traced(names: list[str]) -> list[str]:
        return [name for name in names if name not in missing]

    return replace(sources, predictors=traced(sources.predictors), dates=traced(sources.dates),
                   pairs=[pair for pair in sources.pairs if not missing.intersection(pair)],
                   groups=traced(sources.groups), history=traced(sources.history),
                   text=traced(sources.text))


def _feature_sources(inputs: StepInputs, profile: dict[str, object], predictors: list[str]
                     ) -> _FeatureSources:
    """Select explicit catalog roles after applying the Target's Run-plan Decisions."""
    run = inputs.run_file
    config = run["columns"].get("features", {})
    blocked = _left_out_of(run, profile["target"])
    pairs = [tuple(pair) for pair in config.get("date_pairs", [])
             if not blocked.intersection(pair)]
    dates = _configured_feature_dates(run, profile)
    for pair in pairs:
        dates.extend(pair)
    groups = [name for name in run["columns"].get("grouping_columns", [])
              if name != profile["target"] and name not in blocked]
    requested = list(dict.fromkeys(config.get("lags", [])))
    unit = profile.get("split_unit")
    date = profile.get("split_date")
    history = [] if {unit, date}.intersection(blocked) else [
        name for name in requested if name not in blocked]
    source_types = profile.get("feature_types", profile["types"])
    text = [name for name, kind in source_types.items()
            if kind in ("identifier", "free text") and name != unit and name not in blocked]
    return _FeatureSources(predictors=[name for name in predictors if name not in blocked],
                           dates=[name for name in dates if name not in blocked], pairs=pairs,
                           groups=groups, history=history, text=text,
                           outcome_date=run.get("effects", {}).get("outcome_time_column"))


def _configured_feature_dates(run_file: dict[str, object], profile: dict[str, object]
                              ) -> list[str]:
    """Read calendar dates from explicit Split and Period roles."""
    types = profile.get("feature_types", profile["types"])
    names = [profile.get("split_date"), *run_file["columns"].get("period_columns", [])]
    return [name for name in names if types.get(name) in DATE_TYPES]


def _blocked_feature_dates(context: _RoteInputs, result: _RoteResult, names: list[str],
                            outcome_date: str | None) -> set[str]:
    """Apply the existing after-outcome check to newly made calendar Predictors."""
    if outcome_date is None or outcome_date not in context.columns:
        return set()
    types = context.profile.get("feature_types", context.profile["types"])
    findings = after_outcome_findings(
        context.columns, types, target=context.profile["target"],
        predictors=list(dict.fromkeys(names)), outcome_time_column=outcome_date,
        in_training=context.training)
    blocked = {item.column for item in findings}
    for item in findings:
        _feature_warning(context, result, item.sentence)
    if outcome_date in names:
        blocked.add(outcome_date)
        _feature_warning(context, result, f"Calendar features omit {outcome_date}, which "
                         "records the outcome time.")
    return blocked


def _rote_inputs(study_folder: Path, profile: dict[str, object],
                 columns: dict[str, pd.Series], sources: list[str]) -> _RoteInputs:
    """Open catalog sources before top-level pooling, with the Split's exact Unit identity."""
    folder = study_folder / profile["dataset"]
    if "known_split_unit" not in profile:
        prepare = read_run_file(folder / RUN_FILE)
        unit, known = prepared_split_unit(prepare)
        profile = profile | {"split_unit": unit, "known_split_unit": known,
                             "kept_copies": may_have_kept_copies(prepare)}
    unit = profile["split_unit"]
    named = sources if unit is None else [*sources, unit]
    unavailable = [name for name in named
                   if name not in columns or name in profile["top_levels"]]
    raw_profile = profile | {"top_levels": {}}
    raw = columns | _opened_columns(study_folder, raw_profile, unavailable)
    derived = profile["derived_sets"]
    if unavailable or derived:
        traced = list(dict.fromkeys([*unavailable, *sources])) if derived else unavailable
        origins = _feature_origins(study_folder, folder, derived, traced)
        profile = profile | {"raw_columns": profile["raw_columns"] | origins}
    eligible = raw[PART_COLUMN].notna().to_numpy()
    if LEFT_OUT_COLUMN in raw:
        eligible &= ~raw[LEFT_OUT_COLUMN].isin([True]).to_numpy()
    training = eligible & (raw[PART_COLUMN] == TRAINING).to_numpy()
    units, bin_units = _rote_unit_codes(folder, profile, raw, unit, len(training))
    return _RoteInputs(columns=raw, profile=profile, training=training, eligible=eligible,
                       units=units, bin_units=bin_units)


def _feature_origins(study: Path, clean: Path, derived_sets: list[str],
                     sources: list[str]) -> dict[str, list[str]]:
    """Find the Raw columns for new sources, leaving untraced Derived columns untraced."""
    lineage, _ = read_lineage(clean)
    untraced = set()
    for name in derived_sets:
        derived = study / name
        held = {entry["name"] for entry in read_column_index(derived)["columns"]}
        used = held.intersection(sources)
        if not used:
            continue
        entries, _ = read_lineage(derived, allow_empty=True)
        lineage.extend(entries)
        untraced.update(used.difference(entry.column for entry in entries))
    return {name: [] if name in untraced else _raw_columns_of(lineage, name)
            for name in sources}


def _rote_unit_codes(folder: Path, profile: dict[str, object], columns: dict[str, pd.Series],
                     unit: str | None, rows: int
                     ) -> tuple[np.ndarray | None, np.ndarray | pd.arrays.IntegerArray | None]:
    """Keep the canonical Units and mask missing original keys for bin feasibility."""
    try:
        units = read_split_units(folder, rows)
    except Refused:
        units = None
    if not profile.get("known_split_unit", True):
        return units, None
    key = columns.get(unit)
    copies = profile.get("kept_copies", False)
    if (key is None and unit is not None) or (units is None and copies):
        cache = _legacy_typed_cache(folder, rows)
        if cache is not None:
            original = open_clean_dataset(cache) if copies and units is None else {}
            if units is None and original and (unit is None or unit in original):
                units = unit_codes_for(original, unit, rows, data_quality.duplicate_groups(
                    original))
            if key is None and unit is not None:
                key = (original or open_clean_dataset(cache, [unit])).get(unit)
    if units is None and not copies and (unit is None or key is not None):
        keys = {} if unit is None else {unit: key}
        units = unit_codes_for(keys, unit, rows)
    return units, _bin_units_for_key(units, unit, key)


def _bin_units_for_key(units: np.ndarray | None, unit: str | None, key: pd.Series | None
                       ) -> np.ndarray | pd.arrays.IntegerArray | None:
    """Count only present original keys when checking distinct Units in a bin."""
    if units is None or unit is None:
        return units
    if key is None:
        return None
    missing = key.isna().to_numpy()
    if not missing.any():
        return units
    supported = pd.array(units, dtype="Int64", copy=True)
    supported[missing] = pd.NA
    return supported


def _legacy_typed_cache(folder: Path, rows: int) -> Path | None:
    """Find the Prepare run's full, row-aligned typed cache."""
    original_run = (folder / RUN_FILE).read_bytes()
    caches = set()
    for run in folder.parent.glob(f"{RUN_PREFIX}-prepare-*"):
        source = run / RUN_FILE
        if not source.is_file() or source.read_bytes() != original_run:
            continue
        name = _quality_cache_name(run)
        if name is not None:
            caches.add(name)
    if len(caches) != 1:
        return None
    name, = caches
    cache_folder = folder.parent / name
    if Path(name).name != name or not (cache_folder / "columns.json").is_file():
        return None
    if read_column_index(cache_folder)["rows"] != rows:
        return None
    return cache_folder


def _quality_cache_name(run: Path) -> str | None:
    """Read the cache named by the Prepare run's data-quality evidence."""
    for artifact in packet_files_of(DATA_QUALITY_ID, run / PACKET_FOLDER):
        if artifact.suffix != ".json":
            continue
        try:
            data = json.loads(artifact.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if isinstance(data, dict):
            name = data.get("typed_columns")
            if isinstance(name, str) and name.startswith(f"{TYPED_COLUMNS}-"):
                return name
    return None


def _check_feature_sources(context: _RoteInputs, pairs: list[tuple[str, str]],
                           lags: list[str]) -> None:
    """Check explicitly named source columns against their roles."""
    types = context.profile.get("feature_types", context.profile["types"])
    for start, end in pairs:
        for name in (start, end):
            if types.get(name) not in DATE_TYPES:
                refuse(f"Choose a date or timestamp for {name!r} in "
                       "columns.features.date_pairs.")
    for name in lags:
        if types.get(name) not in MEASURE_TYPES or name == context.profile["target"]:
            refuse(f"Choose a number Predictor for {name!r} in columns.features.lags.")


def _add_default_features(context: _RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], predictors: list[str],
                          dates: list[str], pairs: list[tuple[str, str]], groups: list[str],
                          calendar: tuple[str, ...] | None) -> None:
    """Add the catalog defaults and the named date features."""
    types = context.profile.get("feature_types", context.profile["types"])
    numeric = [name for name in predictors if types.get(name) in MEASURE_TYPES]
    names = list(dict.fromkeys([*dates, *numeric]))
    sources = {name: context.columns[name].to_numpy() for name in names}
    for feature in features.fit_features(sources, types, context.training,
                                         missing_share=WAS_MISSING_SHARE,
                                         date_pairs=pairs, holidays=calendar):
        _add_rote_feature(context, result, columns, _fitted_rote_feature(feature))
    for name in predictors:
        source = context.columns[name]
        if types.get(name) not in CATEGORY_TYPES:
            continue
        level_counts = _level_payload(_level_counts(source, context.training))
        _add_rote_feature(context, result, columns, _RoteFeature(
            kind="frequency encoding", sources=(name,), names=(f"{name}_frequency",),
            parameters={"training_counts": level_counts}))
        if types[name] == "ordinal":
            _add_rote_feature(context, result, columns, _RoteFeature(
                kind="ordered codes", sources=(name,), names=(f"{name}_ordered_code",),
                parameters={"order": source.cat.categories.tolist()}))
    for group in groups:
        if group not in context.columns:
            continue
        counts = _level_payload(_level_counts(
            context.columns[group], context.training, missing=False))
        _add_rote_feature(context, result, columns, _RoteFeature(
            kind="group count", sources=(group,), names=(f"{group}_count",),
            parameters={"training_counts": counts}))


def _level_counts(series: pd.Series, training: np.ndarray, *,
                  missing: bool = True) -> pd.Series:
    """The observed Training counts, in stable order and with their original level types."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy()[training]
        seen, counts = np.unique(codes, return_counts=True)
        labels = series.cat.categories.take(seen[seen >= 0])
        observed = pd.Series(counts[seen >= 0], index=labels).sort_index()
        if missing and seen.size and seen[0] == -1:
            observed.loc[None] = counts[0]
        return observed
    observed = series.iloc[np.flatnonzero(training)].value_counts(dropna=not missing)
    return observed[observed > 0].sort_index()


def _level_payload(series: pd.Series) -> dict[str, object]:
    """Separate the missing level from the parallel level and value vectors."""
    missing = series.index.isna()
    nonmissing = series[~missing]
    missing_value = None
    if missing.any():
        missing_value = json_number_of(series[missing].iloc[0])
    values = nonmissing
    if values.isna().any():
        values = values.astype(object).where(values.notna(), None)
    return {"levels": nonmissing.index.tolist(), "values": values.tolist(),
            "missing": missing_value, "has_missing": bool(missing.any())}


def _fitted_rote_feature(feature: features.FittedFeature) -> _RoteFeature:
    """Give a fitted date or number feature its model column names."""
    name = feature.columns[0]
    if feature.name == "days between dates":
        name = f"{name}_to_{feature.columns[1]}_days"
    elif feature.name == "missing indicator":
        name = f"{name}_was_missing"
    else:
        name = f"{name}_{feature.name.replace(' ', '_')}"
    names = (name,)
    if feature.name == "splines":
        names = tuple(f"{name}_{index}" for index in range(1, 6))
    parameters = json.loads(json.dumps(feature.parameters))
    return _RoteFeature(kind=feature.name, sources=feature.columns, names=names,
                        parameters=parameters)


def _add_rote_feature(context: _RoteInputs, result: _RoteResult,
                      columns: dict[str, pd.Series], feature: _RoteFeature, *,
                      proposal: Proposal | None = None,
                      decision: dict[str, object] | None = None) -> None:
    """Add a model feature and its Lineage, preserving any existing column of that name."""
    if any(name in columns or name in context.profile.get("feature_types", {})
           for name in feature.names):
        return
    values = _replay_rote_feature(context, feature)
    if not all(series.iloc[context.training].notna().any() for series in values.values()):
        _feature_warning(context, result, f"{feature.kind.capitalize()} for "
                         f"{feature.sources[0]} had no observed Training values in one of "
                         "its model columns.")
        return
    if feature.kind == "group aggregates":
        mean = values[feature.names[0]]
        group = context.columns[feature.sources[1]]
        observed = context.training & group.notna().to_numpy() & mean.notna().to_numpy()
        fitted_means = pd.DataFrame({"group": group[observed], "mean": mean[observed]})
        means = fitted_means.drop_duplicates("group").set_index("group")["mean"]
        params = feature.parameters | {"training_means": _level_payload(means.sort_index())}
        feature = replace(feature, parameters=params)
    columns.update(values)
    result.features.append(feature)
    entry = _FEATURE_CATALOG[feature.kind]
    reason = f"{feature.kind.capitalize()}. {entry.leakage_rule}"
    fitted = _fitted_values_text(feature.parameters)
    if fitted:
        reason += f" Saved fitted values {fitted}."
    for name in feature.names:
        result.result.lineage_entries.append(LineageEntry(
            column=name, step="models", reason=reason,
            raw_columns=_feature_raw_columns(context.profile, feature.sources),
            artifact_id=artifact_id_of(MODELS_PROFILE, context.profile["target"]),
            decision_id=None if proposal is None else proposal.id,
            accepted_in_bulk=bool(decision and decision["made_in_bulk"])))


def _feature_raw_columns(profile: dict[str, object], sources: tuple[str, ...]) -> list[str]:
    """The distinct Raw columns used by a catalog feature."""
    raw = []
    for source in sources:
        raw.extend(profile["raw_columns"].get(source, [source]))
    return list(dict.fromkeys(raw))


def _fitted_values_text(parameters: dict[str, object]) -> str:
    """Summarize high-cardinality fits, citing their exact saved vectors."""
    small = {}
    for name, value in parameters.items():
        if name == "mapping":
            small[name] = f"{number_text(len(value))} Target signals in the saved settings"
        elif isinstance(value, dict) and "levels" in value:
            size = len(value["levels"]) + int(value.get("has_missing", False))
            small[name] = f"{number_text(size)} levels in the saved settings"
        elif isinstance(value, (list, tuple)) and len(value) > 5:
            small[name] = f"{number_text(len(value))} values in the saved settings"
        else:
            small[name] = value
    return json.dumps(small, ensure_ascii=False) if small else ""


def _replay_rote_feature(context: _RoteInputs, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Make one saved feature on these rows."""
    if feature.kind == "group aggregates":
        return _replay_group_aggregates(context, feature)
    if feature.kind == "lags and rolling windows":
        return _replay_history(context, feature)
    if feature.kind == "target encoding":
        return _replay_target_encoding(context, feature)
    return _pointwise_feature_columns(context.columns, feature)


def _pointwise_feature_columns(columns: dict[str, pd.Series], feature: _RoteFeature
                               ) -> dict[str, pd.Series]:
    """Use saved Training parameters to make a feature on independent new rows."""
    source = columns[feature.sources[0]]
    kind = feature.kind
    if kind in ("frequency encoding", "group count"):
        counts = feature.parameters["training_counts"]
        values = _replay_level_counts(source, counts, missing=kind == "frequency encoding")
    elif kind == "ordered codes":
        values = encodings.ordered_codes_of(source)
    elif kind == "threshold indicators":
        values = encodings.threshold_indicator_of(source, feature.parameters["threshold"])
    elif kind == "length":
        values = encodings.identifier_length_of(source)
    elif kind == "prefix":
        prefix = encodings.identifier_prefix_of(source, feature.parameters["length"])
        values = pd.Categorical(prefix)
    elif kind == "target encoding":
        return _target_mapping_columns(source, feature)
    else:
        return _replay_catalog_feature(columns, feature)
    return _single_feature_series(feature.names[0], values)


def _replay_catalog_feature(columns: dict[str, pd.Series], feature: _RoteFeature
                            ) -> dict[str, pd.Series]:
    """Replay one fitted date or numeric feature as its model columns."""
    fitted = features.FittedFeature(name=feature.kind, columns=feature.sources,
                                    parameters=feature.parameters)
    arrays = {name: columns[name].to_numpy() for name in feature.sources}
    if "source_fill" in feature.parameters:
        source = feature.sources[0]
        values = arrays[source]
        missing = np.isnan(values)
        if missing.any():
            arrays[source] = np.where(missing, feature.parameters["source_fill"], values)
    values = features.apply_feature(fitted, arrays)
    if feature.kind == "quantile bins":
        levels = [str(index) for index in range(len(feature.parameters["edges"]) - 1)]
        codes = np.where(np.isfinite(values), values, -1).astype(np.int64)
        values = pd.Categorical.from_codes(codes, levels, ordered=True)
    if feature.kind == "splines":
        return {name: pd.Series(values[:, index].copy(), name=name)
                for index, name in enumerate(feature.names)}
    return _single_feature_series(feature.names[0], values)


def _single_feature_series(name: str, values: pd.Series | pd.Categorical | np.ndarray
                           ) -> dict[str, pd.Series]:
    """A model-ready column, with numeric features represented as float arrays."""
    if not isinstance(values, pd.Categorical):
        values = np.asarray(values, dtype=float)
    return {name: pd.Series(values, name=name, copy=False)}


def _replay_level_counts(
        values: pd.Series, counts: dict[str, object] | list[dict[str, object]], *,
        missing: bool) -> np.ndarray:
    """Map saved Training counts to rows, with zero for a level Training never saw."""
    fitted, missing_count = _decode_level_payload(counts, "rows")
    if not missing:
        missing_count = np.nan
    return _level_values_from(values, fitted, fallback=0, missing=missing_count)


def _decode_level_payload(payload: dict[str, object] | list[dict[str, object]], value_key: str
                          ) -> tuple[pd.Series, float | None]:
    """Read parallel vectors or the older list of level records."""
    if isinstance(payload, list):
        table = pd.DataFrame(payload, columns=["level", value_key])
        missing = table["level"].isna()
        missing_value = None if not missing.any() else table.loc[missing, value_key].iloc[0]
        return table.loc[~missing].set_index("level")[value_key], missing_value
    levels = pd.Index(payload["levels"])
    missing_value = payload["missing"]
    if missing_value is None and payload.get("has_missing"):
        missing_value = np.nan
    return pd.Series(payload["values"], index=levels, dtype=float), missing_value


def _level_values_from(values: pd.Series, fitted: pd.Series, *,
                       fallback: float | None, missing: float | None) -> np.ndarray:
    """Read a saved numeric value per level, including values for missing and unseen levels."""
    if isinstance(values.dtype, pd.CategoricalDtype):
        codes, levels = values.cat.codes.to_numpy(), values.cat.categories
    else:
        codes, levels = pd.factorize(values)
    mapped = fitted.reindex(levels, fill_value=fallback)
    if missing is None:
        missing = fallback if fallback is not None else np.nan
    mapped = mapped.to_numpy(dtype=float)
    return np.append(mapped, missing)[codes]


def _record_made_features(context: _RoteInputs, made: _RoteResult) -> None:
    """Keep each model feature's settings and leakage rule in the Data packet."""
    if not made.features:
        return
    target = context.profile["target"]
    made.result.artifacts.append(ArtifactData(
        id=artifact_id_of(FEATURE_TABLE, target), kind="table",
        title=f"Features made for the models of {target}",
        caption="Catalog features and a summary of their settings. The models profile "
                "gives the exact fitted values. The count is the eligible Training rows.",
        n=int(context.training.sum()), data=pd.DataFrame([
            {"predictors": ", ".join(item.names), "feature": item.kind,
             "sources": ", ".join(item.sources),
             "settings": _fitted_values_text(item.parameters),
             "leakage rule": _FEATURE_CATALOG[item.kind].leakage_rule}
            for item in made.features])))


def _with_rote_features(sets: dict[str, list[str]], features_made: list[_RoteFeature]
                        ) -> dict[str, list[str]]:
    """Include common features and keep features of pruned Predictors out of pruned fits."""
    original = set(_every_predictor_in(sets))
    used = {}
    for name, predictors in sets.items():
        listed = list(predictors)
        pruned = original - set(predictors)
        for feature in features_made:
            if feature.kind != "group count" and pruned.intersection(feature.sources):
                continue
            listed.extend(feature.names)
        used[name] = listed
    return used


def _replay_model_columns(study_folder: Path, profile: dict[str, object],
                          setup: dict[str, object], *, level: float
                          ) -> dict[str, pd.Series]:
    """Read the original columns and replay the feature settings saved by the models step."""
    columns = _model_columns_of(study_folder, profile, setup["predictor_sets"])
    made = _saved_feature_recipes(setup)
    if made:
        sources = []
        for feature in made:
            sources.extend(feature.sources)
        context = _rote_inputs(study_folder, profile, columns, sources)
        for feature in made:
            columns.update(_replay_rote_feature(context, feature))
    named = setup.get("interactions", [])
    if named:
        _read_interaction_sources(study_folder, profile, columns, named)
        sets = {name: listed for name, listed in setup["predictor_sets"].items()
                if name != WITH_INTERACTIONS}
        saved = setup.get("features", [])
        unpooled = _saved_feature_names(saved, "quantile bins")
        plain = _model_rows_from(
            columns, profile, sets, level, setup["settings"], setup["fills"], seed=SEED,
            generated=_saved_feature_names(saved), unpooled=unpooled)
        replay = _replayed_interactions(columns, plain, named)
        missing = set(setup["interaction_names"]).difference(replay.columns)
        if missing:
            refuse("The fitted interactions could not be rebuilt. " + " ".join(replay.warnings))
        columns.update(replay.columns)
    return columns


def _add_history_features(study_folder: Path, context: _RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], requested: list[str]) -> None:
    """Add only requested history, with the same forward cuts when it is replayed."""
    if not requested:
        return
    unit = context.profile.get("split_unit")
    date = context.profile.get("split_date")
    if unit not in context.columns or date not in context.columns:
        _feature_warning(context, result, "History needs a Unit key and a date named in "
                         "the Clean dataset's Split.")
        return
    folder = study_folder / context.profile["dataset"]
    saved = json.loads((folder / "profile.json").read_text(encoding="utf-8"))
    cuts = _history_cuts(context, saved, date)
    if cuts is None:
        _feature_warning(context, result, "History needs the calendar cuts from the original "
                         "Split. Export the Clean dataset again from Prepare to save the cuts.")
        return
    days = group_features.ROLLING_WINDOW_DAYS
    for value in requested:
        names = [f"{value}_lag"]
        for day in days:
            names.extend((f"{value}_rolling_{day}d", f"{value}_rolling_{day}d_count"))
        feature = _RoteFeature(
            kind="lags and rolling windows", sources=(value, unit, date), names=tuple(names),
            parameters={"days": days, "cuts": cuts})
        _add_rote_feature(context, result, columns, feature)


def _history_cuts(context: _RoteInputs, saved: dict[str, object],
                  date: str) -> list[str] | None:
    """Use recorded forward cuts, or the separate date ranges of an older forward Split."""
    cut_dates = saved.get("split_cut_dates")
    if cut_dates is not None:
        return [cut_dates[key] for key in ("validation_from", "confirmation_from")
                if key in cut_dates]
    if context.profile.get("split_method") not in ("auto", "forward_cycles"):
        return []
    column = context.columns[date]
    part = context.columns[PART_COLUMN]
    cuts = []
    latest = None
    for name in PARTS:
        observed = column[(part == name) & column.notna()]
        if observed.empty:
            continue
        first = observed.min()
        if latest is not None:
            if first <= latest:
                return None
            cuts.append(first.isoformat())
        latest = observed.max()
    return cuts


def _replay_history(context: _RoteInputs, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Replay a saved history calculation on the row-aligned Clean dataset."""
    value, unit, date = feature.sources
    frame = pd.DataFrame({name: context.columns[name] for name in feature.sources}, copy=False)
    cuts = [pd.Timestamp(day) for day in feature.parameters["cuts"]]
    observed = group_features.lagged_features(frame, unit=unit, date=date, values=[value],
                                              eligible_rows=context.eligible, cuts=cuts)
    return {name: observed[name] for name in feature.names}


def _replay_group_aggregates(context: _RoteInputs, feature: _RoteFeature
                             ) -> dict[str, pd.Series]:
    """Replay numeric summaries against this Clean dataset's observed Training values."""
    value, group = feature.sources
    frame = pd.DataFrame({name: context.columns[name] for name in feature.sources}, copy=False)
    fills = {}
    if "source_fill" in feature.parameters:
        fills[value] = feature.parameters["source_fill"]
    observed = group_features.group_aggregates(
        frame, group=group, values=[value], training_rows=context.training,
        include_proposed=True, application_fills=fills)
    return {name: observed[name] for name in feature.names}


def _feature_warning(context: _RoteInputs, result: _RoteResult, sentence: str) -> None:
    """Keep a catalog warning available in the models section of the Report."""
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of("test:feature-warning", context.profile["target"],
                          str(len(result.result.artifacts))), kind="test result",
        title="A catalog feature was left out", caption=sentence,
        n=int(context.training.sum()), data={"warning": sentence}))


def _feature_proposals(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                       columns: dict[str, pd.Series], predictors: list[str], groups: list[str],
                       text_sources: list[str], *, chosen: list[str] | None,
                       added: list[str], fills: dict[str, str]) -> None:
    """Make the feature checks' Proposals, with a Training or Validation Artifact each."""
    types = context.profile.get("feature_types", context.profile["types"])
    model = _explanatory_model_of(context.profile["target_type"], chosen, added)
    level = intervals.confidence_of(inputs.run_file)
    source_fills = _numeric_feature_fills(columns, context.profile, predictors, fills)
    comparison = _feature_comparison_of(inputs, context, result, columns, predictors, model,
                                        level, fills)
    for name in predictors:
        kind = types.get(name)
        if kind in MEASURE_TYPES:
            for feature, evidence, table, n in _number_feature_options(
                    context, name, comparison, source_fills.get(name)):
                _propose_feature(inputs, context, result, columns, feature, evidence, table, n)
            for group in groups:
                if group in context.columns:
                    _propose_group_features(inputs, context, result, columns, name, group,
                                            source_fills.get(name))
        if kind in CATEGORY_TYPES:
            _propose_category_features(inputs, context, result, columns, name, kind)
    for name in text_sources:
        _propose_text_features(inputs, context, result, columns, name)


def _numeric_feature_fills(columns: dict[str, pd.Series], profile: dict[str, object],
                          predictors: list[str], fills: dict[str, str]) -> dict[str, float]:
    """Fit each numeric source fill on the same Training rows the model uses for fills."""
    types = profile.get("feature_types", profile["types"])
    names = [name for name in predictors if name in fills and types.get(name) in MEASURE_TYPES]
    if not names:
        return {}
    training = fill_training_rows_of(columns, profile["target"], unit_key=profile["unit_key"],
                                     left_out=_left_out_column_of(columns))
    return {name: float(fitted_fill(columns[name], fills[name], training).value)
            for name in names}


def _explanatory_model_of(target_type: str, chosen: list[str] | None,
                          added: list[str]) -> str | None:
    """The Target's explanatory model when a linear model enters its plain fit."""
    names = [row.name for row in rows_for(target_type, added)] if chosen is None else [
        *chosen, *added]
    if not any(model_row(name).family in ("linear", "generalized linear") for name in names):
        return None
    return EXPLANATORY_ROWS[target_type]


def _number_feature_options(context: _RoteInputs, name: str,
                            comparison: _FeatureComparison | None, fill_value: float | None
                            ) -> Iterator[tuple[_RoteFeature, str, pd.DataFrame, int]]:
    """Screen a numerical Predictor once and compare its viable shapes on Validation."""
    source = context.columns[name].to_numpy()
    seen = context.training & np.isfinite(source)
    options = list(features.proposed_number_features(source, context.training,
                                                    linear_model=comparison is not None))
    if "clipping" in options:
        feature = _fitted_number_rote(context, name, "clipping", fill_value=fill_value)
        bounds = feature.parameters["bounds"]
        yield (feature, "More than 1% of the observed Training values are beyond the outlier "
               "fences. Add a copy clipped at the 1st and 99th Training percentiles.",
               pd.DataFrame({"lower": [bounds[0]], "upper": [bounds[1]]}), int(seen.sum()))
    if comparison is not None and "quantile bins" in options:
        yield from _validation_feature_options(context, name, comparison, fill_value)


def _fitted_number_rote(context: _RoteInputs, name: str, kind: str, *,
                        bin_count: int | None = None,
                        fill_value: float | None = None) -> _RoteFeature | None:
    """Fit a Training-only numeric candidate using the catalog's feasibility checks."""
    source = context.columns[name].to_numpy()
    types = context.profile.get("feature_types", context.profile["types"])
    if bin_count is not None and context.bin_units is None:
        return None
    fitted = features.fit_features(
        {name: source}, types, context.training, missing_share=WAS_MISSING_SHARE,
        selected={name: [kind]}, quantile_bins=bin_count, units=context.bin_units,
        minimum_bin_units=context.profile.get("minimum_bin_units", 1))
    for item in fitted:
        if item.name == kind:
            return _with_source_fill(_fitted_rote_feature(item), fill_value)
    return None


@dataclass(frozen=True, kw_only=True)
class _FeatureScore:
    """A candidate's Validation evidence alongside the unbinned fit."""

    feature: _RoteFeature
    count: int
    plain: tuple[float, ...]
    changed: tuple[float, ...]
    interval: tuple[float, float]
    improvement: tuple[float, float]


@dataclass(frozen=True, kw_only=True)
class _FeatureComparison:
    """The same base model design for each optional numeric addition."""

    plain: FeatureValidation
    columns: dict[str, pd.Series]
    predictors: list[str]
    fills: dict[str, str]
    settings: dict[str, object]
    generated: frozenset[str]
    level: float


def _feature_comparison_of(
        inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
        columns: dict[str, pd.Series], predictors: list[str], model: str | None,
        level: float, fills: dict[str, str]) -> _FeatureComparison | None:
    """Fit the unbinned explanatory model with the offered, default and named terms."""
    types = context.profile.get("feature_types", context.profile["types"])
    if model is None or context.units is None or not any(
            types.get(name) in MEASURE_TYPES for name in predictors):
        return None
    sets = _with_rote_features({"full": predictors}, result.features)
    names = set()
    for item in result.features:
        names.update(item.names)
    generated = frozenset(names)
    settings = inputs.run_file["suite"]["settings"]
    # The choice scores only Validation. Its design marks Confirmation as unavailable.
    held = columns[PART_COLUMN].eq(CONFIRMATION)
    if LEFT_OUT_COLUMN in columns:
        held |= columns[LEFT_OUT_COLUMN].isin([True])
    base = columns | {LEFT_OUT_COLUMN: held}
    try:
        rows = _model_rows_from(base, context.profile, sets, level, settings, fills,
                                seed=SEED, generated=generated)
        plain = feature_validation_of(rows, model, context.units)
    except (Refused, ValueError):
        return None
    if plain is None:
        return None
    return _FeatureComparison(plain=plain, columns=base, predictors=sets["full"], fills=fills,
                              settings=settings, generated=generated, level=level)


def _validation_feature_options(context: _RoteInputs, name: str, comparison: _FeatureComparison,
                                fill_value: float | None
                                ) -> Iterator[tuple[_RoteFeature, str, pd.DataFrame, int]]:
    """Find a supported bin count and a spline that improve on the unbinned design."""
    target = context.profile["target"]
    model = comparison.plain.model.name
    validation_n = len(comparison.plain.positions)
    scored = []
    for count in _BIN_CANDIDATE_COUNTS:
        candidate = _fitted_number_rote(context, name, "quantile bins", bin_count=count,
                                        fill_value=fill_value)
        score = _score_numeric_feature(context, comparison, candidate, count)
        if score is not None:
            scored.append(score)
    best = _fewest_bins(scored)
    if best is not None:
        table = _feature_scores_table(model, target, scored)
        floor = context.profile.get("minimum_bin_units", 1)
        support = count_of(floor, "Training Unit")
        score_rule = _feature_score_rule(context.profile["target_type"])
        yield (best.feature, f"Adding {best.count} bins beside the original Predictor "
               "improved on the unbinned fit when both were scored on the same Validation "
               "rows. "
               f"{score_rule} The fewest bins win among improvements whose score interval "
               "overlaps the best score's interval. The intervals resample whole Validation "
               f"Units. Each bin has at least {support}.",
               table, validation_n)
    splines = _fitted_number_rote(context, name, "splines", fill_value=fill_value)
    score = _score_numeric_feature(context, comparison, splines, 0)
    if score is None:
        return
    gain = score.plain[0] - score.changed[0]
    options = features.proposed_number_features(
        context.columns[name].to_numpy(), context.training, linearity_gain=gain,
        linearity_interval=score.improvement)
    if "splines" in options:
        yield (score.feature, "Adding a four-knot spline beside the straight term improved "
               "the score on the same Validation rows. "
               f"{_feature_score_rule(context.profile['target_type'])} "
               "Its paired improvement interval from resampling whole Units is above zero.",
               _feature_scores_table(model, target, [score]), validation_n)


def _feature_score_rule(target_type: str) -> str:
    """Explain how to read the smaller-is-better scores in the comparison table."""
    if target_type in NUMBER_TYPES:
        return ("The table compares median absolute error, then 90th-percentile absolute "
                "error. Lower is better. Differences at rounding precision count as ties.")
    if target_type == "boolean":
        return ("The table compares negative AUC, then absolute calibration error. "
                "Lower is better for both table values.")
    return "The table compares log loss. Lower is better."


def _score_numeric_feature(context: _RoteInputs, design: _FeatureComparison,
                           candidate: _RoteFeature | None, count: int
                           ) -> _FeatureScore | None:
    """Compare one feature and release its design before the next candidate is made."""
    if candidate is None:
        return None
    values = _replay_rote_feature(context, candidate)
    try:
        unpooled = frozenset(values) if candidate.kind == "quantile bins" else frozenset()
        sets = {"full": [*design.predictors, *values]}
        rows = _model_rows_from(design.columns | values, context.profile, sets,
                                design.level, design.settings, design.fills, seed=SEED,
                                generated=design.generated.union(values), unpooled=unpooled)
        comparison = compare_feature_on_validation(design.plain, rows)
    except (Refused, ValueError):
        return None
    if comparison is None:
        return None
    plain, changed, interval, improvement = comparison
    return _FeatureScore(feature=candidate, count=count, plain=tuple(plain),
                         changed=tuple(changed), interval=interval, improvement=improvement)


def _fewest_bins(scores: list[_FeatureScore]) -> _FeatureScore | None:
    """Keep the fewest improved bins whose leading score interval overlaps the best."""
    improved = [item for item in scores if item.changed < item.plain]
    if not improved:
        return None
    best = min(improved, key=lambda item: item.changed)
    low, high = best.interval
    tied = [item for item in improved if item.interval[0] <= high and item.interval[1] >= low]
    return min([best, *tied], key=lambda item: item.count)


def _feature_scores_table(model: str, target: str, scores: list[_FeatureScore]) -> pd.DataFrame:
    """Keep each candidate's ranking and paired tie evidence with the Proposal."""
    return pd.DataFrame([
        {"model": model, "target": target, "feature": item.feature.kind, "bins": item.count,
         "unbinned score": item.plain[0], "unbinned tie breaker": item.plain[1],
         "candidate score": item.changed[0], "candidate tie breaker": item.changed[1],
         "candidate low": item.interval[0], "candidate high": item.interval[1],
         "improvement low": item.improvement[0], "improvement high": item.improvement[1],
         "settings": json.dumps(item.feature.parameters)}
        for item in scores])


def _propose_group_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                            columns: dict[str, pd.Series], name: str, group: str,
                            fill_value: float | None) -> None:
    """Propose the Training mean, deviation and percentile rank for a named group."""
    observed = context.training & context.columns[group].notna().to_numpy()
    observed &= np.isfinite(context.columns[name].to_numpy())
    if not observed.any():
        return
    stem = f"{name}_by_{group}"
    counts = _level_counts(context.columns[group], observed, missing=False)
    feature = _RoteFeature(
        kind="group aggregates", sources=(name, group),
        names=(f"{stem}_mean", f"{stem}_deviation", f"{stem}_rank"),
        parameters={"training_reference": TRAINING, "training_counts": _level_payload(counts)})
    support = pd.DataFrame({"Training groups": [len(counts)],
                            "fewest observed rows": [int(counts.min())],
                            "most observed rows": [int(counts.max())]})
    _propose_feature(inputs, context, result, columns, _with_source_fill(feature, fill_value),
                     f"The named Grouping column {group} has observed Training values for "
                     f"{name}. Use the group's Training mean, deviation and percentile rank.",
                     support, int(observed.sum()))


def _feature_proposal_id(target: str, kind: str, sources: tuple[str, ...]) -> str:
    """The stable Proposal id for a Target, kind and source list."""
    stem = ":".join([kind.replace(" ", "_"), *sources])
    return f"{FEATURE_PROPOSAL_PREFIX}{target}:{stem}"


def _propose_feature(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                     columns: dict[str, pd.Series], feature: _RoteFeature, evidence: str,
                     table: pd.DataFrame, n: int) -> None:
    """Record a feature Proposal and honor its current Decision."""
    target = context.profile["target"]
    key = feature.kind.replace(" ", "_")
    stem = ":".join([key, *feature.sources])
    proposal_id = _feature_proposal_id(target, feature.kind, feature.sources)
    artifact_id = artifact_id_of("table:feature-check", target, stem)
    settings = {name: value for name, value in feature.parameters.items()
                if name not in ("mapping", "training_counts", "source_fill")}
    proposal = Proposal(id=proposal_id, step="models", columns=list(feature.sources),
                        change={"feature": feature.kind, **settings},
                        evidence=evidence, artifact_ids=[artifact_id])
    result.result.artifacts.append(ArtifactData(
        id=artifact_id, kind="table",
        title=f"{feature.kind.capitalize()} for {feature.sources[0]}",
        caption=evidence, n=n, data=table))
    result.result.proposals.append(proposal)
    decision = inputs.run_file.get("decisions", {}).get(proposal_id)
    if decision is None or decision["stale"]:
        return
    if decision["answer"] == "reject":
        result.result.lineage_entries.append(LineageEntry(
            column=feature.sources[0], step="models",
            reason=f"The Decision declined {feature.kind} for this Predictor.",
            raw_columns=_feature_raw_columns(context.profile, feature.sources),
            artifact_id=artifact_id, decision_id=proposal_id, left_as_it_was=True))
        return
    if decision["answer"] == "change":
        feature = _changed_rote_feature(context, result, feature, decision.get("new_value"))
        if feature is None:
            return
    _add_rote_feature(context, result, columns, feature, proposal=proposal, decision=decision)


def _changed_rote_feature(context: _RoteInputs, result: _RoteResult, feature: _RoteFeature,
                          changed: object) -> _RoteFeature | None:
    """Allow changes to a prefix length or threshold while preserving the checked fit."""
    if isinstance(changed, dict):
        if feature.kind == "prefix" and set(changed) == {"length"}:
            length = changed["length"]
            if type(length) is int and length > 0:
                return replace(feature, parameters={"length": length})
        if feature.kind == "threshold indicators" and set(changed) == {"threshold"}:
            levels = context.columns[feature.sources[0]].cat.categories
            if changed["threshold"] in levels:
                return replace(feature, parameters=changed)
    _feature_warning(context, result, f"The change to {feature.kind} did not match the "
                     "settings this feature accepts. Accept the checked settings or reject "
                     "the Proposal.")
    return None


def _propose_category_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                               columns: dict[str, pd.Series], name: str, kind: str) -> None:
    """Check ordered thresholds and the number of Training levels for target encoding."""
    source = context.columns[name]
    observed = _level_counts(source, context.training, missing=False)
    n = int(observed.sum())
    if kind == "ordinal" and len(observed) >= 2:
        ordered = source.cat.categories[source.cat.categories.isin(observed.index)]
        threshold = ordered[len(ordered) // 2]
        feature = _RoteFeature(
            kind="threshold indicators", sources=(name,), names=(f"{name}_at_or_above",),
            parameters={"threshold": threshold})
        _propose_feature(inputs, context, result, columns, feature,
                         f"The Training values include levels on each side of {threshold!r} "
                         "in the decided order. Make an indicator at or above that level.",
                         observed.rename("rows").rename_axis("level").reset_index(), n)
    if not encodings.uses_target_encoding(len(observed), model="", search=False):
        return
    if context.units is None:
        _feature_warning(context, result, f"Target encoding for {name} needs the exact Split "
                         "Units. Export this Clean dataset again in Prepare to save them.")
        return
    _propose_target_encoding(inputs, context, result, columns, name, len(observed))


def _propose_target_encoding(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                             columns: dict[str, pd.Series], name: str, levels: int) -> None:
    """Keep the Training mapping and the support and fallback checks for each Target signal."""
    target = context.profile["target"]
    kind = context.profile["target_type"]
    numbers, classes = target_numbers_of(context.columns[target], kind)
    eligible = context.training & np.isfinite(numbers)
    if not eligible.any():
        return
    rows = []
    names = []
    mappings = []
    proposal_id = _feature_proposal_id(target, "target encoding", (name,))
    decision = decision_in(inputs.run_file.get("decisions", {}), proposal_id)
    save_mapping = decision is not None and not decision.stale and decision.answer == "accept"
    signals = list(enumerate(classes)) if kind in CLASS_TYPES else [(None, target)]
    for code, label in signals:
        signal = _target_signal(numbers, code)
        mapping, evidence = _target_encoding_fit(
            context, name, signal, eligible, save_mapping=save_mapping)
        mappings.append({"class_code": code, "class": label, **mapping})
        term = f"{name}_target_mean"
        names.append(term if code is None else f"{term}_{code + 1}")
        rows += [{"target signal": label, **row} for row in evidence]
    feature = _RoteFeature(
        kind="target encoding", sources=(name,), names=tuple(names),
        parameters={"training_levels": levels, "mapping": mappings})
    _propose_feature(inputs, context, result, columns, feature,
                     f"{name} has {number_text(levels)} levels in Training. "
                     "For each eligible Training row, support counts other Training Units "
                     "at that row's level. The table shows the minimum and maximum across "
                     "those rows and counts the rows that use a fallback.", pd.DataFrame(rows),
                     int(eligible.sum()))


def _target_signal(numbers: np.ndarray, code: int | None) -> np.ndarray:
    """Use the numeric Target, or a separate yes/no signal for one Target class."""
    if code is None:
        return numbers
    return np.where(np.isfinite(numbers), numbers == code, np.nan)


def _target_encoding_fit(context: _RoteInputs, name: str, signal: np.ndarray,
                         eligible: np.ndarray, *, save_mapping: bool
                         ) -> tuple[dict[str, object], list[dict[str, object]]]:
    """Fit the persisted mapping with fresh Units and count support on real rows only."""
    source = context.columns[name]
    if save_mapping:
        mapping, encoding = _fit_target_mapping(source, signal, eligible, context.units)
    else:
        mapping = {}
        encoding = encodings.target_encoding_evidence_of(
            source, signal, eligible, units=context.units)
    support = encoding.support[:len(source)][eligible]
    used_fallback = encoding.used_fallback[:len(source)][eligible]
    observed = encoding.values[:len(source)][eligible]
    evidence = [{"training rows": int(eligible.sum()),
                 "minimum outside Unit support": int(support.min()),
                 "maximum outside Unit support": int(support.max()),
                 "rows using fallback": int(used_fallback.sum()),
                 "rows with no outside Target": int((~np.isfinite(observed)).sum())}]
    return mapping, evidence


def _fit_target_mapping(source: pd.Series, signal: np.ndarray, eligible: np.ndarray,
                        units: np.ndarray
                        ) -> tuple[dict[str, object], encodings._TargetEncodingEvidence]:
    """Fit a saved mapping on fresh Units while scoring the real rows once."""
    training_codes = np.unique(source.cat.codes.to_numpy()[eligible])
    # A fresh Unit exposes the full Training mapping. Its probes never supply a Target.
    unknown = len(source.cat.categories)
    probes = np.r_[training_codes, unknown]
    original_codes = source.cat.codes.to_numpy()
    categories = source.cat.categories.append(pd.Index([object()]))
    extended = pd.Series(pd.Categorical.from_codes(np.r_[original_codes, probes], categories))
    extended_units = np.r_[units, units.max() + 1 + np.arange(len(probes), dtype=np.int64)]
    encoding = encodings.target_encoding_evidence_of(
        extended, np.r_[signal, np.full(len(probes), np.nan)],
        np.r_[eligible, np.zeros(len(probes), dtype=bool)], units=extended_units)
    values = encoding.values[len(source):]
    keyed = training_codes >= 0
    fitted = pd.Series(values[:-1][keyed], index=categories.take(training_codes[keyed]))
    payload = _level_payload(fitted)
    if not keyed.all():
        payload["missing"] = json_number_of(values[0])
        payload["has_missing"] = True
    mapping = {"level_values": payload, "unseen level fallback": json_number_of(values[-1])}
    return mapping, encoding


def _replay_target_encoding(context: _RoteInputs, feature: _RoteFeature
                            ) -> dict[str, pd.Series]:
    """Recreate each row's Unit-excluded encoding on its original Clean dataset."""
    if context.units is None:
        refuse("Replaying target encoding needs the original Split Units. Export the "
               "Clean dataset again in Prepare to save them.")
    target = context.profile["target"]
    kind = context.profile["target_type"]
    numbers, _ = target_numbers_of(context.columns[target], kind)
    eligible = context.training & np.isfinite(numbers)
    source = context.columns[feature.sources[0]]
    seen_unit = np.isin(context.units, np.unique(context.units[eligible]))
    positions = np.flatnonzero(seen_unit)
    values = _target_mapping_columns(source, feature)
    for name, mapping in zip(feature.names, feature.parameters["mapping"], strict=True):
        signal = _target_signal(numbers, mapping["class_code"])
        if positions.size:
            values[name].iloc[positions] = encodings.target_encoding_of(
                source.iloc[positions], signal[positions], eligible[positions],
                units=context.units[positions])
    return values


def _target_mapping_columns(source: pd.Series, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Each Target signal's saved mean by level and fallback on new Units."""
    values = {}
    for name, mapping in zip(feature.names, feature.parameters["mapping"], strict=True):
        payload = mapping["level_values"] if "level_values" in mapping else mapping["levels"]
        levels, missing = _decode_level_payload(payload, "value")
        fallback = mapping["unseen level fallback"]
        encoded = _level_values_from(source, levels, fallback=fallback, missing=missing)
        values[name] = pd.Series(encoded, name=name, copy=False)
    return values


def _propose_text_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                           columns: dict[str, pd.Series], name: str) -> None:
    """Offer text features with distinct values in Training, leaving the raw text out."""
    values = context.columns[name].iloc[np.flatnonzero(context.training)]
    observed = values.dropna()
    if observed.empty:
        return
    lengths = encodings.identifier_length_of(observed)
    if lengths.nunique() > 1:
        length = _RoteFeature(kind="length", sources=(name,), names=(f"{name}_length",),
                              parameters={})
        table = pd.DataFrame({"shortest": [int(lengths.min())],
                              "longest": [int(lengths.max())]})
        _propose_feature(inputs, context, result, columns, length,
                         "The observed Training values vary in length. Count the characters "
                         "that will be available for each row at prediction time.",
                         table, len(observed))
    prefixes = encodings.identifier_prefix_of(observed, 1)
    distinct = prefixes.nunique()
    if 1 < distinct < observed.nunique() and distinct <= encodings.TARGET_ENCODING_LEVELS:
        prefix = _RoteFeature(kind="prefix", sources=(name,), names=(f"{name}_prefix",),
                              parameters={"length": 1})
        table = prefixes.value_counts().rename_axis("prefix").reset_index(name="rows")
        _propose_feature(inputs, context, result, columns, prefix,
                         "Several Training values share the same first character. Use the "
                         "first character that will be available at prediction time.",
                         table, len(observed))


@dataclass(frozen=True, kw_only=True)
class _FillProposal:
    """A Target's fill Proposal and the table it cites, of the Training rows each
    Predictor costs its models (`missing_data.fill_costs_of`)."""

    proposal: Proposal
    costs: ArtifactData


def _fill_proposal_of(run_file: dict[str, object], profile: dict[str, object],
                      sets: dict[str, list[str]],
                      columns: dict[str, pd.Series]) -> _FillProposal | None:
    """The Target's fill Proposal (`missing_data.fill_proposal_of`), over the Predictors the
    Run file's `columns.fills` doesn't fill already, on the Training rows the models would
    read but for a missing Predictor (`suite_models.fill_training_rows_of`); with the table
    it cites. None where the complete rows keep enough."""
    target = profile["target"]
    named = run_file["columns"]["fills"]
    training = fill_training_rows_of(columns, target, unit_key=profile["unit_key"],
                                     left_out=_left_out_column_of(columns))
    unfilled = [name for name in _every_predictor_in(sets) if name not in named]
    costs_id = artifact_id_of(FILL_COSTS, target)
    proposal = fill_proposal_of(columns, target, unfilled, training, costs_id)
    if proposal is None:
        return None
    return _FillProposal(proposal=proposal, costs=_table_artifact(
        costs_id, f"The Training rows each Predictor costs {target}'s models",
        fill_costs_of(columns, unfilled, training),
        "Each number Predictor's count of the Training rows missing it, which a model would "
        "otherwise read, most first; a category costs none, as its missing values are read as "
        "their own level."))


def _left_out_column_of(columns: dict[str, pd.Series]) -> str | None:
    """The Split's column of rows to leave out (`split_left_out`), where `columns` hold it,
    or None."""
    if LEFT_OUT_COLUMN in columns:
        return LEFT_OUT_COLUMN
    return None


def _fills_of(run_file: dict[str, object],
              proposal: Proposal | None) -> tuple[dict[str, str], dict[str, object] | None]:
    """The fills the models read: the Run file's `columns.fills`, and those of the fill
    Proposal its Decision accepted (its change) or changed (its new value, an object of
    columns each with its fill); with the Decision that added any, or None."""
    fills = dict(run_file["columns"]["fills"])
    if proposal is None:
        return fills, None
    decision = run_file["decisions"].get(proposal.id)
    if decision is None or decision["stale"] or decision["answer"] not in GOING_AHEAD:
        return fills, None
    added = proposal.change["fills"]
    if decision["answer"] == "change":
        added = decision["new_value"]
        if isinstance(added, dict) and isinstance(added.get("fills"), dict):
            added = added["fills"]
        if not isinstance(added, dict) or not set(added.values()) <= set(FILLS):
            refuse(f"The Decision on {proposal.id} fills {added!r}, and a fill Decision names "
                   f"columns each with one of the fills: {', '.join(FILLS)}. Decide again "
                   f'with run.decide("{proposal.id}", {{...}}), such as '
                   f'{{"{proposal.columns[0]}": "median"}}.')
    return fills | added, {"id": proposal.id, "fills": added, **decision}


def _fills_result(rows: ModelRows, proposal: _FillProposal | None,
                  filled_by: dict[str, object] | None) -> StepResult:
    """The fills the models read, as a table and a Lineage entry for each filled
    Predictor, the Decision that added it named; and the fill Proposal, citing the rows each
    Predictor costs, where one is made."""
    target = rows.target
    result = StepResult()
    if rows.fills:
        fills_id = artifact_id_of("table:model-fills", target)
        result.artifacts.append(_table_artifact(
                fills_id, f"The fills {target}'s models read", fills_table_of(rows),
                "Each Predictor's missing values filled for the models alone, worked out on "
                "the Training part only: its fill, the value it gives, the column marking the "
                "filled rows, and the rows it filled among those the models read in all three "
                "parts, Training, Validation and Confirmation. The Clean dataset keeps its "
                "missing values."))
        for entry in fill_lineage_of(rows, fills_id):
            if filled_by is not None and entry.column in filled_by["fills"]:
                entry = replace(entry, decision_id=str(filled_by["id"]),
                                accepted_in_bulk=bool(filled_by["made_in_bulk"]))
            result.lineage_entries.append(entry)
    if proposal is not None:
        result.artifacts.append(proposal.costs)
        result.proposals.append(proposal.proposal)
    return result


def _leaderboard_artifacts(size: int, rows: ModelRows,
                           scores: ModelScores) -> list[ArtifactData]:
    """Each view's leaderboard (`segments.leaderboard_of`): every model the Validation
    `scores` compare, best first, over the rows they read, with its family, its measures and
    their intervals, and which of them the Confirmation part checks, the top `size` slots
    deciding how far down a family's best is checked; its caption says how many of those rows
    hold a filled value, where any does."""
    yes_no = rows.target_type not in NUMBER_TYPES
    measures = []
    for name in ranking_measures_of(yes_no):
        measures += [name, f"{name}_low", f"{name}_high"]
    table = scores.table
    classes = table["class"].fillna("").astype(str)
    compared = table[~table["row"].isin(NOT_COMPARED_ROWS)]
    labels = [label for label in dict.fromkeys(classes) if label]
    if not labels:
        labels = [""]
    filled_sentence = _filled_n_sentence_of(rows, scores)
    artifacts = []
    for label in labels:
        view = compared[classes[compared.index] == label]
        candidates = pd.DataFrame({"model": view["model"].to_numpy(),
                                   "family": [model_row(row).family for row in view["row"]]})
        candidates[measures] = view[measures].to_numpy()
        board = leaderboard_of(candidates, size=size, yes_no=yes_no)
        caption = (f"Every model compared on the Validation part, best first by "
                   f"{ranking_rule_of(yes_no)}, each with its "
                   f"{intervals.level_text(rows.level)} interval and its family. "
                   "tied_with_winner marks a model whose interval overlaps the winner's; "
                   "family_best, the best of each family; and "
                   "checked_on_confirmation, the winner and the best of each other family in "
                   f"the top {number_text(min(size, len(board)))}, which the Confirmation "
                   "part scores.")
        if filled_sentence:
            caption = f"{caption} {filled_sentence}"
        artifacts.append(ArtifactData(
                id=artifact_id_of("table:leaderboard", rows.target, label), kind="table",
                title=f"The leaderboard of {_whose_of(rows.target, label)}: every compared "
                "model, best first", n=len(scores.positions), data=board, caption=caption))
    return artifacts


def _score_details_of(rows: ModelRows, scores: ModelScores) -> list[ArtifactData]:
    """What the scores' table can't show in one number, on the part `scores` were scored on:
    each model's confusion matrix for a Target of classes, and for a number Target each
    model's error distribution, its percentiles and its histogram's bins, each named as
    `SCORE_DETAIL_IDS` names that part's."""
    target = rows.target
    part = scores.part.capitalize()
    ids = SCORE_DETAIL_IDS[scores.part]
    artifacts = []
    for model, matrix in scores.confusion.items():
        artifacts.append(ArtifactData(
            id=artifact_id_of(ids.confusion, target, model), kind="table",
            title=f"{model}'s confusion matrix for {target}, on the {part} part",
            caption=_confusion_caption_of(rows, model, part), n=int(matrix["rows"].sum()),
            data=matrix))
    if scores.error_percentiles.empty:
        return artifacts
    weighted = ""
    if rows.weights is not None:
        weighted = " Weighted by the Split's stratum weights, as the scores are."
    errors = (f"each error {target}'s actual value less its predicted value, above 0 where the "
              f"model predicts too low")
    artifacts.append(ArtifactData(
        id=artifact_id_of(ids.error_percentiles, target), kind="table",
        title=f"The distribution of each model's errors for {target}, on the {part} part",
        caption=(f"Each model's errors on the {part} part's complete rows, {errors}: their "
                 "5th, 25th, 50th, 75th and 95th percentiles, which show the spread and skew "
                 f"a single number hides.{weighted}"),
        n=len(scores.positions), data=scores.error_percentiles))
    artifacts.append(ArtifactData(
        id=artifact_id_of(ids.error_bins, target), kind="table",
        title=f"The bins of each model's histogram of errors for {target}, on the {part} part",
        caption=(f"Each model's errors on the {part} part's complete rows, {errors}, in the "
                 "bins of its histogram, as wide as the Freedman–Diaconis rule says (at most "
                 "100 of them); each bin counts rows as they are, unweighted."),
        n=len(scores.positions), data=scores.error_bins))
    return artifacts


def _confusion_caption_of(rows: ModelRows, model: str, part: str) -> str:
    """A confusion matrix's caption: what its rows and columns count, how a row's class is
    predicted, and that its counts are unweighted where the scores are weighted."""
    predicted = "the most likely class"
    if rows.target_type == "boolean":
        predicted = "the most likely class: yes where the chance of a yes is 0.5 or more"
    caption = (f"{model}'s predictions of {rows.target} on the {part} part's complete rows: "
               "each line of the table is one actual class: how many of the part's rows are "
               "of it, how many of those were predicted as each class, and each as a share of "
               "them, so the share predicted as itself is that class's recall. A row's "
               f"predicted class is {predicted}. Choosing it from what each kind of miss costs "
               "isn't done yet: that comes in a later version of the Toolbox.")
    if rows.weights is not None:
        caption += (" The counts are rows as they are, not weighted by the Split's stratum "
                    "weights as the scores are, so a recall here may differ a little from "
                    "the scores'.")
    return caption


def _pruned_sentence_of(sets: dict[str, list[str]]) -> str:
    """What the pruned models are, for the scores' caption."""
    if "pruned" in sets:
        return ("The pruned models leave out what the pruning Decisions drop: "
                f"{', '.join(name for name in sets['full'] if name not in sets['pruned'])}.")
    return ("No pruning Decision drops a Predictor, so the pruned models would be the full "
            "ones, and only the full ones are fitted.")


def _predictor_sets_of(inputs: StepInputs, profile: dict[str, object],
                       pruning: list[Proposal]) -> tuple[dict[str, list[str]],
                                                         list[LineageEntry]]:
    """The lists of Predictors: "full", every one offered, and "pruned", without those the
    pruning Decisions drop, where they drop any; and a Lineage entry for each Predictor of a
    group a Decision went ahead on."""
    predictors = profile["predictors"]
    keep = []
    entries = []
    for proposal in pruning:
        decision = inputs.run_file["decisions"][proposal.id]
        kept = _members_kept_of(proposal, decision)
        keep += kept
        if decision["answer"] in GOING_AHEAD and not decision["stale"]:
            entries += _pruning_entries(profile, proposal, decision, kept)
    sets = {"full": predictors}
    if pruning:
        columns = _analysis_columns(inputs.study_folder, profile, predictors)
        vif_id = artifact_id_of("table:collinearity", profile["target"])
        dropped = []
        for proposal in pruning_proposals(columns, predictors, keep, vif_id):
            dropped += proposal.change["drop"]
        if dropped:
            sets["pruned"] = [name for name in predictors if name not in dropped]
    return sets, entries


def _members_kept_of(proposal: Proposal, decision: dict[str, object]) -> list[str]:
    """The members of a pruning Proposal's group its Decision keeps: those its change keeps
    when accepted, those named when changed, and every member otherwise."""
    if decision["stale"] or decision["answer"] not in GOING_AHEAD:
        return list(proposal.columns)
    if decision["answer"] == "accept":
        return list(proposal.change["keep"])
    kept = decision["new_value"]
    if isinstance(kept, dict):
        kept = kept.get("keep", [])
    if not isinstance(kept, list) or not set(kept) <= set(proposal.columns):
        refuse(f"The Decision on {proposal.id} keeps {kept!r}, and a pruning Decision keeps "
               f"members of its group: {', '.join(proposal.columns)}. Decide again with "
               f'run.decide("{proposal.id}", [...]), listing those to keep, such as '
               '["fuel_cost"].')
    return list(kept)


def _pruning_entries(profile: dict[str, object], proposal: Proposal,
                     decision: dict[str, object], kept: list[str]) -> list[LineageEntry]:
    """A Lineage entry for each member of a pruning group whose Decision went ahead."""
    entries = []
    for name in proposal.columns:
        reason = (f"Left out of {profile['target']}'s pruned models, as the Decision on "
                  f"{proposal.id} drops it; the full models keep it.")
        if name in kept:
            reason = (f"Kept in {profile['target']}'s pruned models, as the Decision on "
                      f"{proposal.id} keeps it.")
        entries.append(LineageEntry(
            column=name, step="models", reason=reason, raw_columns=profile["raw_columns"][name],
            artifact_id=artifact_id_of("table:collinearity", profile["target"]),
            decision_id=proposal.id,
            accepted_in_bulk=bool(decision["made_in_bulk"])))
    return entries


def _added_models_of(run_file: dict[str, object], target: str) -> list[str]:
    """The models added beyond those always run: each model `suite.add` names, and each model
    Proposal of this Target a Decision accepted."""
    names = [row.name for row in MODELS if row.tier != OUT]
    added = [name for name in run_file["suite"]["add"] if name in names]
    prefix = f"{MODEL_PROPOSAL_PREFIX}{target}:"
    for proposal_id, decision in run_file["decisions"].items():
        if proposal_id.startswith(prefix) and decision["answer"] == "accept" and not (
                decision["stale"]):
            added.append(proposal_id.removeprefix(prefix))
    return list(dict.fromkeys(added))


@dataclass(frozen=True, kw_only=True)
class _ExploreNetwork:
    """The selected graph's regression of the Target and the whole network's fit work."""

    version: str | None = None
    fit: FittedModel | None = None
    rows: ModelRows | None = None
    warnings: tuple[str, ...] = ()
    sizes: dict[str, float] = field(default_factory=dict)


def _named_network_of(study_folder: Path, profile: dict[str, object], added: list[str],
                       chosen: list[str] | None, level: float,
                       settings: dict[str, object]) -> _ExploreNetwork:
    """Choose a graph only when the Run file names the Bayesian network."""
    if bayesian_network.MODEL not in (*added, *(chosen or [])):
        return _ExploreNetwork()
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = bayesian_network.latest_graph_of(study_folder, types)
    if graph is None:
        return _ExploreNetwork(warnings=(
            f"The Bayesian network was skipped for {profile['target']!r}. The Study has no "
            "drawn Causal graph with all its columns in this Clean dataset.",))
    return _explore_network_of(study_folder, profile, graph, types, level, settings)


def _explore_network_of(study_folder: Path, profile: dict[str, object], graph: CausalGraph,
                         types: dict[str, str], level: float,
                         settings: dict[str, object]) -> _ExploreNetwork:
    """Fit the selected graph from the same Clean dataset and Split as the Target's suite."""
    target = profile["target"]
    names = bayesian_network.graph_columns_of(graph)
    if target not in names:
        return _ExploreNetwork(warnings=(
            f"The Bayesian network was skipped for {target!r}. Causal graph {graph.version} "
            "has no Node that measures this Target.",))
    unit = profile["unit_key"]
    columns = _network_columns_of(study_folder, profile, names, types)
    try:
        network = bayesian_network.fit_network(
            columns, graph, column_types=types, seed=SEED, level=level, unit_key=unit,
            left_out=_left_out_column_of(columns), weights=_weight_column_name(columns),
            settings=settings, keep_rows_for=target)
    except Refused as failure:
        return _ExploreNetwork(warnings=(f"The Bayesian network was skipped. {failure}",))
    warnings = tuple(network.warnings)
    fit = network.fits.get(target)
    if fit is None:
        return _ExploreNetwork(warnings=warnings, sizes=network.sizes)
    return _ExploreNetwork(version=graph.version, fit=fit, rows=network.target_rows,
                           warnings=warnings, sizes=network.sizes)


def _network_columns_of(study_folder: Path, profile: dict[str, object], names: list[str],
                        types: dict[str, str]) -> dict[str, pd.Series]:
    """Open the requested graph columns and the original Split and Unit key."""
    split = (PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN, profile["unit_key"])
    held = [*names, *(name for name in split if name in types)]
    return open_clean_dataset(study_folder / profile["dataset"], list(dict.fromkeys(held)))


def _saved_network_of(study_folder: Path, profile: dict[str, object],
                      setup: dict[str, object], level: float) -> _ExploreNetwork:
    """Refit the graph recorded by the models step, even if a newer version now exists."""
    version = setup.get("causal_graph")
    if version is None:
        return _ExploreNetwork()
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = read_causal_graph(study_folder, version)
    return _explore_network_of(study_folder, profile, graph, types, level, setup["settings"])


def _with_network_fit(rows: ModelRows, fits: ModelFits,
                      network: _ExploreNetwork) -> tuple[ModelRows, ModelFits]:
    """Score all candidates on rows the Target's graph regression can predict too."""
    warnings = [*fits.warnings, *network.warnings]
    local = network.rows
    if local is None:
        return rows, replace(fits, warnings=warnings)
    local = replace(local, graph_version=network.version)
    compared = _network_comparison_rows(rows, local)
    if compared is None:
        warnings.append(f"The Bayesian network was skipped for {rows.target!r}. It shares "
                        "no complete rows with the other models in Validation.")
        return rows, replace(fits, warnings=warnings)
    fit = model_row(bayesian_network.MODEL).fit(replace(local, graph_regression=network.fit),
                                               "full")
    return compared, ModelFits(fits=[*fits.fits, fit], warnings=warnings)


def _network_comparison_rows(rows: ModelRows, local: ModelRows) -> ModelRows | None:
    """Give ordinary fits their original design on rows that both designs can predict."""
    compared = _shared_scoring_rows(rows, local, VALIDATION)
    if compared is None:
        return None
    return replace(compared, graph_rows=local, predictors=local.predictors | rows.predictors,
                   levels=local.levels | rows.levels)


def _shared_scoring_rows(rows: ModelRows, local: ModelRows, split: str) -> ModelRows | None:
    """Restrict one scoring part to rows both models can predict."""
    in_part = rows.part == PARTS.index(split)
    if not np.any(in_part & (local.part >= 0)):
        return None
    excluded = in_part & (local.part < 0)
    removed = int(np.count_nonzero(excluded))
    if removed == 0:
        return rows
    counts = rows.counts.copy()
    row = counts["part"] == split
    counts.loc[row, "complete"] -= removed
    counts.loc[row, ["left_out", "incomplete"]] += removed
    return replace(rows, part=np.where(excluded, -1, rows.part), counts=counts)


def _rows_and_fits_of(columns: dict[str, pd.Series], profile: dict[str, object],
                      sets: dict[str, list[str]], added: list[str], level: float,
                      quantile_coefficients: dict[str, pd.DataFrame] | None = None, *,
                      only: list[str] | None = None, settings: dict[str, object],
                      fills: dict[str, str], generated: frozenset[str] = frozenset(),
                      unpooled: frozenset[str] = frozenset(),
                      network: _ExploreNetwork | None = None
                      ) -> tuple[ModelRows, ModelFits]:
    """The rows the Target's models read from `columns` (`_model_columns_of`), every
    part's, their missing values filled as `fills` says, with the rows the Split left out
    (`split_left_out`, where the Clean dataset has it) taken out and counted apart, each
    row's stratum weight (`split_stratum_weight`, where it has it) weighting every overall
    score, and the models fitted on them: the same each time, given the same lists. Where
    `quantile_coefficients` is given, each quantile model is rebuilt from its table there, not
    fitted again. Every interval on the rows is at confidence `level`. Where `only` lists the
    models suite.only chose, only those, the models `added` and the baseline are kept. Each
    fit reads its settings from `settings`, the Run file's `suite.settings`."""
    rows = _model_rows_from(columns, profile, sets, level, settings, fills, seed=SEED,
                            generated=generated, unpooled=unpooled)
    return _fit_model_rows(rows, added, only, quantile_coefficients, network)


def _fit_model_rows(rows: ModelRows, added: list[str], only: list[str] | None,
                    quantile_coefficients: dict[str, pd.DataFrame] | None,
                    network: _ExploreNetwork | None) -> tuple[ModelRows, ModelFits]:
    """Fit the selected rows with a single model suite and the optional graph fit."""
    named = [name for name in dict.fromkeys([*added, *(only or [])])
             if name != bayesian_network.MODEL]
    fits = fitted_models_of(rows, named, quantile_coefficients)
    if only is not None:
        fits = _kept_fits(fits, {BASELINE_ROW, *named}, rows.target_type)
    if network is not None:
        return _with_network_fit(rows, fits, network)
    return rows, fits


def _model_rows_from(columns: dict[str, pd.Series], profile: dict[str, object],
                     sets: dict[str, list[str]], level: float, settings: dict[str, object],
                     fills: dict[str, str], *, seed: int,
                     generated: frozenset[str] = frozenset(),
                     unpooled: frozenset[str] = frozenset()) -> ModelRows:
    """Build the same model rows for the original fit and a later exact refit."""
    left_out_column = _left_out_column_of(columns)
    return model_rows_of(columns, profile["target"], profile["target_type"], sets,
                         unit_key=profile["unit_key"], seed=seed, level=level,
                         left_out=left_out_column, weights=_weight_column_name(columns),
                         settings=settings,
                         fills=fills, generated=generated, unpooled=unpooled)


def _weight_column_name(columns: dict[str, pd.Series]) -> str | None:
    """The name of the Split's weight column where it is present."""
    return WEIGHT_COLUMN if WEIGHT_COLUMN in columns else None


def _model_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float,
                         model: str | None = None) -> ModelRows:
    """The rows and original Predictor sets and settings of a saved model."""
    if model == bayesian_network.MODEL:
        network = _saved_network_of(study_folder, profile, setup, level)
        if network.rows is None:
            refuse("The saved Causal graph's Target regression could not be fitted again.")
        return replace(network.rows, graph_regression=network.fit)
    sets = setup["predictor_sets"]
    columns = _replay_model_columns(study_folder, profile, setup, level=level)
    saved = setup.get("features", [])
    return _model_rows_from(columns, profile, sets, level, setup["settings"], setup["fills"],
                            seed=seed, generated=_generated_model_names(setup),
                            unpooled=_saved_feature_names(saved, "quantile bins"))


def _curve_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float,
                         model: str) -> ModelRows:
    """Replay the rows the models step used for curves without running a fit."""
    version = setup.get("causal_graph")
    if version is None:
        if model == bayesian_network.MODEL:
            refuse("The record of this fit does not name its Causal graph. "
                   "Restore the Data packet or use a new Explore run.")
        return _model_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    local = _network_curve_rows_of(study_folder, profile, setup, version,
                                  seed=seed, level=level)
    if model == bayesian_network.MODEL:
        return local
    rows = _model_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    compared = _network_comparison_rows(rows, local)
    if compared is None:
        refuse("The fitted models and the drawn graph have no shared Validation rows.")
    return compared


def _network_curve_rows_of(study_folder: Path, profile: dict[str, object],
                           setup: dict[str, object], version: str, *, seed: int,
                           level: float) -> ModelRows:
    """Rebuild only the graph Target and its direct parents' model rows."""
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = read_causal_graph(study_folder, version)
    target = profile["target"]
    parents = bayesian_network.parent_columns_of(graph).get(target)
    if parents is None or target not in types:
        refuse(f"Causal graph {version} has no measured column for {target!r}.")
    columns = _network_columns_of(study_folder, profile, [target, *parents], types)
    rows = bayesian_network.model_rows_for(
        columns, target, types[target], parents, seed=seed, level=level,
        unit_key=profile["unit_key"], left_out=_left_out_column_of(columns),
        weights=_weight_column_name(columns), settings=setup["settings"])
    return replace(rows, graph_version=version)


def _saved_feature_names(saved: list[dict[str, object]],
                         kind: str | None = None) -> frozenset[str]:
    """The generated design columns of a saved models step."""
    names = set()
    for feature in saved:
        if kind is None or feature["kind"] == kind:
            names.update(feature["names"])
    return frozenset(names)


def _generated_model_names(setup: dict[str, object]) -> frozenset[str]:
    """The generated Predictors in both the catalog and the interaction variant."""
    return _saved_feature_names(setup.get("features", [])).union(
        setup.get("interaction_names", []))


def _kept_fits(fits: ModelFits, kept: set[str], target_type: str) -> ModelFits:
    """`fits` with only the models of the rows `kept`, and only the warnings of those: an
    always-run model outside them was fitted and is dropped with its warnings, each of which
    opens with its title."""
    dropped = tuple(f"{row.title} on the " for row in rows_for(target_type)
                    if row.name not in kept)
    return ModelFits(fits=[fit for fit in fits.fits if fit.row in kept],
                     warnings=[warning for warning in fits.warnings
                               if not warning.startswith(dropped)])


def _weight_column_of(rows: ModelRows) -> str | None:
    """The column of weights the models' overall scores read, the Split's stratum weights,
    or None where the rows carry none."""
    if rows.weights is None:
        return None
    return WEIGHT_COLUMN


def _weights_sentence_of(rows: ModelRows) -> str:
    """The scores' captions' sentence on the Split's stratum weights, where the rows carry
    them; empty where they don't."""
    if rows.weights is None:
        return ""
    return WEIGHTS_SENTENCE


def _every_predictor_in(sets: dict[str, list[str]]) -> list[str]:
    """Every Predictor of any of the lists `sets`, once, in the order first listed."""
    names = []
    for listed in sets.values():
        names += listed
    return list(dict.fromkeys(names))


def _model_details_of(run_file: dict[str, object], rows: ModelRows, fits: ModelFits,
                      scores: ModelScores) -> StepResult:
    """What the models show beside their scores: the rows read, the levels pooled, the checks
    and their Proposals, the warnings, each model's coefficients or tree, the combinations
    the trees suggest, the calibration curves, and the samples fitted on."""
    target = rows.target
    result = StepResult(samples=_samples_of(rows, fits))
    result.artifacts.append(_table_artifact(
            artifact_id_of("table:model-rows", target),
            f"The rows {target}'s models read", rows.counts,
            complete_rows_sentence(rows)))
    _add_pooling_evidence(result, rows)
    if rows.graph_rows is not None:
        _add_pooling_evidence(result, rows.graph_rows, model=bayesian_network.MODEL)
    checks_id = artifact_id_of("table:model-checks", target)
    result.artifacts.append(_table_artifact(
            checks_id,
            f"The checks that propose more models of {target}",
            _checks_without_named(model_checks_of(rows, fits, scores),
                                 run_file["suite"]["add"]),
            "Each proposed model's check, its measure and why it was "
            "or wasn't proposed."))
    result.proposals.extend(model_proposals_of(result.artifacts[-1].data, checks_id))
    if fits.warnings:
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:model-warnings", target),
                f"Warnings from fitting {target}'s models",
                pd.DataFrame({"warning": fits.warnings}),
                "Each fit refused or warned about, with what to do "
                "instead."))
    result.artifacts.extend(_fit_tables_of(rows, fits))
    result.artifacts.extend(_combination_artifacts(run_file, target, fits))
    for name, curve in scores.calibration.items():
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:calibration", target, name),
                f"Calibration of {name}", curve,
                "Each band of predicted chances against the share of "
                "yes in it, on the Validation part."))
    return result


def _pooled_levels_id(target: str, model: str = "") -> str:
    """The Artifact id of the common or graph-specific pooled levels."""
    return artifact_id_of("table:pooled-levels", target, model)


def _add_pooling_evidence(result: StepResult, rows: ModelRows, *, model: str = "") -> None:
    """Record the levels pooled for a design and where that change came from."""
    if rows.pooled.empty:
        return
    pooled_id = _pooled_levels_id(rows.target, model)
    scope = "the models" if not model else f"the {model_row(model).title}"
    title = f"Levels pooled for {rows.target}'s models"
    if model:
        title = f"Levels pooled for {rows.target}'s Bayesian network"
    result.artifacts.append(_table_artifact(
        pooled_id, title, rows.pooled,
        f"{scope.capitalize()} read rare levels as one. The Clean dataset keeps every level."))
    result.lineage_entries.extend(pooling_lineage_of(rows, pooled_id, model_scope=scope))


def _checks_without_named(checks: pd.DataFrame, named: list[str]) -> pd.DataFrame:
    """The model checks' table (`model_checks_of`), with no model proposed that the Run file's
    `suite.add` names, `named`: that model is fitted already, so its Proposal would wait for
    a Decision that changes nothing. Its row says so before what its check found."""
    checks = checks.copy()
    already = checks["proposed"].astype(bool) & checks["model"].isin(named)
    checks.loc[already, "reason"] = [
        f"Named in the Run file's suite.add, so it is fitted already and isn't proposed. "
        f"What its check found: {reason}"
        for reason in checks.loc[already, "reason"]]
    checks.loc[already, "proposed"] = False
    return checks


def _table_artifact(artifact_id: str, title: str, data: pd.DataFrame,
                    caption: str) -> ArtifactData:
    """A table Artifact."""
    return ArtifactData(id=artifact_id, kind="table", title=title, caption=caption,
                        n=len(data), data=data)


def _samples_of(rows: ModelRows, fits: ModelFits) -> list[Sample]:
    """The samples the models were fitted on, each stated once: the Training rows' sample and
    each fit's own."""
    samples = {}
    for sample in [rows.sample, *[fit.sample for fit in fits.fits]]:
        if sample is not None:
            samples.setdefault((sample.population, sample.size, sample.method, sample.seed),
                               sample)
    return list(samples.values())


def _fit_tables_of(rows: ModelRows, fits: ModelFits) -> list[ArtifactData]:
    """Each explanatory model's coefficients, each shallow tree's nodes, and the elastic
    net's intervals from the Validation part."""
    target = rows.target
    artifacts = []
    for fit in fits.fits:
        if fit.coefficients is not None:
            artifacts.append(_table_artifact(
                    artifact_id_of("table:coefficients", target, fit.name),
                    f"{fit.name}'s coefficients for {target}", fit.coefficients,
                    "Each term's coefficient with its standard error, p-value and "
                    f"{intervals.level_text(rows.level)} interval, fitted on the Training "
                    "part."))
        if fit.tree is not None:
            artifacts.append(_table_artifact(
                    artifact_id_of("table:tree", target, fit.name),
                    f"{fit.name}'s splits for {target}", fit.tree,
                    "Each node of the shallow tree, fitted on the Training "
                    "part."))
        if fit.row == "elastic_net":
            artifacts.append(_table_artifact(
                    artifact_id_of("table:elastic-net-intervals", target, fit.name),
                    f"Intervals for the terms {fit.name} kept",
                    elastic_net_inference_of(fit, rows),
                    "The terms elastic net kept, refitted by least squares on "
                    "the Validation part, which played no part in picking "
                    "them, with HC3 standard errors."))
    return artifacts


def _combination_artifacts(run_file: dict[str, object], target: str,
                           fits: ModelFits) -> list[ArtifactData]:
    """The pairs of columns a shallow tree splits on one below the other, as candidates for a
    combination, each marked where the Run file already combines them."""
    combined = [set(entry["columns"]) for entry in run_file["combinations"]]
    rows = []
    for fit in fits.fits:
        for first, second in fit.split_pairs:
            rows.append({"model": fit.name, "first": first, "second": second,
                         "already_combined": {first, second} in combined})
    if not rows:
        return []
    return [_table_artifact(
            artifact_id_of("table:combination-candidates", target),
            f"Pairs of {target}'s Predictors a tree splits on together",
            pd.DataFrame(rows),
            "Each pair a shallow tree splits on one below the other: a candidate for a "
            "combination in the Run file's combinations.")]


# --- Segments and Leads -----------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _View:
    """What one best model is chosen for: the whole Target, or one class against the rest.
    `label` is the class, or "" for the whole Target; `actual` each row's Target (0 or 1 for
    a class); `predicted` each compared model's predictions on the same rows; `yes_no` whether
    they are chances of a yes."""

    label: str
    actual: np.ndarray
    predicted: dict[str, np.ndarray]
    yes_no: bool


@dataclass(frozen=True, kw_only=True)
class _PartRows:
    """One part's complete rows, as the Segments read them: `table` holds the Predictors, the
    Grouping columns and the date; `positions` are the rows' positions in the Clean dataset,
    `units` each row's Unit, `periods` each row's date (or None), `time_column` the date's
    name, and `period_columns` the readers of the named columns from Period sets."""

    table: pd.DataFrame
    positions: np.ndarray
    units: np.ndarray
    periods: np.ndarray | None
    time_column: str | None
    period_columns: dict[str, PeriodReader]
    unusual: Segment | None = None


def _segments_of(inputs: StepInputs, target: str) -> StepResult:
    """One Target's Segments, every compared model's Segment table, the best model in each,
    and, with under three years of history, its Leads."""
    profile = _profile_of(inputs.earlier, target)
    rows, fits = _rows_and_fits_again_of(inputs, profile)
    validation, grouping, period_columns = _validation_segment_rows_of(inputs, profile, rows)
    scores = artifact_of(inputs.earlier["models"],
                         artifact_id_of("table:model-scores", target)).data
    setup = artifact_of(inputs.earlier["models"], artifact_id_of(MODELS_PROFILE, target)).data
    discovery = _segment_profile_of(target, grouping, period_columns, len(validation.positions))
    result = StepResult(artifacts=[discovery])
    met = [{"K": max(1, len(rows.classes))}]
    for view in _views_of(rows, fits, validation.positions):
        best = _best_overall_of(scores, view)
        kept = set(setup.get("interaction_models", []))
        augmented = {name: predicted for name, predicted in view.predicted.items()
                     if name in kept}
        interaction_best = (_best_overall_of(scores, replace(view, predicted=augmented))
                            if augmented else None)
        discovery_model = interaction_best or best
        discovery.data["discovery_models"][view.label] = discovery_model
        found, sample = _found_segments_of(
            validation, view, discovery_model, profile, grouping)
        if sample is not None:
            result.samples.append(sample)
        met.append(segment_sizes_of(found, len(view.predicted)))
        tables = {name: segment_table_of(found, view.actual, predicted, validation.units,
                                         validation.periods, yes_no=view.yes_no, seed=SEED,
                                         level=rows.level)
                  for name, predicted in view.predicted.items()}
        interaction = _interaction_segments_of(
            setup, view, found, validation, interaction_best, rows.level)
        if interaction is not None:
            result.artifacts.append(interaction)
            tables[interaction_best] = tables[interaction_best].merge(
                interaction.data, on="segment", how="left")
        result.artifacts.extend(_segment_artifacts(target, view, tables, rows.level))
        for name, table in tables.items():
            table_id = artifact_id_of("table:segments", target, view.label, name)
            add_result(result, segment_tests_of(table, table_id, target, name, "Validation"))
        if profile["years_of_history"] < YEARS_TO_TEST_PERSISTENCE:
            leads = leads_of(found, tables, validation.table, view.actual,
                             view.predicted[best], validation.units, profile["predictors"],
                             years_of_history=profile["years_of_history"], later_tables=None,
                             seed=SEED, level=rows.level)
            result.artifacts.append(_leads_artifact(profile, view, leads, "Validation",
                                                    _models_fit_of(inputs, fits, target)))
    return replace(result, sizes=gathered_sizes(met))


def _validation_segment_rows_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows
                                ) -> tuple[_PartRows, list[str], dict[str, str]]:
    """Open Validation rows with the Grouping, Period and unusual-row marks for discovery."""
    columns = inputs.run_file["columns"]
    periods = _named_period_columns_of(inputs.study_folder, profile, columns["period_columns"])
    grouping = [name for name in columns["grouping_columns"] if name not in periods]
    unusual = _unusual_row_numbers(inputs, profile)
    validation = _part_rows_of(inputs.study_folder, profile, rows, VALIDATION,
                               grouping, periods, unusual_rows=unusual)
    return validation, grouping, periods


def _segment_profile_of(target: str, grouping: list[str], period_columns: dict[str, str], n: int
                        ) -> ArtifactData:
    """Record the columns and discovery models Confirmation reuses to form Segments."""
    data: dict[str, object] = {"target": target, "grouping": grouping, "discovery_models": {}}
    title = f"The Grouping columns {target}'s Segments read"
    caption = ("The Grouping columns the naive Segments were formed on, which the last step "
               "reads to form them again.")
    if period_columns:
        data["period_columns"] = period_columns
        title = f"The Grouping and Period columns {target}'s Segments read"
        caption = ("The Grouping and Period columns that form the naive Segments. "
                   "The last step reads them again to re-form the Segments it checks.")
    return ArtifactData(id=artifact_id_of(SEGMENTS_PROFILE, target), kind="test result",
                        title=title, caption=caption, n=n, data=data)


def _interaction_segments_of(setup: dict[str, object], view: _View, found: list[Segment],
                             validation: _PartRows, best: str | None, level: float
                             ) -> ArtifactData | None:
    """Compare the best augmented fit with its plain fit in each Segment."""
    if best is None:
        return None
    plain = best.replace(f"({WITH_INTERACTIONS})", "(full)")
    table = interaction_misses_of(found, view.actual, view.predicted[plain],
                                  view.predicted[best], validation.units,
                                  seed=SEED, level=level)
    description = []
    for names in dict.fromkeys(tuple(item["columns"]) for item in setup["interactions"]):
        description.append(joined_as_list(list(names)))
    table["interaction_predictors"] = joined_as_list(description)
    table["interaction_groups"] = len(description)
    target = setup["target"]
    meaning = ""
    if view.yes_no:
        meaning = (" A miss is the absolute difference between the chance of yes "
                   "and the 0/1 answer.")
    return ArtifactData(
        id=artifact_id_of(INTERACTION_SEGMENTS, target, view.label), kind="table",
        title=f"Validation Segment misses with and without interactions for {target}",
        caption=(f"The same Validation rows scored by {plain} and {best}. "
                 "The interval compares the two median misses on paired Unit resamples. "
                 "A Lead marks a measured improvement and at least half of the Segment's "
                 f"excess over the overall median miss going away.{meaning}"),
        n=len(validation.positions), data=table)


def _rows_and_fits_again_of(inputs: StepInputs, profile: dict[str, object]) -> tuple[ModelRows,
                                                                           ModelFits]:
    """The Target's models fitted again from the models step's lists of Predictors and models
    added, at the run's confidence level; each quantile model, the slowest to fit, is
    rebuilt from the coefficients the models step fitted, which gives the same predictions,
    since a prediction reads only the coefficients."""
    setup = artifact_of(inputs.earlier["models"],
                        artifact_id_of(MODELS_PROFILE, profile["target"])).data
    saved = setup.get("features", [])
    level = intervals.confidence_of(inputs.run_file)
    network = _saved_network_of(inputs.study_folder, profile, setup, level)
    rows, fits = _rows_and_fits_of(
                             _replay_model_columns(inputs.study_folder, profile, setup,
                                                   level=level),
                             profile, setup["predictor_sets"],
                             setup["added"], level,
                             _quantile_coefficients_of(inputs.earlier["models"],
                                                       profile["target"],
                                                       setup["predictor_sets"]),
                             only=setup["only"], settings=setup["settings"],
                             fills=setup["fills"], generated=_generated_model_names(setup),
                             unpooled=_saved_feature_names(saved, "quantile bins"),
                             network=network)
    return rows, _keep_interaction_models(fits, setup)


def _models_fit_of(inputs: StepInputs, fits: ModelFits, target: str) -> int | None:
    """How many models the run fit for `target`, all but the baseline, in a run the Run
    file's suite.only narrowed; None in a run of every default."""
    setup = artifact_of(inputs.earlier["models"], artifact_id_of(MODELS_PROFILE, target)).data
    if setup["only"] is None:
        return None
    return len({fit.row for fit in fits.fits} - {BASELINE_ROW})


def _quantile_coefficients_of(models_result: StepResult, target: str,
                              sets: dict[str, list[str]]) -> dict[str, pd.DataFrame]:
    """Each quantile model's coefficients table that the models step made for `target`, by model
    name, on each list of Predictors `sets`; a model whose fit failed made none."""
    tables = {}
    for set_name in sets:
        for row in QUANTILE_ROWS:
            name = model_name_of(row, set_name)
            found = artifact_of(models_result,
                                artifact_id_of("table:coefficients", target, name),
                                missing_ok=True)
            if found is not None:
                tables[name] = found.data
    return tables


def _named_period_columns_of(study_folder: Path, profile: dict[str, object],
                            named: list[str]) -> dict[str, str]:
    """The Period set that supplies each named Period column for this Target."""
    if not named:
        return {}
    held = {}
    for derived in profile["derived_sets"]:
        if is_period_set(derived):
            index = read_column_index(study_folder / derived)
            held.update({entry["name"]: derived for entry in index["columns"]})
    return {name: held[name] for name in named if name in held}


def _part_rows_of(study_folder: Path, profile: dict[str, object], rows: ModelRows,
                  part: str, grouping: list[str], period_columns: dict[str, str], *,
                  unusual_rows: np.ndarray | None = None) -> _PartRows:
    """The complete rows of one part of the Split, with the columns the Segments read."""
    held = _dataset_columns_of(study_folder, profile)
    absent = [name for name in grouping if name not in held]
    if absent:
        refuse(f"The Run file's grouping columns name {', '.join(absent)}, which the Clean "
               f"dataset {profile['dataset']} doesn't hold. Name its columns in "
               "columns.grouping_columns.")
    positions = np.flatnonzero(rows.part == PARTS.index(part))
    date = profile["date_column"]
    names = [*profile["predictors"], *grouping]
    if date is not None:
        names.append(date)
    table = pd.DataFrame(_columns_at(study_folder, profile, names, positions))
    readers = {name: partial(_period_values_at, study_folder / derived, name, positions)
               for name, derived in period_columns.items()}
    units = positions
    if rows.units is not None:
        units = rows.units[positions]
    periods = None
    if date is not None:
        periods = table[date].to_numpy()
    unusual = None
    if unusual_rows is not None:
        unusual = unusual_segment_of(np.flatnonzero(np.isin(positions + 1, unusual_rows)))
    return _PartRows(table=table, positions=positions, units=units, periods=periods,
                     time_column=date, period_columns=readers, unusual=unusual)


def _unusual_row_numbers(inputs: StepInputs, profile: dict[str, object]) -> np.ndarray | None:
    """Read the saved scorer marks for the Target's Clean dataset."""
    step = inputs.earlier.get("unusual_rows_and_drift")
    if step is None:
        return None
    wanted = artifact_id_of(UNUSUAL_ROWS_ID, profile["dataset"])
    for item in step.artifacts:
        if item.id == wanted:
            return item.data["row number"].to_numpy()
    return None


def _period_values_at(folder: Path, name: str, positions: np.ndarray,
                      selected: np.ndarray | None) -> pd.Series:
    """Read the selected positions within a Split part, or the whole part when None."""
    if selected is not None:
        positions = positions[selected]
    return open_clean_dataset(folder, [name])[name].iloc[positions]


def _dataset_columns_of(study_folder: Path, profile: dict[str, object]) -> list[str]:
    """Every column of the Target's Clean dataset and its Derived sets."""
    names = []
    for folder in [profile["dataset"], *profile["derived_sets"]]:
        index = read_column_index(study_folder / folder)
        names += [entry["name"] for entry in index["columns"]]
    return names


def _views_of(rows: ModelRows, fits: ModelFits, positions: np.ndarray) -> list[_View]:
    """What a best model is chosen for, on the rows at `positions`: the whole Target, or for
    a Target of several classes each class against the rest. Every model is compared but the
    90th-percentile quantile regression."""
    predicted = _compared_predictions_of(fits, rows, positions)
    return _views_from_predictions_of(rows, positions, predicted)


def _compared_predictions_of(fits: ModelFits, rows: ModelRows,
                             positions: np.ndarray) -> dict[str, np.ndarray]:
    """Each compared model's predictions on these rows."""
    return {fit.name: predictions_of(fit, rows, positions) for fit in fits.fits
            if fit.row not in NOT_COMPARED_ROWS}


def _views_from_predictions_of(rows: ModelRows, positions: np.ndarray,
                               predicted: dict[str, np.ndarray]) -> list[_View]:
    """The ordinary or per-class views of predictions on a part."""
    actual = rows.values[positions]
    if rows.target_type not in CLASS_TYPES:
        return [_View(label="", actual=actual, predicted=predicted,
                      yes_no=rows.target_type not in NUMBER_TYPES)]
    return _class_views_of(rows, actual, predicted)


def _class_views_of(rows: ModelRows, actual: np.ndarray,
                    predicted: dict[str, np.ndarray]) -> list[_View]:
    """One view for each class of the Target against the rest, from each model's chances of
    every class."""
    views = []
    for code, name in enumerate(rows.classes):
        views.append(_View(label=name, actual=(actual == code).astype(np.float64),
                           predicted={model: chances[:, code]
                                      for model, chances in predicted.items()},
                           yes_no=True))
    return views


def _best_overall_of(scores: pd.DataFrame, view: _View) -> str:
    """The model chosen best overall on the Validation part, from the models step's scores, by
    `best_models_of`'s rule."""
    classes = scores["class"].fillna("").astype(str)
    tables = {}
    for name in view.predicted:
        scored = scores[(scores["model"] == name) & (classes == view.label)]
        tables[name] = scored.assign(segment="overall", ranked=True, note="")
    return str(best_models_of(tables, yes_no=view.yes_no)["best_model"].iloc[0])


def _found_segments_of(validation: _PartRows, view: _View, best: str,
                       profile: dict[str, object],
                       grouping: list[str]) -> tuple[list[Segment], Sample | None]:
    """The Segments of the Validation rows: the naive ones first, then the tree's and the
    scan's on the large misses of the model chosen best overall, then the clusters of the
    measured Predictors, with the sample they were found on."""
    is_large = large_misses_of(view.actual, view.predicted[best])
    columns = [name for name in dict.fromkeys([*profile["predictors"], *grouping])
               if name not in validation.period_columns]
    found = naive_segments_of(validation.table, grouping, validation.time_column,
                              period_columns=validation.period_columns)
    if validation.unusual is not None:
        found.append(validation.unusual)
    if columns:
        found += tree_segments_of(validation.table, columns, is_large, SEED)
        found += scan_segments_of(validation.table, columns, is_large, validation.units)
    measured = [name for name in profile["predictors"]
                if profile["types"][name] in MEASURE_TYPES]
    if not measured:
        return found, None
    clusters, sample = cluster_segments_of(validation.table, measured, SEED)
    return found + clusters, sample


def _segment_artifacts(target: str, view: _View, tables: dict[str, pd.DataFrame],
                       level: float) -> list[ArtifactData]:
    """Each model's Segment table, its intervals at confidence `level`, and the best model in
    each Segment."""
    whose = _whose_of(target, view.label)
    artifacts = []
    for name, table in tables.items():
        artifacts.append(_table_artifact(
                artifact_id_of("table:segments", target, view.label, name),
                f"Where {name} misses {whose}", table,
                f"{name}'s error measures in each Segment of the Validation "
                f"rows, with {intervals.level_text(level)} intervals resampling whole Units "
                f"(seed {SEED})."))
    best = best_models_of(tables, yes_no=view.yes_no)
    caution = winners_curse_sentence(next(iter(tables.values())))
    artifacts.append(_table_artifact(
            artifact_id_of("table:best-models", target, view.label),
            f"The best model of {whose} overall and in each Segment", best,
            " ".join(["The model chosen best overall and in each ranked "
            "Segment, on the Validation part.", caution]).strip()))
    return artifacts


def _leads_artifact(profile: dict[str, object], view: _View, leads: list[Lead],
                    part: str, models_fit: int | None) -> ArtifactData:
    """The Leads of the Target `profile` describes as a table, each with its sentence, for
    qualitative research; in a run suite.only narrowed, `models_fit` counts the models fit,
    which each sentence says its "every model" is."""
    target = str(profile["target"])
    units = str(profile["units"])
    rows = []
    for lead in leads:
        rows.append({"segment": lead.segment,
                     "sentence": lead_sentence_of(
                         lead, _in_units(lead.error_here, target, units, view.yes_no),
                         _in_units(lead.error_overall, target, units, view.yes_no),
                         models_fit=models_fit),
                     "error_here": lead.error_here, "error_overall": lead.error_overall,
                     "gap_closed_by_columns": lead.gap_closed_by_columns,
                     "not_passed": "; ".join(lead.not_passed),
                     "data_problems": " ".join(lead.data_problems)})
    whose = _whose_of(target, view.label)
    return _table_artifact(
            artifact_id_of("table:leads", target, view.label), f"Leads for {whose}",
            pd.DataFrame(rows, columns=LEAD_COLUMNS),
            f"Segments where every model misses {whose} by more than overall, found on "
            f"the {part} part, for qualitative research: each sentence names the checks "
            f"a Lead didn't pass. {GAP_CLOSED_WORDS}")


def _whose_of(target: str, label: str) -> str:
    """What a view predicts, for a sentence: the Target, or one class of it, "priority =
    High"."""
    if not label:
        return target
    return f"{target} = {label}"


def _in_units(value: float, target: str, units: str, yes_no: bool) -> str:
    """A miss written in the Target's `units`, as the Run file names them, such as "41.2
    dollars"; where it names none, by the Target's name, "41.2 in order_value's units"; for a
    yes/no Target, as a chance."""
    number = number_text(value)
    if yes_no:
        return f"{number} in chance of a yes"
    if units != "":
        return f"{number} {units}"
    return f"{number} in {target}'s units"


# --- Confirmation -----------------------------------------------------------------------------


def _confirmation_of(inputs: StepInputs, target: str) -> StepResult:
    """The chosen models scored once on the Confirmation part, the found and worst-looking
    Segments scored there again, and, with three years or more, the Leads."""
    profile = _profile_of(inputs.earlier, target)
    rows, fits = _rows_and_fits_again_of(inputs, profile)
    earlier = inputs.earlier["segments_and_leads"]
    chosen, boards = _confirmation_candidates_of(inputs, rows)
    persistence = profile["years_of_history"] >= YEARS_TO_TEST_PERSISTENCE
    scored = chosen
    if persistence:
        scored = [fit.name for fit in fits.fits if fit.row not in NOT_COMPARED_ROWS]
    held_out, scored, unavailable = _confirmation_scope(rows, scored)
    scores = confirmation_scores_of(fits.fits, scored, held_out, SEED, keep_ranking_draws=True)
    result = _confirmation_scores_result(target, held_out, scores, chosen, persistence,
                                          unavailable=unavailable)
    met = [{"chosen_fits": len(scored), "K": max(1, len(rows.classes))}]
    segment_profile = artifact_of(earlier, artifact_id_of(SEGMENTS_PROFILE, target)).data
    grouping = segment_profile["grouping"]
    period_columns = segment_profile.get("period_columns", {})
    discovery_models = segment_profile.get("discovery_models", {})
    unusual_rows = _unusual_row_numbers(inputs, profile)
    parts = (_part_rows_of(inputs.study_folder, profile, rows, VALIDATION, grouping,
                           period_columns, unusual_rows=unusual_rows),
             _part_rows_of(inputs.study_folder, profile, held_out, CONFIRMATION, grouping,
                           period_columns, unusual_rows=unusual_rows))
    validation_scores = artifact_of(inputs.earlier["models"],
                                     artifact_id_of("table:model-scores", target)).data
    later_views = {view.label: view for view in _later_views_of(rows, scores)}
    validation_predictions = _compared_predictions_of(fits, rows, parts[0].positions)
    segment_rules = {}
    no_positions = np.empty(0, dtype=np.intp)
    for view in _views_from_predictions_of(rows, parts[0].positions, validation_predictions):
        best = _best_overall_of(validation_scores, view)
        if best not in later_views[view.label].predicted:
            continue
        discovery = discovery_models.get(view.label, best)
        found, _ = _found_segments_of(parts[0], view, discovery, profile, grouping)
        segment_rules.update({segment.name: replace(segment, rows=no_positions)
                              for segment in found if segment.kind != "cluster"})
        segments_later = _segments_again(earlier, profile, parts, found,
                                         (view, later_views[view.label]), best, grouping,
                                         rows.level,
                                         _models_fit_of(inputs, fits, target))
        add_result(result, segments_later)
        met.append(segments_later.sizes)
        del found
    if not unavailable:
        reformable = _winner_reformed_segments_of(parts[1], segment_rules, grouping)
        result.artifacts.extend(_winner_artifacts_of(
            inputs, rows, scores, boards, validation_scores, validation_predictions, parts,
            reformable))
    return replace(result, sizes=gathered_sizes(met))


def _confirmation_scope(rows: ModelRows, scored: list[str]
                        ) -> tuple[ModelRows, list[str], bool]:
    """Keep the Validation choices. Omit a held-out score if no rows support it."""
    name = model_name_of(bayesian_network.MODEL, "full")
    if rows.graph_rows is None or name not in scored:
        return rows, scored, False
    shared = _shared_scoring_rows(rows, rows.graph_rows, CONFIRMATION)
    if shared is not None:
        return shared, scored, False
    return rows, [model for model in scored if model != name], True


def _confirmation_candidates_of(inputs: StepInputs, rows: ModelRows
                                ) -> tuple[list[str], list[pd.DataFrame]]:
    """Each leaderboard and the models selected overall or in a Segment."""
    labels = list(rows.classes) if rows.target_type in CLASS_TYPES else [""]
    chosen = []
    boards = []
    for label in labels:
        board = artifact_of(inputs.earlier["models"],
                            artifact_id_of("table:leaderboard", rows.target, label)).data
        best = artifact_of(inputs.earlier["segments_and_leads"],
                           artifact_id_of("table:best-models", rows.target, label)).data
        chosen.extend(board.loc[board["checked_on_confirmation"], "model"].to_list())
        chosen.extend(best["best_model"].to_list())
        boards.append(board)
    return list(dict.fromkeys(chosen)), boards


def _winner_artifacts_of(inputs: StepInputs, rows: ModelRows, scores: ModelScores,
                         boards: list[pd.DataFrame], validation_scores: pd.DataFrame,
                         validation: dict[str, np.ndarray],
                         parts: tuple[_PartRows, _PartRows], segments: Iterator[Segment]
                         ) -> list[ArtifactData]:
    """The three graph tables and the observed facts for Report warnings."""
    names = _mapped_model_names_of(scores, boards)
    model_profile = artifact_of(inputs.earlier["models"],
                                artifact_id_of(MODELS_PROFILE, rows.target)).data
    first = _scored_part_of(rows, parts[0], validation, names, _ranking_draws_of(model_profile))
    later = _scored_part_of(rows, parts[1], scores.predictions, names, scores.ranking_draws)
    winner, runner_up, confirmation_winner = _ranked_pair_of(
        rows, validation_scores, scores, boards, names)
    predictors = _lead_predictors_of(inputs, rows, winner)
    groups = _winner_groups_of(rows, parts[1], segments, predictors)
    checks = checks_of(first, later, target_type=rows.target_type, winner=winner,
                       runner_up=runner_up, groups=groups, level=rows.level, seed=SEED,
                       confirmation_winner=confirmation_winner)
    points = prediction_points_of(later, rows.target_type, checks.facts.distinct_predictions,
                                 calibration=scores.calibration, classes=rows.classes)
    tables = [("table:winner-lead", "Where the winning model leads", checks.lead),
              ("table:winner-stability", "How often the models rank first", checks.stability),
              ("table:winner-predictions", "Predicted against actual", points)]
    artifacts = [ArtifactData(id=artifact_id_of(prefix, rows.target), kind="table",
                              title=f"{title} for {rows.target}", data=table,
                              caption="The data drawn in the Data packet graph.",
                              n=len(later.actual)) for prefix, title, table in tables]
    artifacts.append(ArtifactData(
        id=artifact_id_of("test:winner-check-facts", rows.target), kind="test result",
        title="Observations from checking the winning model", data=asdict(checks.facts),
        caption="The Report compares these observations with the Run file's warning limits.",
        n=checks.facts.rows))
    return artifacts


def _mapped_model_names_of(scores: ModelScores, boards: list[pd.DataFrame]) -> set[str]:
    """The models each leaderboard chose for Confirmation and the plain fit."""
    names = set(scores.table.loc[scores.table["row"] == BASELINE_ROW, "model"])
    for board in boards:
        names.update(board.loc[board["checked_on_confirmation"], "model"])
    return names


def _saved_ranking_draws(scores: ModelScores, names: set[str]) -> dict[str, object]:
    """A small checkpoint of the mapped models' ranking keys, with missing keys as JSON null."""
    saved = {}
    for name, draws in scores.ranking_draws.items():
        if name in names:
            values = draws.astype(object)
            values[~np.isfinite(draws)] = None
            saved[name] = values.tolist()
    return saved


def _ranking_draws_of(profile: dict[str, object]) -> dict[str, np.ndarray] | None:
    """Read draw scores from a Models checkpoint, with no saved draws in earlier runs."""
    if "ranking_draws" not in profile:
        return None
    return {name: np.asarray(values, dtype=float).reshape(-1, 2)
            for name, values in profile["ranking_draws"].items()}


def _scored_part_of(rows: ModelRows, part: _PartRows, predictions: dict[str, np.ndarray],
                    names: set[str], ranking_draws: dict[str, np.ndarray] | None
                    ) -> PartPredictions:
    """The complete rows, predictions and weights used for scores on one part."""
    weights = None if rows.weights is None else rows.weights[part.positions]
    if ranking_draws is not None:
        ranking_draws = {name: draws for name, draws in ranking_draws.items() if name in names}
    return PartPredictions(actual=rows.values[part.positions], units=part.units,
                           weights=weights, ranking_draws=ranking_draws,
                           predictions={name: values for name, values in predictions.items()
                                        if name in names})


def _ranked_pair_of(rows: ModelRows, validation: pd.DataFrame, scores: ModelScores,
                    boards: list[pd.DataFrame],
                    names: set[str]) -> tuple[str, str, str]:
    """The usual Validation comparison pair and the first model by the same held-out rule.

    For a Target with several classes, the usual leaderboard has no single whole-Target
    winner. The checks choose their comparison pair from whole-Target log loss.
    """
    if rows.target_type in CLASS_TYPES:
        ordered = _whole_target_order_of(validation, names)
        later = _whole_target_order_of(scores.table, names)
        return ordered[0], ordered[1] if len(ordered) > 1 else "", later[0]
    board = boards[0]
    ordered = board.loc[board["model"].isin(names), "model"].to_list()
    ordered += sorted(names - set(ordered))
    later = scores.table[scores.table["model"].isin(names)].assign(family="")
    held_out = leaderboard_of(later, size=len(names),
                              yes_no=rows.target_type not in NUMBER_TYPES)
    runner_up = ordered[1] if len(ordered) > 1 else ""
    return ordered[0], runner_up, str(held_out["model"].iloc[0])


def _whole_target_order_of(table: pd.DataFrame, names: set[str]) -> list[str]:
    """The mapped models in order of whole-Target log loss, with scored order breaking ties."""
    scored = table[table["model"].isin(names)].drop_duplicates("model")
    return scored.sort_values("log_loss", kind="stable")["model"].to_list()


def _lead_predictors_of(inputs: StepInputs, rows: ModelRows, winner: str) -> list[str]:
    """Up to five Predictors from the winner's importance table, or its fitted list."""
    card = artifact_of(inputs.earlier["models"], card_id_of(rows.target, winner),
                       missing_ok=True)
    if card is None or not card.data["predictors"]:
        return rows.predictor_sets["full"][:MOST_LEAD_PREDICTORS]
    importances = card.data.get("importances", {}).get("table", [])
    finite = [item for item in importances if isinstance(item["predictor"], str)
              and item["importance"] is not None and math.isfinite(item["importance"])]
    chosen = [item["predictor"] for item in
              sorted(finite, key=lambda item: -item["importance"])]
    chosen += [item["name"] for item in card.data["predictors"]]
    return list(dict.fromkeys(chosen))[:MOST_LEAD_PREDICTORS]


def _winner_groups_of(rows: ModelRows, later: _PartRows, segments: Iterator[Segment],
                      predictors: list[str]) -> Iterator[tuple[str, str, np.ndarray]]:
    """The top Predictor bins, re-formed Segments and calendar periods."""
    for name in predictors:
        yield from _lead_predictor_groups(rows, later.positions, name)
    for segment in segments:
        yield "Segment", segment.name, segment.positions
    periods = naive_segments_of(later.table, [], None, period_columns=later.period_columns)
    if later.time_column is not None:
        periods += naive_segments_of(later.table, [later.time_column], None)
    for period in periods:
        yield "Period", period.name, period.positions


def _lead_predictor_groups(rows: ModelRows, positions: np.ndarray,
                           name: str) -> Iterator[tuple[str, str, np.ndarray]]:
    """Quintile bins for a measure and the fitted levels for a category."""
    values = rows.predictors[name][positions]
    if name in rows.levels:
        labels = rows.levels[name]
        codes = values.astype(int)
    else:
        probabilities = np.linspace(0.0, 1.0, LEAD_PREDICTOR_BINS + 1)
        edges = np.unique(exact_quantiles(values, probabilities))
        codes = np.searchsorted(edges[1:-1], values, side="right")
        labels = [f"{number_text(low)} to {number_text(high)}"
                  for low, high in zip(edges, edges[1:])]
        if not labels:
            labels = [number_text(edges[0])]
    ordered = np.argsort(codes, kind="stable")
    counts = np.bincount(codes, minlength=len(labels))
    stops = np.cumsum(counts)
    for label, count, stop in zip(labels, counts, stops):
        if count:
            yield name, label, ordered[stop - count:stop]


def _later_views_of(rows: ModelRows, scores: ModelScores) -> list[_View]:
    """`_views_of` on the Confirmation part, from the models scored there."""
    actual = rows.values[scores.positions]
    if rows.target_type not in CLASS_TYPES:
        return [_View(label="", actual=actual, predicted=scores.predictions,
                      yes_no=rows.target_type not in NUMBER_TYPES)]
    return _class_views_of(rows, actual, scores.predictions)


def _confirmation_scores_result(target: str, rows: ModelRows, scores: ModelScores,
                                chosen: list[str], every_model: bool, *,
                                unavailable: bool = False) -> StepResult:
    """The Confirmation part's scores as an Artifact, its calibration curves, its confusion
    matrices or error distributions, and a claim for each chosen model, marked as checked on
    the Confirmation part: exploratory, never primary, since the run chose the model itself.
    `every_model` says every compared model was scored, for the Leads' persistence."""
    scores_id = artifact_id_of("table:confirmation-scores", target)
    checked = [name for name in chosen if name in scores.predictions]
    scoring = f"The models checked from the Validation part ({', '.join(checked)}): each "
    scoring += (
                 "leaderboard's winner and the best of each other family in its top slots, "
                 "and the best model of each Segment, scored together on the Confirmation "
                 "part, on one set of resamples, with the baseline for their skill and "
                 f"{intervals.level_text(rows.level)} intervals resampling whole Units (seed "
                 f"{SEED}).")
    if not checked:
        scoring = "The baseline was scored on the Confirmation part."
    sentences = [scoring, complete_rows_sentence(rows), _filled_n_sentence_of(rows, scores),
                 _weights_sentence_of(rows), OPENINGS_SENTENCE]
    if unavailable:
        sentences.append("The Bayesian network shares no complete Confirmation rows with the "
                         "other models, so its Confirmation score is unavailable.")
    elif every_model:
        sentences.append("Every compared model is scored here, since three years of history "
                         "let the Confirmation part test whether each Lead's gap persisted.")
    caption = " ".join(sentence for sentence in sentences if sentence)
    result = StepResult(artifacts=[_table_artifact(
            scores_id, f"{target}'s chosen models on the "
            "Confirmation part", scores.table, caption)])
    result.artifacts.extend(_score_details_of(rows, scores))
    for name, curve in scores.calibration.items():
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:confirmation-calibration", target, name),
                f"Calibration of {name} on the Confirmation part",
                curve, "Each band of predicted chances against the "
                "share of yes in it, on the Confirmation part."))
    for row in scores.table.to_dict("records"):
        if row["model"] in chosen:
            result.claims.append(_confirmation_claim(target, row, scores_id, rows.level))
    return result


def _confirmation_claim(target: str, row: dict[str, object], scores_id: str,
                        level: float) -> Claim:
    """A chosen model's score on the Confirmation part, its interval at confidence `level`, as
    an exploratory claim marked as checked there: the run chose the model on the Validation
    part, so its score is never primary. A step can't know how many times the run has opened
    that part, which the runner counts: explore's Report says it beside the claim."""
    measure = "median_error"
    if "auc" in row and json_number_of(row["auc"]) is not None:
        measure = "auc"
    whose = _whose_of(target, row["class"])
    text = (f"On the Confirmation part, {row['model']} predicts {whose} with "
            f"{measure.replace('_', ' ')} {number_text(row[measure])} "
            f"({intervals.level_text(level)} interval "
            f"{number_text(row[f'{measure}_low'])} to {number_text(row[f'{measure}_high'])}) "
            f"over {count_of(int(row['rows']), 'row')}, and skill against the baseline model "
            f"{number_text(row['skill_against_baseline'])} (0 is no better than the baseline, "
            "1 is no miss at all).")
    return Claim(text=text, n=int(row["rows"]), primary=False, checked_on_confirmation=True,
                 citations=[scores_id],
                 target=target, estimate=json_number_of(row[measure]),
                 interval=_interval_of(row[f"{measure}_low"], row[f"{measure}_high"]),
                 guide_entries=list(CONFIRMATION_ENTRIES))


def _segments_again(earlier: StepResult, profile: dict[str, object],
                    parts: tuple[_PartRows, _PartRows], found: list[Segment],
                    views: tuple[_View, _View], best: str,
                    grouping: list[str],
                    level: float, models_fit: int | None) -> StepResult:
    """The ranked Segments found by the tree or scan, any ranked unusual rows and the worst one,
    re-formed on the Confirmation part and scored there with the best overall model; with
    three years of history, the Leads, their persistence tested there, each sentence saying
    `models_fit` where suite.only narrowed the run. Each interval and test is at confidence
    `level`."""
    view, later = views
    target = profile["target"]
    tables = {name: artifact_of(earlier, artifact_id_of("table:segments", target, view.label,
                                                        name)).data
              for name in view.predicted}
    best_table = tables[best]
    later_kinds = best_table["kind"].isin(["tree", "scan", "unusual"])
    picked = best_table[best_table["ranked"] & (later_kinds | best_table["worst_looking"])]
    reformed = _reformed_segments_of(found, set(picked["segment"]), parts, grouping)
    scored = segment_table_of(reformed, later.actual, later.predicted[best], parts[1].units,
                              parts[1].periods, yes_no=view.yes_no, seed=SEED, level=level,
                              part="Confirmation")
    reformed_names = {segment.name for segment in reformed}
    not_reformed = [str(name) for name in picked["segment"] if name not in reformed_names]
    table_id = artifact_id_of("table:segments-confirmation", target, view.label)
    result = StepResult(sizes=segment_sizes_of(reformed, 0), artifacts=[_table_artifact(
            table_id,
            f"The found Segments of {target}, scored again on the Confirmation part", scored,
            " ".join(sentence for sentence in [
                "The ranked Segments the tree and scan found on Validation, any ranked "
                "unusual rows and the worst-looking Segment, re-formed on Confirmation "
                "by the same "
                f"rule and scored there with {best}, the best model overall: a found "
                "Segment's gap tends to shrink on fresh rows.",
                _not_reformed_sentence(len(picked), not_reformed)] if sentence))])
    add_result(result, segment_tests_of(scored, table_id, target, best, "Confirmation"))
    if (profile["years_of_history"] < YEARS_TO_TEST_PERSISTENCE
            or not view.predicted.keys() <= later.predicted.keys()):
        return result
    add_result(result, _persisting_leads(found, tables, parts, views, best, profile, grouping,
                                         level, models_fit))
    return result


def _not_reformed_sentence(picked: int, not_reformed: list[str]) -> str:
    """What the Confirmation part's Segment table leaves out, and why: no Segment to score
    again, or those picked that hold no row of that part (a month it doesn't hold)."""
    if picked == 0:
        return ("No Segment the tree or the scan found is ranked, and none is worst-looking, "
                "so only the overall row is scored here.")
    if not not_reformed:
        return ""
    return (f"These Segments hold no row of the Confirmation part (such as a month it doesn't "
            f"cover), so they aren't scored there: {joined_as_list(not_reformed)}.")


def _persisting_leads(found: list[Segment], tables: dict[str, pd.DataFrame],
                      parts: tuple[_PartRows, _PartRows], views: tuple[_View, _View],
                      best: str, profile: dict[str, object], grouping: list[str],
                      level: float, models_fit: int | None) -> StepResult:
    """The Leads among the Segments that can be re-formed on the Confirmation part, the
    latest year, where their persistence is tested at confidence `level`; `models_fit` as
    `_leads_artifact` takes it."""
    view, later = views
    every_name = {segment.name for segment in found}
    reformable = _reformed_segments_of(found, every_name, parts, grouping)
    names = {segment.name for segment in reformable} | {"overall"}
    kept = [segment for segment in found if segment.name in names]
    shown = {model: table[table["segment"].isin(names)] for model, table in tables.items()}
    later_tables = {model: segment_table_of(reformable, later.actual, predicted,
                                            parts[1].units, parts[1].periods,
                                            yes_no=view.yes_no, seed=SEED, level=level,
                                            part="Confirmation")
                    for model, predicted in later.predicted.items() if model in tables}
    leads = leads_of(kept, shown, parts[0].table, view.actual, view.predicted[best],
                     parts[0].units, profile["predictors"],
                     years_of_history=profile["years_of_history"], later_tables=later_tables,
                     seed=SEED, level=level)
    return StepResult(artifacts=[_leads_artifact(profile, view, leads,
                                                 "Validation, and tested on the Confirmation",
                                                 models_fit)])


def _reformed_segments_of(found: list[Segment], names: set[str],
                          parts: tuple[_PartRows, _PartRows],
                          grouping: list[str]) -> list[Segment]:
    """Each Segment of `found` named in `names` re-formed on the Confirmation part's rows, as
    a Segment of those rows by the same name: a naive Segment of a Grouping column's value,
    or of a value in a month, and a tree's or scan's Segment by its rule
    (`segments.rows_meeting`), a measured Predictor's range or category values. A cluster
    can't be, and a Segment that holds no row of the Confirmation part (a month it doesn't
    hold) isn't."""
    if not names:
        return []
    later = parts[1]
    naive = {segment.name: segment for segment in naive_segments_of(
        later.table, grouping, later.time_column, period_columns=later.period_columns)}
    reformed = []
    seen = set()
    for segment in found:
        if segment.name not in names or segment.name in seen:
            continue
        seen.add(segment.name)
        if segment.kind == "naive" and segment.name in naive:
            reformed.append(naive[segment.name])
        else:
            found_again = _segment_from_rule(segment, later)
            if found_again is not None:
                reformed.append(found_again)
    return reformed


def _segment_from_rule(segment: Segment, later: _PartRows) -> Segment | None:
    """Re-form a tree, scan or unusual-row Segment on Confirmation."""
    if segment.kind == "unusual":
        return later.unusual
    if segment.kind not in ("tree", "scan"):
        return None
    positions = rows_meeting(later.table, segment.conditions)
    if len(positions) == 0:
        return None
    return replace(segment, rows=positions)


def _winner_reformed_segments_of(later: _PartRows, rules: dict[str, Segment],
                                 grouping: list[str]) -> Iterator[Segment]:
    """Re-form overlapping rules separately, keeping only one naive grouping's rows at once."""
    for column in grouping:
        for segment in naive_segments_of(later.table, [column], later.time_column):
            if segment.name in rules:
                yield segment
    for segment in rules.values():
        found_again = _segment_from_rule(segment, later)
        if found_again is not None:
            yield found_again
