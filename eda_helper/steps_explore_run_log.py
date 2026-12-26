"""explore's rows of the run log (`run_log`): what the Run plan, the dataset step, the models
step and the Confirmation step each chose, read from the step's own results as it ends, with
the values a Replay script needs to make a model again (`replay_recipe.recipe_from_log`).
"""

from __future__ import annotations

import math
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of, artifact_of
from .augmentation import _WORKING_BYTES as BALANCE_BYTES
from .cache import read_column_index
from .clean_dataset import (
    LEFT_OUT_COLUMN, PART_COLUMN, PARTS, CleanOrigin, read_clean_origin,
)
from .comparing import SCORES_PREFIX
from .intervals import confidence_of, interval_ends_of, resamples_of
from .model_cards import CARD_PREFIX, SMOTE_NEIGHBOURS, model_id_of, script_choices_of
from .read import raw_file_hashes
from .records import ArtifactData, LogRow, StepInputs, StepResult
from .reduction import _WORKING_BYTES as NEAREST_BYTES
from .run_file import SAMPLE_ROWS_SETTING
from .run_log import record_action
from .run_log.actions import PERSON
from .run_plan import BASELINE_ROW, KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID, SEARCH_PLAN_ID
from .run_summary import software_versions
from .search import (
    EVERY_PREDICTOR, FAMILY_STAGE, LIST_WORDS, NEIGHBOUR_MODEL, NEIGHBOUR_STAGE, PINNED_LIST,
    PREDICTORS_STAGE, REDUCED_LIST, budget_minutes_of, budget_text, loss_name_of,
)
from .segments import ranked_rows_of
from .steps_explore import (
    MODELS_PROFILE, NODE_GAINS, PROFILE, RULED_OUT, SEARCH_RUNGS, SEARCH_STAGES, SEED,
)
from .steps_explore_features import FEATURE_TABLE
from .steps_explore_interactions import INTERACTION_TESTS
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import (
    ELASTIC_NET_FOLDS, QUANTILE_SAMPLE_ROWS, SVM_C, SVR_C, SVR_EPSILON, TREE_LEAF_ROWS,
    TREE_LEAF_SHARE, ModelRows, model_row,
)
from .suite_transforms import DAY_OF_WEEK_ID
from .target_gate import TARGET_GATE
from .text import number_text, signed_number_text
from .wording import count_of, joined_as_list, level_words

LINKS_RECORD_PREFIX = "record:links-"
# How the id of the models' scores on the Confirmation part starts, before a Target's name.
CONFIRMED_SCORES = "table:confirmation-scores"
# The last of a scores table's columns before its measures: the Units scored, or the events seen
# for a time to event.
_LAST_LABELS = ("units", "events")
# The scores a table gives on each class's row that are of the whole Target.
_WHOLE_TARGET_SCORES = ("accuracy", "balanced_accuracy", "log_loss")
_ROTE_FEATURES = "rote features (Predictors made from a column, such as the month of a date)"
# What each stage of the search chooses, in words, but for those that choose a list.
_STAGE_WORDS = {"missing_values": "how to fill missing values",
                "rote_features": f"whether to read the {_ROTE_FEATURES}",
                "interactions": "how many interactions to read",
                "class_balance": "how to balance the classes for the fit"}
# What each Predictor list holds, with the two no stand-in tries.
_LIST_WORDS = {**LIST_WORDS, PINNED_LIST: "those in the Target's Markov blanket",
               REDUCED_LIST: "every Predictor, read through its principal components"}
# The rule that chooses a Predictor list, and the one that keeps a model.
_LIST_RULE = ("The search keeps the list of every Predictor unless another is shown "
              "better, by an interval for how much lower its loss is that lies wholly above 0. "
              "Where no such interval can be made, it takes the smallest loss.")
_KEEP_RULE = "A model stays only where that whole interval is above 0."
# Why k-nearest neighbours' check reads more columns than its list has Predictors.
_COLUMNS_RULE = ("A number Predictor is one of the columns the check read, and a category is "
                 "one for each of its levels but the first.")
# The columns prepare adds to a Clean dataset to say how the Split was drawn.
_SPLIT_COLUMNS = (PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN)
# The scores a leaderboard ranks by, in words: the first, then the one that breaks its ties.
# Each has whether a larger one is better; None where the nearest to 0 is.
RANKED_BY = (("harrell_c", "Harrell's C", True), ("median_error", "median error", False),
              ("p90_error", "90th-percentile error", False), ("auc", "AUC", True),
              ("calibration", "calibration", None))
# The scores table's column for each measure the rounds judge a model by.
_JUDGED_COLUMNS = {"mean absolute miss": "mean_absolute_error", "log loss": "log_loss",
                   "AUC": "auc"}


