"""The four Predictor screens, `eda_helper/screens.py`: the grid's own tests, mutual
information, ReliefF and stability selection, each read once on a Target's Training rows.

Each test goes through the module's public seam: `grid(rows, ranking)`,
`mutual_information(rows)`, `relief(rows)` and `stability(rows)`, where `rows` is the
`suite_models.ModelRows` the Target's models read (its seed, Units, fills and pooled levels
among them) and `ranking` the grid's own `table:tests-ranked`. Each gives a frozen `Screen`:
`name`; `kept`, the survivors in the full list's order, before VIF pruning; `pruned`, those
after it; and `evidence`, one row per Predictor with its `predictor`, whether it was `kept`,
and what the screen measured (`score`, `p-value`, `adjusted p-value` or `selection share`)."""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
from scaling import COLUMN_COPIES_BYTES, ROWS, check_peak_grows_at_most, check_time_scales
from sklearn.metrics import mutual_info_score
from statsmodels.stats.proportion import proportion_confint

from eda_helper import collinearity, intervals, screens, suite_models, suite_tests
from eda_helper.guide import entries_of

SEED = 41
PARTS = ["training", "validation", "confirmation"]
SHUFFLED = {"mutual_information": screens.mutual_information, "relief": screens.relief}
MEASURED = SHUFFLED | {"stability": screens.stability}
# The most bytes a screen's peak may grow for each Training row more, on four Predictors.
BYTES_A_ROW = 4 * COLUMN_COPIES_BYTES


def _rows_of(predictors: dict[str, object], target: np.ndarray | pd.Categorical,
             target_type: str = "numeric",
             *, training: int | None = None, units: np.ndarray | None = None,
             seed: int = SEED, fills: dict[str, str] | None = None) -> suite_models.ModelRows:
    """The rows a Target's models read: the first `training` rows Training (every row but the
    last two by default), the rest half Validation, half Confirmation."""
    size = len(target)
    if training is None:
        training = size - 2
    codes = np.zeros(size, dtype=np.int8)
    codes[training:] = 1 + (np.arange(size - training) % 2)
    values = pd.Series(target, name="target")
    if target_type == "boolean":
        values = pd.Series(pd.Categorical(target, categories=[False, True]), name="target")
    columns = {name: pd.Series(column, name=name) for name, column in predictors.items()}
    columns |= {"target": values, "part": pd.Series(pd.Categorical.from_codes(codes, PARTS))}
    unit_key = None
    if units is not None:
        unit_key = "unit"
        columns["unit"] = pd.Series(units, name="unit")
    return suite_models.model_rows_of(columns, "target", target_type,
                                      {"full": list(predictors)}, unit_key=unit_key,
                                      seed=seed, level=0.95, fills=fills)


def _noise(rng: np.random.Generator, size: int, count: int = 8) -> dict[str, np.ndarray]:
    return {f"noise_{number}": rng.normal(size=size) for number in range(count)}


def _category(codes: np.ndarray, levels: str) -> pd.Categorical:
    return pd.Categorical.from_codes(codes, list(levels))


def _planted(target_type: str, size: int = 800, seed: int = 7, **asked: object
             ) -> suite_models.ModelRows:
    """A number and a 4-level category that move the Target, beside 20 numbers of noise.
    With few numbers beside it a category is out of ReliefF's sight: every nearest neighbour
    is of its own level."""
    rng = np.random.default_rng(seed)
    line, site = rng.normal(size=size), rng.integers(0, 4, size)
    signal = 1.2 * line + np.array([-1.5, -0.5, 0.5, 1.5])[site]
    target = signal + 0.6 * rng.normal(size=size)
    if target_type == "boolean":
        target = target > 0
    if target_type == "categorical":
        target = _category(np.digitize(target, [-1, 1]), "ABC")
    predictors = {"line": line, "site": _category(site, "PQRS"),
                  **_noise(rng, size, 20)}
    return _rows_of(predictors, target, target_type, **asked)


