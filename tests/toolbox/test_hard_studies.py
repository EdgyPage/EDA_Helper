"""What tests/toolbox/hard_studies.py promises of its families, its plans and their truths."""

from __future__ import annotations

from collections import Counter
from functools import cache
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from hard_studies import (
    FAMILIES, PAIRS, PLANS, SEALED, HardStudy, Settings, hard_study, open_plans,
)

SEED = [46, 1]
SHARE = Settings().share


@cache
def study_of(plan: str, **options: object) -> HardStudy:
    """The Study of `plan` most tests read, made once and never changed."""
    return hard_study(SEED, plan=plan, open_sealed=True, **options)


def fits_of(design: np.ndarray, curve: np.ndarray) -> float:
    """How much of `curve` a regression on the columns of `design` catches, from 0 to 1."""
    design = np.column_stack([np.ones(len(curve)), design])
    missed = curve - design @ np.linalg.lstsq(design, curve, rcond=None)[0]
    return 1 - missed.var() / curve.var()


# --- Families and the sealed half ------------------------------------------------------------


def test_every_family_is_in_one_pair_alike_in_kind_and_difficulty_and_one_of_each_is_sealed(
        ) -> None:
    paired = [name for pair in PAIRS for name in pair]
    assert sorted(paired) == sorted(FAMILIES)
    for first, second in PAIRS:
        assert FAMILIES[first].kind == FAMILIES[second].kind
        assert FAMILIES[first].difficulty == FAMILIES[second].difficulty
        assert (first in SEALED) != (second in SEALED)


def test_a_sealed_plan_needs_an_explicit_word() -> None:
    sealed = [plan for name in SEALED for plan in FAMILIES[name].plans]
    assert sealed
    assert not set(sealed) & set(open_plans())
    assert set(sealed) | set(open_plans()) == set(PLANS)
    with pytest.raises(ValueError, match="sealed"):
        hard_study(SEED, plan=sealed[0])
    hard_study(SEED, plan=open_plans()[0], training=200)


def test_no_two_plans_plant_the_same_thing() -> None:
    planted = Counter(repr(plan) for plan in PLANS.values())
    assert max(planted.values()) == 1
    assert sum(len(family.plans) for family in FAMILIES.values()) == len(PLANS)


# --- Every plan ------------------------------------------------------------------------------


@pytest.mark.parametrize("plan", list(PLANS))
def test_a_plans_truth_is_the_targets_mean_and_holds_its_share(plan: str) -> None:
    study = study_of(plan)
    table, truth = study.table, study.truth
    assert len(table) <= 10_000
    assert table.columns[-1] == "value"
    assert set(truth.predictors) <= set(table.columns)
    assert truth.says
    signal, expected = truth.signal_of(table), truth.expected_of(table)
    if not PLANS[plan].rules:
        assert not signal.any()
        return
    assert signal.mean() == pytest.approx(0, abs=1e-9)
    assert signal.var() == pytest.approx(1)
    assert expected.var() == pytest.approx(SHARE)
    errors = table["value"] - expected
    assert abs(np.corrcoef(errors, expected)[0, 1]) < 0.06


@pytest.mark.parametrize("plan", list(PLANS))
def test_only_missing_values_that_mean_something_are_missing(plan: str) -> None:
    gaps = study_of(plan).table.isna().any()
    assert gaps.any() == plan.startswith("missing")


def test_the_parts_are_whole_in_order_and_at_most_ten_thousand_rows() -> None:
    for training in (1200, 5000):
        study = study_of("rate, 1 deep", training=training)
        assert list(study.parts) == ["training", "validation", "confirmation", "fresh"]
        lengths = [len(study.part(name)) for name in study.parts]
        assert lengths[0] == training
        assert sum(lengths) == len(study.table) <= 10_000
    units = study_of("nothing, 4 rows a Unit")
    owners = [set(units.units[rows]) for rows in units.parts.values()]
    assert not any(first & second for first, second in combinations(owners, 2))


def test_a_seed_gives_the_same_study_and_a_family_shares_its_draws() -> None:
    first, again = (hard_study([46, 9], plan="rate, 1 deep", training=300, open_sealed=True)
                    for _ in range(2))
    pd.testing.assert_frame_equal(first.table, again.table)
    deeper = hard_study([46, 9], plan="rate, 3 deep", training=300, open_sealed=True)
    shared = [name for name in first.table if name in deeper.table and name != "value"]
    assert {"amount", "hours", "store", "night_shift"} <= set(shared)
    pd.testing.assert_frame_equal(first.table[shared], deeper.table[shared])
    errors = [study.table["value"] - study.truth.expected_of(study.table)
              for study in (first, deeper)]
    assert np.allclose(*errors)