def _as_sentence(text: str) -> str:
    """`text` ending in a full stop."""
    return text if text.endswith(".") else f"{text}."


def _as_said(value: float | None) -> float | None:
    """`value` at the digits a row's sentence gives it, so that a choice made again whose
    numbers differ only by rounding says the same and adds no row."""
    if value is None or not math.isfinite(value):
        return None
    return float(number_text(value, pastable=True))


def _list_name_of(option: str, *, without_rote: bool, cycle: int) -> str:
    """The run log's one name for a Predictor list of the search. The search calls each cycle's
    lists the same, with and without the rote features, so the name says which it is."""
    name = f"{option} without rote features" if without_rote else option
    return f"{name} in cycle {number_text(cycle)}" if cycle > 1 else name


def _with_identifiers(text: str, target: str, fits: list[str]) -> str:
    """`text` with each of the `fits` it names, such as "ols (full)", by its identifier."""
    for name in fits:
        text = text.replace(name, model_id_of(target, name))
    return text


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
                          parameters={"check": row["Check"]}, reason=_as_sentence(row["Why"]))
    if times is not None:
        for row in times.data.to_dict("records"):
            record_action(result.log_rows, "known_time_read", target=row["Target"],
                          column=row["Predictor"], answer=row["Known"], evidence=times.id,
                          reason=_as_sentence(row["Why"]))
    if planned is not None:
        budget = budget_text(budget_minutes_of(inputs.run_file["suite"].get("budget")))
        fits = dict(zip(planned.data["stage"], planned.data["fits"], strict=True))
        record_action(result.log_rows, "search_budgeted", answer=budget, evidence=planned.id,
                      parameters={"budget": budget, "planned_fits": fits},
                      reason=f"The search has {budget} for each Target, which it reads as a "
                             "number of fits. planned_fits has the fits planned at each stage.")


def log_datasets(inputs: StepInputs, result: StepResult) -> None:
    """Add to the dataset step's `result` a row for each Clean dataset the Run file names, each
    link used, each dataset left out, each Target and each category read by its top levels."""
    rows = result.log_rows
    names = inputs.run_file["inputs"]["clean_datasets"]
    for name in names:
        _log_dataset(rows, inputs.study_folder / name, is_one_of_several=len(names) > 1)
    for artifact in result.artifacts:
        if artifact.id.startswith(LINKS_RECORD_PREFIX):
            _log_links(rows, artifact)
    for artifact in result.artifacts:
        if artifact.id.startswith(f"{PROFILE}-"):
            _log_target(rows, artifact)
            _log_not_offered(rows, inputs, artifact.data)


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
        rows, "dataset_used", dataset=folder.name,
        reason="The Run file names this Clean dataset.",
        parameters={"sources": sources, "has_left_out": LEFT_OUT_COLUMN in saved,
                    "has_weights": WEIGHT_COLUMN in saved,
                    "cleaning_scripts": [script.file_name for script in origin.scripts],
                    "is_one_of_several": is_one_of_several})


def _saved_columns_of(origin: CleanOrigin) -> set[str]:
    """Every column of the Clean dataset."""
    return {entry["name"] for entry in read_column_index(origin.folder)["columns"]}


def _log_links(rows: list[LogRow], record: ArtifactData) -> None:
    """Add a row for each link of `record`, and one for each dataset it leaves out."""
    for link in record.data["links"]:
        keys = joined_as_list(link["keys"])
        when = "The Run file says that its values never change."
        if link["known_at"] is not None:
            when = f"Only values known by the row's cutoff are read, by {link['known_at']}."
        record_action(rows, "link_used", dataset=link["dataset"], evidence=record.id,
                      parameters={"keys": link["keys"], "columns": link["columns"],
                                  "known_at": link["known_at"]},
                      reason=f"Its rows are matched to the Target's by {keys}. {when}")
    for warning in record.data["left_out"]:
        record_action(rows, "dataset_left_out", evidence=record.id,
                      parameters={"left_out": warning}, reason=_as_sentence(warning))


def _log_target(rows: list[LogRow], profile: ArtifactData) -> None:
    """Add a row for a Target, from its explore `profile`, and one for each category read by its
    most common levels."""
    read = profile.data
    record_action(rows, "target_read", target=read["target"],
                  dataset=read["dataset"], evidence=profile.id,
                  parameters={"target_type": read["target_type"], "unit_key": read["unit_key"],
                              "time_to_event": read["time_to_event"]},
                  reason="The Run file's Objective names this Target.")
    for name, kept in read["top_levels"].items():
        levels = count_of(len(kept["levels"]), "most common level")
        record_action(rows, "levels_kept", target=read["target"], column=name,
                      evidence=profile.id,
                      parameters={"levels": len(kept["levels"]), "other": kept["other"]},
                      reason=f"A Decision in prepare kept its {levels}. The rest are read as "
                             f"\"{kept['other']}\".")


