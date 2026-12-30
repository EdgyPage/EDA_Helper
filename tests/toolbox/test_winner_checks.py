"""Check a winning model on held-out predictions and shared Unit draws."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from eda_helper import intervals, winner_checks
from scaling import ROWS, check_peak_flat, check_time_scales


def predicted_part(actual: np.ndarray, winner: np.ndarray, runner: np.ndarray,
                   *, units: np.ndarray | None = None, weights: np.ndarray | None = None
                   ) -> winner_checks.PartPredictions:
    """Already scored predictions for two mapped models."""
    return winner_checks.PartPredictions(
        actual=actual, predictions={"winner": winner, "runner": runner},
        units=np.arange(len(actual)) if units is None else units, weights=weights)


def looked_at(validation: winner_checks.PartPredictions,
              confirmation: winner_checks.PartPredictions,
              groups: list[tuple[str, str, np.ndarray]], *,
              target_type: str = "numeric"
              ) -> winner_checks.WinnerChecks:
    """Check the chosen winner and runner-up at the same level and seed as their scores."""
    return winner_checks.checks_of(validation, confirmation, target_type=target_type,
                                   winner="winner", runner_up="runner", groups=iter(groups),
                                   level=0.95, seed=11)


@pytest.fixture(autouse=True)
def fewer_draws(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)


def test_a_small_segment_can_account_for_the_entire_lead() -> None:
    actual = np.arange(40, dtype=float)
    north = np.arange(4)
    next_best = actual + 1
    next_best[north] += 4
    scored = predicted_part(actual, actual + 1, next_best)

    result = looked_at(scored, scored, [("Segment", "north", north),
                                          ("Segment", "elsewhere", np.arange(4, 40))])

    lead = result.lead.set_index("bin")
    assert lead.loc["north", "rows"] == 4
    assert lead.loc["north", ["lead", "low", "high"]].tolist() == pytest.approx([-4] * 3)
    assert lead.loc["north", "share"] == pytest.approx(1)
    assert lead.loc["elsewhere", "lead"] == 0
    warnings = winner_checks.warnings_of(result.facts, result.lead, {})
    assert any("north" in sentence and "lead over runner" in sentence for sentence in warnings)


def test_a_bin_with_an_empty_unit_resample_keeps_the_lead_without_an_interval() -> None:
    actual = np.arange(4, dtype=float)
    scored = predicted_part(actual, actual + 1, actual + 2)

    result = looked_at(scored, scored, [("Segment", "north", np.array([0]))])

    north = result.lead.iloc[0]
    assert north["lead"] == -1
    assert np.isnan(north["low"])
    assert np.isnan(north["high"])


def test_the_same_lead_across_two_large_segments_gives_no_warning() -> None:
    actual = np.arange(40, dtype=float)
    scored = predicted_part(actual, actual + 1, actual + 2)

    result = looked_at(scored, scored, [("Segment", "north", np.arange(20)),
                                          ("Segment", "south", np.arange(20, 40))])

    assert result.lead["share"].tolist() == pytest.approx([0.5, 0.5])
    assert result.facts.distinct_predictions == {"winner": 40, "runner": 40}
    assert winner_checks.warnings_of(result.facts, result.lead, {}) == []


def test_an_overturn_is_visible_when_the_models_switch_places_between_parts() -> None:
    actual = np.arange(40, dtype=float)
    validation = predicted_part(actual, actual + 1, actual + 2)
    confirmation = predicted_part(actual, actual + 2, actual + 1)

    result = looked_at(validation, confirmation, [])

    shares = result.stability.set_index(["part", "model"])["share"]
    assert shares["validation", "winner"] == 1
    assert shares["confirmation", "runner"] == 1
    warnings = winner_checks.warnings_of(result.facts, result.lead, {})
    assert any("Validation" in text and "Confirmation" in text for text in warnings)


@pytest.mark.parametrize(("target_type", "rule"), [
    ("numeric", "the smallest median error, then the smallest 90th-percentile error"),
    ("boolean", "the largest AUC, then the calibration nearest 0 (the share of yes less the "
                "mean chance)"),
    ("categorical", "the smallest log loss across all classes"),
])
def test_an_overturn_says_what_first_ranks_by_and_over_which_models(
        target_type: str, rule: str) -> None:
    # A model scored on Confirmation only as a Segment's best can miss by less than either
    # model named here: the sentence names the models it ranks, and that one isn't among them.
    ranked = {"baseline (full)": 1, "gradient_boosting (with interactions)": 90,
              "gradient_boosting (full)": 95}
    facts = winner_checks.WarningFacts(
        winner="gradient_boosting (with interactions)", runner_up="gradient_boosting (full)",
        confirmation_winner="gradient_boosting (full)", validation_share=None,
        confirmation_share=None, rows=100, target_type=target_type,
        distinct_predictions=ranked)

    warnings = winner_checks.warnings_of(facts, pd.DataFrame(
        columns=winner_checks.LEAD_COLUMNS), {"winner_min_distinct": 1})

    assert warnings == [
        "gradient_boosting (with interactions) comes first on the Validation part and "
        f"gradient_boosting (full) on the Confirmation part, by {rule}, among baseline (full), "
        "gradient_boosting (with interactions) and gradient_boosting (full). A model scored "
        "on the Confirmation part for another reason, such as a Segment's best, is not ranked "
        "here; the compared_for_first column of the Confirmation Topic's table of chosen "
        "models marks those that are. The winner stays the one chosen on the Validation part."]


def test_a_model_that_gives_one_value_is_said_to_give_one_prediction() -> None:
    actual = np.arange(40, dtype=float)
    result = looked_at(*[predicted_part(actual, actual, np.full(40, 3.0))] * 2, [])
    warnings = winner_checks.warnings_of(result.facts, result.lead, {})
    assert any("gives only 1 distinct prediction on" in warning for warning in warnings)


def test_fewer_than_five_distinct_predictions_warns_at_the_default_threshold() -> None:
    actual = np.tile(np.arange(4, dtype=float), 10)
    scored = predicted_part(actual, actual, np.arange(40) + 100)

    result = looked_at(scored, scored, [])

    assert result.facts.distinct_predictions["winner"] == 4
    warnings = winner_checks.warnings_of(result.facts, result.lead, {})
    assert len(warnings) == 1
    warning = warnings[0]
    assert "winner" in warning and ("distinct" in warning or "different" in warning)
    limits = {"winner_min_distinct": 4}
    assert winner_checks.warnings_of(result.facts, result.lead, limits) == []


@pytest.mark.parametrize("target_type", ["boolean", "categorical"])
def test_chance_model_leads_use_row_log_loss(target_type: str) -> None:
    actual = np.tile([0, 1], 20)
    better = np.where(actual == 1, 0.9, 0.1)
    worse = np.where(actual == 1, 0.6, 0.4)
    if target_type == "categorical":
        better = np.column_stack([1 - better - 0.01, better, np.full(len(actual), 0.01)])
        worse = np.column_stack([1 - worse - 0.01, worse, np.full(len(actual), 0.01)])
    scored = predicted_part(actual, better, worse)

    result = looked_at(scored, scored, [("Predictor", "low", np.arange(0, 40, 2))],
                       target_type=target_type)

    expected = np.log(0.6 / 0.9) if target_type == "boolean" else np.log(0.59 / 0.89)
    assert result.lead["lead"].iloc[0] == pytest.approx(expected)


def test_rank_stability_draws_whole_units_and_uses_the_score_seed() -> None:
    actual = np.zeros(4)
    scored = predicted_part(actual, np.array([0., 0., 0., 3.]), np.full(4, 2.),
                            units=np.array(["A", "A", "A", "B"]))

    result = looked_at(scored, scored, [])

    # The winner wins unless two copies of B are drawn. Seed 11 draws BB five times.
    shares = result.stability.set_index(["part", "model"])["share"]
    assert shares["validation", "winner"] == pytest.approx(0.75)
    assert shares["confirmation", "runner"] == pytest.approx(0.25)


def test_stability_uses_the_scored_rank_instead_of_mean_absolute_loss(
        monkeypatch: pytest.MonkeyPatch) -> None:
    actual = np.zeros(40)
    winner = np.zeros(40)
    winner[-1] = 100
    runner = np.ones(40)
    assert np.abs(actual - winner).mean() > np.abs(actual - runner).mean()
    scored = replace(predicted_part(actual, winner, runner),
                     ranking_draws={"winner": np.array([[0, 0], [0, 1]]),
                                    "runner": np.array([[1, 1], [0, 2]])})

    def unexpected_draws(*args: object, **kwargs: object) -> None:
        pytest.fail("The scoring pass already made these draws.")

    monkeypatch.setattr(winner_checks, "unit_resampled_intervals_of", unexpected_draws)
    result = looked_at(scored, scored, [])
    assert result.stability["share"].tolist() == [1, 0, 1, 0]


def test_binary_stability_uses_calibration_when_drawn_units_have_no_auc() -> None:
    actual = np.tile([0, 1], 20)
    scored = replace(
        predicted_part(actual, np.full(40, 0.75), np.full(40, 0.25)),
        ranking_draws={"winner": np.array([[np.nan, 0.1], [-0.2, 0.3], [np.nan, np.nan]]),
                       "runner": np.array([[np.nan, 0.3], [-0.2, 0.3], [np.nan, np.nan]])})
    result = looked_at(scored, scored, [], target_type="boolean")
    assert result.stability["share"].tolist() == [0.75, 0.25, 0.75, 0.25]


def test_lead_bins_share_one_draw_stream_across_groups(
        monkeypatch: pytest.MonkeyPatch) -> None:
    actual = np.arange(40, dtype=float)
    scored = predicted_part(actual, actual + 1, actual + 2)
    intervals_of = winner_checks.estimates_with_unit_intervals_of
    streams = []

    def record_stream(*args: object, **kwargs: object) -> object:
        streams.append(1)
        return intervals_of(*args, **kwargs)

    monkeypatch.setattr(winner_checks, "estimates_with_unit_intervals_of", record_stream)
    found = looked_at(scored, scored, [("Segment", "north", np.arange(20)),
                                       ("Predictor", "high", np.arange(20, 40))])
    assert found.lead["group"].tolist() == ["Segment", "Predictor"]
    assert found.lead["lead"].tolist() == pytest.approx([-1, -1])
    assert len(streams) == 1


def test_lead_in_a_bin_uses_the_split_weights_from_the_scores() -> None:
    actual = np.arange(8, dtype=float)
    runner = actual + np.tile([2, 4], 4)
    weights = np.tile([1., 3.], 4)
    scored = predicted_part(actual, actual, runner, weights=weights)

    result = looked_at(scored, scored, [("Predictor", "all", np.arange(8))])

    assert result.lead["lead"].iloc[0] == pytest.approx(-3.5)


@pytest.mark.slow
@pytest.mark.scaling
def test_winner_checks_keep_within_the_row_doubling_bound() -> None:
    def checks_at(rows: int) -> Callable[[], object]:
        actual = np.arange(rows, dtype=float)
        scored = replace(predicted_part(actual, actual + 1, actual + 2),
                         ranking_draws={"winner": np.ones((20, 2)),
                                        "runner": np.full((20, 2), 2)})
        groups = [("Segment", "north", np.arange(rows // 2)),
                  ("Segment", "south", np.arange(rows // 2, rows))]
        return lambda: winner_checks.checks_of(
            scored, scored, target_type="numeric", winner="winner", runner_up="runner",
            groups=iter(groups), level=0.95, seed=11, confirmation_winner="winner")

    check_time_scales(checks_at, ROWS)


def overlapping_bins_at(count: int) -> Callable[[], object]:
    """Run checks on a fixed part for a chosen number of overlapping bins."""
    actual = np.arange(4_000, dtype=float)
    positions = np.arange(len(actual))
    scored = replace(predicted_part(actual, actual + 1, actual + 2),
                     ranking_draws={"winner": np.ones((20, 2)),
                                    "runner": np.full((20, 2), 2)})
    groups = [("Segments", str(index), positions) for index in range(count)]
    return lambda: looked_at(scored, scored, groups)


@pytest.mark.slow
@pytest.mark.scaling
def test_winner_checks_scale_when_overlapping_bin_count_doubles(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(winner_checks, "WEIGHT_CELLS", 4_000)
    check_time_scales(overlapping_bins_at, (4, 8))


@pytest.mark.slow
@pytest.mark.scaling
def test_lead_bin_count_does_not_expand_working_peak(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(winner_checks, "WEIGHT_CELLS", 4_000)
    check_peak_flat(overlapping_bins_at, (4, 8))


def mapped_models_at(count: int) -> Callable[[], object]:
    """Run checks on scored models with measured draws and a fixed part size."""
    actual = np.arange(20_000, dtype=float)
    names = ["winner", *[f"model {index}" for index in range(count - 1)]]
    predictions = {name: actual + index + 1 for index, name in enumerate(names)}
    draws = {name: np.full((20, 2), index + 1) for index, name in enumerate(names)}
    scored = winner_checks.PartPredictions(actual=actual, predictions=predictions,
                                           units=np.arange(len(actual)), ranking_draws=draws)
    return lambda: winner_checks.checks_of(
        scored, scored, target_type="numeric", winner="winner", runner_up="model 0",
        groups=iter(()), level=0.95, seed=11, confirmation_winner="winner")


@pytest.mark.slow
@pytest.mark.scaling
def test_winner_checks_scale_when_mapped_model_count_doubles() -> None:
    check_time_scales(mapped_models_at, (4, 8))


@pytest.mark.slow
@pytest.mark.scaling
def test_mapped_model_count_does_not_expand_working_peak() -> None:
    check_peak_flat(mapped_models_at, (4, 8))


@pytest.mark.parametrize(("confirmed", "opening"), [
    ("ols (full)", "Several models are about equally good here"),
    ("logit (full)", "Other models did as well or better here")])
def test_a_low_first_share_says_what_it_doesn_t_show(confirmed: str, opening: str) -> None:
    # 0.6's beginner reader, stop 7.
    facts = winner_checks.WarningFacts(
        winner="ols (full)", runner_up="logit (full)", confirmation_winner=confirmed,
        validation_share=None, confirmation_share=0.164, rows=100, target_type="numeric",
        distinct_predictions={"ols (full)": 50, "logit (full)": 50})
    said = winner_checks.warnings_of(
        facts, pd.DataFrame(columns=winner_checks.LEAD_COLUMNS), {})[0]
    assert said.startswith(f"{opening}: ols (full), the one picked, came first")
    assert "in only 16.4% of the Unit resamples on the Confirmation part" in said
    assert "so this doesn't show that it is the best" in said
