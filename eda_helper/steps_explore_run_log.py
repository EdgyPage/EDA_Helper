"""explore's rows of the run log (`run_log`): what the Run plan, the dataset step, the models
step and the Confirmation step each chose, read from the step's own results as it ends, with
the values a Replay script needs to make a model again (`replay_recipe.recipe_from_log`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from . import features, text_features
from .artifacts import artifact_id_of, artifact_of
from .augmentation import _WORKING_BYTES as BALANCE_BYTES
from .cache import read_column_index
from .clean_dataset import (LEFT_OUT_COLUMN, PARTS, SPLIT_COLUMNS, WEIGHT_COLUMN, CleanOrigin,
                            open_clean_dataset, read_clean_origin, read_split_units)
from .comparing import SCORES_PREFIX
from .intervals import confidence_of, interval_ends_of, resamples_of
from .missing_data import FILL_PROPOSAL_PREFIX
from .model_cards import SMOTE_NEIGHBOURS, full_name_of, model_id_of, script_choices_of
from .paths import RUN_FILE
from .read import raw_file_hashes
from .records import ArtifactData, Decision, LogRow, StepInputs, StepResult
from .reduction import _WORKING_BYTES as NEAREST_BYTES
from .run_file import COMBINED, SAMPLE_ROWS_SETTING, read_run_file
from .run_log import record_action
from .run_log.actions import PERSON, TOOLBOX
from .run_log.lineage import decision_in
from .run_log.log import (columns_matched_by, linked_columns_matched_by, names_behind,
                          settled_text, sources_of_link)
from .run_plan import KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID, SEARCH_PLAN_ID, column_types_of
from .run_summary import software_versions
from .moves import PREPARATION_STAGE
from .search import EVERY_PREDICTOR, budget_minutes_of, budget_text, loss_name_of
from .search_comparisons import AS_IS
from .segments import ranked_rows_of
from .split import unit_codes_for
from .steps_explore import (GRAPH_COLUMNS, MODELS_PROFILE, NODE_GAINS, PROFILE, RULED_OUT, SEED,
                            STEP_TWO, _branch_of)
from .steps_explore_features import FEATURE_PROPOSAL_PREFIX, FEATURE_TABLE
from .steps_explore_interactions import INTERACTION_TESTS
from .steps_explore_run_log_search import (
    cards_of, decisions_on_fits, kept_decision_of, log_branch, log_judged_models, log_search,
    log_set, log_steps, log_tried_fits, search_list_of, settings_of, taken_cards_of,
)
from .steps_explore_search import SearchedBranch
from .steps_prepare import PreparedChange, _changes_made_of, _kind_and_settings_of
from .suite_models import (
    ELASTIC_NET_FOLDS, QUANTILE_SAMPLE_ROWS, SVM_C, SVR_C, SVR_EPSILON, TREE_LEAF_ROWS,
    TIME_TO_EVENT, TREE_LEAF_SHARE, ModelRows, TimeToEventFit,
)
from .suite_transforms import ZERO_FLAG
from .text import number_text, signed_number_text
from .wording import as_sentence, count_of, joined_as_list

# How the id of the record of the links onto a Clean dataset starts, before its name.
LINKS_RECORD = "record:links"
# How the id of the models' scores on the Confirmation part starts, before a Target's name.
CONFIRMED_SCORES = "table:confirmation-scores"
# The last of a scores table's columns before its measures: the Units scored, or the events seen
# for a time to event.
_LAST_LABELS = ("units", "events")
# The scores a table gives on each class's row that are of the whole Target.
_WHOLE_TARGET_SCORES = ("accuracy", "balanced_accuracy", "log_loss")
# The kinds of feature learned from the rows of other Units.
_LEARNED_BY_UNIT = ("target encoding", features.BAG_OF_WORDS, features.TFIDF)
# The kinds of feature made only where the Run file asks for them.
_ASKED_FOR = ("days between dates", "holidays", "lags and rolling windows", features.TFIDF,
              features.SITES_WITHIN, features.LOCATION_CLUSTERS)
# The settings of a feature that the Study or the Toolbox gave it. The rest of its parameters
# were learned on Training rows, which a script learns again.
_GIVEN_SETTINGS = ("threshold", "length", "dates", "pairs", "stop_words", "radius_km", "sites",
                   "cuts")
# The scores a leaderboard ranks by, in words: the first, then the one that breaks its ties.
# Each has whether a larger one is better; None where the nearest to 0 is.
RANKED_BY = (("harrell_c", "Harrell's C", True), ("median_error", "median error", False),
              ("p90_error", "90th-percentile error", False), ("auc", "AUC", True),
              ("calibration", "calibration", None))


# --- The Run plan and the dataset -------------------------------------------------------------


def log_run_plan(inputs: StepInputs, result: StepResult) -> None:
    """Add to the Run plan's `result` a row for each leakage check, what is known of each
    Predictor's time, and the search's budget, where the plan has them."""
    checks = artifact_of(result, LEAKAGE_CHECKS_ID, missing_ok=True)
    times = artifact_of(result, KNOWN_TIMES_ID, missing_ok=True)
    planned = artifact_of(result, SEARCH_PLAN_ID, missing_ok=True)
    if checks is not None:
        for row in checks.data.to_dict("records"):
            record_action(result.log_rows, "leakage_checked", target=row["Target"],
                          answer=row["Ran"], evidence=checks.id,
                          parameters={"check": row["Check"]}, reason=as_sentence(row["Why"]))
    if times is not None:
        for row in times.data.to_dict("records"):
            record_action(result.log_rows, "known_time_read", target=row["Target"],
                          column=row["Predictor"], answer=row["Known"], evidence=times.id,
                          reason=as_sentence(row["Why"]))
    if planned is not None:
        budget = budget_text(budget_minutes_of(inputs.run_file["suite"].get("budget")))
        fits = dict(zip(planned.data["stage"], planned.data["fits"], strict=True))
        record_action(result.log_rows, "search_budgeted", answer=budget, evidence=planned.id,
                      parameters={"budget": budget, "planned_fits": fits},
                      reason=f"The search has {budget} for each Target, which it reads as a "
                             "number of fits. planned_fits has the fits planned at each stage.")


def log_datasets(inputs: StepInputs, result: StepResult,
                 repeated_marks: dict[str, dict[str, str]],
                 left_out_by_graph: dict[str, dict[str, str]]) -> None:
    """Add to the dataset step's `result` a row for each Clean dataset the Run file names, each
    link used, each dataset left out, each Target and each category read by its top levels, and
    each of a Target's `repeated_marks` (`run_plan.without_repeated_marks`), and each Predictor
    the Causal graph leaves out for a Target, with why (`left_out_by_graph`)."""
    rows = result.log_rows
    log_clean_datasets(rows, inputs)
    for artifact in result.artifacts:
        if artifact.id.startswith(f"{LINKS_RECORD}-"):
            _log_links(rows, artifact, inputs.run_file)
    for artifact in result.artifacts:
        if artifact.id.startswith(f"{PROFILE}-"):
            _log_target(rows, artifact)
            _log_not_offered(rows, inputs, artifact.data)
    for target, marks in repeated_marks.items():
        for mark, column in marks.items():
            record_action(rows, "repeated_mark_left_out", target=target, column=mark,
                          parameters={"marks": column},
                          reason=f"Prepare made it to mark the rows where {column} is missing, "
                                 f"and {column} is offered too, which says the same. Explore "
                                 f"marks those rows itself where it fills {column}.")
    for target, whys in left_out_by_graph.items():
        for column, why in whys.items():
            record_action(rows, "left_out_by_graph", target=target, column=column,
                          evidence=artifact_id_of(GRAPH_COLUMNS, target), reason=why)


def log_clean_datasets(rows: list[LogRow], inputs: StepInputs) -> None:
    """Add a row for each Clean dataset the Run file names, for any Workflow that reads them."""
    names = inputs.run_file["inputs"]["clean_datasets"]
    for name in names:
        _log_dataset(rows, inputs.study_folder / name, is_one_of_several=len(names) > 1)


def _log_dataset(rows: list[LogRow], folder: Path, *, is_one_of_several: bool) -> None:
    """Add a row for the Clean dataset in `folder`: the Raw data files it came from, each with
    its hash, none where prepare saved too little of them for a Replay script."""
    origin = read_clean_origin(folder)
    sources = {}
    if origin.is_replayable():
        for source in origin.sources:
            files = raw_file_hashes(str(source["path"]), source["files"])
            sources[str(source["path"])] = {path: file["sha256"]
                                            for path, file in files.items()}
    saved = _saved_columns_of(origin)
    record_action(
        rows, "dataset_used", by=PERSON, dataset=folder.name,
        reason="The Run file names this Clean dataset.",
        parameters={"sources": sources, "has_left_out": LEFT_OUT_COLUMN in saved,
                    "has_weights": WEIGHT_COLUMN in saved,
                    "cleaning_scripts": _scripts_by_source_of(origin),
                    "is_one_of_several": is_one_of_several})


def log_columns_read(rows: list[LogRow], folder: Path, targets: list[str],
                     reasons: dict[str, str]) -> None:
    """Add a row for each of `targets` and each column of the Clean dataset in `folder` that
    `reasons` says why it is read, and for each that prepare made one of those from: what a
    Replay script of any run but explore's reads again. A run with no Target gives `[""]`."""
    prepared = _prepared_columns_of(folder)
    types = column_types_of(read_column_index(folder))
    for target in targets:
        _log_columns_of(rows, prepared, {"target": target, "types": types}, reasons, {})


