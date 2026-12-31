"""The interaction features of explore's `models` step: the screen of pairs, the
models fitted with the interactions found, the accepted interactions' evidence and claims,
and their replay when a later step fits the models again.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import fit_numbers, interactions, intervals
from .artifacts import artifact_id_of
from .clean_dataset import TRAINING, VALIDATION, eligible_part_rows
from .run_log.lineage import decision_in, read_lineage
from .model_cards import interaction_columns_of
from .records import ArtifactData, Claim, LineageEntry, Proposal, StepInputs, StepResult
from .refusals import Refused
from .run_file import combination_needs_training
from .run_plan import BASELINE_ROW, add_result
from .segments import error_statistics_of, ranking_measures_of, ranking_values_of
from .steps_explore import (
    NOT_COMPARED_ROWS, SEED, WITH_INTERACTIONS, _opened_columns,
    _raw_columns_of,
)
from .steps_explore_features import _feature_proposal_id
from .steps_explore_model_rows import (
    TargetFits, _ExploreNetwork, _fit_model_rows, _model_rows_from, _part_positions_of,
    _saved_feature_names, _units_at, _weights_at,
)
from .suite_models import (
    BAYESIAN_NETWORK_ROW, NUMBER_TYPES, FittedModel, ModelFits, ModelRows, fit_or_rebuild,
    chance_refusal_of, fit_with_warnings, model_name_of, model_row, predictions_of,
)
from .suite_tests import ledger_id_of
from .text import number_text, signed_number_text
from .wording import count_of, joined_as_list, sample_size_text, sentence_start


# Why a model tried with the interactions has no Validation score to compare with its plain
# fit's.
NOT_FITTED = "not fitted"
NOT_SCORED = "not scored"
INTERACTION_SCREEN = "table:interaction-screen"
INTERACTION_TESTS = "table:interaction-candidates"
ACCEPTED_INTERACTIONS = "table:accepted-interactions"


def _with_interaction_fits(inputs: StepInputs, profile: dict[str, object],
                           columns: dict[str, pd.Series], rows: ModelRows,
                           setup: dict[str, object], result: StepResult,
                           network: _ExploreNetwork, records: TargetFits
                           ) -> tuple[ModelRows, ModelFits]:
    """Fit the plain Predictor sets on rows shared with the interactions, then the accepted
    interactions for the `suite.interaction_models` best compared models on Validation alone,
    and keep only the interaction models that outrank their plain fits."""
    named = _saved_interactions_for(inputs.run_file, rows.target)
    offered = setup["predictor_sets"]["full"]
    expanded, entries, warnings = rows, [], []
    if named:
        _read_interaction_sources(inputs.study_folder, profile, columns, named)
        expanded, entries, warnings = _expanded_interaction_rows(
            columns, profile, rows, setup, named)
    plain_sets = {name: listed for name, listed in expanded.predictor_sets.items()
                  if name != WITH_INTERACTIONS}
    scored, fits = _fit_model_rows(replace(expanded, predictor_sets=plain_sets),
                                   setup["added"], setup["only"], None, network, records)
    if inputs.run_file["suite"].get("interactions", interactions.DEFAULT_INTERACTIONS):
        made = _proposed_feature_names(rows.target, setup["features"], result.proposals)
        screened = rows if not made else replace(rows, predictor_sets={
            name: _without(listed, made) for name, listed in rows.predictor_sets.items()})
        screen_fits = _interaction_screen_fits(screened, expanded, fits)
        add_result(result, _interaction_evidence_of(
            inputs, profile, columns, screened, screen_fits,
            _without(offered, made), setup))
    if named:
        lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0],
                   *result.lineage_entries]
        matched, history = _accepted_interaction_evidence(rows.target, named, result.proposals)
        if history is not None:
            result.artifacts.append(history)
        result.lineage_entries.extend(
            _interaction_lineage(entries, lineage, inputs, matched, history))
    if expanded is not rows:
        scored = replace(scored, predictor_sets=expanded.predictor_sets)
        compared = _ranked_plain_rows(scored, fits.fits)
        tried = compared[:inputs.run_file["suite"]["interaction_models"]]
        setup.update(tried_with_interactions=tried,
                     not_tried_with_interactions=compared[len(tried):])
        kept, unranked, fit_warnings = _kept_interaction_fits(
            tried, expanded, scored, fits.fits, records)
        warnings += fit_warnings
        setup["interaction_models"] = [fit.name for fit in kept]
        setup["interaction_fits_unranked"] = unranked
        fits = replace(fits, fits=[*fits.fits, *kept])
    return scored, replace(fits, warnings=[*fits.warnings, *warnings])


def _kept_interaction_fits(tried: list[str], expanded: ModelRows, scored: ModelRows,
                           plain: list[FittedModel], records: TargetFits
                           ) -> tuple[list[FittedModel], dict[str, str], list[str]]:
    """The models of `tried` that outrank their `plain` fits on Validation once they read
    the interactions; why any other had no place there to compare (`NOT_FITTED` or
    `NOT_SCORED`), by its row; and the warnings of every one tried. Read each back where
    `records` holds it under `scored`'s design, the one the later steps read, or fit it on
    `expanded`. Save a new fit only if it is kept, since the model index lists no other."""
    augmented, warnings, made, unranked = [], [], {}, {}
    for name in tried:
        read_back = records.read(model_row(name), scored, WITH_INTERACTIONS)
        if read_back is None or read_back[0] is None:
            fit, fit_warnings = fit_with_warnings(model_row(name), expanded, WITH_INTERACTIONS)
            if fit is not None:
                made[fit.name] = fit_warnings
        else:
            fit, fit_warnings = read_back
        if fit is None:
            unranked[name] = NOT_FITTED
        else:
            augmented.append(fit)
        warnings += fit_warnings
    kept, unscored = _better_interaction_fits(scored, [*plain, *augmented])
    unranked |= dict.fromkeys(unscored, NOT_SCORED)
    for fit in kept:
        if fit.name in made:
            records.write(model_row(fit.row), scored, WITH_INTERACTIONS, (fit, made[fit.name]))
    return kept, unranked, warnings


def _without(names: list[str], made: set[str]) -> list[str]:
    """`names` in order, less those in `made`."""
    return [name for name in names if name not in made]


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
    refitted = [fit if same and list(fit.predictors) == plain.predictor_sets[fit.predictor_set]
                else fit_with_warnings(model_row(fit.row), plain, fit.predictor_set,
                                       purpose=fit_numbers.INTERACTION_SCREEN)[0]
                for fit in trees]
    return replace(fits, fits=[fit for fit in refitted if fit is not None])


def _proposed_feature_names(target: str, features: list[dict[str, object]],
                            proposals: list[Proposal]) -> set[str]:
    """The columns of the features accepted from a Proposal, which the interaction screen
    leaves out: it reads the offered Predictors and default features alone, so accepting
    Proposals can't make new interaction Proposals."""
    ids = {proposal.id for proposal in proposals}
    made = set()
    for feature in features:
        if _feature_proposal_id(target, feature["kind"], tuple(feature["sources"])) in ids:
            made.update(feature["names"])
    return made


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