def test_the_truth_reads_rows_it_has_not_seen() -> None:
    study = study_of("rate, 1 deep")
    place, = study.truth.breaks
    row = study.part("fresh").iloc[[0]]
    signal = [float(study.truth.signal_of(row.assign(
        amount=np.exp(place.value + more) * row["hours"]))[0]) for more in (-1, 0, 1, 2)]
    assert signal[0] == pytest.approx(signal[1])
    assert signal[3] - signal[2] == pytest.approx(signal[2] - signal[1])
    assert signal[2] > signal[1]


# --- Targets ---------------------------------------------------------------------------------


@pytest.mark.parametrize("yes_share", [0.5, 0.1, 0.02])
def test_a_yes_has_its_share_and_its_true_chance(yes_share: float) -> None:
    study = study_of("rate, 1 deep", target_type="boolean", yes_share=yes_share)
    chance = study.truth.expected_of(study.table)
    said_yes = study.table["value"].to_numpy()
    assert said_yes.mean() == pytest.approx(yes_share, abs=0.001)
    high = chance > np.quantile(chance, 0.8)
    assert said_yes[high].mean() == pytest.approx(chance[high].mean(), abs=0.03)


def test_three_classes_each_have_a_true_chance() -> None:
    study = study_of("rate, 1 deep", target_type="categorical")
    chances = study.truth.expected_of(study.table)
    assert chances.sum(axis=1) == pytest.approx(np.ones(len(chances)))
    shares = study.table["value"].value_counts(normalize=True)
    assert [shares[name] for name in ("low", "middle", "high")] == pytest.approx(
        [0.5, 0.3, 0.2], abs=0.001)
    assert chances.mean(axis=0) == pytest.approx([0.5, 0.3, 0.2], abs=0.03)


def test_long_tails_are_for_a_number_target() -> None:
    with pytest.raises(ValueError, match="number Target"):
        study_of("long tails, both ways", target_type="boolean")


# --- What each hidden family hides -----------------------------------------------------------


@pytest.mark.parametrize("plan", [name for name in PLANS if name.startswith("parity")])
def test_parity_shows_in_no_smaller_group_of_what_turns_it(plan: str) -> None:
    study = study_of(plan)
    signal = study.truth.signal_of(study.table)
    form = PLANS[plan].rules[0].effects[0].form
    slopes = [part for part in form.parts if part in ("order_volume", "pallets")]
    flags = [part for part in form.parts if part not in slopes]
    reads = [np.asarray(study.table[part], dtype=float) if isinstance(part, str)
             else part.learned(study.table)(study.table) for part in flags]
    plain = study.table[slopes].to_numpy()
    base = fits_of(plain, signal)
    for count in range(1, len(flags)):
        for few in combinations(reads, count):
            sign = np.prod([2 * flag - 1 for flag in few], axis=0)[:, None]
            assert fits_of(np.hstack([plain, sign, plain * sign]), signal) < base + 0.02
    sign = np.prod([2 * flag - 1 for flag in reads], axis=0)[:, None]
    assert fits_of(np.hstack([plain, sign, plain * sign]), signal) > 0.999


@pytest.mark.parametrize(("plan", "share"), [
    ("small group, 10%", 0.1), ("small group, 3%", 0.03), ("small group, 1.5%", 0.015)])
def test_a_small_group_follows_a_driver_of_its_own(plan: str, share: float) -> None:
    study = study_of(plan)
    group = study.truth.segment_of(study.table) == "the group"
    assert group.mean() == pytest.approx(share, abs=0.006)
    signal = study.truth.signal_of(study.table)
    for rows, driver in ((group, "pallets"), (~group, "order_volume")):
        assert fits_of(study.table.loc[rows, [driver]].to_numpy(), signal[rows]) > 0.999


def test_a_meter_follows_the_signal_until_it_fails() -> None:
    for plan, fails in (("failing meter, never", None),
                        ("failing meter, from Validation", "validation"),
                        ("failing meter, on fresh rows", "fresh")):
        study = study_of(plan)
        works = True
        for name in study.parts:
            works = works and name != fails
            rows = study.part(name)
            link = np.corrcoef(rows["wait_meter"], study.truth.signal_of(rows))[0, 1]
            assert abs(link) > 0.9 if works else abs(link) < 0.15


def test_a_drift_moves_volume_past_the_break_and_a_new_store_comes_late() -> None:
    study = study_of("drift, past the break")
    place, = study.truth.breaks
    rates = [(study.part(name)["order_volume"] / study.part(name)["staff_hours"] > place.value
              ).mean() for name in ("training", "fresh")]
    assert rates[0] < 0.15 < 0.35 < rates[1]
    late = study_of("drift, and a new store")
    assert "store-13" not in set(late.part("confirmation")["store"])
    assert "store-13" in set(late.part("fresh")["store"])


