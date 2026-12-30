"""The record of every Predictor offered for one Target, `eda_helper/predictor_record.py`.

Each test goes through the module's one public function:

    predictor_record_of(rows, *, offered, pick, grid, mutual_information, comparisons=(),
                        reliance=()) -> PredictorRecord

- `rows` is the `suite_models.ModelRows` the Target's models read, `offered` every Predictor
  offered and `pick` the pick's list of Predictors. A missing indicator in either goes where its
  Predictor goes and has no row.
- `grid` and `mutual_information` are the two `screens.Screen`s, or None where not run.
- `comparisons` are `ListComparison(model, before, after, gain, interval, covers=None)`: the
  paired Validation `gain` of the list `after` over the list `before`, in one model.
- `reliance` are `ModelReliance(model, predictors, importances, covers=None)`, one per fitted
  model: the Predictors it read and the table of `understanding.permutation_importances_of`, or
  None where the measurement was left out.
- `covers` names the class a measure is of, and is None for the whole Target.

The frozen `PredictorRecord` holds `target`; `rows`, a tuple with one `PredictorRow` for each
Predictor, in the order offered; `copies`, the interaction test's shuffles; and `shuffle`, the
sentences on what they moved and which rows were read ("" where no test ran), and
`most_information`, the largest interaction information the Target allows. A `PredictorRow`
holds:

- `predictor`; `in_pick`; `kind`, None in the pick's list or else "noise", "redundant",
  "interaction-only" or "uncertain"; `evidence`, the sentence on that class; and `partner`;
- `correlation` and `correlation_measure`, with the closest Predictor of the pick's list where
  the class is redundant, else None and "";
- `interaction_information`, `p_value` and `adjusted_p_value` of the interaction test, None
  where it wasn't made;
- the three questions' answers: `association` and `contribution`, a sentence each, and
  `reliance`, one `RelianceReading(model, covers, state, sentence)` for each fitted model, its
  `state` "relied on", "not relied on", "uncertain", "not used" or "not measured"."""

from __future__ import annotations

import dataclasses
import math
import re
import time
from collections.abc import Callable
from functools import partial

import numpy as np
import pandas as pd
import pytest
from scaling import (
    COLUMN_COPIES_BYTES,
    ROWS,
    TIMINGS,
    allowed_growth,
    check_peak_grows_at_most,
    check_time_scales,
)
from sklearn.metrics import mutual_info_score
from statsmodels.stats.proportion import proportion_confint

from eda_helper import associations, intervals, predictor_record, screens, suite_models
from eda_helper.guide import entries_of
from eda_helper.shuffle_test import copies_for_family
from eda_helper.wording import banned_phrases_in

SEED = 41
PARTS = ["training", "validation", "confirmation"]
KINDS = {"noise", "redundant", "interaction-only", "uncertain"}
# The rows that aren't Training in each test's data: one Validation, one Confirmation.
HELD_OUT = 2


def _rows_of(predictors: dict[str, object], target: object, target_type: str = "numeric", *,
             units: np.ndarray | None = None, seed: int = SEED,
             fills: dict[str, str] | None = None) -> suite_models.ModelRows:
    """The rows a Target's models read: all but the last two are Training."""
    size = len(target)
    part = np.zeros(size, dtype=np.int8)
    part[-HELD_OUT:] = [1, 2]
    columns = {name: pd.Series(column, name=name) for name, column in predictors.items()}
    columns |= {"target": pd.Series(target, name="target"),
                "part": pd.Series(pd.Categorical.from_codes(part, PARTS))}
    unit_key = None
    if units is not None:
        unit_key = "unit"
        columns["unit"] = pd.Series(units, name="unit")
    return suite_models.model_rows_of(columns, "target", target_type,
                                      {"full": list(predictors)}, unit_key=unit_key, seed=seed,
                                      level=0.95, fills=fills)


def _noise(rng: np.random.Generator, size: int, count: int) -> dict[str, np.ndarray]:
    return {f"noise_{number}": rng.normal(size=size) for number in range(count)}


def _screen(name: str, predictors: list[str], associated: set[str] | frozenset[str]
            ) -> screens.Screen:
    """A screen that found `associated` related to the Target, and no other of `predictors`."""
    kept = [predictor in associated for predictor in predictors]
    evidence = pd.DataFrame({"predictor": predictors,
                             "adjusted p-value": np.where(kept, 0.001, 0.8), "kept": kept})
    names = tuple(predictor for predictor in predictors if predictor in associated)
    return screens.Screen(name=name, kept=names, pruned=names, evidence=evidence)


def _importances(drops: dict[str, tuple[float, float, float]]) -> pd.DataFrame:
    """A table of permutation importance: each Predictor's score drop and its interval."""
    return pd.DataFrame([([name], *drop) for name, drop in drops.items()],
                        columns=["predictors", "importance", "interval_low", "interval_high"])


def _fit(drops: dict[str, tuple[float, float, float]], *, model: str = "ols (pruned)",
         covers: str | None = None) -> predictor_record.ModelReliance:
    """A fitted model that read the Predictors of `drops`, each measured."""
    return predictor_record.ModelReliance(model=model, predictors=tuple(drops),
                                          importances=_importances(drops), covers=covers)


def _compared(before: list[str], after: list[str], gain: float = 0.4,
              interval: tuple[float, float] = (0.2, 0.6), *, covers: str | None = None
              ) -> predictor_record.ListComparison:
    return predictor_record.ListComparison(model="ols", before=tuple(before),
                                           after=tuple(after), gain=gain, interval=interval,
                                           covers=covers, names=("full", "relief"))