def log_versions(rows: list[LogRow], targets: list[str]) -> None:
    """Add a row for each of `targets`, `[""]` for a run with none, with the software versions
    of any run but explore's, whose fits use no other number that their own rows don't give."""
    for target in targets:
        record_action(rows, "constants_used", target=target,
                      reason="The run used these software versions. Each number a fit used is "
                             "in its own row.",
                      parameters={"constants": {}, "versions": dict(software_versions())})


def _scripts_by_source_of(origin: CleanOrigin) -> dict[str, dict[str, str]]:
    """The Cleaning script prepare ran on each Raw data source of `origin` that had one, by the
    source's path in the Study. One script cleans the source it names in every Batch folder."""
    scripts = {script.raw_source: {"script": script.file_name, "sha256": script.script_hash}
               for script in origin.scripts}
    return {str(source["path"]): scripts[Path(source["path"]).name] for source in origin.sources
            if Path(source["path"]).name in scripts}


def _saved_columns_of(origin: CleanOrigin) -> set[str]:
    """Every column of the Clean dataset."""
    return {entry["name"] for entry in read_column_index(origin.folder)["columns"]}


def _log_links(rows: list[LogRow], record: ArtifactData, run_file: dict[str, object]) -> None:
    """Add a row for each link of `record`, and one for each dataset it leaves out. A link that
    `run_file` names is the person's."""
    named = [entry["dataset"] for entry in run_file["links"]["datasets"]]
    for link in record.data["links"]:
        keys = joined_as_list(link["keys"])
        cutoff = record.data["outcome_column"]
        if record.data["cutoff_column"] is not None:
            cutoff = f"{cutoff}, or {record.data['cutoff_column']} where that is earlier"
        log_link(rows, link, is_named=link["dataset"] in named, evidence=record.id,
                 how=f"Its rows are matched to the Target's by {keys}.",
                 when=(f"The cutoff is the Target row's {cutoff}, and {link['known_at']} says "
                       "when a row was known. Only a row known before the cutoff is read. "
                       "Where either of the two has no hour, a row dated the cutoff's own day "
                       "is read too, though it may have come after the cutoff."),
                 parameters=_link_parameters_of(link, record.data))
    for warning in record.data["left_out"]:
        record_action(rows, "dataset_left_out", evidence=record.id,
                      parameters={"left_out": warning}, reason=as_sentence(warning))


def _link_parameters_of(link: dict[str, object], record: dict[str, object]
                        ) -> dict[str, object]:
    """What a script needs to read one `link` of `record` again."""
    return {"onto": record["dataset"], "keys": link["keys"], "columns": link["columns"],
            "summaries": link["summaries"], "levels_kept": link["levels_kept"],
            "rows_that_read": link["rows_that_read"], "rows_on_a_date": link["rows_on_a_date"],
            "known_at": link["known_at"], "outcome_time": record["outcome_column"],
            "earlier_cutoff": record["cutoff_column"]}


