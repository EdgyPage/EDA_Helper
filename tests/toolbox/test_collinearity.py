"""Collinearity among the Predictors, `eda_helper/collinearity.py`: VIF held to statsmodels,
GVIF to a case worked by hand from Fox and Monette's determinants, condition indices to the
singular values of the scaled columns, and the pruning Proposal's order to a VIF loop written
here, on Predictors alone, never a Target."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.outliers_influence import variance_inflation_factor

from eda_helper import collinearity
from eda_helper.refusals import Refused

ROWS = 2000
RNG = np.random.default_rng(29)
BASE = RNG.normal(0.0, 1.0, ROWS)
SHARED = RNG.normal(0.0, 1.0, ROWS)
# Three near-copies of one quantity, a pair of near-copies of another, and one on its own.
NUMBERS = {
    "price_usd": BASE + RNG.normal(0.0, 0.10, ROWS),
    "price_eur": BASE + RNG.normal(0.0, 0.15, ROWS),
    "list_price": BASE + RNG.normal(0.0, 0.35, ROWS),
    "staff": SHARED + RNG.normal(0.0, 0.20, ROWS),
    "shifts": SHARED + RNG.normal(0.0, 0.20, ROWS),
    "distance": RNG.normal(0.0, 1.0, ROWS),
}
COLUMNS = {name: pd.Series(values, name=name) for name, values in NUMBERS.items()}
PREDICTORS = list(NUMBERS)


def _statsmodels_vifs(values: dict[str, np.ndarray]) -> dict[str, float]:
    """Each column's VIF by statsmodels, its design given a constant first."""
    names = list(values)
    design = np.column_stack([np.ones(ROWS)] + [values[name] for name in names])
    return {name: variance_inflation_factor(design, position + 1)
            for position, name in enumerate(names)}


def _site_and_numbers() -> dict[str, pd.Series]:
    """Two numbers and a three-level site, where the first number follows the site."""
    rng = np.random.default_rng(31)
    site = rng.choice(["north", "south", "east"], ROWS)
    lift = pd.Series(site).map({"north": 0.0, "south": 1.5, "east": 3.0}).to_numpy()
    return {"spend": pd.Series(lift + rng.normal(0.0, 0.8, ROWS), name="spend"),
            "visits": pd.Series(rng.normal(0.0, 1.0, ROWS), name="visits"),
            "site": pd.Series(pd.Categorical(site, categories=["north", "south", "east"]),
                              name="site")}


