"""explore's steps, in the order its Workflow (`workflows`) lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

**What flows from step to step.** Every step but the three Decisions (the Run plan, the
pruning and the models) runs once for each Target (the runner's pieces), and each loops over
the Targets it is given, so a Decision step, given every Target, is the same code.

1. `run_plan_proposal`: the Run plan (`run_plan.run_plan_result`); no later step runs before
   its Decision.
2. `clean_dataset_and_objective` finds, for each Target, the Clean dataset that holds it and
   its Predictors, and writes what the later steps read about it in its
   `profile:explore-<target>` Artifact: the dataset, each column's type, the Unit key and the
   date prepare's Split used, the transforms prepare made, the top levels prepare's Decisions
   kept, and the years of history. The Target's spread in the Training and Validation parts
   is shown, its balance across them once the Target is known.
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

**Rows.** The steps before `confirmation` only read the Training and Validation parts.
`confirmation` opens the Confirmation part once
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

import math
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .associations import association_matrix
from .cache import exact_quantiles, read_column_index
from .charts_distributions import left_out_sentence
from .charts_winner import prediction_points_of
from .clean_dataset import PART_COLUMN, PARTS, open_clean_dataset
from .collinearity import condition_indices, pruning_proposals, vif_table
from .leads import GAP_CLOSED_WORDS, Lead, lead_sentence_of, leads_of
from .lineage import decision_in, lineage_of, raw_columns_of, read_lineage
from .missing_data import (
    FILL_PROPOSAL_PREFIX,
    MissingDifference,
    fill_costs_of,
    fill_proposal_of,
    filled_n_text,
    missing_difference_sentence,
    missing_differences,
)
from .model_cards import card_id_of, model_card_of
from .paths import RUN_FILE
from .records import ArtifactData, Claim, LedgerEntry, LineageEntry, ModelToWrite, Proposal
from .records import Sample
from .records import StepInputs, StepResult
from .refusals import refuse
from .run_file import FILLS, read_run_file, suite_add_name_problems, target_units_of
from .run_plan import (
    BASELINE_ROW,
    BEST,
    LEAVE_OUT_PREFIX,
    add_result,
    best_of_latest_run,
    column_types_of,
    is_period_set,
    run_plan_result,
    unit_keys_of,
)
from .run_summary import gathered_sizes, model_sizes_of, segment_sizes_of, weeks_of
from .segments import (
    PeriodReader,
    Segment,
    best_models_of,
    cluster_segments_of,
    large_misses_of,
    leaderboard_of,
    leaderboard_slots_of,
    ranking_measures_of,
    ranking_rule_of,
    naive_segments_of,
    scan_segments_of,
    rows_meeting,
    segment_table_of,
    segment_tests_of,
    tree_segments_of,
    winners_curse_sentence,
)
from .steps_prepare import LEFT_OUT_COLUMN, WEIGHT_COLUMN, _kept_change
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
    MODEL_PROPOSAL_PREFIX,
    MODELS,
    NUMBER_TYPES,
    QUANTILE_ROWS,
    TARGET_TYPES,
    ModelFits,
    ModelRows,
    ModelScores,
    complete_rows_sentence,
    confirmation_scores_of,
    elastic_net_inference_of,
    fill_lineage_of,
    fill_training_rows_of,
    fills_table_of,
    fitted_models_of,
    model_checks_of,
    model_name_of,
    model_proposals_of,
    model_row,
    model_rows_of,
    pooling_lineage_of,
    predictions_of,
    rows_for,
    validation_scores_of,
)
from .suite_tests import STANDARD_TESTS, TESTS, Outcome, grid_of, two_way_anova
from .suite_transforms import numbers_of
from .text import number_text
from .winner_checks import PartPredictions, checks_of
from .wording import count_of, joined_as_list, sample_size_text

# The seed of every sample, bootstrap and model fit explore makes, stated with each.
SEED = 41
STEP_TWO = "clean_dataset_and_objective"
PRUNING_STEP = "collinearity_and_pruning"
OPTIONAL_MODEL_PROPOSAL_PREFIXES = (MODEL_PROPOSAL_PREFIX, FILL_PROPOSAL_PREFIX)
# A Target's profile, which step 2 writes and every later step reads.
PROFILE = "profile:explore"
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
    Target's spread in the Training and Validation parts."""
    clean_datasets = inputs.run_file["inputs"]["clean_datasets"]
    if len(clean_datasets) == 0:
        refuse("This explore run names no Clean dataset, so there is nothing to read. Name "
               'one in the Run file\'s inputs.clean_datasets, such as "clean-orders-1", and '
               "call run.go() again.")
    result = StepResult()
    for target in _targets_of(inputs):
        profile = _profile_of_target(inputs, target)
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
    return result


