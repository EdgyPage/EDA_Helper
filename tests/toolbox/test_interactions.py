"""The Training screen's scores, candidates, and growth in rows and pairs."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from itertools import product
from pathlib import Path
from timeit import repeat

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from eda_helper import (clean_dataset, interactions, intervals, search_comparisons,
                        steps_explore_model_replay,
                        steps_explore_model_rows, suite_models, suite_transforms)
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.records import Proposal
from eda_helper.search_comparisons import interval_end_text
from eda_helper.text import number_text
from scaling import (
    ROWS, allowed_growth, check_peak_flat, check_peak_grows_at_most, check_time_scales,
    peak_bytes_of,
)
from test_clean_dataset import unit_key_study
from test_suite_transforms import fails_to_bracket

PREDICTORS = ["staff", "site", "noise_a", "noise_b"]


def _planted_columns() -> dict[str, pd.Series]:
    """Equal cell counts make the two interactions and the marginal effects independent."""
    staff, site, noise_a, noise_b = np.tile(list(product([-1, 1], repeat=4)), (64, 1)).T
    target = 5.0 * staff + 4.0 * staff * site + 2.0 * noise_a * noise_b
    return {"staff": pd.Series(staff, dtype=float), "site": pd.Series(site, dtype=float),
            "noise_a": pd.Series(noise_a, dtype=float),
            "noise_b": pd.Series(noise_b, dtype=float),
            "target": pd.Series(target)}


def test_fast_ranks_every_pair_and_offers_one_with_no_main_effect() -> None:
    result = interactions.screen_of(_planted_columns(), "target", PREDICTORS, seed=7, keep=2)

    assert len(result.table) == 6
    assert sorted(result.table["rank"]) == list(range(1, 7)), "no pair is left unranked"
    first, second = result.kept
    assert set(first.predictors) == {"staff", "site"}, "the ranking is by FAST's score"
    assert set(second.predictors) == {"noise_a", "noise_b"}, "neither has a main effect"
    assert first.fast_score > second.fast_score > 0
    assert first.sources == second.sources == ("FAST",)


def test_the_yes_no_screen_uses_missing_values_as_a_bin_and_caps_the_training_sample() -> None:
    rows = np.arange(200_011)
    staff = np.where(rows % 2 == 0, 1.0, np.nan)
    site = pd.Categorical(np.where(rows % 4 < 2, "north", "south"))
    # Yes rates on the four cells are 90%, 10%, 50%, 50%.
    yes = rows // 4 % 10 < np.array([9, 1, 5, 5])[rows % 4]
    columns = {"staff": pd.Series(staff), "site": pd.Series(site),
               "target": pd.Series(pd.Categorical(yes, categories=[False, True]))}

    result = interactions.screen_of(columns, "target", ["staff", "site"], seed=7, keep=1)

    assert result.sample.population == 200_011
    assert result.sample.size == 200_000
    assert len(np.unique(result.sample.rows)) == 200_000
    assert result.table["fast_score"].item() > 0


def test_one_pair_names_both_existing_tree_fits_and_the_screen_also_keeps_rules() -> None:
    columns = _planted_columns()
    columns["part"] = pd.Series(pd.Categorical(["training"] * len(columns["target"]),
                                               categories=["training", "validation",
                                                           "confirmation"]))
    predictors = ["staff", "site"]
    rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": predictors},
                                     seed=7, level=0.95)
    shallow = suite_models.fit_shallow_tree(rows, "full")
    boosted = suite_models.fit_gradient_boosting(rows, "full")

    result = interactions.screen_of(columns, "target", predictors,
                                    fits=[shallow, boosted], seed=7, keep=25)

    (pair,) = [candidate for candidate in result.kept if not candidate.conditions]
    assert set(pair.predictors) == {"staff", "site"}
    assert set(pair.sources) == {"FAST", "shallow tree", "gradient boosting"}
    rules = [candidate for candidate in result.kept if candidate.conditions]
    assert 1 <= len(rules) <= 10
    assert all("RuleFit" in rule.sources and 1 <= len(rule.conditions) <= 2 for rule in rules)


def _screen_job(rows: int, width: int) -> Callable[[], interactions.InteractionScreen]:
    """Make deterministic input before timing or tracing the entire screen."""
    rng = np.random.default_rng(7)
    predictors = [f"p{column}" for column in range(width)]
    target = pd.Series(rng.normal(size=rows))
    columns = {predictor: pd.Series(rng.normal(size=rows)) for predictor in predictors}
    columns["target"] = target

    def screen() -> interactions.InteractionScreen:
        return interactions.screen_of(columns, "target", predictors, seed=7, keep=10)

    return screen


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_work_grows_linearly_with_rows_below_the_sample_cap() -> None:
    def job_at(rows: int) -> Callable[[], interactions.InteractionScreen]:
        return _screen_job(rows, 20)

    print("FAST row baseline: 50,000 Training rows, 20 Predictors, 190 pairs")
    check_time_scales(job_at, (50_000, 100_000))


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_work_tracks_the_number_of_pairs_when_predictors_double() -> None:
    smaller = _screen_job(50_000, 20)
    larger = _screen_job(50_000, 40)
    smaller_pairs, larger_pairs = len(smaller().table), len(larger().table)
    assert (smaller_pairs, larger_pairs) == (math.comb(20, 2), math.comb(40, 2))
    expected_growth = larger_pairs / smaller_pairs
    measured_growth = min(repeat(larger, number=1)) / min(repeat(smaller, number=1))
    bound = expected_growth * allowed_growth() / 2
    print(f"FAST width baseline: 50,000 Training rows, 20 Predictors, {smaller_pairs} pairs. "
          f"At 40 Predictors: {larger_pairs} pairs, {expected_growth:.2f}x expected, "
          f"{measured_growth:.2f}x measured, {bound:.2f}x test bound")
    assert measured_growth <= bound


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_peak_does_not_hold_a_grid_for_each_pair_when_predictors_double() -> None:
    rows = 1_000
    smaller = peak_bytes_of(_screen_job(rows, 20))
    larger = peak_bytes_of(_screen_job(rows, 40))
    extra_pairs = math.comb(40, 2) - math.comb(20, 2)
    # Allow three 64-bit row vectors per added Predictor and 512 bytes per extra table row.
    # The resulting allowance is smaller than keeping even one float grid per added pair.
    shared_storage_growth = 3 * 8 * rows * 20 + 512 * extra_pairs
    print(f"FAST memory baseline: {rows:,} Training rows, 20 Predictors, 190 pairs, "
          f"{smaller / 1024:.1f} KiB peak. At 40 Predictors and 780 pairs: "
          f"{larger / 1024:.1f} KiB peak")
    assert larger <= smaller + shared_storage_growth


def test_left_out_training_rows_are_excluded_from_both_fast_and_rulefit() -> None:
    columns = _planted_columns()
    predictors = ["staff", "site"]
    training = pd.Categorical(["training"] * len(columns["target"]),
                              categories=["training", "validation", "confirmation"])
    columns["part"] = pd.Series(training)
    model_rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": predictors},
                                           seed=7, level=0.95)
    fit = suite_models.fit_gradient_boosting(model_rows, "full")
    is_present = (columns["staff"] > 0) | (columns["noise_a"] > 0)
    columns["staff"] = columns["staff"].where(is_present)
    baseline = interactions.screen_of(columns, "target", predictors, fits=[fit],
                                      seed=7, keep=25)
    excluded = {"staff": pd.Series([0.0, 1.0]), "site": pd.Series([1.0, 1.0]),
                "target": pd.Series([10_000.0, -10_000.0]),
                "part": pd.Series(pd.Categorical(["training", "validation"],
                                                 categories=training.categories))}
    all_rows = {name: pd.concat([columns[name], extra], ignore_index=True)
                for name, extra in excluded.items()}
    eligible = np.ones(len(all_rows["target"]), dtype=bool)
    eligible[-2] = False
    result = interactions.screen_of(all_rows, "target", predictors, fits=[fit],
                                    seed=7, keep=25, training_eligible=eligible)

    assert result.sample.population == len(columns["target"])
    assert result.table.iloc[0].fast_score > 0
    assert any(candidate.conditions for candidate in result.kept)
    pd.testing.assert_frame_equal(result.table, baseline.table)


def test_rulefit_routes_adjacent_float32_values_like_the_fitted_boosting_tree() -> None:
    lower = np.nextafter(np.float32(1), np.float32(2))
    upper = np.nextafter(lower, np.float32(2))
    values = np.tile([lower, upper], 256)
    training = pd.Categorical(["training"] * len(values),
                              categories=["training", "validation", "confirmation"])
    columns = {"staff": pd.Series(values), "target": pd.Series(np.tile([0.0, 10.0], 256)),
               "part": pd.Series(training)}
    rows = suite_models.model_rows_of(columns, "target", "numeric", {"full": ["staff"]},
                                     seed=7, level=0.95)
    fit = suite_models.fit_gradient_boosting(rows, "full")
    result = interactions.screen_of(columns, "target", ["staff"], fits=[fit],
                                    model_rows=rows, seed=7, keep=25)

    predicted = suite_models.predictions_of(fit, rows, np.arange(len(values)))
    below = predicted < predicted.mean()
    assert below.sum() == len(values) // 2
    assert result.kept
    for rule in result.kept:
        (condition,) = rule.conditions
        assert float(lower) < condition.threshold < float(upper)
        expected = below if condition.left else ~below
        indicator = interactions.rule_indicator_of(rule.conditions, rows.predictors)
        np.testing.assert_array_equal(indicator, expected)


@pytest.mark.slow
@pytest.mark.scaling
def test_fast_above_the_sample_cap_keeps_the_same_number_of_rows_and_pairs() -> None:
    def job_at(rows: int) -> Callable[[], interactions.InteractionScreen]:
        return _screen_job(rows, 20)

    for rows in ROWS:
        result = job_at(rows)()
        assert result.sample.population == rows
        assert result.sample.size == interactions.SCREEN_ROWS
        assert len(result.table) == 190
    print("FAST above cap: 20 Predictors, 190 pairs, 200,000 sampled rows at both sizes")
    check_time_scales(job_at, ROWS)


def _rule_paths(count: int) -> list[tuple[interactions.RuleCondition, ...]]:
    paths = []
    for code in range(count):
        left = interactions.RuleCondition(column="site", left=False, missing_left=False,
                                          threshold=code - 0.5)
        right = interactions.RuleCondition(column="site", left=True, missing_left=False,
                                           threshold=code + 0.5)
        paths.append((left, right))
    return paths


def test_rulefit_with_a_full_indicator_cache_and_without_a_cache_agrees() -> None:
    paths = _rule_paths(40)
    predictors = {"site": np.arange(4_000) % 41}
    target = np.sin(predictors["site"])
    centered = target - target.mean()
    cached = interactions._rule_fit_inputs_of(paths, predictors, centered, 24_000)
    uncached = interactions._rule_fit_inputs_of(paths, predictors, centered, 0)
    assert all(rule.bits is not None for rule in cached)
    assert all(rule.bits is None for rule in uncached)

    first, first_finished = interactions._rule_coefficients_of(cached, predictors, centered)
    second, second_finished = interactions._rule_coefficients_of(uncached, predictors, centered)

    assert first_finished and second_finished
    assert np.count_nonzero(first) > interactions.STRONGEST_RULES
    np.testing.assert_array_equal(first, second)


@pytest.mark.slow
@pytest.mark.scaling
def test_rulefit_time_and_indicator_memory_when_rules_double() -> None:
    predictors = {"site": np.arange(4_000, dtype=float) % 161}
    centered = (predictors["site"] == 0).astype(float)
    centered -= centered.mean()
    cache_bytes = 4_000

    def job_at(count: int) -> Callable[[], object]:
        paths = _rule_paths(count)

        def fit() -> object:
            rules = interactions._rule_fit_inputs_of(paths, predictors, centered, cache_bytes)
            cached = sum(rule.bits.nbytes for rule in rules if rule.bits is not None)
            assert cached == cache_bytes
            coefficients, finished = interactions._rule_coefficients_of(
                rules, predictors, centered)
            assert finished and coefficients[0] > 0
            return coefficients

        return fit

    print("RuleFit baseline: 4,000 Training rows, 80 rules, 4,000-byte indicator cache")
    check_time_scales(job_at, (80, 160))
    check_peak_grows_at_most(job_at, (80, 160), 256)


_CANDIDATE_ARTIFACT = "table:interaction-candidates"
_LEVEL = 0.95


def _candidate(*predictors: str) -> interactions.InteractionCandidate:
    return interactions.InteractionCandidate(predictors=predictors, sources=("FAST",),
                                             fast_score=1.0)


@pytest.mark.parametrize("middle", [3.0, 0.0, -1.0])
def test_number_interactions_use_training_medians_and_require_positive_training_for_ratios(
        middle: float,
) -> None:
    columns = {"items": pd.Series([2.0, 4.0, 6.0, -100.0, 30.0]),
               "orders": pd.Series([2.0, middle, 8.0, 2.0, 0.0])}
    training = np.array([True, True, True, False, False])
    features = interactions.interaction_features_of(
        columns, _candidate("items", "orders"), training_rows=training)
    made = {feature.operation: feature for feature in features}
    assert "product" in made
    product_values, = made["product"].columns.values()
    if middle == 3.0:
        np.testing.assert_array_equal(product_values, [2.0, 0.0, 10.0, 104.0, -78.0])
        assert set(made) == {"product", "ratio"}
        ratio, = made["ratio"].columns.values()
        np.testing.assert_allclose(ratio, [1.0, 4.0 / 3.0, 0.75, -50.0, np.nan])
    else:
        assert set(made) == {"product"}
        np.testing.assert_array_equal(product_values, [0.0, 0.0, 12.0, 0.0, -52.0])
        reversed_pair = interactions.interaction_features_of(
            columns, _candidate("orders", "items"), training_rows=training)
        assert {feature.operation for feature in reversed_pair} == {"product"}


def test_yes_no_predictors_make_slopes_and_training_group_deviations() -> None:
    columns = {"items": pd.Series([2.0, 6.0, 10.0, 14.0, 30.0, 25.0]),
               "weekend": pd.Series([False, False, True, True, False, True])}
    training = np.array([True, True, True, True, False, False])
    # Candidates sort their names without assigning a meaning to the order.
    features = interactions.interaction_features_of(
        columns, _candidate("weekend", "items"), training_rows=training)
    made = {feature.operation: feature for feature in features}
    assert set(made) == {"slope by level", "deviation from group"}
    deviation, = made["deviation from group"].columns.values()
    np.testing.assert_array_equal(deviation, [-2.0, 2.0, -2.0, 2.0, 26.0, 13.0])
    slopes = [tuple(series) for series in made["slope by level"].columns.values()]
    assert (2.0, 6.0, 0.0, 0.0, 30.0, 0.0) in slopes
    assert (0.0, 0.0, 10.0, 14.0, 0.0, 25.0) in slopes


def test_two_categories_make_one_combined_feature() -> None:
    columns = {"site": pd.Series(pd.Categorical(["north", "south", "north", "south"])),
               "day": pd.Series(pd.Categorical(["weekend", "weekday", "weekend", "weekday"]))}
    training = np.array([True, True, False, False])
    feature, = interactions.interaction_features_of(
        columns, _candidate("site", "day"), training_rows=training)

    assert feature.operation == "combined"
    joined, = feature.columns.values()
    assert list(joined) == ["north | weekend", "south | weekday",
                            "north | weekend", "south | weekday"]


def test_a_rule_uses_its_fitted_indicator_and_raw_dates_make_no_interaction() -> None:
    columns = {"items": pd.Series([0.0, 2.0, 3.0, 8.0, np.nan]),
               "orders": pd.Series([2.0, 0.0, 4.0, 5.0, 1.0]),
               "day": pd.Series(pd.date_range("2025-01-01", periods=5))}
    training = np.array([True, True, True, False, False])
    conditions = (
        interactions.RuleCondition(column="items", left=False, missing_left=False,
                                   threshold=1.0),
        interactions.RuleCondition(column="orders", left=True, missing_left=False,
                                   threshold=4.0),
    )
    candidate = interactions.InteractionCandidate(
        predictors=("items", "orders"), sources=("RuleFit",), fast_score=None,
        conditions=conditions)

    feature, = interactions.interaction_features_of(columns, candidate, training_rows=training)
    indicator, = feature.columns.values()
    np.testing.assert_array_equal(indicator, [0, 1, 1, 0, 1])
    assert not list(interactions.interaction_features_of(
        columns, _candidate("day", "orders"), training_rows=training))


def test_saved_interaction_formulas_replay_the_centers_and_category_labels() -> None:
    columns = {"x": pd.Series([1.0, 3.0, 5.0]), "y": pd.Series([4.0, 6.0, 8.0]),
               "site": pd.Series(pd.Categorical(["north", "south", "north"],
                                                  categories=["south", "north"]))}
    training = np.array([True, True, False])
    recipe = {"name": "centered", "operation": "centered product", "centers": [2.0, 2.0]}
    proposal = Proposal(id="interaction:centered", step="models", columns=["x", "y"],
                        change=recipe, evidence="")
    made = interactions.replay_interaction_of(columns, proposal, recipe, training_rows=training)
    np.testing.assert_array_equal(made["centered"], [-2.0, 4.0, 18.0])
    recipe["operation"] = "product"
    made = interactions.replay_interaction_of(columns, proposal, recipe, training_rows=training)
    np.testing.assert_array_equal(made["centered"], [4.0, 18.0, 40.0])

    rule = {"name": "north", "operation": "fitted tree rule", "use_prepared_inputs": False,
            "conditions": [{"column": "site", "left": True, "missing_left": False,
                            "threshold": None, "left_codes": [0], "known_codes": [0, 1],
                            "category_levels": ["north", "south"]}]}
    proposal = Proposal(id="interaction:north", step="models", columns=["site"], change=rule,
                        evidence="")
    made = interactions.replay_interaction_of(columns, proposal, rule, training_rows=training)
    assert np.issubdtype(made["north"].dtype, np.floating), "numeric model indicator"
    np.testing.assert_array_equal(made["north"], [1.0, 0.0, 1.0])


def _interaction_columns() -> dict[str, pd.Series]:
    """Make opposite staff slopes and two independent noise main effects in each Unit."""
    cells = list(product([-3, -1, 1, 3], [-1, 1], [-1, 1], [-1, 1]))
    staff, site, noise_a, noise_b = np.tile(cells, (18, 1)).T
    units = np.repeat(np.arange(18), len(cells))
    parts = np.repeat(["training", "validation", "confirmation"], [8, 6, 4])[units]
    target = 20 + staff * (1 + 4 * site) + np.random.default_rng(22).normal(size=len(units))
    return {"staff": pd.Series(staff, dtype=float),
            "site": pd.Series(pd.Categorical(np.where(site == 1, "north", "south"))),
            "noise_a": pd.Series(noise_a, dtype=float),
            "noise_b": pd.Series(noise_b, dtype=float), "target": pd.Series(target),
            "part": pd.Series(pd.Categorical(parts)),
            "unit": pd.Series(units)}


def test_a_thin_validation_slope_contrast_is_skipped_and_its_table_says_why() -> None:
    # On Validation (Units 8 to 13) the south level's staff varies within one Unit alone:
    # in each other Unit its rows hold one staff value, so fewer than 2 clusters of that level
    # have more than one Predictor value, and no clustered spread is left for its slope.
    columns = _interaction_columns()
    units = columns["unit"].to_numpy()
    south = columns["site"].eq("south").to_numpy()
    thin = south & (units >= 9) & (units <= 13)
    staff = columns["staff"].to_numpy().copy()
    flat = np.array([-3.0, -1.0, 1.0, 3.0])[units % 4]
    columns["target"] = columns["target"] + np.where(thin, (flat - staff) * -3, 0)
    staff[thin] = flat[thin]
    columns["staff"] = pd.Series(staff)
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [_candidate("staff", "site")], seed=7, level=_LEVEL,
        unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)
    slope = result.table.set_index("operation").loc["slope by level"]
    assert pd.isna(slope["slope_contrast"]), slope
    assert result.slope_comparisons == {}
    note = str(slope["note"]).lower()
    assert "slope contrast" in note, slope["note"]
    assert "2" in note or "two" in note, slope["note"]


def test_feature_learning_and_replay_share_finite_targets_and_row_units(
        monkeypatch: pytest.MonkeyPatch) -> None:
    columns = _interaction_columns()
    size = len(columns["target"])
    columns["stratum"] = pd.Series(pd.Categorical(np.arange(size) % 64))
    columns["target"].iloc[0] = np.nan
    columns["staff"].iloc[0] = 1_000
    rows = suite_models.model_rows_of(
        columns, "target", "numeric", {"full": ["staff", "site", "stratum"]},
        seed=7, level=_LEVEL)
    learned = {}
    original = interactions.training_combination_values_of

    def capture(columns, names, change, training_rows, *, target, units):
        values = original(columns, names, change, training_rows, target=target, units=units)
        if change["operation"] in ("deviation from group", "combined"):
            learned[change["name"]] = (names, change, values)
        return values

    monkeypatch.setattr(interactions, "training_combination_values_of", capture)
    candidates = [_candidate("staff", "site"), _candidate("site", "stratum")]
    interactions.test_interactions_of(
        columns, "target", "numeric", candidates,
        seed=7, level=_LEVEL, model_rows=rows, artifact_id=_CANDIDATE_ARTIFACT)
    assert len(learned) == 2
    monkeypatch.setattr(interactions, "training_combination_values_of", original)
    named = [{"name": name, "operation": change["operation"], "columns": names, "notes": ""}
             for name, (names, change, _) in learned.items()]

    from eda_helper.steps_explore_interactions import _replayed_interactions

    replay = _replayed_interactions(columns, rows, named)
    assert replay.warnings == []
    for name, (_, _, made) in learned.items():
        assert len(made[name]) == size
        assert isinstance(made[name], np.ndarray)
        np.testing.assert_array_equal(replay.columns[name].to_numpy(), made[name])


def test_validation_keeps_a_planted_slope_and_audits_the_whole_family() -> None:
    columns = _interaction_columns()
    held = columns["part"].eq("validation") & columns["site"].eq("north")
    columns["target"] += columns["staff"].where(held, 0) * 2
    planted = _candidate("staff", "site")
    null = _candidate("noise_a", "noise_b")
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [planted, null], seed=7, level=_LEVEL,
        unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)

    table = result.table.set_index("operation")
    assert set(table.index) == {"slope by level", "deviation from group", "product"}
    assert table.at["slope by level", "rank"] == table.at["deviation from group", "rank"] == 1
    assert table.at["product", "rank"] == 2
    assert table.at["slope by level", "kept"]
    assert not table.at["product", "kept"]
    slope = max((entry for entry in result.ledger_entries
                 if entry.estimate is not None and set(entry.columns) == {"staff", "site"}),
                key=lambda entry: entry.estimate)
    assert slope.estimate > 0
    assert slope.interval[0] > 0
    contrast = result.slope_comparisons[slope.note]
    assert (contrast.first, contrast.second) == ("north", "south")
    assert contrast.n == 192
    assert contrast.difference == pytest.approx(10, abs=0.15)
    assert contrast.interval[0] < contrast.difference < contrast.interval[1]
    assert len(result.ledger_entries) == len(table)
    assert all(entry.target == "target" and entry.family == "exploratory"
               and entry.n == 192 and entry.artifact_id == _CANDIDATE_ARTIFACT
               for entry in result.ledger_entries)
    measured = [entry for entry in result.ledger_entries if entry.p_value is not None]
    probabilities = [entry.p_value for entry in measured]
    adjusted = intervals.benjamini_hochberg_adjusted(probabilities)
    np.testing.assert_allclose([entry.adjusted_p_value for entry in measured], adjusted)
    assert all(entry.estimate is None and entry.interval is None
               for entry in result.ledger_entries if entry.p_value is None)
    proposal, = [proposal for proposal in result.proposals
                 if proposal.change["operation"] == "slope by level"]
    assert proposal.columns == ["staff", "site"]
    assert _CANDIDATE_ARTIFACT in proposal.artifact_ids
    assert proposal.evidence
    training = columns["part"].eq("training").to_numpy()
    replayed = suite_transforms.training_combination_of(
        columns, proposal, proposal.change, _CANDIDATE_ARTIFACT, training_rows=training)
    feature, = [feature for feature in interactions.interaction_features_of(
        columns, planted, training_rows=training) if feature.operation == "slope by level"]
    assert len(replayed) == len(feature.columns)
    for made, tested in zip(replayed, feature.columns.values(), strict=True):
        np.testing.assert_array_equal(made.values, tested)
        assert made.change_record.proposal_id == proposal.id
        assert made.change_record.artifact_id == _CANDIDATE_ARTIFACT


# The Studies with no interaction whose false keeps are counted, and the most of them that may
# keep a pair: ticket 06 found 1 in 40.
NULL_STUDIES = 40
MOST_FALSE_KEEPS = 2


def _study_without_interaction(seed: int, *, main_effects: bool) -> dict[str, pd.Series]:
    """Five numbers, two categories and a Target that is noise, plus main effects if asked."""
    rng = np.random.default_rng(seed)
    size = 1600
    columns = {f"reading_{place}": pd.Series(rng.normal(size=size)) for place in range(5)}
    site = rng.integers(0, 3, size)
    shift = rng.integers(0, 2, size)
    columns["site"] = pd.Series(pd.Categorical(np.array(["east", "north", "south"])[site]))
    columns["shift"] = pd.Series(pd.Categorical(np.array(["day", "night"])[shift]))
    target = rng.normal(size=size)
    if main_effects:
        target += columns["reading_0"] + 0.5 * columns["reading_1"] ** 2 + site + 0.5 * shift
    columns["target"] = pd.Series(target)
    columns["part"] = pd.Series(pd.Categorical(
        np.repeat(["training", "validation"], [1200, 400])))
    return columns


def test_studies_with_no_interaction_keep_a_pair_no_more_often_than_chance() -> None:
    false_keeps = []
    for seed in range(NULL_STUDIES):
        columns = _study_without_interaction(seed, main_effects=seed % 2 == 1)
        predictors = [name for name in columns if name not in ("target", "part")]
        screen = interactions.screen_of(columns, "target", predictors, seed=seed, keep=10)
        assert len(screen.kept) == 10, "the ten places are filled, so ten chances to be wrong"
        tested = interactions.test_interactions_of(
            columns, "target", "numeric", screen.kept, seed=seed, level=_LEVEL,
            artifact_id=_CANDIDATE_ARTIFACT)
        if tested.proposals:
            false_keeps.append((seed, [item.columns for item in tested.proposals]))
    interval = stats.binomtest(len(false_keeps), NULL_STUDIES).proportion_ci(
        _LEVEL, method="wilson")
    said = (f"{len(false_keeps)} of {NULL_STUDIES} kept a pair, 95% Wilson interval "
            f"{interval.low:.3f} to {interval.high:.3f}: {false_keeps}")
    print(said)
    assert len(false_keeps) <= MOST_FALSE_KEEPS, said


def test_confirmation_and_excluded_training_do_not_change_the_audit() -> None:
    columns = _interaction_columns()
    candidate = _candidate("staff", "site")
    options = {"seed": 7, "level": _LEVEL, "unit_key": "unit",
               "artifact_id": _CANDIDATE_ARTIFACT}
    baseline = interactions.test_interactions_of(columns, "target", "numeric", [candidate],
                                                **options)
    is_confirmation = columns["part"].eq("confirmation").to_numpy()
    columns["target"] = columns["target"].mask(is_confirmation, 1_000_000.0)
    for name, series in columns.items():
        columns[name] = pd.concat([series, series.iloc[:1]], ignore_index=True)
    columns["staff"].iat[-1] = 1_000_000.0
    columns["target"].iat[-1] = -1_000_000.0
    eligible = np.ones(len(columns["staff"]), dtype=bool)
    eligible[-1] = False

    result = interactions.test_interactions_of(
        columns, "target", "numeric", [candidate], training_eligible=eligible,
        validation_eligible=eligible, **options)

    pd.testing.assert_frame_equal(result.table, baseline.table)
    assert result.ledger_entries == baseline.ledger_entries
    assert result.proposals == baseline.proposals
    is_validation = columns["part"].eq("validation").to_numpy()
    columns["target"] = columns["target"].mask(is_validation, -columns["target"])
    changed = interactions.test_interactions_of(
        columns, "target", "numeric", [candidate], training_eligible=eligible,
        validation_eligible=eligible, **options)
    assert changed.ledger_entries != baseline.ledger_entries


def test_a_plain_fit_and_its_interaction_use_only_one_set_of_unit_draws(
        monkeypatch: pytest.MonkeyPatch,
) -> None:
    columns = _interaction_columns()
    drawn = []
    draw_units = intervals._units_drawn

    def count_draw(rng: np.random.Generator, unit_count: int,
                   resamples: int) -> np.ndarray:
        drawn.extend([unit_count] * resamples)
        return draw_units(rng, unit_count, resamples)

    monkeypatch.setattr(intervals, "_units_drawn", count_draw)
    # This numeric pair makes a single feature because Training values include negatives.
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [_candidate("noise_a", "noise_b")],
        seed=7, level=_LEVEL, unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)

    assert len(result.ledger_entries) == 1
    assert drawn == [6] * intervals.resamples_of(_LEVEL)


def test_explore_s_model_columns_number_the_tested_units_by_the_key_s_text(
        tmp_path: Path) -> None:
    # explore opens the Unit key without its text; the interaction tests still number its
    # Units in the sorted order of their text, so each resample draws the same Units as it did
    # from the key opened as a Categorical of text.
    folder, profile = _keyed_interaction_study(tmp_path)
    model_columns = steps_explore_model_rows._model_columns_of(
        tmp_path, profile, {"full": PREDICTORS})
    assert not isinstance(model_columns["unit"].dtype, pd.CategoricalDtype)
    opened = open_clean_dataset(folder)

    def tested(held: dict[str, pd.Series]) -> interactions.InteractionTests:
        return interactions.test_interactions_of(
            held, "target", "numeric", [_candidate("staff", "site")], seed=7, level=_LEVEL,
            unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)

    expected = tested(opened)
    pd.testing.assert_frame_equal(tested(model_columns).table, expected.table)
    # The fixture tells the two numberings apart: by the key's codes, the Units fall
    # differently in each resample.
    by_codes = dict(opened, unit=pd.Series(opened["unit"].cat.codes.to_numpy()))
    assert not tested(by_codes).table.equals(expected.table)


def test_the_unit_key_reaches_the_interaction_tests_with_the_numbers_of_its_text(
        tmp_path: Path) -> None:
    # The interaction tests read the key's text ranks from the column itself, so the column
    # the replayed models hand on must be the one `unit_key_codes_column_of` made.
    folder, profile = _keyed_interaction_study(tmp_path)
    setup = {"predictor_sets": {"full": PREDICTORS}}
    columns = steps_explore_model_replay._replay_model_columns(
        tmp_path, profile, setup, level=_LEVEL)
    assert isinstance(columns["unit"].attrs.get(clean_dataset.UNIT_KEY_ATTRS_ENTRY),
                      clean_dataset.UnitKey)
    np.testing.assert_array_equal(
        interactions._units_from_key(columns["unit"]),
        interactions._units_from_key(open_clean_dataset(folder, ["unit"])["unit"]))


def _keyed_interaction_study(tmp_path: Path) -> tuple[Path, dict[str, object]]:
    """`_interaction_columns()` written as a Study's Clean dataset whose Unit key is text,
    its Units first named in number order, so their codes aren't their text's order."""
    columns = _interaction_columns()
    table = pd.DataFrame({
        "staff": columns["staff"].map("{:g}".format), "site": columns["site"].astype(str),
        "noise_a": columns["noise_a"].map("{:g}".format),
        "noise_b": columns["noise_b"].map("{:g}".format),
        "target": columns["target"].map("{:.6f}".format),
        "unit": [f"u{number}" for number in columns["unit"].to_numpy()]})
    types = {"staff": {"type": "numeric"}, "site": {"type": "categorical"},
             "noise_a": {"type": "numeric"}, "noise_b": {"type": "numeric"},
             "target": {"type": "numeric"}, "unit": {"type": "identifier"}}
    return unit_key_study(tmp_path, table, types, part=columns["part"].astype(str),
                          target="target")


def _validation_job(rows: int, count: int) -> Callable[[], object]:
    """Fit and test distinct two-Predictor rules on prepared input before measuring growth."""
    index = np.arange(rows)
    staff = np.sin(index)
    orders = np.cos(index / 13)
    parts = np.array(["training", "validation", "confirmation"])[index % 3]
    columns = {"staff": pd.Series(staff), "orders": pd.Series(orders),
               "target": pd.Series(staff + orders + np.sin(index / 7)),
               "unit": pd.Series(index % 48), "part": pd.Series(pd.Categorical(parts))}
    candidates = []
    for threshold in np.linspace(-0.95, 0.95, count):
        conditions = (
            interactions.RuleCondition(column="staff", left=True, missing_left=False,
                                       threshold=threshold),
            interactions.RuleCondition(column="orders", left=True, missing_left=False,
                                       threshold=0.5),
        )
        candidates.append(interactions.InteractionCandidate(
            predictors=("staff", "orders"), sources=("RuleFit",), fast_score=None,
            conditions=conditions))

    def job() -> object:
        result = interactions.test_interactions_of(
            columns, "target", "numeric", candidates, seed=7, level=_LEVEL,
            unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)
        assert len(result.ledger_entries) == count
        return result

    return job


@pytest.mark.slow
@pytest.mark.scaling
def test_validation_interaction_work_scales_with_rows() -> None:
    def job_at(rows: int) -> Callable[[], object]:
        return _validation_job(rows, 2)

    print("Interaction row baseline: 250,000 total rows, 16 Validation Units, 2 rules")
    check_time_scales(job_at, ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_validation_work_scales_with_candidates_and_keeps_scratch_memory_flat() -> None:
    def job_at(count: int) -> Callable[[], object]:
        return _validation_job(ROWS[0], count)

    print("Interaction width baseline: 250,000 total rows, 16 Validation Units, 10 rules")
    check_time_scales(job_at, (10, 20))
    check_peak_flat(job_at, (10, 20))


def test_count_interaction_scores_the_explanatory_poisson_predictions() -> None:
    from eda_helper import streamed_fits

    first, second = np.tile(list(product([-1.0, 1.0], repeat=2)), (72, 1)).T
    units = np.repeat(np.arange(24), 12)
    parts = np.repeat(["training", "validation", "confirmation"], [12, 8, 4])[units]
    actual = np.random.default_rng(20).poisson(np.exp(1 + 0.3 * first + first * second))
    columns = {"x": pd.Series(first), "z": pd.Series(second), "target": pd.Series(actual),
               "part": pd.Series(pd.Categorical(parts))}
    training = parts == "training"
    validation = parts == "validation"
    main = {"x": first, "z": second}
    losses = []
    for design in (main, main | {"product": first * second}):
        train = {name: values[training] for name, values in design.items()}
        fit = streamed_fits.glm_fit("Poisson", actual[training], train,
                                    level=_LEVEL, standard_errors="classical")
        columns_for_score = [values[validation] for values in design.values()]
        block = np.column_stack([np.ones(validation.sum()), *columns_for_score])
        losses.append(np.abs(actual[validation] - np.exp(block @ fit.coefficients)))
    result = interactions.test_interactions_of(
        columns, "target", "integer", [_candidate("x", "z")], units=units,
        seed=7, level=_LEVEL, artifact_id=_CANDIDATE_ARTIFACT)
    entry, = result.ledger_entries
    assert entry.estimate == pytest.approx(float((losses[0] - losses[1]).mean()))
    assert result.table.iloc[0].fitted_models == 2
    assert result.table.iloc[0].score == "mean absolute miss"
    assert result.table.iloc[0].kept


def test_score_and_unit_draws_keep_split_weights_from_prepared_rows() -> None:
    columns = _interaction_columns()
    training = columns["part"].eq("training").to_numpy()
    validation = columns["part"].eq("validation").to_numpy()
    units = columns["unit"].to_numpy()
    weights = np.where(validation, 1.0 + 4 * (units % 3), np.nan)
    weights[units == 13] = 0
    columns["weight"] = pd.Series(weights)
    prepared = suite_models.model_rows_of(
        columns, "target", "numeric", {"full": ["staff", "site"]},
        unit_key="unit", weights="weight", seed=7, level=_LEVEL)
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [_candidate("staff", "site")],
        model_rows=prepared, seed=7, level=_LEVEL, artifact_id=_CANDIDATE_ARTIFACT)
    scored = validation & (weights > 0)
    actual = columns["target"].to_numpy()
    staff = columns["staff"].to_numpy()
    north = columns["site"].eq("north").to_numpy()
    main = np.column_stack([np.ones(len(actual)), staff, north])
    full = np.column_stack([main, staff * north])
    losses = []
    for design in (main, full):
        coef = np.linalg.lstsq(design[training], actual[training], rcond=None)[0]
        losses.append(np.abs(actual[scored] - design[scored] @ coef))
    gains = losses[0] - losses[1]
    groups = [np.flatnonzero(units[scored] == unit) for unit in np.unique(units[scored])]
    rng = np.random.default_rng(7)
    replicates = []
    for _ in range(intervals.resamples_of(_LEVEL)):
        draw = rng.integers(0, len(groups), len(groups))
        chosen = np.concatenate([groups[index] for index in draw])
        replicates.append(np.average(gains[chosen], weights=weights[scored][chosen]))
    slope = result.table.set_index("operation").loc["slope by level"]
    assert slope.n == int(scored.sum())
    assert slope.units == len(groups)
    assert slope.score == "weighted mean absolute miss"
    assert slope.gain == pytest.approx(np.average(gains, weights=weights[scored]))
    np.testing.assert_allclose([slope.interval_low, slope.interval_high],
                               np.quantile(replicates, [0.025, 0.975]))

    weights[validation & (units != 8)] = 0
    one_unit = interactions.test_interactions_of(
        columns, "target", "numeric", [_candidate("staff", "site")], weights=weights,
        model_rows=prepared, seed=7, level=_LEVEL, artifact_id=_CANDIDATE_ARTIFACT)
    assert one_unit.table.iloc[0].units == 1
    assert one_unit.table.iloc[0].resamples == 0
    assert "positive weight" in one_unit.ledger_entries[0].note


def test_rule_can_read_and_replay_a_generated_predictor_and_reserves_names() -> None:
    from dataclasses import replace

    from eda_helper.refusals import Refused

    columns = _interaction_columns()
    training = columns["part"].eq("training").to_numpy()
    prepared = suite_models.model_rows_of(
        columns, "target", "numeric", {"full": ["staff"]}, seed=7, level=_LEVEL)
    generated = columns["noise_a"].gt(0).to_numpy(dtype=float)
    predictors = dict(prepared.predictors) | {"filled_missing": generated}
    prepared = replace(prepared, predictors=predictors)
    conditions = (
        interactions.RuleCondition(column="staff", left=True, missing_left=False, threshold=0),
        interactions.RuleCondition(column="filled_missing", left=True, missing_left=False,
                                   threshold=0.5),
    )
    candidate = interactions.InteractionCandidate(
        predictors=("staff", "filled_missing"), sources=("RuleFit",), fast_score=None,
        conditions=conditions)
    base, = interactions.interaction_features_of(
        columns, candidate, training_rows=training, model_rows=prepared, target_name="target")
    name = str(base.change["name"])
    columns[name] = pd.Series(1.0, index=columns["staff"].index)
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [candidate], model_rows=prepared,
        reserved_names=[f"{name}_interaction"], seed=7, level=_LEVEL,
        unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)
    row = result.table.iloc[0]
    assert row.fitted_models == 2
    assert row["name"] == f"{name}_interaction_interaction"
    made, = interactions.interaction_features_of(
        columns, candidate, training_rows=training, model_rows=prepared,
        reserved_names=[f"{name}_interaction"], target_name="target")
    proposal = Proposal(id="replay", step="models", columns=list(made.predictors),
                        change=made.change, evidence="The saved rule.")
    replayed = interactions.replay_interaction_of(
        columns, proposal, made.change, training_rows=training, model_rows=prepared)
    np.testing.assert_array_equal(replayed[row["name"]],
                                  columns["staff"].le(0).to_numpy() & (generated == 0))
    with pytest.raises(Refused, match="prepared Predictors"):
        interactions.replay_interaction_of(columns, proposal, made.change,
                                           training_rows=training)
    invalid = made.change | {"conditions": [{"column": "staff", "left": "false"}]}
    with pytest.raises(Refused, match="true or false"):
        interactions.replay_interaction_of(
            columns, proposal, invalid, training_rows=training, model_rows=prepared)


def test_large_family_can_keep_one_interaction(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    def gains_of(
        rows: interactions._ValidationRows, predictors: dict[str, np.ndarray],
        levels: dict[str, list[str]], main: dict[str, np.ndarray], training: np.ndarray,
        validation: np.ndarray,
    ) -> interactions._FittedComparison:
        nonlocal calls
        calls += 1
        return interactions._FittedComparison(
            gains=np.full(validation.sum(), float(calls == 1)), fitted_models=2)

    monkeypatch.setattr(interactions, "_row_gains_of", gains_of)
    columns = _interaction_columns()
    candidates = [_candidate("noise_a", "noise_b")] * 51
    result = interactions.test_interactions_of(
        columns, "target", "numeric", candidates, seed=7, level=_LEVEL, unit_key="unit",
        artifact_id=_CANDIDATE_ARTIFACT)
    assert calls == 51
    assert result.table.resamples.tolist() == [2_040] * 51
    assert result.table.kept.sum() == 1
    assert result.ledger_entries[0].adjusted_p_value == pytest.approx(102 / 2_041)

    calls = 0
    limited = interactions.test_interactions_of(
        columns, "target", "numeric", candidates, seed=7, level=_LEVEL, unit_key="unit",
        artifact_id=_CANDIDATE_ARTIFACT, draw_allowance=2_000)
    assert limited.table.resamples.tolist() == [2_000] * 51
    assert limited.table.kept.sum() == 0
    assert limited.ledger_entries[0].interval == (1.0, 1.0)
    assert "insufficient resolution" in limited.ledger_entries[0].note


def test_draws_are_bounded_at_extreme_confidence() -> None:
    columns = _interaction_columns()
    candidates = [_candidate("noise_a", "noise_b")]
    training = np.flatnonzero(columns["part"].eq("training"))
    capped = interactions.validation_interaction_draws_of(
        columns, candidates, training_positions=training, level=0.999_999)
    assert capped.draws_per_test == interactions.MAX_VALIDATION_DRAWS
    assert "insufficient resolution" in capped.note
    result = interactions.test_interactions_of(
        columns, "target", "numeric", candidates, seed=7, level=np.nextafter(1.0, 0.0),
        unit_key="unit", artifact_id=_CANDIDATE_ARTIFACT)
    assert result.table.iloc[0].resamples == 0
    assert "too close to 100%" in result.table.iloc[0].note


def test_paired_results_agree_across_chunk_sizes(monkeypatch: pytest.MonkeyPatch) -> None:
    from eda_helper import streamed_fits

    columns = _interaction_columns()
    candidates = [_candidate("staff", "site"), _candidate("noise_a", "noise_b")]
    options = {"seed": 7, "level": _LEVEL, "unit_key": "unit",
               "artifact_id": _CANDIDATE_ARTIFACT}
    expected = interactions.test_interactions_of(columns, "target", "numeric",
                                                 candidates, **options)

    def short_chunks(term_count: int, chunk_rows: int | None) -> int:
        return 13

    monkeypatch.setattr(streamed_fits, "_chunk_rows_of", short_chunks)
    actual = interactions.test_interactions_of(columns, "target", "numeric",
                                               candidates, **options)
    pd.testing.assert_frame_equal(actual.table, expected.table, atol=1e-12, rtol=0)


# --- Pairs made from a straightened column too (0.6 build ticket 42) --------------------------


def _skewed_columns(rows: int = 600, *, zeros: bool = False) -> tuple[dict[str, pd.Series],
                                                                    np.ndarray]:
    """Two numbers with a long right tail, a bell curve, a rare 0/1 number and a category, with
    which of the `rows` are Training: the first two thirds. With `zeros`, `price` has some."""
    rng = np.random.default_rng(42)
    price, weight = np.exp(1.2 * rng.normal(size=(2, rows)))
    if zeros:
        price[::9] = 0
    columns = {"price": pd.Series(price), "weight": pd.Series(weight),
               "height": pd.Series(rng.normal(50, 9, rows)),
               "is_rush": pd.Series((rng.random(rows) < 0.05).astype(float)),
               "site": pd.Series(pd.Categorical(rng.choice(["north", "south"], rows)))}
    return columns, np.arange(rows) < 2 * rows // 3


def _both_forms_of(columns: dict[str, pd.Series], training: np.ndarray, *names: str
                   ) -> dict[str, list[interactions.InteractionFeature]]:
    """The features of a pair by operation: of the raw columns, then of the straightened."""
    made: dict[str, list[interactions.InteractionFeature]] = {}
    for feature in interactions.interaction_features_of(columns, _candidate(*names),
                                                        training_rows=training):
        made.setdefault(feature.operation, []).append(feature)
    for found in made.values():
        found.sort(key=lambda feature: bool(feature.change.get("straightened")))
    return made


def test_a_pair_of_skewed_numbers_offers_its_product_in_both_forms_and_one_ratio() -> None:
    columns, training = _skewed_columns()
    made = _both_forms_of(columns, training, "price", "weight")
    assert {operation: len(found) for operation, found in made.items()} == {
        "product": 2, "ratio": 1}
    raw, straightened = made["product"]
    assert not raw.change.get("straightened")
    assert set(straightened.change["straightened"]) == {"price", "weight"}
    assert raw.change["name"] != straightened.change["name"]
    values, = raw.columns.values()
    middles = [np.median(columns[name][training]) for name in ("price", "weight")]
    np.testing.assert_allclose(values, (columns["price"] - middles[0])
                               * (columns["weight"] - middles[1]))
    values, = straightened.columns.values()
    logs = [np.log(columns[name]) for name in ("price", "weight")]
    middles = [np.median(log[training]) for log in logs]
    assert np.corrcoef(values, (logs[0] - middles[0]) * (logs[1] - middles[1]))[0, 1] > 0.98


def test_a_slope_and_a_deviation_of_a_skewed_number_come_in_both_forms() -> None:
    columns, training = _skewed_columns()
    made = _both_forms_of(columns, training, "price", "site")
    assert {operation: len(found) for operation, found in made.items()} == {
        "slope by level": 2, "deviation from group": 2}
    log = np.log(columns["price"].to_numpy())
    north = columns["site"].eq("north").to_numpy()
    _, slopes = made["slope by level"]
    (values,) = [each for name, each in slopes.columns.items() if name.endswith("=north")]
    assert np.corrcoef(values[north], log[north])[0, 1] > 0.99
    assert not values[~north].any()
    _, deviation = made["deviation from group"]
    values, = deviation.columns.values()
    means = np.where(north, log[training & north].mean(), log[training & ~north].mean())
    assert np.corrcoef(values, log - means)[0, 1] > 0.99


def test_only_a_skewed_number_is_straightened_in_a_pair() -> None:
    columns, training = _skewed_columns()
    _, mixed = _both_forms_of(columns, training, "price", "height")["product"]
    assert set(mixed.change["straightened"]) == {"price"}
    # Neither a bell curve nor a rare 0/1 number gives a second form: no power changes them.
    assert len(_both_forms_of(columns, training, "height", "is_rush")["product"]) == 1
    assert len(_both_forms_of(columns, training, "height", "site")["slope by level"]) == 1


def test_a_number_with_zeros_is_straightened_too() -> None:
    columns, training = _skewed_columns(zeros=True)
    _, product_ = _both_forms_of(columns, training, "price", "weight")["product"]
    assert set(product_.change["straightened"]) == {"price", "weight"}
    values, = product_.columns.values()
    assert np.isfinite(values).all()


def test_a_column_no_power_fits_is_read_raw_in_its_pair_and_the_tests_say_why(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(suite_transforms.stats, "boxcox_normmax", fails_to_bracket)
    columns, training = _skewed_columns()
    columns["target"] = columns["price"] * columns["height"]
    columns["part"] = pd.Series(pd.Categorical(np.where(training, "training", "validation")))
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [_candidate("price", "height")], seed=7, level=_LEVEL,
        artifact_id=_CANDIDATE_ARTIFACT)
    assert (result.table["operation"] == "product").sum() == 1
    assert set(result.not_straightened) == {"price"}
    assert "SciPy" in result.not_straightened["price"]


@pytest.mark.parametrize("pair", [("price", "weight"), ("price", "site")])
def test_a_straightened_pair_learns_from_training_and_is_made_again_from_its_change(
        pair: tuple[str, str]) -> None:
    columns, training = _skewed_columns()
    changed = columns | {"price": columns["price"].where(training, columns["price"] ** 3 + 9)}
    made = _both_forms_of(columns, training, *pair)
    later = _both_forms_of(changed, training, *pair)
    checked = 0
    for operation, found in made.items():
        for feature, other in zip(found, later[operation], strict=True):
            assert feature.change == other.change, "nothing is learned past Training"
            for name, values in feature.columns.items():
                np.testing.assert_array_equal(values[training], other.columns[name][training])
            if not feature.change.get("straightened"):
                continue
            change = json.loads(json.dumps(feature.change))
            proposal = Proposal(id="interaction:again", step="models",
                                columns=list(feature.predictors), change=change, evidence="")
            again = interactions.replay_interaction_of(changed, proposal, change,
                                                       training_rows=training)
            assert set(again) == set(other.columns)
            for name, values in again.items():
                np.testing.assert_allclose(values, other.columns[name], rtol=1e-12)
            checked += 1
    assert checked, "a straightened form was made"


def _skewed_product_tests(raw_share: float) -> tuple[interactions.InteractionTests,
                                                     dict[str, dict[str, object]]]:
    """The tests of the pair `price` and `weight` on a Target that is the product of their logs
    and `raw_share` times their own, with the straightened form's powers."""
    columns, training = _skewed_columns(2_400)
    logs = [np.log(columns[name]) for name in ("price", "weight")]
    noise = np.random.default_rng(7).normal(size=len(training))
    columns["target"] = (logs[0] * logs[1] + raw_share * columns["price"] * columns["weight"]
                         + noise)
    columns["part"] = pd.Series(pd.Categorical(np.where(training, "training", "validation")))
    result = interactions.test_interactions_of(
        columns, "target", "numeric", [_candidate("price", "weight")], seed=7, level=_LEVEL,
        artifact_id=_CANDIDATE_ARTIFACT)
    (kept,) = [item for item in result.proposals if item.change.get("straightened")]
    return result, kept.change["straightened"]