class _Untouchable:
    """A stand-in for a Target that fails the moment anything reads it."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(f"the Target was read (.{name})")

    def __len__(self) -> int:
        raise AssertionError("the Target was read (len)")


def test_vif_is_statsmodels_vif() -> None:
    table = collinearity.vif_table(COLUMNS, PREDICTORS).set_index("predictor")
    expected = _statsmodels_vifs(NUMBERS)
    for name in PREDICTORS:
        assert table.loc[name, "VIF"] == pytest.approx(expected[name], rel=1e-9)
        assert table.loc[name, "GVIF"] == pytest.approx(expected[name], rel=1e-9)
        assert table.loc[name, "df"] == 1
    assert list(table.columns) == ["kind", "df", "GVIF", "GVIF^(1/(2 df))", "VIF", "flag", "n"]


def test_vifs_over_5_are_flagged_and_10_or_more_marked() -> None:
    table = collinearity.vif_table(COLUMNS, PREDICTORS).set_index("predictor")
    assert table.loc["price_usd", "flag"] == "10 or more"
    assert table.loc["distance", "flag"] == ""
    middling = dict(NUMBERS)
    middling["staff"] = SHARED + RNG.normal(0.0, 0.30, ROWS)
    middling["shifts"] = SHARED + RNG.normal(0.0, 0.30, ROWS)
    flags = collinearity.vif_table(
        {name: pd.Series(values, name=name) for name, values in middling.items()},
        PREDICTORS).set_index("predictor")
    assert 5 < flags.loc["staff", "VIF"] < 10
    assert flags.loc["staff", "flag"] == "over 5"


def test_gvif_matches_fox_and_monette_s_determinants_worked_here() -> None:
    columns = _site_and_numbers()
    table = collinearity.vif_table(columns, ["spend", "visits", "site"]).set_index("predictor")
    # The design: both numbers and one 0/1 column for each site but the first. Fox and
    # Monette (1992): GVIF = det(R11) det(R22) / det(R), R the design's correlations, R11 the
    # site's block and R22 the rest's.
    site = columns["site"].astype(str).to_numpy()
    design = np.column_stack([columns["spend"], columns["visits"], site == "south",
                              site == "east"]).astype(float)
    correlations = np.corrcoef(design, rowvar=False)
    gvif = (np.linalg.det(correlations[2:, 2:]) * np.linalg.det(correlations[:2, :2])
            / np.linalg.det(correlations))
    assert table.loc["site", "kind"] == "category"
    assert table.loc["site", "df"] == 2
    assert table.loc["site", "GVIF"] == pytest.approx(gvif, rel=1e-9)
    assert table.loc["site", "GVIF^(1/(2 df))"] == pytest.approx(gvif ** (1 / 4))
    assert table.loc["site", "VIF"] == pytest.approx(gvif ** (1 / 2))
    spend_alone = np.linalg.det(correlations[1:, 1:]) / np.linalg.det(correlations)
    assert table.loc["spend", "GVIF"] == pytest.approx(spend_alone, rel=1e-9)


def test_gvif_is_the_same_whichever_site_is_left_out_of_the_design() -> None:
    columns = _site_and_numbers()
    first = collinearity.vif_table(columns, ["spend", "visits", "site"])
    columns["site"] = columns["site"].cat.reorder_categories(["east", "north", "south"])
    second = collinearity.vif_table(columns, ["spend", "visits", "site"])
    assert second["GVIF"].to_list() == pytest.approx(first["GVIF"].to_list(), rel=1e-9)


def test_a_yes_no_predictor_s_gvif_is_the_vif_of_its_zero_one_column() -> None:
    rng = np.random.default_rng(37)
    flags = rng.random(ROWS) < 0.4
    values = {"spend": flags * 2.0 + rng.normal(0.0, 1.0, ROWS),
              "visits": rng.normal(0.0, 1.0, ROWS), "returned": flags.astype(float)}
    columns = {"spend": pd.Series(values["spend"], name="spend"),
               "visits": pd.Series(values["visits"], name="visits"),
               "returned": pd.Series(pd.Categorical(flags, categories=[False, True]),
                                     name="returned")}
    table = collinearity.vif_table(columns, ["spend", "visits", "returned"])
    expected = _statsmodels_vifs(values)
    assert table.set_index("predictor").loc["returned", "VIF"] == pytest.approx(
        expected["returned"], rel=1e-9)


def test_an_exact_sum_of_other_predictors_has_an_endless_vif() -> None:
    rng = np.random.default_rng(41)
    first = rng.normal(0.0, 1.0, ROWS)
    second = rng.normal(0.0, 1.0, ROWS)
    values = {"first": first, "second": second, "total": first + second,
              "apart": rng.normal(0.0, 1.0, ROWS)}
    columns = {name: pd.Series(column, name=name) for name, column in values.items()}
    table = collinearity.vif_table(columns, list(values)).set_index("predictor")
    assert np.isinf(table.loc[["first", "second", "total"], "VIF"]).all()
    assert table.loc["apart", "VIF"] == pytest.approx(1.0, abs=0.01)


def test_missing_values_leave_out_each_row_any_predictor_lacks() -> None:
    gappy = dict(NUMBERS)
    gappy["staff"] = NUMBERS["staff"].copy()
    gappy["staff"][:50] = np.nan
    columns = {name: pd.Series(values, name=name) for name, values in gappy.items()}
    table = collinearity.vif_table(columns, PREDICTORS).set_index("predictor")
    complete = {name: values[50:] for name, values in NUMBERS.items()}
    names = list(complete)
    design = np.column_stack([np.ones(ROWS - 50)] + [complete[name] for name in names])
    assert table.loc["shifts", "n"] == ROWS - 50
    assert table.loc["shifts", "VIF"] == pytest.approx(
        variance_inflation_factor(design, names.index("shifts") + 1), rel=1e-9)


def test_reading_a_few_rows_at_a_time_gives_the_same_vifs(
        monkeypatch: pytest.MonkeyPatch) -> None:
    columns = _site_and_numbers()
    whole = collinearity.vif_table(columns, ["spend", "visits", "site"])
    monkeypatch.setattr(collinearity, "SLICE_ROWS", 7)
    monkeypatch.setattr(collinearity, "DESIGN_CELLS", 30)
    sliced = collinearity.vif_table(columns, ["spend", "visits", "site"])
    assert sliced["GVIF"].to_list() == pytest.approx(whole["GVIF"].to_list(), rel=1e-9)


def test_condition_indices_are_the_scaled_columns_singular_values() -> None:
    columns = _site_and_numbers()
    table = collinearity.condition_indices(columns, ["spend", "visits", "site"])
    # Belsley, Kuh and Welsch (1980): every column, the intercept's too, scaled to length 1
    # without centring, then the singular values d: each index is max(d) / d.
    site = columns["site"].astype(str).to_numpy()
    design = np.column_stack([np.ones(ROWS), columns["spend"], columns["visits"],
                              site == "south", site == "east"]).astype(float)
    scaled = design / np.linalg.norm(design, axis=0)
    _, singular, right = np.linalg.svd(scaled, full_matrices=False)
    indices = np.sort(singular.max() / singular)
    shares = right.T ** 2 / singular ** 2
    proportions = shares / shares.sum(axis=1, keepdims=True)
    assert table["condition index"].to_list() == pytest.approx(indices.tolist(), rel=1e-7)
    assert list(table.columns) == ["condition index", "intercept", "spend", "visits",
                                   "site=south", "site=east", "near-dependency"]
    order = np.argsort(singular.max() / singular)
    for position, name in enumerate(["intercept", "spend", "visits", "site=south",
                                     "site=east"]):
        assert table[name].to_list() == pytest.approx(
            proportions[position, order].tolist(), abs=1e-7)


def test_condition_indices_accept_a_wide_encoded_design() -> None:
    rng = np.random.default_rng(8)
    predictors = [f"predictor_{index}" for index in range(110)]
    columns = {name: pd.Series(rng.normal(size=300)) for name in predictors}
    table = collinearity.condition_indices(columns, predictors)
    assert table.shape == (111, 113)
    expected = ["condition index", "intercept", *predictors, "near-dependency"]
    assert list(table.columns) == expected
    np.testing.assert_allclose(table[predictors].sum(axis=0), 1.0)


def test_a_near_dependency_needs_an_index_over_30_and_two_proportions_over_half() -> None:
    rng = np.random.default_rng(47)
    values = {"weight_kg": BASE + rng.normal(0.0, 0.01, ROWS),
              "weight_lb": BASE + rng.normal(0.0, 0.01, ROWS),
              "distance": rng.normal(0.0, 1.0, ROWS)}
    columns = {name: pd.Series(column, name=name) for name, column in values.items()}
    table = collinearity.condition_indices(columns, list(values))
    worst = table.iloc[-1]
    assert worst["condition index"] > 30
    assert worst["near-dependency"]
    assert worst[["weight_kg", "weight_lb"]].min() > 0.5
    assert worst["distance"] < 0.5
    assert not table.iloc[:-1]["near-dependency"].any()
    # The near-copies of COLUMNS overlap, but not to a near-dependency's index.
    assert not collinearity.condition_indices(COLUMNS, PREDICTORS)["near-dependency"].any()


def test_condition_indices_ignore_each_column_s_units() -> None:
    # statsmodels' condition number reads unscaled columns, so units alone make it large;
    # scaled, two unrelated columns in dollars and in thousandths are well conditioned.
    rng = np.random.default_rng(43)
    values = {"revenue": rng.normal(0.0, 1e6, ROWS), "rate": rng.normal(0.0, 1e-3, ROWS)}
    columns = {name: pd.Series(column, name=name) for name, column in values.items()}
    design = np.column_stack([np.ones(ROWS), values["revenue"], values["rate"]])
    assert np.linalg.cond(design) > 1e8
    table = collinearity.condition_indices(columns, list(values))
    assert table["condition index"].max() < 2


def _pruned_by_hand(values: dict[str, np.ndarray], keep: list[str]) -> list[str]:
    """The Predictors dropped, in order, by dropping the highest VIF not kept until every
    VIF not kept is under 10, each VIF from statsmodels."""
    remaining = dict(values)
    dropped = []
    while True:
        vifs = _statsmodels_vifs(remaining)
        candidates = {name: vif for name, vif in vifs.items()
                      if name not in keep and vif >= 10}
        if not candidates:
            return dropped
        highest = max(candidates, key=candidates.get)
        dropped.append(highest)
        del remaining[highest]


def test_pruning_drops_the_highest_vif_in_turn_within_each_collinear_group() -> None:
    proposals = collinearity.pruning_proposals(COLUMNS, PREDICTORS, keep=[],
                                               artifact_id="table:collinearity")
    expected = _pruned_by_hand(NUMBERS, keep=[])
    assert [name for proposal in proposals for name in proposal.change["drop"]] == expected
    groups = [sorted(proposal.columns) for proposal in proposals]
    assert groups == [["list_price", "price_eur", "price_usd"], ["shifts", "staff"]]
    prices = proposals[0]
    assert prices.id == "prune:list_price,price_eur,price_usd"
    assert prices.step == "collinearity_and_pruning"
    dropped = [name for name in expected if name in prices.columns]
    assert prices.change == {"drop": dropped,
                             "keep": [name for name in prices.columns if name not in dropped]}
    assert prices.artifact_ids == ["table:collinearity"]


def test_a_decision_may_keep_another_member_and_the_next_highest_goes() -> None:
    proposals = collinearity.pruning_proposals(COLUMNS, PREDICTORS, keep=["price_usd"],
                                               artifact_id="table:collinearity")
    prices = proposals[0]
    assert prices.id == "prune:list_price,price_eur,price_usd"
    assert prices.change["drop"] == _pruned_by_hand(
        {name: NUMBERS[name] for name in ["price_usd", "price_eur", "list_price"]},
        keep=["price_usd"])
    assert "price_usd" in prices.change["keep"]
    assert "Your Decision keeps price_usd, so the next highest goes in its place." in (
        prices.evidence)


def test_a_group_whose_decision_keeps_every_member_over_10_still_shows_its_vifs() -> None:
    proposals = collinearity.pruning_proposals(COLUMNS, PREDICTORS, keep=["staff", "shifts"],
                                               artifact_id="table:collinearity")
    pair = [proposal for proposal in proposals if proposal.id == "prune:shifts,staff"]
    assert pair[0].change == {"drop": [], "keep": ["staff", "shifts"]}
    assert "Your Decision keeps staff and shifts, so nothing is dropped." in pair[0].evidence
    assert "That leaves staff 13." in pair[0].evidence


def test_the_proposal_shows_each_threshold_with_its_source_and_no_component() -> None:
    proposals = collinearity.pruning_proposals(COLUMNS, PREDICTORS, keep=[],
                                               artifact_id="table:collinearity")
    for proposal in proposals:
        assert set(proposal.change) == {"drop", "keep"}
        named = proposal.change["drop"] + proposal.change["keep"]
        assert set(named) <= set(PREDICTORS)
        assert "under 10" in proposal.evidence and "over 5" in proposal.evidence
        assert collinearity.THRESHOLD_SOURCE in proposal.evidence
        assert "principal component" in proposal.evidence
        assert "never a Target" in proposal.evidence


def test_the_guide_quotes_the_proposal_as_the_toolbox_writes_it() -> None:
    proposal = collinearity.pruning_proposals(COLUMNS, PREDICTORS, keep=[],
                                              artifact_id="table:collinearity")[0]
    guide = (Path(__file__).parents[2] / "docs" / "guide" / "vif-pruning.md").read_text(
        encoding="utf-8")
    quoted = proposal.evidence.split(" Dropping stops")[0]
    assert quoted in " ".join(guide.split())


def test_no_proposal_when_every_vif_is_under_10() -> None:
    columns = {name: COLUMNS[name] for name in ["price_usd", "staff", "distance"]}
    assert collinearity.pruning_proposals(columns, list(columns), keep=[],
                                          artifact_id="table:collinearity") == []


def test_the_target_is_never_read() -> None:
    columns = dict(COLUMNS)
    columns["revenue"] = _Untouchable()
    collinearity.vif_table(columns, PREDICTORS)
    collinearity.condition_indices(columns, PREDICTORS)
    collinearity.pruning_proposals(columns, PREDICTORS, keep=[],
                                   artifact_id="table:collinearity")


def test_a_predictor_with_one_value_is_refused_with_what_to_do() -> None:
    columns = dict(COLUMNS)
    columns["flat"] = pd.Series(np.full(ROWS, 2.0), name="flat")
    with pytest.raises(Refused, match="flat holds one value"):
        collinearity.vif_table(columns, PREDICTORS + ["flat"])


def test_keeping_a_column_that_isn_t_a_predictor_is_refused() -> None:
    with pytest.raises(Refused, match="revenue isn't one of the Predictors"):
        collinearity.pruning_proposals(COLUMNS, PREDICTORS, keep=["revenue"],
                                       artifact_id="table:collinearity")


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(collinearity).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == collinearity.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []
