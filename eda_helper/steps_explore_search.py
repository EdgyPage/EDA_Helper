"""The guided search of explore's models step, in order: the Target gate, the lists a search
reads, its cycles, its path and what its rounds ruled out. `search` holds the search itself,
which knows nothing of explore; the `steps_explore_search_*` modules hold what explore gives
it.
"""

from __future__ import annotations

from itertools import chain

import pandas as pd

from . import bayesian_network, search
from .records import ArtifactData, Proposal, StepInputs
from .run_file import OUT, SHRINK_CYCLES
from .run_plan import BASELINE_ROW
from .steps_explore import NOT_COMPARED_ROWS, WITH_INTERACTIONS
from .steps_explore_model_rows import FitCheckpoints, _with_lists, _without_refusals
from .steps_explore_model_sizes import _smallest_lists_tables
from .steps_explore_search_fits import CLASS_BALANCE
from .steps_explore_search_gate import _target_gate_artifact, _target_gate_of
from .steps_explore_search_lists import _search_rows_of
from .steps_explore_search_neighbours import _add_neighbour_refusals
from .steps_explore_search_path import _search_path_artifacts
from .steps_explore_search_rounds import (
    _Rounds, _gate_after_plain_fits, _judged_models_of, _keep_last_fits, _rounds_of,
    _search_cycles_of,
)
from .suite_models import FittedModel, ModelFits, ModelRows, model_row


# The rows of the plain fit the search leaves as they are.
NOT_SEARCHED = (BASELINE_ROW, *NOT_COMPARED_ROWS, bayesian_network.MODEL)


def _with_search(inputs: StepInputs, rows: ModelRows, fits: ModelFits,
                 setup: dict[str, object], proposals: list[Proposal],
                 columns: dict[str, pd.Series], saved: FitCheckpoints,
                 clusters: list[list[str]], *, blanket_source: ArtifactData | None
                 ) -> tuple[ModelRows, ModelFits, list[ArtifactData], _Rounds | None]:
    """The plain fit's `fits` with the guided search's candidates beside them, on `rows` with
    each candidate's list of Predictors, the search's path (`_search_path_artifacts`), and
    what its rounds found (`_Rounds`): no path or rounds where the Run file's `suite.search`
    is "off", and no rounds where `suite.rounds` is. Unless `suite.rounds` is "off", the
    Target gate (`_target_gate_of`) comes first, its record beside the path. Where it fails, a
    plain fit shown to beat the baseline overrules it (`_gate_after_plain_fits`). For a Target
    it refuses only the pinned models are fitted, with no path. Where every model is pinned
    there is no search to stop, so it doesn't look.
    Each model the plain fit fitted is searched: its stages (`search.run_search`) choose the
    interactions, Predictor list, rote features and class balance on the Validation part, two
    stand-in models trying each option and kNN its own lists (`_neighbour_lists_of`), each
    Family takes the one list its own fits show better (`_family_fits`), then
    successive halving tries its settings within the `suite.budget`, and the best candidate of
    each model is fitted on every Training row. kNN is refused before the halving where the
    nearest rows on its list show nothing (`_neighbour_check_of`), and its plain fits then
    join `setup["refusals"]`. A pinned model (`suite.pin`) skips the stages, its omitted
    choices the plain fit's, and is fitted whether or not `suite.only` names it. At "shrink"
    the search repeats on shorter lists (`_search_cycles_of`; `clusters` are the Predictors
    importance also shuffles together). `blanket_source` is the Run plan's Markov blanket of
    the Target, a list only a pin names. The choices are saved in `setup["search"]`, which the
    later steps replay. The stages, runner-up checks and pinned fits read the fits saved in
    `saved` under the same design (`_SearchRows.design`) and save those they make."""
    suite = inputs.run_file["suite"]
    level = suite["rounds"]
    plain = _plain_choices_of(rows, setup)
    setup["search"] = _unsearched_record_of(fits, plain, setup)
    if suite["search"] == "off":
        return rows, fits, [], None
    searched = [fit.row for fit in fits.fits if fit.row not in NOT_SEARCHED]
    search_artifacts = []
    refused = False
    all_pinned = bool(searched) and set(searched) <= set(suite["pin"])
    if level != "off" and not all_pinned:
        gate = _gate_after_plain_fits(_target_gate_of(inputs, rows), rows, fits.fits)
        search_artifacts.append(_target_gate_artifact(rows, gate))
        refused = gate.refused
    if refused and not suite["pin"]:
        judged = _judged_models_of(rows, fits.fits, level)
        return rows, fits, search_artifacts, _rounds_of(level, fits.fits, [judged], [], {})
    if refused:
        # Only the pinned models, added below, are left to fit.
        searched = []
    fitted_at_pins = _models_at_pins(suite["pin"], rows.target_type)
    tries_lists = not set(searched) <= set(suite["pin"])
    found, warnings = _search_rows_of(
        inputs, rows, setup, proposals, columns, plain, blanket_source=blanket_source,
        listed_by_pins=None if tries_lists else [suite["pin"][model].get("predictors")
                                                 for model in fitted_at_pins])
    searched += fitted_at_pins
    models = {model: model_row(model).family for model in dict.fromkeys(searched)}
    importances = {}
    cycles = _search_cycles_of(
        inputs, found, fits.fits, models, saved, clusters=clusters, importances=importances,
        most=SHRINK_CYCLES if level == "shrink" and tries_lists else 1)
    last = cycles[-1]
    kept = _keep_last_fits(setup["search"], cycles)
    _add_neighbour_refusals(setup, last.found, fits.fits)
    warnings += chain.from_iterable(cycle.warnings for cycle in cycles)
    if refused:
        # There is no path to name a skipped pinned model, so the warnings do.
        warnings += last.found.skipped
    else:
        search_artifacts += _search_path_artifacts(cycles, tried_lists=tries_lists)
    search_artifacts += _smallest_lists_tables(
        last.found, [cycle.smallest_lists for cycle in cycles])
    fits = ModelFits(fits=[*fits.fits, *kept], warnings=[*fits.warnings, *warnings])
    rounds = None
    if level != "off":
        usable = _without_refusals(fits, setup.get("refusals", {})).fits
        rounds = _rounds_of(level, usable, [cycle.judged for cycle in cycles], cycles,
                            importances, stopped=refused)
    return _with_lists(last.found.rows, setup), fits, search_artifacts, rounds