def _log_not_offered(rows: list[LogRow], inputs: StepInputs, read: dict[str, object]) -> None:
    """Add a row for the columns of a Target's Clean dataset the Run file doesn't offer it, from
    its explore profile `read`."""
    target = read["target"]
    needed = {target, read["unit_key"], *(read["time_to_event"] or {}).values(),
              *_SPLIT_COLUMNS, *read["predictors"]}
    for named in inputs.run_file["objective"]["targets"]:
        if named.get("target") == target:
            needed.update(named.get("predictors", []))
    index = read_column_index(inputs.study_folder / str(read["dataset"]))
    columns = [entry["name"] for entry in index["columns"] if entry["name"] not in needed]
    if columns:
        record_action(rows, "columns_not_offered", by=PERSON, target=target,
                      dataset=read["dataset"], parameters={"columns": columns},
                      reason=f"The Run file's Objective doesn't name them as Predictors of "
                             f"{target}.")


# --- The models -------------------------------------------------------------------------------


def log_models(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
               setup: dict[str, object], result: StepResult) -> None:
    """Add to `result`, one Target's models, a row for each thing chosen on the way to them:
    what they read (`rows`), the search and its rounds, each fit with its scores, the model
    picked, each warning and what each Node adds. `setup` is the models step's record."""
    log = result.log_rows
    cards = _cards_of(result)
    _log_columns(log, inputs, profile, setup, cards, indicators={
        fill.indicator for fill in rows.fills})
    _log_features(log, setup)
    _log_what_is_read(log, rows.target, result)
    _log_constants(log, inputs, rows.target)
    _log_search(log, rows, setup, result, cards)
    rows_read = _rows_by_part_of(rows)
    graph_rows_read = {}
    if any(card.get("causal_graph") for card in cards):
        graph_rows_read = _rows_by_part_of(rows.graph_rows)
    for card in cards:
        _log_fit(log, card, setup, graph_rows_read if card.get("causal_graph") else rows_read)
    _log_judged_models(log, rows.target, setup, result)
    _log_scores(log, rows.target, cards, result, part="validation")
    _log_picks(log, rows.target, result)
    _log_warnings(log, rows.target, result)
    _log_node_gains(log, rows.target, result)


def _rows_by_part_of(rows: ModelRows) -> dict[str, int]:
    """How many of `rows` each part of the Split holds."""
    return {part: int((rows.part == number).sum()) for number, part in enumerate(PARTS)}


def log_time_to_event_models(inputs: StepInputs, profile: dict[str, object],
                             rows_read: dict[str, int], result: StepResult) -> None:
    """Add to `result`, a time-to-event Target's models, a row for each fit with its scores, the
    model picked and each warning. They all read `rows_read`, a count for each part. The
    baseline has no Model card, so its row of the scores stands in."""
    log = result.log_rows
    target = str(profile["target"])
    cards = _cards_of(result)
    carded = {card["model_id"] for card in cards}
    for scored in artifact_of(result, artifact_id_of(SCORES_PREFIX, target)).data.to_dict(
            "records"):
        name = model_id_of(target, scored["model"])
        if name not in carded:
            cards.append({"target": target, "model_id": name, "model": scored["row"],
                          "predictor_set": scored["predictor_set"], "predictors": [],
                          "settings": []})
    _log_columns(log, inputs, profile, {}, cards, indicators=set())
    _log_constants(log, inputs, target)
    for card in cards:
        _log_fit(log, card, {}, rows_read)
    _log_scores(log, target, cards, result, part="validation")
    _log_picks(log, target, result)
    _log_warnings(log, target, result)


def _cards_of(result: StepResult) -> list[dict[str, object]]:
    """Each Model card in `result`, in order."""
    return [artifact.data for artifact in result.artifacts
            if artifact.id.startswith(f"{CARD_PREFIX}:")]


