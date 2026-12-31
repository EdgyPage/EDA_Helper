"""explore's rote features and interactions after the Split, and each fitted model's saved
copy of what it was fitted on, on small Studies of their own.
"""

from __future__ import annotations

import dataclasses
import json
import re
import tracemalloc
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import report_checks

import eda_helper as eh
from eda_helper import cache as column_cache
from eda_helper import (clean_dataset, intervals, model_cards, report, report_explore_models,
                        run_file)
from eda_helper import run_plan
from eda_helper import (steps_explore, steps_explore_confirmation, steps_explore_dataset,
                        steps_explore_features, steps_explore_interactions,
                        steps_explore_model_cards,
                        steps_explore_model_fills, steps_explore_model_replay,
                        steps_explore_model_rows, steps_explore_models, steps_explore_run_plan,
                        steps_explore_search, steps_explore_segments, suite_models,
                        understanding)
from eda_helper import workflows
from eda_helper.artifacts import artifact_id_of
from eda_helper.clean_dataset import open_clean_dataset, write_derived_set
from eda_helper.records import (
    ArtifactData,
    Proposal,
    StepInputs,
    StepResult,
)
from eda_helper.run import Run, step_fingerprints_of

import scaling
from test_run_plan import explore_run_file, prepare_run_file
from test_suite_models import many_predictor_rows
from explore_walks import (ACCEPTED, decide_warned, edit_run_file, fewer_resamples,
                           go_to_the_end, new_explore_run, printed_by, read_content)
from test_steps_explore import (BASELINE_ROW, _rote_feature_inputs, _rote_feature_rows,
                                _rote_model_result, card_id_of, interaction_study,
                                model_cards_in, packet_table, understanding_inputs)


# --- Rote features after the Split -----------------------------------------------------------


def test_explore_screens_tests_and_links_the_planted_interaction(tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path)
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    proposal, = [item for item in result.proposals if item.id.startswith("interaction:")
                 and item.change["operation"] == "slope by level"]
    assert set(proposal.columns) == {"staff", "site"}
    evidence = {item.id: item for item in result.artifacts}
    assert set(proposal.artifact_ids) <= evidence.keys()
    claims = [claim for claim in result.claims if claim.ledger_id
              and any(name in claim.citations for name in proposal.artifact_ids)]
    assert any(claim.n == 320 for claim in claims)
    assert any(entry.method == "Interaction features" and entry.p_value is not None
               for entry in result.ledger_entries)


def test_zero_interactions_skips_the_screen(tmp_path: Path) -> None:
    inputs = interaction_study(tmp_path)
    inputs.run_file["suite"]["interactions"] = 0
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    assert not any(item.id.startswith("table:interaction-") for item in result.artifacts)
    assert not any(item.id.startswith("interaction:") for item in result.proposals)


def test_saved_interactions_fit_the_plain_sets_first_then_the_augmented_on_the_same_rows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = interaction_study(tmp_path)
    inputs.run_file["combinations"] = [STAFF_BY_SITE]
    tried = fits_tried(monkeypatch)
    with fewer_resamples():
        steps_explore_models.models(inputs)
    ols = [(listed, rows) for row, listed, rows in tried if row == "ols"]
    listed = [name for name, _ in ols]
    assert listed.count(steps_explore.WITH_INTERACTIONS) == 1
    first = listed.index(steps_explore.WITH_INTERACTIONS)
    assert "full" in listed[:first]
    plain = next(rows for name, rows in reversed(ols[:first]) if name == "full")
    augmented = ols[first][1]
    assert np.array_equal(plain.part, augmented.part)
    assert np.array_equal(plain.values, augmented.values, equal_nan=True)


# The saved interaction the top-models tests fit.
STAFF_BY_SITE = {"name": "staff by site", "operation": "slope by level",
                 "columns": ["staff", "site"], "notes": ""}
# The compared models the top-models tests fit, each helped by the planted interaction.
TOP_MODELS_SUITE = ["ols", "shallow_tree", "gradient_boosting"]


def fits_tried(monkeypatch: pytest.MonkeyPatch
               ) -> list[tuple[str, str, suite_models.ModelRows]]:
    """Every model fit the run tries from here on, in order: its row's name, its list of
    Predictors and the rows it was fitted on, whatever the fit gives."""
    tried = []

    def spied(row: suite_models.ModelRow) -> suite_models.ModelRow:
        def fit(rows: suite_models.ModelRows, set_name: str) -> suite_models.FittedModel:
            tried.append((row.name, set_name, rows))
            return row.fit(rows, set_name)
        return dataclasses.replace(row, fit=fit)

    monkeypatch.setattr(suite_models, "MODELS",
                        tuple(spied(row) for row in suite_models.MODELS))
    return tried


def top_models_inputs(folder: Path, count: int) -> StepInputs:
    """`interaction_study` with its interaction saved, fitting TOP_MODELS_SUITE, and the
    interaction fits for the top `count` of them."""
    inputs = interaction_study(folder)
    inputs.run_file["combinations"] = [STAFF_BY_SITE]
    inputs.run_file["suite"].update(only=list(TOP_MODELS_SUITE),
                                    settings={"gradient_boosting": {"iterations": 20}},
                                    interaction_models=count)
    return inputs


def plain_ranking_of(board: pd.DataFrame) -> list[str]:
    """The rows of the compared plain fits on a leaderboard, best first."""
    return [name.removesuffix(" (full)") for name in board["model"]
            if name.endswith(" (full)") and name != f"{BASELINE_ROW} (full)"]


@pytest.mark.parametrize("setting", ["one", "two", "past the range"])
def test_only_the_top_plain_models_on_validation_are_tried_with_interactions(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, setting: str) -> None:
    # One, a middle value, and a number past both the range and the model count, which the
    # run uses as written: every compared model is then tried, as before the setting.
    count = (run_file.RANGES["suite.interaction_models"][1] + 1
             if setting == "past the range" else {"one": 1, "two": 2}[setting])
    inputs = top_models_inputs(tmp_path, count)
    tried = fits_tried(monkeypatch)
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    leaderboard = {item.id: item for item in result.artifacts}[
        artifact_id_of("table:leaderboard", "value")]
    plain = plain_ranking_of(leaderboard.data)
    assert sorted(plain) == sorted(TOP_MODELS_SUITE)
    interacted = {row for row, listed, _ in tried
                  if listed == steps_explore.WITH_INTERACTIONS
                  and row not in (BASELINE_ROW, *steps_explore.NOT_COMPARED_ROWS)}
    assert interacted == set(plain[:count])
    left = plain[count:]
    assert ("not tried with interactions" in leaderboard.caption) == bool(left), (
        leaderboard.caption)
    # The Run summary counts only the fits made: one plain fit for each model left out.
    for row in left:
        assert result.sizes[f"{row}_fits"] == 1, row


