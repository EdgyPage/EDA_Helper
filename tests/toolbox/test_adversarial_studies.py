"""What tests/toolbox/adversarial_studies.py promises of each plan and of its truth."""

from __future__ import annotations

from functools import cache
from itertools import combinations, product

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from adversarial_studies import (
    LOW_SHARES, PLANS, SHAPES, SITE_PEAKS, SPREADING, STEPS, STORES, UNIT_SHARE,
    AdversarialStudy, adversarial_study, chain_of,
)
from shaped_studies import NUMBERS_IN_A_STUDY

ROWS = 20_000
SHARE = 0.2
CHAINS = {name: plan for name, plan in PLANS.items()
          if plan.relations and plan.relations[0].steps and name != "queue"}
BREAKS = {"one bend": (70,), "late bend": (96,), "two bends": (40, 75),
          "three bends": (25, 50, 75), "one jump": (70,), "late jump": (96,),
          "two jumps": (40, 75), "three jumps": (25, 50, 75), "bend and jump": (40, 75)}
# The plain ratios, by what is planted below the line.
RATIOS = {"": "ratio", "zeros": "ratio with zeros", "tiny": "ratio with tiny values",
          "negative": "ratio with negatives"}
# Two curves are one truth where a straight line turns one into the other this closely.
SAME_CURVE = 0.99


@cache
def study_of(plan: str, **options: object) -> AdversarialStudy:
    """The Study of `plan` most tests read, made once and never changed."""
    return adversarial_study(3, rows=ROWS, plan=plan, share=SHARE, **options)


def read_by_the_truth(study: AdversarialStudy) -> np.ndarray:
    """The one planted column of a Study, or its first over its second."""
    names = study.truth.predictors
    first = study.table[names[0]].to_numpy()
    if len(names) == 1:
        return first
    return first / study.table[names[1]].to_numpy()


def on_one_scale(curves: np.ndarray) -> np.ndarray:
    """Each row of `curves` with mean 0 and length 1, so a product of two is a correlation."""
    centred = curves - curves.mean(axis=1, keepdims=True)
    return centred / np.sqrt((centred ** 2).sum(axis=1, keepdims=True))


# --- Every plan ------------------------------------------------------------------------------


@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
@pytest.mark.parametrize("plan", list(PLANS))
def test_a_plan_holds_its_share_and_its_truth_is_the_targets_mean(
        plan: str, target_type: str) -> None:
    study = study_of(plan, target_type=target_type)
    table, truth = study.table, study.truth
    signal, expected = truth.signal_of(table), truth.expected_of(table)
    assert truth.shape in SHAPES
    assert set(truth.predictors) <= set(table.columns)
    if plan == "nothing":
        assert not signal.any()
        assert np.ptp(expected) == 0
        return
    assert signal.mean() == pytest.approx(0, abs=0.05)
    assert signal.var() == pytest.approx(1, abs=0.1)
    errors = table["value"].astype(float) - expected
    assert abs(errors.mean()) < 0.03
    assert abs(np.corrcoef(errors, expected)[0, 1]) < 0.03
    if target_type == "numeric":
        assert np.corrcoef(signal, table["value"])[0, 1] ** 2 == pytest.approx(SHARE, abs=0.03)
    else:
        assert table["value"].mean() == pytest.approx(0.5, abs=0.001)


@pytest.mark.parametrize("plan", list(PLANS))
def test_a_study_has_other_columns_and_none_missing(plan: str) -> None:
    table = study_of(plan).table
    assert not table.isna().any().any()
    assert table.columns[-1] == "value"
    numbers = table.drop(columns="value").select_dtypes("number").columns
    assert len(numbers) >= NUMBERS_IN_A_STUDY
    assert set(numbers) - set(study_of(plan).truth.predictors)


def test_a_seed_gives_the_same_study_and_another_seed_another() -> None:
    first, again, other = (adversarial_study(seed, rows=500, plan="two kinds of store")
                           for seed in ([3, 4], [3, 4], [3, 5]))
    pd.testing.assert_frame_equal(first.table, again.table)
    assert first.truth.segments == again.truth.segments
    assert not np.array_equal(first.table["value"], other.table["value"])


def test_the_truth_reads_rows_it_has_not_seen() -> None:
    study = study_of("one bend")
    name, = study.truth.predictors
    place, = study.truth.breaks
    row = study.table.iloc[[0]]
    below, at, above, further = (
        float(study.truth.signal_of(row.assign(**{name: place.value * times}))[0])
        for times in (0.5, 1, 1.1, 1.2))
    assert below == pytest.approx(at)
    assert further - above == pytest.approx(above - at)
    assert above > at