def log_link(rows: list[LogRow], link: Mapping[str, object], *, is_named: bool, evidence: str,
             how: str, when: str, parameters: dict[str, object]) -> None:
    """Add a row for one `link`, by its `dataset` and `known_at`, the person's where the Run
    file names it (`is_named`), with its `parameters`: `how` its rows are matched, and `when`
    its values count, where `known_at` says when each was known."""
    if link["known_at"] is None:
        when = "The Run file says that its values never change."
    by, whose = TOOLBOX, ""
    if is_named:
        by, whose = PERSON, " The Run file names this link."
    record_action(rows, "link_used", by=by, dataset=link["dataset"], evidence=evidence,
                  parameters=parameters,
                  reason=f"{how} {when}{whose}")


def _log_target(rows: list[LogRow], profile: ArtifactData) -> None:
    """Add a row for a Target, from its explore `profile`, and one for each category read by its
    most common levels."""
    read = profile.data
    record_action(rows, "target_read", by=PERSON, target=read["target"],
                  dataset=read["dataset"], evidence=profile.id,
                  parameters={"target_type": read["target_type"], "unit_key": read["unit_key"],
                              "time_to_event": read["time_to_event"]},
                  reason="The Run file's Objective names this Target.")
    for name, kept in read["top_levels"].items():
        levels = count_of(len(kept["levels"]), "most common level")
        in_bulk = ", made in bulk," if kept["in_bulk"] else ""
        record_action(rows, "levels_kept", by=PERSON, target=read["target"], column=name,
                      evidence=profile.id,
                      parameters={"levels": kept["levels"], "other": kept["other"]},
                      reason=f"A person's Decision in prepare{in_bulk} kept its {levels}. The "
                             "rest are read as "
                             f"\"{kept['other']}\".")


def _log_not_offered(rows: list[LogRow], inputs: StepInputs, read: dict[str, object]) -> None:
    """Add a row for the columns of a Target's Clean dataset the Run file doesn't offer it, from
    its explore profile `read`."""
    target = read["target"]
    needed = {target, read["unit_key"], *(read["time_to_event"] or {}).values(),
              *SPLIT_COLUMNS, *read["predictors"]}
    for named in inputs.run_file["objective"]["targets"]:
        if named.get("target") == target:
            needed.update(named.get("predictors", []))
    index = read_column_index(inputs.study_folder / str(read["dataset"]))
    columns = [entry["name"] for entry in index["columns"] if entry["name"] not in needed]
    if columns:
        still_read = ""
        if read["date_column"] in columns:
            still_read = (f" {read['date_column']} is still read as the date of each row, and "
                          "Predictors can be made from it.")
        record_action(rows, "columns_not_offered", by=PERSON, target=target,
                      dataset=read["dataset"], parameters={"columns": columns},
                      reason=f"The Run file's Objective doesn't name them as Predictors of "
                             f"{target}.{still_read}")


# --- The models -------------------------------------------------------------------------------


def log_models(inputs: StepInputs, profile: dict[str, object], searched: SearchedBranch
               ) -> None:
    """Add to the `searched` branch's result, one Target's models, a row for each thing chosen
    on the way to them: what they read, the search and its rounds, step by step too, each fit
    tried, each model with its scores, the model picked, the set it makes, each warning and
    what each Node adds."""
    rows, setup, result = searched.rows, searched.record, searched.result
    tried = searched.tried
    log = result.log_rows
    cards = cards_of(result)
    _log_columns(log, inputs, profile, setup, cards, indicators={
        fill.indicator: fill.column for fill in rows.fills if fill.indicator is not None})
    decided = _decisions_that_made(result, inputs.run_file["decisions"])
    _log_features(log, inputs, profile, setup, decided)
    _log_interactions(log, rows, setup, cards)
    named_fills = inputs.run_file["columns"]["fills"]
    _log_what_is_read(log, setup, result, named_fills, decided)
    _log_constants(log, inputs, rows.target)
    log_search(log, rows, setup, result, cards)
    rows_read = _rows_by_part_of(rows)
    log_branch(log, searched.branch, profile, inputs.run_file, setup,
               target_type=rows.target_type, rows_by_part=rows_read,
               measure=loss_name_of(rows.target_type))
    log_steps(log, searched.branch, tried)
    graph_rows_read = {}
    if any(card.get("causal_graph") for card in cards):
        graph_rows_read = _rows_by_part_of(rows.graph_rows)
    taken = taken_cards_of(cards, setup, tried)
    log_tried_fits(log, rows.target, cards, decisions_on_fits(log, rows.target, tried, taken))
    for card in cards:
        _log_fit(log, card, setup, graph_rows_read if card.get("causal_graph") else rows_read,
                 is_taken=taken.get(card["model"]) is card)
    log_judged_models(log, rows.target, setup, result)
    _log_scores(log, rows.target, cards, result, part="validation")
    _log_picks(log, rows.target, result)
    log_set(log, searched.branch, cards)
    _log_warnings(log, rows.target, result)
    _log_node_gains(log, rows.target, result)


def _decisions_that_made(result: StepResult, decisions: dict[str, dict[str, object]]
                         ) -> dict[str, Decision]:
    """The Decision of `decisions` that accepted each feature and fill of `result`, by the
    Predictor made or filled."""
    decided = {}
    for entry in result.lineage_entries:
        proposal = entry.decision_id or ""
        if entry.left_as_it_was or not proposal.startswith((FEATURE_PROPOSAL_PREFIX,
                                                            FILL_PROPOSAL_PREFIX)):
            continue
        decision = decision_in(decisions, proposal)
        if decision is not None:
            decided[entry.column] = decision
    return decided


def _rows_by_part_of(rows: ModelRows) -> dict[str, int]:
    """How many of `rows` each part of the Split holds."""
    return {part: int((rows.part == number).sum()) for number, part in enumerate(PARTS)}


