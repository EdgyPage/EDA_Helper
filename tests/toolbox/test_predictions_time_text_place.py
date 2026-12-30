"""Prediction with the models of a time-to-event Target, a free-text Predictor and paired
coordinates, `eda_helper/predictions.py` and `eda_helper/model_cards.py`, after the run:
`run.model(target, model, predictors)` loads each, and `predict` replays it on new Raw rows.

- **cox** has a Model card like every other model: a JSON copy in the Data packet, the hash of
  its saved file, its Predictors in order, each term's coefficient with its interval and the
  Training mean it is centred on, and the baseline's share without the event at each horizon,
  so a Unit's share can be worked by hand: the baseline's share raised to e to the power of
  its terms times their coefficients. Its prediction table gives each new row's share without
  the event at each horizon, `share_without_event_<days>_days`, the same shares the run
  scored on its Validation part.
- **A free-text and a location Predictor's features** (the bag of words and TF-IDF; the
  distance between locations, the nearest site, the sites within a radius and the clusters)
  are replayed on new rows from what Training fitted, so the saved model predicts the run's
  Validation rows exactly as the run did.

Each run is a short explore run to its end on a synthetic Study the test makes, the churn,
comments and places of the tests of time-to-event and of the text and locations parts."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import (features, model_cards, paths, predictions, report_explore_cards,
                        suite_models, survival)
from eda_helper.clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, open_clean_dataset
from eda_helper.read import raw_chunks
from eda_helper.run import Run
import report_checks
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           new_explore_run, opened_run, prepared_study, printed_by,
                           stub_report_in_place)
from test_report_explore_features import COORDINATES, SITES, commented_orders, placed_orders
from test_steps_explore_time_to_event import HORIZONS, NAME, PREDICTORS, TARGET, churn_table

# The planted churn: each dollar of monthly spend raises the log hazard by a tenth of log 1.5.
SPEND_LOG_HAZARD = math.log(1.5) / 10
SHARES = [f"share_without_event_{day}_days" for day in HORIZONS]


@dataclass(frozen=True)
class FinishedRun:
    """A finished explore run: its Study's folder, its own and its slug."""

    study_folder: Path
    run_folder: Path
    slug: str


def finished(folder: Path, slug: str, targets: dict[str, list[str]],
             change: Callable[[dict[str, object]], None]) -> FinishedRun:
    """A new explore run `slug` of the prepared Study in `folder`, its Run file changed by
    `change`, run to its end accepting its Proposals, with a stub Report."""
    run = new_explore_run(folder, targets, slug=slug)
    edit_run_file(run._folder, change)
    run = opened_run(folder, slug)
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(run, decide_warned)
    return FinishedRun(study_folder=folder, run_folder=run._folder, slug=slug)


def opened(run: FinishedRun) -> Run:
    return opened_run(run.study_folder, run.slug)


def model_of(run: FinishedRun, target: str, model: str, predictors: str = "full"
             ) -> tuple[predictions.FittedModel, str]:
    """`run.model(target, model, predictors)` on the finished run, and what it printed."""
    found = []
    printed = printed_by(lambda: found.append(opened(run).model(target, model, predictors)))
    return found[0], printed


def predicted(fitted: predictions.FittedModel, raw: pd.DataFrame, folder: Path) -> pd.DataFrame:
    """The prediction table `fitted.predict` writes for the Raw rows `raw`."""
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / "new_rows.csv"
    raw.to_csv(source, index=False)
    written = []
    printed_by(lambda: written.append(fitted.predict(source)))
    return pd.concat([chunk for _, chunk in raw_chunks([written[0]])], ignore_index=True)


def numbers(column: pd.Series) -> np.ndarray:
    return pd.to_numeric(column, errors="coerce").to_numpy(dtype=float)


# --- cox: its Model card and its prediction table ---------------------------------------------