# --- Chains ----------------------------------------------------------------------------------


def shorter_chains_of(length: int, values: np.ndarray) -> np.ndarray:
    """Every curve of fewer than `length` steps, the column itself first: the generator's
    steps, and a hinge and a flag at every 5th percentile. A chain a value stops is left out."""
    smooth = [name for name in STEPS if name not in ("hinge", "queue")]
    places = range(5, 100, 5)
    curves = [values]
    longest = [values]
    for _ in range(length - 1):
        made = []
        for given in longest:
            made += [chain_of([name], given)(given) for name in smooth
                     if given.min() > 0 or name in ("square", "exp")
                     or (name == "root" and given.min() == 0)]
            cuts = np.unique(np.percentile(given, places))
            made += [np.maximum(given - cut, 0) for cut in cuts]
            curves += [(given > cut).astype(float) for cut in cuts]
        longest = [curve for curve in made if np.isfinite(curve).all() and curve.std() > 0]
        curves += longest
    kept = np.array([curve for curve in curves if curve.std() > 1e-9 * abs(curve).max()])
    return on_one_scale(kept)


@pytest.mark.parametrize("seed", [1, 2])
@pytest.mark.parametrize("plan", list(CHAINS))
def test_no_shorter_chain_draws_a_planted_chains_curve(plan: str, seed: int) -> None:
    steps = CHAINS[plan].relations[0].steps
    rows = 3000
    for column, in CHAINS[plan].choices:
        for tried in range(20):
            study = adversarial_study([seed, tried], rows=rows, plan=plan)
            if study.truth.predictors == (column,):
                break
        assert study.truth.steps == steps
        curve = on_one_scale(study.truth.signal_of(study.table)[None])[0]
        closest = np.abs(shorter_chains_of(len(steps),
                                           study.table[column].to_numpy()) @ curve).max()
        assert closest < SAME_CURVE, column


def test_a_logs_base_and_a_power_inside_it_draw_the_same_curve() -> None:
    values = read_by_the_truth(study_of("log"))
    curves = on_one_scale(np.array([np.log(values), np.log10(values), np.log(values ** 3)]))
    assert np.abs(curves @ curves[0]) == pytest.approx([1, 1, 1])


@pytest.mark.parametrize("plan", list(CHAINS))
def test_a_chain_with_a_hinge_bends_at_its_columns_median(plan: str) -> None:
    truth = study_of(plan).truth
    if "hinge" not in truth.steps:
        assert not truth.breaks
        assert truth.shape == "curve"
        return
    place, = truth.breaks
    assert (place.kind, truth.shape) == ("bend", "bend")
    assert place.percentile == pytest.approx(50, abs=1)


# --- Breaks ----------------------------------------------------------------------------------


@pytest.mark.parametrize("plan", list(BREAKS))
def test_the_breaks_are_at_their_percentiles_and_of_their_kind(plan: str) -> None:
    study = study_of(plan)
    values = read_by_the_truth(study)
    breaks = study.truth.breaks
    assert [item.percentile for item in breaks] == pytest.approx(BREAKS[plan], abs=0.5)
    row = study.table.iloc[[0]]
    name, = study.truth.predictors
    step = 1e-9 * np.ptp(values)
    for item in breaks:
        before, after = (study.truth.signal_of(row.assign(**{name: item.value + side}))[0]
                         for side in (-step, step))
        assert (abs(after - before) > 0.5) == (item.kind == "jump")
    kinds = {item.kind for item in breaks}
    assert study.truth.shape == " and ".join(sorted(kinds))


@pytest.mark.parametrize("plan", list(BREAKS))
def test_no_curve_with_fewer_breaks_draws_a_planted_one(plan: str) -> None:
    study = adversarial_study(5, rows=2000, plan=plan)
    values = read_by_the_truth(study)
    curve = on_one_scale(study.truth.signal_of(study.table)[None])[0]
    cuts = np.percentile(values, range(5, 100, 5))
    for places in combinations(cuts, len(study.truth.breaks) - 1):
        for kinds in product(("bend", "jump"), repeat=len(places)):
            terms = [np.ones_like(values), values]
            for cut, kind in zip(places, kinds, strict=True):
                terms.append(np.maximum(values - cut, 0))
                if kind == "jump":
                    terms.append((values > cut).astype(float))
            design = np.column_stack(terms)
            fitted = design @ np.linalg.lstsq(design, curve, rcond=None)[0]
            assert np.corrcoef(fitted, curve)[0, 1] < SAME_CURVE