def log_time_to_event_models(inputs: StepInputs, profile: dict[str, object],
                             rows_read: dict[str, int], result: StepResult,
                             fits: list[TimeToEventFit], chosen: list[str] | None) -> None:
    """Add to `result`, a time-to-event Target's models, a row for each fit with its scores, the
    model picked, the set it makes and each warning. They all read `rows_read`, a count for each
    part. No search chose among them, so its one branch has no steps; `chosen` are the models
    the Run file's `suite.only` names, or None. The baseline has no Model card, so its row of
    the scores stands in, with its number from `fits`."""
    log = result.log_rows
    target = str(profile["target"])
    cards = cards_of(result)
    carded = {card["model_id"] for card in cards}
    numbers = {fit.name: fit.number for fit in fits}
    for scored in artifact_of(result, artifact_id_of(SCORES_PREFIX, target)).data.to_dict(
            "records"):
        name = model_id_of(target, scored["model"])
        if name not in carded:
            cards.append({"target": target, "model_id": name, "model": scored["row"],
                          "number": numbers[scored["model"]],
                          "full_name": full_name_of(scored["row"], target,
                                                    scored["predictor_set"], 0, {}),
                          "predictor_set": scored["predictor_set"], "predictors": [],
                          "settings": []})
    _log_columns(log, inputs, profile, {}, cards, indicators={})
    _log_constants(log, inputs, target)
    branch = _branch_of(profile)
    log_branch(log, branch, profile, inputs.run_file, {"added": [], "only": chosen},
               target_type=TIME_TO_EVENT, rows_by_part=rows_read,
               measure="negative of Harrell's C, so a lower loss is a higher C")
    log_tried_fits(log, target, cards, {})
    for card in cards:
        _log_fit(log, card, {}, rows_read)
    _log_scores(log, target, cards, result, part="validation")
    _log_picks(log, target, result)
    log_set(log, branch, cards)
    _log_warnings(log, target, result)


def _log_columns(log: list[LogRow], inputs: StepInputs, profile: dict[str, object],
                 setup: dict[str, object], cards: list[dict[str, object]],
                 indicators: dict[str, str]) -> None:
    """Add a row for each column of the Clean dataset the models of `cards` read, or one of
    their features or interactions is made from: its type as prepare kept it, how prepare made
    it where it did, and what else was done to it. Those read from another dataset have a row
    too, and so has each column there that they need, and each that matches the rows of the
    two. `indicators` gives the column each fill's
    indicator marks. One is made while fitting, so it has no row, unless prepare made it and it
    is offered."""
    prepared = _prepared_columns_of(inputs.study_folder / str(profile["dataset"]))
    # One of prepare's that isn't offered isn't read: the fill makes its own of that name.
    indicators = {name: column for name, column in indicators.items()
                  if name not in prepared.made or name not in profile["predictors"]}
    wanted = _columns_wanted(profile, setup, cards, indicators)
    reasons = _column_reasons_of(profile, wanted, cards)
    derived_sets = _derived_sets_of(inputs.study_folder, profile)
    linked_reasons = {}
    for dataset, link in _links_onto(inputs, profile).items():
        source_of = sources_of_link(link)
        for name in source_of:
            derived_sets.pop(name, None)
        read = [name for name in wanted if name in source_of]
        if not read:
            continue
        for name in read:
            reasons[name] = f"{reasons[name]} It was read from {dataset}."
        matching = f"It says which rows of {dataset} each of the Target's rows reads."
        for name in columns_matched_by(link):
            reasons.setdefault(name, matching)
        linked_reasons[dataset] = dict.fromkeys(
            [source_of[name] for name in read if source_of[name] is not None],
            f"The Predictors read from {dataset} are made from it.")
        for name in linked_columns_matched_by(link):
            linked_reasons[dataset].setdefault(name, matching)
    _log_columns_of(log, prepared, profile, reasons, derived_sets)
    for dataset, own_reasons in linked_reasons.items():
        _log_columns_of(log, _prepared_columns_of(inputs.study_folder / dataset), profile,
                        own_reasons, {})


@dataclass(frozen=True, kw_only=True)
class _PreparedColumns:
    """What prepare left of one Clean dataset: its `origin`, the names of the columns it saved
    and, by name, how it `made` each of those it did."""

    origin: CleanOrigin
    saved: set[str]
    made: dict[str, PreparedChange]


def _prepared_columns_of(folder: Path) -> _PreparedColumns:
    """The columns of the Clean dataset in `folder`."""
    origin = read_clean_origin(folder)
    saved = _saved_columns_of(origin)
    changes = _changes_made_of(read_run_file(folder / RUN_FILE), origin.lineage)
    return _PreparedColumns(origin=origin, saved=saved, made={
        name: change for name, change in changes.items() if name in saved})


def _derived_sets_of(study: Path, profile: dict[str, object]) -> dict[str, str]:
    """The Derived set that holds each column the Target of `profile` can read from one, by the
    column's name."""
    held = {}
    for derived in profile.get("derived_sets", []):
        index = read_column_index(study / derived)
        held |= {entry["name"]: derived for entry in index["columns"]}
    return held


def _links_onto(inputs: StepInputs, profile: dict[str, object]) -> dict[str, dict[str, object]]:
    """The `_link_parameters_of` each link by which the Target of `profile` reads Predictors,
    by the dataset it reads them from."""
    if "linked_columns" not in profile:
        return {}
    record = artifact_of(inputs.earlier[STEP_TWO],
                         artifact_id_of(LINKS_RECORD, str(profile["dataset"]))).data
    return {link["dataset"]: _link_parameters_of(link, record) for link in record["links"]}


def _log_columns_of(log: list[LogRow], prepared: _PreparedColumns, profile: dict[str, object],
                    reasons: dict[str, str], derived_sets: dict[str, str]) -> None:
    """Add a row for each column of one Clean dataset that `reasons` says why the models need,
    or of one of its `derived_sets`, and for each that prepare made one of those from."""
    made = prepared.made
    for name, reason in reasons.items():
        _log_column(log, prepared, profile, name, reason=reason, made=made.get(name),
                    derived_set=derived_sets.get(name))
    behind = chain.from_iterable(made[name].proposal.columns for name in reasons
                                 if name in made)
    for name in dict.fromkeys(behind):
        if name not in reasons:
            _log_column(log, prepared, profile, name, made=None,
                        reason="No model reads it as it is. Prepare made another column from "
                               "it.")