def test_missing_values_can_mean_opposite_things_in_two_kinds_of_store() -> None:
    study = study_of("missing, two meanings")
    signal = pd.Series(study.truth.signal_of(study.table))
    gone = study.table["order_volume"].isna()
    kinds = study.truth.segment_of(study.table)
    moved = [signal[gone & (kinds == kind)].mean() - signal[~gone & (kinds == kind)].mean()
             for kind in sorted(set(kinds))]
    assert min(moved) < -0.5 < 0.5 < max(moved)
    assert abs(signal[gone].mean() - signal[~gone].mean()) < 0.25


def test_idle_columns_and_their_order_change_nothing_else() -> None:
    few, many = (study_of(f"idle columns, {count}") for count in (20, 100))
    assert many.table.shape[1] - few.table.shape[1] == 80
    assert np.array_equal(few.table["value"], many.table["value"])
    first, last = (study_of(f"column order, useful {place}") for place in ("first", "last"))
    assert sorted(first.table) == sorted(last.table)
    pd.testing.assert_frame_equal(first.table, last.table[first.table.columns])
    numbers = [list(study.table.select_dtypes("number").columns.drop("value"))
               for study in (first, last)]
    assert set(numbers[0][:2]) == set(numbers[1][-2:]) == set(first.truth.predictors)


def test_two_close_columns_go_together_and_one_counts() -> None:
    study = study_of("close columns, one counts")
    assert study.truth.predictors == ("order_volume",)
    pair = study.table[["order_volume", "orders_promised"]]
    assert pair.corr().iloc[0, 1] == pytest.approx(0.93, abs=0.02)


# --- What only looks like something ----------------------------------------------------------


def test_a_faked_bend_is_two_lines() -> None:
    study = study_of("a bend faked, by averages")
    lines = study.table[["load_averaged", "days_averaged"]].to_numpy()
    assert fits_of(lines, study.truth.signal_of(study.table)) == pytest.approx(1)
    assert study.truth.breaks == ()


def test_a_faked_curve_is_a_line_whose_errors_spread() -> None:
    study = study_of("a curve faked, by errors that spread")
    signal = study.truth.signal_of(study.table)
    volume = study.table["order_volume"].to_numpy()
    assert fits_of(volume[:, None], signal) == pytest.approx(1)
    errors = (study.table["value"] - study.truth.expected_of(study.table)).to_numpy()
    low, high = np.quantile(volume, [0.2, 0.8])
    assert errors[volume > high].std() > 2 * errors[volume < low].std()


def test_a_faked_segment_is_one_slope_and_a_level_for_each_store() -> None:
    study = study_of("a Segment faked, by store levels")
    table = study.table.assign(signal=study.truth.signal_of(study.table))
    slopes = [np.polyfit(rows["order_volume"], rows["signal"], 1)[0]
              for _, rows in table.groupby("store")]
    assert np.ptp(slopes) < 1e-9
    assert study.truth.segments == ()
    # The stores with more orders also have higher levels, so one line for all is too steep.
    pooled = np.polyfit(table["order_volume"], table["signal"], 1)[0]
    assert pooled > 1.3 * slopes[0]


def test_nothing_is_nothing_however_the_rows_come() -> None:
    study = study_of("nothing, 4 rows a Unit")
    assert np.bincount(study.units).tolist() == [4] * (len(study.table) // 4)
    assert study.table.drop(columns="value").groupby(study.units).nunique().max().max() == 1
    errors = study.table["value"].to_numpy().reshape(-1, 4)
    assert np.corrcoef(errors[:, 0], errors[:, 1])[0, 1] > 0.2


# --- Settings --------------------------------------------------------------------------------


def test_one_setting_changes_one_thing() -> None:
    plain = study_of("rate, 1 deep")
    moved = study_of("rate, 1 deep", settings=Settings(shift=0.2))
    assert moved.truth.breaks[0].percentile == pytest.approx(
        plain.truth.breaks[0].percentile + 20, abs=0.1)
    pd.testing.assert_frame_equal(plain.table.drop(columns="value"),
                                  moved.table.drop(columns="value"))
    close = study_of("rate, 1 deep", settings=Settings(together=0.8))
    pair = ["amount", "hours"]
    assert close.table[pair].corr("spearman").iloc[0, 1] == pytest.approx(0.8, abs=0.05)
    for name in pair:
        assert sorted(close.table[name]) == sorted(plain.table[name])
    group = study_of("small group, 3%", settings=Settings(group=0.2))
    assert np.mean(group.truth.segment_of(group.table) == "the group") == pytest.approx(
        0.2, abs=0.02)
