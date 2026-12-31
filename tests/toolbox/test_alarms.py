"""How often explore says something where nothing is planted, and whether it still finds what
is: the bins and splines the models step proposes, and the Leads of the segments step.

The Studies are those of tests/toolbox/adversarial_studies.py. The slow tests count alarms over
enough empty Studies to tell 5% from 10%: were the true share 10%, a count of at most 10 in 200
would come up about 1 time in 100. The quick ones count over a few, where a rule
with no interval behind it raised an alarm every time.

A Study's truth gives two labels, kept apart: whether the planted column's curve was found, and
whether a check spoke of a column nothing is planted in.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import (clean_dataset, leads, segments, steps_explore_models,
                        steps_explore_segments)
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import StepInputs, StepResult
from eda_helper.text import number_text

from adversarial_studies import STORES, AdversarialStudy, adversarial_study
from explore_walks import fewer_resamples
from test_steps_explore import _rote_feature_inputs

SHAPE_CHECKS = ("quantile bins", "splines")
REGRESSION_OF = {"numeric": "ols", "boolean": "logit"}
KINDS = tuple(REGRESSION_OF)
# The rows of an empty Study's Training and Validation parts, and of one with a curve.
EMPTY_ROWS = (900, 300)
CURVE_ROWS = (1500, 500)
# The Confirmation rows, which neither step reads.
LAST_ROWS = 60
EMPTY_STUDIES = 200
FEW_STUDIES = 5
MOST_FALSE = 0.05
# Curves whose bins, at 3,000 Training rows and a fifth of the variance, had an interval above
# 0 in each of the 8 number Studies tried when no check counted the Predictors tried.
CLEAR_CURVES = ("two bends", "three bends", "two jumps", "bend and jump")
NOT_PREDICTORS = ("value", "unit_id", "order_date", "ship_date", "vendor")


@dataclass(frozen=True, kw_only=True)
class Said:
    """What the steps said of one Study: the columns each kind of shape was proposed for, by
    kind, and the Segments named as Leads."""

    shapes: dict[str, set[str]]
    leads: list[str] = field(default_factory=list)

    def on_other_columns(self, planted: Iterable[str]) -> set[str]:
        """The columns a shape was proposed for though nothing is planted in them."""
        return set().union(*self.shapes.values()).difference(planted)


def inputs_of(folder: Path, study: AdversarialStudy, kind: str, rows: tuple[int, int], *,
              models: tuple[str, ...] = (), without: tuple[str, ...] = ()) -> StepInputs:
    """explore's inputs for the Study, its first `rows` Training and Validation: only the
    Target's plain regression is fitted, with `models`, and no interaction is tried. The
    columns `without` names aren't offered as Predictors."""
    table = study.table.copy()
    for name in table.select_dtypes("bool").columns:
        table[name] = np.where(table[name], "true", "false")
    left_out = (*NOT_PREDICTORS, *without)
    predictors = [name for name in table if name not in left_out]
    table["unit_id"] = [f"unit-{code}" for code in study.units]
    for name in ("order_date", "ship_date", "vendor", "site"):
        if name not in table:
            table[name] = "2024-01-01"
    training, validation = rows
    part = pd.Series(np.repeat(clean_dataset.PARTS,
                               [training, validation, len(table) - training - validation]))
    kinds = {name: "categorical" for name in ("store", "channel") if name in table}
    kinds |= {"rush": "boolean", "value": kind}
    inputs = _rote_feature_inputs(folder, table, predictors, part=part, split_date=None,
                                  kinds={name: kinds[name] for name in kinds if name in table})
    suite = inputs.run_file["suite"]
    suite["only"] = [REGRESSION_OF[kind], *models]
    suite["interaction_models"] = 0
    inputs.run_file["columns"]["grouping_columns"] = ["site"]
    return inputs


def study_of(seed: int, plan: str, kind: str, rows: tuple[int, int],
             share: float = 0.2) -> AdversarialStudy:
    """The Study of `plan` with this seed, `share` of its Target's variance planted."""
    return adversarial_study([26, seed], rows=sum(rows) + LAST_ROWS, plan=plan,
                             target_type=kind, share=share)


def shapes_in(result: StepResult) -> dict[str, set[str]]:
    """The columns the models step proposed bins for, and splines for."""
    shapes = {kind: set() for kind in SHAPE_CHECKS}
    for proposal in result.proposals:
        kind = proposal.change.get("feature")
        if kind in shapes:
            shapes[kind].add(proposal.columns[0])
    return shapes