def _ranking(adjusted: dict[str, float]) -> pd.DataFrame:
    """The grid's ranked table as a screen reads it, in another order than the full list."""
    return pd.DataFrame({"predictor": list(adjusted), "adjusted p-value": adjusted.values()}
                        ).iloc[::-1].reset_index(drop=True)


def _evidence_of(screen: screens.Screen, column: str) -> dict[str, float]:
    return dict(zip(screen.evidence["predictor"], screen.evidence[column], strict=True))


# A planted relation is kept


@pytest.mark.parametrize("target_type", ["numeric", "boolean", "categorical"])
@pytest.mark.parametrize("name", MEASURED)
def test_a_planted_number_and_category_are_kept_whole(name: str, target_type: str) -> None:
    rows = _planted(target_type)

    screen = MEASURED[name](rows)

    assert screen.name == name
    assert {"line", "site"} <= set(screen.kept)
    # A category is one Predictor, never its one-hot columns.
    assert screen.evidence["predictor"].to_list() == rows.predictor_sets["full"]
    assert screen.evidence["kept"].to_list() == [
        predictor in screen.kept for predictor in screen.evidence["predictor"]]


def test_the_grids_screen_reads_the_grids_own_tests_and_makes_none() -> None:
    # The table contradicts the data, so only a screen that reads it can give this list.
    rows = _planted("numeric")
    adjusted = dict.fromkeys(rows.predictor_sets["full"], 0.8) | {
        "line": 0.051, "site": float("nan"), "noise_0": 0.05, "noise_3": 0.001}

    screen = screens.grid(rows, _ranking(adjusted))

    assert screen.name == "grid"
    assert list(screen.kept) == ["noise_0", "noise_3"]
    evidence = _evidence_of(screen, "adjusted p-value")
    assert list(evidence) == rows.predictor_sets["full"]
    assert evidence == pytest.approx(adjusted, nan_ok=True)


@pytest.mark.parametrize("name", SHUFFLED)
def test_an_interaction_only_pair_alone_is_kept(name: str) -> None:
    # Each of the pair moves the Target's mean by under 2% of its spread: only together, or
    # through the Target's spread, do they show.
    rng = np.random.default_rng(3)
    predictors = {f"x{number}": rng.normal(size=2_002) for number in range(4)}
    target = (2 * np.sin(3 * predictors["x0"]) * np.cos(3 * predictors["x1"])
              + 0.1 * rng.normal(size=2_002))

    screen = SHUFFLED[name](_rows_of(predictors, target))

    assert {"x0", "x1"} <= set(screen.kept)


# What each measures


@pytest.mark.parametrize("name", SHUFFLED)
def test_the_shuffled_screens_judge_their_ps_as_one_family(name: str) -> None:
    screen = SHUFFLED[name](_planted("numeric"))
    p_values = screen.evidence["p-value"].to_list()

    adjusted = screen.evidence["adjusted p-value"].to_list()
    assert adjusted == pytest.approx(intervals.benjamini_hochberg_adjusted(p_values))
    assert screen.evidence["kept"].to_list() == [value <= 0.05 for value in adjusted]
    # A relation no copy matches has the smallest p the copies allow.
    copies = {"mutual_information": 1_999, "relief": 999}[name]
    assert min(p_values) == pytest.approx(1 / (copies + 1))


def test_mutual_information_reads_ten_equal_count_bins_or_a_predictors_own_values() -> None:
    rng = np.random.default_rng(5)
    number = rng.normal(size=1_002)
    few, site = rng.integers(0, 5, 1_002), rng.integers(0, 3, 1_002)
    target = number + 0.3 * few + 0.4 * site + rng.normal(size=1_002) > 1
    rows = _rows_of({"number": number, "few": few.astype(float),
                     "site": _category(site, "PQR")}, target, "boolean")

    scores = _evidence_of(screens.mutual_information(rows), "score")

    bins = pd.Series(number[:1_000]).rank().sub(1).floordiv(100)
    assert scores == pytest.approx({
        "number": mutual_info_score(bins, target[:1_000]),
        "few": mutual_info_score(few[:1_000], target[:1_000]),
        "site": mutual_info_score(site[:1_000], target[:1_000])})