def _record(rows: suite_models.ModelRows, pick: list[str], *,
            associated: set[str] | frozenset[str] = frozenset(), **asked: object
            ) -> predictor_record.PredictorRecord:
    """The record of `rows`, both screens finding `associated` related to the Target and one
    fitted model relying on every Predictor of `pick`, but for what is `asked` otherwise."""
    offered = rows.predictor_sets["full"]
    given = {"offered": offered, "grid": _screen("grid", offered, associated),
             "mutual_information": _screen("mutual_information", offered, associated),
             "reliance": [_fit(dict.fromkeys(pick, (0.3, 0.1, 0.5)))]}
    return predictor_record.predictor_record_of(rows, pick=pick, **(given | asked))


def _by_name(record: predictor_record.PredictorRecord
             ) -> dict[str, predictor_record.PredictorRow]:
    return {row.predictor: row for row in record.rows}


def _lead_and_noise(size: int = 200, seed: int = 5, count: int = 2) -> suite_models.ModelRows:
    """A Predictor, `lead`, that moves the Target, beside noise."""
    rng = np.random.default_rng(seed)
    lead = rng.normal(size=size + HELD_OUT)
    return _rows_of({"lead": lead} | _noise(rng, size + HELD_OUT, count),
                    lead + 0.5 * rng.normal(size=size + HELD_OUT))


def _pair_beside_noise(size: int = 400, seed: int = 3) -> suite_models.ModelRows:
    """`left` and `right`, which move the Target only together, beside six of noise."""
    rng = np.random.default_rng(seed)
    left, right = rng.normal(size=(2, size + HELD_OUT))
    target = np.sign(left * right) + 0.5 * rng.normal(size=size + HELD_OUT)
    return _rows_of({"left": left, "right": right} | _noise(rng, size + HELD_OUT, 6), target)


def _quartiles_of(values: np.ndarray) -> np.ndarray:
    return pd.qcut(values, 4, labels=False)


# Every Predictor offered has a row


def test_every_predictor_offered_has_one_row_and_only_those_left_out_have_a_class() -> None:
    rows = _lead_and_noise(count=6)
    # One offered Predictor never reached the models' rows, such as a column of one value.
    offered = [*rows.predictor_sets["full"], "never_varies"]

    record = _record(rows, ["lead"], associated={"lead"}, offered=offered)

    assert record.target == "target"
    assert [row.predictor for row in record.rows] == offered
    found = _by_name(record)
    assert found["lead"].in_pick
    assert found["lead"].kind is None
    for name in offered[1:]:
        assert not found[name].in_pick
        assert found[name].kind in KINDS
        assert found[name].evidence
    assert found["never_varies"].kind == "uncertain"
    with pytest.raises(dataclasses.FrozenInstanceError):
        record.rows = ()
    with pytest.raises(dataclasses.FrozenInstanceError):
        found["lead"].kind = "noise"


def test_a_missing_indicator_goes_with_its_predictor_and_has_no_row() -> None:
    rng = np.random.default_rng(8)
    gappy, other = rng.normal(size=(2, 202))
    target = gappy + 0.5 * rng.normal(size=202)
    gappy[:40] = np.nan
    rows = _rows_of({"gappy": gappy, "other": other}, target, fills={"gappy": "median"})
    full = rows.predictor_sets["full"]
    assert len(full) == 3

    # The lists differ by `gappy` and its indicator, which is one Predictor.
    record = _record(rows, [name for name in full if name != "other"], associated={"gappy"},
                     comparisons=[_compared(["other"], full)])

    assert [row.predictor for row in record.rows] == ["gappy", "other"]
    assert "isolated" not in _by_name(record)["gappy"].contribution


# The four classes


@pytest.mark.parametrize("sign", [1, -1])
def test_a_near_copy_is_redundant_with_its_partner_named_and_r(sign: int) -> None:
    rng = np.random.default_rng(12)
    lead = rng.normal(size=302)
    copy = sign * (lead + 0.2 * rng.normal(size=302))
    rows = _rows_of({"lead": lead, "other": rng.normal(size=302), "copy": copy}, lead)

    row = _by_name(_record(rows, ["lead", "other"], associated={"lead", "copy"}))["copy"]

    assert row.kind == "redundant"
    assert row.partner == "lead"
    assert row.correlation == pytest.approx(np.corrcoef(lead[:-2], copy[:-2])[0, 1])
    assert row.correlation_measure == "Pearson r"
    assert "lead" in row.evidence
    assert "Pearson r" in row.evidence


def test_only_a_close_copy_in_the_picks_list_makes_a_predictor_redundant() -> None:
    rng = np.random.default_rng(12)
    lead, spare = rng.normal(size=(2, 1_002))
    predictors = {"lead": lead, "loose": lead + 1.2 * rng.normal(size=1_002),
                  "spare": spare, "spare_copy": spare + 0.1 * rng.normal(size=1_002),
                  "unrelated_copy": lead + 0.1 * rng.normal(size=1_002)}
    rows = _rows_of(predictors, lead + spare)

    found = _by_name(_record(rows, ["lead"],
                             associated={"lead", "loose", "spare", "spare_copy"}))

    # At r of about 0.64 `loose` is no near-copy, and the copy of `spare` isn't in the list.
    assert found["loose"].kind == "uncertain"
    assert found["spare"].kind == found["spare_copy"].kind == "uncertain"
    # Redundant is for a Predictor related to the Target on its own.
    assert found["unrelated_copy"].kind != "redundant"


