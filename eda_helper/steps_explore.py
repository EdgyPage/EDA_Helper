"""What explore's steps share: the Targets a run reads, each Target's profile that step 2
writes and every later step reads (`_profile_of`), the Target's and Predictors' type check
(`_check_types`), the columns a step opens for a Target, the Predictor sets the pruning
Decisions keep (`_predictor_sets_of`), the unusual rows and drift findings explore and
describe both add (`add_unusual_row_findings`, `add_drift_findings`), and the names and
constants several steps use. Each step is a module of its own, `steps_explore_<step>`:
`run_plan`, `dataset`, `distributions` (with `control_charts`), `drift`, `grid`, `pruning`,
`models`, `segments` and `confirmation`; the parts of `models` are in the
`steps_explore_model_*` modules, its guided search in `steps_explore_search` and the
`steps_explore_search_*` modules, the features its models make in `steps_explore_features`
and the interaction features in `steps_explore_interactions`.

explore's steps, in the order its Workflow (`workflows`) lists them: each a plain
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
   kept, and the years of eligible Training history. The same rows show the Target's
   spread. Where no one Clean dataset holds them all, the Predictors the Target's dataset
   lacks are read onto its rows from the others, by their links, as a Derived set. Each Clean
   dataset gets one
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
8. `segments_and_leads`: the best kept model with interactions, or the best overall if
   there is none, supplies the large misses for discovery. The first five models on each
   Validation Leaderboard (all if fewer) get Segment tables. These models supply the best
   model per Segment and the Leads where the Confirmation part can't test their persistence
   (under three years of history).
9. `confirmation`: the checked models (each leaderboard's winner and the best of each other
   family in its top `suite.leaderboard` slots, and each Segment's best model) scored once on
   the Confirmation part, together on one set of resamples, with their
   confusion matrices or error distributions, the found and worst-looking Segments scored
   there again, and, with three years or more, the Leads, whose persistence the Confirmation
   part tests: with three whole years prepare's Split puts the latest year in the
   Confirmation part, so a gap there is a gap that lasted; with fewer, the parts
   share the same months, and every Lead says its persistence wasn't testable.

Segments and Confirmation reuse saved fits when the runner verifies that the model inputs
and saved file match the Checkpoint. For the rest, they rebuild quantile models from saved
coefficients where available and refit other models as needed with the same Training rows,
Predictor lists and seed.

**Rows.** Discovery uses eligible Training rows. Full Explore's unusual-row and drift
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
- `capability:<column>:<LSL>:<USL>[:<target>]`, the capability of the Target or a Predictor
  against its spec limits, read beside its control chart;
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
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import data_quality, drift
from .artifacts import artifact_id_of, artifact_of, json_number_of, packet_files_of
from .branch import Branch
from .cache import read_column_index
from .clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, PARTS, TRAINING, eligible_part_rows,
                            open_clean_dataset, read_split_units)
from .collinearity import pruning_proposals
from .features import PLACE_TYPES, TEXT_TYPE
from .run_log.lineage import (
    decision_in, raw_columns_of, read_lineage, standing_ids_under, stands,
)
from .model_cards import with_top_levels
from .outliers import UnusualRows, unusual_rows_of
from .paths import PACKET_FOLDER, RUN_FILE, RUN_PREFIX
from .records import ArtifactData, Decision, LineageEntry, Proposal, StepInputs, StepResult
from .refusals import Refused, refuse
from .run_file import is_time_to_event, population_text, suite_add_name_problems, target_name
from .run_plan import LEAVE_OUT_PREFIX, add_result, column_types_of
from .run_summary import DRIFT_READ_ID, gathered_sizes
from .split import unit_codes_for
from .steps_prepare import DATA_QUALITY_ID, TYPED_COLUMNS
from .suite_models import TARGET_TYPES
from .text import number_text
from .wording import count_of


# The seed of every sample, bootstrap and model fit explore makes, stated with each.
SEED = 41
STEP_TWO = "clean_dataset_and_objective"
WITH_INTERACTIONS = "with interactions"
# A Target's profile, which step 2 writes and every later step reads.
PROFILE = "profile:explore"
# A Target's lists of Predictors, the models added and those suite.only chose, which models
# writes for 7 and 8.
MODELS_PROFILE = "profile:models"
# The same record of each category's own search, before a Target's name and a branch's label.
CATEGORY_PROFILE = "profile:category-models"
# A Target's search path, which models writes for its Report: each stage's trials, the
# halving's rounds, the best Validation score by scores asked for, and the candidates and
# budget.
SEARCH_STAGES = "table:search-stages"
SEARCH_RUNGS = "table:search-rungs"
SEARCH_PATH = "table:search-path"
# Which of the columns offered a Target may use by the Causal graphs the Run file names, and
# the Nodes its chosen model reads.
GRAPH_COLUMNS = "table:graph-columns"
GRAPH_NODES = "table:graph-nodes"
# What each Node adds in turn to a Target's chosen model.
NODE_GAINS = "table:node-gains"
# What a Target's search rounds left out, and the record of every Predictor offered, which
# models writes for the Report.
RULED_OUT = "profile:ruled-out"
PREDICTOR_RECORD = "table:predictor-record"
# A Target's Grouping columns, which segments_and_leads writes for confirmation.
SEGMENTS_PROFILE = "profile:segments"
BOX_QUANTILES = [0.0, 0.25, 0.5, 0.75, 1.0]
BOX_NAMES = ["minimum", "lower quartile", "median", "upper quartile", "maximum"]
# The types each kind of column is read as.
MEASURE_TYPES = ("numeric", "integer")
YES_NO_TYPES = ("boolean",)
CATEGORY_TYPES = ("boolean", "categorical", "ordinal")
DATE_TYPES = ("date", "timestamp")
PREDICTOR_TYPES = (*MEASURE_TYPES, *CATEGORY_TYPES)
# The type a time-to-event Target's profile gives it: it is read from two columns, its start
# and end dates or its days and whether its event was seen (`survival.durations_of`).
TIME_TO_EVENT_TYPE = "time to event"
# The model left out of choosing the best: its 90th-percentile prediction misses the middle
# on purpose, so its median miss isn't comparable.
NOT_COMPARED_ROWS = ("quantile_p90",)
# The years of history from which a Lead's persistence is tested on the Confirmation part.
YEARS_TO_TEST_PERSISTENCE = 3
UNUSUAL_ROWS_ID = "table:unusual-rows"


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
    """The names of the Targets this call of a step reads (`run_file.target_name`): a
    column's, or a time-to-event Target's, which `_time_to_event_of` reads."""
    return [target_name(entry["target"]) for entry in inputs.run_file["objective"]["targets"]]


def _objective_as_read(objective: dict[str, object], profile: dict[str, object]
                       ) -> dict[str, object]:
    """The Objective as the profile's Target is read: a Predictor that its hypotheses name by
    the name offered is named by the column read for it from a linked dataset."""
    linked = profile.get("linked_columns", {})
    if not linked:
        return objective
    hypotheses = []
    for hypothesis in objective["hypotheses"]:
        if hypothesis["target"] == profile["target"]:
            hypothesis = hypothesis | {
                "predictors": [linked.get(name, name) for name in hypothesis["predictors"]]}
        hypotheses.append(hypothesis)
    return objective | {"hypotheses": hypotheses}


def _time_to_event_of(run_file: dict[str, object], target: str) -> dict[str, str] | None:
    """The columns of the time-to-event Target named `target` (`{"start", "end"}` or
    `{"duration", "event"}`), or None where `target` is a column."""
    for entry in run_file["objective"]["targets"]:
        if is_time_to_event(entry["target"]) and target_name(entry["target"]) == target:
            return dict(entry["target"])
    return None


def _left_out_of(run_file: dict[str, object], target: str) -> set[str]:
    """The Predictors of `target` a Decision on the Run plan's `leave_out:<Target>:<column>`
    Proposal accepted leaving out."""
    return set(standing_ids_under(run_file.get("decisions", {}),
                                  f"{LEAVE_OUT_PREFIX}{target}:"))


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


def _target_columns_of(target: str, time_to_event: dict[str, str] | None) -> list[str]:
    """The columns the Target `target` is read from: its own, or a time-to-event Target's
    two (`_time_to_event_of`)."""
    return [target] if time_to_event is None else list(time_to_event.values())


def _event_words_of(time_to_event: dict[str, str]) -> str:
    """What a time-to-event Target's event is, as a past participle a sentence writes after
    "had" or "hadn't": "reached churn_date", or "been marked churned"."""
    if "end" in time_to_event:
        return f"reached {time_to_event['end']}"
    return f"been marked {time_to_event['event']}"


def _check_types(target: str, predictors: list[str], types: dict[str, str],
                 time_to_event: dict[str, str] | None = None) -> None:
    """Refuse a Target or a Predictor whose type explore can't read in that role: a date or an
    identifier, or a time-to-event Target's start or end that isn't a date, its days that
    aren't a number or its event that isn't yes/no. Free text is a Predictor only the models
    step reads, through its features."""
    if time_to_event is not None:
        _check_time_to_event_types(target, time_to_event, types)
    elif types[target] not in TARGET_TYPES:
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
        if types[name] not in (*PREDICTOR_TYPES, TEXT_TYPE, *PLACE_TYPES):
            refuse(f"{name} is a {types[name]} column, which the tests and models don't read "
                   "as a Predictor. Take it out of the Predictors offered.")


def _check_time_to_event_types(target: str, time_to_event: dict[str, str],
                                types: dict[str, str]) -> None:
    """Refuse a time-to-event Target whose columns' types can't give its follow-up."""
    wanted = {"start": DATE_TYPES, "end": DATE_TYPES, "duration": MEASURE_TYPES,
              "event": YES_NO_TYPES}
    words = {DATE_TYPES: "a date", MEASURE_TYPES: "a number", YES_NO_TYPES: "a yes/no column"}
    for key, column in time_to_event.items():
        if types[column] not in wanted[key]:
            refuse(f"{column} is a {types[column]} column, and the {key} of the time-to-event "
                   f"Target {target} must be {words[wanted[key]]}. Name a column of that type "
                   f"as its {key}.")


def _raw_columns_of(lineage: list[LineageEntry], name: str) -> list[str]:
    """The Raw data columns `name` was made from, or the column itself where it is one."""
    raw = raw_columns_of(lineage, name)
    if not raw:
        return [name]
    return raw


def _profile_of(earlier: dict[str, StepResult], target: str) -> dict[str, object]:
    """What step 2 wrote about `target`."""
    return artifact_of(earlier[STEP_TWO], artifact_id_of(PROFILE, target)).data


def _with_named_column(profile: dict[str, object], setup: dict[str, object]
                       ) -> dict[str, object]:
    """`profile` as the models step read it: where `suite.routing` named a column that the
    Objective doesn't offer, the models' record `setup` holds how it was read (`named_column`),
    and it is a Predictor beside the others."""
    named = setup.get("named_column")
    if named is None or named["name"] in profile["predictors"]:
        return profile
    name = named["name"]
    return {**profile, "predictors": [*profile["predictors"], name],
            "types": {**profile["types"], name: named["type"]},
            "top_levels": {**profile["top_levels"], **named["top_levels"]},
            "raw_columns": {**profile["raw_columns"], name: named["raw_columns"]},
            "named_column": named}


def _branch_of(profile: dict[str, object]) -> Branch:
    """The branch of every row that the models of `profile`'s Target search, with only the
    columns that the Causal graphs the Run file names let it use."""
    columns = None
    if "graph_columns" in profile:
        columns = tuple(profile["graph_columns"]["readable"])
    return Branch(target=str(profile["target"]), columns=columns)


def _segment_columns_of(profile: dict[str, object], names: list[str]) -> list[str]:
    """Those of `names`, the Grouping and Period columns a Run file names, that make Segments of
    `profile`'s Target: all but those the Causal graphs it names leave out."""
    left_out = profile.get("graph_columns", {}).get("left_out", {})
    return [name for name in names if name not in left_out]