def distributions(inputs: StepInputs) -> StepResult:
    """Each Predictor's whole distribution, with fits before and after its transform."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    return _for_each_target(inputs, _distributions_of)


def unusual_rows_and_drift(inputs: StepInputs) -> StepResult:
    """Run the unusual rows and drift step."""
    return StepResult()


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
    """The Targets this call of a step reads: one for a piece, every one for a Decision
    step."""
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
        types, derived = _column_types_of(inputs.study_folder, dataset, named["derived_sets"])
        if all(name in types for name in names):
            _check_types(target, predictors, types)
            profile = _profile_of_dataset(inputs.study_folder, dataset, derived, target,
                                          predictors, types)
            profile["units"] = target_units_of(inputs.run_file["objective"]).get(target, "")
            return profile
    refuse(f"No Clean dataset named in the Run file holds {target} and every Predictor offered "
           f"for it ({', '.join(predictors)}). Check their names against the Clean dataset's "
           "columns, or name the Clean dataset that holds them in inputs.clean_datasets.")


def _column_types_of(study_folder: Path, dataset: str,
                     derived_sets: list[str]) -> tuple[dict[str, str], list[str]]:
    """Each column's type in the Clean dataset `dataset` and the Derived sets named that were
    made from it, and the names of those Derived sets."""
    types = column_types_of(read_column_index(study_folder / dataset))
    derived = []
    for name in derived_sets:
        index = read_column_index(study_folder / name)
        if index.get("clean_dataset") == dataset:
            derived.append(name)
            types.update(column_types_of(index))
    return types, derived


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
    date_column = _date_column_of(prepare_run_file, types)
    names = [target, *predictors]
    transforms = _transforms_of(lineage, names)
    parts = pd.Series(columns[PART_COLUMN]).value_counts()
    return {"target": target, "dataset": dataset, "derived_sets": derived,
            "target_type": types[target], "predictors": predictors,
            "types": {name: types[name] for name in [*names, *transforms] if name in types},
            "unit_key": unit_key, "date_column": date_column,
            "years_of_history": _years_of(columns, date_column),
            "transforms": {name: other for name, other in transforms.items()
                           if other in types},
            "transform_changes": _transform_changes_of(prepare_run_file, lineage),
            "top_levels": _top_levels_of(prepare_run_file, predictors),
            "raw_columns": {name: _raw_columns_of(lineage, name) for name in names},
            "rows": len(columns[PART_COLUMN]),
            "rows_by_part": {part: int(parts.get(part, 0))
                             for part in (TRAINING, VALIDATION, CONFIRMATION)}}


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
        reads = set(model_row(name).target_types)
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
    rows, fits = _rows_and_fits_of(columns, profile, sets, added,
                                   intervals.confidence_of(inputs.run_file), only=chosen,
                                   settings=settings, fills=fills)
    scores = validation_scores_of(fits.fits, rows, SEED, keep_ranking_draws=True)
    leaderboards = _leaderboard_artifacts(leaderboard_slots_of(inputs.run_file), rows, scores)
    mapped = _mapped_model_names_of(scores, [artifact.data for artifact in leaderboards])
    result = StepResult(lineage_entries=entries, sizes=model_sizes_of(rows, fits.fits))
    result.artifacts.append(ArtifactData(
        id=artifact_id_of(MODELS_PROFILE, target), kind="test result",
        title=f"The models of {target}: their Predictors and the models added",
        caption=("The lists of Predictors the models read, the models added beyond those "
                 "a default run fits, the models the Run file's suite.only chose (empty "
                 "where it chose every default), the earlier run it took the best from, if "
                 "any, the column of weights their overall scores read, if any, the "
                 "Run file's suite.settings the fits read, and the fills of their missing "
                 "values. The later steps read this to fit the same models again and "
                 "check their ranking using the saved scores from Validation resamples."),
        n=int((rows.part >= 0).sum()),
        data={"target": target, "predictor_sets": sets, "added": added, "only": chosen,
              "best_from": best_from, "weights": _weight_column_of(rows),
              "settings": settings, "fills": fills,
              "ranking_draws": _saved_ranking_draws(scores, mapped)}))
    result.artifacts.append(_model_score_table_of(target, rows, scores, sets))
    result.artifacts.extend(_score_details_of(rows, scores))
    result.artifacts.extend(leaderboards)
    add_result(result, _model_details_of(inputs.run_file, rows, fits, scores))
    add_result(result, _fills_result(rows, fill_proposal, filled_by))
    result.artifacts.extend(_model_cards_of(inputs.study_folder, profile, rows, fits, chosen,
                                            result.lineage_entries))
    result.study_items.extend(ModelToWrite(target=target, fit=fit) for fit in fits.fits)
    return result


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


def _model_cards_of(study_folder: Path, profile: dict[str, object], rows: ModelRows,
                    fits: ModelFits, chosen: list[str] | None,
                    entries: list[LineageEntry]) -> list[ArtifactData]:
    """Each fitted model's Model card (`model_cards.model_card_of`): each Predictor with its
    Lineage, in words, from the Clean dataset's entries and this step's (`entries`), and its
    transform's kept change; each saying whether `suite.only`'s list for the Target, `chosen`
    (None where it chose every default), chose the model."""
    lineage = [*read_lineage(study_folder / str(profile["dataset"]))[0], *entries]
    steps = {}
    for name in _every_predictor_in(rows.predictor_sets):
        steps[name] = [entry.reason for entry in lineage_of(lineage, name)]
    return [model_card_of(fit, rows, chosen_by_only=chosen is not None and fit.row in chosen,
                          lineage=steps, transforms=profile["transform_changes"])
            for fit in fits.fits]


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
    names = [row.name for row in MODELS]
    added = [name for name in run_file["suite"]["add"] if name in names]
    prefix = f"{MODEL_PROPOSAL_PREFIX}{target}:"
    for proposal_id, decision in run_file["decisions"].items():
        if proposal_id.startswith(prefix) and decision["answer"] == "accept" and not (
                decision["stale"]):
            added.append(proposal_id.removeprefix(prefix))
    return list(dict.fromkeys(added))


def _rows_and_fits_of(columns: dict[str, pd.Series], profile: dict[str, object],
                      sets: dict[str, list[str]], added: list[str], level: float,
                      quantile_coefficients: dict[str, pd.DataFrame] | None = None, *,
                      only: list[str] | None = None, settings: dict[str, object],
                      fills: dict[str, str]) -> tuple[ModelRows, ModelFits]:
    """The rows the Target's models read from `columns` (`_model_columns_of`), every
    part's, their missing values filled as `fills` says, with the rows the Split left out
    (`split_left_out`, where the Clean dataset has it) taken out and counted apart, each
    row's stratum weight (`split_stratum_weight`, where it has it) weighting every overall
    score, and the models fitted on them: the same each time, given the same lists. Where
    `quantile_coefficients` is given, each quantile model is rebuilt from its table there, not
    fitted again. Every interval on the rows is at confidence `level`. Where `only` lists the
    models suite.only chose, only those, the models `added` and the baseline are kept. Each
    fit reads its settings from `settings`, the Run file's `suite.settings`."""
    rows = _model_rows_from(columns, profile, sets, level, settings, fills, seed=SEED)
    if only is None:
        return rows, fitted_models_of(rows, added, quantile_coefficients)
    fits = fitted_models_of(rows, list(dict.fromkeys([*added, *only])), quantile_coefficients)
    return rows, _kept_fits(fits, {BASELINE_ROW, *added, *only}, rows.target_type)