@pytest.mark.parametrize("kept_is_number", [False, True])
def test_a_category_is_compared_whole_by_the_association_measure_the_evidence_names(
    kept_is_number: bool,
) -> None:
    # Some 200 rows a level, so no level is pooled for the models.
    rng = np.random.default_rng(6)
    site = rng.integers(0, 4, 802)
    region = np.where(rng.random(802) < 0.03, rng.integers(0, 4, 802), site)
    left_out = pd.Categorical.from_codes(region, list("WXYZ"))
    kept = pd.Categorical.from_codes(site, list("ABCD"))
    if kept_is_number:
        kept = np.array([-3.0, 1.0, 4.0, 9.0])[site] + 0.1 * rng.normal(size=802)
    rows = _rows_of({"kept": kept, "left_out": left_out}, site + rng.normal(size=802))
    training = {"kept": pd.Series(kept[:-2], name="kept"),
                "left_out": pd.Series(left_out[:-2], name="left_out")}
    expected = associations.association_matrix(training, SEED, None).iloc[0]

    record = _record(rows, ["kept"], associated={"kept", "left_out"})

    assert [row.predictor for row in record.rows] == ["kept", "left_out"]
    row = _by_name(record)["left_out"]
    assert row.kind == "redundant"
    assert row.partner == "kept"
    assert row.correlation_measure == expected["measure"]
    assert row.correlation == pytest.approx(expected["estimate"])
    assert expected["measure"] in row.evidence


def test_an_interaction_only_pair_is_found_among_eight_with_its_partner() -> None:
    rows = _pair_beside_noise()

    # The pick's list reads neither of the pair.
    record = _record(rows, ["noise_0"], associated={"noise_0"})

    found = _by_name(record)
    training = {name: _quartiles_of(values[:-HELD_OUT])
                for name, values in rows.predictors.items()}
    target = _quartiles_of(rows.values[:-HELD_OUT])
    pair = training["left"] * 4 + training["right"]
    information = (mutual_info_score(pair, target) - mutual_info_score(training["left"], target)
                   - mutual_info_score(training["right"], target))
    for name, partner in [("left", "right"), ("right", "left")]:
        row = found[name]
        assert row.kind == "interaction-only"
        assert row.partner == partner
        assert row.interaction_information == pytest.approx(information, abs=1e-9)
        assert row.adjusted_p_value <= 0.05
        assert partner in row.evidence
        assert "interaction information" in row.evidence


def test_noise_beside_a_real_pair_is_called_an_interaction_no_more_than_measured() -> None:
    """Research 27 measured 0.044 of the noise Predictors left out."""
    samples, noise_each = 60, 5
    found = 0
    for seed in range(samples):
        record = _record(_pair_beside_noise(size=160, seed=seed), ["noise_0"],
                         associated={"noise_0"})
        kinds = [row.kind for row in record.rows
                 if row.predictor.startswith("noise_") and not row.in_pick]
        assert set(kinds) <= {"noise", "interaction-only"}
        found += kinds.count("interaction-only")
    low, _ = proportion_confint(found, samples * noise_each, method="wilson")
    assert low <= 0.044


def test_the_interaction_information_is_given_beside_the_largest_the_target_allows() -> None:
    record = _record(_pair_beside_noise(), ["noise_0"], associated={"noise_0"})

    # Four bins of equal count hold log 4.
    assert record.most_information == pytest.approx(math.log(4))
    for name in ("left", "noise_1"):
        assert "largest possible for this Target is 1.386" in _by_name(record)[name].evidence


def test_the_interaction_information_is_right_beside_many_bins_and_classes() -> None:
    """More cells than a one-byte number counts, though each column's own bins fit in one."""
    rng = np.random.default_rng(7)
    size = 2_402
    site, kind = rng.integers(0, 12, size), rng.integers(0, 8, size)
    target = (site + kind) % 9
    rows = _rows_of({"site": pd.Categorical.from_codes(site, list("ABCDEFGHIJKL")),
                     "kind": pd.Categorical.from_codes(kind, list("abcdefgh"))}
                    | _noise(rng, size, 6),
                    pd.Categorical.from_codes(target, list("123456789")), "categorical")

    row = _by_name(_record(rows, ["noise_0"]))["site"]

    # The models' own codes, in case they pool a level.
    site, kind = (rows.predictors[name][:-HELD_OUT].astype(int) for name in ("site", "kind"))
    target = rows.values[:-HELD_OUT]
    assert row.partner == "kind"
    assert row.interaction_information == pytest.approx(
        mutual_info_score(site * 8 + kind, target) - mutual_info_score(site, target)
        - mutual_info_score(kind, target), abs=1e-9)