def _column_reasons_of(profile: dict[str, object], wanted: list[str],
                       cards: list[dict[str, object]]) -> dict[str, str]:
    """Why a Target's models need each column of `wanted` (`_columns_wanted`), as a sentence, in
    the order of `wanted`."""
    target = profile["target"]
    unread = {target, profile["unit_key"]}
    reasons = {name: "No model reads it as it is. A Predictor is made from it."
               for name in wanted if name not in unread}
    for card in cards:
        for each in card["predictors"]:
            reasons[each["name"]] = f"At least one model of {target} reads it as a Predictor."
    if profile["unit_key"] is not None:
        reasons.setdefault(profile["unit_key"], "")
        reasons[profile["unit_key"]] = (
            "It is the Unit key, which says which rows are of one Unit. "
            f"{reasons[profile['unit_key']] or 'No model reads it as a Predictor.'}")
    if profile["time_to_event"]:
        for name in profile["time_to_event"].values():
            reasons[name] = (f"It is one of the columns that give {target}, the time until the "
                             "event. A model reads it only to fit, never to predict from.")
    else:
        reasons[target] = ("It is the Target. A model reads it only to fit, never to predict "
                           "from.")
    return {name: reasons[name] for name in wanted}


def _columns_wanted(profile: dict[str, object], setup: dict[str, object],
                    cards: list[dict[str, object]], indicators: dict[str, str]) -> list[str]:
    """The Clean dataset's columns a Target's models need: the Target's, its Unit key, each
    Predictor of `cards` it holds, and each column that a feature of `setup`, an interaction on
    a card or one of `indicators` is made from."""
    sources = _sources_of_what_was_made(profile, setup, cards, indicators)
    names = [profile["target"]]
    if profile["time_to_event"]:
        names = list(profile["time_to_event"].values())
    if profile["unit_key"] is not None:
        names.append(profile["unit_key"])
    for card in cards:
        names += [each["name"] for each in card["predictors"]]
    for item in _made_predictors_of(setup):
        names += item["names"]
    return [name for name in names_behind(names, sources) if name not in sources]


def _sources_of_what_was_made(profile: dict[str, object], setup: dict[str, object],
                              cards: list[dict[str, object]], indicators: dict[str, str]
                              ) -> dict[str, list[str]]:
    """The columns each Predictor explore made is made from, by its name."""
    sources = {indicator: [column] for indicator, column in indicators.items()}
    for item in _made_predictors_of(setup):
        sources |= dict.fromkeys(item["names"], _feature_sources_of(item, profile))
    for card in cards:
        for item in card.get("interactions", []):
            sources |= dict.fromkeys(item["made"], item["columns"])
    return sources


def _made_predictors_of(setup: dict[str, object]) -> list[dict[str, object]]:
    """Each Predictor explore made from one column, with its recipe: the rote features, then the
    zero flags the search offered."""
    return [*setup.get("features", []), *setup.get("search", {}).get("zero_flags", [])]


def _feature_sources_of(item: dict[str, object], profile: dict[str, object]) -> list[str]:
    """The columns the feature `item` is made from, with the Split's Unit key where it is
    learned from other Units' rows."""
    names = list(item["sources"])
    if item["kind"] in _LEARNED_BY_UNIT and profile["split_unit"] is not None:
        names.append(profile["split_unit"])
    return names


def _log_column(log: list[LogRow], prepared: _PreparedColumns, profile: dict[str, object],
                name: str, *, reason: str, made: PreparedChange | None,
                derived_set: str | None = None) -> None:
    """Add the row of the column `name`, for the `reason` the models need it, and how prepare
    `made` it, None where it was in the Raw data or a Derived set, `derived_set`. What a
    Cleaning script did to it is that script's, which `dataset_used` names."""
    origin = prepared.origin
    how_made: dict[str, object] = {"sources": []}
    changes = []
    if made is not None:
        sources = made.proposal.columns
        kind, settings = _kind_and_settings_of(made.change)
        how_made = {"sources": sources, "kind": kind, "settings": settings,
                    "settings_from": made.settings_from}
        reason = f"{reason} Prepare made it from {joined_as_list(sources)}."
    else:
        changes = [entry.reason for entry in origin.lineage
                   if entry.column == name and not entry.left_as_it_was
                   and entry.step != "cleaning_scripts"
                   and not str(entry.decision_id).startswith(("type:", "missing:"))]
    if derived_set is not None:
        how_made["derived_set"] = derived_set
    record_action(log, "column_read", target=str(profile["target"]), column=name,
                  dataset=origin.folder.name, reason=reason,
                  parameters=how_made | {
                      "type": origin.types.get(name, {}),
                      "is_in_dataset": name in prepared.saved, "changes": changes,
                      "read_as": profile["types"].get(name)})


def _log_features(log: list[LogRow], inputs: StepInputs, profile: dict[str, object],
                  setup: dict[str, object], decided: dict[str, Decision]) -> None:
    """Add a row for each Predictor explore made, with the settings a script needs. What it
    learned, such as the edges of bins, is worked out again from the Training rows. It is the
    person's where the Run file asks for it or a Decision of `decided`, by the Predictor's name,
    accepted it."""
    target = setup["target"]
    groups_copies = units_with_copies_of(inputs.study_folder, profile, setup) is not None
    for item in _made_predictors_of(setup):
        fitted = item["parameters"]
        evidence = MODELS_PROFILE if item["kind"] == ZERO_FLAG else FEATURE_TABLE
        settings = _feature_settings_of(item, inputs.run_file)
        if item["kind"] in _LEARNED_BY_UNIT:
            settings |= {"unit": profile["split_unit"], "groups_copies": groups_copies}
        for name in item["names"]:
            by, whose = _who_settled(name, decided, is_named=item["kind"] in _ASKED_FOR)
            record_action(log, "feature_made", by=by, target=target, column=name,
                          evidence=artifact_id_of(evidence, target),
                          parameters={"kind": item["kind"], "sources": item["sources"],
                                      "names": item["names"], "settings": settings,
                                      "fills_its_source": "source_fill" in fitted},
                          reason=f"Made from {joined_as_list(list(item['sources']))} "
                                 f"({item['kind']}), so a model can read it.{whose}")