def _model_rows_from(columns: dict[str, pd.Series], profile: dict[str, object],
                     sets: dict[str, list[str]], level: float, settings: dict[str, object],
                     fills: dict[str, str], *, seed: int) -> ModelRows:
    """Build the same model rows for the original fit and a later exact refit."""
    left_out_column = _left_out_column_of(columns)
    weight_column = None
    if WEIGHT_COLUMN in columns:
        weight_column = WEIGHT_COLUMN
    return model_rows_of(columns, profile["target"], profile["target_type"], sets,
                         unit_key=profile["unit_key"], seed=seed, level=level,
                         left_out=left_out_column, weights=weight_column, settings=settings,
                         fills=fills)


def _model_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float) -> ModelRows:
    """The rows and original Predictor sets and settings of a saved model."""
    sets = setup["predictor_sets"]
    columns = _model_columns_of(study_folder, profile, sets)
    return _model_rows_from(columns, profile, sets, level, setup["settings"], setup["fills"],
                            seed=seed)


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
    if len(rows.pooled):
        pooled_id = artifact_id_of("table:pooled-levels", target)
        result.artifacts.append(_table_artifact(
                pooled_id, f"Levels pooled for {target}'s models",
                rows.pooled, "Rare levels read as one for the models "
                "alone; the Clean dataset keeps every level."))
        result.lineage_entries.extend(pooling_lineage_of(rows, pooled_id))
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