@pytest.mark.parametrize("raw_share", [-0.07, 0.2])
def test_a_straightened_pair_s_proposal_gives_its_powers_and_how_the_raw_pair_did(
        raw_share: float) -> None:
    result, powers = _skewed_product_tests(raw_share)
    products = {bool(item.change.get("straightened")): item for item in result.proposals
                if item.change["operation"] == "product"}
    said = products[True].evidence
    for name, power in powers.items():
        assert f"{name} by Box–Cox with λ {number_text(power['lambda'], pastable=True)}" in said
    table = result.table[result.table["operation"] == "product"]
    raw = table[~table["name"].str.contains("straightened")].iloc[0]
    for name in ("gain", "interval_low", "interval_high"):
        assert interval_end_text(raw[name]) in said, "what the raw pair did"
    assert (False in products) == (raw_share > 0), "both were tried, and one or both kept"
    if raw_share > 0:
        assert products[False].change["name"] in said
        assert "Accept one of the two" in said
    else:
        assert "didn't pass" in said and "Accept one of the two" not in said
    assert "straightened" not in raw["name"]


@pytest.mark.slow
@pytest.mark.scaling
def test_making_a_pair_in_both_forms_scales_with_rows() -> None:
    def job_at(rows: int) -> Callable[[], object]:
        columns, training = _skewed_columns(rows)
        assert len(_both_forms_of(columns, training, "price", "weight")["product"]) == 2
        return lambda: interactions.interaction_features_of(
            columns, _candidate("price", "weight"), training_rows=training)

    def with_powers_at(rows: int) -> Callable[[], object]:
        columns, training = _skewed_columns(rows)
        powers = interactions.TrainingPowers(columns, training)
        assert len(powers.pair_powers_of("product", ("price", "weight"))) == 2
        return lambda: interactions.interaction_features_of(
            columns, _candidate("price", "weight"), training_rows=training, powers=powers)

    check_time_scales(job_at, ROWS)
    # With the powers known, 40 bytes a row, five numbers of 8: the raw product, already made,
    # one column straightened, and the other as it is worked out (its logs, those times lambda,
    # and the result). The two straightened columns are made twice, for their centers and for
    # the product, but never held twice. The features kept, both products and the ratio, are 24.
    check_peak_grows_at_most(with_powers_at, ROWS, 41)
    # Learning a power peaks higher than that: it reads every Training value, two rows in three,
    # and SciPy's search holds about 160 bytes for each, so 107 a row.
    check_peak_grows_at_most(job_at, ROWS, 110)


def test_a_difference_of_rounding_alone_is_said_as_none() -> None:
    # 0.6's beginner reader, stop 28: "from -0.0000000000005684 to 0.0000000000004832".
    losses = {search_comparisons.AS_IS: 44.26, search_comparisons.STRAIGHTENED: 44.26}

    def reason_of(gain: search_comparisons.PairedGain) -> str:
        return search_comparisons.preparation_comparison_of(
            "ols", search_comparisons.STRAIGHTENED, gain, losses=losses,
            measure="median miss").reason
    said = reason_of((1e-14, (-5.684e-13, 4.832e-13)))
    assert "was the same on these rows" in said and "but for rounding" in said
    assert "0.0000" not in said and "is 0 to 0, not wholly above 0" in said
    assert "but for rounding" not in reason_of((0.2, (-0.1, 0.5)))