def _plain_choices_of(rows: ModelRows, setup: dict[str, object]) -> dict[str, str]:
    """The plain fit's choice at each stage of the search, as the stage's options name it
    where one does: its fills, its rote features, no interactions beyond those accepted, every
    Predictor offered, and no class balance."""
    fills = sorted(set(setup["fills"].values())) or ["none"]
    choices = {"missing_values": fills[0] if len(fills) == 1 else "per column",
               "rote_features": "on" if setup["features"] else "off",
               "interactions": "0", "predictors": "full", CLASS_BALANCE: "none"}
    return {stage: choices[stage] for stage in search.stage_options_of(rows.target_type)}


def _unsearched_record_of(fits: ModelFits, plain: dict[str, str], setup: dict[str, object]
                          ) -> dict[str, object]:
    """The search's saved record (`setup["search"]`) before it adds a candidate: the plain
    `fits`' choices, `plain` but for the list and interactions each reads."""
    choices = {fit.name: {**plain, "predictors": _plain_list_of(fit.predictor_set),
                          "interactions": _plain_interactions_of(fit, setup),
                          "plain_fit": True} for fit in fits.fits}
    return {"interactions": [], "lists": {}, "candidates": [], "choices": choices}


def _plain_list_of(set_name: str) -> str:
    """The Predictor list a plain fit's `set_name` is, as the search's stage names it."""
    return "pruned" if set_name == "pruned" else "full"


def _plain_interactions_of(fit: FittedModel, setup: dict[str, object]) -> str:
    """How many interactions a plain fit reads: those accepted, on the list with them."""
    if fit.predictor_set != WITH_INTERACTIONS:
        return "0"
    return str(len(setup.get("interaction_names", [])))


def _models_at_pins(pin: dict[str, object], target_type: str) -> list[str]:
    """The models `pin` names that fit a Target of `target_type`: each is fitted at its pins
    whether or not `suite.only` names it."""
    return [model for model in pin if model_row(model).tier != OUT
            and target_type in model_row(model).target_types]