@pytest.fixture(scope="module")
def churn(tmp_path_factory: pytest.TempPathFactory) -> FinishedRun:
    """The churn Study prepared and explored to its end, its one Target the time from signup
    to churn."""
    folder = prepared_study(tmp_path_factory.mktemp("churn") / "study",
                            raw={"customers.csv": churn_table()}, date_column="signup_date")

    def time_to_event_target(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [
            {"target": dict(TARGET), "predictors": list(PREDICTORS), "notes": ""}]

    return finished(folder, "churn", {}, time_to_event_target)


def noted_customers() -> pd.DataFrame:
    """The churn customers, each with a free-text note."""
    table = churn_table()
    return table.assign(note=[f"called about plan {index % 7} on day {index}"
                              for index in range(len(table))])


@pytest.fixture(scope="module")
def noted(tmp_path_factory: pytest.TempPathFactory) -> FinishedRun:
    """The churn Study with a free-text note on each customer, explored to its end, the note
    offered to the time-to-event Target beside its Predictors."""
    folder = prepared_study(tmp_path_factory.mktemp("noted") / "study",
                            raw={"customers.csv": noted_customers()},
                            date_column="signup_date")

    def time_to_event_target(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [
            {"target": dict(TARGET), "predictors": [*PREDICTORS, "note"], "notes": ""}]

    return finished(folder, "noted", {}, time_to_event_target)


def cox_card(churn: FinishedRun) -> dict[str, object]:
    fitted, _ = model_of(churn, NAME, "cox")
    return fitted.card


def new_customers(rows: int) -> pd.DataFrame:
    """The first `rows` churn customers as new Raw rows: without their churn date."""
    return churn_table().iloc[:rows].drop(columns=["churn_date"])


def validation_rows(run: FinishedRun, card: dict[str, object]) -> np.ndarray:
    """The positions of the Clean dataset's Validation rows the run kept, which are the Raw
    rows' positions too."""
    columns = open_clean_dataset(run.run_folder.parent / str(card["dataset"]))
    kept = columns[PART_COLUMN].astype(str).to_numpy() == "validation"
    if LEFT_OUT_COLUMN in columns:
        kept &= ~np.asarray(columns[LEFT_OUT_COLUMN], dtype=bool)
    return np.flatnonzero(kept)


def test_the_run_saves_cox_and_loads_it_with_its_model_card(churn: FinishedRun) -> None:
    fitted, printed = model_of(churn, NAME, "cox")
    assert "loaded" in printed.lower(), printed
    card = fitted.card
    assert (card["target"], card["model"], card["predictor_set"]) == (NAME, "cox", "full")
    assert [entry["name"] for entry in card["predictors"]] == PREDICTORS
    hashes = json.loads((churn.run_folder / "models" / "models.json").read_text(
        encoding="utf-8"))
    assert card["sha256"] in hashes.values()


def test_the_run_writes_cox_s_weights_beside_its_saved_file(churn: FinishedRun) -> None:
    (file,) = (churn.run_folder / "models").rglob(f"model-{cox_card(churn)['number']}.pkl")
    assert cox_card(churn)["weight_files"] == {
        beside.name: hashlib.sha256(beside.read_bytes()).hexdigest()
        for beside in (file.with_suffix(".npz"), file.with_suffix(".json"))}


def test_cox_s_card_has_its_json_copy_in_the_data_packet(churn: FinishedRun) -> None:
    card = cox_card(churn)
    copies = [json.loads(path.read_text(encoding="utf-8"))
              for path in (churn.run_folder / "packet").rglob("*cox-full.json")]
    assert card in copies, [copy.get("model") for copy in copies]


def test_cox_s_card_holds_each_coefficient_with_its_interval_and_centre(
        churn: FinishedRun) -> None:
    card = cox_card(churn)
    terms = {entry["term"]: entry for entry in card["coefficients"]}
    assert "monthly_spend" in terms
    assert {term for term in terms if term.startswith("region=")}, sorted(terms)
    for entry in terms.values():
        assert entry["interval_low"] < entry["coefficient"] < entry["interval_high"], entry
    spend = terms["monthly_spend"]
    assert spend["interval_low"] < SPEND_LOG_HAZARD < spend["interval_high"], spend
    # Spend is drawn around 50 dollars, so its Training mean, the term's centre, is near it.
    assert spend["centre"] == pytest.approx(50, abs=2)
    assert "monthly_spend" in card["formula"]
    assert card["first_levels"]["region"] not in {term.partition("=")[2] for term in terms}


def test_cox_s_card_holds_the_baseline_s_share_without_the_event_at_each_horizon(
        churn: FinishedRun) -> None:
    baseline = cox_card(churn)["baseline"]
    assert [entry["horizon"] for entry in baseline] == HORIZONS
    shares = [entry["share"] for entry in baseline]
    assert all(0 < share < 1 for share in shares), shares
    assert shares == sorted(shares, reverse=True)


def test_printing_cox_shows_its_card_in_plain_words(churn: FinishedRun) -> None:
    fitted, _ = model_of(churn, NAME, "cox")
    shown = str(fitted)
    assert "cox" in shown and NAME in shown
    assert "monthly_spend" in shown


def test_cox_predicts_the_share_without_the_event_at_each_horizon(
        churn: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(churn, NAME, "cox")
    raw = new_customers(200)
    table = predicted(fitted, raw, tmp_path)
    assert table["row"].tolist() == list(map(str, range(1, len(raw) + 1)))
    assert set(SHARES) <= set(table.columns), list(table.columns)
    shares = np.column_stack([numbers(table[column]) for column in SHARES])
    assert np.isfinite(shares).all()
    assert ((shares > 0) & (shares < 1)).all()
    # A share without the event can only fall as the horizon grows.
    assert (np.diff(shares, axis=1) <= 0).all()


def test_each_predicted_share_is_the_card_s_formula_worked_by_hand(
        churn: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(churn, NAME, "cox")
    card = fitted.card
    raw = new_customers(50)
    table = predicted(fitted, raw, tmp_path)
    risk = np.zeros(len(raw))
    for entry in card["coefficients"]:
        name, _, level = entry["term"].partition("=")
        values = ((raw[name] == level).to_numpy(dtype=float) if level
                  else raw[name].to_numpy(dtype=float))
        risk += entry["coefficient"] * (values - entry["centre"])
    for entry, column in zip(card["baseline"], SHARES, strict=True):
        np.testing.assert_allclose(numbers(table[column]),
                                   entry["share"] ** np.exp(risk), rtol=1e-9, atol=1e-12)


def test_cox_predicts_the_validation_rows_as_the_run_scored_them(
        churn: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(churn, NAME, "cox")
    positions = validation_rows(churn, fitted.card)
    raw = churn_table().iloc[positions].drop(columns=["churn_date"])
    table = predicted(fitted, raw, tmp_path)
    (path,) = (churn.run_folder / "packet").rglob("horizon-calibration*.csv")
    calibration = pd.concat([chunk for _, chunk in raw_chunks([path])], ignore_index=True)
    scored = calibration[calibration["model"] == "cox (full)"]
    run_s = dict(zip(numbers(scored["horizon"]).astype(int), numbers(scored["predicted"]),
                     strict=True))
    for day, column in zip(HORIZONS, SHARES, strict=True):
        assert numbers(table[column]).mean() == pytest.approx(run_s[day], rel=1e-9), day


def test_a_new_row_cox_can_t_read_has_blank_shares_and_a_reason(
        churn: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(churn, NAME, "cox")
    raw = new_customers(20)
    raw.loc[raw.index[3], "monthly_spend"] = np.nan
    table = predicted(fitted, raw, tmp_path)
    assert table.loc[3, SHARES].isna().all(), table.loc[3, SHARES].tolist()
    assert "monthly_spend" in table.loc[3, "check_this_row"]
    assert np.isfinite(numbers(table.loc[[0, 1, 2], SHARES[0]])).all()


def test_a_level_training_never_saw_has_blank_shares_where_cox_pooled_no_level(
        churn: FinishedRun, tmp_path: Path) -> None:
    # The churn regions are four common levels, so cox pools none: it has no 'Other' to read
    # 'mars' as, and blanks the row rather than reading it as the first level.
    fitted, _ = model_of(churn, NAME, "cox")
    raw = new_customers(10)
    raw.loc[raw.index[2], "region"] = "mars"
    table = predicted(fitted, raw, tmp_path)
    assert table.loc[2, SHARES].isna().all(), table.loc[2, SHARES].tolist()
    reason = table.loc[2, "check_this_row"]
    assert "level 'mars' of region not seen in Training" in reason
    assert "read as" not in reason
    assert np.isfinite(numbers(table.loc[[0, 1, 3], SHARES[0]])).all()


def test_a_missing_category_cox_never_saw_missing_has_blank_shares_and_a_reason(
        churn: FinishedRun, tmp_path: Path) -> None:
    # No Training region is missing, so no fill reads a missing one: its shares are blank.
    fitted, _ = model_of(churn, NAME, "cox")
    raw = new_customers(10)
    raw.loc[raw.index[4], "region"] = None
    table = predicted(fitted, raw, tmp_path)
    assert table.loc[4, SHARES].isna().all(), table.loc[4, SHARES].tolist()
    assert "region missing" in table.loc[4, "check_this_row"]
    assert np.isfinite(numbers(table.loc[[0, 1, 2, 3], SHARES[0]])).all()


def test_cox_reads_an_unseen_level_as_other_and_a_missing_one_as_its_level_where_it_can(
        ) -> None:
    # 'rare' has too few Training rows and is pooled into 'Other'; some plans are missing on
    # Training, so a missing plan is its own level, as the other models' fill reads it.
    rng = np.random.default_rng(29)
    rows = 1_200
    plan = pd.Series(rng.choice(["a", "b"], rows), dtype="object")
    plan[:40] = "rare"
    plan[40:300] = None
    table = pd.DataFrame({"days": rng.exponential(300, rows).round() + 1,
                          "ended": rng.random(rows) < 0.7, "plan": plan})
    durations = survival.durations_of(table, {"duration": "days", "event": "ended"})
    fits, _ = suite_models.time_to_event_fits_of(
        durations, {"plan": table["plan"]}, {"full": ["plan"]}, {"plan": "categorical"},
        np.ones(rows, dtype=bool), level=0.95)
    (fit,) = [each.saved for each in fits if each.saved is not None]
    assert fit.estimator.terms.categories["plan"].pooled == ["rare"]
    new = {"plan": pd.Series(["a", "mars", None], dtype="string")}
    reasons = predictions._Reasons(counts=Counter(), pieces=[])
    blank = predictions._note_unread_terms(fit.estimator.terms, new, reasons)
    assert blank.tolist() == [False, False, False]
    because = predictions._reasons_text(reasons, pd.RangeIndex(3)).tolist()
    assert because[1] == "level 'mars' of plan not seen in Training, read as 'Other'"
    assert because[2] == "plan missing, filled with (missing)"


def test_a_day_past_the_last_one_training_followed_has_blank_shares_and_a_reason(
        churn: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(churn, NAME, "cox")
    cox = fitted._fit.estimator
    short = replace(fitted, _fit=replace(fitted._fit, estimator=replace(
        cox, baseline=cox.baseline | {365: math.nan})))
    raw = new_customers(10)
    raw.loc[raw.index[3], "monthly_spend"] = np.nan
    table = predicted(short, raw, tmp_path)
    assert table[SHARES[2]].isna().all()
    readable = table.index != 3
    assert np.isfinite(numbers(table.loc[readable, SHARES[1]])).all()
    why = "no share at 365 days, which is past the last day a Training Unit was followed"
    assert (table.loc[readable, "check_this_row"] == why).all(), table["check_this_row"]
    assert "365" not in table.loc[3, "check_this_row"]


def test_a_cox_file_the_libraries_can_t_read_is_fitted_again_and_predicts_the_same(
        churn: FinishedRun, tmp_path: Path) -> None:
    loaded, _ = model_of(churn, NAME, "cox")
    raw = new_customers(100)
    expected = predicted(loaded, raw, tmp_path / "loaded")
    folder = tmp_path / "study"
    shutil.copytree(churn.study_folder, folder)
    copy = FinishedRun(study_folder=folder, run_folder=folder / churn.run_folder.name,
                       slug=churn.slug)
    index = copy.run_folder / "models" / "models.json"
    hashes = json.loads(index.read_text(encoding="utf-8"))
    (saved,) = [name for name in hashes
                if name.endswith(f"/model-{cox_card(copy)['number']}.pkl")]
    path = copy.run_folder / "models" / saved
    path.write_bytes(b"unreadable model file")
    sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    hashes[saved] = sha256
    index.write_text(json.dumps(hashes), encoding="utf-8")
    (card_path,) = (copy.run_folder / "packet" / "model-card").glob("*cox-full.json")
    card = json.loads(card_path.read_text(encoding="utf-8"))
    card_path.write_text(json.dumps(card | {"sha256": sha256}), encoding="utf-8")
    again, printed = model_of(copy, NAME, "cox")
    assert "again" in printed, printed
    table = predicted(again, raw, tmp_path / "again")
    for column in SHARES:
        np.testing.assert_allclose(numbers(table[column]), numbers(expected[column]),
                                   rtol=1e-9)


def test_a_cox_card_holds_no_share_past_the_last_day_followed_and_is_rebuilt() -> None:
    rng = np.random.default_rng(30)
    group = pd.Series(rng.normal(size=300))
    days = np.ceil(rng.exponential(100, 300))
    durations = survival.durations_of(
        pd.DataFrame({"days": np.minimum(days, 120), "ended": days <= 120}),
        {"duration": "days", "event": "ended"})
    fits, _ = suite_models.time_to_event_fits_of(
        durations, {"group": group}, {"full": ["group"]}, {"group": "numeric"},
        np.ones(300, dtype=bool), level=0.95)
    (fit,) = [each.saved for each in fits if each.saved is not None]
    card = json.loads(json.dumps(model_cards.cox_card_of(
        fit, target="days", dataset="clean", seed=1, level=0.95, chosen_by_only=False,
        lineage={}, transforms={}).data, allow_nan=False))
    assert [entry["share"] is None for entry in card["baseline"]] == [False, False, True]
    assert math.isnan(model_cards.cox_fit_of(card).estimator.baseline[365])
    shown = report_explore_cards._cox_formula_html(card, report_checks.links())
    assert "past the last day a Training Unit was followed" in shown
    assert "nan" not in shown.lower().replace("nance", "")


def test_a_cox_card_rebuilds_terms_whose_predictor_names_hold_an_equals_sign() -> None:
    # "plan" at level "b=x" and "plan=b" at level "x" both write the term "plan=b=x", so the
    # card's (Predictor, level) pairs, not its term text, rebuild them.
    rng = np.random.default_rng(29)
    rows = 1_200
    table = pd.DataFrame({"days": rng.exponential(300, rows).round() + 1,
                          "ended": rng.random(rows) < 0.7,
                          "plan": rng.choice(["a", "b=x"], rows),
                          "plan=b": rng.choice(["x", "y"], rows)})
    durations = survival.durations_of(table, {"duration": "days", "event": "ended"})
    columns = {name: table[name] for name in ["plan", "plan=b"]}
    fits, _ = suite_models.time_to_event_fits_of(
        durations, columns, {"full": ["plan", "plan=b"]},
        {"plan": "categorical", "plan=b": "categorical"}, np.ones(rows, dtype=bool), level=0.95)
    (fit,) = [each.saved for each in fits if each.saved is not None]
    card = json.loads(json.dumps(model_cards.cox_card_of(
        fit, target="days", dataset="clean", seed=1, level=0.95, chosen_by_only=False,
        lineage={}, transforms={}).data))
    assert [(entry["predictor"], entry["level"]) for entry in card["coefficients"]] == [
        ("plan", "b=x"), ("plan=b", "y")]
    rebuilt = model_cards.cox_fit_of(card).estimator
    shares = rebuilt.shares_of(rebuilt.risk_of(rebuilt.terms.design_of(columns)))
    for day, values in fit.estimator.shares_of(
            fit.estimator.risk_of(fit.estimator.terms.design_of(columns))).items():
        np.testing.assert_allclose(shares[day], values, rtol=1e-12)


def test_cox_reads_no_free_text_predictor_and_makes_no_rote_feature(
        noted: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(noted, NAME, "cox")
    assert [entry["name"] for entry in fitted.card["predictors"]] == PREDICTORS
    assert "features" not in fitted.card
    raw = noted_customers().iloc[:30].drop(columns=["churn_date"])
    table = predicted(fitted, raw, tmp_path)
    assert np.isfinite(numbers(table[SHARES[0]])).all()


def test_predict_s_help_names_the_time_to_event_table_s_columns() -> None:
    help_text = predictions.FittedModel.predict.__doc__
    assert "share_without_event_" in help_text
    assert "horizon" in help_text


# --- Text and location features replayed on new rows ------------------------------------------


@pytest.fixture(scope="module")
def commented(tmp_path_factory: pytest.TempPathFactory) -> FinishedRun:
    """The comments Study explored to its end: late by site and the free-text comment, its
    bag of words accepted and its TF-IDF named, fitted by the shallow tree (Logit, also
    named, leaves out its fit on these few repeated phrases)."""
    folder = prepared_study(tmp_path_factory.mktemp("comments") / "study",
                            raw={"orders.csv": commented_orders()})

    def tree_and_logit_with_tfidf(content: dict[str, object]) -> None:
        content["suite"].update(only=["baseline", "logit", "shallow_tree"])
        content["columns"]["features"] = {"tfidf": ["comment"]}

    return finished(
        folder, "comments", {"late": ["site", "comment"]}, tree_and_logit_with_tfidf
    )


@pytest.fixture(scope="module")
def placed(tmp_path_factory: pytest.TempPathFactory) -> FinishedRun:
    """The places Study, with its sites file, explored to its end: wait_days by channel and
    two paired locations, with a radius and the store's clusters named, fitted by OLS."""
    folder = prepared_study(tmp_path_factory.mktemp("places") / "study",
                            raw={"orders.csv": placed_orders()})
    SITES.to_csv(folder / paths.SITES_FILE, index=False)

    def pair_and_name(content: dict[str, object]) -> None:
        content["suite"].update(only=["baseline", "ols"])
        content["columns"]["locations"] = [
            {"name": "store", "lat": "store_lat", "lon": "store_lon"},
            {"name": "depot", "lat": "depot_lat", "lon": "depot_lon"}]
        content["columns"]["features"] = {"radius_km": 25, "location_clusters": {"store": 4}}

    return finished(folder, "places", {"wait_days": ["channel", *COORDINATES]}, pair_and_name)


def replays_validation(run: FinishedRun, raw: pd.DataFrame, target: str, model: str,
                       tmp_path: Path) -> predictions.FittedModel:
    """Check `model` of `target` predicts the Raw rows of the run's Validation part as the
    run's own fit did; return the loaded model."""
    fitted, _ = model_of(run, target, model)
    rows = predictions.read_model_rows(run.run_folder, fitted.card)
    positions = np.flatnonzero(rows.part == suite_models.VALIDATION)
    table = predicted(fitted, raw.iloc[positions].drop(columns=[target]), tmp_path)
    expected = suite_models.predictions_of(fitted._fit, rows, positions)
    column = "chance_yes" if target == "late" else "prediction"
    np.testing.assert_allclose(numbers(table[column]), expected, rtol=1e-9, atol=1e-12)
    return fitted


def test_a_text_predictor_s_features_are_replayed_on_new_rows_as_training_fitted_them(
        commented: FinishedRun, tmp_path: Path) -> None:
    fitted = replays_validation(commented, commented_orders(), "late", "shallow_tree",
                                tmp_path)
    kinds = {item["kind"] for item in fitted.card["features"]}
    assert {features.BAG_OF_WORDS, features.TFIDF} <= kinds, kinds


def test_a_text_predictor_s_features_are_replayed_on_rows_the_run_never_read(
        commented: FinishedRun, tmp_path: Path) -> None:
    # The Validation rows with comments the run never saw: the run's own design, rebuilt on
    # the Clean dataset with those comments (`model_cards.design_of`), predicts them as the
    # saved model does on the new Raw rows.
    fitted, _ = model_of(commented, "late", "shallow_tree")
    columns = open_clean_dataset(commented.run_folder.parent / str(fitted.card["dataset"]))
    positions = np.flatnonzero(columns[PART_COLUMN].astype(str).to_numpy() == "validation")
    unseen = [f"a new parcel came damaged for customer {row}" if row % 2 else
              f"a new box came dry for customer {row}" for row in positions]
    comment = columns["comment"].astype(object).copy()
    comment.iloc[positions] = unseen
    rows = model_cards.design_of(fitted.card, {**columns, "comment": comment.astype("string")})
    assert np.array_equal(np.flatnonzero(rows.part == suite_models.VALIDATION), positions)
    expected = suite_models.predictions_of(fitted._fit, rows, positions)
    raw = commented_orders().iloc[positions].drop(columns=["late"]).assign(comment=unseen)
    table = predicted(fitted, raw, tmp_path)
    np.testing.assert_allclose(numbers(table["chance_yes"]), expected, rtol=1e-9, atol=1e-12)


def test_a_location_s_features_are_replayed_on_new_rows_as_training_fitted_them(
        placed: FinishedRun, tmp_path: Path) -> None:
    fitted = replays_validation(placed, placed_orders(), "wait_days", "ols", tmp_path)
    kinds = {item["kind"] for item in fitted.card["features"]}
    assert {features.DISTANCE_BETWEEN, features.NEAREST_SITE, features.SITES_WITHIN,
            features.LOCATION_CLUSTERS} <= kinds, kinds