def test_stability_keeps_what_three_quarters_of_fifty_half_samples_chose() -> None:
    screen = screens.stability(_planted("numeric"))

    shares = screen.evidence["selection share"]
    assert shares.between(0, 1).all()
    np.testing.assert_allclose(shares * 50, np.round(shares * 50), atol=1e-9)
    assert screen.evidence["kept"].to_list() == (shares >= 0.75).to_list()


@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_stability_counts_the_fits_that_reached_their_limit(
    monkeypatch: pytest.MonkeyPatch, target_type: str,
) -> None:
    rows = _planted(target_type)
    assert screens.stability(rows).unconverged_fits == 0

    monkeypatch.setattr(screens, "MOST_ITERATIONS", 1)

    assert 0 < screens.stability(rows).unconverged_fits <= 50 * 12


# Noise is kept at the stated rate


@pytest.mark.parametrize("name", ["grid", *SHUFFLED])
def test_on_seeded_noise_targets_any_predictor_is_kept_at_most_at_the_stated_rate(
    name: str,
) -> None:
    targets = 25
    kept = 0
    for number in range(targets):
        rng = np.random.default_rng([27, number])
        predictors = _noise(rng, 202)
        target = rng.normal(size=202)
        rows = _rows_of(predictors, target)
        if name == "grid":
            columns = {column: pd.Series(values[:200], name=column)
                       for column, values in (predictors | {"target": target}).items()}
            tested = suite_tests.grid_of(columns, {"target": list(predictors)}, SEED,
                                         level=0.95)
            (ranking,) = [artifact.data for artifact in tested.artifacts
                          if artifact.id.startswith("table:tests-ranked")]
            kept += bool(screens.grid(rows, ranking).kept)
        else:
            kept += bool(SHUFFLED[name](rows).kept)
    low, _ = proportion_confint(kept, targets, alpha=0.05, method="wilson")
    assert low <= 0.05, kept


@pytest.mark.parametrize("target_type", ["numeric", "boolean", "categorical"])
def test_stability_keeps_at_most_one_noise_predictor_a_target_on_average(
    target_type: str,
) -> None:
    targets = 8
    kept = 0
    for number in range(targets):
        rng = np.random.default_rng([28, number])
        target = rng.normal(size=202)
        if target_type == "boolean":
            target = target > 0.5
        if target_type == "categorical":
            target = _category(np.digitize(target, [-0.5, 0.5]), "ABC")
        kept += len(screens.stability(_rows_of(_noise(rng, 202), target, target_type)).kept)
    assert kept <= targets


# Units move whole


@pytest.mark.parametrize(("name", "unit_count", "rows_each", "width"), [
    ("mutual_information", 40, 10, 4), ("relief", 40, 10, 4), ("stability", 20, 40, 12)])
def test_noise_that_repeats_within_a_unit_is_not_kept_for_its_repeats(
    name: str, unit_count: int, rows_each: int, width: int,
) -> None:
    # Every value is its Unit's own. Read row by row, a chance pattern over a few Units looks
    # like one over hundreds of rows, so most Targets keep a Predictor. A null shared by a bin
    # shape would also have to match how that shape lies across the Units.
    targets, keeping = 12, 0
    units = np.repeat(np.arange(unit_count + 1), rows_each)
    for number in range(targets):
        rng = np.random.default_rng([29, number])
        predictors = {column: values[units]
                      for column, values in _noise(rng, unit_count + 1, width).items()}
        rows = _rows_of(predictors, rng.normal(size=unit_count + 1)[units],
                        training=unit_count * rows_each, units=units)
        keeping += bool(MEASURED[name](rows).kept)
    low, _ = proportion_confint(keeping, targets, alpha=0.05, method="wilson")
    assert low <= 0.05, keeping


# The rows, the seed and the missing values