def _log_columns(log: list[LogRow], inputs: StepInputs, profile: dict[str, object],
                 setup: dict[str, object], cards: list[dict[str, object]],
                 indicators: set[str | None]) -> None:
    """Add a row for each column of the Clean dataset the models of `cards` read, or one of
    their features is made from: its type as prepare kept it, the date it is the day of the week
    of, and what else prepare did to it. An interaction's column and a fill's indicator (one of
    `indicators`) are made while fitting, so they have none."""
    origin = read_clean_origin(inputs.study_folder / str(profile["dataset"]))
    saved = _saved_columns_of(origin)
    made = indicators | _made_while_fitting(setup, cards)
    reasons = _column_reasons_of(profile, setup, cards)
    dates = {name: _date_of_day(origin, name)
             for name in _columns_wanted(profile, setup, cards) if name not in made}
    for name, date in dates.items():
        _log_column(log, origin, profile, name, saved, reason=reasons[name], date=date)
    for date in dict.fromkeys(dates.values()):
        if date is not None and date not in dates:
            _log_column(log, origin, profile, date, saved, date=None,
                        reason="No model reads it as it is. The day of the week is made from "
                               "it.")


def _column_reasons_of(profile: dict[str, object], setup: dict[str, object],
                       cards: list[dict[str, object]]) -> dict[str, str]:
    """Why a Target's models need each column of `_columns_wanted`, as a sentence."""
    target = profile["target"]
    reasons = {}
    for item in setup.get("features", []):
        for name in item["sources"]:
            reasons[name] = "No model reads it as it is. A Predictor is made from it."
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
    return reasons


def _made_while_fitting(setup: dict[str, object], cards: list[dict[str, object]]) -> set[str]:
    """The name of each feature of `setup` and of each interaction's column on a card."""
    made = set()
    for item in setup.get("features", []):
        made.update(item["names"])
    for card in cards:
        for item in card.get("interactions", []):
            made.update(item["made"])
    return made


def _columns_wanted(profile: dict[str, object], setup: dict[str, object],
                    cards: list[dict[str, object]]) -> list[str]:
    """The Target's columns, its Unit key, each Predictor of `cards` and each column a feature
    of `setup` is made from."""
    names = {profile["target"]: None}
    if profile["time_to_event"]:
        names = dict.fromkeys(profile["time_to_event"].values())
    if profile["unit_key"] is not None:
        names[profile["unit_key"]] = None
    for card in cards:
        names |= dict.fromkeys(each["name"] for each in card["predictors"])
    for item in setup.get("features", []):
        names |= dict.fromkeys(item["sources"])
    return list(names)


def _date_of_day(origin: CleanOrigin, column: str) -> str | None:
    """The date `column` is the day of the week of, or None where prepare didn't make it so."""
    for entry in origin.lineage:
        if entry.column == column and str(entry.decision_id).startswith(DAY_OF_WEEK_ID):
            return str(entry.decision_id).removeprefix(DAY_OF_WEEK_ID)
    return None


def _log_column(log: list[LogRow], origin: CleanOrigin, profile: dict[str, object], name: str,
                saved: set[str], *, reason: str, date: str | None) -> None:
    """Add the row of the column `name`, for the `reason` the models need it, made from `date`
    where that is one."""
    changes = [entry.reason for entry in origin.lineage
               if entry.column == name and not entry.left_as_it_was and date is None
               and not str(entry.decision_id).startswith(("type:", "missing:"))]
    if date is not None:
        reason = f"{reason} It is the day of the week of {date}, which prepare made."
    record_action(log, "column_read", target=str(profile["target"]), column=name,
                  dataset=origin.folder.name, reason=reason,
                  parameters={"type": origin.types.get(name, {}),
                              "sources": [] if date is None else [date],
                              "is_in_dataset": name in saved, "changes": changes,
                              "read_as": profile["types"].get(name)})


def _log_features(log: list[LogRow], setup: dict[str, object]) -> None:
    """Add a row for each Predictor explore made, with the settings a script needs. The edges
    of bins and the counts of levels are worked out again from the Training rows."""
    target = setup["target"]
    for item in setup["features"]:
        fitted = item["parameters"]
        settings = {}
        if "threshold" in fitted:
            settings["threshold"] = fitted["threshold"]
        if item["kind"] == "quantile bins":
            settings["bins"] = len(fitted["edges"]) - 1
        for name in item["names"]:
            record_action(log, "feature_made", target=target, column=name,
                          evidence=artifact_id_of(FEATURE_TABLE, target),
                          parameters={"kind": item["kind"], "sources": item["sources"],
                                      "settings": settings,
                                      "fills_its_source": "source_fill" in fitted},
                          reason=f"Made from {joined_as_list(list(item['sources']))} "
                                 f"({item['kind']}) for the models to read.")