def combinations_for(run_file: dict[str, object], target: str) -> list[dict[str, object]]:
    """The Run file's combinations for `target`: one that names no Target is every Target's."""
    return [item for item in run_file["combinations"]
            if item.get("parameters", {}).get("target", target) == target]


def _saved_interactions_for(run_file: dict[str, object],
                            target: str) -> list[dict[str, object]]:
    """Read named Training combinations and accepted ratios for this Target."""
    return [item for item in combinations_for(run_file, target)
            if combination_needs_training(item)]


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
    """Replay saved formulas on the same Training eligibility and prepared tree inputs
    (`model_cards.interaction_columns_of`), each column with its Lineage."""
    made, warnings = interaction_columns_of(columns, rows, named)
    fill_sources = {fill.indicator: fill.column for fill in rows.fills
                    if fill.indicator is not None}
    added = {}
    entries = []
    recipes = []
    for item, made_columns in made:
        origin = item.get("parameters", {}).get("decision_id")
        recipes.append(item)
        sources = [fill_sources.get(name, name) for name in item["columns"]]
        for output, series in made_columns.items():
            added[output] = series
            entries.append(LineageEntry(
                column=output, step="models", raw_columns=sources,
                reason=item["notes"] or f"{item['operation']} fitted on Training rows.",
                decision_id=origin,
                artifact_id=artifact_id_of(INTERACTION_TESTS, rows.target) if origin else None))
    return _ReplayedInteractions(columns=added, lineage=entries, warnings=warnings,
                                 recipes=recipes)


def _compared_plain_fits(fits: list[FittedModel]) -> dict[str, FittedModel]:
    """Each compared model's plain fit on every Predictor offered, by its row: no baseline,
    nothing in `NOT_COMPARED_ROWS`, and only rows the interactions can be fitted with."""
    return {fit.row: fit for fit in fits if fit.predictor_set == "full"
            and fit.row not in (BASELINE_ROW, BAYESIAN_NETWORK_ROW, *NOT_COMPARED_ROWS)}