def _who_settled(name: str, decided: dict[str, Decision], *, is_named: bool) -> tuple[str, str]:
    """Who settled the choice about the column `name`, and the sentence that ends its reason:
    the person, by their Decision in `decided` or where the Run file names it (`is_named`), or
    else the Toolbox, which didn't ask."""
    if name in decided:
        return PERSON, f" {settled_text(decided[name])}"
    if is_named:
        return PERSON, " The Run file asks for it."
    return TOOLBOX, ""


def _feature_settings_of(item: dict[str, object], run_file: dict[str, object]
                         ) -> dict[str, object]:
    """The settings of the feature `item` that no Training row gives: those it was given, and
    how many bins, clusters or words were asked for."""
    kind, fitted = item["kind"], item["parameters"]
    settings = {name: fitted[name] for name in _GIVEN_SETTINGS if name in fitted}
    if kind == "quantile bins":
        settings["bins"] = len(fitted["edges"]) - 1
    if kind == features.LOCATION_CLUSTERS:
        settings |= {"clusters": len(fitted["centres"]), "seed": SEED}
    if kind == features.BAG_OF_WORDS:
        settings["most_terms"] = run_file["columns"].get("features", {}).get(
            "terms", text_features.TERMS)
    if kind == "target encoding":
        settings["classes"] = [mapping["class_code"] for mapping in fitted["mapping"]]
    return settings


def units_with_copies_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object]) -> np.ndarray | None:
    """Each row's Unit as the Split saved it, where a feature of `setup` is learned by Unit and
    the Unit key doesn't give the same Units, as where prepare kept a row's copies as one Unit;
    None elsewhere."""
    if not any(item["kind"] in _LEARNED_BY_UNIT for item in setup.get("features", [])):
        return None
    folder = study_folder / str(profile["dataset"])
    count = int(read_column_index(folder)["rows"])
    saved = read_split_units(folder, count)
    if saved is None:
        return None
    unit = profile["split_unit"]
    columns = {} if unit is None else open_clean_dataset(folder, [unit])
    units = unit_codes_for(columns, unit, count)
    # The two number the Units alike or not: they are the same Units where each number of one
    # goes with one number of the other.
    pairs = len(np.unique(saved.astype(np.int64) * (int(units.max()) + 1) + units))
    if len(np.unique(saved)) == pairs and len(np.unique(units)) == pairs:
        return None
    return saved


def _log_interactions(log: list[LogRow], rows: ModelRows, setup: dict[str, object],
                      cards: list[dict[str, object]]) -> None:
    """Add a row for each Predictor that an interaction a model of `cards` reads was made as,
    those of one interaction in a row, from the `rows` the models read."""
    target = setup["target"]
    searched = {item["name"] for item in setup["search"]["interactions"]}
    items = {}
    for card in cards:
        for item in card.get("interactions", []):
            _, made = items.setdefault(item["name"], (item, {}))
            made |= dict.fromkeys(item["made"])
    # In the order they were made, since one can be made from another.
    order = [item["name"] for item in [*setup.get("interactions", []),
                                       *setup["search"]["interactions"]]]
    for name in sorted(items, key=order.index):
        item, made = items[name]
        is_searched = name in searched
        had_features = len(setup["features"]) > 0
        if is_searched and setup.get("interaction_names"):
            had_features = True
        settings = {key: value for key, value in item.get("parameters", {}).items()
                    if key in ("centers", "conditions", "use_prepared_inputs",
                               "straightened")}
        if is_searched and "centers" in settings:
            # The search learned them on Training rows, so a script does too.
            settings["centers"] = None
        if is_searched and "straightened" in settings:
            settings["straightened"] = dict.fromkeys(settings["straightened"])
        if item["operation"] == COMBINED:
            # A category's levels are in `rows`, and a mean of the Target has none.
            settings["is_target_mean"] = name not in rows.levels
        for column in made:
            record_action(
                log, "interaction_made", by=TOOLBOX if is_searched else PERSON, target=target,
                column=column,
                evidence=artifact_id_of(MODELS_PROFILE, target),
                parameters={
                    "operation": item["operation"], "sources": item["columns"], "name": name,
                    "settings": settings, "tried_by_the_search": is_searched,
                    "run_made_features": had_features},
                reason=f"Made from {joined_as_list(item['columns'])} ({item['operation']}), as "
                       f"{'the search' if is_searched else 'the Run file'} says, for the "
                       "models to read.")


def _log_what_is_read(log: list[LogRow], setup: dict[str, object], result: StepResult,
                      named_fills: dict[str, str], decided: dict[str, Decision]) -> None:
    """Add a row for each fill, each part's rows left out, and the interactions tried. A fill is
    the person's where the Run file names it, in `named_fills`, or a Decision of `decided`
    accepted it."""
    target = setup["target"]
    fills = artifact_of(result, artifact_id_of("table:model-fills", target), missing_ok=True)
    if fills is not None:
        for fill in fills.data.to_dict("records"):
            by, whose = _who_settled(fill["predictor"], decided,
                                     is_named=fill["predictor"] in named_fills)
            record_action(log, "fill_chosen", by=by, target=target, column=fill["predictor"],
                          answer=fill["fill"], evidence=fills.id,
                          parameters={"filled_rows": fill["rows"],
                                      "indicator": fill["indicator"]},
                          reason=f"The models read {count_of(fill['rows'], 'row')} with a "
                                 f"missing value of it filled.{whose}")
    counts = artifact_of(result, artifact_id_of("table:model-rows", target))
    for row in counts.data.to_dict("records"):
        if row["left_out"]:
            kept = {name: row[name] for name in ("part", "left_out", "incomplete",
                                                 "marked_left_out")}
            record_action(log, "rows_left_out", target=target, evidence=counts.id,
                          parameters=kept,
                          reason=f"Of {count_of(row['rows'], 'row')} of the {row['part']} "
                                 f"part, {number_text(row['incomplete'])} lack a value and "
                                 f"{number_text(row['marked_left_out'])} were marked left out "
                                 "by the Split, since a row beside a held-out span, or of a "
                                 "Unit in another part, could carry what that part holds.")
    tried = artifact_of(result, artifact_id_of(INTERACTION_TESTS, target), missing_ok=True)
    if tried is not None:
        kept = tried.data.loc[tried.data["kept"].astype(bool), "name"].tolist()
        parameters = {"kept": kept, "tried": len(tried.data)}
        if setup.get("not_straightened"):
            parameters["not_straightened"] = setup["not_straightened"]
        record_action(log, "interactions_read", target=target, answer=str(len(kept)),
                      evidence=tried.id, parameters=parameters,
                      reason=f"The run tried {count_of(len(tried.data), 'interaction')} on "
                             f"Validation and kept {number_text(len(kept))}.")


