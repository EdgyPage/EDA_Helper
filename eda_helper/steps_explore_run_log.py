"""explore's rows of the run log (`run_log`): what the Run plan, the dataset step, the models
step and the Confirmation step each chose, read from the step's own results as it ends, with
the values a Replay script needs to make a model again (`replay_recipe.recipe_from_log`).
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from .artifacts import artifact_id_of, artifact_of
from .augmentation import _WORKING_BYTES as BALANCE_BYTES
from .cache import read_column_index
from .clean_dataset import LEFT_OUT_COLUMN, PARTS, CleanOrigin, read_clean_origin
from .comparing import SCORES_PREFIX
from .intervals import confidence_of, interval_ends_of, resamples_of
from .model_cards import CARD_PREFIX, SMOTE_NEIGHBOURS, model_id_of, script_choices_of
from .read import raw_file_hashes
from .records import ArtifactData, LogRow, StepInputs, StepResult
from .reduction import _WORKING_BYTES as NEAREST_BYTES
from .run_file import SAMPLE_ROWS_SETTING
from .run_log import record_action
from .run_plan import KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID, SEARCH_PLAN_ID
from .run_summary import software_versions
from .search import PREDICTORS_STAGE, budget_minutes_of, budget_text
from .steps_explore import (
    MODELS_PROFILE, NODE_GAINS, PROFILE, RULED_OUT, SEARCH_RUNGS, SEARCH_STAGES, SEED,
)
from .steps_explore_features import FEATURE_TABLE
from .steps_explore_interactions import INTERACTION_TESTS
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import (
    ELASTIC_NET_FOLDS, QUANTILE_SAMPLE_ROWS, SVM_C, SVR_C, SVR_EPSILON, TREE_LEAF_ROWS,
    TREE_LEAF_SHARE, ModelRows,
)
from .suite_transforms import DAY_OF_WEEK_ID
from .target_gate import TARGET_GATE
from .text import number_text
from .wording import count_of, joined_as_list, level_words

LINKS_RECORD_PREFIX = "record:links-"
# How the id of the models' scores on the Confirmation part starts, before a Target's name.
CONFIRMED_SCORES = "table:confirmation-scores"
# The last of a scores table's columns before its measures: the Units scored, or the events seen
# for a time to event.
_LAST_LABELS = ("units", "events")
# The scores a table gives on each class's row that are of the whole Target.
_WHOLE_TARGET_SCORES = ("accuracy", "balanced_accuracy", "log_loss")


def _as_sentence(text: str) -> str:
    """`text` ending in a full stop."""
    return text if text.endswith(".") else f"{text}."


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
    _log_search(log, rows.target, setup, result, cards)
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
    dates = {name: _date_of_day(origin, name)
             for name in _columns_wanted(profile, setup, cards) if name not in made}
    for name, date in dates.items():
        _log_column(log, origin, profile, name, saved, date=date)
    for date in dict.fromkeys(dates.values()):
        if date is not None and date not in dates:
            _log_column(log, origin, profile, date, saved, date=None)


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
                saved: set[str], *, date: str | None) -> None:
    """Add the row of the column `name`, made from `date` where that is one."""
    changes = [entry.reason for entry in origin.lineage
               if entry.column == name and not entry.left_as_it_was and date is None
               and not str(entry.decision_id).startswith(("type:", "missing:"))]
    reason = f"A model of {profile['target']} reads it, or a Predictor is made from it."
    if date is not None:
        reason = f"It is the day of the week of {date}, which prepare made."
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


def _log_search(log: list[LogRow], target: str, setup: dict[str, object], result: StepResult,
                cards: list[dict[str, object]]) -> None:
    """Add a row for the Target gate, one for what each stage chose for each stand-in model, and
    one for each searched model's settings."""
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
    stages = artifact_of(result, artifact_id_of(SEARCH_STAGES, target), missing_ok=True)
    if stages is not None:
        for (stage, stand_in), tried in stages.data.groupby(["stage", "stand_in"], sort=False):
            _log_stage(log, target, stages.id, stage, stand_in, tried)
    rungs = artifact_of(result, artifact_id_of(SEARCH_RUNGS, target), missing_ok=True)
    searched = {model_id_of(target, item["name"])
                for item in setup["search"]["candidates"]}
    for card in cards:
        if card["model_id"] in searched and rungs is not None:
            entered = rungs.data[(rungs.data["model"] == card["model"])
                                 & (rungs.data["rung"] == rungs.data["rung"].min())]
            tried = int(entered["entered"].sum())
            record_action(log, "settings_chosen", target=target, model=card["model_id"],
                          evidence=rungs.id,
                          parameters={"settings": _settings_of(card), "tried": tried},
                          reason=_settings_reason_of(card["model"], tried))


def _settings_reason_of(model: str, tried: int) -> str:
    """Why a searched model has the settings it has."""
    if tried == 0:
        return f"The Run file pins {model}, so the search tried no other settings of it."
    return (f"The best of {count_of(tried, 'candidate')} of {model} the search tried on "
            "Validation.")