def _validation_ranking_keys(rows: ModelRows, fits: list[FittedModel]
                             ) -> dict[str, tuple[float, float]]:
    """Each of `fits`' ranking values on the Validation part, by its name, from the
    leaderboard's own ranking measures (`ranking_values_of`, lower ranks higher); empty
    where the Target is a class of more than two or the Validation part is empty."""
    if rows.target_type not in NUMBER_TYPES and rows.target_type != "boolean":
        return {}
    positions = _part_positions_of(rows, VALIDATION)
    if not len(positions):
        return {}
    yes_no = rows.target_type == "boolean"
    leading, breaker = ranking_measures_of(yes_no)
    actual = rows.values[positions]
    weights = _weights_at(rows, positions)
    units = _units_at(rows, positions)
    counts = np.ones((1, len(np.unique(units))), dtype=np.int32)
    keys = {}
    for fit in fits:
        predicted = predictions_of(fit, rows, positions)
        if chance_refusal_of(rows.target_type, predicted) is not None:
            continue
        statistics = error_statistics_of(actual, predicted, units,
                                         yes_no=yes_no, weights=weights)(counts)
        keys[fit.name] = ranking_values_of(statistics[leading][0], statistics[breaker][0],
                                           yes_no=yes_no)
    return keys


def _ranked_plain_rows(rows: ModelRows, fits: list[FittedModel]) -> list[str]:
    """The compared models' rows (`_compared_plain_fits`), best plain fit on Validation
    first; none where their Validation ranking can't be read."""
    plain = _compared_plain_fits(fits)
    keys = _validation_ranking_keys(rows, list(plain.values()))
    return sorted((row for row, fit in plain.items() if fit.name in keys),
                  key=lambda row: keys[plain[row].name])


def _better_interaction_fits(rows: ModelRows, tried: list[FittedModel]
                             ) -> tuple[list[FittedModel], list[str]]:
    """Each augmented fit that outranks its plain fit on Validation, and the rows of those
    whose predictions couldn't be scored there."""
    plain = _compared_plain_fits(tried)
    pairs = [(fit, plain[fit.row]) for fit in tried
             if fit.predictor_set == WITH_INTERACTIONS and fit.row in plain]
    keys = _validation_ranking_keys(rows, [*(fit for fit, _ in pairs),
                                           *(original for _, original in pairs)])
    better = [fit for fit, original in pairs
              if fit.name in keys and original.name in keys
              and keys[fit.name] < keys[original.name]]
    return better, [fit.row for fit, _ in pairs if fit.name not in keys]


def tried_with_interactions_sentence(setup: dict[str, object]) -> str:
    """Which compared models a Target's models step fitted with the accepted interactions
    (`suite.interaction_models` of them, best on Validation without interactions first), which
    of those fits it dropped and why, and which models it did not try with them; empty where it
    fitted no interaction."""
    if "tried_with_interactions" not in setup:
        return ""
    tried = [_listed_title(name) for name in setup["tried_with_interactions"]]
    left = [_listed_title(name) for name in setup["not_tried_with_interactions"]]
    said = []
    if tried:
        listed = sentence_start(joined_as_list(tried))
        verb = "was" if len(tried) == 1 else "were"
        models = count_of(len(tried), "compared model")
        said.append(f"{listed} {verb} tried with the interactions you "
                    f"accepted, as the {models} that scored best on Validation without them "
                    "(suite.interaction_models sets how many).")
    said += _dropped_sentences(setup)
    if left:
        said.append(f"These compared models were not tried with interactions: "
                    f"{joined_as_list(left)}.")
    return " ".join(said)


def _dropped_sentences(setup: dict[str, object]) -> list[str]:
    """Which models tried with the interactions weren't kept with them, a sentence for each
    reason."""
    unranked = setup.get("interaction_fits_unranked", {})
    dropped: dict[str, list[str]] = {}
    for name in setup["tried_with_interactions"]:
        if model_name_of(name, WITH_INTERACTIONS) not in setup["interaction_models"]:
            dropped.setdefault(unranked.get(name, ""), []).append(_listed_title(name))
    sentences = []
    for why, titles in dropped.items():
        verb, whose, fits = "was", "its", "fit"
        if len(titles) > 1:
            verb, whose, fits = "were", "their", "fits"
        reason = (f"{whose} {fits} with them didn't rank above {whose} {fits} without them on "
                  "Validation")
        if why == NOT_FITTED:
            reason = f"{whose} {fits} with them failed, for the reason in this run's warnings"
        if why == NOT_SCORED:
            reason = (f"{whose} {fits} with them gave no predicted chance on at least one "
                      f"Validation row, so {'that fit' if len(titles) == 1 else 'those fits'} "
                      "couldn't be scored")
        sentences.append(f"{sentence_start(joined_as_list(titles))} {verb} not kept with the "
                         f"interactions: {reason}. Only {whose} {fits} without them "
                         f"{'is' if len(titles) == 1 else 'are'} shown.")
    return sentences