def checks_in(result: StepResult) -> pd.DataFrame:
    """The Target's table of every bins and spline check, those that proposed nothing and those
    that couldn't run among them: what a later check of a claim reads."""
    wanted = artifact_id_of("table:feature-checks", "value")
    tables = [item.data for item in result.artifacts if item.id == wanted]
    assert len(tables) == 1, f"the models step saved {len(tables)} tables {wanted}"
    return tables[0]


def numbers_of(inputs: StepInputs) -> set[str]:
    """The Study's number Predictors, each of which has its shape checked."""
    target, = inputs.run_file["objective"]["targets"]
    return set(target["predictors"]) - {"site", "store", "channel", "rush"}


def said_of_empty(folder: Path, seed: int, kind: str) -> Said:
    """What the models and segments steps say of an empty Study, by two models."""
    study = study_of(seed, "nothing", kind, EMPTY_ROWS)
    inputs = inputs_of(folder, study, kind, EMPTY_ROWS, models=("shallow_tree",))
    modelled = steps_explore_models.models(inputs)
    inputs.earlier["models"] = modelled
    found = steps_explore_segments.segments_and_leads(inputs)
    return Said(shapes=shapes_in(modelled), leads=leads_in(found))


def leads_in(result: StepResult) -> list[str]:
    """The Segments the segments step names as Leads."""
    return [name for item in result.artifacts if item.id.startswith("table:leads")
            for name in item.data["segment"]]


# --- Bins and splines where nothing is planted -----------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_a_few_empty_studies_have_next_to_no_shape_proposed(tmp_path: Path, kind: str) -> None:
    proposed = {}
    for seed in range(FEW_STUDIES):
        study = study_of(seed, "nothing", kind, EMPTY_ROWS)
        result = steps_explore_models.models(
            inputs_of(tmp_path / str(seed), study, kind, EMPTY_ROWS))
        proposed[seed] = shapes_in(result)
    spoke = [seed for seed, shapes in proposed.items() if any(shapes.values())]
    assert len(spoke) <= 1, proposed


@pytest.mark.slow
@pytest.mark.parametrize("kind", KINDS)
def test_each_kind_of_alarm_is_raised_in_at_most_5_percent_of_empty_studies(
        tmp_path: Path, kind: str) -> None:
    said = [said_of_empty(tmp_path / str(seed), seed, kind) for seed in range(EMPTY_STUDIES)]
    shares = {check: float(np.mean([bool(one.shapes[check]) for one in said]))
              for check in SHAPE_CHECKS}
    shares["Leads"] = float(np.mean([bool(one.leads) for one in said]))
    # The share of Studies with any finding is measured too, with no limit of its own: three
    # kinds at 5% each can add up to more. `pytest -rP` shows it when the test passes.
    spoke = [bool(one.leads or one.on_other_columns(())) for one in said]
    figures = {**shares, "any finding": float(np.mean(spoke))}
    print(f"{kind}, shares of {EMPTY_STUDIES} empty Studies: {figures}")
    assert max(shares.values()) <= MOST_FALSE, figures


# --- What each check leaves behind -----------------------------------------------------------


def test_every_shape_check_keeps_its_inputs_its_family_and_what_came_of_it(
        tmp_path: Path) -> None:
    study = study_of(1, "two bends", "numeric", CURVE_ROWS, share=0.5)
    inputs = inputs_of(tmp_path, study, "numeric", CURVE_ROWS)
    result = steps_explore_models.models(inputs)
    checks = checks_in(result)
    numbers = numbers_of(inputs)
    assert set(checks["predictor"]) == numbers
    assert set(checks["feature"]) == set(SHAPE_CHECKS)
    assert set(checks["outcome"]) <= {"proposed", "not proposed", "not run"}
    assert (checks["Predictors tried"] == len(numbers)).all()
    ran = checks[checks["outcome"] != "not run"]
    assert (ran["rows"] == CURVE_ROWS[1]).all() and (ran["Units"] == CURVE_ROWS[1]).all()
    np.testing.assert_allclose(ran["gain"], ran["unbinned score"] - ran["candidate score"])
    proposed = ran[ran["outcome"] == "proposed"]
    assert (proposed["gain low"] > 0).all()
    named = {(row["feature"], row["predictor"]) for row in proposed.to_dict("records")}
    assert named == {(kind, column) for kind, columns in shapes_in(result).items()
                     for column in columns}
    assert ("quantile bins", "amount") in named
    # A pick on Validation is a nomination: no independent check of the relation was made.
    assert set(checks["independent check"]) == {"unchecked"}


