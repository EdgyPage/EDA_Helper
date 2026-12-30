"""Model cards, `eda_helper/model_cards.py`: one card per fitted model, an Artifact
`model-card:<target>-<model>-<predictors>` whose data is the card as JSON values, the copy the
Data packet holds.

The card's JSON, as these tests read it:

- every card: `target`, `model` (its row's name), `predictor_set`, `seed`, `level` (the
  run's confidence level), `sample` (None for a model that streamed through every Training
  row, else the stated sample's `population`, `size`, `method` and `seed`), `chosen_by_only`,
  `settings` (one `{"setting", "value", "default"}` per vetted setting of its row), and
  `predictors`, in the model's order, each `{"name", "lineage", "transform", "pooled",
  "fill"}`: `pooled` the levels pooled into "Other" for the models, `fill` None or
  `{"how", "value", "indicator"}`;
- a closed-form model's: `formula` written out, `link` ("identity", "logit" or "log"),
  `coefficients`, one `{"term", "coefficient", "interval_low", "interval_high"}` per term,
  named as the coefficients table names them ("constant", "x1", "site=south"), and, for
  log-OLS, `smearing`, the factor its exp is multiplied by;
- the shallow tree's: `rules`, one per leaf, each `{"rule", "conditions", "prediction"}`, a
  condition `{"column", "at_most"}`, `{"column", "above"}` or `{"column", "in"}`;
- any other model's: `versions`, each library's by the name pip installs it by, and
  `importances`, `{"sample", "table"}`: the stated Validation sample and one
  `{"predictor", "importance"}` per Predictor.
- a Bayesian network's: `nodes`, one per fitted Node column, each `{"column", "parents",
  "model", "formula", "coefficients"}`, made by `model_card_of(..., network=)` from the
  `bayesian_network.NetworkFit`.

Each test fits on synthetic data of known coefficients (`test_suite_models`'s planted
columns).
"""

from __future__ import annotations

import importlib.metadata
import json
import math
import re
import warnings
from collections.abc import Callable
from dataclasses import replace
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling
from scipy import special

import build_guide
import report_checks
from eda_helper import (artifacts, bayesian_network, intervals, model_cards,
                        report_explore_cards, run_summary, suite_models, understanding)
from eda_helper.clean_dataset import PARTS
from eda_helper.records import ArtifactData
from eda_helper.text import number_text
from test_bayesian_network import drawn_graph, split_columns
from test_suite_models import (ITERATING, SETS, SITE_SHIFTS, SITES, TRAINING, VALIDATION,
                               _categories, coefficient, iterating_fit, many_predictor_rows,
                               model_rows, planted_columns, quiet_fit, rows_with_settings,
                               solver_fits_of, stopped_by_its_solver, with_missing_x1)

# The closed-form models, each with the Target type its planted data has ("positive" is a
# number Target above zero, for the Gamma model and log-OLS).
CLOSED_FORM = [("numeric", "ols"), ("numeric", "quantile_median"), ("boolean", "logit"),
               ("integer", "poisson"), ("integer", "negative_binomial_regression"),
               ("positive", "gamma_regression"), ("positive", "log_ols")]
LINKS = {"ols": "identity", "quantile_median": "identity", "logit": "logit", "poisson": "log",
         "negative_binomial_regression": "log", "gamma_regression": "log", "log_ols": "log"}
# The rows of the Validation part each card is applied to by hand.
CHECKED_ROWS = 25


def positive_columns() -> dict[str, pd.Series]:
    """The planted numeric columns with a Target above zero: the exp of the linear part, with
    noise, so the Gamma model and log-OLS fit it."""
    columns = planted_columns("numeric")
    rng = np.random.default_rng(5)
    linear = (0.5 + columns["x1"].to_numpy() - 0.8 * columns["x2"].to_numpy()
              + SITE_SHIFTS[columns["site"].array.codes])
    target = np.exp(0.3 * linear + 0.2 * rng.normal(size=len(linear)))
    return {**columns, "target": pd.Series(target, name="target")}


@cache
def rows_of(kind: str, level: float = 0.95) -> suite_models.ModelRows:
    """The planted columns of `kind` as the models read them, Units from `unit`."""
    if kind == "positive":
        columns, target_type = positive_columns(), "numeric"
    else:
        columns, target_type = planted_columns(kind), kind
    return suite_models.model_rows_of(columns, "target", target_type, SETS, unit_key="unit",
                                      seed=7, level=level)