def test_the_size_of_a_block_of_counts_moves_no_number(monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(4)
    site = pd.Categorical.from_codes(rng.integers(0, 6, 602), list("ABCDEF"))
    rows = _rows_of({"site": site} | _noise(rng, 602, 4), rng.normal(size=602))
    whole = _record(rows, ["noise_0"])

    # One copy at a time.
    monkeypatch.setattr(predictor_record, "_COUNT_BYTES", 1)

    assert _record(rows, ["noise_0"]) == whole


def test_a_pair_of_categories_is_interaction_only_for_a_target_of_classes() -> None:
    rng = np.random.default_rng(4)
    left, right = rng.integers(0, 2, (2, 402))
    target = pd.Categorical.from_codes((left + right) % 2, ["bad", "good"])
    rows = _rows_of({"left": pd.Categorical.from_codes(left, ["a", "b"]),
                     "right": pd.Categorical.from_codes(right, ["c", "d"])}
                    | _noise(rng, 402, 5), target, "categorical")

    found = _by_name(_record(rows, ["noise_0"], associated={"noise_0"}))

    assert (found["left"].kind, found["left"].partner) == ("interaction-only", "right")
    assert (found["right"].kind, found["right"].partner) == ("interaction-only", "left")


def test_the_interaction_tests_are_one_family_with_enough_copies_for_one_discovery() -> None:
    record = _record(_pair_beside_noise(), ["noise_0"], associated={"noise_0"})

    tested = [row for row in record.rows if row.p_value is not None]
    p_values = [row.p_value for row in tested]
    assert len(tested) >= 7
    assert record.copies == copies_for_family(len(tested))
    assert [row.adjusted_p_value for row in tested] == pytest.approx(
        intervals.benjamini_hochberg_adjusted(p_values))
    assert min(p_values) == pytest.approx(1 / (record.copies + 1))


def test_noise_is_noise() -> None:
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"}))["noise_0"]

    assert row.kind == "noise"
    assert row.partner is None
    assert row.adjusted_p_value > 0.05
    assert row.evidence


def test_a_predictor_a_model_relied_on_is_not_noise() -> None:
    reliance = [_fit({"lead": (0.3, 0.1, 0.5)}),
                _fit({"lead": (0.3, 0.1, 0.5), "noise_0": (0.2, 0.1, 0.3)}, model="forest")]

    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=reliance))["noise_0"]

    assert row.kind == "uncertain"
    assert "forest" in row.evidence


def test_a_predictor_whose_addition_alone_improved_validation_is_not_noise() -> None:
    rows = _lead_and_noise()

    def row_with(before: list[str], after: list[str], **asked: object
                 ) -> predictor_record.PredictorRow:
        record = _record(rows, ["lead"], associated={"lead"},
                         comparisons=[_compared(before, after, **asked)])
        return _by_name(record)["noise_0"]

    added = row_with(["lead"], ["lead", "noise_0"])
    assert added.kind == "uncertain"
    assert "improved the Validation score" in added.evidence
    removed = row_with(["lead", "noise_0"], ["lead"], gain=-0.4, interval=(-0.6, -0.2))
    assert removed.kind == "uncertain"
    # A gain left open, or one shared with another Predictor, isn't shown to be its own.
    assert row_with(["lead"], ["lead", "noise_0"], interval=(-0.1, 0.9)).kind == "noise"
    assert row_with(["lead"], ["lead", "noise_0", "noise_1"]).kind == "noise"


def test_noise_says_that_no_relation_was_found_and_what_an_open_interval_leaves() -> None:
    def evidence_with(fall: tuple[float, float, float]) -> str:
        row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                               reliance=[_fit({"noise_0": fall}, model="forest")]))["noise_0"]
        assert row.kind == "noise"
        assert "No relation was found" in row.evidence
        assert "doesn't mean there is none" in row.evidence
        assert "no fitted model was shown to rely on it" in row.evidence
        return row.evidence

    assert "forest" in evidence_with((0.0, -0.1, 0.1))
    assert "forest" not in evidence_with((-0.2, -0.3, -0.1))


def test_a_relation_on_its_own_is_told_with_its_p_and_what_is_uncertain() -> None:
    row = _by_name(_record(_lead_and_noise(), ["noise_1"], associated={"lead"}))["lead"]

    assert row.kind == "uncertain"
    assert "showed a relation to the Target on its own" in row.evidence
    assert "adjusted p = 0.001" in row.evidence
    assert "why the chosen list does without it is uncertain" in row.evidence


@pytest.mark.parametrize("in_units", [False, True])
def test_on_noise_any_interaction_is_found_at_most_at_the_stated_rate(in_units: bool) -> None:
    """In Units, every column repeats within its Unit: shuffling single rows would find an
    interaction nearly every time."""
    samples = 40
    found = 0
    for seed in range(samples):
        rng = np.random.default_rng(1_000 + seed)
        count, rows_each = (41, 4) if in_units else (162, 1)
        unit = np.repeat(np.arange(count), rows_each)
        predictors = {name: values[unit] for name, values in _noise(rng, count, 4).items()}
        rows = _rows_of(predictors, rng.normal(size=count)[unit],
                        units=unit if in_units else None, seed=seed)
        record = _record(rows, [], reliance=[_fit({"noise_0": (0.0, -0.1, 0.1)})])
        found += any(row.kind == "interaction-only" for row in record.rows)
    low, _ = proportion_confint(found, samples, method="wilson")
    assert low <= 0.05


# What is missing is never noise


@pytest.mark.parametrize("missing", ["grid", "mutual_information", "both", "no row",
                                     "no p-value", "importance", "no fitted model"])
def test_a_missing_measurement_is_said_and_never_makes_a_class_of_noise(missing: str) -> None:
    rows = _lead_and_noise()
    offered = rows.predictor_sets["full"]
    grid = _screen("grid", offered, {"lead"})
    asked = {
        "grid": {"grid": None},
        "mutual_information": {"mutual_information": None},
        "both": {"grid": None, "mutual_information": None},
        "no row": {"grid": dataclasses.replace(
            grid, evidence=grid.evidence[grid.evidence["predictor"] != "noise_0"])},
        # The grid's screen gives a Predictor its tests couldn't read no adjusted p-value.
        "no p-value": {"grid": dataclasses.replace(grid, evidence=grid.evidence.assign(
            **{"adjusted p-value": grid.evidence["adjusted p-value"].where(
                grid.evidence["predictor"] != "noise_0")}))},
        "importance": {"reliance": [predictor_record.ModelReliance(
            model="forest", predictors=tuple(offered), importances=None)]},
        "no fitted model": {"reliance": []},
    }[missing]

    row = _by_name(_record(rows, ["lead"], associated={"lead"}, **asked))["noise_0"]

    assert row.kind == "uncertain"
    assert "unavailable" in row.evidence


def test_one_screen_that_found_a_relation_is_enough_for_redundant() -> None:
    rng = np.random.default_rng(12)
    lead = rng.normal(size=202)
    rows = _rows_of({"lead": lead, "copy": lead + 0.1 * rng.normal(size=202)}, lead)

    row = _by_name(_record(rows, ["lead"], associated={"lead", "copy"},
                           mutual_information=None))["copy"]

    assert row.kind == "redundant"


# The interaction test's shuffles and Units