def _log_what_is_read(log: list[LogRow], target: str, result: StepResult) -> None:
    """Add a row for each fill, each part's rows left out, and the interactions tried."""
    fills = artifact_of(result, artifact_id_of("table:model-fills", target), missing_ok=True)
    if fills is not None:
        for fill in fills.data.to_dict("records"):
            record_action(log, "fill_chosen", target=target, column=fill["predictor"],
                          answer=fill["fill"], evidence=fills.id,
                          parameters={"filled_rows": fill["rows"],
                                      "indicator": fill["indicator"]},
                          reason=f"The models read {count_of(fill['rows'], 'row')} with a "
                                 "missing value of it filled.")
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
                                 "by the Split.")
    tried = artifact_of(result, artifact_id_of(INTERACTION_TESTS, target), missing_ok=True)
    if tried is not None:
        kept = tried.data.loc[tried.data["kept"].astype(bool), "name"].tolist()
        record_action(log, "interactions_read", target=target, answer=str(len(kept)),
                      evidence=tried.id, parameters={"kept": kept, "tried": len(tried.data)},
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
            "nearest_bytes": NEAREST_BYTES, "resamples": resamples_of(level),
            "interval_ends": list(interval_ends_of(level))}})


# --- The search -------------------------------------------------------------------------------


def _log_search(log: list[LogRow], rows: ModelRows, setup: dict[str, object],
                result: StepResult, cards: list[dict[str, object]]) -> None:
    """Add a row for the Target gate, one for what each stage chose for each stand-in model, and
    one for each searched model's settings."""
    target = rows.target
    gate = artifact_of(result, artifact_id_of(TARGET_GATE, target), missing_ok=True)
    if gate is not None:
        found = gate.data
        reason = found["why_not"]
        if not reason:
            reason = found["why_not_within"]
        if found["p"] is not None:
            reason = (f"{number_text(found['at_least_as_good'])} of "
                      f"{count_of(found['copies'], 'shuffle')} of {target} did at least as "
                      f"well as its real values (p = {number_text(found['p'])}).")
        record_action(log, "target_gate_read", target=target, evidence=gate.id,
                      parameters={"p": found["p"], "copies": found["copies"],
                                  "p_within": found["p_within"]}, reason=_as_sentence(reason))
    measure = loss_name_of(rows.target_type)
    stages = artifact_of(result, artifact_id_of(SEARCH_STAGES, target), missing_ok=True)
    if stages is not None:
        family_lists = setup["search"].get("family_lists", {})
        neighbours = family_lists.get(model_row(NEIGHBOUR_MODEL).family, {})
        cycle = _cycles_of(target, result)
        for (stage, stand_in), tried in stages.data.groupby(["stage", "stand_in"], sort=False):
            _log_stage(log, target, stages.id, stage, stand_in, tried, measure=measure,
                       cycle=cycle, made=_features_made_in(setup),
                       neighbours_left_out=neighbours.get("columns_left_out", []))
        _log_family_lists(log, target, family_lists,
                          has_neighbour_stage=(stages.data["stage"] == NEIGHBOUR_STAGE).any())
    rungs = artifact_of(result, artifact_id_of(SEARCH_RUNGS, target), missing_ok=True)
    searched = {model_id_of(target, item["name"]): item["name"]
                for item in setup["search"]["candidates"]}
    for card in cards:
        if card["model_id"] in searched and rungs is not None:
            entered = rungs.data[(rungs.data["model"] == card["model"])
                                 & (rungs.data["rung"] == rungs.data["rung"].min())]
            tried = int(entered["entered"].sum())
            loss = setup["search"]["taken"][searched[card["model_id"]]]["loss"]
            record_action(log, "settings_chosen", target=target, model=card["model_id"],
                          evidence=rungs.id,
                          parameters={"settings": _settings_of(card), "tried": tried,
                                      "loss": _as_said(loss)},
                          reason=_settings_reason_of(card["model"], tried, loss, measure))


def _features_made_in(setup: dict[str, object]) -> list[str]:
    """The name of each Predictor explore made, in order."""
    return list(chain.from_iterable(item["names"] for item in setup.get("features", [])))


def _log_family_lists(log: list[LogRow], target: str,
                      family_lists: dict[str, dict[str, object]], *,
                      has_neighbour_stage: bool) -> None:
    """Add a row for the list each Family's models read, but k-nearest neighbours' own where
    its stage has a row."""
    own = model_row(NEIGHBOUR_MODEL).family if has_neighbour_stage else None
    for family, found in family_lists.items():
        if family == own:
            continue
        chosen, cycle = found["family_list"], found["cycle"]
        meaning = ""
        if chosen != EVERY_PREDICTOR:
            meaning = f" The {chosen} list is {_LIST_WORDS[chosen]}."
        record_action(
            log, "predictor_list_chosen", target=target,
            answer=_list_name_of(chosen, without_rote=False, cycle=cycle),
            evidence=artifact_id_of(MODELS_PROFILE, target),
            parameters={"stage": FAMILY_STAGE, "family": family,
                        "compared_with": [_list_name_of(other, without_rote=False, cycle=cycle)
                                          for other in found["compared_with"]],
                        "columns_left_out": found["columns_left_out"]},
            reason=f"{found['reason']}{meaning} The {family} models that the search fits read "
                   "this list, less the rote features where the search turned those off for "
                   "them.")