def fitted(kind: str, row: str, level: float = 0.95) -> tuple[suite_models.FittedModel,
                                                               suite_models.ModelRows]:
    """The model of `row` fitted on the full Predictors of `kind`'s planted rows."""
    rows = rows_of(kind, level)
    return suite_models.model_row(row).fit(rows, "full"), rows


def card_of(fit: suite_models.FittedModel, rows: suite_models.ModelRows) -> dict[str, object]:
    """The model's card, as its JSON copy holds it."""
    card = model_cards.model_card_of(fit, rows)
    return json.loads(json.dumps(card.data, allow_nan=False))


def checked_positions(rows: suite_models.ModelRows) -> np.ndarray:
    """The first rows of the Validation part, which no fit read."""
    return np.flatnonzero(rows.part == VALIDATION)[:CHECKED_ROWS]


def value_of(rows: suite_models.ModelRows, name: str, position: int) -> float | str:
    """A Predictor's value on one row, as the models read it: a measure, or a category's
    level by name."""
    value = rows.predictors[name][position]
    if name in rows.levels:
        return rows.levels[name][int(value)]
    return float(value)


def by_hand(card: dict[str, object], rows: suite_models.ModelRows, position: int) -> float:
    """The card's formula worked by hand on one row: each coefficient times its term's value
    (1 for the constant, 0 or 1 for a category's level), summed, then the link undone."""
    linear = 0.0
    for entry in card["coefficients"]:
        term = entry["term"]
        if term == "constant":
            value = 1.0
        elif "=" in term:
            column, level = term.split("=", 1)
            value = float(value_of(rows, column, position) == level)
        else:
            value = value_of(rows, term, position)
        linear += entry["coefficient"] * value
    if card["link"] == "identity":
        return linear
    if card["link"] == "logit":
        return float(special.expit(linear))
    return math.exp(linear) * card.get("smearing", 1.0)


# --- The card as an Artifact, and its JSON copy in the Data packet ----------------------------


def test_a_card_is_an_artifact_named_for_its_target_model_and_predictors() -> None:
    fit, rows = fitted("numeric", "ols")
    card = model_cards.model_card_of(fit, rows)
    assert card.id == "model-card:target-ols-full"
    assert isinstance(card.data, dict)
    assert card.data["target"] == "target"
    assert card.data["model"] == "ols"
    assert card.data["predictor_set"] == "full"


def test_its_json_copy_is_written_into_the_data_packet(tmp_path: Path) -> None:
    fit, rows = fitted("numeric", "gradient_boosting")
    card = model_cards.model_card_of(fit, rows)
    written = artifacts.write_artifact(card, tmp_path)
    assert written == tmp_path / "model-card" / "target-gradient_boosting-full.json"
    assert json.loads(written.read_text(encoding="utf-8")) == card_of(fit, rows)


@pytest.mark.parametrize(("kind", "row"), [("numeric", "ols"), ("numeric", "shallow_tree"),
                                           ("numeric", "gradient_boosting"),
                                           ("numeric", "knn"), ("numeric", "random_forest"),
                                           ("numeric", "quantile_median")])
def test_the_json_copy_holds_no_data_row(kind: str, row: str) -> None:
    fit, rows = fitted(kind, row)
    card = card_of(fit, rows)
    columns = planted_columns(kind)
    training = columns["part"].array.codes == TRAINING
    training_values = set()
    for name in ("target", "x1", "x2"):
        training_values |= set(columns[name].to_numpy()[training].tolist())
    numbers = numbers_in(card)
    assert numbers, "the card holds its numbers"
    held = sorted(training_values & set(numbers))
    assert held == [], f"{row}'s card holds Training values: {held[:5]}"
    longest = max(lists_in(card), key=len, default=[])
    assert len(longest) < training.sum() / 10, "no list as long as the rows"


def numbers_in(value: object) -> list[float]:
    """Every number in a JSON value, at any depth, true and false left out."""
    if isinstance(value, bool):
        return []
    if isinstance(value, int | float):
        return [float(value)]
    if isinstance(value, dict):
        return [number for item in value.values() for number in numbers_in(item)]
    if isinstance(value, list):
        return [number for item in value for number in numbers_in(item)]
    return []