@pytest.mark.parametrize("name", MEASURED)
def test_a_seeded_run_repeats_exactly_and_reads_only_the_training_rows(name: str) -> None:
    rows = _planted("numeric", training=600)
    later = rows.part > 0
    values = np.where(later, 1_000.0, rows.values)
    predictors = {column: np.where(later, 0, held) for column, held in rows.predictors.items()}
    other_later_rows = dataclasses.replace(rows, values=values, predictors=predictors)

    first = MEASURED[name](rows)
    np.random.seed(1)
    again = MEASURED[name](other_later_rows)

    assert (first.kept, first.pruned) == (again.kept, again.pruned)
    pd.testing.assert_frame_equal(first.evidence, again.evidence)


@pytest.mark.parametrize("name", MEASURED)
def test_missing_values_are_read_as_the_models_read_them(name: str) -> None:
    # A category's missing values are its own level, a filled number's indicator goes where
    # its Predictor goes, and neither is a Predictor of its own.
    size = 800
    rng = np.random.default_rng(9)
    line, site = rng.normal(size=size), rng.integers(0, 3, size)
    target = line + 2.5 * (site == 2) + 0.5 * rng.normal(size=size)
    site = np.where(site == 2, -1, site)
    predictors = {"line": np.where(rng.random(size) < 0.05, np.nan, line),
                  "site": _category(site, "PQ"), **_noise(rng, size, 20)}
    predictors["noise_0"][rng.random(size) < 0.05] = np.nan
    rows = _rows_of(predictors, target, fills={"line": "median", "noise_0": "median"})
    assert "noise_0_was_missing" in rows.predictor_sets["full"]

    screen = MEASURED[name](rows)

    assert list(screen.kept[:3]) == ["line", "line_was_missing", "site"]
    assert ("noise_0" in screen.kept) == ("noise_0_was_missing" in screen.kept)
    assert screen.evidence["predictor"].to_list() == list(predictors)


# VIF pruning


@pytest.mark.parametrize("name", ["grid", *SHUFFLED])
def test_survivors_are_pruned_by_vif_and_the_list_before_is_kept(name: str) -> None:
    rng = np.random.default_rng(13)
    size = 800
    line, other = rng.normal(size=size), rng.normal(size=size)
    predictors = {"line": line, "other": other, "copy": line + 0.05 * rng.normal(size=size),
                  "unrelated": rng.normal(size=size)}
    rows = _rows_of(predictors, 1.5 * line + other + 0.5 * rng.normal(size=size))
    if name == "grid":
        screen = screens.grid(rows, _ranking({"line": 0.001, "other": 0.001, "copy": 0.001,
                                              "unrelated": 0.9}))
    else:
        screen = SHUFFLED[name](rows)

    assert {"line", "other", "copy"} <= set(screen.kept)
    training = {column: pd.Series(values[:-2]) for column, values in predictors.items()}
    proposals = collinearity.pruning_proposals(training, list(screen.kept), [],
                                               "table:collinearity")
    dropped = [column for proposal in proposals for column in proposal.change["drop"]]
    assert len(dropped) == 1
    assert list(screen.pruned) == [column for column in screen.kept if column not in dropped]


def test_a_screen_that_keeps_nothing_gives_empty_lists() -> None:
    rows = _planted("numeric")

    screen = screens.grid(rows, _ranking(dict.fromkeys(rows.predictor_sets["full"], 1.0)))

    assert list(screen.kept) == list(screen.pruned) == []
    with pytest.raises(dataclasses.FrozenInstanceError):
        screen.kept = ("line",)


# The Statistics guide


@pytest.mark.parametrize("entry", ["mutual-information", "relieff", "stability-selection"])
def test_each_new_screen_has_a_guide_entry(entry: str) -> None:
    (section,) = entries_of([entry])
    assert section.endswith("</section>")
    # Explore's guided search runs each as an option of its predictors stage.
    text = " ".join(re.sub(r"<[^>]+>", " ", section).split())
    assert "No Workflow runs it" not in text
    assert "predictors stage" in text
    # Which pruning its list has had, the pruning's cutoff, and where to read of it.
    assert "cutoff of 10" in text and "Pruning Predictors by VIF" in text


