"""Regression cases for Training-only reduction fitting and replay."""

from itertools import product

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from eda_helper import collinearity, reduction
from eda_helper.refusals import Refused


def _collinear_columns() -> dict[str, pd.Series]:
    temperature, site, first, second = np.array(list(product([-1, 1], repeat=4))).T
    return {
        "temperature": pd.Series(temperature),
        "pressure": pd.Series(2 * temperature),
        "site": pd.Series(pd.Categorical(np.where(site > 0, "east", "west"))),
        "delivery": pd.Series(20 + site),
        "first": pd.Series(first),
        "second": pd.Series(second),
        "sum": pd.Series(first + second),
        "difference": pd.Series(first - second),
    }


def _groups_of(columns: dict[str, pd.Series]) -> list[list[str]]:
    proposals = collinearity.pruning_proposals(columns, list(columns), [], "table:collinearity")
    return [proposal.columns for proposal in proposals]


def test_cluster_means_carry_mixed_groups_and_singletons_unchanged() -> None:
    columns = _collinear_columns()
    groups = _groups_of(columns)
    assert ["site", "delivery"] in groups
    assert ["first"] in groups
    fit = reduction.fit_reduction(columns, np.arange(16), method="cluster_means", groups=groups)
    rows = np.array([15, 0, 4, 15])
    scores = fit.transform(columns, rows)
    assert fit.components == ("mean(temperature, pressure)",)
    assert fit.loadings["predictor"].tolist() == ["temperature", "pressure"]
    original_rows = pd.DataFrame(columns).iloc[rows].reset_index(drop=True)
    expected = original_rows.drop(columns=["temperature", "pressure"])
    assert_frame_equal(scores.drop(columns=list(fit.components)), expected)
    np.testing.assert_array_equal(scores[fit.components[0]], [1.0, -1.0, -1.0, 1.0])


def test_cluster_means_return_no_components_when_every_group_passes_through() -> None:
    columns = _collinear_columns()
    del columns["temperature"], columns["pressure"]
    columns["delivery"] = columns["delivery"].astype("category")
    groups = _groups_of(columns)
    assert ["site", "delivery"] in groups
    fit = reduction.fit_reduction(columns, np.arange(16), method="cluster_means", groups=groups)
    rows = np.array([1, 9, 5, 2])
    assert fit.components == ()
    assert fit.loadings.empty
    expected = pd.DataFrame(columns).iloc[rows].reset_index(drop=True)
    assert_frame_equal(fit.transform(columns, rows), expected)


@pytest.mark.parametrize("working_bytes", [1, 128, 2**20])
def test_pca_keeps_one_axis_at_the_ninety_percent_boundary(working_bytes: int) -> None:
    first = np.tile([-1.0, -1.0, 1.0, 1.0], 8)
    independent = np.tile([-1.0, 1.0, -1.0, 1.0], 8)
    columns = {"x": pd.Series(first), "y": pd.Series(0.8 * first + 0.6 * independent)}
    fit = reduction.fit_reduction(
        columns, np.arange(len(first)), method="pca", working_bytes=working_bytes,
    )
    assert fit.components == ("pca_1",)


@pytest.mark.parametrize("working_bytes", [1, 2**20])
def test_famd_keeps_exact_mixed_numeric_category_labels(working_bytes: int) -> None:
    labels = pd.Index([2**60 + 1, float(2**60)], dtype=object)
    site = pd.Categorical.from_codes([0, 0, 1, 1], categories=labels)
    columns = {"site": pd.Series(site)}
    rows = np.arange(len(site))
    fit = reduction.fit_reduction(columns, rows, method="famd", working_bytes=working_bytes)
    assert set(fit.loadings["level"]) == set(labels)
    scores = fit.transform(columns, rows).iloc[:, 0]
    np.testing.assert_allclose(np.abs(scores), 1.0)


def test_famd_refuses_a_fit_outside_the_expanded_term_space_budget() -> None:
    site = pd.Categorical(np.arange(1500))
    columns = {"site": pd.Series(site)}
    with pytest.raises(Refused, match="fit memory limit"):
        reduction.fit_reduction(columns, np.arange(len(site)), method="famd")


def test_numeric_replay_marks_infinite_values_missing() -> None:
    columns = {"x": pd.Series([0.0, 1.0, np.inf, -np.inf, np.nan])}
    fit = reduction.fit_reduction(columns, np.arange(2), method="pca")
    scores = fit.transform(columns, np.arange(2, 5))
    assert scores.isna().all().all()


def test_lda_refuses_infinite_numeric_training_labels() -> None:
    columns = {"x": pd.Series([0.0, 1.0, 3.0, 4.0, 5.0, 6.0])}
    target = np.repeat([0.0, 1.0, np.inf], 2)
    with pytest.raises(Refused, match="infinite Training"):
        reduction.fit_reduction(columns, np.arange(len(target)), method="lda", target=target)


def test_lda_preserves_class_signal_with_no_within_class_spread() -> None:
    target = np.repeat([0, 1, 2], 4)
    columns = {
        "signal": pd.Series(target.astype(float)),
        "noise": pd.Series(np.tile([1.0, 2.0, 3.0, 4.0], 3)),
    }
    rows = np.arange(len(target))
    fit = reduction.fit_reduction(columns, rows, method="lda", target=target)
    scores = fit.transform(columns, rows)
    assert scores.shape == (len(rows), 1)
    np.testing.assert_allclose(scores.iloc[:, 0], (target - 1) / np.sqrt(2 / 3), atol=1e-12)
