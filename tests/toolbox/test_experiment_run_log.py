"""What experiment writes in its run log (0.6's ticket 34, part 1): a row for each choice inside
its steps, with what a script needs to make the same choice again.

The rows are held to the tables the same run published, so a row can't say something else than
the Report. The actions, each with the parameters these tests read:

- `dataset_used`, and `warning_given` for each warning of a Target's fit, as explore writes
  them;
- `design_read` (the person's, whose Run file names the Factors): `factors`, `levels`, `kind`,
  `replicated`, `aliases` (each pair the design can't tell apart, the one kept first);
- `randomization_checked`, one for each check: `check` ("sample_ratio" or "balance"), its
  `p_value` and `planned_shares` for the first, its `factor` for the second, whose `column` is
  the balance column, and `warnings`;
- `design_fitted`, one for each Target: `model` ("OLS" or "Logit"), `terms`, `terms_left_out`
  (why, by each term), `clustered_by`, `intent_to_treat`, `rows_read`, `confidence`,
  `effects` (the `effect`, `lower` and `upper` of each row of the effects table, by its name);
- `term_tested`, one for each term: `term`, `method`, `declared`, `p_value`,
  `adjusted_p_value`;
- `levels_compared`, its `column` the Factor: `better`, `best`, `held_fixed`, `rows_read`,
  `folded_into_other` (the levels read together as Other) and `warnings`.

A published number is in its row at every digit, and is None where the table has none.
"""

from __future__ import annotations

import itertools
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import run_log, steps_experiment
from eda_helper.best_level import LEVELS_KEPT
from eda_helper.records import StepResult
from eda_helper.run_log.log import LOG_FILE, standing_rows
from test_designs import LEVELS, fraction
from test_replay_script import lists_in
from test_report_experiment import TROUBLED_OBJECTIVE, TROUBLED_SECTION, troubled_orders
from test_steps_effects import artifact_of
from test_steps_experiment import (BALANCE_COLUMN, FACTORIAL_OBJECTIVE, FACTORIAL_SECTION,
                                   FACTORS, TARGET, Experimented, experiment_run,
                                   prepared_factorial)
from test_steps_explore_links import CATEGORY, NUMBER, write_clean

LABEL = {"type": "identifier"}
BATCH_ROWS = 20


def rows_of(run: Experimented, action: str) -> list[run_log.LogRow]:
    """The rows of `action` in the run's log that still hold."""
    rows = run_log.read_log(run.run_folder / "packet")
    assert rows is not None, "the run wrote no log"
    return [row for row in standing_rows(rows) if row.action == action]


def results_of(run: Experimented) -> dict[str, StepResult]:
    """Each step's result, as the Report was given it."""
    return run.inputs.earlier


def fit_of(run: Experimented, target: str) -> dict[str, object]:
    """What the run published on the fit for `target`."""
    return artifact_of(results_of(run)["experiment_effects"],
                       f"{steps_experiment.FIT_PREFIX}-{target}")


def as_logged(value: float | None) -> float | None:
    """A published number as a row holds it: None where there is none."""
    return None if value is None or pd.isna(value) else float(value)


# --- The experiments --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def factorial(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    """The replicated 2 x 2 factorial, from Raw data through prepare."""
    folder = prepared_factorial(tmp_path_factory.mktemp("log-factorial") / "study")
    return experiment_run(folder, "two-by-two", FACTORIAL_OBJECTIVE, FACTORIAL_SECTION)