def test_the_guided_search_s_entry_names_every_list_and_points_to_its_entry() -> None:
    (section,) = entries_of(["guided-search"])
    for name in ("full", "pruned", "elastic_net", "grid", "mutual_information", "relief",
                 "stability", "reduced"):
        assert f"<code>{name}</code>" in section, name
    text = " ".join(re.sub(r"<[^>]+>", " ", section).split())
    for title in ("Pruning Predictors by VIF", "Elastic net", "Benjamini-Hochberg adjustment",
                  "Mutual information", "ReliefF", "Stability selection",
                  "Principal component analysis"):
        assert title in text, title
    assert any("reduced" in sentence and re.search(r"\bown\b[^.]*\bscores\b", sentence)
               for sentence in re.split(r"(?<=[.])\s+", text)), "kNN compares its own lists"


def test_the_principal_components_entry_says_which_rule_sets_knn_s_count() -> None:
    (section,) = entries_of(["principal-component-analysis"])
    text = " ".join(re.sub(r"<[^>]+>", " ", section).split()).lower()
    assert "intrinsic dimension" in text


# Its cost


def _screen_job(name: str, target_type: str, size: int, width: int, *, in_units: bool = False
                ) -> Callable[[], screens.Screen]:
    """One screen on `size` Training rows and `width` Predictors, its rows made beforehand, ten
    of them to a Unit where they are `in_units`."""
    rng = np.random.default_rng(17)
    predictors = _noise(rng, size + 2, width)
    target = predictors["noise_0"] + rng.normal(size=size + 2)
    if target_type == "boolean":
        target = target > 0
    if target_type == "categorical":
        target = _category(np.digitize(target, [-1, 1]), "ABC")
    units = None
    if in_units:
        units = np.arange(size + 2) // 10
    rows = _rows_of(predictors, target, target_type, units=units)
    return lambda: MEASURED[name](rows)


# Stability selection reads every row up to its sample, so its fits grow only below that.
_BELOW_THE_SAMPLE = (screens.STABILITY_ROWS // 2, screens.STABILITY_ROWS)


@pytest.mark.scaling
@pytest.mark.parametrize(("name", "target_type", "in_units", "by_rows"), [
    ("mutual_information", "numeric", False, ROWS),
    ("mutual_information", "numeric", True, ROWS),
    ("relief", "numeric", False, ROWS), ("relief", "numeric", True, ROWS),
    ("stability", "numeric", False, _BELOW_THE_SAMPLE),
    ("stability", "boolean", False, _BELOW_THE_SAMPLE),
    ("stability", "categorical", False, _BELOW_THE_SAMPLE),
    ("stability", "boolean", False, ROWS)])
def test_a_screens_time_and_peak_grow_no_faster_than_its_rows(
    monkeypatch: pytest.MonkeyPatch, name: str, target_type: str, in_units: bool,
    by_rows: tuple[int, int],
) -> None:
    # Copies and halves are worked through a block at a time, so fewer of them take less time
    # but grow alike and peak alike.
    monkeypatch.setattr(screens, "MUTUAL_INFORMATION_COPIES", 99)
    monkeypatch.setattr(screens, "RELIEF_COPIES", 99)
    monkeypatch.setattr(screens, "HALF_PAIRS", 3)

    def at_rows(size: int) -> Callable[[], screens.Screen]:
        return _screen_job(name, target_type, size, 4, in_units=in_units)

    check_time_scales(at_rows, by_rows)
    check_peak_grows_at_most(at_rows, by_rows, BYTES_A_ROW)


@pytest.mark.scaling
@pytest.mark.parametrize(("name", "target_type", "in_units"), [
    ("mutual_information", "numeric", False), ("mutual_information", "numeric", True),
    ("relief", "numeric", False), ("stability", "numeric", False),
    ("stability", "boolean", False), ("stability", "categorical", False)])
def test_a_screens_time_and_peak_grow_no_faster_than_its_predictors(
    name: str, target_type: str, in_units: bool,
) -> None:
    by_width = (8, 16)

    def at_width(width: int) -> Callable[[], screens.Screen]:
        return _screen_job(name, target_type, 5_000, width, in_units=in_units)

    check_time_scales(at_width, by_width)
    check_peak_grows_at_most(at_width, by_width, 5_000 * COLUMN_COPIES_BYTES)