def _log_stage(log: list[LogRow], target: str, evidence: str, stage: str, stand_in: str,
               tried: pd.DataFrame) -> None:
    """Add a row for the option the `stage` chose for `stand_in`, of those `tried`."""
    options = list(dict.fromkeys(tried["option"]))
    action = "search_option_chosen"
    if stage == PREDICTORS_STAGE:
        action = "predictor_list_chosen"
    for chosen in tried.loc[tried["chosen"].astype(bool), "option"].drop_duplicates():
        record_action(
            log, action, target=target, answer=chosen, evidence=evidence,
            parameters={"stage": stage, "stand_in": stand_in,
                        "compared_with": [name for name in options if name != chosen]},
            reason=f"{stand_in} was fitted with each option and scored on Validation, and the "
                   "search's rule for this stage took this one.")


def _log_judged_models(log: list[LogRow], target: str, setup: dict[str, object],
                       result: StepResult) -> None:
    """Add a row for each fit refused, each comparison of two Predictor lists, each Predictor
    the rounds removed, each model they kept or dropped, and each fit left out of the
    ranking."""
    evidence = artifact_id_of(MODELS_PROFILE, target)
    for name, why in setup.get("refusals", {}).items():
        record_action(log, "model_refused", target=target, model=model_id_of(target, name),
                      evidence=evidence, reason=_as_sentence(why))
    judged = artifact_of(result, artifact_id_of(RULED_OUT, target), missing_ok=True)
    if judged is not None:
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
            record_action(
                log, "model_dropped" if is_dropped else "model_kept", target=target,
                model=model_id_of(target, found["fit"]), evidence=judged.id,
                parameters={name: found[name] for name in ("gain", "gain_low", "gain_high")},
                reason=_judged_reason_of(found, judged.data["measure"]))
    for name, why in setup.get("ruled_out", {}).items():
        record_action(log, "model_unranked", target=target, model=model_id_of(target, name),
                      evidence=evidence, reason=_as_sentence(why))


def _log_list_comparison(log: list[LogRow], target: str, evidence: str,
                         made: dict[str, object]) -> None:
    """Add a row for the list taken of two compared: the one the search had, unless the other's
    gain has an interval wholly above 0."""
    taken, other = made["current_list"], made["alternative_list"]
    shown = "isn't"
    if made["gain_low"] > 0:
        taken, other = other, taken
        shown = "is"
    record_action(log, "predictor_list_chosen", target=target, answer=taken, evidence=evidence,
                  parameters={"model": made["model"], "compared_with": [other],
                              "gain": made["gain"], "gain_low": made["gain_low"],
                              "gain_high": made["gain_high"], "cycle": made["cycle"]},
                  reason=f"On Validation, {made['alternative_list']} {shown} shown better than "
                         f"{made['current_list']} for {made['model']}: the interval of its "
                         f"gain runs from {number_text(made['gain_low'])} to "
                         f"{number_text(made['gain_high'])}.")


def _judged_reason_of(found: dict[str, object], measure: str) -> str:
    """Why the rounds kept or dropped a model, with its best fit's gain over the baseline in
    the `measure` they judge by."""
    done = "dropped" if found["dropped"] else "kept"
    if found["gain"] is None or found["gain_low"] is None:
        return (f"The search {done} {found['model']}. Its gain over the baseline has no "
                "interval.")
    return (f"The search {done} {found['model']}: on Validation, its best fit's gain over the "
            f"baseline in {measure} is {number_text(found['gain'])} "
            f"({level_words(found['gain_level'], 'interval')} {number_text(found['gain_low'])} "
            f"to {number_text(found['gain_high'])}).")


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
    record_action(
        log, "model_fitted", target=card["target"], model=card["model_id"],
        reason=f"Fitted {card['model']} on its {card['predictor_set']} set of "
               f"{count_of(len(predictors), 'Predictor')}.",
        parameters={
            "row": card["model"], "predictor_set": card["predictor_set"],
            "predictors": predictors, "settings": _settings_of(card),
            "rows_read": {part: count for part, count in rows_read.items() if count},
            **script_choices_of(card),
            "filled": [name for name in predictors if name in fills],
            "run_made_predictors": bool(setup.get("features")
                                        or setup.get("interaction_names")),
            "causal_graph": card.get("causal_graph"),
            "kernel_columns": card.get("kernel_columns"),
            "reads_components": space.get("kept_components") is not None})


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
    of a Target of several."""
    start = artifact_id_of("table:leaderboard", target)
    for board in result.artifacts:
        if (board.id == start or board.id.startswith(f"{start}-")) and len(board.data):
            first = board.data.iloc[0]
            record_action(log, "model_picked", target=target, model=first["model_id"],
                          evidence=board.id,
                          reason=f"{first['model']} ranks first on Validation, the part that "
                                 "chooses the model.")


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