def _opened_columns(study_folder: Path, profile: dict[str, object],
                    names: list[str], positions: np.ndarray | None = None
                    ) -> dict[str, pd.Series]:
    """The columns `names` of the Target's Clean dataset and its Derived sets, mapped from
    their files, each Predictor with top levels read as its Decision kept them. When
    positions are given, select and renumber those rows before pooling levels."""
    names = list(dict.fromkeys(names))
    folder = study_folder / profile["dataset"]
    held = [entry["name"] for entry in read_column_index(folder)["columns"]]
    columns = open_clean_dataset(folder, [name for name in names if name in held])
    for derived in profile["derived_sets"]:
        derived_folder = study_folder / derived
        in_set = [entry["name"] for entry in read_column_index(derived_folder)["columns"]]
        columns |= open_clean_dataset(derived_folder,
                                      [name for name in names if name in in_set])
    if positions is not None:
        columns = {name: values.iloc[positions].reset_index(drop=True)
                   for name, values in columns.items()}
    for name, kept in profile["top_levels"].items():
        if name in columns:
            columns[name] = with_top_levels(columns[name], kept["levels"], kept["other"])
    return columns


def _analysis_columns(study_folder: Path, profile: dict[str, object], names: list[str],
                      branch: Branch | None = None) -> dict[str, pd.Series]:
    """The columns on eligible Training rows only, of `branch`'s where it is given."""
    split = open_clean_dataset(study_folder / profile["dataset"],
                               [PART_COLUMN, LEFT_OUT_COLUMN])
    if branch is not None:
        split = branch.marked_columns_of(split)
    positions = np.flatnonzero(eligible_part_rows(split, TRAINING))
    columns = _opened_columns(study_folder, profile, names, positions)
    for name, values in columns.items():
        if isinstance(values.dtype, pd.CategoricalDtype):
            columns[name] = values.cat.remove_unused_categories()
    return columns