def _log_constants(log: list[LogRow], inputs: StepInputs, target: str) -> None:
    """Add a row for the numbers no Target or model changes, and the versions that ran."""
    level = confidence_of(inputs.run_file)
    sample_rows = inputs.run_file["suite"]["settings"].get(
        SAMPLE_ROWS_SETTING.name, SAMPLE_ROWS_SETTING.default)
    record_action(
        log, "constants_used", target=target,
        reason="Every fit used these numbers of the Toolbox and the Run file, and these "
               "software versions.",
        parameters={"versions": dict(software_versions()), "constants": {
            "seed": SEED, "sample_rows": sample_rows,
            "quantile_sample_rows": QUANTILE_SAMPLE_ROWS,
            "elastic_net_folds": ELASTIC_NET_FOLDS,
            "tree_leaf_rows": TREE_LEAF_ROWS, "tree_leaf_share": TREE_LEAF_SHARE,
            "svm_c": SVM_C, "svr_c": SVR_C, "svr_epsilon": SVR_EPSILON,
            "smote_neighbours": SMOTE_NEIGHBOURS, "balance_bytes": BALANCE_BYTES,
            "nearest_bytes": NEAREST_BYTES, "power_rows": "every Training row",
            "resamples": resamples_of(level),
            "interval_ends": list(interval_ends_of(level))}})


# --- The fits ---------------------------------------------------------------------------------


def _log_fit(log: list[LogRow], card: dict[str, object], setup: dict[str, object],
             rows_read: dict[str, int], *, is_taken: bool = False) -> None:
    """Add the row of one fit: all of its Model `card` that a script needs to fit it again, and
    how many rows of each part it read. `is_taken` says the search took it for its model."""
    predictors = [each["name"] for each in card["predictors"]]
    fills = setup.get("fills", {})
    space = card.get("neighbour_space", {})
    search_list = search_list_of(card, setup)
    why_kept = "The run gives each plain fit, one the search didn't choose, a Model card."
    if is_taken:
        # The fits it was taken over give this reason too, so it names the model.
        why_kept = (f"Of its fits of {card['model']}, the search took {card['model_id']}, so "
                    "that one has a Model card.")
    numbered = {}
    if card.get("number") is not None:
        numbered = {"fit": card["number"], "full_name": card["full_name"],
                    "decision": kept_decision_of(card)}
    record_action(
        log, "model_fitted", target=card["target"], model=card["model_id"],
        reason=f"Fitted {card['model_id']}, {_reads_text_of(card, search_list)}. {why_kept}",
        parameters={
            **numbered,
            "row": card["model"], "predictor_set": card["predictor_set"],
            "predictors": predictors, "settings": settings_of(card),
            "rows_read": {part: count for part, count in rows_read.items() if count},
            **script_choices_of(card),
            "preparation": card.get("choices", {}).get(PREPARATION_STAGE, AS_IS),
            "filled": [name for name in predictors if name in fills],
            "run_made_predictors": bool(setup.get("features")
                                        or setup.get("interaction_names")),
            "search_list": search_list,
            "causal_graph": card.get("causal_graph"),
            "kernel_columns": card.get("kernel_columns"),
            "reads_components": space.get("kept_components") is not None})


def _reads_text_of(card: dict[str, object], search_list: str | None) -> str:
    """How many Predictors the model of `card` reads, and which list they are: the search's
    `search_list`, or the set its name ends in."""
    count = len(card["predictors"])
    if not count:
        return "which reads no Predictor"
    held = f"on {count_of(count, 'Predictor')}"
    if search_list is not None:
        interactions = ", with interactions" if card.get("interactions") else ""
        return f'{held}, the search\'s list "{search_list}"{interactions}'
    if card["predictor_set"] == EVERY_PREDICTOR:
        return f"{held}, every one offered"
    return f'{held}, the set named "{card["predictor_set"]}"'


def name_weight_files(log: list[LogRow], model: str, paths: list[str]) -> None:
    """Put the `paths` of a model's weights, in the run's folder, in each row of `log` that
    says the `model`, by its identifier, was fitted, kept or dropped. The runner writes them
    once the step has logged those rows."""
    for row in log:
        if row.model == model and row.action in ("model_fitted", "model_kept", "model_dropped"):
            row.parameters["weight_files"] = paths


def log_confirmation(target: str, inputs: StepInputs, result: StepResult) -> None:
    """Add to the Confirmation step's `result` a row for the scores of each model of `target`
    checked there."""
    _log_scores(result.log_rows, target, cards_of(inputs.earlier["models"]), result,
                part="confirmation")


def _log_scores(log: list[LogRow], target: str, cards: list[dict[str, object]],
                result: StepResult, *, part: str) -> None:
    """Add a row for the scores on `part` of each of the `cards`' models of `target` that
    `result` scores there."""
    prefix = SCORES_PREFIX if part == "validation" else CONFIRMED_SCORES
    table = artifact_of(result, artifact_id_of(prefix, target), missing_ok=True)
    if table is None:
        return
    for card in cards:
        if card["target"] != target:
            continue
        scores = published_scores_of({part: table.data}, card)
        if scores:
            record_action(log, "model_scored", target=target, model=card["model_id"],
                          evidence=table.id, parameters={"part": part, "scores": scores},
                          reason=f"Scored on the {part} part, on rows it wasn't fitted on.")