def test_the_record_says_whether_rows_or_whole_units_were_shuffled() -> None:
    rng = np.random.default_rng(2)
    predictors, target = _noise(rng, 202, 3), rng.normal(size=202)

    single = _record(_rows_of(predictors, target), ["noise_0"])
    whole = _record(_rows_of(predictors, target, units=np.arange(202) // 5), ["noise_0"])

    assert "Unit" not in single.shuffle
    assert "row" in single.shuffle
    assert "whole Units" in whole.shuffle


def test_units_that_cannot_trade_places_leave_the_interaction_unavailable() -> None:
    # No two Units have as many rows, and no Predictor varies inside one.
    unit = np.repeat(np.arange(20), np.arange(1, 21))
    unit = np.concatenate([unit, [20, 21]])
    rng = np.random.default_rng(9)
    predictors = {name: values[unit] for name, values in _noise(rng, 22, 3).items()}

    record = _record(_rows_of(predictors, rng.normal(size=22)[unit], units=unit), ["noise_0"])

    for row in record.rows[1:]:
        assert row.p_value is None
        assert row.kind == "uncertain"
        assert "unavailable" in row.evidence
        assert "Unit" in row.evidence


@pytest.mark.parametrize(("in_units", "read"), [(False, 100), (True, 98)])
def test_more_rows_than_the_test_reads_are_a_stated_sample_of_whole_units(
    in_units: bool, read: int, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(predictor_record, "INTERACTION_ROWS", 100)
    rng = np.random.default_rng(2)
    # Units of seven rows: 14 of them are the most that fit in 100.
    units = np.arange(352) // 7 if in_units else None
    rows = _rows_of(_noise(rng, 352, 3), rng.normal(size=352), units=units)

    record = _record(rows, ["noise_0"])

    said = f"a sample of {read} of the 350 Training rows"
    assert said in record.shuffle
    assert ("whole Units kept together" in record.shuffle) == in_units
    assert said in _by_name(record)["noise_1"].evidence
    assert _record(rows, ["noise_0"]) == record


def test_a_unit_that_does_not_fit_the_sample_is_passed_over(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(predictor_record, "INTERACTION_ROWS", 100)
    rng = np.random.default_rng(2)
    # Two Units of 95 rows beside ten of 2: whichever is drawn first, one of the 95 and two of
    # the 2 fit, or all ten of the 2.
    unit = np.concatenate([np.repeat([0, 1], 95), np.repeat(np.arange(2, 12), 2), [12, 13]])

    def rows_read(seed: int) -> int:
        rows = _rows_of(_noise(rng, len(unit), 3), rng.normal(size=len(unit)), units=unit,
                        seed=seed)
        said = re.search(r"a sample of (\d+) of the 210", _record(rows, ["noise_0"]).shuffle)
        return int(said.group(1))

    read = {rows_read(seed) for seed in range(12)}

    # Stopping at the first that doesn't fit would read anything from 2 rows up.
    assert read <= {20, 99}
    assert 99 in read


def test_an_uncertain_predictor_says_the_interaction_found_and_the_sample_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(predictor_record, "INTERACTION_ROWS", 300)
    said = "a sample of 300 of the 400 Training rows"
    rows = _pair_beside_noise()

    left = _by_name(_record(rows, ["noise_0"], associated={"noise_0"}, grid=None))["left"]

    assert left.kind == "uncertain"
    assert left.adjusted_p_value <= 0.05
    assert "Together with the Predictor right" in left.evidence
    assert "interaction information" in left.evidence
    assert "the result of the test grid" in left.evidence
    assert said in left.evidence
    # One whose test found nothing, but which a model relied on, rests on the sample too.
    relied = _by_name(_record(rows, ["noise_0"], associated={"noise_0"},
                              reliance=[_fit({"noise_1": (0.3, 0.1, 0.5)})]))["noise_1"]
    assert relied.kind == "uncertain"
    assert "Together with" not in relied.evidence
    assert said in relied.evidence


def test_units_too_large_for_the_sample_leave_the_interaction_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(predictor_record, "INTERACTION_ROWS", 5)
    rng = np.random.default_rng(2)
    rows = _rows_of(_noise(rng, 202, 3), rng.normal(size=202), units=np.arange(202) // 10)

    row = _by_name(_record(rows, ["noise_0"]))["noise_1"]

    assert row.kind == "uncertain"
    assert "every Unit has more than the 5 Training rows" in row.evidence


def test_a_seeded_run_repeats_exactly_and_reads_only_the_training_rows() -> None:
    rows = _pair_beside_noise()
    record = _record(rows, ["noise_0"], associated={"noise_0"})
    assert _record(_pair_beside_noise(), ["noise_0"], associated={"noise_0"}) == record

    held_out = rows.part != suite_models.TRAINING
    changed = {name: np.where(held_out, 1e6, values)
               for name, values in rows.predictors.items()}
    elsewhere = dataclasses.replace(rows, predictors=changed,
                                    values=np.where(held_out, -1e6, rows.values))
    assert _record(elsewhere, ["noise_0"], associated={"noise_0"}) == record


# The three questions, answered apart


def test_the_association_is_the_predictors_own_and_covers_the_whole_target() -> None:
    found = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"}))

    for name in ("lead", "noise_0"):
        assert "whole Target" in found[name].association
    assert found["lead"].association != found["noise_0"].association
    missing = _by_name(_record(_lead_and_noise(), ["lead"], grid=None,
                               mutual_information=None))
    assert "unavailable" in missing["lead"].association


def test_a_predictor_that_alone_changed_has_its_own_contribution() -> None:
    rows = _lead_and_noise()

    def contribution(before: list[str], after: list[str], **asked: object) -> str:
        record = _record(rows, ["lead"], associated={"lead"},
                         comparisons=[_compared(before, after, **asked)])
        return _by_name(record)["lead"].contribution

    added = contribution(["noise_0"], ["noise_0", "lead"])
    assert "0.4" in added
    assert "isolated" not in added
    assert "whole Target" in added
    # Taking it out for a loss of 0.4 says the same as putting it in for a gain of 0.4.
    assert contribution(["noise_0", "lead"], ["noise_0"], gain=-0.4,
                        interval=(-0.6, -0.2)) == added
    # An interval that holds 0 is another answer.
    unsure = contribution(["noise_0"], ["noise_0", "lead"], interval=(-0.1, 0.9))
    assert re.sub(r"[-\u2212\d.]+", "", unsure) != re.sub(r"[-\u2212\d.]+", "", added)
    in_class = contribution(["noise_0"], ["noise_0", "lead"], covers="scrap")
    assert "scrap" in in_class
    assert "whole Target" not in in_class


def test_a_list_that_changed_whole_gives_no_member_the_gain() -> None:
    rows = _lead_and_noise()
    whole = _compared(["noise_1"], ["lead", "noise_0"])

    found = _by_name(_record(rows, ["lead"], associated={"lead"}, comparisons=[whole]))

    for name in ("lead", "noise_0"):
        assert "not isolated" in found[name].contribution
        assert "list" in found[name].contribution
        # The Report gives the comparison's numbers once, above the table (0.5 ticket 89).
        assert "cycle 1, ols: relief compared with full" in found[name].contribution
        assert "0.4" not in found[name].contribution
    # With no comparison there is nothing to read, and the row says so.
    nothing = _by_name(_record(rows, ["lead"], associated={"lead"}))
    assert "unavailable" in nothing["lead"].contribution


def test_each_fitted_model_says_whether_it_relied_on_the_predictor() -> None:
    clear = (0.3, 0.1, 0.5)
    reliance = [
        _fit({"lead": clear, "noise_0": clear}, model="relies"),
        _fit({"lead": clear, "noise_0": (0.1, -0.1, 0.3)}, model="open"),
        _fit({"lead": clear, "noise_0": (0.0, 0.0, 0.0)}, model="ignores"),
        _fit({"lead": clear}, model="without"),
        predictor_record.ModelReliance(model="unmeasured", predictors=("lead", "noise_0"),
                                       importances=None),
        # A drop with no interval leaves the question open for want of a measurement.
        _fit({"lead": clear, "noise_0": (0.3, math.nan, math.nan)}, model="no interval"),
        _fit({"lead": clear, "noise_0": clear}, model="one class", covers="scrap"),
    ]

    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=reliance))["noise_0"]

    assert [(reading.model, reading.state) for reading in row.reliance] == [
        ("relies", "relied on"), ("open", "uncertain"), ("ignores", "not relied on"),
        ("without", "not used"), ("unmeasured", "not measured"),
        ("no interval", "not measured"), ("one class", "relied on")]
    assert [reading.covers for reading in row.reliance] == [None] * 6 + ["scrap"]
    for reading in row.reliance:
        assert reading.model in reading.sentence
        assert (reading.covers or "whole Target") in reading.sentence
    # Each state is said in its own words.
    said = {reading.sentence.replace(reading.model, "") for reading in row.reliance[:5]}
    assert len(said) == 5


def test_a_fall_that_is_only_rounding_is_0_and_not_relied_on() -> None:
    # A coefficient of exactly 0: shuffling its Predictor moves the score by rounding alone.
    def read(fall: tuple[float, float, float]) -> predictor_record.RelianceReading:
        return _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"}, reliance=[
            _fit({"lead": (0.3, 0.1, 0.5), "noise_0": fall})]))["noise_0"].reliance[0]

    exact, rounding = read((0.0, 0.0, 0.0)), read((0.0, -2.8e-14, 1.4e-14))
    assert exact.state == "not relied on"
    assert (rounding.state, rounding.sentence) == (exact.state, exact.sentence)
    assert read((2e-15, 1e-15, 3e-15)).state == "not relied on"
    # A small fall that isn't rounding is still open.
    assert read((0.0, -2e-6, 2e-6)).state == "uncertain"