def lists_in(value: object) -> list[list[object]]:
    """Every list in a JSON value, at any depth."""
    if isinstance(value, dict):
        return [found for item in value.values() for found in lists_in(item)]
    if isinstance(value, list):
        return [value, *[found for item in value for found in lists_in(item)]]
    return []


# --- Every card: Predictors, settings, seed and sample ----------------------------------------


def test_the_predictors_are_listed_in_the_model_s_order() -> None:
    fit, rows = fitted("numeric", "ols")
    card = card_of(fit, rows)
    assert [entry["name"] for entry in card["predictors"]] == fit.predictors == SETS["full"]
    for entry in card["predictors"]:
        assert {"name", "lineage", "transform", "pooled", "fill"} <= set(entry), entry


def test_each_pooled_level_is_on_its_predictor_s_entry() -> None:
    columns = planted_columns("numeric")
    site = columns["site"].array.codes.copy()
    site[:30] = 3
    columns["site"] = _categories(site, [*SITES, "quay"], "site")
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95)
    card = card_of(suite_models.fit_ols(rows, "full"), rows)
    pooled = {entry["name"]: entry["pooled"] for entry in card["predictors"]}
    assert pooled == {"x1": [], "x2": [], "site": ["quay"]}


def test_a_fill_and_its_indicator_are_on_the_card() -> None:
    columns, _ = with_missing_x1(planted_columns("numeric"))
    rows = suite_models.model_rows_of(columns, "target", "numeric", SETS, seed=7, level=0.95,
                                      fills={"x1": "median"})
    card = card_of(suite_models.fit_ols(rows, "full"), rows)
    entries = {entry["name"]: entry for entry in card["predictors"]}
    assert list(entries) == ["x1", "x1_was_missing", "x2", "site"]
    (fill,) = rows.fills
    assert entries["x1"]["fill"] == {"how": "median", "value": pytest.approx(fill.value),
                                     "indicator": "x1_was_missing"}
    assert entries["x2"]["fill"] is None


def test_every_setting_is_listed_with_its_default_beside_it() -> None:
    rows = suite_models.model_rows_of(planted_columns("numeric"), "target", "numeric", SETS,
                                      seed=7, level=0.95,
                                      settings={"gradient_boosting": {"iterations": 50}})
    card = card_of(suite_models.model_row("gradient_boosting").fit(rows, "full"), rows)
    settings = {entry["setting"]: (entry["value"], entry["default"])
                for entry in card["settings"]}
    assert settings == {"iterations": (50, 100), "leaves": (31, 31),
                        "learning_rate": (0.1, 0.1), "min_leaf_rows": (20, 20)}


@pytest.mark.parametrize(("sample", "requested", "used"), [
    (803, 165, 133), (803, 112, 112), (75, 165, 75),
])
def test_the_kernel_card_saves_and_shows_the_columns_used_and_each_fold_s_iterations(
        tmp_path: Path, sample: int, requested: int, used: int) -> None:
    model = "approximate_kernel_svm"
    rows = rows_with_settings("boolean", {model: {"rows": sample, "components": requested}})
    with warnings.catch_warnings():
        # Nystroem makes at most one column per sampled row, even below 100 rows.
        warnings.filterwarnings("ignore", message="n_components > n_samples")
        fit = quiet_fit(model, rows)
    folds = fit.estimator.model.calibrated_classifiers_
    iterations = [fold.estimator.n_iter_ for fold in folds]
    assert len(iterations) == 3
    card = model_cards.model_card_of(fit, rows)
    written = artifacts.write_artifact(card, tmp_path)
    saved = json.loads(written.read_text(encoding="utf-8"))
    body = report_explore_cards.card_html(replace(card, data=saved),
                                          report_checks.links(rows.level), "boolean")
    words = report_checks.text_of(report_checks.tree_of(body))

    settings = {entry["setting"]: entry["value"] for entry in saved["settings"]}
    assert settings["components"] == requested
    assert saved["kernel_columns"] == used == fit.estimator.columns.kernel.components_.shape[0]
    assert saved["fold_iterations"] == iterations
    assert f"{requested} kernel columns" in words
    assert f"{used} kernel columns" in words
    assert "iteration" in words.lower() and "fold" in words.lower()
    counts = r"\D+".join(rf"\b{number_text(count)}\b" for count in iterations)
    assert re.search(counts, words)
    if used < requested:
        note = saved["kernel_column_note"]
        assert note in words
        reason = "row" if sample < 100 else "fold"
        assert reason in note.lower()
    else:
        assert not saved.get("kernel_column_note")