def _segments_of(inputs: StepInputs, target: str) -> StepResult:
    """One Target's Segments, every compared model's Segment table, the best model in each,
    and, with under three years of history, its Leads."""
    profile = _profile_of(inputs.earlier, target)
    rows, fits = _rows_and_fits_again_of(inputs, profile)
    columns = inputs.run_file["columns"]
    period_columns = _named_period_columns_of(inputs.study_folder, profile,
                                             columns["period_columns"])
    grouping = [name for name in columns["grouping_columns"] if name not in period_columns]
    validation = _part_rows_of(inputs.study_folder, profile, rows, VALIDATION, grouping,
                               period_columns)
    scores = artifact_of(inputs.earlier["models"],
                         artifact_id_of("table:model-scores", target)).data
    segment_profile: dict[str, object] = {"target": target, "grouping": grouping}
    title = f"The Grouping columns {target}'s Segments read"
    caption = ("The Grouping columns the naive Segments were formed on, which the last step "
               "reads to form them again.")
    if period_columns:
        segment_profile["period_columns"] = period_columns
        title = f"The Grouping and Period columns {target}'s Segments read"
        caption = ("The Grouping and Period columns that form the naive Segments. "
                   "The last step reads them again to re-form the Segments it checks.")
    result = StepResult(artifacts=[ArtifactData(
        id=artifact_id_of(SEGMENTS_PROFILE, target), kind="test result",
        title=title, caption=caption, n=len(validation.positions), data=segment_profile)])
    met = [{"K": max(1, len(rows.classes))}]
    for view in _views_of(rows, fits, validation.positions):
        best = _best_overall_of(scores, view)
        found, sample = _found_segments_of(validation, view, best, profile, grouping)
        if sample is not None:
            result.samples.append(sample)
        met.append(segment_sizes_of(found, len(view.predicted)))
        tables = {name: segment_table_of(found, view.actual, predicted, validation.units,
                                         validation.periods, yes_no=view.yes_no, seed=SEED,
                                         level=rows.level)
                  for name, predicted in view.predicted.items()}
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


