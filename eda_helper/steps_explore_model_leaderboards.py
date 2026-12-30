"""Each view's leaderboard of explore's models: the ranked models, those with no rank and
why, and what the later steps and the Report read from the ranking.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of
from .records import ArtifactData, StepInputs
from .run_plan import BASELINE_ROW
from .segments import (
    leaderboard_of, leaderboard_slots_of, ranking_measures_of, ranking_rule_of, shown_rows_of,
)
from .model_cards import full_name_of_fit, model_id_of
from .steps_explore import NOT_COMPARED_ROWS, _whose_of
from .steps_explore_interactions import (
    _check_plain_alongside, tried_with_interactions_sentence,
)
from .steps_explore_model_rows import _filled_n_sentence_of
from .suite_models import (
    NUMBER_TYPES, ModelFits, ModelRows, ModelScores, model_row, settings_of,
)
from .text import number_text


def _leaderboards_of(inputs: StepInputs, rows: ModelRows, plain: ModelFits, fits: ModelFits,
                     scores: ModelScores, setup: dict[str, object]) -> list[ArtifactData]:
    """Each view's leaderboard: the ranked models, with what the interactions added to which
    are checked, then the fits with no rank, those the search's rounds ruled out and those of
    the `plain` fits refused. Each has its number in the run and its full name, from `fits`,
    every fit of the plain fit and the search."""
    ruled_out = setup.get("ruled_out", {})
    choices = setup["search"]["choices"]
    candidates = _leaderboard_candidates_of(rows, scores, choices)
    leaderboards = _leaderboard_artifacts(leaderboard_slots_of(inputs.run_file), rows, scores,
                                          candidates, ruled_out)
    if setup.get("interaction_models"):
        leaderboards = [_check_plain_alongside(board, setup["interaction_models"])
                        for board in leaderboards]
    if setup.get("not_tried_with_interactions"):
        tried = tried_with_interactions_sentence(setup)
        leaderboards = [replace(board, caption=f"{board.caption} {tried}")
                        for board in leaderboards]
    _add_unranked_rows(leaderboards, list(candidates.values()), ruled_out,
                       _refused_rows_of(plain, setup.get("refusals", {}), choices))
    family_lists = setup["search"].get("family_lists", {})
    if family_lists:
        leaderboards = [_with_family_lists(board, family_lists) for board in leaderboards]
    searched = {item["name"]: item["settings"] for item in setup["search"]["candidates"]}
    fit_of = {fit.name: fit for fit in fits.fits}
    for board in leaderboards:
        named = [fit_of[name] for name in board.data["model"]]
        board.data["model_id"] = [model_id_of(rows.target, fit.name) for fit in named]
        board.data["number"] = [fit.number for fit in named]
        board.data["full_name"] = [
            full_name_of_fit(fit, rows.target,
                             settings_of(rows, fit.row, requested=searched.get(fit.name)))
            for fit in named]
    return leaderboards


def _leaderboard_candidates_of(rows: ModelRows, scores: ModelScores,
                               choices: dict[str, dict[str, object]]
                               ) -> dict[str, pd.DataFrame]:
    """The models the Validation `scores` compare in each view, by the view's label: each with
    its family, its measures and their intervals, and its `plain_fit` mark and choice at each
    stage of the search, by its name in `choices`."""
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
    views = {}
    for label in labels:
        view = compared[classes[compared.index] == label]
        candidates = pd.DataFrame({"model": view["model"].to_numpy(),
                                   "family": [model_row(row).family for row in view["row"]]})
        candidates[measures] = view[measures].to_numpy()
        chosen = pd.DataFrame([choices[name] for name in candidates["model"]])
        candidates[chosen.columns] = chosen.to_numpy()
        candidates["plain_fit"] = candidates["plain_fit"].astype(bool)
        views[label] = candidates
    return views


def _leaderboard_artifacts(size: int, rows: ModelRows, scores: ModelScores,
                           candidates: dict[str, pd.DataFrame],
                           ruled_out: dict[str, str]) -> list[ArtifactData]:
    """Each view's leaderboard (`segments.leaderboard_of`): its `candidates`
    (`_leaderboard_candidates_of`) but those `ruled_out`, best first, over the rows the
    `scores` read, and which of them the Confirmation part checks, the top `size` slots
    deciding how far down a family's best is checked. Its caption says how many of those rows
    hold a filled value, where any does."""
    yes_no = rows.target_type not in NUMBER_TYPES
    filled_sentence = _filled_n_sentence_of(rows, scores)
    artifacts = []
    for label, view in candidates.items():
        board = leaderboard_of(view[~view["model"].isin(ruled_out)], size=size, yes_no=yes_no)
        caption = (f"Every model compared on the Validation part, best first by "
                   f"{ranking_rule_of(yes_no)}, each with its "
                   f"{intervals.level_text(rows.level)} interval and its family. "
                   "tied_with_winner marks a model whose interval overlaps the winner's; "
                   "family_best, the best of each family; and "
                   "checked_on_confirmation, the winner and the best of each other family in "
                   f"the top {number_text(min(size, len(board)))}, with the best plain fit "
                   "wherever it ranks, which the Confirmation part scores. plain_fit marks "
                   "the models fitted on the Run file's choices and accepted Proposals; the "
                   "search's candidates beside them each give their choice at each stage of "
                   "the search.")
        if filled_sentence:
            caption = f"{caption} {filled_sentence}"
        artifacts.append(ArtifactData(
                id=artifact_id_of("table:leaderboard", rows.target, label), kind="table",
                title=f"The leaderboard of {_whose_of(rows.target, label)}: every compared "
                "model, best first", n=len(scores.positions), data=board, caption=caption))
    return artifacts


def _refused_rows_of(plain: ModelFits, refusals: dict[str, str],
                     choices: dict[str, dict[str, object]]) -> pd.DataFrame:
    """The leaderboard's rows of the plain fits in `refusals`, which have no score."""
    return pd.DataFrame([
        {"model": fit.name, "family": model_row(fit.row).family, **choices[fit.name],
         "refusal": refusals[fit.name]}
        for fit in plain.fits if fit.name in refusals and fit.row not in NOT_COMPARED_ROWS])