@pytest.fixture(scope="module")
def troubled(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    """An A/B test on a yes/no Target whose groups differ from the plan and before treatment,
    and where some rows didn't get their assignment."""
    folder = tmp_path_factory.mktemp("log-troubled") / "study"
    eh.new_study(folder)
    write_clean(folder, "clean-orders-1", troubled_orders(),
                {"order_id": LABEL, "order_date": {"type": "date", "format": "%Y-%m-%d"},
                 "variant": CATEGORY, BALANCE_COLUMN: NUMBER, "took_it": NUMBER,
                 "late": NUMBER}, unit_key="order_id", date_column="order_date")
    return experiment_run(folder, "new-page", TROUBLED_OBJECTIVE, TROUBLED_SECTION)


@pytest.fixture(scope="module")
def aliased(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    """A half fraction of four Factors, which can't tell its interactions apart, each batch of
    runs assigned together."""
    folder = tmp_path_factory.mktemp("log-aliased") / "study"
    eh.new_study(folder)
    table = fraction(60, np.random.default_rng(12))
    table["run_id"] = [f"r{number:04d}" for number in range(len(table))]
    table["batch"] = [f"b{number // BATCH_ROWS}" for number in range(len(table))]
    write_clean(folder, "clean-runs-1", table,
                dict.fromkeys(LEVELS, NUMBER) | {"yield": NUMBER, "run_id": LABEL,
                                                "batch": CATEGORY},
                unit_key="run_id", date_column=None)
    objective = {"targets": [{"target": "yield", "predictors": list(LEVELS),
                              "better": "higher", "notes": ""}], "hypotheses": []}
    return experiment_run(folder, "half", objective,
                          {"factors": list(LEVELS), "randomized_by": "batch"})


@pytest.fixture(params=["factorial", "troubled", "aliased"])
def experiment(request: pytest.FixtureRequest) -> Experimented:
    """Each experiment in turn."""
    return request.getfixturevalue(request.param)


# --- What was read and checked ----------------------------------------------------------------


def test_the_clean_dataset_has_a_row_with_the_raw_data_a_script_starts_from(
        factorial: Experimented) -> None:
    [row] = rows_of(factorial, "dataset_used")
    assert (row.dataset, row.by) == (factorial.clean_folder.name, "person")
    assert "runs.csv" in str(row.parameters["sources"])


def test_the_design_has_a_row_that_is_the_person_s(experiment: Experimented) -> None:
    [row] = rows_of(experiment, "design_read")
    read = artifact_of(results_of(experiment)["experiment_design"], steps_experiment.READ_ID)
    assert (row.by, row.evidence) == ("person", steps_experiment.READ_ID)
    for name in ("factors", "kind", "replicated"):
        assert row.parameters[name] == read[name], name
    assert ({factor: [str(level) for level in levels]
             for factor, levels in row.parameters["levels"].items()} == read["levels"])
    assert len(row.parameters["aliases"]) == len(read["alias_lines"])
    for (kept, repeated), line in zip(row.parameters["aliases"], read["alias_lines"]):
        assert line.startswith(f"{kept} is aliased with {repeated}")


def test_the_sample_ratio_check_has_a_row_with_the_plan_and_its_p_value(
        experiment: Experimented) -> None:
    [row] = [row for row in rows_of(experiment, "randomization_checked")
             if row.parameters["check"] == "sample_ratio"]
    checks = artifact_of(results_of(experiment)["experiment_checks"],
                         steps_experiment.CHECKS_ID)
    assert row.parameters["planned_shares"] == experiment.section.get("planned_shares")
    assert row.parameters["p_value"] == as_logged(checks["sample_ratio_p_value"])
    warning = checks["sample_ratio_warning"]
    assert row.parameters["warnings"] == ([warning] if warning else [])


def test_each_balance_check_has_a_row_with_its_factor_column_and_warnings(
        experiment: Experimented) -> None:
    rows = [row for row in rows_of(experiment, "randomization_checked")
            if row.parameters["check"] == "balance"]
    columns = experiment.section.get("balance_columns", [])
    assert ([(row.parameters["factor"], row.column) for row in rows]
            == [(factor, column) for factor in experiment.section["factors"]
                for column in columns])
    checks = artifact_of(results_of(experiment)["experiment_checks"],
                         steps_experiment.CHECKS_ID)
    assert ([text for row in rows for text in row.parameters["warnings"]]
            == checks["balance_warnings"])


def test_the_troubled_test_s_checks_both_warn_so_the_rows_above_are_tested(
        troubled: Experimented) -> None:
    warned = {row.parameters["check"] for row in rows_of(troubled, "randomization_checked")
              if row.parameters["warnings"]}
    assert warned == {"sample_ratio", "balance"}


# --- Each Target's fit ------------------------------------------------------------------------


def test_each_target_s_fit_has_a_row_with_its_model_and_every_effect(
        experiment: Experimented) -> None:
    [named] = experiment.objective["targets"]
    target = named["target"]
    [row] = rows_of(experiment, "design_fitted")
    fit = fit_of(experiment, target)
    held = row.parameters
    assert row.target == target
    assert held["model"] == ("Logit" if fit["yes_no"] else "OLS")
    assert (held["clustered_by"] or "") == fit["clustered_by"]
    assert held["intent_to_treat"] == fit["intent_to_treat"]
    assert held["rows_read"] == fit["n"]
    assert held["confidence"] == 0.95
    table = artifact_of(results_of(experiment)["experiment_effects"],
                        f"{steps_experiment.EFFECTS_PREFIX}-{target}").set_index("term")
    assert held["effects"] == {
        term: {name: as_logged(each[name]) for name in ("effect", "lower", "upper")}
        for term, each in table.iterrows()}
    # Every Factor here has two levels, so each term is one row of the table.
    assert held["terms"] == list(table.index)


def test_the_terms_a_half_fraction_can_t_fit_are_left_out_with_the_reason(
        aliased: Experimented, factorial: Experimented) -> None:
    [row] = rows_of(aliased, "design_fitted")
    [design] = rows_of(aliased, "design_read")
    left_out = row.parameters["terms_left_out"]
    assert len(left_out) == 3
    assert set(left_out) == {repeated for _, repeated in design.parameters["aliases"]}
    for kept, repeated in design.parameters["aliases"]:
        assert kept in left_out[repeated], repeated
    assert not set(left_out) & set(row.parameters["terms"])
    [whole] = rows_of(factorial, "design_fitted")
    assert whole.parameters["terms_left_out"] == {}


def test_errors_clustered_by_what_was_assigned_are_logged(aliased: Experimented) -> None:
    [row] = rows_of(aliased, "design_fitted")
    assert row.parameters["clustered_by"] == "batch"


def test_each_term_s_test_has_a_row_with_its_p_values(experiment: Experimented) -> None:
    effects = results_of(experiment)["experiment_effects"]
    entries = {entry.note: entry for entry in effects.ledger_entries}
    rows = {row.parameters["term"]: row for row in rows_of(experiment, "term_tested")}
    assert set(rows) == set(entries)
    for term, entry in entries.items():
        held = rows[term].parameters
        assert (rows[term].target, rows[term].evidence) == (entry.target, entry.artifact_id)
        assert held["method"] == entry.method, term
        assert held["declared"] == (entry.family == steps_experiment.DECLARED), term
        assert held["p_value"] == as_logged(entry.p_value), term
        assert held["adjusted_p_value"] == as_logged(entry.adjusted_p_value), term


def test_each_warning_of_a_fit_has_a_row(troubled: Experimented, aliased: Experimented) -> None:
    warned = 0
    for run, target in ((troubled, "late"), (aliased, "yield")):
        reasons = [row.reason for row in rows_of(run, "warning_given") if row.target == target]
        for text in fit_of(run, target)["warnings"]:
            assert any(" ".join(text.split()) in reason for reason in reasons), text
            warned += 1
    assert warned


def test_each_factor_s_comparison_of_its_levels_has_a_row(factorial: Experimented) -> None:
    rows = {row.column: row for row in rows_of(factorial, "levels_compared")}
    assert set(rows) == set(FACTORS)
    for factor, best in (("temperature", "high"), ("pressure", "low")):
        row = rows[factor]
        assert (row.target, row.evidence) == (
            TARGET, f"{steps_experiment.BEST_PREFIX}-{TARGET}-{factor}")
        assert (row.parameters["better"], row.parameters["best"]) == ("lower", best)
        assert row.parameters["held_fixed"] == [name for name in FACTORS if name != factor]
        assert row.parameters["rows_read"] == fit_of(factorial, TARGET)["n"]


def test_the_best_level_s_row_says_which_others_aren_t_shown_to_be_worse(
        experiment: Experimented) -> None:
    rows = rows_of(experiment, "levels_compared")
    assert rows
    for row in rows:
        best, tied = row.parameters["best"], row.parameters["tied_for_best"]
        levels = row.parameters["levels"]
        if best is None:
            assert tied == [] and "none is called best" in row.reason, row
            continue
        assert tied == [name for name, level in levels.items()
                        if name != str(best) and level["low"] <= 0 <= level["high"]], row
        said = f"shown to be worse than {best}"
        assert said in row.reason, row
        assert ("Every other level is" in row.reason) == (tied == []), row


def test_the_checks_of_the_randomization_allow_for_chance(experiment: Experimented) -> None:
    rows = rows_of(experiment, "randomization_checked")
    assert rows and all("but for chance" in row.reason.lower() for row in rows)


def test_a_comparison_s_row_holds_its_warnings_and_the_levels_read_as_other(
        tmp_path: Path) -> None:
    """Ten pages with no better direction: two warnings, and the levels past the most shown."""
    folder = tmp_path / "study"
    eh.new_study(folder)
    pages = [f"page {number}" for number in range(10)]
    counts = range(40, 20, -2)
    table = pd.DataFrame({"page": np.repeat(pages, list(counts))})
    table["order_id"] = [f"o{number:04d}" for number in range(len(table))]
    table["minutes"] = np.random.default_rng(3).normal(10, 1, len(table))
    write_clean(folder, "clean-orders-1", table,
                {"page": CATEGORY, "order_id": LABEL, "minutes": NUMBER},
                unit_key="order_id", date_column=None)
    run = experiment_run(folder, "pages", {
        "targets": [{"target": "minutes", "predictors": ["page"], "notes": ""}],
        "hypotheses": []}, {"factors": ["page"]})
    [row] = rows_of(run, "levels_compared")
    assert row.parameters["folded_into_other"] == pages[LEVELS_KEPT:]
    no_direction, folded = sorted(row.parameters["warnings"], reverse=True)
    assert "no `better` direction" in no_direction
    assert "folded into" in folded
    [table_shown] = [artifact for artifact in results_of(run)["best_levels"].artifacts
                     if artifact.id == row.evidence]
    assert all(text in table_shown.caption for text in row.parameters["warnings"])


def test_the_log_holds_no_row_of_the_data(experiment: Experimented) -> None:
    packet: Path = experiment.run_folder / "packet"
    assert rows_of(experiment, "design_fitted")
    text = (packet / LOG_FILE).read_text(encoding="utf-8")
    assert re.search(r"\b[or]\d{3,4}\b", text) is None, "a row's id"
    assert re.search(r"\b\d{4}-\d{2}-\d{2}\b", text) is None, "a date"
    # A column of the data would be as long as the experiment, of hundreds of rows.
    assert max(len(held) for row in run_log.read_log(packet)
               for held in lists_in(row.parameters)) < 100


# --- At size ----------------------------------------------------------------------------------


def _run_of_factors(folder: Path, count: int) -> Experimented:
    """An experiment of `count` Factors of two levels each, every combination run 12 times."""
    eh.new_study(folder)
    factors = [f"factor_{place}" for place in range(count)]
    levels = np.array(list(itertools.product(["high", "low"], repeat=count)) * 12)
    table = pd.DataFrame(levels, columns=factors)
    table["order_id"] = [f"o{number:04d}" for number in range(len(table))]
    table["minutes"] = np.random.default_rng(8).normal(10, 1, len(table))
    write_clean(folder, "clean-orders-1", table,
                {**dict.fromkeys(factors, CATEGORY), "order_id": LABEL, "minutes": NUMBER},
                unit_key="order_id", date_column=None)
    return experiment_run(folder, "factors", {
        "targets": [{"target": "minutes", "predictors": factors, "notes": ""}],
        "hypotheses": []}, {"factors": factors})


def test_the_rows_grow_with_the_factors_and_their_pairs(tmp_path: Path) -> None:
    """Each Factor has one comparison of its levels, and each term one test: the Factors and
    their pairs, as the published table has. Every other row is one for each run or Target."""
    for count in (2, 4):
        run = _run_of_factors(tmp_path / f"study-{count}", count)
        pairs = count * (count - 1) // 2
        assert len(rows_of(run, "levels_compared")) == count
        assert len(rows_of(run, "term_tested")) == count + pairs
        for action in ("design_read", "design_fitted", "randomization_checked"):
            assert len(rows_of(run, action)) == 1, action