def test_the_segments_and_confirmation_replay_fits_interactions_for_the_kept_models_only(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Two of the three compared models are tried with interactions; the replay the Segments
    # and Confirmation steps share fits them again only for those the models step kept.
    inputs = top_models_inputs(tmp_path, 2)
    with fewer_resamples():
        result = steps_explore_models.models(inputs)
    setup = {item.id: item for item in result.artifacts}[
        artifact_id_of(steps_explore.MODELS_PROFILE, "value")].data
    kept = set(setup.get("interaction_models", []))
    later = dataclasses.replace(inputs, earlier={**inputs.earlier, "models": result})
    tried = fits_tried(monkeypatch)
    _, fits = steps_explore_model_replay._rows_and_fits_again_of(
        later, steps_explore._profile_of(later.earlier, "value"))
    replayed = {row for row, listed, _ in tried if listed == steps_explore.WITH_INTERACTIONS}
    interacted = [fit for fit in fits.fits
                  if fit.predictor_set == steps_explore.WITH_INTERACTIONS]
    assert {fit.name for fit in interacted} == kept
    assert replayed == {fit.row for fit in interacted}, (replayed, kept)


def test_a_model_tried_with_interactions_and_dropped_is_named_with_why() -> None:
    setup = {"tried_with_interactions": ["gradient_boosting", "ols"],
             "not_tried_with_interactions": [],
             "interaction_models": ["ols (with interactions)"]}

    def dropped_in(kept: list[str]) -> list[str]:
        notes = " ".join(steps_explore_interactions.interaction_notes_of(
            {**setup, "interaction_models": kept}))
        return [sentence for sentence in re.split(r"(?<=[.)]) (?=[A-Z])", notes)
                if re.search(r"\b(dropped|not kept|wasn't kept|weren't kept)\b", sentence)]

    (said,) = dropped_in(["ols (with interactions)"])
    assert "gradient boosting" in said.lower() and "OLS" not in said, said
    assert "Validation" in said, said
    assert dropped_in(["ols (with interactions)",
                       "gradient_boosting (with interactions)"]) == []


def test_a_fit_with_interactions_that_has_no_score_is_not_said_to_rank_below() -> None:
    interactions = steps_explore_interactions
    setup = {"tried_with_interactions": ["gradient_boosting", "ols"],
             "not_tried_with_interactions": [], "interaction_models": [],
             "interaction_fits_unranked": {"gradient_boosting": interactions.NOT_FITTED}}
    notes = " ".join(interactions.interaction_notes_of(setup))
    failed, outranked = re.findall(r"[^.]*not kept[^.]*\.", notes)
    assert "failed" in failed and "warning" in failed and "rank" not in failed, failed
    assert "radient boosting" in failed and "didn't rank above" in outranked, notes
    setup["interaction_fits_unranked"] = dict.fromkeys(
        setup["tried_with_interactions"], interactions.NOT_SCORED)
    notes = " ".join(interactions.interaction_notes_of(setup))
    assert "couldn't be scored" in notes and "didn't rank" not in notes, notes


def test_the_models_step_keeps_why_a_fit_with_interactions_has_no_score(
        monkeypatch: pytest.MonkeyPatch) -> None:
    interactions = steps_explore_interactions
    fits = {name: SimpleNamespace(name=f"{name} (with interactions)", row=name,
                                  predictor_set=interactions.WITH_INTERACTIONS)
            for name in ("ols", "elastic_net")}
    plain = [SimpleNamespace(name=f"{name} (full)", row=name, predictor_set="full")
             for name in ("ols", "elastic_net", "gradient_boosting")]
    monkeypatch.setattr(interactions, "fit_with_warnings", lambda row, rows, listed: (
        fits.get(row.name), []))
    monkeypatch.setattr(interactions, "_validation_ranking_keys", lambda rows, given: {
        fit.name: (0.0 if fit is fits["ols"] else 1.0, 0.0) for fit in given
        if fit is not fits["elastic_net"]})
    records = SimpleNamespace(read=lambda *given: None, write=lambda *given: None)
    kept, unranked, _ = interactions._kept_interaction_fits(
        ["ols", "elastic_net", "gradient_boosting"], None, None, plain, records)
    assert kept == [fits["ols"]]
    assert unranked == {"gradient_boosting": interactions.NOT_FITTED,
                        "elastic_net": interactions.NOT_SCORED}


def test_the_report_warning_names_the_training_rows_the_models_read() -> None:
    # A fill's indicator is left out where the Training rows the models read never vary in
    # it, which can be so where the Training part as a whole does vary.
    rows = SimpleNamespace(target="value", fills={}, unvarying_indicators=["staff_was_missing"],
                           part=np.zeros(10, dtype=np.int8))
    result = steps_explore_model_fills._fills_result(rows, None, None)
    (warning,) = [item for item in result.artifacts
                  if item.id == artifact_id_of(steps_explore_model_fills.FILL_WARNING, "value")]
    sentence = warning.data["warning"]
    assert "staff_was_missing" in sentence
    assert "the Training rows the models read" in sentence, sentence
    assert "the Training part" not in sentence, sentence


def test_accept_all_saves_and_replays_a_fitted_interaction(tmp_path: Path) -> None:
    from eda_helper.run_log.lineage import read_lineage

    run = _fitted_interaction_run(tmp_path / "study")
    content = read_content(run._folder)
    saved, = [item for item in content["combinations"] if item["operation"] == "slope by level"]
    lineage, _ = read_lineage(run._folder)
    entries = [item for item in lineage if item.column.startswith(saved["name"] + "=")]
    assert len(entries) == 2
    for entry in entries:
        assert entry.step == "models"
        assert set(entry.raw_columns) == {"staff", "site"}
        assert entry.reason.startswith("Candidate 1 in the Training screen used slope by level")
        assert "Validation rows" in entry.reason and "95% paired interval" in entry.reason
        assert entry.artifact_id == "table:interaction-candidates-value"
        assert entry.decision_id == saved["parameters"]["decision_id"]
        assert entry.accepted_in_bulk
    before = report_checks.published_text(run._folder)
    assert saved["name"] in before
    assert "OLS" in before and "Validation" in before
    board = packet_table(run._folder / "packet" / "table" / "leaderboard-value.csv")
    checked = set(board.loc[board.checked_on_confirmation, "model"])
    assert {"ols (full)", "ols (with interactions)"} <= checked
    printed = printed_by(run.go)
    assert "Report rebuilt; no step ran." in printed
    assert read_content(run._folder)["combinations"] == content["combinations"]

    edit_run_file(run._folder, lambda content: content["suite"].update(interactions=0))
    with fewer_resamples(), pytest.warns(UserWarning, match="Confirmation part has now"):
        run.go()
    kept, _ = read_lineage(run._folder)
    historical = [item for item in kept if item.column.startswith(saved["name"] + "=")]
    assert len(historical) == len(entries)
    for original, item in zip(entries, historical, strict=True):
        assert item.reason == original.reason and item.decision_id == original.decision_id
        assert item.artifact_id == "table:accepted-interactions-value"
    original_table = run._folder / "packet" / "table" / "accepted-interactions-value.csv"
    assert saved["name"] in original_table.read_text(encoding="utf-8")
    # The screen no longer makes the accepted Proposal, yet its Decision still answers one.
    after = read_content(run._folder)
    assert set(after["decisions"]) == {entry["id"] for entry in after["proposals"]}


def test_accepting_features_and_interactions_together_screens_no_new_pair(
        tmp_path: Path) -> None:
    # The screen reads the offered Predictors, so the features and interactions accepted at
    # the models stop can't make new interaction Proposals and a second models stop.
    folder = tmp_path / "study"
    eh.new_study(folder)
    interaction_study(folder)
    run = new_explore_run(folder, {"value": ["staff", "site"]}, grouping=["site"],
                          units={"value": "dollars"})

    def configure(content: dict[str, object]) -> None:
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 5

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        printed = go_to_the_end(run, decide_warned)
    content = read_content(run._folder)
    decided = [name for name, decision in content["decisions"].items()
               if decision["answer"] == "accept"]
    assert any(name.startswith("feature:value:") for name in decided)
    accepted = {name for name in decided if name.startswith("interaction:")}
    assert accepted
    models_stops = [line for text in printed for line in text.splitlines()
                    if line.startswith("Step 7 of 9") and "waits here" in line]
    assert len(models_stops) == 1
    proposed = {item["id"] for item in content["proposals"]
                if item["id"].startswith("interaction:")}
    assert proposed == accepted


def test_two_targets_accept_the_same_interaction_with_a_median_fill(tmp_path: Path) -> None:
    run = _fitted_interaction_run(tmp_path / "study", two_targets=True, with_fill=True)
    content = read_content(run._folder)
    recipes = [item for item in content["combinations"]
               if item["operation"] == "slope by level"]
    assert {item["parameters"]["target"] for item in recipes} == {"value", "second_value"}
    assert len({item["name"] for item in recipes}) == 2
    for target in ("value", "second_value"):
        board = packet_table(run._folder / "packet" / "table" / f"leaderboard-{target}.csv")
        # suite.interaction_models is 1: the best plain model alone is tried with them.
        assert any(name.endswith(f"({steps_explore.WITH_INTERACTIONS})")
                   for name in board["model"])


def test_explore_points_a_segment_lead_to_the_kept_interaction(tmp_path: Path) -> None:
    run = _fitted_interaction_run(tmp_path / "study", localized=True)
    report_file = report_checks.report_path(run._folder)
    text = report_checks.published_text(run._folder)
    assert "Lead for site = north." in text
    assert "This Segment's misses were smaller when the model included the interaction " in text
    assert "features for staff and site." in text
    assert re.search(r"It was picked from [\d,]+ Segments, so expect less of a decrease", text)
    assert "Each extra unit of staff was associated with" in text
    assert "Validation slope contrast" in text
    assert "Unit-clustered interval" in text
    assert "on Validation with the interaction between staff and site." in text
    table = packet_table(run._folder / "packet" / "table" / "interaction-segments-value.csv")
    north, = table.loc[table["segment"] == "site = north"].to_dict("records")
    assert north["median_error_without_interactions"] > north["median_error_with_interactions"]
    assert north["interaction_gain_low"] > 0
    problems = report_checks.problems_in_report(report_file, is_effects=False)
    assert problems == [], problems


def test_confirmation_reforms_segments_from_the_saved_discovery_model(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # suite.interaction_models is 1: the model tried with interactions is whichever plain
    # model ranks best, so the test reads its name from the Leaderboard. It puts the plain
    # fit first there, so the discovery model is not the Leaderboard's winner.
    original_board = steps_explore_segments._ranked_leaderboard_of
    original_found = steps_explore_segments._found_segments_of
    original_again = steps_explore_confirmation._segments_again
    augmented_models = set()
    discoveries = []
    winners = []

    def plain_first(inputs, target, label):
        board = original_board(inputs, target, label)
        is_augmented = board["model"].str.endswith(f"({steps_explore.WITH_INTERACTIONS})")
        augmented_models.update(board["model"][is_augmented])
        return pd.concat([board[~is_augmented], board[is_augmented]], ignore_index=True)

    def find(validation, view, model, profile, grouping):
        discoveries.append(model)
        return original_found(validation, view, model, profile, grouping)

    def again(*arguments):
        winners.append(arguments[-1][0])
        return original_again(*arguments)

    monkeypatch.setattr(steps_explore_segments, "_ranked_leaderboard_of", plain_first)
    monkeypatch.setattr(steps_explore_confirmation, "_segments_again", again)
    for module in (steps_explore_segments, steps_explore_confirmation):
        monkeypatch.setattr(module, "_found_segments_of", find)
    _fitted_interaction_run(tmp_path / "study", localized=True)

    [augmented] = augmented_models
    assert discoveries == [augmented, augmented]
    assert winners == [augmented.replace(f"({steps_explore.WITH_INTERACTIONS})", "(full)")]


def _fitted_interaction_run(
    folder: Path, *, localized: bool = False, two_targets: bool = False,
    with_fill: bool = False,
) -> Run:
    """Use the real Explore runner and its accept_all handoff."""
    eh.new_study(folder)
    interaction_study(folder, localized=localized, with_fill=with_fill, two_targets=two_targets)
    targets = {"value": ["staff", "site"]}
    if two_targets:
        targets["second_value"] = ["staff", "site"]
    run = new_explore_run(folder, targets, grouping=["site"], units={"value": "dollars"})

    def configure(content: dict[str, object]) -> None:
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 1
        if with_fill:
            content["columns"]["fills"]["staff"] = "median"

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    return run


def test_model_cards_and_curves_share_the_permutation_work(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = understanding_inputs(tmp_path, 3)
    source = open_clean_dataset(tmp_path / "clean-orders-1", ["part", "reading_0"])
    original = source["reading_0"][source["part"] == "validation"].to_numpy()
    sorted_original = np.sort(original)
    shuffles = []
    real_predictions = suite_models.predictions_of

    def spy(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
            positions: np.ndarray) -> np.ndarray:
        if fit.row == "ols":
            current = rows.predictors[fit.predictors[0]][positions]
            if (len(current) == len(original)
                    and not np.array_equal(current, original)
                    and np.array_equal(np.sort(current), sorted_original)):
                shuffles.append(fit.name)
        return real_predictions(fit, rows, positions)

    monkeypatch.setattr(suite_models, "predictions_of", spy)
    with fewer_resamples():
        steps_explore_models.models(inputs)

    # Each ols fit, the plain fit's and the search's, shuffles its Validation rows once for
    # its card and its curves together.
    assert shuffles
    assert set(Counter(shuffles).values()) == {understanding.IMPORTANCE_REPEATS}


@pytest.mark.scaling
@pytest.mark.slow
def test_the_models_step_evidence_scales_as_the_model_list_doubles(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Scale the loop that keeps all cards and builds the winner's curves in Explore."""
    monkeypatch.setattr(intervals, "RESAMPLES", 12)
    inputs = understanding_inputs(tmp_path, 3, calendar=False)
    profile = inputs.earlier[steps_explore.STEP_TWO].artifacts[0].data
    rows = many_predictor_rows(scaling.ROWS[0], 1)
    fitted = suite_models.model_row("ols").fit(rows, "full")
    leaderboard = ArtifactData(id="table:leaderboard-target", kind="table", title="",
                                caption="", n=0, data=pd.DataFrame({"model": [fitted.name]}))

    def work_at(count: int) -> Callable[[], list[ArtifactData]]:
        models = [fitted]
        models.extend(dataclasses.replace(fitted, name=f"ols (fit {index})")
                      for index in range(1, count))
        fits = suite_models.ModelFits(fits=models, warnings=[])
        design = {"features": [], "interactions": [], "search_interactions": [],
                  "weights": None}
        fitted_with = {model.name: model_cards.FittedWith(
            dataset=str(profile["dataset"]), design=design, choices={"plain_fit": True})
            for model in models}

        def evidence() -> list[ArtifactData]:
            found = steps_explore_model_cards._measure_model_evidence(
                inputs, profile, rows, fits, refusals={}, chosen=None, entries=[],
                leaderboard=leaderboard, shown=set(fitted_with), clusters=[],
                fitted_with=fitted_with, searched={}, importances={},
                network=steps_explore_model_rows._ExploreNetwork(), measured_then_dropped=set(),
                refused_by_neighbour_check=set())
            cards = [item for item in found if item.id.startswith("model-card:")]
            assert len(found) == count + 1 and len(cards) == count
            assert all(card.data["importances"]["sample"]["size"] == 20_000 for card in cards)
            return found

        return evidence

    scaling.check_time_scales(work_at, (4, 8))
    memory = [_evidence_memory(work_at(count)) for count in (4, 8)]
    print(f"Live bytes at return and peak minus live bytes, 4 to 8 fits: {memory}")
    assert memory[1][0] > memory[0][0]
    assert memory[1][1] <= scaling.FLAT_PEAK_GROWTH * memory[0][1]


def _evidence_memory(job: Callable[[], list[ArtifactData]]) -> tuple[int, int]:
    """Use the traced bytes still live when the call returns as its retained footprint."""
    tracemalloc.start()
    try:
        evidence = job()
        current, peak = tracemalloc.get_traced_memory()
        assert evidence
        return current, peak - current
    finally:
        tracemalloc.stop()


def _rote_ols_card(result: StepResult) -> ArtifactData:
    return model_cards_in(result, "value")[card_id_of("value", "ols (full)")]


def _rote_coefficients(result: StepResult) -> list[dict[str, object]]:
    return _rote_ols_card(result).data["coefficients"]


def _rote_words(value: object) -> str:
    return str(value).lower().replace("_", " ").replace("-", " ")


def _rote_proposals(result: StepResult, column: str, technique: str) -> list[Proposal]:
    on_column = [item for item in result.proposals if column in item.columns]
    return [item for item in on_column
            if technique in _rote_words((item.change, item.evidence))]


def _rote_proposal(result: StepResult, column: str, technique: str) -> Proposal:
    proposals = _rote_proposals(result, column, technique)
    assert len(proposals) == 1, (column, technique, [item.id for item in result.proposals])
    (proposal,) = proposals
    assert proposal.step == "models"
    assert proposal.evidence
    assert proposal.artifact_ids
    assert set(proposal.artifact_ids) <= {a.id for a in result.artifacts}
    return proposal


def test_rote_defaults_enter_the_design_and_lineage_from_training(tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 1)
    table["vendor"] = np.resize(["mail", "air", None, "rail", "air"], len(table))
    table.loc[1, "vendor"] = "rare"
    predictors = ["amount", "vendor", "reading_0"]
    first = _rote_model_result(_rote_feature_inputs(tmp_path / "first", table, predictors,
                                                   grouping=True))
    table.loc[rows:2 * rows - 1, "vendor"] = "validation-only"
    second = _rote_model_result(_rote_feature_inputs(tmp_path / "second", table, predictors,
                                                    grouping=True))
    card = _rote_ols_card(first)
    terms = {entry["term"] for entry in card.data["coefficients"]}
    for name in ("site_count", "reading_0_was_missing"):
        assert name in terms
    for feature in ("month", "quarter", "week", "weekend", "frequency"):
        assert any(feature in _rote_words(term) for term in terms), (feature, terms)
    vendor_levels = {term.removeprefix("vendor=").lower() for term in terms
                     if term.startswith("vendor=")}
    assert any(level.strip("<>") == "na" or "missing" in level for level in vendor_levels)
    assert _rote_coefficients(first) == _rote_coefficients(second)
    made = {entry.column: entry for entry in first.lineage_entries if entry.step == "models"}
    for feature in ("site_count", "reading_0_was_missing"):
        assert feature in made
        assert "Training" in made[feature].reason
        assert made[feature].artifact_id
    fitted = {name: made[name].reason for name in terms & made.keys()}
    assert fitted == {entry.column: entry.reason for entry in second.lineage_entries
                      if entry.column in fitted and entry.step == "models"}


def test_rote_named_features_enter_the_design_only_when_requested(tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    plain = _rote_model_result(_rote_feature_inputs(tmp_path / "plain", table, ["amount"]))
    named = _rote_model_result(_rote_feature_inputs(tmp_path / "named", table, ["amount"],
                                                   named=True))
    plain_names = {entry["name"] for entry in _rote_ols_card(plain).data["predictors"]}
    names = {entry["name"] for entry in _rote_ols_card(named).data["predictors"]}
    history = {"amount_lag", "amount_rolling_7d", "amount_rolling_7d_count",
               "amount_rolling_28d", "amount_rolling_28d_count"}
    assert history <= names - plain_names
    assert any("holiday" in name for name in names - plain_names)
    assert any("days" in name and "ship_date" in name for name in names - plain_names)
    for entry in named.lineage_entries:
        if entry.column in history:
            assert entry.step == "models"
            assert "earlier" in entry.reason.lower()


# --- A free-text Predictor is read only through its features ---------------------------------


def _commented_rows(rows_per_part: int = 416) -> tuple[pd.DataFrame, list[str]]:
    """`_rote_feature_rows` with `comment`, free text: "damaged" on most rows of the upper
    half of value and "fine" on most of the rest, an order number making each value its own,
    and some empty and some missing. Return the table and its raw comments."""
    table = _rote_feature_rows(rows_per_part, 0)
    position = np.arange(len(table)) % rows_per_part
    rng = np.random.default_rng(14)
    upper = (position >= rows_per_part // 2) ^ (rng.random(len(table)) < 0.15)
    words = np.where(upper, "the parcel arrived damaged", "the box arrived fine")
    comments = [f"{word} for order {row}" for row, word in enumerate(words)]
    table["comment"] = pd.Series(comments, dtype=object)
    table.loc[position % 17 == 0, "comment"] = ""
    table.loc[position % 19 == 0, "comment"] = None
    return table, [value for value in table["comment"] if value]


def _commented_inputs(folder: Path, *, tfidf: bool = False) -> StepInputs:
    """`_rote_feature_inputs` of `_commented_rows`, offering amount and comment, with the
    comment's TF-IDF named where `tfidf`."""
    table, _ = _commented_rows()
    inputs = _rote_feature_inputs(folder, table, ["amount", "comment"],
                                  kinds={"comment": "free text"})
    if tfidf:
        inputs.run_file["columns"]["features"] = {"tfidf": ["comment"]}
    return inputs


def _ols_predictors(result: StepResult) -> set[str]:
    return {entry["name"] for entry in _rote_ols_card(result).data["predictors"]}


def test_a_fill_s_indicator_that_never_varies_on_training_is_left_out_with_a_warning(
        tmp_path: Path) -> None:
    # reading_0 is missing in every part, so its indicator varies on Training and is kept;
    # reading_1 is missing only outside Training, so its indicator is 0 on every Training row.
    table = _rote_feature_rows(416, 2)
    position = np.arange(len(table))
    table.loc[(position >= 416) & (position % 7 == 0), "reading_1"] = np.nan
    inputs = _rote_feature_inputs(tmp_path, table, ["amount", "reading_0", "reading_1"])
    inputs.run_file["columns"]["fills"] = {"reading_0": "median", "reading_1": "median"}
    result = _rote_model_result(inputs)
    names = _ols_predictors(result)
    assert "reading_0_was_missing" in names
    assert "reading_1_was_missing" not in names
    links = report.ReportLinks(artifacts={item.id: item for item in result.artifacts},
                               predictors=[], step_titles={}, guide_titles={}, run="run",
                               datasets=[], units={}, made_by={}, level=0.95)
    shown = "\n".join(report_explore_models._fills_html(
        dataclasses.replace(inputs, earlier={report_explore_models.MODELS: result}), links,
        "value"))
    (warning,) = re.findall(r'<p class="warning">(.*?)</p>', shown)
    assert "reading_1_was_missing" in warning and "never varies" in warning
    assert "reading_0_was_missing" not in warning


def test_a_free_text_predictor_is_fitted_through_its_on_features_never_itself(
        tmp_path: Path) -> None:
    result = _rote_model_result(_commented_inputs(tmp_path))
    names = _ols_predictors(result)
    assert "comment" not in names
    from_comment = [_rote_words(name) for name in names if name.startswith("comment")]
    for feature in ("characters", "words", "empty or missing"):
        assert any(feature in name for name in from_comment), (feature, names)
    made = next(item for item in result.artifacts
                if item.id == artifact_id_of(steps_explore_features.FEATURE_TABLE, "value"))
    assert {"characters", "words", "empty or missing"} <= set(made.data["feature"])


def test_a_bag_of_words_is_proposed_and_adds_a_column_per_kept_term_once_accepted(
        tmp_path: Path) -> None:
    inputs = _commented_inputs(tmp_path)
    result = _rote_model_result(inputs)
    proposal = _rote_proposal(result, "comment", "bag of words")
    assert not any("damaged" in name for name in _ols_predictors(result))
    accepted = _ols_predictors(_rote_model_result(inputs, (proposal, "accept")))
    assert any("damaged" in name for name in accepted), accepted
    rejected = _ols_predictors(_rote_model_result(inputs, (proposal, "reject")))
    assert not any("damaged" in name for name in rejected)


def test_tf_idf_components_are_fitted_only_where_the_run_file_names_them(
        tmp_path: Path) -> None:
    plain = _ols_predictors(_rote_model_result(_commented_inputs(tmp_path / "plain")))
    named = _ols_predictors(_rote_model_result(_commented_inputs(tmp_path / "named",
                                                                 tfidf=True)))
    assert not any("tf idf" in _rote_words(name) or "tfidf" in name for name in plain)
    added = named - plain
    assert any("tf idf" in _rote_words(name) or "tfidf" in name for name in added), named


def test_no_raw_text_value_reaches_the_models_step_s_artifacts_or_proposals(
        tmp_path: Path) -> None:
    inputs = _commented_inputs(tmp_path)
    result = _rote_model_result(inputs)
    proposal = _rote_proposal(result, "comment", "bag of words")
    accepted = _rote_model_result(inputs, (proposal, "accept"))
    _, raw = _commented_rows()
    written = []
    for step in (result, accepted):
        for item in step.artifacts:
            data = item.data
            if isinstance(data, pd.DataFrame):
                data = data.to_csv(index=False)
            written.append(f"{item.title} {item.caption} {json.dumps(data, default=str)}")
        written += [f"{item.evidence} {json.dumps(item.change, default=str)}"
                    for item in step.proposals]
        written += [entry.reason for entry in step.lineage_entries]
    text = "\n".join(written)
    assert not [value for value in raw if value in text]


def test_rote_proposed_clipping_and_group_aggregates_cite_their_checks(tmp_path: Path) -> None:
    inputs = _rote_feature_inputs(tmp_path, _rote_feature_rows(416, 1), ["amount", "reading_0"],
                                 grouping=True)
    result = _rote_model_result(inputs)
    clipped = _rote_proposal(result, "reading_0", "clipping")
    _rote_proposal(result, "amount", "group aggregate")
    accepted = _rote_model_result(inputs, (clipped, "accept"))
    rejected = _rote_model_result(inputs, (clipped, "reject"))
    entries = [entry for entry in accepted.lineage_entries if entry.decision_id == clipped.id]
    assert entries
    accepted_terms = {entry["term"] for entry in _rote_coefficients(accepted)}
    assert any(entry.column in accepted_terms and "Training" in entry.reason
               for entry in entries)
    assert _rote_coefficients(result) == _rote_coefficients(rejected)


def test_rote_quantile_bin_choice_uses_the_same_validation_and_ignores_confirmation(
        tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)
    inputs = _rote_feature_inputs(tmp_path / "original", table, ["amount"])
    result = _rote_model_result(inputs)
    proposed = _rote_proposal(result, "amount", "quantile bin")
    assert "unbinned" in proposed.evidence.lower()
    evidence = [item for item in result.artifacts if item.id in proposed.artifact_ids]
    assert any("Validation" in (item.title + item.caption) and item.n == rows
               for item in evidence)
    choice = proposed.evidence + json.dumps(proposed.change)
    assert re.search(r'\b2 bins\b|"(?:bin_count|count|bins)":\s*2\b', choice), choice
    table.loc[2 * rows:, "value"] *= -100
    changed = _rote_model_result(_rote_feature_inputs(tmp_path / "changed", table, ["amount"]))
    assert _rote_proposal(changed, "amount", "quantile bin") == proposed
    accepted = _rote_model_result(inputs, (proposed, "accept"))
    assert any(entry.decision_id == proposed.id and "Training" in entry.reason
               for entry in accepted.lineage_entries)
    linear = _rote_feature_rows(rows, 0)
    linear["value"] = 3 * linear["amount"] + 2
    linear_inputs = _rote_feature_inputs(tmp_path / "linear", linear, ["amount"])
    linear_fit = _rote_model_result(linear_inputs)
    assert not _rote_proposals(linear_fit, "amount", "quantile bin")


@pytest.mark.scaling
@pytest.mark.slow
def test_finding_numbers_that_repeat_a_category_keeps_peak_flat_as_predictors_double() -> None:
    """The loop over numbers and categories that runs once the unbinned model can't be fitted:
    each pair of columns is let go before the next."""
    rows = scaling.ROWS[0]
    rng = np.random.default_rng(26)

    def job_at(count: int) -> Callable[[], dict[str, str]]:
        numbers = [f"number_{index}" for index in range(count)]
        categories = [f"category_{index}" for index in range(count)]
        columns = {name: pd.Series(rng.normal(size=rows)) for name in numbers}
        columns |= {name: pd.Series(pd.Categorical.from_codes(
            rng.integers(0, 8, rows), categories=list("abcdefgh"))) for name in categories}
        types = dict.fromkeys(numbers, "numeric") | dict.fromkeys(categories, "categorical")
        context = SimpleNamespace(profile={"types": types}, training=np.ones(rows, dtype=bool))
        return lambda: steps_explore_features._numbers_repeating_a_category(
            context, columns, [*numbers, *categories], numbers, {})

    scaling.check_peak_flat(job_at, (2, 4))


def test_rote_target_encoding_uses_training_levels_and_split_units(tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)
    inputs = _rote_feature_inputs(tmp_path / "grouped", table, ["amount", "vendor"])
    proposed = _rote_model_result(inputs)
    encoding = _rote_proposal(proposed, "vendor", "target encoding")
    encoded = _rote_model_result(inputs, (encoding, "accept"))
    evidence = [item for item in proposed.artifacts if item.id in encoding.artifact_ids]
    words = _rote_words([(item.title, item.caption, item.data) for item in evidence])
    assert "unit" in words and "support" in words and "fallback" in words
    assert _rote_coefficients(proposed) != _rote_coefficients(encoded)
    table["unit_id"] = np.arange(len(table)).astype(str)
    singletons = _rote_feature_inputs(tmp_path / "singletons", table, ["amount", "vendor"])
    singleton_proposed = _rote_model_result(singletons)
    singleton_encoding = _rote_proposal(singleton_proposed, "vendor", "target encoding")
    singleton_result = _rote_model_result(singletons, (singleton_encoding, "accept"))
    assert _rote_coefficients(encoded) != _rote_coefficients(singleton_result)
    table.loc[:rows - 1, "vendor"] = (np.arange(rows) % 50).astype(str)
    at_floor = _rote_model_result(_rote_feature_inputs(tmp_path / "floor", table, ["vendor"]))
    assert not _rote_proposals(at_floor, "vendor", "target encoding")


@pytest.mark.scaling
@pytest.mark.slow
def test_rote_models_scale_with_numeric_predictor_width(tmp_path: Path) -> None:
    """The `rote-models-5d8a6f9` baseline fixes 416 rows per part and OLS in suite.only."""
    def model_job(width: int) -> Callable[[], StepResult]:
        rows = _rote_feature_rows(416, width)
        inputs = _rote_feature_inputs(tmp_path / str(width), rows,
                                     [f"reading_{index}" for index in range(width)],
                                     grouping=True)
        return lambda: _rote_model_result(inputs)

    jobs = {width: model_job(width) for width in (2, 4)}
    scaling.check_time_scales(jobs.__getitem__, (2, 4))
    scaling.check_peak_flat(jobs.__getitem__, (2, 4))


# --- Each fitted model saved: handed to the runner, written outside the Data packet -----------


def _kept_copy_inputs(folder: Path, table: pd.DataFrame, unit: str | None,
                      original_units: np.ndarray | None = None
                      ) -> tuple[StepInputs, np.ndarray]:
    """Draw the Split on the original rows, then keep its codes with the Clean dataset."""
    from eda_helper import data_quality, split

    types = {"value": {"type": "numeric"}, "vendor": {"type": "categorical"},
             "unit_id": {"type": "identifier"}, "assigned_part": {"type": "categorical"}}
    cache_folder = folder / "typed-columns-orders"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    prepare = prepare_run_file(unit)
    prepare["split"].update(method="column", unit_key=unit, floors=None, rebalance=None,
                           partition_column="assigned_part", seed=41,
                           partition_map={part: [part] for part in clean_dataset.PARTS})
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare, prepare_path)
    opened = clean_dataset.open_clean_dataset(cache_folder)
    groups = data_quality.duplicate_groups(opened)
    drawn = split.split_of(opened, prepare["split"], grouping_columns=[], check_columns=[],
                           name="split-orders-1", duplicate_groups=groups)
    units = drawn.units if original_units is None else original_units
    clean_folder = folder / "clean-orders-1"
    clean_dataset.write_clean_dataset(
        clean_folder, cache_folder=cache_folder, cached_columns=list(types), new_columns={},
        part=drawn.part, lineage={"entries": [], "cleaning_scripts": []}, profile={},
        run_file=prepare_path, split_units=units)
    content = explore_run_file(targets={"value": ["vendor"]}, grouping=[], periods=[],
                               clean_datasets=[clean_folder.name])
    content["suite"]["only"] = ["ols"]
    content["suite"]["search"] = "off"
    content["suite"]["interaction_models"] = 1
    inputs = StepInputs(run_file=content, study_folder=folder)
    return dataclasses.replace(inputs, earlier={
        steps_explore.STEP_TWO: steps_explore_dataset.clean_dataset_and_objective(inputs),
        steps_explore_search.PRUNING_STEP: StepResult(),
    }), units


@pytest.mark.parametrize("key", ["shared", "missing", "unnamed"])
def test_rote_target_encoding_excludes_kept_copies_by_the_saved_split_unit(
        tmp_path: Path, key: str) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)[["value", "vendor", "unit_id"]].copy()
    table["assigned_part"] = np.repeat(clean_dataset.PARTS, rows)
    table.iloc[1] = table.iloc[0]
    if key == "missing":
        table.loc[:1, "unit_id"] = None
    unit = None if key == "unnamed" else "unit_id"
    before, units = _kept_copy_inputs(tmp_path / "before", table, unit)
    assert units[0] == units[1]
    proposal = _rote_proposal(_rote_model_result(before), "vendor", "target encoding")
    accepted = _rote_model_result(before, (proposal, "accept"))
    table.loc[0, "value"] += 1e6
    after, _ = _kept_copy_inputs(tmp_path / "after", table, unit, units)
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    saved = next(item.data for item in accepted.artifacts if item.id == setup_id)
    saved = json.loads(json.dumps(saved))
    scores = []
    for inputs in (before, after):
        profile = steps_explore._profile_of(inputs.earlier, "value")
        columns = steps_explore_model_replay._replay_model_columns(
            inputs.study_folder, profile, saved, level=intervals.confidence_of(inputs.run_file))
        scores.append(columns["vendor_target_mean"].to_numpy())
    assert np.isfinite(scores[0][units == units[0]]).all()
    np.testing.assert_array_equal(scores[0][units == units[0]], scores[1][units == units[0]])
    assert np.any(scores[0][units != units[0]] != scores[1][units != units[0]])


def test_rote_target_encoding_replays_the_saved_known_missing_and_unseen_levels(
        tmp_path: Path) -> None:
    rows = 416
    table = _rote_feature_rows(rows, 0)
    table.loc[rows:rows + 2, "vendor"] = ["1", None, "unseen"]
    inputs = _rote_feature_inputs(tmp_path, table, ["vendor"])
    proposal = _rote_proposal(_rote_model_result(inputs), "vendor", "target encoding")
    accepted = _rote_model_result(inputs, (proposal, "accept"))
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    saved = next(item.data for item in accepted.artifacts if item.id == setup_id)
    saved = json.loads(json.dumps(saved))
    encoding = next(item for item in saved["features"] if item["kind"] == "target encoding")
    (mapping,) = encoding["parameters"]["mapping"]
    payload = mapping["level_values"]
    known = dict(zip(payload["levels"], payload["values"], strict=True))
    profile = steps_explore._profile_of(inputs.earlier, "value")
    replayed = steps_explore_model_replay._replay_model_columns(
        inputs.study_folder, profile, saved, level=intervals.confidence_of(inputs.run_file))
    expected = [known["1"], payload["missing"], mapping["unseen level fallback"]]
    assert replayed["vendor_target_mean"].iloc[rows:rows + 3].tolist() == expected


def test_rote_legacy_kept_copies_use_only_the_matching_prepare_cache(tmp_path: Path) -> None:
    from eda_helper.artifacts import write_artifact

    rows = 416
    table = _rote_feature_rows(rows, 0)[["value", "vendor", "unit_id"]].copy()
    table["assigned_part"] = np.repeat(clean_dataset.PARTS, rows)
    table.iloc[1] = table.iloc[0]
    _, units = _kept_copy_inputs(tmp_path, table, None)
    clean = tmp_path / "clean-orders-1"
    assert steps_explore._legacy_typed_cache(clean, len(table)) is None
    from eda_helper.paths import SPLIT_UNITS_FILE
    (clean / SPLIT_UNITS_FILE).unlink()
    profile = {"kept_copies": True}
    recovered, _ = steps_explore._rote_unit_codes(clean, profile, {}, None, len(table))
    assert recovered is None
    old_run = tmp_path / "run-prepare-orders-1"
    old_run.mkdir()
    (old_run / "run.json").write_bytes((clean / "run.json").read_bytes())
    write_artifact(ArtifactData(
        id="profile:data-quality", kind="test result", title="The typed columns",
        caption="The original typed columns for the Split", n=len(table),
        data={"typed_columns": "typed-columns-orders"}), old_run / "packet")
    restored, _ = steps_explore._rote_unit_codes(clean, profile, {}, None, len(table))
    np.testing.assert_array_equal(restored, units)


@pytest.mark.parametrize(("section", "key", "value"), [
    ("columns", "grouping_columns", ["site"]),
    ("columns", "period_columns", ["ordered_at"]),
    ("effects", "outcome_time_column", "arrived_at"),
])
def test_rote_feature_roles_reach_the_runner_and_invalidate_the_model_checkpoint(
        tmp_path: Path, section: str, key: str, value: str | list[str]) -> None:
    original = run_file.starting_run_file("explore")
    changed = original | {section: original[section] | {key: value}}
    model_step = next(step for step in workflows.EXPLORE.steps
                      if step.function is steps_explore_models.models)
    scoped = workflows.run_file_sections(model_step.reads, changed)
    assert scoped[section][key] == value
    before = step_fingerprints_of(tmp_path, original)
    after = step_fingerprints_of(tmp_path, changed)
    for step in ("models", "segments_and_leads", "confirmation"):
        assert after[step] != before[step]


def test_rote_left_out_sources_stay_out_of_named_and_default_features(tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    original = _rote_feature_inputs(tmp_path, table, ["amount", "site", "vendor"],
                                    named=True, grouping=True)
    blocked = {"amount", "site", "ship_date"}
    content = original.run_file | {"decisions": {
        f"leave_out:value:{name}": ACCEPTED for name in blocked}}
    inputs = dataclasses.replace(original, run_file=content)
    earlier = original.earlier | {
        steps_explore.STEP_TWO: steps_explore_dataset.clean_dataset_and_objective(inputs)}
    with fewer_resamples():
        result = steps_explore_models.models(dataclasses.replace(inputs, earlier=earlier))
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    settings = next(item.data for item in result.artifacts if item.id == setup_id)
    fitted = set()
    for item in settings["features"]:
        fitted.update(item["sources"])
    assert fitted
    assert blocked.isdisjoint(fitted)
    assert all(blocked.isdisjoint(item.columns) for item in result.proposals)
    assert all(blocked.isdisjoint(item.raw_columns) for item in result.lineage_entries)


def test_rote_numeric_group_counts_replay_on_numeric_labels(tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    table["group_number"] = np.where(table.index % 3 == 0, 1.25, 3.5)
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"])
    inputs.run_file["columns"]["grouping_columns"] = ["group_number"]
    plan = steps_explore_run_plan.run_plan_proposal(inputs)
    assert any("group_number" in warning for item in plan.proposals for warning in item.warn)
    result = _rote_model_result(inputs)
    setup_id = artifact_id_of(steps_explore.MODELS_PROFILE, "value")
    setup = next(item.data for item in result.artifacts if item.id == setup_id)
    saved = json.loads(json.dumps(setup))
    profile = steps_explore._profile_of(inputs.earlier, "value")
    replayed = steps_explore_model_replay._replay_model_columns(
        inputs.study_folder, profile, saved, level=intervals.confidence_of(inputs.run_file))
    counts = table.loc[:415, "group_number"].value_counts()
    expected = table["group_number"].map(counts).to_numpy()
    np.testing.assert_array_equal(replayed["group_number_count"], expected)


def test_rote_missing_split_keys_do_not_support_bins_or_change_encoding_units(
        tmp_path: Path) -> None:
    table = _rote_feature_rows(416, 0)
    table.loc[208:415, "unit_id"] = None
    inputs = _rote_feature_inputs(tmp_path, table, ["amount", "vendor"])
    profile = steps_explore._profile_of(inputs.earlier, "value")
    columns = steps_explore_model_rows._model_columns_of(
        tmp_path, profile, {"full": ["amount", "vendor"]})
    context = steps_explore_features._rote_inputs(
        tmp_path, profile, columns, ["amount", "vendor"])
    assert context.units is not None
    assert np.unique(context.units[208:416]).size == 208
    assert pd.isna(context.bin_units[208:416]).all()
    assert steps_explore_features._fitted_number_rote(context, "amount", "quantile bins",
                                             bin_count=2) is None
    available = dataclasses.replace(context, bin_units=context.units)
    assert steps_explore_features._fitted_number_rote(available, "amount", "quantile bins",
                                             bin_count=2) is not None
    _rote_proposal(_rote_model_result(inputs), "vendor", "target encoding")


@pytest.mark.parametrize("stale", [False, True])
def test_rote_legacy_unit_lookup_follows_prepare_decisions(stale: bool) -> None:
    prepare = prepare_run_file("unit_id")
    prepare["decisions"]["unit_key:unit_id"] = ACCEPTED | {"answer": "change", "stale": stale}
    assert run_plan.prepared_split_unit(prepare) == ("unit_id", True)
    prepare["proposals"].clear()
    assert run_plan.prepared_split_unit(prepare) == (None, False)


def test_rote_level_payload_reads_older_record_shapes_with_the_same_values() -> None:
    columns = pd.Series([1.25, None, 7.0, 3.5])
    old = [{"level": 1.25, "rows": 3}, {"level": 3.5, "rows": 8},
           {"level": None, "rows": 2}]
    new = {"levels": [1.25, 3.5], "values": [3, 8], "missing": 2}
    for saved in (old, new):
        np.testing.assert_array_equal(
            model_cards._replay_level_counts(columns, saved, missing=True),
            [3, 2, 0, 8])


def test_rote_named_history_keeps_raw_lineage_for_non_offered_transforms(
        tmp_path: Path) -> None:
    from eda_helper.run_log.lineage import write_lineage
    from eda_helper.records import LineageEntry

    table = _rote_feature_rows(416, 0)
    table["converted"] = 2 * table["amount"]
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"])
    inputs.run_file["columns"]["features"] = {"lags": ["converted"]}
    write_lineage(tmp_path / "clean-orders-1", [LineageEntry(
        column="converted", step="clean_dataset_export", reason="Convert the amount.",
        raw_columns=["amount"])], [])
    result = _rote_model_result(inputs)
    traces = [item.raw_columns for item in result.lineage_entries
              if item.column == "converted_lag"]
    assert traces == [["amount", "unit_id", "order_date"]]


def test_rote_explicit_missing_mapped_values_do_not_use_the_unseen_fallback() -> None:
    columns = pd.Series([1.25, None, 7.0, 3.5])
    old = [{"level": 1.25, "value": None}, {"level": 3.5, "value": 8},
           {"level": None, "value": None}]
    new = {"levels": [1.25, 3.5], "values": [None, 8], "missing": None, "has_missing": True}
    for saved in (old, new):
        values, missing = model_cards._decode_level_payload(saved, "value")
        actual = model_cards._level_values_from(columns, values, fallback=7,
                                                           missing=missing)
        np.testing.assert_array_equal(actual, [np.nan, np.nan, 7, 8])


def test_rote_pointwise_replay_transforms_the_saved_fill_without_erasing_missingness() -> None:
    columns = {"amount": pd.Series([np.nan, 3., 20.])}
    feature = model_cards.RoteFeature(
        kind="clipping", sources=("amount",), names=("amount_clipping",),
        parameters={"bounds": [0., 10.], "source_fill": 15.})
    (saved,) = model_cards.feature_recipes_of({"features": [feature.saved()]})
    values = model_cards.pointwise_feature_columns(columns, saved)
    assert values["amount_clipping"].tolist() == [10., 3., 10.]
    assert columns["amount"].isna().tolist() == [True, False, False]


@pytest.mark.parametrize("lineage_available", [False, True])
def test_rote_derived_predictor_retains_the_supplied_column_and_checks_its_lineage(
        tmp_path: Path, lineage_available: bool) -> None:
    from eda_helper.run_log.lineage import lineage_json_of
    from eda_helper.records import LineageEntry

    table = _rote_feature_rows(416, 0)
    inputs = _rote_feature_inputs(tmp_path, table, ["amount"])
    clean = tmp_path / "clean-orders-1"
    derived = tmp_path / "periods-orders-1"
    levels = pd.Series(pd.Categorical(np.resize(["early", "late"], len(table))))
    lineage = {}
    if lineage_available:
        lineage = lineage_json_of([LineageEntry(
            column="period", step="periods", reason="Make Periods from order dates.",
            raw_columns=["order_date"])], [])
    write_derived_set(derived, clean, {"period": levels}, lineage=lineage)
    inputs.run_file["inputs"]["derived_sets"] = [derived.name]
    inputs.run_file["objective"]["targets"][0]["predictors"].append("period")
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    result = _rote_model_result(inputs)
    card = _rote_ols_card(result)
    names = {item["name"] for item in card.data["predictors"]}
    assert "period" in names
    assert ("period_frequency" in names) == lineage_available
    traces = [item.raw_columns for item in result.lineage_entries
              if item.column == "period_frequency"]
    warnings = [item.data["warning"] for item in result.artifacts
                if item.id.startswith("test:feature-warning-value")]
    if lineage_available:
        assert traces == [["order_date"]]
        assert not any("need Raw data Lineage" in item for item in warnings)
    else:
        assert not traces
        assert any("features that read period need Raw data Lineage" in item
                   for item in warnings)
    item_id = artifact_id_of("table:model-rows", "value")
    (rows,) = [item.data for item in result.artifacts if item.id == item_id]
    assert rows.set_index("part").at["training", "complete"] == 416