def test_a_queue_climbs_ever_faster_and_has_no_break() -> None:
    study = study_of("queue")
    busy = study.table["busy_share"].to_numpy()
    assert not study.truth.breaks
    assert np.corrcoef(study.truth.signal_of(study.table), busy / (1 - busy))[0, 1] > 0.999999


def test_each_site_bends_at_its_own_limit() -> None:
    study = study_of("limit by site")
    breaks = study.truth.breaks
    assert {item.segment: item.value / breaks[0].value for item in breaks} == pytest.approx(
        {site: peak / SITE_PEAKS[breaks[0].segment] for site, peak in SITE_PEAKS.items()})
    signal = study.truth.signal_of(study.table)
    limits = study.table["site"].map({item.segment: item.value for item in breaks})
    below = (study.table["units_in_work"] <= limits).to_numpy()
    assert below.mean() == pytest.approx(0.7, abs=0.001)
    assert np.ptp(signal[below]) < 1e-9
    assert signal[~below].min() >= signal[below].max()


# --- Ratios ----------------------------------------------------------------------------------


@pytest.mark.parametrize("low", list(RATIOS))
def test_a_ratio_is_the_first_column_over_the_second_wherever_that_is_an_ordinary_size(
        low: str) -> None:
    study = study_of(RATIOS[low])
    first, second = (study.table[name].to_numpy() for name in study.truth.predictors)
    ordinary = np.abs(second) > np.quantile(np.abs(second), 0.15)
    signal = study.truth.signal_of(study.table)
    ratio = first[ordinary] / second[ordinary]
    assert np.corrcoef(signal[ordinary], ratio)[0, 1] == pytest.approx(1)
    assert np.isfinite(signal).all()
    found = {"zeros": np.mean(second == 0), "negative": np.mean(second < 0),
             "tiny": np.mean((second > 0) & (second < np.median(second) / 1000))}
    expected = {name: LOW_SHARES[name] if name == low else 0 for name in LOW_SHARES}
    assert found == pytest.approx(expected, abs=0.01)


def test_a_ratio_can_bend() -> None:
    study = study_of("ratio with a bend")
    place, = study.truth.breaks
    below = study.table[study.truth.predictors[1]]
    # The lowest 1 in 100 values below the line are read as an ordinary low one.
    ordinary = (below > below.quantile(0.011)).to_numpy()
    ratio = read_by_the_truth(study)
    signal = study.truth.signal_of(study.table)
    assert place.percentile == pytest.approx(70, abs=0.5)
    assert np.ptp(signal[ordinary & (ratio < place.value)]) < 1e-9
    past = ordinary & (ratio > place.value)
    assert np.corrcoef(ratio[past], signal[past])[0, 1] == pytest.approx(1)


# --- Segments --------------------------------------------------------------------------------


@pytest.mark.parametrize("plan", [name for name, plan in PLANS.items() if plan.split])
def test_each_segment_follows_its_own_top_predictor(plan: str) -> None:
    study = study_of(plan)
    segments = study.truth.segments
    relations = PLANS[plan].relations
    assert len(segments) == (len(relations) if len(relations) > 1 else 0)
    names = study.truth.segment_of(study.table)
    if not segments:
        assert set(names) == {""}
        return
    assert set(names) == {segment.name for segment in segments}
    signal = study.truth.signal_of(study.table)
    tops = ("order_volume", "back_orders", "staff_hours")
    for segment in segments:
        rows = names == segment.name
        follows = {name: abs(stats.spearmanr(study.table.loc[rows, name],
                                             signal[rows]).statistic) for name in tops}
        if len(segment.predictors) == 1:
            assert max(follows, key=follows.get) == segment.predictors[0]


def test_the_stores_are_dealt_out_and_the_weekend_is_two_days_in_seven() -> None:
    first, second, third = study_of("three kinds of store").truth.segments
    dealt = [*first.where["store"], *second.where["store"], *third.where["store"]]
    assert sorted(dealt) == sorted(STORES)
    study = study_of("another weekend")
    names = study.truth.segment_of(study.table)
    assert np.mean(names == "weekend") == pytest.approx(2 / 7, abs=0.02)