def _cycles_of(target: str, result: StepResult) -> int:
    """How many times the search went over its lists. Its stages' table is the last one's."""
    judged = artifact_of(result, artifact_id_of(RULED_OUT, target), missing_ok=True)
    return 1 if judged is None else max(len(judged.data["cycles"]), 1)


def _settings_reason_of(model: str, tried: int, loss: float | None, measure: str) -> str:
    """Why a searched model has the settings it has: how many groups of settings were `tried`,
    and the Validation `loss`, in `measure`, of the one taken."""
    if tried == 0:
        return f"The Run file pins {model}, so the search tried no other settings of it."
    if tried == 1:
        return (f"The search tried 1 group of settings for {model}, so nothing was compared.")
    return (f"The search tried {number_text(tried)} groups of settings for {model} in rounds, "
            "and takes the one with the smallest Validation loss in the last round any of them "
            f"reached. This one's loss (the {measure}) was {number_text(loss)}.")


def _log_stage(log: list[LogRow], target: str, evidence: str, stage: str, stand_in: str,
               tried: pd.DataFrame, *, measure: str, cycle: int, made: list[str],
               neighbours_left_out: list[str]) -> None:
    """Add a row for the option the `stage` chose for `stand_in`, of those `tried`, each with
    its Validation loss in `measure`. A Predictor list is named for its `cycle`. `made` names
    the Predictors explore made, which a model can go without, and `neighbours_left_out` those
    k-nearest neighbours' own list leaves out."""
    names = tried["option"].astype(str).tolist()
    is_list = stage in (PREDICTORS_STAGE, NEIGHBOUR_STAGE)
    if is_list:
        names = [_list_name_of(row["option"], cycle=cycle,
                               without_rote=bool(row["rote_features_left_out"]))
                 for row in tried.to_dict("records")]
    losses = dict(zip(names, tried["validation_score"], strict=True))
    for place in np.flatnonzero(tried["chosen"].astype(bool)):
        chosen = names[place]
        others = {name: loss for name, loss in losses.items() if name != chosen}
        parameters = {"stage": stage, "stand_in": stand_in, "compared_with": list(others),
                      "losses": {name: _as_said(loss) for name, loss in losses.items()}}
        scored = _scores_text_of(losses[chosen], others, measure,
                                 meant=dict(zip(names, tried["option"], strict=True)))
        if is_list:
            held = _list_text_of(tried.iloc[place])
            reason = f"{stand_in} chose a list of Predictors. This one is {held}. {scored}"
            if others:
                reason = f"{reason} {_LIST_RULE}"
            if stage == NEIGHBOUR_STAGE:
                parameters["columns_left_out"] = neighbours_left_out
            else:
                reason = (f"{reason} The models the search fits read their Family's list, "
                          "which has a row of its own.")
            record_action(log, "predictor_list_chosen", target=target, answer=chosen,
                          evidence=evidence, parameters=parameters, reason=reason)
            continue
        reason = (f"{stand_in} chose {_STAGE_WORDS[stage]}, for the models that take its "
                  f"choice. {scored}")
        if others:
            reason = f"{reason} The search takes the smallest loss here."
        if stage == "rote_features" and chosen == "off":
            reason = f"{reason} It chose to go without them."
            parameters["columns_left_out"] = made
        record_action(log, "search_option_chosen", target=target, answer=chosen,
                      evidence=evidence, parameters=parameters, reason=reason)


def _scores_text_of(loss: float, others: dict[str, float], measure: str,
                    meant: dict[str, str]) -> str:
    """The Validation `loss`, in `measure`, of the option chosen, and the smallest of the
    `others`', as sentences. `meant` gives the search's own name for each, which says what a
    Predictor list holds."""
    if not others:
        return "It was the only one tried, so nothing was compared."
    best = min(others, key=others.get)
    smallest = "The other's" if len(others) == 1 else "The smallest of the others'"
    return (f"Its Validation loss (the {measure}) was {number_text(loss)}. {smallest} was "
            f'{number_text(others[best])}, with "{best}"{_meaning_of(meant[best])}.')


def _meaning_of(option: str) -> str:
    """What the search's Predictor list `option` holds, in brackets; none for another
    option."""
    return f" ({_LIST_WORDS[option]})" if option in _LIST_WORDS else ""


