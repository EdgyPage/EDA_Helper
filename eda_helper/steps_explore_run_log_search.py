"""The run log's rows on explore's search: the settings and Predictor lists each stage chose,
the list each Family reads, each fit tried with what decided on it, and the models the rounds
kept, dropped or refused. Beside those, the search step by step, which `run_log.search_of`
reads: the branch it opened (`log_branch`), each thing it offered, refused, scored and took
there (`log_steps`), and the set of fits it ended with (`log_set`).
`steps_explore_run_log` adds the rest of explore's rows, and calls these."""

from __future__ import annotations

import math
from itertools import chain

import numpy as np
import pandas as pd

from . import steps_explore_search
from .artifacts import artifact_id_of, artifact_of
from .branch import Branch
from .comparing import SCORES_PREFIX
from .fit_numbers import SEARCH, fits_of
from .links import COUNT_SUMMARY, NUMBER_SUMMARIES, TIME_SUMMARY
from .model_cards import CARD_PREFIX, full_name_of, model_id_of
from .moves import (
    CHOICE, FIT, HALVING_STEP, OFFER, PINNED_STEP, PLAIN_STEP, READ, Entry, Record,
)
from .records import LogRow, StepResult
from .run_file import OUT, target_units_of
from .run_log import record_action
from .run_log.actions import PERSON, TOOLBOX
from .run_log.log import numbered_name_of
from .run_plan import BASELINE_ROW
from .search import (
    EVERY_PREDICTOR, FAMILY_STAGE, LIST_STAGES, LIST_WORDS, NEIGHBOUR_MODEL, NEIGHBOUR_STAGE,
    NUMBER_LOSS, PINNED_LIST, PREDICTORS_STAGE, REDUCED_LIST, loss_name_of,
)
from .steps_explore import MODELS_PROFILE, RULED_OUT, SEARCH_RUNGS, SEARCH_STAGES
from .steps_explore_search_moves import ROTE_FEATURES_WORDS
from .suite_models import MODELS, ModelRows, model_row, rows_for
from .target_gate import TARGET_GATE
from .text import number_text, signed_number_text
from .wording import as_sentence, count_of, level_words

# What each list that adds a summary of the linked rows adds to every Predictor.
_SUMMARY_WORDS = {name: f"the {name} of each linked number column over its rows"
                  for name in NUMBER_SUMMARIES} | {
    COUNT_SUMMARY: "how many linked rows there are",
    TIME_SUMMARY: "how long before the cutoff the last linked row was known"}
# What each Predictor list holds, with the two no stand-in tries.
_LIST_WORDS = {**LIST_WORDS, PINNED_LIST: "those in the Target's Markov blanket",
               REDUCED_LIST: "every Predictor, read through its principal components",
               **{name: f"every Predictor and {words}"
                  for name, words in _SUMMARY_WORDS.items()}}
# The rule that chooses a Predictor list, and the one that keeps a model.
_LIST_RULE = ("The search keeps the list of every Predictor unless another is shown "
              "better, by an interval for how much lower its loss is that lies wholly above 0. "
              "Where no such interval can be made, it takes the smallest loss.")
_KEEP_RULE = "A model stays only where that whole interval is above 0."
# Why k-nearest neighbours' check reads more columns than its list has Predictors.
_COLUMNS_RULE = ("A number Predictor is one of the columns the check read, and a category is "
                 "one for each of its levels but the first.")
# The scores table's column for each measure the rounds judge a model by.
_JUDGED_COLUMNS = {"mean absolute miss": "mean_absolute_error", "log loss": "log_loss",
                   "AUC": "auc"}


def _as_said(value: float | None) -> float | None:
    """`value` at the digits a row's sentence gives it, so that a choice made again whose
    numbers differ only by rounding says the same and adds no row."""
    if value is None or not math.isfinite(value):
        return None
    return float(number_text(value, pastable=True))


def list_name_of(option: str, *, without_rote: bool, cycle: int) -> str:
    """The run log's one name for a Predictor list of the search. The search calls each cycle's
    lists the same, with and without the rote features, so the name says which it is."""
    name = f"{option} without rote features" if without_rote else option
    return f"{name} in cycle {number_text(cycle)}" if cycle > 1 else name


def stage_decision_of(target: str, stage: str, model: str) -> str:
    """The id of what `model` chose at a `stage` of the search of `target`, which the row of
    that choice and those of the fits it was made from share."""
    return f"{target}:{stage}:{model}"


def settings_decision_of(target: str, model: str) -> str:
    """The id of the choice of a searched `model`'s settings for `target`."""
    return f"{target}:settings:{model}"


def taken_cards_of(cards: list[dict[str, object]], setup: dict[str, object], tried: Record
                   ) -> dict[str, dict[str, object]]:
    """Of `cards`, that of the fit the search took for each model, by the model: one of its own,
    or the plain fit it read in place of one (`tried`)."""
    plain = {entry.number for entry in tried.entries
             if entry.kind == READ and entry.step == PLAIN_STEP and entry.number is not None}
    return {card["model"]: card for card in cards
            if search_list_of(card, setup) is not None or card.get("number") in plain}


def decisions_on_fits(log: list[LogRow], target: str, tried: Record,
                       taken: dict[str, dict[str, object]]) -> dict[int, str]:
    """The id of what the search decided on each fit it `tried` for `target`, by the fit's
    number: the last of its last cycle's choices that read the fit and has a row in `log`. A
    fit whose choice has none, such as a runner-up's, one of an earlier cycle or a round the
    plain fit won, was passed over for the fit `taken` for its model, so it names the row that
    keeps that one."""
    logged = {row.parameters["decision"] for row in log if row.parameters.get("decision")}
    last = max((entry.cycle for entry in tried.entries), default=1)
    decided = {fit["fit"]: kept_decision_of(taken[fit["model"]]) for fit in fits_of(target)
               if fit["purpose"] == SEARCH and not fit["reason"] and fit["model"] in taken}
    for entry in tried.entries:
        if entry.kind != FIT or entry.number is None or entry.cycle != last:
            continue
        decision = stage_decision_of(target, entry.step, entry.model)
        if entry.step in (HALVING_STEP, PINNED_STEP):
            decision = settings_decision_of(target, entry.model)
        if decision in logged:
            decided[entry.number] = decision
    return decided


def log_tried_fits(log: list[LogRow], target: str, cards: list[dict[str, object]],
                    decided: dict[int, str]) -> None:
    """Add a row for each fit made for `target` (`fit_numbers.fits_of`): under the full name of
    its Model card where one of `cards` is of it, and with the id of what kept it, or of what
    was `decided` on it."""
    kept = {card["number"]: card for card in cards}
    for fit in fits_of(target):
        number = fit["fit"]
        full_name = full_name_of(fit["model"], fit["predicts"], fit["purpose"],
                                 len(fit["predictors"]), fit["settings"])
        parameters = {}
        if number in kept:
            full_name = kept[number]["full_name"]
            parameters["decision"] = kept_decision_of(kept[number])
        elif number in decided:
            parameters["decision"] = decided[number]
        if fit["reason"]:
            parameters["failed"] = True
        if not fit["stands"]:
            parameters["stands"] = False
        if fit["predicts"] != target:
            parameters["predicts"] = fit["predicts"]
        record_action(
            log, "model_tried", target=target, model=numbered_name_of(number),
            reason=fit["reason"] or f"Fitted: {full_name}.", parameters={
                "fit": number, "full_name": full_name, "row": fit["model"],
                "predictors": fit["predictors"], "settings": fit["settings"],
                "segment_rule": fit["segment_rule"], "branch": fit["branch"],
                "sample": fit["sample"], "rows_read": 0 if fit["reason"] else fit["rows"],
                "scores": fit["scores"], "hash": fit["hash"], **parameters})


def log_branch(log: list[LogRow], branch: Branch, profile: dict[str, object],
               run_file: dict[str, object], setup: dict[str, object], *, target_type: str,
               rows_by_part: dict[str, int], measure: str) -> None:
    """Add the row that opens the first `branch` of a search: its `rows_by_part`, the columns it
    may read, with each Causal graph of `profile` that limits them, and the models it may fit
    for a Target of `target_type` and why not each other one, from the models step's `setup`.
    `measure` names the loss its fits are compared by."""
    fitted, left_out = _models_of_branch(branch, run_file, setup, target_type)
    units = target_units_of(run_file["objective"])
    in_units = {}
    # A chance's loss has no units, and a time-to-event Target's is a share of pairs.
    if measure == NUMBER_LOSS and branch.target in units:
        in_units["units"] = units[branch.target]
    record_action(
        log, "branch_opened", target=branch.target,
        reason=f"The search of {branch.target} starts on {branch.rule}.",
        parameters={
            "branch": branch.identifier, "place": 1, "cycle": 1, "parent": "", "depth": 0,
            "rule": branch.rule, "rows": rows_by_part, "measure": measure,
            "columns": branch.columns,
            "graphs": list(profile.get("graph_columns", {}).get("nodes", {})),
            "models": fitted, "models_left_out": left_out, **in_units})


def _models_of_branch(branch: Branch, run_file: dict[str, object], setup: dict[str, object],
                      target_type: str) -> tuple[list[str], dict[str, str]]:
    """The models a search of `branch` may fit, and why not each other one, by its name."""
    fitted, left_out = [], {}
    named = set(setup["added"])
    if setup["only"] is not None:
        named.update(setup["only"])
    offered = {row.name for row in rows_for(target_type)} | named
    for row in MODELS:
        if row.tier == OUT:
            continue
        if target_type not in row.target_types:
            left_out[row.name] = f"It can't predict a Target typed as {target_type}."
        elif row.name == BASELINE_ROW or row.name in run_file["suite"]["pin"]:
            fitted.append(row.name)
        elif not branch.may_fit(row.name):
            left_out[row.name] = "The branch may not fit it."
        elif row.name not in offered:
            left_out[row.name] = "It runs only where it is asked for, and it wasn't."
        elif setup["only"] is not None and row.name not in named:
            left_out[row.name] = "The Run file's suite.only doesn't choose it."
        else:
            fitted.append(row.name)
    return fitted, left_out


def log_steps(log: list[LogRow], branch: Branch, tried: Record) -> None:
    """Add a row for each entry of the search's record of `branch`, `tried`, in the order they
    were made, each at the place after the last."""
    failed = {fit["fit"]: fit["reason"] for fit in fits_of(branch.target) if fit["reason"]}
    scored: set[int] = set()
    for place, entry in enumerate(tried.entries, start=2):
        parameters = {"branch": branch.identifier, "place": place, "cycle": entry.cycle,
                      "stage": entry.step, "option": entry.option}
        reason = entry.reason
        if entry.kind == OFFER:
            action = "option_offered"
            parameters["score"] = entry.score
            if entry.rows_read is not None:
                reason = (f"{as_sentence(reason)} Its fits read "
                          f"{number_text(entry.rows_read)} Training rows.")
        elif entry.kind == CHOICE:
            action = "option_chosen"
            parameters |= {"model": entry.model, "fit": entry.number, "score": entry.score,
                           "decision": f"{branch.identifier}:{entry.step}:{place}",
                           **_gain_of(entry)}
        elif entry.number is None:
            action = "option_refused"
            parameters["model"] = entry.model
            if not reason:
                reason = "It couldn't be fitted."
        else:
            action = "option_scored"
            read_back = entry.number in scored
            scored.add(entry.number)
            low, high = (None, None) if entry.interval is None else entry.interval
            parameters |= {"model": entry.model, "fit": entry.number, "read_back": read_back,
                           "score": entry.score, "low": low, "high": high}
            if entry.number in failed:
                reason = failed[entry.number]
            elif not reason and read_back:
                reason = "The search read again a fit it had."
            elif not reason:
                reason = "The search fitted it to compare it."
        record_action(log, action, target=branch.target, reason=as_sentence(reason),
                      parameters=parameters)


def _gain_of(entry: Entry) -> dict[str, float | None]:
    """The paired gain a choice rests on, and what its interval had to be above; nothing where
    it rests on none."""
    if entry.comparison is None or entry.comparison.interval is None:
        return {}
    low, high = entry.comparison.interval
    return {"gain": entry.comparison.gain, "gain_low": low, "gain_high": high, "tolerance": 0}


def log_set(log: list[LogRow], branch: Branch, cards: list[dict[str, object]]) -> None:
    """Add the row of the one set a search of one `branch` ends with: the model `log` says was
    picked, one of `cards`, for every row; none where it picked none."""
    # A Target of several classes has a pick for each: the first leaderboard's is the run's.
    picks = [row.model for row in log
             if row.action == "model_picked" and row.target == branch.target]
    numbers = {card["model_id"]: card.get("number") for card in cards}
    if not picks or numbers.get(picks[0]) is None:
        return
    number = numbers[picks[0]]
    record_action(log, "set_frozen", target=branch.target,
                  reason=f"{picks[0]} ranks first on Validation, and the search has one "
                         "branch, so that model serves every row.",
                  parameters={"set": f"{branch.target}-set-1",
                              "branches": {branch.identifier: number}, "fits": [number],
                              "fallback": number})