def test_a_split_can_be_inside_another() -> None:
    study = study_of("a weekend in one kind of store")
    whole, week, weekend = study.truth.segments
    assert list(whole.where) == ["store"]
    assert week.where["store"] == weekend.where["store"]
    assert not set(whole.where["store"]) & set(week.where["store"])
    shares = pd.Series(study.truth.segment_of(study.table)).value_counts(normalize=True)
    assert shares.to_dict() == pytest.approx(
        {whole.name: 1 / 2, week.name: 5 / 14, weekend.name: 1 / 7}, abs=0.02)


def test_store_levels_move_every_store_and_change_no_slope() -> None:
    study = study_of("store levels")
    table = study.table.assign(signal=study.truth.signal_of(study.table))
    assert table.groupby("store")["store_size"].nunique().max() == 1
    lines = [np.polyfit(rows["order_volume"], rows["signal"], 1)
             for _, rows in table.groupby("store")]
    slopes, levels = np.transpose(lines)
    assert np.ptp(slopes) < 1e-9
    assert np.std(levels) > 0.3


def test_an_average_over_few_days_fakes_a_bend_that_the_days_explain() -> None:
    study = study_of("bend faked by averaging")
    load, days = (study.table[name].to_numpy() for name in ("load_averaged", "days_averaged"))
    signal = study.truth.signal_of(study.table)
    both = np.column_stack([np.ones_like(load), load, days])
    assert np.allclose(both @ np.linalg.lstsq(both, signal, rcond=None)[0], signal)
    assert not study.truth.breaks
    # Read alone, the load bends: its lowest and highest tenths both lie to one side of a line.
    missed = signal - np.polyval(np.polyfit(load, signal, 1), load)
    ends = [missed[load < np.quantile(load, 0.1)].mean(),
            missed[load > np.quantile(load, 0.9)].mean()]
    middle = missed[np.abs(load - np.median(load)) < 0.05].mean()
    assert max(ends) < -0.2
    assert middle > 0.2


# --- Errors, Units and what else moves the Target --------------------------------------------


@pytest.mark.parametrize("yes_share", [0.1, 0.5])
def test_a_yes_can_be_rare_and_its_chance_stays_the_true_one(yes_share: float) -> None:
    study = study_of("one jump", target_type="boolean", yes_share=yes_share)
    chance = study.truth.expected_of(study.table)
    said_yes = study.table["value"].to_numpy()
    assert said_yes.mean() == pytest.approx(yes_share, abs=0.001)
    for level in np.unique(chance.round(9)):
        rows = np.isclose(chance, level)
        assert said_yes[rows].mean() == pytest.approx(level, abs=0.02)


def test_skewed_and_spreading_errors_leave_the_line_a_line() -> None:
    skewed, spreading = (study_of("line", noise=noise) for noise in ("skewed", "spreading"))
    errors = {name: study.table["value"].to_numpy() - study.truth.expected_of(study.table)
              for name, study in (("skewed", skewed), ("spreading", spreading))}
    assert stats.skew(errors["skewed"]) > 2
    values = read_by_the_truth(spreading)
    past = values > np.quantile(values, 0.7)
    assert errors["spreading"][past].std() / errors["spreading"][~past].std() == pytest.approx(
        SPREADING, rel=0.05)
    assert errors["spreading"].var() == pytest.approx(1 - SHARE, abs=0.03)
    with pytest.raises(ValueError, match="number Target"):
        study_of("line", noise="skewed", target_type="boolean")


def test_a_background_line_adds_its_own_share_to_the_truth() -> None:
    study = study_of("one bend", background=0.1)
    expected = study.truth.expected_of(study.table)
    signal = study.truth.signal_of(study.table)
    assert expected.var() == pytest.approx(SHARE + 0.1, abs=0.02)
    assert (expected - np.sqrt(SHARE) * signal).var() == pytest.approx(0.1, abs=0.01)


def test_the_rows_of_a_unit_share_columns_and_errors() -> None:
    study = study_of("line", rows_a_unit=4)
    assert np.bincount(study.units).tolist() == [4] * (ROWS // 4)
    table = study.table
    same = {name: table.groupby(study.units)[name].nunique().max() == 1
            for name in table.columns}
    assert same["site"]
    assert not same["value"]
    assert 0 < sum(same.values()) < len(same) - 1
    errors = (table["value"] - study.truth.expected_of(table)).to_numpy().reshape(-1, 4)
    assert np.corrcoef(errors[:, 0], errors[:, 1])[0, 1] == pytest.approx(UNIT_SHARE, abs=0.04)