def _list_text_of(row: pd.Series) -> str:
    """What the Predictor list in a `row` of the stages' table holds, with its count."""
    held = _LIST_WORDS[row["option"]]
    if row["rote_features_left_out"]:
        held = f"{held}, without the {_ROTE_FEATURES}"
    return f"{held}: {count_of(int(row['predictor_count']), 'Predictor')}"


def _log_judged_models(log: list[LogRow], target: str, setup: dict[str, object],
                       result: StepResult) -> None:
    """Add a row for each fit refused, each comparison of two Predictor lists, each Predictor
    the rounds removed, each model they kept or dropped, and each fit left out of the
    ranking."""
    evidence = artifact_id_of(MODELS_PROFILE, target)
    refusals, ruled_out = setup.get("refusals", {}), setup.get("ruled_out", {})
    named = list(dict.fromkeys([*refusals, *ruled_out]))
    refused_by_check = {card["model_id"] for card in _cards_of(result)
                        if card.get("refused_by_neighbour_check")}
    for name, why in refusals.items():
        model = model_id_of(target, name)
        reason = _as_sentence(_with_identifiers(why, target, named))
        if model in refused_by_check and "principal component" not in why:
            reason = f"{reason} {_COLUMNS_RULE}"
        record_action(log, "model_refused" if model in refused_by_check else "model_not_scored",
                      target=target, model=model, evidence=evidence, reason=reason)
    judged = artifact_of(result, artifact_id_of(RULED_OUT, target), missing_ok=True)
    if judged is not None:
        named = list(dict.fromkeys(
            [*named, *(found["fit"] for found in judged.data["models"])]))
        for made in judged.data["list_comparisons"]:
            _log_list_comparison(log, target, judged.id, made)
        for number, cycle in enumerate(judged.data["cycles"], start=1):
            for name in cycle["removed"]:
                record_action(log, "predictor_removed", target=target, column=name,
                              evidence=judged.id, parameters={"cycle": number},
                              reason=f"After cycle {number} of the search, no Predictor screen "
                                     "kept it and no model the search kept was shown to need "
                                     "it.")
        for found in judged.data["models"]:
            is_dropped = found["dropped"]
            model = model_id_of(target, found["fit"])
            record_action(
                log, "model_dropped" if is_dropped else "model_kept", target=target,
                model=model, evidence=judged.id,
                parameters={name: _as_said(found[name])
                            for name in ("gain", "gain_low", "gain_high")},
                reason=_judged_reason_of(found, model, judged.data["measure"]))
    for name, why in ruled_out.items():
        reason = _dropped_with_its_model(name, target, result)
        if not reason:
            reason = _as_sentence(_with_identifiers(why, target, named))
        record_action(log, "model_unranked", target=target, model=model_id_of(target, name),
                      evidence=evidence, reason=reason)


def _dropped_with_its_model(name: str, target: str, result: StepResult) -> str:
    """Why the fit `name` has no rank where the rounds dropped its model, with the fit's own
    score where another fit of the model was the one judged; empty where they didn't drop it."""
    judged = artifact_of(result, artifact_id_of(RULED_OUT, target), missing_ok=True)
    if judged is None:
        return ""
    for found in judged.data["models"]:
        if not found["dropped"] or not name.startswith(f"{found['model']} ("):
            continue
        without = "It has no importance intervals and no Segment tables."
        model = model_id_of(target, name)
        if name == found["fit"]:
            return f"{model} has no rank, since the search dropped its model. {without}"
        own = _own_score_text_of(name, target, judged.data["measure"], result)
        return (f"{model} has no rank, since the search dropped its model, {found['model']}, "
                f"judged by its best fit, {model_id_of(target, found['fit'])}. "
                f"{own}{without}")
    return ""


def _own_score_text_of(name: str, target: str, measure: str, result: StepResult) -> str:
    """The score of the fit `name` on Validation by the `measure` the rounds judge by, beside
    the baseline's, as a sentence; empty where the scores hold none."""
    scores = artifact_of(result, artifact_id_of(SCORES_PREFIX, target), missing_ok=True)
    column = _JUDGED_COLUMNS.get(measure)
    if scores is None or column not in scores.data:
        return ""
    own = scores.data.loc[scores.data["model"] == name, column]
    baseline = scores.data.loc[scores.data["row"] == BASELINE_ROW, column]
    if own.empty or baseline.empty:
        return ""
    return (f"This fit's own {measure} on Validation was {number_text(own.iloc[0])}, against "
            f"the baseline's {number_text(baseline.iloc[0])}. ")