def shown_card(card: ArtifactData, folder: Path) -> tuple[dict[str, object], str]:
    """The card's JSON copy as the Data packet holds it, and the words the page shows for it."""
    saved = json.loads(artifacts.write_artifact(card, folder).read_text(encoding="utf-8"))
    body = report_explore_cards.card_html(replace(card, data=saved), report_checks.links(0.95),
                                          None)
    return saved, report_checks.text_of(report_checks.tree_of(body))


def iterating_card(row: str, kind: str) -> ArtifactData:
    """The Model card of `row` on `kind`'s planted Target."""
    fit, _ = iterating_fit(row, kind)
    if row == "cox":
        return model_cards.cox_card_of(fit, target="days", dataset="clean", seed=1, level=0.95,
                                       chosen_by_only=False, lineage={}, transforms={})
    return model_cards.model_card_of(fit, model_rows(kind))


@pytest.mark.parametrize(("row", "kind", "limit_name", "low"), ITERATING)
def test_a_card_saves_and_says_that_a_fit_stopped_at_its_limit_without_converging(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, row: str, kind: str,
        limit_name: str, low: int) -> None:
    monkeypatch.setattr(suite_models, limit_name, low)
    saved, words = shown_card(iterating_card(row, kind), tmp_path)

    names = solver_fits_of(row, kind)
    assert [(each["fit"], each["stop"], each["limit"]) for each in saved["convergence"]] == [
        (name, "limit", low) for name in names]
    assert "without converging" in words
    assert f"limit of {low}" in words
    if "tuning folds" in names:
        assert "tuning fold" in words and "final fit" in words
    if len(names) == 3:
        assert "calibration fold" in words


@pytest.mark.parametrize(("row", "kind"), [("approximate_kernel_svm", "boolean"),
                                           ("linear_svr", "numeric"), ("cox", "time_to_event")])
def test_a_converged_fit_s_card_saves_that_and_never_says_it_stopped_short(
        tmp_path: Path, row: str, kind: str) -> None:
    saved, words = shown_card(iterating_card(row, kind), tmp_path)

    assert [(each["fit"], each["stop"]) for each in saved["convergence"]] == [
        (name, "converged") for name in solver_fits_of(row, kind)]
    assert "without converging" not in words