def test_an_omitted_measurement_is_told_from_one_with_no_interval() -> None:
    omitted = predictor_record.ModelReliance(model="forest", predictors=("lead", "noise_0"),
                                             importances=None)
    blank = _fit({"lead": (0.3, 0.1, 0.5), "noise_0": (0.3, math.nan, math.nan)},
                 model="forest")

    said = []
    for fit in (omitted, blank):
        row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                               reliance=[fit]))["noise_0"]
        assert row.reliance[0].state == "not measured"
        assert row.kind == "uncertain", "never noise for want of a measurement"
        said.append(row.reliance[0].sentence)

    assert "interval" not in said[0], "nothing was measured"
    assert "interval" in said[1], "measured, but with no interval"


def test_a_fall_measured_only_with_its_cluster_is_not_the_predictors_own() -> None:
    table = pd.concat([_importances({"lead": (0.3, 0.1, 0.5), "noise_0": (0.0, -0.1, 0.1)}),
                       pd.DataFrame({"predictors": [["lead", "noise_0"]], "importance": [0.6],
                                     "interval_low": [0.4], "interval_high": [0.8]})],
                      ignore_index=True)
    fit = predictor_record.ModelReliance(model="ols (full)", predictors=("lead", "noise_0"),
                                         importances=table)

    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=[fit]))["noise_0"]

    assert row.reliance[0].state == "uncertain"


def test_a_fall_shared_with_a_cluster_is_never_noise() -> None:
    joint = pd.DataFrame({"predictors": [["noise_0", "noise_1"]], "importance": [0.6],
                          "interval_low": [0.4], "interval_high": [0.8]})
    alone = _importances({"noise_0": (0.0, -0.1, 0.1), "noise_1": (0.0, -0.1, 0.1)})
    fit = predictor_record.ModelReliance(model="forest", predictors=("noise_0", "noise_1"),
                                         importances=pd.concat([alone, joint],
                                                               ignore_index=True))

    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=[fit]))["noise_0"]

    assert row.kind == "uncertain"
    assert "forest" in row.evidence
    assert "not isolated" in row.evidence


def test_no_sentence_uses_a_banned_phrase() -> None:
    record = _record(_pair_beside_noise(), ["noise_0"], associated={"noise_0", "noise_1"},
                     comparisons=[_compared(["noise_1"], ["noise_0"])])

    said = [record.shuffle]
    for row in record.rows:
        said += [row.evidence, row.association, row.contribution]
        said += [reading.sentence for reading in row.reliance]
    assert banned_phrases_in(" ".join(said), is_effects=False, inside_conditional=False) == []


# The Statistics guide


@pytest.mark.parametrize("entry", ["interaction-information", "redundant-predictor"])
def test_each_class_with_a_partner_has_a_guide_entry(entry: str) -> None:
    (section,) = entries_of([entry])
    assert section.endswith("</section>")


# Its cost


def _job(size: int, width: int, *, in_units: bool = False
         ) -> Callable[[], predictor_record.PredictorRecord]:
    """The record of `width` Predictors of noise on `size` Training rows, made beforehand, ten
    of them to a Unit where they are `in_units`."""
    rng = np.random.default_rng(17)
    units = np.arange(size + HELD_OUT) // 10 if in_units else None
    rows = _rows_of(_noise(rng, size + HELD_OUT, width), rng.normal(size=size + HELD_OUT),
                    units=units)
    return lambda: _record(rows, ["noise_0"])


def _related_job(size: int, chosen: int) -> Callable[[], predictor_record.PredictorRecord]:
    """The record of a chosen list of `chosen` Predictors beside four left out that relate to
    the Target on their own, so each is compared with every Predictor chosen."""
    rng = np.random.default_rng(17)
    rows = _rows_of(_noise(rng, size + HELD_OUT, chosen + 4), rng.normal(size=size + HELD_OUT))
    offered = rows.predictor_sets["full"]
    return lambda: _record(rows, offered[4:], associated=set(offered))


@pytest.mark.scaling
def test_the_search_for_a_near_copy_grows_no_faster_than_the_chosen_list() -> None:
    size, chosen = ROWS[0], (8, 16)
    check_time_scales(partial(_related_job, size), chosen)
    # Each Predictor chosen is one column of 8-byte numbers, held once, with the test's bins.
    check_peak_grows_at_most(partial(_related_job, size), chosen, 2 * 8 * size)