def published_scores_of(scores: dict[str, pd.DataFrame], card: dict[str, object]
                        ) -> list[dict[str, object]]:
    """Each score the run published of the model of `card`, from its `scores` tables by part,
    interval ends included. One class's has its `class`; a score of the whole Target, which a
    table repeats on each class's row, is given once. One with no finite value is left out,
    such as R squared where every row of a part holds the same Target value: there is no number
    to compare."""
    published = []
    for part, table in scores.items():
        rows = table[(table["row"] == card["model"])
                     & (table["predictor_set"] == card["predictor_set"])]
        names = list(table.columns)
        (last_label,) = [names.index(label) for label in _LAST_LABELS if label in names]
        for position, row in enumerate(rows.to_dict("records")):
            label = row.get("class", "")
            if pd.isna(label):
                label = ""
            for measure in names[last_label + 1:]:
                score = {"part": part, "measure": measure, "value": float(row[measure])}
                stem = measure.removesuffix("_low").removesuffix("_high")
                if label and stem not in _WHOLE_TARGET_SCORES:
                    score["class"] = label
                elif position > 0:
                    continue
                if math.isfinite(score["value"]):
                    published.append(score)
    return published


def _log_picks(log: list[LogRow], target: str, result: StepResult) -> None:
    """Add a row for the first model of each of the Target's leaderboards, one for each class
    of a Target of several, which says so where no model was shown to beat the baseline."""
    start = artifact_id_of("table:leaderboard", target)
    class_of = _class_of_each_board(target, result)
    for board in result.artifacts:
        if (board.id == start or board.id.startswith(f"{start}-")) and len(board.data):
            first = board.data["model_id"].iloc[0]
            note = _against_baseline_text_of(target, board.data, result)
            opening, parameters = first, {}
            if board.id in class_of:
                parameters = {"class": class_of[board.id]}
                opening = f"For the class {class_of[board.id]}, {first}"
            record_action(log, "model_picked", target=target, model=first, evidence=board.id,
                          parameters=parameters,
                          reason=f"{opening} ranks first on Validation, the part that chooses "
                                 f"the model. {_lead_text_of(board.data)} {note}".strip())


def _class_of_each_board(target: str, result: StepResult) -> dict[str, str]:
    """The class each leaderboard of a Target of several is for, by the leaderboard's id."""
    scores = artifact_of(result, artifact_id_of(SCORES_PREFIX, target), missing_ok=True)
    if scores is None or "class" not in scores.data:
        return {}
    labels = [str(label) for label in scores.data["class"].dropna().unique() if label != ""]
    return {artifact_id_of("table:leaderboard", target, label): label for label in labels}


def _lead_text_of(board: pd.DataFrame) -> str:
    """How far the first model of a leaderboard is ahead of the next one, by the score that
    ranks them, or that they tie, and whether their intervals overlap."""
    leading, *breakers = [ranked for ranked in RANKED_BY if ranked[0] in board]
    ranked = ranked_rows_of(board)
    first = ranked.iloc[0]
    column, words, larger_is_better = leading
    own = number_text(first[column])
    if len(ranked) == 1:
        return f"Its {words} is {own}. No other model has a rank."
    second = ranked.iloc[1]
    name = second["model_id"]
    if not math.isfinite(second[column]):
        return f"Its {words} is {own}. The next model, {name}, has none."
    if math.isclose(first[column], second[column], rel_tol=1e-9):
        return _tie_text_of(first, second, f"Its {words}, {own}, ties with that of {name}",
                            breakers)
    apart = signed_number_text(abs(first[column] - second[column]))
    better = "higher" if larger_is_better else "lower"
    text = (f"Its {words} is {own}. The next model, {name}, has {number_text(second[column])}, "
            f"so the first is {apart} {better}")
    if not second["tied_with_winner"]:
        text = f"{text}, which is better."
    else:
        text = (f"{text}. Their intervals overlap, so this doesn't show that the first is the "
                "better model.")
    return text


def _tie_text_of(first: pd.Series, second: pd.Series, opening: str,
                 breakers: list[tuple[str, str, bool | None]]) -> str:
    """`opening`, that the two first models tie, and what put the `first` before the `second`:
    one of the `breakers`, or only the order they were fitted in."""
    for column, words, _ in breakers:
        held = [float(row[column]) for row in (first, second)]
        if all(map(math.isfinite, held)) and not math.isclose(*map(abs, held), rel_tol=1e-9):
            nearest = "nearer 0" if column == "calibration" else "smaller"
            return (f"{opening}. The first has the {nearest} {words}, "
                    f"{signed_number_text(held[0])} against {signed_number_text(held[1])}.")
    return f"{opening}, and no other score it is ranked by differs. It was listed first."


def _against_baseline_text_of(target: str, board: pd.DataFrame, result: StepResult) -> str:
    """What the run showed of the Target's models against the baseline, as a sentence: nothing
    to say where one was shown to beat it."""
    if "harrell_c_low" in board:
        # The baseline gives every Unit the same risk, so its Harrell's C is 0.5.
        if (board["harrell_c_low"] > 0.5).any():
            return ""
        return ("No model was shown to beat the baseline: none has an interval for Harrell's C "
                "wholly above the baseline's 0.5.")
    judged = artifact_of(result, artifact_id_of(RULED_OUT, target), missing_ok=True)
    if judged is None or not judged.data["models"]:
        return "The search's rounds tested no model of this Target against the baseline."
    if all(found["dropped"] for found in judged.data["models"]):
        return "No model was shown to beat the baseline."
    return ""


def _log_warnings(log: list[LogRow], target: str, result: StepResult) -> None:
    """Add a row for each warning about the Target's fits."""
    warned = artifact_of(result, artifact_id_of("table:model-warnings", target),
                         missing_ok=True)
    if warned is not None:
        for warning in warned.data["warning"]:
            record_action(log, "warning_given", target=target, evidence=warned.id,
                          reason=as_sentence(warning))


def _log_node_gains(log: list[LogRow], target: str, result: StepResult) -> None:
    """Add a row for each Node's place in the order they are added to the model picked. The
    table the row names holds what each one adds."""
    gains = artifact_of(result, artifact_id_of(NODE_GAINS, target), missing_ok=True)
    if gains is None:
        return
    order = list(zip(gains.data["dataset"], gains.data["order_set_by"], strict=True))
    for place, (dataset, set_by) in enumerate(order, start=1):
        record_action(log, "node_compared", target=target, dataset=dataset, evidence=gains.id,
                      parameters={"place": place, "order_set_by": set_by},
                      reason=f"{dataset} is Node {number_text(place)} of "
                             f"{number_text(len(order))} in the order set by {set_by}. The "
                             "chosen model was fitted with its columns and those of each Node "
                             "before it.")