def interaction_notes_of(setup: dict[str, object]) -> list[str]:
    """What the Report says beside a Target's interaction tests: which models were tried with
    the accepted interactions, and why the search left out any that Validation kept, with
    what the reader can do about it."""
    tried = tried_with_interactions_sentence(setup)
    notes = [tried] if tried else []
    left_out = setup.get("search", {}).get("interactions_left_out", [])
    if left_out:
        notes.append(
            "The guided search fitted its models without "
            f"{count_of(len(left_out), 'interaction')} that passed on Validation. "
            f"{' '.join(left_out)} If you accept an interaction below, Explore tries it in the "
            "compared models that score best instead. Every model then leaves out the rows "
            "where it has no value, and the run warns you if it can't be fitted there either. "
            "If you reject it, the search stops trying it.")
    return notes


def _listed_title(name: str) -> str:
    """A model's title as it reads inside a list: "the shallow tree", not "The shallow
    tree"."""
    title = model_row(name).title
    return f"t{title[1:]}" if title.startswith("The ") else title


def _kept_interaction_fits_again(rows: ModelRows, setup: dict[str, object],
                                 quantile_coefficients: dict[str, pd.DataFrame],
                                 records: TargetFits) -> ModelFits:
    """Only the models the models step kept with interactions (`setup`'s
    `interaction_models`, those that beat their plain fits on Validation). Read each back,
    fitting it again or rebuilding it from `quantile_coefficients` if unavailable."""
    kept = set(setup.get("interaction_models", []))
    fits, warnings = [], []
    for name in setup.get("tried_with_interactions", []):
        model = model_name_of(name, WITH_INTERACTIONS)
        if model not in kept:
            continue
        read_back = records.read(model_row(name), rows, WITH_INTERACTIONS)
        if read_back is None or read_back[0] is None:
            fit, fit_warnings = fit_or_rebuild(model_row(name), rows, WITH_INTERACTIONS,
                                               quantile_coefficients)
        else:
            fit, fit_warnings = read_back
        warnings += fit_warnings
        if fit is not None:
            fits.append(fit)
    return ModelFits(fits=fits, warnings=warnings)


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
                             fits: ModelFits, names: list[str], setup: dict[str, object]
                             ) -> StepResult:
    """Screen eligible Training rows and audit the whole tested family on Validation. Why each
    skewed column that no power could be fitted to was read as it is goes in the `setup`, for
    the run log."""
    suite = inputs.run_file["suite"]
    keep = suite.get("interactions", interactions.DEFAULT_INTERACTIONS)
    if not keep:
        return StepResult()
    training = eligible_part_rows(columns, TRAINING)
    validation = eligible_part_rows(columns, VALIDATION)
    screen = interactions.screen_of(
        columns, rows.target, names, fits=fits.fits, seed=rows.seed, keep=keep,
        model_rows=rows, training_eligible=training)
    screen_id = artifact_id_of(INTERACTION_SCREEN, rows.target)
    tests_id = artifact_id_of(INTERACTION_TESTS, rows.target)
    result = StepResult(artifacts=[ArtifactData(
        id=screen_id, kind="table", title=f"Interaction screen for {rows.target}",
        caption=("Every pair screened on Training and the tree rules found there. The rank "
                 f"comes from the Training screen, and Validation tests up to "
                 f"{count_of(keep, 'candidate')}, in rank order. "
                 "A candidate can be tested in more than one form. A fast_score of 0 means the "
                 "screen found no pattern for that pair beyond each Predictor on its own; the "
                 "pair is still ranked, after those with a higher score. "
                 f"{sample_size_text(screen.sample)}. {' '.join(screen.warnings)}").strip(),
        n=screen.sample.size, data=screen.table)], samples=[screen.sample])
    tested = interactions.test_interactions_of(
        columns, rows.target, rows.target_type, screen.kept, seed=rows.seed, level=rows.level,
        artifact_id=tests_id, training_eligible=training, validation_eligible=validation,
        model_rows=rows, unit_key=profile["unit_key"])
    if tested.not_straightened:
        setup["not_straightened"] = tested.not_straightened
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
            change = f"{signed_number_text(gain)}{unit} lower"
        if gain < 0:
            text = (f"The Validation gain in {measure} for {rows.target} from the interaction "
                    f"between {predictors} was {signed_number_text(gain)}{unit}.")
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
