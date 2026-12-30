"""What tests/toolbox/hard_checks.py promises: the true form fitted again, the nearest simpler
form, and the hunt for the worst table, tried on simple stand-ins for a search."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

from hard_checks import (
    SAME_CURVE, caught_by, fitted_truth, nearest_simpler, worst_tables,
)
from hard_studies import PLANS, Effect, HardStudy, Plan, Rule, Settings, hard_study
from nested_forms import log, past, times


def study_of(plan: str, **options: object) -> HardStudy:
    return hard_study([46, 2], plan=plan, open_sealed=True, **options)


def plain_regression(training: pd.DataFrame, validation: pd.DataFrame
                     ) -> Callable[[pd.DataFrame], np.ndarray]:
    """A stand-in for a search: one line in every number column, on Training."""
    names = list(training.select_dtypes("number").columns.drop("value"))
    assert len(validation) < len(training)

    def design_of(rows: pd.DataFrame) -> np.ndarray:
        return np.column_stack([np.ones(len(rows)), rows[names].to_numpy(dtype=float)])

    target = training["value"].to_numpy(dtype=float)
    slopes = np.linalg.lstsq(design_of(training), target, rcond=None)[0]
    return lambda rows: design_of(rows) @ slopes


# --- Percent caught --------------------------------------------------------------------------


@pytest.mark.parametrize("target_type", ["numeric", "boolean", "categorical"])
def test_the_truth_catches_all_and_its_own_mean_nothing(target_type: str) -> None:
    study = study_of("rate, 1 deep", training=600, target_type=target_type)
    expected = study.truth.expected_of(study.part("fresh"))
    flat = np.broadcast_to(expected.mean(axis=0), expected.shape)
    assert caught_by(study, study.truth.expected_of) == pytest.approx(100)
    assert caught_by(study, lambda rows: flat) == pytest.approx(0)


# --- The true form, fitted on Training -------------------------------------------------------


@pytest.mark.parametrize(("plan", "target"), [
    ("rate, 1 deep", {}), ("queue, 3 deep", {}), ("sum, 1 deep", {}),
    ("kinds inside kinds, 3", {}), ("missing, two meanings", {}),
    ("a Segment faked, by store levels", {}), ("drift, and a new store", {}),
    ("rate, 1 deep", {"target_type": "boolean"}),
    ("parity, three flags", {"target_type": "boolean", "yes_share": 0.1}),
    ("several at once, 2", {"target_type": "categorical"}),
])
def test_the_true_form_fitted_on_training_catches_nearly_all(plan: str, target: dict) -> None:
    study = study_of(plan, settings=Settings(share=0.5), **target)
    assert caught_by(study, fitted_truth(study)) > 95


def test_the_fit_reads_training_rows_only() -> None:
    study = study_of("rate, 1 deep", training=600)
    before = fitted_truth(study)(study.part("fresh"))
    study.table.loc[study.parts["validation"].start:, "value"] = 1e6
    assert np.array_equal(fitted_truth(study)(study.part("fresh")), before)


# --- The nearest simpler form ----------------------------------------------------------------


def test_a_bend_in_a_ratio_is_unlike_anything_simpler() -> None:
    near = nearest_simpler(study_of("rate, 1 deep"))
    assert 0.5 < near.correlation < SAME_CURVE
    assert near.says


@pytest.mark.parametrize("plan", ["parity, two flags", "parity, flags choose the driver"])
def test_parity_is_far_from_anything_simpler(plan: str) -> None:
    assert nearest_simpler(study_of(plan)).correlation < 0.8


def test_a_line_has_nothing_simpler() -> None:
    assert nearest_simpler(study_of("a curve faked, by errors that spread")).correlation == 0


def test_a_shape_that_a_simpler_one_draws_is_told(monkeypatch: pytest.MonkeyPatch) -> None:
    # What is past the 2nd percentile is nearly the whole.
    monkeypatch.setitem(PLANS, "a needless bend", Plan(rules=(Rule(effects=(
        Effect(form=past(log(times("pallets", "walk_metres")), 0.02)),)),)))
    near = nearest_simpler(study_of("a needless bend"))
    assert near.correlation > 0.99
    assert near.says == "the log of (pallets times walk_metres)"


def test_a_small_group_is_judged_on_its_own_rows() -> None:
    assert nearest_simpler(study_of("small group, 3%")).correlation < 0.8


# --- The hunt --------------------------------------------------------------------------------


def test_the_hunt_turns_one_setting_at_a_time_and_finds_what_breaks_a_regression() -> None:
    found = worst_tables(plain_regression, plans=["rate, 1 deep", "parity, two flags"],
                         seeds=[[46, 3]], new_seeds=[[46, 4]], training=600,
                         turned={"share": (0.35, 0.5), "shift": (-0.2, 0.0, 0.2)})
    assert [item.plan for item in found] == ["parity, two flags", "rate, 1 deep"]
    assert found[0].shortfall > 80
    # Parity has no break to move, so its break setting stays as it was.
    assert found[0].settings.shift == 0
    # A later break leaves a line less to catch.
    assert found[1].settings.shift == 0.2
    for item in found:
        assert item.by_the_truth >= 80
        assert item.shortfall == pytest.approx(item.by_the_truth - item.by_the_search)
        assert item.hunted_shortfall > 0


def test_the_hunt_keeps_no_table_that_even_the_truth_cannot_do() -> None:
    options = {"plans": ["rate, 1 deep"], "seeds": [[46, 3]], "new_seeds": [[46, 4]],
               "training": 200}
    assert worst_tables(plain_regression, turned={"share": (0.01,)}, **options) == []


def test_the_hunt_needs_something_planted() -> None:
    with pytest.raises(ValueError, match="nothing"):
        worst_tables(plain_regression, plans=["nothing, plain"], seeds=[[46, 3]],
                     new_seeds=[[46, 4]], open_sealed=True)


def test_the_hunt_refuses_a_sealed_plan() -> None:
    with pytest.raises(ValueError, match="sealed"):
        worst_tables(plain_regression, plans=["queue, 1 deep"], seeds=[[46, 3]],
                     new_seeds=[[46, 4]], training=200)