def _add_unranked_rows(boards: list[ArtifactData], candidates: list[pd.DataFrame],
                       ruled_out: dict[str, str], refused: pd.DataFrame) -> None:
    """Show below each board's ranked models, without a slot or a pick, those of its view's
    `candidates` that are `ruled_out`, with their scores, then the `refused` fits; `refusal`
    says why."""
    for index, (board, view) in enumerate(zip(boards, candidates, strict=True)):
        scored = view[view["model"].isin(ruled_out)]
        scored = scored.assign(refusal=scored["model"].map(ruled_out))
        unranked = [rows.assign(tied_with_winner=False, family_best=False,
                                checked_on_confirmation=False)
                    for rows in (scored, refused) if len(rows)]
        if not unranked:
            continue
        ranked = board.data.astype({"slot": "Int64"}).assign(refusal="")
        boards[index] = replace(board, data=pd.concat([ranked, *unranked], ignore_index=True))


def _with_family_lists(board: ArtifactData, family_lists: dict[str, dict[str, str]]
                       ) -> ArtifactData:
    """A leaderboard with its Families' `family_lists` (`_family_lists_of`) as columns, empty
    for a Family the search chose no list for."""
    data = board.data.copy()
    for name in ("family_list", "family_list_decided_by"):
        texts = {family: found[name] for family, found in family_lists.items()}
        data[name] = data["family"].map(texts).fillna("")
    return replace(board, data=data, caption=(
        f"{board.caption} family_list is the one Predictor list the search gave the models of "
        "the Family, which its candidates read unless the Run file pins them to another; a "
        "plain fit keeps its own. family_list_decided_by names the Family's best fits on the "
        "full list and on another, by Validation loss. The fit whose list was taken is named "
        "first."))


def _models_shown_of(inputs: StepInputs, leaderboards: list[ArtifactData]) -> set[str]:
    """The models in the slots the Report shows on any of a Target's `leaderboards`."""
    size = leaderboard_slots_of(inputs.run_file)
    shown = set()
    for board in leaderboards:
        shown.update(shown_rows_of(board.data, size=size)["model"].astype(str))
    return shown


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
