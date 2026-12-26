"""explore's unusual rows and drift step, on small Studies of their own: the Split's parts and
years compared on the offered Predictors only, the Confirmation part never opened for it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import report_checks

import eda_helper as eh
from eda_helper import (steps_explore, steps_explore_dataset,
                        steps_explore_drift)
from eda_helper.artifacts import artifact_id_of
from eda_helper.clean_dataset import open_clean_dataset, write_derived_set
from eda_helper.run_log.lineage import lineage_json_of
from eda_helper.text import number_text
from eda_helper.records import (
    LineageEntry,
    StepInputs,
)

from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           new_explore_run)
from test_steps_explore import (_rote_feature_inputs, _rote_feature_rows, packet_table)


# --- The Run plan gates the suite, and the pruning waits on its Decision ----------------------


def test_explore_compares_the_split_and_years_using_only_offered_predictors(
        tmp_path: Path) -> None:
    inputs = _shifted_explore_study(tmp_path)
    with fewer_resamples():
        result = steps_explore_drift.unusual_rows_and_drift(inputs)
    evidence = {item.id: item for item in result.artifacts}
    parts = evidence["table:psi-between-parts-clean-orders-1"].data
    assert set(parts["comparison"].str.lower()) == {"validation", "confirmation"}
    assert set(parts["predictor"]) == {"amount", "reading_0"}
    shifted = parts.loc[parts["predictor"].eq("reading_0")]
    assert (shifted["psi"] > 0.25).all()
    years = evidence["table:psi-between-years-clean-orders-1"].data
    assert len(years["comparison"].unique()) >= 2
    compared = evidence["table:adversarial-validation-clean-orders-1"].data
    assert (compared["auc"] > 0.7).all()
    assert all("reading_0" in names for names in compared["predictors"])
    unusual = evidence["table:unusual-rows-clean-orders-1"].data
    assert len(unusual.loc[unusual["part"].eq("training")]) == 5
    # 18's beginner reader: the caption's count is the Training rows', and it counts the
    # later rows marked too, so it agrees with the table it captions.
    caption = evidence["table:unusual-rows-clean-orders-1"].caption
    later = int((~unusual["part"].eq("training")).sum())
    assert "rounded up: 5 rows." in caption
    assert f", {number_text(later)} of them marked and listed here too" in caption
    assert unusual["row number"].between(1, 1440).all()
    assert "table:unusual-row-differences-clean-orders-1" in evidence
    assert result.proposals == []


def test_explore_scores_unusual_rows_without_opening_confirmation_for_drift(
        tmp_path: Path) -> None:
    folder = tmp_path / "study"
    eh.new_study(folder)
    _shifted_explore_study(folder)
    run = new_explore_run(folder, {"value": ["amount", "reading_0"]})

    def configure(content):
        content["suite"]["only"] = ["ols"]
        content["suite"]["interactions"] = 0

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    packet = run._folder / "packet" / "table"
    segments_file = packet / "segments-value-ols-full.csv"
    scored = packet_table(segments_file).set_index("segment")
    assert scored.at["unusual rows", "rows"] > 0
    openings = packet_table(packet / "confirmation-openings.csv")
    assert openings[["step", "piece"]].to_dict("records") == [
        {"step": "confirmation", "piece": "value"}]
    summary = packet_table(packet / "run-summary.csv")
    predictor_reads = summary["confirmation_predictors_read_by_adversarial_validation"]
    assert summary.loc[predictor_reads, "step"].tolist() == ["unusual_rows_and_drift"]
    text = report_checks.published_text(run._folder)
    assert "read Confirmation Predictor values" in text
    assert "does not count as an opening" in text
    assert "shifts inside a year" in text
    assert "unusual rows" in text
    entry = report_checks.report_path(run._folder)
    assert report_checks.problems_in_report(entry, is_effects=False) == []


def test_explore_drift_leaves_out_targets_offered_to_another_target(tmp_path: Path) -> None:
    inputs = _shifted_explore_study(tmp_path)
    inputs.run_file["objective"]["targets"].append(
        {"target": "amount", "predictors": ["reading_0"], "notes": ""})
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    with fewer_resamples():
        result = steps_explore_drift.unusual_rows_and_drift(inputs)
    psi, = [item.data for item in result.artifacts
            if item.id.startswith("table:psi-between-parts")]
    assert psi["predictor"].tolist() == ["reading_0", "reading_0"]
    assert result.sizes["adversarial_validation_calls"] == 2


def test_explore_drift_merges_pooling_and_excludes_outcome_lineage_and_split_columns(
        tmp_path: Path) -> None:
    inputs = _shifted_explore_study(tmp_path)
    clean = tmp_path / "clean-orders-1"
    derived = tmp_path / "periods-orders-1"
    value = open_clean_dataset(clean, ["value"])["value"]
    lineage = lineage_json_of([LineageEntry(
        column="outcome_band", step="periods", reason="Group the outcome.",
        raw_columns=["value"])], [])
    write_derived_set(derived, clean, {"outcome_band": value > 0}, lineage=lineage)
    inputs.run_file["inputs"]["derived_sets"] = [derived.name]
    targets = inputs.run_file["objective"]["targets"]
    targets[0]["predictors"].append("outcome_band")
    targets.append({"target": "amount", "predictors": ["site", "reading_0"], "notes": ""})
    inputs.earlier[steps_explore.STEP_TWO] = (
        steps_explore_dataset.clean_dataset_and_objective(inputs))
    value_profile = steps_explore._profile_of(inputs.earlier, "value")
    reserved = ["part", "split_left_out", "split_stratum_weight"]
    value_profile["predictors"].extend(reserved)
    value_profile["types"].update(dict.fromkeys(reserved, "categorical"))
    amount_profile = steps_explore._profile_of(inputs.earlier, "amount")
    amount_profile["top_levels"]["site"] = {"levels": ["north"], "other": "Other"}
    with fewer_resamples():
        first = steps_explore_drift.unusual_rows_and_drift(inputs)
        targets.reverse()
        second = steps_explore_drift.unusual_rows_and_drift(inputs)
    psi = artifact_id_of(steps_explore.PSI_PARTS_ID, clean.name)
    tables = [{item.id: item.data for item in result.artifacts} for result in (first, second)]
    assert set(tables[0][psi]["predictor"]) == {"reading_0", "site"}
    pd.testing.assert_frame_equal(tables[0][psi], tables[1][psi])
    profile, names = steps_explore_drift._drift_predictors_of(
        tmp_path, [value_profile, amount_profile], {"value", "amount"})
    opened = steps_explore._opened_columns(tmp_path, profile, names)
    assert set(opened["site"].cat.categories) == {"north", "Other"}


def _shifted_explore_study(folder: Path) -> StepInputs:
    """Keep each later part distinct in an offered Predictor, across multiple years."""
    count = 480
    table = _rote_feature_rows(count, 1)
    rng = np.random.default_rng(23)
    shifts = np.repeat([0.0, 20.0, 50.0], count)
    values = shifts + rng.normal(size=len(table))
    common = np.sort(values[:count])[::4]
    for start in (count, 2 * count):
        values[start:start + len(common)] = common
    table["reading_0"] = values
    table["value"] = rng.normal(size=len(table)) * np.where(shifts > 0, 4, 1)
    return _rote_feature_inputs(folder, table, ["amount", "reading_0"])
