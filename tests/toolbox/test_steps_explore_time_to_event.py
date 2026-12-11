"""A time-to-event Target through explore: a synthetic churn Study, prepared and explored to
its Report, with the grid's rows (Kaplan-Meier by level with the log-rank test for a category
Predictor, a one-term Cox for a number Predictor, each with the restricted mean difference and
the hazard ratio), the Report's time-to-event part (curves, medians, shares at horizons and
the censoring sentence), the Segments' reading of how long until the event happens, and the
models step's Cox model against the Kaplan-Meier baseline, scored on the Validation part by
Harrell's C and by its calibration at each horizon.

The churn is planted: north's customers churn at half the others' rate, and each 10 dollars
more of monthly spend raises the rate by half. Customers who hadn't churned by the data's end
have no churn date, so their follow-up is censored there."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
import pytest

from eda_helper import report
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import ArtifactData, StepResult
from eda_helper.run_file import target_name

from explore_walks import (
    Written, edit_run_file, fewer_resamples, go_to_the_end, decide_warned, new_explore_run,
    opened_run, prepared_study, report_written,
)

CUSTOMERS = 3_000
TARGET = {"start": "signup_date", "end": "churn_date"}
NAME = target_name(TARGET)
PREDICTORS = ["region", "monthly_spend"]
REGIONS = ["north", "south", "east", "west"]
FIRST_SIGNUP = pd.Timestamp("2023-01-01")
DATA_END = pd.Timestamp("2025-06-30")
# The horizons, in days, a time-to-event model's calibration is read at by default.
HORIZONS = [30, 90, 365]
# The planted daily churn rate: a base, halved in the north, times 1.5 for each 10 dollars of
# monthly spend above 50.
BASE_RATE = 1 / 400
NORTH_RATIO = 0.5
SPEND_RATIO_PER_10 = 1.5


def churn_table(seed: int = 21) -> pd.DataFrame:
    """CUSTOMERS customers, each with a signup date, a churn date (missing for those who
    hadn't churned by DATA_END), a region and a monthly spend, the churn planted as the
    module says."""
    rng = np.random.default_rng(seed)
    region = rng.choice(REGIONS, size=CUSTOMERS)
    spend = np.round(rng.normal(50, 12, size=CUSTOMERS), 2)
    signup = FIRST_SIGNUP + pd.to_timedelta(rng.integers(0, 640, size=CUSTOMERS), unit="D")
    rate = (BASE_RATE * np.where(region == "north", NORTH_RATIO, 1.0)
            * SPEND_RATIO_PER_10 ** ((spend - 50) / 10))
    days = np.ceil(rng.exponential(1 / rate))
    churn = signup + pd.to_timedelta(days, unit="D")
    churned = churn <= DATA_END
    return pd.DataFrame({
        "customer_id": [f"c{index:05d}" for index in range(CUSTOMERS)],
        "signup_date": signup.strftime("%Y-%m-%d"),
        "churn_date": pd.Series(churn.strftime("%Y-%m-%d")).where(churned, None),
        "region": region,
        "monthly_spend": spend,
    })


@pytest.fixture(scope="module")
def churned(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The churn Study prepared and explored to its end, Grouping by region, and the Report
    the runner writes from its Checkpoints with the step results it was written from."""
    folder = prepared_study(tmp_path_factory.mktemp("churn") / "study",
                            raw={"customers.csv": churn_table()}, date_column="signup_date")
    run = new_explore_run(folder, {}, slug="churn", grouping=["region"])

    def time_to_event_target(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [
            {"target": dict(TARGET), "predictors": list(PREDICTORS), "notes": ""}]

    edit_run_file(run._folder, time_to_event_target)
    run = opened_run(folder, "churn")
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    return report_written(run._folder)


def _grid(written: Written) -> StepResult:
    return written.inputs.earlier["predictors_against_targets"]


def _part(written: Written, key: str) -> str:
    """The HTML of the Target's part `key`, from its heading to the next part's heading."""
    anchor = f'id="{report.target_anchor_of(NAME)}-{key}"'
    assert anchor in written.text, f"the Report has no {key} part for {NAME}"
    after = written.text.split(anchor, 1)[1]
    return re.split(r'<h3 id="target-', after, maxsplit=1)[0]


# --- The grid's rows --------------------------------------------------------------------------


def test_the_grid_reads_a_category_predictor_by_log_rank_and_a_number_one_by_cox(
        churned: Written) -> None:
    entries = [entry for entry in _grid(churned).ledger_entries if entry.target == NAME]
    by_predictor = {predictor: [entry for entry in entries if predictor in entry.columns]
                    for predictor in PREDICTORS}
    assert any("log-rank" in entry.method.lower() for entry in by_predictor["region"]), (
        [entry.method for entry in by_predictor["region"]])
    assert any("cox" in entry.method.lower() for entry in by_predictor["monthly_spend"]), (
        [entry.method for entry in by_predictor["monthly_spend"]])


def test_the_grid_finds_the_planted_differences(churned: Written) -> None:
    entries = [entry for entry in _grid(churned).ledger_entries if entry.target == NAME]
    log_rank, = [entry for entry in entries
                 if "region" in entry.columns and "log-rank" in entry.method.lower()]
    cox, = [entry for entry in entries
            if "monthly_spend" in entry.columns and "cox" in entry.method.lower()]
    assert log_rank.p_value < 0.001
    assert cox.p_value < 0.001
    # The hazard ratio per dollar of monthly spend: 1.5 per 10 dollars planted.
    assert cox.estimate == pytest.approx(SPEND_RATIO_PER_10 ** 0.1, rel=0.03)
    assert cox.interval[0] < cox.estimate < cox.interval[1]


def test_each_grid_row_says_its_restricted_mean_difference_and_hazard_ratio(
        churned: Written) -> None:
    claims = [claim for claim in _grid(churned).claims if claim.target == NAME]
    for predictor in PREDICTORS:
        said = [claim.text for claim in claims if predictor in claim.text]
        assert said, f"no claim of the grid reads {predictor} against {NAME}"
        text = " ".join(said).lower()
        assert "hazard ratio" in text, said
        assert "restricted mean" in text, said


def test_the_ranked_part_links_the_guide_entries_of_its_methods(churned: Written) -> None:
    ranked = _part(churned, "ranked")
    for entry in ("log-rank", "cox", "rmst"):
        assert f'href="#guide-{entry}"' in ranked, entry


# --- The Report's time-to-event part ----------------------------------------------------------


def test_the_run_reads_end_to_end_and_its_report_has_a_time_to_event_part(
        churned: Written) -> None:
    assert "is a time-to-event Target, which explore" not in churned.text
    part = _part(churned, "time_to_event")
    assert 'class="kaplan-meier' in part or "kaplan-meier" in part
    assert 'href="#guide-kaplan-meier"' in part


def test_the_report_states_the_censoring_in_counts(churned: Written) -> None:
    stated = re.search(r"([\d,]+) of ([\d,]+) \w+ hadn't [\w ]+ by the data's end and are "
                       r"counted until then\.", churned.text)
    assert stated is not None
    censored, total = (int(group.replace(",", "")) for group in stated.groups())
    table = churn_table()
    share_censored = table["churn_date"].isna().mean()
    assert 0 < censored < total <= CUSTOMERS
    assert censored / total == pytest.approx(share_censored, abs=0.1)


def test_the_time_to_event_part_reads_the_curves_by_level_at_each_horizon(
        churned: Written) -> None:
    part = _part(churned, "time_to_event")
    for day in (30, 90, 365):
        sentence = re.search(rf"At {day} days, \d+% of north's [^.]*\(\d+ to \d+\)[^.]*"
                             r"against [^.]*\.", part)
        assert sentence is not None, day
        for region in REGIONS[1:]:
            assert region in sentence.group(0), (day, region)


def test_the_time_to_event_part_says_each_level_s_median_time(churned: Written) -> None:
    part = _part(churned, "time_to_event").lower()
    assert "median" in part
    for region in REGIONS:
        assert region in part


# --- The Segments' reading --------------------------------------------------------------------


def test_the_segments_part_reads_how_long_until_the_event_in_each_segment(
        churned: Written) -> None:
    segments = _part(churned, "segments")
    for region in REGIONS:
        assert re.search(rf"region = {region}\b[^<]*?\b\d[\d,.]* days|"
                         rf"region = {region}\b[^<]*?hadn't", segments), region


# --- The models: cox against Kaplan-Meier overall, scored by Harrell's C ----------------------


def _models_artifact(written: Written, prefix: str) -> ArtifactData:
    """The models step's Artifact `prefix` of the Target."""
    wanted = artifact_id_of(prefix, NAME)
    found = {artifact.id: artifact for artifact in written.inputs.earlier["models"].artifacts}
    assert wanted in found, sorted(found)
    return found[wanted]


def test_the_models_step_fits_the_baseline_and_cox_on_each_list(churned: Written) -> None:
    scores = _models_artifact(churned, "table:model-scores").data
    assert set(scores["row"]) == {"baseline", "cox"}
    assert {"harrell_c", "harrell_c_low", "harrell_c_high"} <= set(scores.columns)


def test_cox_beats_the_baseline_on_harrell_s_c_on_the_validation_part(churned: Written) -> None:
    scores = _models_artifact(churned, "table:model-scores").data
    baseline = scores[scores["row"] == "baseline"]
    cox = scores[scores["row"] == "cox"]
    assert not cox.empty
    # Kaplan-Meier overall gives every Unit the same risk, so it orders no pair: a coin's toss.
    assert baseline["harrell_c"].to_numpy() == pytest.approx(0.5)
    for _, model in cox.iterrows():
        assert model["harrell_c_low"] < model["harrell_c"] < model["harrell_c_high"]
        assert model["harrell_c_low"] > baseline["harrell_c_high"].max(), model["model"]


def test_the_leaderboard_reads_harrell_s_c_with_cox_first(churned: Written) -> None:
    board = _models_artifact(churned, "table:leaderboard").data
    assert {"harrell_c", "harrell_c_low", "harrell_c_high"} <= set(board.columns)
    assert board["model"].iloc[0].startswith("cox"), list(board["model"])
    assert board["model"].iloc[-1].startswith("baseline"), list(board["model"])
    assert {"time to event", "baseline"} <= set(board["family"])


def test_each_model_s_calibration_is_read_at_each_horizon(churned: Written) -> None:
    calibration = _models_artifact(churned, "table:horizon-calibration").data
    assert {"model", "horizon", "predicted", "observed", "lower", "upper"} <= set(
        calibration.columns)
    scored = set(_models_artifact(churned, "table:model-scores").data["model"])
    assert set(calibration["model"]) == scored
    for model, rows in calibration.groupby("model"):
        assert sorted(rows["horizon"]) == HORIZONS, model
        # Training's predicted share without the event lands near the share Validation saw.
        for _, row in rows.iterrows():
            assert row["lower"] - 0.05 <= row["predicted"] <= row["upper"] + 0.05, (
                model, row["horizon"])


def test_the_report_s_models_part_reads_cox_against_kaplan_meier_by_harrell_s_c(
        churned: Written) -> None:
    models = _part(churned, "models")
    assert "explore fits no predictive model" not in models
    assert "Harrell" in models
    assert "Kaplan-Meier" in models
    for entry in ("cox", "concordance", "baseline-model"):
        assert f'href="#guide-{entry}"' in models, entry
    for day in HORIZONS:
        assert f"{day} days" in models, day


def test_the_report_s_model_cards_part_shows_cox_s_card_and_not_no_model(
        churned: Written) -> None:
    cards = _part(churned, "cards")
    assert "No model was fitted" not in cards
    assert "come in a later version" not in cards
    assert "cox-full.json" in cards
    assert "log hazard ratio" in cards and "monthly_spend" in cards