def test_a_check_is_held_to_more_as_more_predictors_are_tried(tmp_path: Path) -> None:
    study = study_of(1, "two bends", "numeric", CURVE_ROWS, share=0.5)
    every = inputs_of(tmp_path / "every", study, "numeric", CURVE_ROWS)
    others = tuple(numbers_of(every) - {"amount"})
    alone = inputs_of(tmp_path / "alone", study, "numeric", CURVE_ROWS, without=others)
    levels = {}
    for name, inputs in {"every": every, "alone": alone}.items():
        checks = checks_in(steps_explore_models.models(inputs))
        ran = checks[(checks["predictor"] == "amount") & (checks["outcome"] != "not run")]
        assert (ran["Predictors tried"] == len(numbers_of(inputs))).all()
        levels[name] = float(ran["level"].max())
    assert 0.95 <= levels["alone"] < levels["every"] < 1


def test_a_shape_s_proposal_gives_the_gain_with_its_interval(tmp_path: Path) -> None:
    study = study_of(1, "two bends", "numeric", CURVE_ROWS, share=0.5)
    result = steps_explore_models.models(
        inputs_of(tmp_path, study, "numeric", CURVE_ROWS))
    checks = checks_in(result)
    proposed = checks[checks["outcome"] == "proposed"].set_index(["feature", "predictor"])
    said = [item for item in result.proposals if item.change.get("feature") in SHAPE_CHECKS]
    assert said
    for proposal in said:
        row = proposed.loc[(proposal.change["feature"], proposal.columns[0])]
        for name in ("gain", "gain low", "gain high"):
            assert number_text(row[name]) in proposal.evidence, (name, proposal.evidence)
        assert f"{number_text(row['Predictors tried'])} Predictors" in proposal.evidence


def test_a_gain_with_no_interval_says_so_and_proposes_nothing(tmp_path: Path) -> None:
    # A yes in 50 rows: some resample of the 300 Validation Units holds no yes at all, and the
    # AUC of such a one isn't defined.
    rows = (2700, 300)
    study = adversarial_study([26, 0], rows=sum(rows) + LAST_ROWS, plan="two bends",
                              target_type="boolean", share=0.5, yes_share=0.02)
    checks = checks_in(steps_explore_models.models(inputs_of(tmp_path, study, "boolean", rows)))
    undefined = checks[(checks["gain"] > 0) & checks["gain low"].isna()]
    assert len(undefined)
    assert (undefined["outcome"] == "not proposed").all()
    assert undefined["reason"].str.contains("no interval").all()


# --- Curves that are there -------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_a_clear_curve_is_still_found(tmp_path: Path, kind: str) -> None:
    study = study_of(1, "two bends", kind, CURVE_ROWS, share=0.5)
    result = steps_explore_models.models(inputs_of(tmp_path, study, kind, CURVE_ROWS))
    planted = set(study.truth.predictors)
    assert planted <= set().union(*shapes_in(result).values())


@pytest.mark.slow
def test_planted_curves_are_found_and_columns_beside_them_raise_few_alarms(
        tmp_path: Path) -> None:
    rows = (3000, 1000)
    missed = []
    beside = []
    tried = 0
    for plan in CLEAR_CURVES:
        for kind in KINDS:
            for seed in range(5):
                study = study_of(seed, plan, kind, rows)
                result = steps_explore_models.models(
                    inputs_of(tmp_path / f"{plan}-{kind}-{seed}", study, kind, rows))
                said = Said(shapes=shapes_in(result))
                planted = set(study.truth.predictors)
                tried += 1
                # A weak curve of a yes/no Target was often missed before, so only the number
                # Studies must find theirs.
                if kind == "numeric" and not planted <= set().union(*said.shapes.values()):
                    missed.append((plan, seed))
                if said.on_other_columns(planted):
                    beside.append((plan, kind, seed, said.shapes))
    assert len(missed) <= 2, missed
    # Two kinds of check at 5% each, over 40 Studies.
    assert len(beside) <= 0.1 * tried, beside