# --- Unusual rows and drift, which explore and describe both add ------------------------------


UNUSUAL_DIFFERENCES_ID = "table:unusual-row-differences"
PSI_PARTS_ID = "table:psi-between-parts"
PSI_YEARS_ID = "table:psi-between-years"
ADVERSARIAL_ID = "table:adversarial-validation"


def add_unusual_row_findings(
    result: StepResult, columns: dict[str, pd.Series], predictors: list[str],
    training: np.ndarray, method: str, *, dataset: str = "", part: np.ndarray | None = None,
    positions: np.ndarray | None = None, whole_population: bool = False,
) -> UnusualRows:
    """Save original Clean dataset row numbers and comparisons with other scored rows, of the
    whole eligible population where `whole_population`, else of the eligible Training rows, and
    return what was found."""
    population = population_text(whole_population)
    table = pd.DataFrame({name: columns[name] for name in predictors},
                         index=pd.RangeIndex(len(training)), copy=False)
    compare = None if part is None else (part >= 0) & ~training
    found = unusual_rows_of(table, predictors, training, SEED, method=method,
                            compare=compare)
    result.artifacts.append(_unusual_rows_artifact(
        found, method, dataset, part, positions, population))
    if len(found.rows):
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(UNUSUAL_DIFFERENCES_ID, dataset), kind="table",
            title="How the unusual rows differ",
            caption=f"Unusual rows compared with the other scored rows in the {population}.",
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
    return found