def _log_list_comparison(log: list[LogRow], target: str, evidence: str,
                         made: dict[str, object]) -> None:
    """Add a row for the list taken of two compared: the one the search had, unless the other's
    gain has an interval wholly above 0."""
    current, alternative = (
        _list_name_of(made[name], without_rote=made["rote_features_left_out"],
                      cycle=made["cycle"]) for name in ("current_list", "alternative_list"))
    taken, other, shown = current, alternative, "isn't shown better"
    if made["gain_low"] > 0:
        taken, other, shown = alternative, current, "is shown better"
    held = _meaning_of(made["alternative_list"])
    record_action(log, "predictor_list_chosen", target=target, answer=taken, evidence=evidence,
                  parameters={"model": made["model"], "compared_with": [other],
                              "gain": _as_said(made["gain"]),
                              "gain_low": _as_said(made["gain_low"]),
                              "gain_high": _as_said(made["gain_high"]), "cycle": made["cycle"]},
                  reason=f'On Validation, "{alternative}"{held} {shown} than "{current}" for '
                         f"{made['model']}: its loss is {signed_number_text(made['gain'])} "
                         f"lower, with an interval from {signed_number_text(made['gain_low'])} "
                         f"to {signed_number_text(made['gain_high'])}. The search changes its "
                         "list only for an interval wholly above 0.")


def _judged_reason_of(found: dict[str, object], fit: str, measure: str) -> str:
    """Why the rounds kept or dropped a model, judged by its best `fit`, an identifier, with
    that fit's gain over the baseline in the `measure` they judge by."""
    done = "dropped" if found["dropped"] else "kept"
    judged = f"The search {done} the model {found['model']}, judged by its best fit, {fit}."
    if found["gain"] is None or found["gain_low"] is None:
        return (f"{judged} The fit couldn't be compared with the baseline on Validation, and a "
                "model stays only where it is shown better.")
    than_baseline = "It did worse than the baseline there. " if found["gain"] < 0 else ""
    return (f"{judged} On Validation, that fit's gain over the baseline in {measure} is "
            f"{signed_number_text(found['gain'])} "
            f"({level_words(found['gain_level'], 'interval')} "
            f"{signed_number_text(found['gain_low'])} to "
            f"{signed_number_text(found['gain_high'])}). {than_baseline}{_KEEP_RULE}")


# --- The fits ---------------------------------------------------------------------------------


def _settings_of(card: dict[str, object]) -> dict[str, object]:
    """Each setting of the model of `card`, by name."""
    return {entry["setting"]: entry["value"] for entry in card["settings"]}


def _log_fit(log: list[LogRow], card: dict[str, object], setup: dict[str, object],
             rows_read: dict[str, int]) -> None:
    """Add the row of one fit: all of its Model `card` that a script needs to fit it again, and
    how many rows of each part it read."""
    predictors = [each["name"] for each in card["predictors"]]
    fills = setup.get("fills", {})
    space = card.get("neighbour_space", {})
    search_list = _search_list_of(card, setup)
    record_action(
        log, "model_fitted", target=card["target"], model=card["model_id"],
        reason=f"Fitted {card['model_id']}, {_reads_text_of(card, search_list)}.",
        parameters={
            "row": card["model"], "predictor_set": card["predictor_set"],
            "predictors": predictors, "settings": _settings_of(card),
            "rows_read": {part: count for part, count in rows_read.items() if count},
            **script_choices_of(card),
            "filled": [name for name in predictors if name in fills],
            "run_made_predictors": bool(setup.get("features")
                                        or setup.get("interaction_names")),
            "search_list": search_list,
            "causal_graph": card.get("causal_graph"),
            "kernel_columns": card.get("kernel_columns"),
            "reads_components": space.get("kept_components") is not None})


def _search_list_of(card: dict[str, object], setup: dict[str, object]) -> str | None:
    """The run log's name for the search's list the model of `card` was fitted on, or None for
    a fit the search didn't make."""
    search = setup.get("search", {})
    names = {model_id_of(card["target"], item["name"]): item["name"]
             for item in search.get("candidates", [])}
    if card["model_id"] not in names:
        return None
    name = names[card["model_id"]]
    choices = search["choices"][name]
    without_rote = bool(setup.get("features")) and choices.get("rote_features") == "off"
    return _list_name_of(choices[PREDICTORS_STAGE], without_rote=without_rote,
                         cycle=search["taken"][name]["cycle"])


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
    _log_scores(result.log_rows, target, _cards_of(inputs.earlier["models"]), result,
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
            f"so the first is {apart} {better}, which is better.")
    if second["tied_with_winner"]:
        text = (f"{text} Their intervals overlap, so this doesn't show that the first is the "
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
                          reason=_as_sentence(warning))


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