# --- A column measured once a store ----------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_a_column_measured_once_a_store_never_silences_the_shape_checks(
        tmp_path: Path, kind: str) -> None:
    study = study_of(1, "two bends", kind, CURVE_ROWS, share=0.5)
    rng = np.random.default_rng(26)
    stores = rng.integers(0, len(STORES), len(study.table))
    study.table["store"] = np.array(STORES)[stores]
    sizes = rng.uniform(200, 2000, len(STORES)).round()
    study.table["store_size"] = sizes[stores]
    inputs = inputs_of(tmp_path, study, kind, CURVE_ROWS)
    result = steps_explore_models.models(inputs)
    checks = checks_in(result)
    # Every number Predictor is accounted for: the checks ran without the column that repeats
    # the stores, or the table and a warning both say they didn't, and what stopped them.
    assert set(checks["predictor"]) == numbers_of(inputs)
    not_run = checks[checks["outcome"] == "not run"]
    assert (not_run["reason"].str.len() > 0).all()
    stopped = set(not_run.loc[not_run["reason"].str.contains("store"), "predictor"])
    assert "store_size" in stopped
    warned = [item.caption for item in result.artifacts
              if item.id.startswith("test:feature-warning")]
    told = [words for words in warned
            if "store_size" in words and "bins" in words and "spline" in words]
    assert len(told) == 1, warned
    if "amount" not in stopped:
        assert "amount" in set().union(*shapes_in(result).values())


# --- Leads of a yes/no Target ----------------------------------------------------------------


def leads_by_true_chance(seed: int, *, wrong_at: str = "", rows: int = 2000) -> list[str]:
    """The Leads on a plain yes/no line, where one model gives each row its true chance of a yes
    and another a chance slightly nearer a half. At the site `wrong_at`, a yes comes as often
    whatever the chance, for a reason no column holds."""
    study = adversarial_study([26, seed], rows=rows, plan="line", target_type="boolean")
    table = study.table
    chance = study.truth.expected_of(table)
    actual = table["value"].to_numpy(dtype=float)
    if wrong_at:
        here = (table["site"] == wrong_at).to_numpy()
        rng = np.random.default_rng(seed)
        doubt = rng.uniform(0.02, 0.1, rows)
        chance = np.where(chance > 0.5, 1 - doubt, doubt)
        drawn = rng.random(rows)
        actual = np.where(here, drawn < 0.5, drawn < chance).astype(float)
    columns = [name for name in table if name != "value"]
    large = segments.large_misses_of(actual, chance)
    found = [*segments.naive_segments_of(table, ["site"], None),
             *segments.tree_segments_of(table, columns, large, 5),
             *segments.scan_segments_of(table, columns, large, study.units)]
    with fewer_resamples():
        tables = segments.segment_tables_of(
            found, actual, {"true": chance, "near": 0.5 + 0.95 * (chance - 0.5)}, study.units,
            None, yes_no=True, seed=5, level=0.95)
    return [lead.segment for lead in leads.leads_of(
        found, tables, table, actual, chance, study.units, columns, years_of_history=2.0,
        later_tables=None, seed=5, level=0.95)]


def test_true_chances_near_a_half_make_no_lead() -> None:
    named = {seed: leads_by_true_chance(seed, rows=1000) for seed in range(2 * FEW_STUDIES)}
    assert sum(bool(found) for found in named.values()) <= 1, named


@pytest.mark.slow
def test_true_chances_make_a_lead_in_at_most_5_percent_of_studies() -> None:
    raised = [bool(leads_by_true_chance(seed)) for seed in range(EMPTY_STUDIES)]
    assert np.mean(raised) <= MOST_FALSE


@pytest.mark.slow
def test_a_plain_yes_no_line_has_next_to_no_lead_by_two_fitted_models(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # A Lead needs every compared model's gap, and the baseline, which gives every row one
    # chance, never has one. So only the two best models are compared, neither of them it.
    monkeypatch.setattr(steps_explore_segments, "SEGMENT_MODEL_LIMIT", 2)
    rows = (3000, 1000)
    named = {}
    for seed in range(FEW_STUDIES):
        study = study_of(seed, "line", "boolean", rows)
        inputs = inputs_of(tmp_path / str(seed), study, "boolean", rows,
                           models=("gradient_boosting", "lda"))
        inputs.earlier["models"] = steps_explore_models.models(inputs)
        found = steps_explore_segments.segments_and_leads(inputs)
        compared = [item.id for item in found.artifacts if item.id.startswith("table:segments")]
        assert len(compared) == 2 and not [name for name in compared if "baseline" in name]
        named[seed] = leads_in(found)
    assert sum(bool(leads) for leads in named.values()) <= 1, named


def test_a_site_whose_chances_are_wrong_is_still_a_lead() -> None:
    assert "site = harbour" in leads_by_true_chance(0, wrong_at="harbour")