def kept_decision_of(card: dict[str, object]) -> str:
    """The id of the choice to keep the model of `card`, which its `model_fitted` row holds."""
    return f"{card['model_id']}:kept"


def search_list_of(card: dict[str, object], setup: dict[str, object]) -> str | None:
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
    return list_name_of(choices[PREDICTORS_STAGE], without_rote=without_rote,
                         cycle=search["taken"][name]["cycle"])


def _with_identifiers(text: str, target: str, fits: list[str]) -> str:
    """`text` with each of the `fits` it names, such as "ols (full)", by its identifier."""
    for name in fits:
        text = text.replace(name, model_id_of(target, name))
    return text


def cards_of(result: StepResult) -> list[dict[str, object]]:
    """Each Model card in `result`, in order."""
    return [artifact.data for artifact in result.artifacts
            if artifact.id.startswith(f"{CARD_PREFIX}:")]


def settings_of(card: dict[str, object]) -> dict[str, object]:
    """Each setting of the model of `card`, by name."""
    return {entry["setting"]: entry["value"] for entry in card["settings"]}


def log_search(log: list[LogRow], rows: ModelRows, setup: dict[str, object],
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
                                  "p_within": found["p_within"]}, reason=as_sentence(reason))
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
            record_action(log, "settings_chosen", by=TOOLBOX if tried else PERSON,
                          target=target, model=card["model_id"],
                          evidence=rungs.id,
                          parameters={"decision": settings_decision_of(target, card["model"]),
                                      "settings": settings_of(card), "tried": tried,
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
            answer=list_name_of(chosen, without_rote=False, cycle=cycle),
            evidence=artifact_id_of(MODELS_PROFILE, target),
            parameters={"stage": FAMILY_STAGE, "family": family,
                        "compared_with": [list_name_of(other, without_rote=False, cycle=cycle)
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
    is_list = stage in LIST_STAGES
    if is_list:
        names = [list_name_of(row["option"], cycle=cycle,
                               without_rote=bool(row["rote_features_left_out"]))
                 for row in tried.to_dict("records")]
    losses = dict(zip(names, tried["validation_score"], strict=True))
    for place in np.flatnonzero(tried["chosen"].astype(bool)):
        chosen = names[place]
        others = {name: loss for name, loss in losses.items() if name != chosen}
        parameters = {"decision": stage_decision_of(target, stage, stand_in),
                      "stage": stage, "stand_in": stand_in, "compared_with": list(others),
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
        (move,) = [move for move in steps_explore_search.MOVES if move.name == stage]
        whose = "itself" if move.by_model else "the models that take its choice"
        reason = f"{stand_in} chose {move.words}, for {whose}. {scored}"
        if others and move.kept_option is not None:
            reason = (f"{reason} The search keeps {move.kept_option} unless another is shown "
                      "better, by an interval for how much lower its loss is that lies "
                      "wholly above 0.")
        elif others:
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
        held = f"{held}, without the {ROTE_FEATURES_WORDS}"
    return f"{held}: {count_of(int(row['predictor_count']), 'Predictor')}"


def log_judged_models(log: list[LogRow], target: str, setup: dict[str, object],
                       result: StepResult) -> None:
    """Add a row for each fit refused, each comparison of two Predictor lists, each Predictor
    the rounds removed, each model they kept or dropped, and each fit left out of the
    ranking."""
    evidence = artifact_id_of(MODELS_PROFILE, target)
    refusals, ruled_out = setup.get("refusals", {}), setup.get("ruled_out", {})
    named = list(dict.fromkeys([*refusals, *ruled_out]))
    refused_by_check = {card["model_id"] for card in cards_of(result)
                        if card.get("refused_by_neighbour_check")}
    for name, why in refusals.items():
        model = model_id_of(target, name)
        reason = as_sentence(_with_identifiers(why, target, named))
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
            reason = as_sentence(_with_identifiers(why, target, named))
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
        list_name_of(made[name], without_rote=made["rote_features_left_out"],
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