def _rows_and_fits_again_of(inputs: StepInputs, profile: dict[str, object]) -> tuple[ModelRows,
                                                                           ModelFits]:
    """The Target's models fitted again from the models step's lists of Predictors and models
    added, at the run's confidence level; each quantile model, the slowest to fit, is
    rebuilt from the coefficients the models step fitted, which gives the same predictions,
    since a prediction reads only the coefficients."""
    setup = artifact_of(inputs.earlier["models"],
                        artifact_id_of(MODELS_PROFILE, profile["target"])).data
    return _rows_and_fits_of(_model_columns_of(inputs.study_folder, profile,
                                               setup["predictor_sets"]),
                             profile, setup["predictor_sets"],
                             setup["added"], intervals.confidence_of(inputs.run_file),
                             _quantile_coefficients_of(inputs.earlier["models"],
                                                       profile["target"],
                                                       setup["predictor_sets"]),
                             only=setup["only"], settings=setup["settings"],
                             fills=setup["fills"])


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
                  part: str, grouping: list[str], period_columns: dict[str, str]) -> _PartRows:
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
    return _PartRows(table=table, positions=positions, units=units, periods=periods,
                     time_column=date, period_columns=readers)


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
    scores = confirmation_scores_of(fits.fits, scored, rows, SEED, keep_ranking_draws=True)
    result = _confirmation_scores_result(target, rows, scores, chosen, persistence)
    met = [{"chosen_fits": len(scored), "K": max(1, len(rows.classes))}]
    segment_profile = artifact_of(earlier, artifact_id_of(SEGMENTS_PROFILE, target)).data
    grouping = segment_profile["grouping"]
    period_columns = segment_profile.get("period_columns", {})
    parts = (_part_rows_of(inputs.study_folder, profile, rows, VALIDATION, grouping,
                           period_columns),
             _part_rows_of(inputs.study_folder, profile, rows, CONFIRMATION, grouping,
                           period_columns))
    validation_scores = artifact_of(inputs.earlier["models"],
                                     artifact_id_of("table:model-scores", target)).data
    later_views = {view.label: view for view in _later_views_of(rows, scores)}
    validation_predictions = _compared_predictions_of(fits, rows, parts[0].positions)
    segment_rules = {}
    no_positions = np.empty(0, dtype=np.intp)
    for view in _views_from_predictions_of(rows, parts[0].positions, validation_predictions):
        best = _best_overall_of(validation_scores, view)
        found, _ = _found_segments_of(parts[0], view, best, profile, grouping)
        segment_rules.update({segment.name: replace(segment, rows=no_positions)
                              for segment in found if segment.kind != "cluster"})
        segments_later = _segments_again(earlier, profile, parts, found,
                                         (view, later_views[view.label]), best, grouping,
                                         rows.level,
                                         _models_fit_of(inputs, fits, target))
        add_result(result, segments_later)
        met.append(segments_later.sizes)
        del found
    reformable = _winner_reformed_segments_of(parts[1], segment_rules, grouping)
    result.artifacts.extend(_winner_artifacts_of(
        inputs, rows, scores, boards, validation_scores, validation_predictions, parts,
        reformable))
    return replace(result, sizes=gathered_sizes(met))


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
    finite = [item for item in importances
              if item["importance"] is not None and math.isfinite(item["importance"])]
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
                                chosen: list[str], every_model: bool) -> StepResult:
    """The Confirmation part's scores as an Artifact, its calibration curves, its confusion
    matrices or error distributions, and a claim for each chosen model, marked as checked on
    the Confirmation part: exploratory, never primary, since the run chose the model itself.
    `every_model` says every compared model was scored, for the Leads' persistence."""
    scores_id = artifact_id_of("table:confirmation-scores", target)
    sentences = [f"The models checked from the Validation part ({', '.join(chosen)}): each "
                 "leaderboard's winner and the best of each other family in its top slots, "
                 "and the best model of each Segment, scored together on the Confirmation "
                 "part, on one set of resamples, with the baseline for their skill and "
                 f"{intervals.level_text(rows.level)} intervals resampling whole Units (seed "
                 f"{SEED}).",
                 complete_rows_sentence(rows), _filled_n_sentence_of(rows, scores),
                 _weights_sentence_of(rows), OPENINGS_SENTENCE]
    if every_model:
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
    """The found Segments (the tree's and the scan's, ranked) and the worst-looking one,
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
    picked = best_table[best_table["ranked"] & (best_table["kind"].isin(["tree", "scan"])
                                                | best_table["worst_looking"])]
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
                f"The ranked Segments the tree and the scan found on the Validation part, and "
                f"the worst-looking one, re-formed on the Confirmation part's rows by the same "
                f"rule and scored there with {best}, the best model overall: a found "
                "Segment's gap tends to shrink on fresh rows.",
                _not_reformed_sentence(len(picked), not_reformed)] if sentence))])
    add_result(result, segment_tests_of(scored, table_id, target, best, "Confirmation"))
    if profile["years_of_history"] < YEARS_TO_TEST_PERSISTENCE:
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
    """Re-form a tree or scan on Confirmation, omitting clusters and empty Segments."""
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