def test_a_card_names_a_solver_s_own_early_stop_without_blaming_the_limit(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped_by_its_solver(monkeypatch, "ordered_logit")
    saved, words = shown_card(iterating_card("ordered_logit", "ordinal"), tmp_path)

    assert [each["stop"] for each in saved["convergence"]] == ["solver"]
    assert "without converging" in words
    assert "limit of" not in words


def test_a_model_with_no_settings_lists_none() -> None:
    fit, rows = fitted("numeric", "ols")
    assert card_of(fit, rows)["settings"] == []


@pytest.mark.parametrize(("limit", "used", "columns"), [(50_000, 2_160, 360), (803, 803, 133)])
def test_the_kernel_card_distinguishes_real_training_rows_from_the_sample_after_balancing(
        tmp_path: Path, limit: int, used: int, columns: int) -> None:
    model = "approximate_kernel_svm"
    settings = {"rows": limit, "components": 450}
    planted = planted_columns("boolean", rows=1_260)
    planted["part"] = _categories(np.repeat([TRAINING, VALIDATION], [1_200, 60]), PARTS, "part")
    yes = np.arange(1_260) % 10 == 0
    planted["target"] = _categories(yes.astype(int), [False, True], "target")
    rows = suite_models.model_rows_of(planted, "target", "boolean", {"full": ["x1"]},
                                      seed=7, level=0.95, settings={model: settings})
    # Of the 1,200 real Training rows, 120 say yes. Balancing brings both classes to 1,080.
    fit, messages = model_cards.fitted_on_list(
        rows, model, "full", ["x1"], "random_oversampling", settings, np.arange(1_200))
    assert fit is not None, messages
    card = model_cards.model_card_of(fit, rows)
    saved = json.loads(artifacts.write_artifact(card, tmp_path).read_text(encoding="utf-8"))
    assert saved["sample"]["population"] == 1_200
    assert saved["kernel_rows"] == used
    assert saved["kernel_columns"] == columns
    body = report_explore_cards.card_html(replace(card, data=saved),
                                          report_checks.links(rows.level), "boolean")
    words = report_checks.text_of(report_checks.tree_of(body))
    assert "1,200 complete Training rows" in words
    assert "class balancing" in words
    assert f"{number_text(used)} rows to set the column limit" in words
    assert "450 kernel columns" in words
    assert f"{columns} kernel columns" in words
    assert "Fitted on every complete Training row" not in words


def test_the_kernel_card_names_a_single_column_in_the_request_and_fit() -> None:
    model = "approximate_kernel_svm"
    rows = rows_with_settings("boolean", {model: {"components": 1}})
    card = model_cards.model_card_of(quiet_fit(model, rows), rows)
    body = report_explore_cards.card_html(card, report_checks.links(rows.level), "boolean")
    assert "1 kernel columns" not in body
    assert "The fit used 1 kernel column." in body


def test_the_seed_and_the_sample_fitted_on_are_on_the_card() -> None:
    fit, rows = fitted("numeric", "gradient_boosting")
    card = card_of(fit, rows)
    assert card["seed"] == rows.seed
    sample = card["sample"]
    assert (sample["population"], sample["size"], sample["seed"]) == (
        fit.sample.population, fit.sample.size, fit.sample.seed)
    assert sample["method"] == fit.sample.method


def test_a_model_that_streamed_through_every_training_row_states_no_sample() -> None:
    fit, rows = fitted("numeric", "ols")
    assert card_of(fit, rows)["sample"] is None


def test_a_card_says_whether_suite_only_chose_its_model() -> None:
    fit, rows = fitted("numeric", "ols")
    assert card_of(fit, rows)["chosen_by_only"] is False
    chosen = model_cards.model_card_of(fit, rows, chosen_by_only=True)
    assert chosen.data["chosen_by_only"] is True


# --- Closed-form models: the formula, rebuilt by hand -----------------------------------------


@pytest.mark.parametrize(("kind", "row"), CLOSED_FORM)
def test_a_closed_form_card_s_formula_worked_by_hand_gives_the_model_s_prediction(
        kind: str, row: str) -> None:
    fit, rows = fitted(kind, row)
    card = card_of(fit, rows)
    assert card["link"] == LINKS[row]
    positions = checked_positions(rows)
    predicted = suite_models.predictions_of(fit, rows, positions)
    worked = [by_hand(card, rows, int(position)) for position in positions]
    assert worked == pytest.approx(predicted.tolist(), rel=1e-9)


@pytest.mark.parametrize(("kind", "row"), CLOSED_FORM)
def test_a_closed_form_card_writes_its_formula_out_with_every_coefficient(kind: str,
                                                                         row: str) -> None:
    fit, rows = fitted(kind, row)
    card = card_of(fit, rows)
    formula = card["formula"]
    assert "target" in formula
    for name in fit.predictors:
        assert name in formula, name
    for entry in card["coefficients"]:
        assert number_text(abs(entry["coefficient"]), pastable=True) in formula, entry["term"]


def test_a_card_names_the_terms_its_fit_could_not_estimate() -> None:
    fit, rows = fitted("numeric", "ols")
    assert "unestimated" not in card_of(fit, rows)
    table = fit.coefficients.copy()
    table.loc[table["term"] == "x1", "coefficient"] = 0.0
    zero = replace(fit, coefficients=table)
    assert "unestimated" not in card_of(zero, rows)
    assert card_of(replace(zero, aliased_terms=("x1",)), rows)["unestimated"] == ["x1"]


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_each_coefficient_s_interval_is_at_the_run_s_level(level: float) -> None:
    fit, rows = fitted("numeric", "ols", level)
    card = card_of(fit, rows)
    assert card["level"] == level
    table = fit.coefficients.set_index("term")
    assert [entry["term"] for entry in card["coefficients"]] == list(table.index)
    for entry in card["coefficients"]:
        assert entry["coefficient"] == pytest.approx(table.at[entry["term"], "coefficient"])
        assert entry["interval_low"] == pytest.approx(table.at[entry["term"], "interval_low"])
        assert entry["interval_high"] == pytest.approx(table.at[entry["term"],
                                                                "interval_high"])
        assert entry["interval_low"] < entry["coefficient"] < entry["interval_high"]


# --- The shallow tree: its rules give its predictions -----------------------------------------


@pytest.mark.parametrize("kind", ["numeric", "boolean"])
def test_the_tree_s_rules_give_its_predictions(kind: str) -> None:
    fit, rows = fitted(kind, "shallow_tree")
    card = card_of(fit, rows)
    rules = card["rules"]
    assert len(rules) >= 2
    positions = checked_positions(rows)
    predicted = suite_models.predictions_of(fit, rows, positions)
    for position, prediction in zip(positions, predicted, strict=True):
        matched = [rule for rule in rules
                   if all(holds(condition, rows, int(position))
                          for condition in rule["conditions"])]
        assert len(matched) == 1, "each row meets exactly one rule"
        assert matched[0]["prediction"] == pytest.approx(float(prediction), rel=1e-9)


def holds(condition: dict[str, object], rows: suite_models.ModelRows, position: int) -> bool:
    """Whether one row meets one condition of a rule."""
    value = value_of(rows, str(condition["column"]), position)
    if "in" in condition:
        return value in condition["in"]
    if "at_most" in condition:
        return value <= condition["at_most"]
    return value > condition["above"]


def test_each_rule_reads_in_words_naming_its_columns() -> None:
    fit, rows = fitted("numeric", "shallow_tree")
    for rule in card_of(fit, rows)["rules"]:
        assert rule["rule"]
        for condition in rule["conditions"]:
            assert condition["column"] in rule["rule"]


# --- Every other model: versions and permutation importances ----------------------------------


@pytest.mark.parametrize("row", ["ols", "shallow_tree", "gradient_boosting"])
def test_every_model_s_card_holds_the_versions_it_was_fitted_on(row: str) -> None:
    # One with a formula or rules too: its coefficients came from these libraries.
    fit, rows = fitted("numeric", row)
    versions = card_of(fit, rows)["versions"]
    assert versions == dict(run_summary.software_versions())
    for library in ("numpy", "scikit-learn"):
        assert versions[library] == importlib.metadata.version(library)
    assert {"Matrix library", "Processor code", "Threads", "System"} <= set(versions)


@pytest.mark.parametrize("known", [True, False])
def test_a_card_lists_each_version_and_says_why_one_is_not_known(known: bool) -> None:
    fit, rows = fitted("numeric", "ols")
    card = model_cards.model_card_of(fit, rows)
    matrix = "openblas 0.3.27, openblas 0.3.28" if known else run_summary.NOT_KNOWN
    versions = {"numpy": "2.1.3", "Matrix library": matrix, "System": "Linux 6.1 x86_64"}
    shown = replace(card, data=card.data | {"versions": versions})
    body = report_explore_cards.card_html(shown, report_checks.links(rows.level), "numeric")
    for name, version in versions.items():
        assert f"<li>{name}: {version}</li>" in body
    explained = "threadpoolctl package isn't installed" in body and "changes no result" in body
    assert explained is not known


def test_another_model_s_card_holds_permutation_importances_on_a_stated_validation_sample(
        ) -> None:
    fit, rows = fitted("numeric", "gradient_boosting")
    importances = card_of(fit, rows)["importances"]
    validation = int((rows.part == VALIDATION).sum())
    sample = importances["sample"]
    assert (sample["population"], sample["size"]) == (validation, validation), (
        "fewer Validation rows than the stated sample's 20,000 are each read")
    table = importances["table"]
    assert [entry["predictor"] for entry in table] == fit.predictors
    by_name = {entry["predictor"]: entry["importance"] for entry in table}
    assert by_name["x1"] > by_name["x2"] > 0, "x1 moves the Target most"


@pytest.mark.parametrize("row", ["ols", "shallow_tree", "gradient_boosting"])
def test_a_model_card_carries_the_shared_validation_importance_and_intervals(
        row: str, monkeypatch: pytest.MonkeyPatch) -> None:
    fit, rows = fitted("numeric", row)
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    expected = understanding.permutation_importances_of(fit, rows)

    evidence = card_of(fit, rows)["importances"]

    assert evidence["measure"] == expected.measure
    assert evidence["sentences"] == expected.sentences
    assert evidence["sample"]["size"] == expected.sample.size
    assert [(entry["predictor"], entry["importance"],
             entry["interval_low"], entry["interval_high"]) for entry in evidence["table"]] == [
        (entry.predictors[0], entry.importance, entry.interval_low, entry.interval_high)
        for entry in expected.table.itertuples(index=False)]


def test_a_model_card_saves_only_the_importance_resamples_drawn(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = many_predictor_rows(100, 1)
    fit = suite_models.model_row("ols").fit(rows, "full")
    one_unit = replace(rows, units=rows.part)
    evidence = card_of(fit, one_unit)["importances"]
    first = evidence["table"][0]
    assert first["importance"] is not None
    assert first["interval_low"] is first["interval_high"] is None
    refused = model_cards.model_card_of(fit, rows, refusal="Fit failed.")
    no_validation = replace(rows, part=np.where(rows.part == VALIDATION, -1, rows.part))
    empty = card_of(fit, no_validation)["importances"]
    for missing in (evidence, refused.data["importances"], empty):
        assert missing.get("resamples") in (None, 0)

    # The card may be made later, with the usual count restored.
    with monkeypatch.context() as short_walk:
        short_walk.setattr(intervals, "RESAMPLES", 20)
        measured = understanding.permutation_importances_of(fit, rows)
    reused = model_cards.model_card_of(fit, rows, importances=measured)
    assert reused.data["importances"].get("resamples") == 20
    assert card_of(fit, rows)["importances"]["resamples"] == 500


@pytest.mark.parametrize("argument", ["not_measured", "refusal"])
def test_a_card_told_why_importance_was_not_measured_never_measures_it(
        argument: str, monkeypatch: pytest.MonkeyPatch) -> None:
    fit, rows = fitted("numeric", "ols")
    whole = card_of(fit, rows)

    def measured_again(*_: object, **__: object) -> None:
        raise AssertionError("the card measured an importance its caller left out")

    monkeypatch.setattr(understanding, "permutation_importances_of", measured_again)
    monkeypatch.setattr(model_cards, "permutation_importances_of", measured_again,
                        raising=False)
    why = "It is outside the leaderboard's slots."
    card = json.loads(json.dumps(
        model_cards.model_card_of(fit, rows, **{argument: why}).data, allow_nan=False))

    assert card["importances"]["table"] == []
    assert card["importances"]["not_measured"] == why
    assert json.dumps(card).count(why) == 1, "the reason is saved in one place"
    for part in ("formula", "coefficients", "predictors", "settings"):
        assert card[part] == whole[part], part
    assert "not_measured" not in whole["importances"]


def test_a_model_card_says_when_importance_has_no_complete_validation_rows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    fit, rows = fitted("numeric", "ols")
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    part = np.where(rows.part == VALIDATION, -1, rows.part)

    evidence = card_of(fit, replace(rows, part=part))["importances"]

    assert evidence["sample"]["size"] == 0
    assert evidence["table"] == []
    assert "complete validation rows" in " ".join(evidence["sentences"]).lower()


def cards_job(row_count: int, model_count: int) -> Callable[[], None]:
    """Fit before measuring, with one numeric Predictor and a capped Validation sample."""
    rows = many_predictor_rows(row_count, 1)
    fitted = suite_models.model_row("ols").fit(rows, "full")
    models = [replace(fitted, name=f"ols (fit {index})") for index in range(model_count)]

    def read_cards() -> None:
        for model in models:
            evidence = model_cards.model_card_of(model, rows).data["importances"]
            assert evidence["sample"]["size"] == 20_000
            assert len(evidence["table"]) == 1

    return read_cards


@pytest.mark.scaling
@pytest.mark.slow
def test_model_card_importance_runtime_scales_with_model_count_and_rows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 12)
    scaling.check_time_scales(lambda count: cards_job(scaling.ROWS[0], count), (4, 8))
    scaling.check_time_scales(lambda rows: cards_job(rows, 4), scaling.ROWS)


@pytest.mark.scaling
def test_model_card_importance_peak_stays_flat_as_models_double(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 12)
    scaling.check_peak_flat(lambda count: cards_job(scaling.ROWS[0], count), (4, 8))


# --- The Statistics guide entry ---------------------------------------------------------------


GUIDE_ENTRY = Path(__file__).resolve().parents[2] / "docs" / "guide" / (
    "permutation-importance.md")


def test_the_guide_entry_says_how_permutation_importance_is_measured_and_on_what() -> None:
    text = GUIDE_ENTRY.read_text(encoding="utf-8")
    entry = build_guide.entry_of("permutation-importance", text)
    assert entry.name == "permutation-importance"
    for words in ("shuffl", "Validation", "20,000", "Model card"):
        assert words in text, words


# --- A Bayesian network's card: each Node's formula -------------------------------------------


def test_a_bayesian_network_card_writes_each_node_s_formula_on_its_parents() -> None:
    rng = np.random.default_rng(183)
    distance, traffic, noise1, noise2 = rng.normal(size=(4, 1500))
    delay = 1.5 * distance - 2 * traffic + 0.2 * noise1
    cost = 2 + 3 * delay + 0.2 * noise2
    columns = split_columns({"distance": distance, "traffic": traffic, "delay": delay,
                             "cost": cost})
    graph = drawn_graph({"Route": ["distance", "traffic"], "Trip": ["delay"],
                         "Expense": ["cost"]},
                        [("Route", "Trip"), ("Trip", "Expense")])
    network = bayesian_network.fit_network(columns, graph, keep_rows_for="cost")
    rows = network.target_rows
    assert rows is not None
    fit = suite_models.model_row(bayesian_network.MODEL).fit(
        replace(rows, graph_regression=network.fits["cost"]), "full")
    card = json.loads(json.dumps(
        model_cards.model_card_of(fit, rows, network=network).data, allow_nan=False))
    nodes = {node["column"]: node for node in card["nodes"]}
    assert set(nodes) == set(network.fits), "one formula per fitted Node column"
    for column, node_fit in network.fits.items():
        node = nodes[column]
        assert node["parents"] == node_fit.predictors, column
        assert node["model"] == node_fit.row, column
        assert isinstance(node["formula"], str) and column in node["formula"], column
        for parent in node_fit.predictors:
            assert parent in node["formula"], (column, parent)
            (term,) = [entry for entry in node["coefficients"] if entry["term"] == parent]
            assert term["coefficient"] == pytest.approx(coefficient(node_fit, parent)), parent
    assert nodes["delay"]["parents"] == ["distance", "traffic"]
    assert nodes["cost"]["parents"] == ["delay"]


# --- The beginner readers' stops (0.5 build ticket 66) ---------------------------------------


def test_a_card_says_what_to_do_with_a_fit_that_did_not_converge_and_what_its_scores_are(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 65's reader, stops 1 and 2: "with care" gave no action, and nothing said why a solver
    # gives up. The guide entries' words: the scores measure the model as it was fitted.
    stopped_by_its_solver(monkeypatch, "ordered_logit")
    _, words = shown_card(iterating_card("ordered_logit", "ordinal"), tmp_path)

    assert "with care" not in words
    assert "as it was fitted" in words, words
    assert re.search(r"\bsolver\b[^.]*\b(?:because|since|when|where)\b"
                     r"|\b[Aa] solver (?:can|may)\b", words), words
    assert re.search(r"\b(?:compare|choose|prefer|rest)\b", words), "what to do"


def test_a_card_says_the_fit_was_not_saved_before_its_importance() -> None:
    # 62's reader, stop 10: a ruled-out fit's two reasons stand together.
    fit, rows = fitted("numeric", "ols")
    card = model_cards.model_card_of(fit, rows)
    body = report_explore_cards.card_html(
        replace(card, data={**card.data, "not_saved": True}), report_checks.links(rows.level),
        "numeric")
    words = report_checks.text_of(report_checks.tree_of(body))
    assert words.index("did not save this fit") < words.index("Permutation importance on")


def test_a_refused_knn_s_card_opens_with_the_refusal_and_links_what_explains_it() -> None:
    # 54's reader, stops 3 and 6.
    fit, rows = fitted("numeric", "knn")
    links = replace(report_checks.links(rows.level), guide_titles={
        "target-gate": "Target gate", "shuffle-test": "Shuffle test"})
    for by_check in (True, False):
        card = model_cards.model_card_of(fit, rows, refusal="The search refused this model.",
                                         refused_by_neighbour_check=by_check)
        body = report_explore_cards.card_html(card, links, "numeric")
        assert body.index("The search refused this model.") < body.index("Its Predictors")
        for entry in ("target-gate", "shuffle-test"):
            # A model another comparison dropped links neither (66's reader, stop 2).
            assert (f'href="#guide-{entry}"' in body) == by_check, entry


def test_the_baseline_card_s_json_gives_the_report_s_reason() -> None:
    # 62's reader, stop 14: the JSON blamed the leaderboard's slots.
    fit, rows = fitted("numeric", "baseline")
    card = model_cards.model_card_of(fit, rows,
                                     not_measured="This fit ranks below the top 10 slots.")
    assert "no Predictor" in card.data["importances"]["not_measured"]