@pytest.mark.scaling
@pytest.mark.parametrize("in_units", [False, True])
def test_the_records_time_grows_no_faster_than_the_rows_the_interaction_test_reads(
    in_units: bool,
) -> None:
    """Up to `INTERACTION_ROWS` every row more is read; past it, the test below."""
    most = predictor_record.INTERACTION_ROWS
    check_time_scales(partial(_job, width=4, in_units=in_units), (most // 2, most))


@pytest.mark.scaling
@pytest.mark.parametrize("in_units", [False, True])
def test_the_records_time_and_peak_grow_no_faster_than_its_rows(in_units: bool) -> None:
    def at_rows(size: int) -> Callable[[], predictor_record.PredictorRecord]:
        return _job(size, 4, in_units=in_units)

    check_time_scales(at_rows, ROWS)
    check_peak_grows_at_most(at_rows, ROWS, 4 * COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_the_records_time_grows_with_its_pairs_and_copies_and_its_peak_with_neither() -> None:
    """Every pair of Predictors is read for every copy, and a larger family draws more copies,
    so doubling the Predictors multiplies the work by more than two. The time may grow by the
    work's growth, with the room a doubling has. The tables of every pair and copy held at once
    would take some 40 MB at the larger width."""
    size, widths = 2_000, (8, 16)

    def at_width(width: int) -> Callable[[], predictor_record.PredictorRecord]:
        return _job(size, width)

    work, seconds = [], []
    for width in widths:
        job = at_width(width)
        timings = []
        for _ in range(TIMINGS):
            started = time.perf_counter()
            record = job()
            timings.append(time.perf_counter() - started)
        tested = sum(row.p_value is not None for row in record.rows)
        work.append(tested * (width - 1) * record.copies)
        seconds.append(min(timings))
    growth, limit = seconds[1] / seconds[0], work[1] / work[0] * allowed_growth() / 2
    print(f"Runtime growth: {widths[0]} to {widths[1]} Predictors: {growth:.2f}x "
          f"(test bound {limit:.2f}x, the work {work[1] / work[0]:.2f}x)")
    assert growth <= limit
    # A Predictor more brings 20 copies more of its rows: values, order, pair and spare.
    check_peak_grows_at_most(at_width, widths, 20 * size * 4 * 8)


# The beginner readers' stops (0.5 build ticket 66)


ADDED_ALONE = {"before": ["lead"], "after": ["lead", "noise_0"]}


def test_an_uncertain_row_says_what_is_uncertain_and_never_that_nothing_is_known() -> None:
    # 76's reader, stop 1, with the size and interval of what was found.
    relied = [_fit({"lead": (0.3, 0.1, 0.5), "noise_0": (0.25, 0.05, 0.45)})]
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=relied))["noise_0"]
    assert row.kind == "uncertain"
    assert "Whether it tells anything about the Target is uncertain" not in row.evidence
    for told in ("0.25", "0.05", "0.45", "noise"):
        assert told in row.evidence, (told, row.evidence)


def test_a_predictor_that_helped_alone_has_its_gain_in_the_evidence() -> None:
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           comparisons=[_compared(**ADDED_ALONE)]))["noise_0"]
    assert row.kind == "uncertain"
    for told in ("0.4", "0.2", "0.6"):
        assert told in row.evidence, (told, row.evidence)


def test_a_row_says_a_gain_and_a_model_s_reliance_can_differ() -> None:
    # Stop 2: adding it helped, but the fitted model didn't lean on it.
    unmoved = [_fit({"lead": (0.3, 0.1, 0.5), "noise_0": (-0.1, -0.2, -0.05)})]
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"}, reliance=unmoved,
                           comparisons=[_compared(**ADDED_ALONE)]))["noise_0"]
    assert row.reliance[0].state == "not relied on"
    assert re.search(r"\b(?:differ|disagree)\b", row.evidence), row.evidence


def test_noise_says_why_a_gain_shared_with_other_predictors_does_not_count() -> None:
    # Stop 3.
    shared = _compared(["lead"], ["lead", "noise_0", "noise_1"])
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           comparisons=[shared]))["noise_0"]
    assert row.kind == "noise"
    assert re.search(r"\bgain\b", row.evidence), row.evidence


def test_a_shared_comparison_says_not_isolated_before_any_number() -> None:
    # 53's reader, stop 1, the costliest: a useful Predictor read as harmful.
    whole = _compared(["noise_1"], ["lead", "noise_0"], gain=-0.4, interval=(-0.6, -0.2))
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           comparisons=[whole]))["lead"]
    before = row.contribution.partition("not isolated")
    assert before[1], row.contribution
    assert not re.search(r"\d|\bworse\b", before[0]), row.contribution


# 66's own reader's stops (0.5 build ticket 89)


def test_a_missing_grid_result_says_why() -> None:
    rows = _lead_and_noise()
    offered = rows.predictor_sets["full"]
    untested = dataclasses.replace(
        _screen("grid", offered, {"lead"}),
        evidence=_screen("grid", offered, {"lead"}).evidence.query("predictor != 'noise_0'"))
    reasons = {
        "made after the test grid ran": {"grid": untested, "made_after_grid": {"noise_0"}},
        "gave no p-value": {"grid": untested},
        "didn't make it for this Target": {"grid": None},
    }
    for reason, asked in reasons.items():
        row = _by_name(_record(rows, ["lead"], associated={"lead"}, **asked))["noise_0"]
        assert row.kind == "uncertain"
        for said in (row.evidence, row.association):
            assert [other for other in reasons if other in said] == [reason], said


def test_a_row_whose_screens_ran_is_not_said_to_be_too_little_measured() -> None:
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=[]))["noise_0"]
    assert row.kind == "uncertain"
    assert "Too little was measured" not in row.evidence
    assert "No check that ran showed a relation" in row.evidence
    assert "no model was kept to measure" in row.evidence


def test_a_shared_fall_is_not_said_to_show_which_predictor_a_model_leaned_on() -> None:
    joint = pd.DataFrame({"predictors": [["noise_0", "noise_1"]], "importance": [0.6],
                          "interval_low": [0.4], "interval_high": [0.8]})
    alone = _importances({"noise_0": (0.0, -0.1, 0.1), "noise_1": (0.0, -0.1, 0.1)})
    fit = predictor_record.ModelReliance(model="forest", predictors=("noise_0", "noise_1"),
                                         importances=pd.concat([alone, joint]))
    row = _by_name(_record(_lead_and_noise(), ["lead"], associated={"lead"},
                           reliance=[fit]))["noise_0"]
    assert "suggests" in row.evidence