def _unusual_rows_artifact(found: UnusualRows, method: str, dataset: str,
                           part: np.ndarray | None, original: np.ndarray | None,
                           population: str) -> ArtifactData:
    """Label the scorer's marks with the original row number and Split part."""
    named = ("Robust Mahalanobis distance" if method == "mahalanobis" else "Isolation forest")
    caption = found.note
    if not found.note:
        # The 1% is of the rows scored, not of those and the rows left out together, so the
        # caption says so and how many rows that marks.
        caption = (
            f"{named} scored {number_text(found.scored_rows)} of the {population}, leaving "
            f"out {number_text(found.left_out_rows)} with unusable values, and marked the "
            "highest-scoring 1% of the rows it scored, rounded up: "
            f"{count_of(len(found.rows), 'row')}. The row numbers count from 1 in the Clean "
            "dataset. All rows remain in that dataset."
        )
    marked = found.rows if original is None else original[found.rows]
    shown = pd.DataFrame({"row number": marked + 1})
    title = f"Unusual rows in the {population}"
    if part is not None:
        positions = found.rows if found.later_rows is None else np.sort(
            np.concatenate((found.rows, found.later_rows)))
        shown = pd.DataFrame({"row number": positions + 1,
                              "part": np.asarray(PARTS)[part[positions]]})
        title = f"Unusual rows in {dataset}"
        if found.scored_rows:
            later = 0 if found.later_rows is None else len(found.later_rows)
            caption += (f" The scorer also scored {count_of(found.compared_rows, 'later row')}"
                        f", {number_text(later)} of them marked and listed here too. "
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
            caption=" ".join([f"Calendar years in {date} compared with the earliest year.",
                              *by_year.sentences]),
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


# --- Small shared pieces ----------------------------------------------------------------------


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


def _predictor_sets_of(inputs: StepInputs, profile: dict[str, object],
                       pruning: list[Proposal], branch: Branch
                       ) -> tuple[dict[str, list[str]], list[LineageEntry]]:
    """The lists of Predictors `branch` may read: "full", every one offered, and "pruned",
    without those the pruning Decisions drop, where they drop any; and a Lineage entry for each
    Predictor of a group a Decision went ahead on."""
    predictors = branch.readable_of(profile["predictors"])
    keep = []
    entries = []
    for proposal in pruning:
        decision = decision_in(inputs.run_file["decisions"], proposal.id)
        kept = branch.readable_of(_members_kept_of(proposal, decision))
        keep += kept
        if stands(decision):
            entries += _pruning_entries(profile, proposal, decision, kept, branch)
    sets = {"full": predictors}
    if pruning:
        columns = _analysis_columns(inputs.study_folder, profile, predictors, branch)
        vif_id = artifact_id_of("table:collinearity", profile["target"])
        dropped = []
        for proposal in pruning_proposals(columns, predictors, keep, vif_id):
            dropped += proposal.change["drop"]
        if dropped:
            sets["pruned"] = [name for name in predictors if name not in dropped]
    return sets, entries


def _members_kept_of(proposal: Proposal, decision: Decision | None) -> list[str]:
    """The members of a pruning Proposal's group its Decision keeps: those its change keeps
    when accepted, those named when changed, and every member otherwise."""
    if not stands(decision):
        return list(proposal.columns)
    if decision.answer == "accept":
        return list(proposal.change["keep"])
    kept = decision.new_value
    if isinstance(kept, dict):
        kept = kept.get("keep", [])
    if not isinstance(kept, list) or not set(kept) <= set(proposal.columns):
        refuse(f"The Decision on {proposal.id} keeps {kept!r}, and a pruning Decision keeps "
               f"members of its group: {', '.join(proposal.columns)}. Decide again with "
               f'run.decide("{proposal.id}", [...]), listing those to keep, such as '
               '["fuel_cost"].')
    return list(kept)


def _pruning_entries(profile: dict[str, object], proposal: Proposal, decision: Decision,
                     kept: list[str], branch: Branch) -> list[LineageEntry]:
    """A Lineage entry for each member of a pruning group whose Decision went ahead, of those
    `branch` may read."""
    entries = []
    for name in branch.readable_of(proposal.columns):
        reason = (f"Left out of {profile['target']}'s pruned models, as the Decision on "
                  f"{proposal.id} drops it; the full models keep it.")
        if name in kept:
            reason = (f"Kept in {profile['target']}'s pruned models, as the Decision on "
                      f"{proposal.id} keeps it.")
        entries.append(LineageEntry(
            column=name, step="models", reason=reason, raw_columns=profile["raw_columns"][name],
            artifact_id=artifact_id_of("table:collinearity", profile["target"]),
            decision_id=proposal.id,
            accepted_in_bulk=decision.made_in_bulk))
    return entries


def _every_predictor_in(sets: dict[str, list[str]]) -> list[str]:
    """Every Predictor of any of the lists `sets`, once, in the order first listed."""
    names = []
    for listed in sets.values():
        names += listed
    return list(dict.fromkeys(names))


def _table_artifact(artifact_id: str, title: str, data: pd.DataFrame,
                    caption: str) -> ArtifactData:
    """A table Artifact."""
    return ArtifactData(id=artifact_id, kind="table", title=title, caption=caption,
                        n=len(data), data=data)


def _whose_of(target: str, label: str) -> str:
    """What a view predicts, for a sentence: the Target, or one class of it, "priority =
    High"."""
    if not label:
        return target
    return f"{target} = {label}"
