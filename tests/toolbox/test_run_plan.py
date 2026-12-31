"""The Run plan, `eda_helper/run_plan.py`: the list of what a run will make, by Target, Grouping
column and Period, with each column role's checks, as a Proposal the suite waits on (v1-31).

Every test makes its own small synthetic Study: a Clean dataset written through the column
cache, with its Lineage and the Run file that made it, so the plan reads what prepare leaves.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import math
import re
from collections.abc import Callable
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import (artifacts, branch, cache, clean_dataset, graph, moves, run_file,
                        run_plan, run_summary, search, segments, steps_explore_dataset,
                        steps_explore_features, suite_models, wording, workflows)
from eda_helper.costs import COSTS, model_cost_of
from eda_helper.paths import PACKET_FOLDER, RUN_FILE
from eda_helper.records import (ArtifactData, Claim, Decision, LineageEntry, Proposal,
                                RunSummaryRow, StepInputs, StepResult)
from eda_helper.refusals import Refused

from test_segments import number_candidates

CLEAN = "clean-orders-1"
# What the plan lists of each Predictor's time, and which leakage checks ran.
KNOWN_TIMES_ID = "table:run-plan-known-times"
LEAKAGE_CHECKS_ID = "table:run-plan-leakage-checks"
TYPES = {
    "order_date": {"type": "date"},
    "site": {"type": "categorical"},
    "unit_id": {"type": "identifier"},
    "revenue": {"type": "numeric"},
    "staff": {"type": "integer"},
}
# Three sites: north and south well above the floors, and a tiny one below both of them. Every
# other row is in the Validation part, where the floors are counted.
SITE_ROWS = {"north": 580, "south": 400, "tiny": 20}


def orders_table(site_rows: dict[str, int] = SITE_ROWS, seed: int = 0) -> pd.DataFrame:
    """Orders as Raw data strings: a day, a site, a Unit, revenue and staff. The tiny site's
    rows come from three Units only; the others' from 100."""
    rng = np.random.default_rng(seed)
    rows = sum(site_rows.values())
    site = np.repeat(list(site_rows), list(site_rows.values()))
    unit_numbers = rng.integers(0, 100, size=rows)
    unit_numbers[site == "tiny"] = rng.integers(0, 3, size=int((site == "tiny").sum()))
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 365, size=rows), "D")
    return pd.DataFrame({
        "order_date": days.strftime("%Y-%m-%d"),
        "site": site,
        "unit_id": [f"U{number:03d}" for number in unit_numbers],
        "revenue": [f"{value:.2f}" for value in rng.lognormal(4, 0.5, size=rows)],
        "staff": [str(value) for value in rng.integers(1, 9, size=rows)],
    })


def prepare_run_file(unit_key: str | None) -> dict[str, object]:
    """The prepare Run file a Clean dataset keeps a copy of, its Unit key accepted."""
    prepared = run_file.starting_run_file("prepare")
    if unit_key is not None:
        proposal = Proposal(id=f"unit_key:{unit_key}", step="column_proposals",
                            columns=[unit_key], change={"unit_key": unit_key},
                            evidence="Nearly every value differs.")
        prepared["proposals"] = [dataclasses.asdict(proposal)]
        decision = {"answer": "accept", "reason": "", "date": "2026-12-03", "new_value": None,
                    "made_in_bulk": False, "stale": False}
        prepared["decisions"] = {proposal.id: decision}
    return prepared


def write_clean_dataset(study: Path, table: pd.DataFrame, types: dict[str, dict[str, object]],
                        *, name: str = CLEAN, unit_key: str | None = "unit_id",
                        lineage: list[LineageEntry] | None = None,
                        part: np.ndarray | None = None,
                        left_out: np.ndarray | None = None) -> Path:
    """A Clean dataset of `table` in `study`, as prepare exports one: each row's `part`, by
    default Training and Validation in turn, and the rows the Split left out, where given."""
    cache_folder = study / f"cache-{name}"
    cache.write_column_cache([table], types, cache_folder)
    prepare_path = study / f"prepare-{name}.json"
    run_file.write_run_file(prepare_run_file(unit_key), prepare_path)
    entries = []
    if lineage is not None:
        entries = [dataclasses.asdict(entry) for entry in lineage]
    if part is None:
        part = np.where(np.arange(len(table)) % 2 == 0, "training", "validation")
    new_columns = {}
    if left_out is not None:
        new_columns[clean_dataset.LEFT_OUT_COLUMN] = pd.Series(left_out)
    clean_dataset.write_clean_dataset(
        study / name, cache_folder=cache_folder, cached_columns=list(table),
        new_columns=new_columns, part=pd.Series(part),
        lineage={"entries": entries, "cleaning_scripts": []}, profile={},
        run_file=prepare_path)
    return study / name


def explore_run_file(*, targets: dict[str, list[str]], grouping: list[str],
                     periods: list[str], clean_datasets: list[str],
                     derived_sets: list[str] | None = None,
                     kinds: dict[str, str] | None = None) -> dict[str, object]:
    """An explore Run file naming its Targets with their Predictors, and its columns' roles."""
    explore = run_file.starting_run_file("explore")
    explore["objective"]["targets"] = [
        {"target": target, "predictors": predictors, "notes": ""}
        for target, predictors in targets.items()]
    explore["columns"]["grouping_columns"] = grouping
    explore["columns"]["period_columns"] = periods
    if kinds is not None:
        explore["columns"]["kinds"] = [{"column": column, "kind": kind}
                                       for column, kind in kinds.items()]
    explore["inputs"]["clean_datasets"] = clean_datasets
    if derived_sets is not None:
        explore["inputs"]["derived_sets"] = derived_sets
    return explore


def plan_of(study: Path | None, explore: dict[str, object],
            workflow: str = "explore") -> StepResult:
    """The Run plan step's result for `explore`, reading the Study in `study`."""
    return run_plan.run_plan_result(StepInputs(run_file=explore, study_folder=study), workflow)


def counted_proposal(study: Path, grouping: list[str], periods: list[str] | None = None,
                 targets: dict[str, list[str]] | None = None) -> Proposal:
    """The Run plan Proposal of an explore run over the Clean dataset already in `study`."""
    if targets is None:
        targets = {"revenue": ["staff", "site"]}
    if periods is None:
        periods = []
    explore = explore_run_file(targets=targets, grouping=grouping, periods=periods,
                               clean_datasets=[CLEAN])
    return plan_of(study, explore).proposals[0]


def section_table(result: StepResult) -> pd.DataFrame:
    """The plan's table of sections, indexed by section name."""
    artifact = next(artifact for artifact in result.artifacts
                    if artifact.id == run_plan.PLAN_ARTIFACT_ID)
    return artifact.data.set_index("section")


def one_check_about(checks: list[str], column: str) -> str:
    """The one check sentence that starts with `column`."""
    about = [check for check in checks if check.startswith(column)]
    assert len(about) == 1, checks
    return about[0]


@pytest.mark.parametrize("named", [False, True], ids=["defaults", "named"])
def test_the_plan_counts_the_features_the_models_make(tmp_path: Path, named: bool) -> None:
    from test_steps_explore import _rote_feature_inputs, _rote_feature_rows, _rote_model_result

    inputs = _rote_feature_inputs(tmp_path, _rote_feature_rows(416, 0), ["amount"],
                                  named=named, grouping=True)
    plan_step = workflows.WORKFLOWS["explore"].steps[0]
    projected = workflows.run_file_sections(plan_step.reads, inputs.run_file)
    plan = plan_of(tmp_path, projected)
    feature_id = "table:run-plan-features"
    counts = next((item.data for item in plan.artifacts if item.id == feature_id), None)
    assert counts is not None, "The plan needs a separate feature-count table."
    (planned,) = counts.loc[(counts["target"] == "value") & (counts["dataset"] == CLEAN),
                            "features"]

    models = _rote_model_result(inputs)
    made = next(item.data for item in models.artifacts
                if item.id == artifacts.artifact_id_of(steps_explore_features.FEATURE_TABLE,
                                                       "value"))
    count = sum(len(names.split(", ")) for names in made["predictors"])
    assert planned == count
    assert count > 0
    proposal = plan.proposals[0]
    assert feature_id in proposal.artifact_ids
    assert re.search(rf"\b{count} (?:\w+ )*features?\b", proposal.evidence, re.IGNORECASE)


def test_named_history_needs_earlier_rows_in_a_training_unit(tmp_path: Path) -> None:
    from test_steps_explore import _rote_feature_inputs, _rote_feature_rows

    orders = _rote_feature_rows(120, 0)
    orders["unit_id"] = np.arange(len(orders)).astype(str)
    inputs = _rote_feature_inputs(tmp_path, orders, ["amount"], named=True, grouping=True)
    with_history = plan_of(tmp_path, inputs.run_file)
    inputs.run_file["columns"]["features"]["lags"] = []
    without_history = plan_of(tmp_path, inputs.run_file)

    planned = artifacts.artifact_of(with_history, run_plan.FEATURE_COUNTS_ID)
    baseline = artifacts.artifact_of(without_history, run_plan.FEATURE_COUNTS_ID)
    pd.testing.assert_frame_equal(planned.data, baseline.data)


def feature_count_job(rows: int, width: int) -> Callable[[], None]:
    """Count numeric defaults with the input columns already loaded."""
    values = np.arange(rows, dtype=float)
    values[::8] = np.nan
    predictors = [f"measure_{index}" for index in range(width)]
    columns = {name: pd.Series(values.copy()) for name in predictors}
    columns["target"] = pd.Series(np.ones(rows))
    dataset = SimpleNamespace(
        columns=columns, types=dict.fromkeys(columns, "numeric"),
        in_training=np.ones(rows, dtype=bool),
    )
    content = explore_run_file(targets={"target": predictors}, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    roles = run_plan._roles_of(content)
    prepare = prepare_run_file(None)

    def count() -> None:
        assert run_plan._planned_feature_count(dataset, prepare, roles, {}, "target",
                                               linked_types={}) == width

    return count


@pytest.mark.slow
@pytest.mark.scaling
def test_planning_feature_counts_runtime_tracks_rows_and_predictors() -> None:
    scaling.check_time_scales(lambda rows: feature_count_job(rows, 8), scaling.ROWS)
    scaling.check_time_scales(lambda width: feature_count_job(250_000, width), (8, 16))


@pytest.mark.slow
@pytest.mark.scaling
def test_planning_feature_counts_peak_is_flat_as_predictors_double() -> None:
    scaling.check_peak_flat(lambda width: feature_count_job(250_000, width), (8, 16))


# The plan's shape, from the header alone


def test_from_the_header_alone_the_plan_shows_its_shape_with_no_counts() -> None:
    explore = explore_run_file(
        targets={"revenue": ["staff", "site"]}, grouping=["site"], periods=["order_date"],
        clean_datasets=[],
        kinds={"order_date": "date", "site": "category", "revenue": "number",
               "staff": "number"})
    result = plan_of(None, explore, "effects")
    [proposal] = result.proposals
    assert proposal.id == run_file.RUN_PLAN_ID
    assert proposal.step == "run_plan_proposal"
    assert proposal.refuse == [] and proposal.warn == []
    assert "no Clean dataset" in proposal.evidence
    table = section_table(result)
    assert list(table.index) == ["revenue", "revenue by site", "revenue by order_date",
                                 "revenue by site within order_date"]
    counts = ["rows", "units", "groups", "groups_meeting_floors", "test_grid_cells",
              "model_fits"]
    assert table[counts].isna().all().all()
    assert table["makes"].str.len().gt(0).all()
    assert proposal.artifact_ids == [run_plan.PLAN_ARTIFACT_ID]


@pytest.mark.parametrize("workflow", ["explore", "effects", "periods"])
def test_only_explore_skips_date_period_sections(workflow: str) -> None:
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"],
                               periods=["order_date"], clean_datasets=[],
                               kinds={"order_date": "date"})
    sections = list(section_table(plan_of(None, explore, workflow)).index)
    if workflow == "explore":
        assert sections == ["revenue", "revenue by site"]
    else:
        assert sections == ["revenue", "revenue by site", "revenue by order_date",
                            "revenue by site within order_date"]


def test_a_named_period_set_offers_explore_a_period_section_before_counts() -> None:
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site", "period"],
                               periods=["period", "order_date"], clean_datasets=[],
                               derived_sets=["periods-weekly-1"], kinds={"order_date": "date"})
    sections = section_table(plan_of(None, explore))
    assert list(sections.index) == ["revenue", "revenue by site", "revenue by period"]


def test_each_target_gets_its_own_sections_in_order() -> None:
    explore = explore_run_file(targets={"revenue": ["staff"], "late": ["staff"]},
                               grouping=["site"], periods=[], clean_datasets=[])
    table = section_table(plan_of(None, explore))
    assert list(table.index) == ["revenue", "revenue by site", "late", "late by site"]


def test_what_each_section_makes_follows_the_workflow() -> None:
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"], periods=[],
                               clean_datasets=[])
    made = {workflow: section_table(plan_of(None, explore, workflow))["makes"]
            for workflow in run_plan.WORKFLOWS}
    assert "tested against the Target" in made["explore"]["revenue"]
    assert "Leads" in made["explore"]["revenue by site"]
    assert "each Node affects" in made["effects"]["revenue by site"]
    assert "Periods found" in made["periods"]["revenue by site"]


def test_prepare_has_no_run_plan() -> None:
    explore = explore_run_file(targets={"revenue": []}, grouping=[], periods=[],
                               clean_datasets=[])
    with pytest.raises(Refused, match="prepare"):
        plan_of(None, explore, "prepare")


def test_from_the_header_the_checks_that_need_no_data_still_run() -> None:
    explore = explore_run_file(
        targets={"revenue": ["staff"]}, grouping=["revenue", "staff", "site_id"],
        periods=["site"], clean_datasets=[],
        kinds={"revenue": "number", "staff": "number", "site": "category"})
    proposal = plan_of(None, explore).proposals[0]
    assert "Target" in one_check_about(proposal.refuse, "revenue")
    assert "neither a date nor" in one_check_about(proposal.refuse, "site")
    assert "number column" in one_check_about(proposal.warn, "staff")
    # A name alone can't refuse a column: prepare's type Decision settles what it is.
    assert "identifier" in one_check_about(proposal.warn, "site_id")
    assert len(proposal.refuse) == 2


# The plan counted from a Clean dataset


def test_after_prepare_the_plan_counts_rows_units_groups_cells_and_models(
        tmp_path: Path) -> None:
    table = orders_table()
    write_clean_dataset(tmp_path, table, TYPES)
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    result = plan_of(tmp_path, explore)
    sections = section_table(result)
    overall = sections.loc["revenue"]
    assert overall["clean_dataset"] == CLEAN
    assert overall["rows"] == 1000
    assert overall["units"] == table["unit_id"].nunique()
    assert overall["groups"] == 1
    assert overall["test_grid_cells"] == 2
    assert overall["model_fits"] == 1
    by_site = sections.loc["revenue by site"]
    assert by_site["groups"] == 3
    # north and south meet the floors in the Validation part and get models of their own;
    # tiny uses the overall one.
    assert by_site["groups_meeting_floors"] == 2
    assert by_site["model_fits"] == 2
    assert by_site["test_grid_cells"] == 0


def test_the_plan_counts_the_units_the_key_s_codes_hold(tmp_path: Path) -> None:
    # The plan counts Units from the key's codes, never its levels' text: a level no row uses
    # is no Unit. (prepare writes only used levels, so on a Clean dataset the two agree.)
    table = orders_table()
    folder = write_clean_dataset(tmp_path, table, TYPES)
    entry = cache.read_column_entry(folder, "unit_id")
    cache.write_levels(folder, entry["file"],
                       [*cache.read_levels(folder, "unit_id"), "U999-never-used"])
    dataset = run_plan._opened_dataset(tmp_path, CLEAN, [])
    assert dataset.unit_count == table["unit_id"].nunique()
    np.testing.assert_array_equal(dataset.unit_codes,
                                  cache.cached_column(folder, "unit_id").astype(np.int64))
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    sections = section_table(plan_of(tmp_path, explore))
    assert sections.loc["revenue"]["units"] == table["unit_id"].nunique()


def test_the_groups_table_gives_each_group_its_rows_and_units(tmp_path: Path) -> None:
    table = orders_table()
    write_clean_dataset(tmp_path, table, TYPES)
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    result = plan_of(tmp_path, explore)
    assert result.proposals[0].artifact_ids == [run_plan.PLAN_ARTIFACT_ID,
                                                run_plan.GROUPS_ARTIFACT_ID,
                                                run_plan.ESTIMATE_ARTIFACT_ID,
                                                run_plan.FEATURE_COUNTS_ID,
                                                run_plan.SEARCH_PLAN_ID,
                                                run_plan.CATEGORY_SEARCHES_ID,
                                                KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID]
    artifact = next(artifact for artifact in result.artifacts
                    if artifact.id == run_plan.GROUPS_ARTIFACT_ID)
    groups = artifact.data.set_index("group")
    expected_units = table.groupby("site")["unit_id"].nunique()
    for site, rows in SITE_ROWS.items():
        assert groups.loc[site, "rows"] == rows
        assert groups.loc[site, "units"] == expected_units[site]
    assert list(groups["meets_floors"]) == [True, True, False]
    assert groups.loc["tiny", "validation_rows"] == 10


def test_a_period_set_counts_its_periods_and_each_group_within_them(tmp_path: Path) -> None:
    table = orders_table()
    clean_folder = write_clean_dataset(tmp_path, table, TYPES)
    half = pd.Series(pd.Categorical(np.where(np.arange(1000) % 4 < 2, "busy", "quiet")))
    clean_dataset.write_derived_set(tmp_path / "periods-weekly-1", clean_folder,
                                    {"period": half}, lineage={})
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"],
                               periods=["period"], clean_datasets=[CLEAN],
                               derived_sets=["periods-weekly-1"])
    result = plan_of(tmp_path, explore, "periods")
    assert result.proposals[0].refuse == []
    sections = section_table(result)
    assert sections.loc["revenue by period", "groups"] == 2
    assert sections.loc["revenue by site within period", "groups"] == 6
    # tiny's 10 Validation rows split in two are still below the floors; the four others
    # meet them.
    assert sections.loc["revenue by site within period", "groups_meeting_floors"] == 4
    explore["columns"]["period_columns"].append("order_date")
    explore["columns"]["grouping_columns"].append("period")
    result = plan_of(tmp_path, explore)
    sections = section_table(result)
    assert result.proposals[0].refuse == []
    assert list(sections.index) == ["revenue", "revenue by site", "revenue by period"]
    assert sections.loc["revenue by period", "groups"] == 2
    assert sections.loc["revenue by period", "model_fits"] == 0
    assert "A Period row scores the existing fits and counts zero new fits" in (
        result.artifacts[0].caption)


def test_a_date_period_column_passes_and_its_periods_are_left_to_the_run(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=[],
                               periods=["order_date"], clean_datasets=[CLEAN])
    result = plan_of(tmp_path, explore, "periods")
    assert result.proposals[0].refuse == []
    by_date = section_table(result).loc["revenue by order_date"]
    assert by_date["rows"] == 1000
    assert pd.isna(by_date["groups"])


def test_a_plan_whose_columns_all_pass_has_no_checks(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table({"north": 600, "south": 400}), TYPES)
    proposal = counted_proposal(tmp_path, ["site"])
    assert proposal.refuse == [] and proposal.warn == []
    assert "The checks of each column's role found no problem." in proposal.evidence
    assert proposal.change == {"clean_datasets": [CLEAN], "derived_sets": [],
                               "targets": ["revenue"], "grouping_columns": ["site"],
                               "period_columns": []}


# Refuse


def test_an_identifier_can_t_be_a_grouping_column(tmp_path: Path) -> None:
    table = orders_table()
    table["ticket"] = [f"T{row:05d}" for row in range(len(table))]
    write_clean_dataset(tmp_path, table, TYPES | {"ticket": {"type": "categorical"}})
    proposal = counted_proposal(tmp_path, ["ticket"])
    assert "different value on nearly every row" in one_check_about(proposal.refuse, "ticket")


def test_a_column_prepare_typed_as_an_identifier_can_t_be_a_grouping_column(
        tmp_path: Path) -> None:
    table = orders_table()
    table["order_ref"] = table["site"]
    write_clean_dataset(tmp_path, table, TYPES | {"order_ref": {"type": "identifier"}},
                        unit_key=None)
    proposal = counted_proposal(tmp_path, ["order_ref"])
    assert "identifier" in one_check_about(proposal.refuse, "order_ref")


def test_a_column_named_like_an_identifier_but_typed_categorical_may_group(
        tmp_path: Path) -> None:
    table = orders_table({"north": 600, "south": 400})
    table["site_id"] = table["site"]
    write_clean_dataset(tmp_path, table, TYPES | {"site_id": {"type": "categorical"}})
    proposal = counted_proposal(tmp_path, ["site_id"])
    assert proposal.refuse == []


def test_the_unit_key_can_t_be_a_grouping_column(tmp_path: Path) -> None:
    table = orders_table()
    table["unit"] = table["unit_id"]
    write_clean_dataset(tmp_path, table, TYPES | {"unit": {"type": "categorical"}},
                        unit_key="unit")
    proposal = counted_proposal(tmp_path, ["unit"])
    assert "Unit key" in one_check_about(proposal.refuse, "unit")


def test_a_target_can_t_be_a_grouping_column(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    proposal = counted_proposal(tmp_path, ["staff"], targets={"staff": ["revenue"]})
    assert "Target" in one_check_about(proposal.refuse, "staff")


def test_a_column_made_from_a_target_can_t_be_a_grouping_column(tmp_path: Path) -> None:
    table = orders_table()
    table["revenue_band"] = np.where(table["revenue"].astype(float) > 60, "high", "low")
    made = LineageEntry(column="revenue_band", step="transform_proposals",
                        reason="Bands of revenue.", raw_columns=["revenue"],
                        artifact_id="table:revenue-bands", decision_id="transform:revenue")
    write_clean_dataset(tmp_path, table, TYPES | {"revenue_band": {"type": "categorical"}},
                        lineage=[made])
    proposal = counted_proposal(tmp_path, ["revenue_band"])
    assert "made from" in one_check_about(proposal.refuse, "revenue_band")


def test_a_period_column_must_be_a_date_or_a_period_set(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    proposal = counted_proposal(tmp_path, [], periods=["staff"])
    assert "neither a date nor" in one_check_about(proposal.refuse, "staff")


def test_a_column_the_clean_dataset_lacks_is_refused(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    proposal = counted_proposal(tmp_path, ["region"])
    assert CLEAN in one_check_about(proposal.refuse, "region")


# Warn


def test_a_number_column_used_as_a_category_warns(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table({"north": 2000, "south": 1000}), TYPES)
    proposal = counted_proposal(tmp_path, ["staff"], targets={"revenue": ["site"]})
    assert proposal.refuse == []
    assert "number column" in one_check_about(proposal.warn, "staff")


def test_more_than_50_levels_warns_and_offers_the_top_levels(tmp_path: Path) -> None:
    stores = {f"store{number:02d}": 220 for number in range(51)}
    table = orders_table(stores)
    types = dict(TYPES)
    types["store"] = types.pop("site")
    write_clean_dataset(tmp_path, table.rename(columns={"site": "store"}), types)
    proposal = counted_proposal(tmp_path, ["store"])
    warning = one_check_about(proposal.warn, "store")
    assert "51 levels" in warning and "top_levels:store" in warning


def test_groups_below_the_floors_warn_that_they_use_the_overall_model(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    warning = one_check_about(counted_proposal(tmp_path, ["site"]).warn, "site")
    assert "100 rows and 5 Units in the Validation part" in warning
    assert "tiny (10 rows, 3 Units)" in warning
    assert "it uses the overall model" in warning


def test_with_no_unit_key_the_floors_count_rows_alone(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES, unit_key=None)
    warning = one_check_about(counted_proposal(tmp_path, ["site"]).warn, "site")
    assert "tiny (10 rows)" in warning
    assert "no Unit key" in warning


def test_one_level_holding_over_95_percent_of_rows_warns(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table({"north": 1960, "south": 40}), TYPES)
    warnings = counted_proposal(tmp_path, ["site"]).warn
    assert any("north holds 98.0% of the rows" in warning for warning in warnings)


@pytest.mark.parametrize("fit_weights", [None, "stratum"])
def test_weights_for_the_fit_warn_that_no_fit_reads_them(tmp_path: Path,
                                                         fit_weights: str | None) -> None:
    """The setting is checked and then read by nothing, so a person who set it is told."""
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    explore["suite"]["fit_weights"] = fit_weights
    about = [warning for warning in plan_of(tmp_path, explore).proposals[0].warn
             if "suite.fit_weights" in warning]
    assert len(about) == (fit_weights is not None)
    for warning in about:
        assert "stratum" in warning
        assert re.search(r"\bno (fit|model)\b", warning), warning
        # Class weights or oversampling can still weigh a fit's rows.
        assert "the same" not in warning


# The Decision on a plan


def a_plan(refusals: list[str], warnings: list[str]) -> Proposal:
    """A Run plan Proposal carrying these checks."""
    return Proposal(id=run_file.RUN_PLAN_ID, step="run_plan_proposal", columns=["site"],
                    change={}, evidence="", refuse=refusals, warn=warnings)


def a_decision(answer: str, reason: str = "", *, made_in_bulk: bool = False) -> Decision:
    """A Decision on the Run plan."""
    return Decision(proposal_id=run_file.RUN_PLAN_ID, answer=answer, reason=reason,
                    date="2026-12-03", made_in_bulk=made_in_bulk)


def test_accept_all_takes_a_plan_whose_checks_all_pass() -> None:
    run_plan.check_run_plan_decision(a_plan([], []), a_decision("accept", made_in_bulk=True))


def test_accept_all_never_takes_a_plan_with_a_refuse() -> None:
    plan = a_plan(["order_id can't be a Grouping column."], [])
    with pytest.raises(Refused, match="order_id can't be a Grouping column"):
        run_plan.check_run_plan_decision(plan, a_decision("accept", made_in_bulk=True))
    with pytest.raises(Refused):
        run_plan.check_run_plan_decision(plan, a_decision("accept", "I'm sure."))
    run_plan.check_run_plan_decision(plan, a_decision("reject"))


def test_a_warning_takes_a_decision_with_a_reason_never_one_in_bulk() -> None:
    plan = a_plan([], ["staff is a number column used as a Grouping column."])
    with pytest.raises(Refused, match="reason"):
        run_plan.check_run_plan_decision(plan, a_decision("accept", made_in_bulk=True))
    with pytest.raises(Refused, match="reason"):
        run_plan.check_run_plan_decision(plan, a_decision("accept", "  "))
    run_plan.check_run_plan_decision(plan, a_decision("accept", "Staff counts are bands."))


def test_each_warning_and_its_reason_go_to_the_test_ledger() -> None:
    plan = a_plan([], ["staff is a number column.", "site has a group below the floors."])
    entries = run_plan.warning_ledger_entries(plan, a_decision("accept", "Known and fine."))
    assert [entry.note for entry in entries] == [
        "staff is a number column. Decision: accept, because Known and fine.",
        "site has a group below the floors. Decision: accept, because Known and fine."]
    assert {entry.method for entry in entries} == {"Run plan check"}


# What a user reads


def test_no_sentence_of_a_plan_uses_banned_wording(tmp_path: Path) -> None:
    table = orders_table()
    table["revenue_band"] = np.where(table["revenue"].astype(float) > 60, "high", "low")
    write_clean_dataset(tmp_path, table, TYPES | {"revenue_band": {"type": "categorical"}},
                        unit_key=None)
    sentences = []
    for workflow in run_plan.WORKFLOWS:
        explore = explore_run_file(targets={"revenue": ["staff"]},
                                   grouping=["site", "staff", "region"], periods=["staff"],
                                   clean_datasets=[CLEAN])
        result = plan_of(tmp_path, explore, workflow)
        proposal = result.proposals[0]
        sentences += [proposal.evidence, *proposal.refuse, *proposal.warn]
        sentences += [artifact.caption for artifact in result.artifacts]
        for makes in run_plan.MAKES[workflow].values():
            assert wording.banned_phrases_in(makes, is_effects=workflow == "effects",
                                             inside_conditional=False) == [], makes
    for sentence in sentences:
        assert wording.banned_phrases_in(sentence, is_effects=False,
                                         inside_conditional=False) == [], sentence


# --- What each Workflow's plan says it makes --------------------------------------------------


def test_a_periods_plan_counts_one_model_fit_for_a_number_target_it_finds_leads_for(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    periods = explore_run_file(targets={"revenue": ["staff"], "site": ["staff"]},
                               grouping=["site"], periods=["order_date"],
                               clean_datasets=[CLEAN])
    sections = section_table(plan_of(tmp_path, periods, "periods"))
    # revenue is a number: its always-run models are fitted once, to find its Leads by site.
    assert sections.loc["revenue", "model_fits"] == 1
    assert sections.loc["revenue by site", "model_fits"] == 0
    # site is a category: no model of it is fitted.
    assert sections.loc["site", "model_fits"] == 0
    assert (sections["test_grid_cells"] == 0).all()


def test_a_periods_plan_with_no_grouping_column_fits_no_models(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    periods = explore_run_file(targets={"revenue": ["staff"]}, grouping=[],
                               periods=["order_date"], clean_datasets=[CLEAN])
    sections = section_table(plan_of(tmp_path, periods, "periods"))
    assert (sections["model_fits"] == 0).all()


def test_only_an_explore_plan_s_caption_speaks_of_the_test_grid() -> None:
    assert "test_grid_cells counts" in run_plan.counted_caption("explore")
    for workflow in ("effects", "periods"):
        caption = run_plan.counted_caption(workflow)
        assert "test grid" not in caption
        assert "fits no models" not in caption
    assert "only to find Leads" in run_plan.counted_caption("periods")


def test_an_effects_plan_names_reached_the_end_as_an_added_target(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    effects = explore_run_file(targets={"revenue": ["staff"]}, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    for study in (tmp_path, None):
        if study is None:
            effects["inputs"]["clean_datasets"] = []
        evidence = plan_of(study, effects, "effects").proposals[0].evidence
        assert 'adds "reached the end" as a Target' in evidence
        assert ("1 section for the Objective's 1 Target, and one for \"reached the end\" "
                "where the run estimates it") in evidence
    explore = plan_of(tmp_path, explore_run_file(
        targets={"revenue": ["staff"]}, grouping=[], periods=[], clean_datasets=[CLEAN]))
    assert "reached the end" not in explore.proposals[0].evidence


def test_an_effects_plan_has_its_own_caption_and_counts(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    effects = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"], periods=[],
                               clean_datasets=[CLEAN])
    result = plan_of(tmp_path, effects, "effects")
    plan = next(artifact for artifact in result.artifacts
                if artifact.id == run_plan.PLAN_ARTIFACT_ID)
    caption = run_plan.counted_caption("effects")
    assert plan.caption == caption
    for words in ("where models are ranked", "test grid tests", "overall model"):
        assert words not in caption
    assert "test_grid_cells and groups_meeting_floors are empty" in caption
    assert "once for each Segment, however small" in caption
    sections = plan.data.set_index("section")
    assert sections["test_grid_cells"].isna().all()
    assert sections["groups_meeting_floors"].isna().all()
    assert sections.loc["revenue", "model_fits"] == 1
    # Every one of the three sites gets its own estimates, the tiny one too.
    assert sections.loc["revenue by site", "model_fits"] == 3
    proposal = result.proposals[0]
    assert not any("overall model" in warning for warning in proposal.warn)
    groups = next(artifact for artifact in result.artifacts
                  if artifact.id == run_plan.GROUPS_ARTIFACT_ID)
    assert "overall model" not in groups.caption
    assert "estimates within a group however small it is" in groups.caption


# --- A step's result, read by the later steps -------------------------------------------------


def test_adding_a_result_adds_everything_it_holds() -> None:
    first = StepResult(artifacts=[ArtifactData(id="table:a", kind="table", title="A",
                                               caption="A.", n=1, data=pd.DataFrame())])
    second = StepResult(claims=[Claim(text="A claim.", n=1, primary=False, citations=[])],
                        artifacts=[ArtifactData(id="table:b", kind="table", title="B",
                                                caption="B.", n=1, data=pd.DataFrame())])
    run_plan.add_result(first, second)
    assert [artifact.id for artifact in first.artifacts] == ["table:a", "table:b"]
    assert first.claims == second.claims


def test_a_folder_s_column_types_are_read_from_its_index(tmp_path: Path) -> None:
    folder = write_clean_dataset(tmp_path, orders_table(), TYPES)
    types = run_plan.column_types_of(cache.read_column_index(folder))
    assert {name: types[name] for name in TYPES} == {
        name: entry["type"] for name, entry in TYPES.items()}


# --- The time estimate ------------------------------------------------------------------------

# The plan's estimate table: one row for each step it counts the operations of.
ESTIMATE_COLUMNS = {"step", "operations", "share", "seconds", "low_seconds", "high_seconds"}
SHARE = re.compile(r"([a-z_]+): (\d+\.\d)% of the work")
RANGE = re.compile(r"about (\d+) minutes \((\d+) to (\d+)\)")
# A first run's estimate from the shipped rates; a small fixture's is under a minute.
REFERENCE = re.compile(r"(?:about [\d.,]+ (?:seconds?|minutes?|hours?) on the reference "
                       r"machine \([\d.,]+ to [\d.,]+ (?:seconds?|minutes?|hours?)\)"
                       r"|under a minute on the reference machine)")


def estimate_plan(study: Path) -> StepResult:
    """The Run plan of an explore run over the Clean dataset in `study`, by site."""
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    return plan_of(study, explore)


def estimate_table(result: StepResult) -> pd.DataFrame:
    """The plan's estimate table, indexed by step."""
    artifact = next(artifact for artifact in result.artifacts
                    if artifact.id == run_plan.ESTIMATE_ARTIFACT_ID)
    return artifact.data.set_index("step")


def planned_operations(study: Path) -> dict[str, float]:
    """The operations the plan counts for each explore step, before any run, with 1 million
    for each step it doesn't count, so a planted run gives every step a line."""
    counted = estimate_table(estimate_plan(study))["operations"].to_dict()
    return {step: counted[step] if step in counted and math.isfinite(counted[step]) else 1e6
            for step in COSTS["steps"]["explore"]}


def test_the_estimate_s_comparison_is_said_in_the_proposal_not_kept_on_its_table(
        tmp_path: Path) -> None:
    """The comparison sentence goes from the estimate to the Proposal's evidence as a value
    returned, never hidden in the table's `attrs`."""
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    result = estimate_plan(tmp_path)
    (estimate,) = [artifact for artifact in result.artifacts
                   if artifact.id == run_plan.ESTIMATE_ARTIFACT_ID]
    assert estimate.data.attrs == {}
    evidence = " ".join(result.proposals[0].evidence.split())
    assert "analysis, graphs, assembly and verification" in evidence.lower()


def test_the_plan_s_proposal_has_one_name_for_its_id() -> None:
    """The Run file names the Run plan Proposal's id, `run_file.RUN_PLAN_ID`; the plan uses
    that name and makes no second one."""
    assert not hasattr(run_plan, "PROPOSAL_ID")
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"], periods=[],
                               clean_datasets=[])
    assert plan_of(None, explore).proposals[0].id == run_file.RUN_PLAN_ID


def counted_total(study: Path) -> float:
    """The operations the plan counts over every step it counts."""
    return float(np.nansum(estimate_table(estimate_plan(study))["operations"]))


def plant_finished_run(study: Path, version: int, seconds_per_operation: float,
                       operations: dict[str, float], *, workflow: str = "explore",
                       not_counted: tuple[str, ...] = ()) -> None:
    """A finished run of `workflow` in `study`, as the runner leaves one: its Report and its
    Run summary, each step one piece at `seconds_per_operation`. A step in `not_counted` has
    its seconds but no count of operations. A higher `version` finished later."""
    folder = study / f"run-{workflow}-orders-{version}"
    start = datetime.datetime(2026, 11, version, 9, tzinfo=datetime.UTC)
    lines = []
    for step, count in operations.items():
        seconds = count * seconds_per_operation
        end = start + datetime.timedelta(seconds=seconds)
        lines.append(RunSummaryRow(
            step=step, piece="all", sitting=1, start=run_summary.utc_text(start),
            end=run_summary.utc_text(end), seconds=seconds, memory_peak_mib=1.0, rows=1000,
            columns=5, big_o="O(n)", operations=math.nan if step in not_counted else count))
        start = end
    artifacts.write_artifact(run_summary.run_summary_artifact(lines, {}),
                             folder / PACKET_FOLDER)
    run_file.write_run_file(run_file.starting_run_file(workflow), folder / RUN_FILE)
    (folder / "report.html").write_text("<html></html>", encoding="utf-8")


def plant_runs(study: Path, total_seconds: list[float], **options: object) -> None:
    """One finished explore run for each of `total_seconds`, in order, each taking that many
    seconds over the operations the plan counts, every step at the same rate."""
    operations = planned_operations(study)
    total = counted_total(study)
    for version, seconds in enumerate(total_seconds, start=1):
        plant_finished_run(study, version, seconds / total, operations, **options)


def shipped_rates() -> dict[str, dict[str, float]]:
    """The seconds per million Operations the Toolbox ships for each explore step, at the
    lowest, median and highest of the Runtime profile's runs (D16)."""
    path = Path(run_plan.__file__).with_name("rates.json")
    return json.loads(path.read_text(encoding="utf-8"))["rates"]["explore"]


def test_a_first_run_s_plan_states_a_time_from_the_shipped_rates(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    result = estimate_plan(tmp_path)
    table = estimate_table(result)
    assert ESTIMATE_COLUMNS <= {"step", *table.columns}
    assert set(table.index) <= set(COSTS["steps"]["explore"])
    counted = table[np.isfinite(table["operations"])]
    assert len(counted) > 0
    assert counted["share"].sum() == pytest.approx(1)
    assert counted["share"].tolist() == pytest.approx(
        (counted["operations"] / counted["operations"].sum()).tolist())
    # No earlier run, so each step's operations scale by its shipped rate: the median in the
    # middle, the lowest and the highest for the range.
    rates = shipped_rates()
    for column, which in [("seconds", "median"), ("low_seconds", "low"),
                          ("high_seconds", "high")]:
        expected = [operations * rates[step][which] / 1e6
                    for step, operations in counted["operations"].items()]
        assert counted[column].tolist() == pytest.approx(expected), column
    evidence = result.proposals[0].evidence
    assert REFERENCE.search(evidence) is not None, evidence
    assert REFERENCE.search(run_summary.estimate_text(table.reset_index())), table
    assert "Runtime profile, measured on the reference machine" in evidence
    assert "can't estimate yet" not in evidence


def test_a_first_run_s_summary_says_its_plan_estimated_on_the_reference_machine(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    estimate = estimate_table(estimate_plan(tmp_path)).reset_index()
    start = datetime.datetime(2026, 11, 1, 9, tzinfo=datetime.UTC)
    line = RunSummaryRow(
        step="models", piece="all", sitting=1, start=run_summary.utc_text(start),
        end=run_summary.utc_text(start + datetime.timedelta(seconds=60)), seconds=60.0,
        memory_peak_mib=1.0, rows=1000, columns=5, big_o="O(n)", operations=1e6)
    caption = run_summary.run_summary_artifact([line], {}, estimate=estimate).caption
    assert REFERENCE.search(caption) is not None, caption


def test_a_finished_run_of_another_workflow_leaves_the_shipped_rates(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    operations = planned_operations(tmp_path)
    for version in (1, 2, 3):
        plant_finished_run(tmp_path, version, 1e-6, operations, workflow="effects")
    evidence = estimate_plan(tmp_path).proposals[0].evidence
    assert REFERENCE.search(evidence) is not None, evidence


def test_after_three_runs_the_plan_shows_a_range_from_the_lowest_and_highest_rates(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_runs(tmp_path, [900, 1500, 2400])
    # A run not finished yet has no Run summary, and is no part of the estimate.
    unfinished = tmp_path / "run-explore-orders-9"
    unfinished.mkdir()
    run_file.write_run_file(run_file.starting_run_file("explore"), unfinished / RUN_FILE)
    result = estimate_plan(tmp_path)
    evidence = result.proposals[0].evidence
    assert RANGE.search(evidence) is not None, evidence
    assert RANGE.search(evidence).groups() == ("25", "15", "40")
    assert "the range runs from its fastest to its slowest" in evidence
    # The Study's own runs replace the shipped rates.
    assert "reference machine" not in evidence
    table = estimate_table(result)
    counted = table[np.isfinite(table["operations"])]
    total = counted["operations"].sum()
    # Each step: its operations at the median, the lowest and the highest seconds per
    # operation of the three runs.
    for column, seconds in [("seconds", 1500), ("low_seconds", 900), ("high_seconds", 2400)]:
        assert counted[column].tolist() == pytest.approx(
            (counted["operations"] * seconds / total).tolist()), column


def test_a_study_estimate_under_a_minute_explains_no_range(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_runs(tmp_path, [20, 30, 40])
    evidence = estimate_plan(tmp_path).proposals[0].evidence
    assert "under a minute" in evidence and "finished runs in the Study" in evidence
    assert "The middle" not in evidence and "the range" not in evidence


def test_the_estimate_reads_only_the_last_three_finished_runs(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    # The first run was 100 times slower than the rest: only the last three are read.
    plant_runs(tmp_path, [150_000, 900, 1500, 2400])
    evidence = estimate_plan(tmp_path).proposals[0].evidence
    assert RANGE.search(evidence) is not None, evidence
    assert RANGE.search(evidence).groups() == ("25", "15", "40")


def test_rates_more_than_three_times_apart_can_t_be_estimated_yet(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    # The highest rate is 4 times the lowest.
    plant_runs(tmp_path, [600, 1500, 2400])
    evidence = estimate_plan(tmp_path).proposals[0].evidence
    assert "can't estimate yet" in evidence
    assert SHARE.search(evidence), evidence
    assert "minute" not in evidence


def test_the_third_run_s_plan_reads_the_two_runs_before_it(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_runs(tmp_path, [900, 2100])
    evidence = estimate_plan(tmp_path).proposals[0].evidence
    assert RANGE.search(evidence) is not None, evidence
    assert RANGE.search(evidence).groups() == ("25", "15", "35")


def test_a_step_with_no_earlier_rate_prevents_a_total(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    counted = estimate_table(estimate_plan(tmp_path))["operations"].dropna()
    largest = str(counted.idxmax())
    plant_runs(tmp_path, [900, 1500, 2400], not_counted=(largest,))
    result = estimate_plan(tmp_path)
    evidence = result.proposals[0].evidence
    table = estimate_table(result)
    assert pd.isna(table.loc[largest, "seconds"])
    assert table["seconds"].notna().any()
    assert run_summary.estimate_text(table) is None
    assert "about 25 minutes" not in evidence
    assert "run-explore-orders-3" in evidence
    for component in ("analysis", "graph", "assembly", "verification"):
        assert component in evidence.lower()


# --- The Search plan (D25 Q5, D23 Q21, as the user's G3 answer changed them) ---------------
# Before anything runs, the Run plan shows each search stage's options, its fits and its
# relative cost (its share of the stated operations), with the budget in minutes and hours. The
# budget always reads as fits, as the search reads it (0.6's D23). A finished run's speed says
# only how long those fits should take here, in the caption.


def search_plan_of(study: Path, *, search_setting: str = "default",
                   budget: str | None = None, rounds: str | None = None
                   ) -> ArtifactData | None:
    """The Search plan of an explore run over the Clean dataset in `study`, or None. The Run
    file's `suite.rounds` is `rounds`, where given."""
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    explore["suite"]["search"] = search_setting
    explore["suite"]["budget"] = budget
    if rounds is not None:
        explore["suite"]["rounds"] = rounds
    result = plan_of(study, explore)
    return next((artifact for artifact in result.artifacts
                 if artifact.id == run_plan.SEARCH_PLAN_ID), None)


def test_the_search_plan_shows_each_stage_s_options_fits_and_relative_cost(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plan = search_plan_of(tmp_path)
    assert plan is not None
    table = plan.data
    assert {"stage", "options", "fits", "relative_cost"} <= set(table.columns)
    assert set(table["stage"]) <= {*moves.STAGE_PINS, search.NEIGHBOUR_STAGE, "models"}
    assert "models" in set(table["stage"]) and "interactions" in set(table["stage"])
    assert (table["fits"] >= 0).all()
    assert table["relative_cost"].sum() == pytest.approx(1)
    # Relative costs only: no clock estimate in the table.
    assert not [column for column in table.columns
                if "second" in column or "minute" in column]


def test_the_search_plan_says_the_target_gate_warns_and_stops_no_search_unless_it_is_off(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    gated = search_plan_of(tmp_path)
    ungated = search_plan_of(tmp_path, rounds="off")
    assert gated is not None and ungated is not None
    assert "Target gate" in gated.caption
    assert re.search(r"\banyway\b", gated.caption), gated.caption
    assert "search stops" not in gated.caption and "aren't made" not in gated.caption
    assert "Target gate" not in ungated.caption
    pd.testing.assert_frame_equal(gated.data, ungated.data)


@pytest.mark.parametrize("level", [None, "off", "gate", "one", "shrink"])
def test_the_search_plan_states_the_level_of_the_search_s_rounds(
        tmp_path: Path, level: str | None) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plan = search_plan_of(tmp_path, rounds=level)
    assert plan is not None
    stated = "one" if level is None else level
    assert re.search(rf'suite\.rounds is "{stated}"', plan.caption), plan.caption
    assert "halving rounds" in plan.caption, "the other rounds, by their own name"
    # Only a search that shortens its lists can fit them again, up to three times in all.
    assert ("3 cycles" in plan.caption) == (level == "shrink")


def test_a_first_run_s_search_plan_reads_the_budget_as_fits_and_says_so(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plan = search_plan_of(tmp_path)
    assert plan is not None
    assert f"{search.DEFAULT_BUDGET_FITS} fits" in plan.caption
    assert search.budget_text(search.DEFAULT_BUDGET_MINUTES) in plan.caption


@pytest.mark.parametrize("seconds", [0.01, 1e7])
def test_a_finished_run_s_speed_changes_no_count_in_the_search_plan(
        tmp_path: Path, seconds: float) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    first = search_plan_of(tmp_path, budget="90 minutes")
    plant_runs(tmp_path, [seconds])
    later = search_plan_of(tmp_path, budget="90 minutes")
    assert first is not None and later is not None
    pd.testing.assert_frame_equal(later.data, first.data)
    for plan in (first, later):
        assert search.budget_text(90) in plan.caption
        assert "270 fits" in plan.caption


def search_plan_at(training_rows: int, validation_rows: int, *, target_type: str = "numeric",
                   model: str = "ols", pin: dict[str, object] | None = None,
                   seconds_per_operation: float | None = None,
                   targets: int = 9) -> ArtifactData:
    """The Search plan of `model` alone, fixed at `pin` where given, over `targets` Targets of
    `target_type`, the sizes given as counts, at the Study's measured `seconds_per_operation`
    where given. Neither ols nor logit has a setting to draw, so the halving has one
    candidate per Target whatever the budget."""
    values = pd.Series(np.arange(10, dtype=float))
    predictors = [f"measure_{index}" for index in range(4)]
    names = [f"target_{index}" for index in range(targets)]
    columns = dict.fromkeys([*predictors, *names], values)
    types = dict.fromkeys(predictors, "numeric") | dict.fromkeys(names, target_type)
    dataset = SimpleNamespace(columns=columns, types=types)
    content = explore_run_file(targets=dict.fromkeys(names, predictors), grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    content["suite"]["only"] = [model]
    if pin is not None:
        content["suite"]["pin"] = {model: pin}
    sizes = {"n": float(training_rows + validation_rows), "n_tr": float(training_rows),
             "n_v": float(validation_rows)}
    return run_plan.search_plan_artifact(content["suite"], sizes, run_plan._roles_of(content),
                                         [dataset], seconds_per_operation)


@pytest.mark.parametrize(("training_rows", "validation_rows", "expected"), [
    (25_000, 50_000, 9), (25_000, 50_001, 18), (25_001, 50_000, 27),
])
def test_the_search_plan_counts_no_fit_for_a_halving_round_that_repeats_its_rows(
        training_rows: int, validation_rows: int, expected: int) -> None:
    # Each Target has its own halving, whose one candidate reaches every round.
    table = search_plan_at(training_rows, validation_rows).data.set_index("stage")
    assert table.at["models", "fits"] == expected


@pytest.mark.parametrize(("target_type", "model", "lists"), [
    ("numeric", "ols", {"full", "pruned", "elastic_net", "grid", "mutual_information",
                        "relief", "stability"}),
    # Elastic net's list is a number Target's only.
    ("boolean", "logit", {"full", "pruned", "grid", "mutual_information", "relief",
                          "stability"}),
])
def test_the_search_plan_counts_two_fits_a_target_for_each_list_its_search_can_try(
        target_type: str, model: str, lists: set[str]) -> None:
    plan = search_plan_at(25_000, 50_000, target_type=target_type, model=model)
    table = plan.data.set_index("stage")
    assert set(table.at["predictors", "options"].split(", ")) == lists
    assert table.at["predictors", "fits"] == 9 * 2 * len(lists)


def test_the_search_plan_s_predictors_stage_costs_the_screens_work_beside_its_fits() -> None:
    table = search_plan_at(25_000, 50_000).data.set_index("stage")
    a_fit = table["relative_cost"] / table["fits"]
    assert a_fit["predictors"] > 1.001 * a_fit["interactions"], "the same stand-ins' fits"


def test_the_search_plan_counts_the_screen_a_pin_names_where_every_model_is_pinned() -> None:
    plan = search_plan_at(25_000, 50_000, pin={"predictors": "relief"})
    table = plan.data.set_index("stage")
    assert table.at["predictors", "options"] == "relief"
    assert table.at["predictors", "fits"] == 0
    assert table.at["predictors", "relative_cost"] > 0
    assert "the screens whose lists the pins name" in plan.caption


def test_the_search_plan_has_no_predictors_row_where_every_pin_names_no_screen() -> None:
    plan = search_plan_at(25_000, 50_000, pin={"predictors": "pruned"})
    assert "predictors" not in set(plan.data["stage"])


def test_the_search_plan_s_relative_cost_prices_only_the_first_round_where_rows_repeat(
        ) -> None:
    plan = search_plan_at(25_000, 50_000)
    table = plan.data.set_index("stage")
    sizes = {"n": 75_000.0, "n_tr": 25_000.0, "n_v": 50_000.0, "p": 4, "q": 5, "K": 1}
    ols = model_cost_of("ols", sizes, {}).operations
    tree = model_cost_of(search.TREE_STAND_IN, sizes, search.TREE_STAND_IN_SETTINGS).operations
    # A stage's fits are half ols and half the tree stand-in.
    stage = table.at["interactions", "fits"] / 2 * (ols + tree)
    assert table.at["models", "relative_cost"] / table.at["interactions", "relative_cost"] == (
        pytest.approx(9 * ols / stage))
    assert "fits a candidate again at each round it reaches" not in plan.caption


def test_the_search_plan_gives_each_target_s_search_the_whole_budget() -> None:
    one, nine = (search_plan_at(25_000, 50_000, model="gradient_boosting", targets=targets)
                 .data.set_index("stage").at["models", "fits"] for targets in (1, 9))
    assert one > 1, "settings drawn beside the default"
    assert nine == 9 * one


def minutes_in(text: str) -> list[float]:
    """Every duration `text` gives in seconds, minutes or hours, in minutes."""
    in_minutes = {"second": 1 / 60, "minute": 1.0, "hour": 60.0}
    return [float(number.replace(",", "")) * in_minutes[unit] for number, unit in
            re.findall(r"(\d[\d,]*(?:\.\d+)?) (second|minute|hour)", text)]


def search_plan_taking(minutes: float, *, targets: int = 1, model: str = "ols",
                       training_rows: int = 25_000) -> ArtifactData:
    """`search_plan_at`'s plan of `model` over `targets` Targets, its budget the default 20
    minutes, in a Study whose measured speed makes its planned work take `minutes`."""
    plan_at = partial(search_plan_at, training_rows, 50_000, model=model, targets=targets)
    row = plan_at().data.set_index("stage").loc["interactions"]
    sizes = {"n": training_rows + 50_000.0,
             "n_tr": float(min(training_rows, search.STAGE_TRAINING_ROWS)), "n_v": 50_000.0,
             "p": 4, "q": 5, "K": 1}
    pair = (model_cost_of("ols", sizes, {}).operations
            + model_cost_of(search.TREE_STAND_IN, sizes,
                            search.TREE_STAND_IN_SETTINGS).operations)
    planned = row["fits"] / 2 * pair / row["relative_cost"]
    return plan_at(seconds_per_operation=minutes * 60 / planned)


@pytest.mark.parametrize("minutes", [2.0, 200.0])
def test_the_search_plan_says_where_its_fits_should_take_far_from_the_minutes_asked_for(
        minutes: float) -> None:
    caption = search_plan_taking(minutes).caption
    assert search.budget_text(search.DEFAULT_BUDGET_MINUTES) in caption
    # The tolerance leaves room for rounding, and for the screens, which are no fits.
    assert any(stated == pytest.approx(minutes, rel=0.1) for stated in minutes_in(caption)
               ), caption
    assert "suite.budget" in caption, "the setting to change"


FAR_WORDS = re.compile(r"far (?:more|less) than the")


@pytest.mark.parametrize(("targets", "minutes", "far"), [
    (1, 45.0, "far more than the"), (3, 45.0, None), (3, 25.0, "far less than the"),
    (3, 150.0, "far more than the"),
])
def test_the_search_plan_compares_every_target_s_time_with_every_target_s_minutes(
        targets: int, minutes: float, far: str | None) -> None:
    # Each Target's search has the whole budget, so 45 minutes over 3 Targets is no overrun.
    caption = search_plan_taking(minutes, targets=targets).caption
    found = FAR_WORDS.search(caption)
    assert (found and found[0]) == far, caption
    assert minutes_in(caption).count(20) >= 1, "the budget of one Target"
    if targets == 3:
        assert "3 Targets" in caption
        assert 60 in minutes_in(caption), "the minutes of the 3 Targets together"
    else:
        assert "Targets" not in caption[:caption.index("One row for each stage")], caption


@pytest.mark.parametrize(("minutes", "stated"), [
    (0.4, "less than a minute"), (1.2, "about 1 minute,"), (45.4, "about 45 minutes,"),
    (59.8, "about 1 hour,"), (105.0, "about 2 hours,"), (46_697.0, "about 778 hours,"),
])
def test_the_search_plan_gives_its_time_to_the_nearest_minute_or_hour_from_one_earlier_run(
        minutes: float, stated: str) -> None:
    caption = search_plan_taking(minutes).caption
    assert stated in caption, caption
    assert "one earlier run" in caption


def test_a_search_plan_whose_stages_cost_most_names_the_settings_that_skip_them() -> None:
    plan = search_plan_taking(200.0, model="gradient_boosting", training_rows=1_000_000)
    share = plan.data.set_index("stage").at["models", "relative_cost"]
    assert share < 0.5, "the stages hold most of the cost"
    assert 'suite.search to "off"' in plan.caption
    assert "suite.pin" in plan.caption[:plan.caption.index("One row for each stage")]
    assert "Give a smaller suite.budget" not in plan.caption


def test_a_search_plan_whose_halving_costs_most_offers_a_smaller_budget_and_no_promise(
        ) -> None:
    plan = search_plan_taking(200.0, model="gradient_boosting")
    share = plan.data.set_index("stage").at["models", "relative_cost"]
    assert share > 0.5, "halving holds most of the cost"
    assert "Give a smaller suite.budget" in plan.caption
    assert "doesn't promise" in plan.caption
    assert 'suite.search to "off"' not in plan.caption


def test_the_search_plan_says_why_a_budget_of_60_fits_can_plan_fewer() -> None:
    plan = search_plan_at(25_000, 50_000, model="gradient_boosting", targets=1)
    assert plan.data["fits"].sum() < search.DEFAULT_BUDGET_FITS
    why = r"fewer fits than the budget's 60[^.]*counts as more than one"
    assert re.search(why, plan.caption), plan.caption


def test_the_search_plan_says_once_that_the_search_can_make_other_fits_than_it_expects(
        ) -> None:
    caption = search_plan_at(25_000, 50_000).caption
    assert caption.count("fits the plan expects") == 1
    for reason in ("come out the same", "class balancing", "k-nearest neighbours",
                   "can't be fitted"):
        assert reason in caption, reason


@pytest.mark.parametrize(("model", "told"), [("ols", True), ("shallow_tree", False)])
def test_the_search_plan_says_that_straightening_can_add_fits_it_doesnt_count(
        model: str, told: bool) -> None:
    assert moves.can_straighten(model) == told
    plan = search_plan_at(25_000, 50_000, model=model)
    assert ("straightened can take one or two more fits" in plan.caption) == told
    assert moves.PREPARATION_STAGE not in set(plan.data["stage"])


def test_a_search_plan_with_every_model_pinned_says_that_nothing_is_searched() -> None:
    for seconds in (None, 1e-15, 1e3):
        caption = search_plan_at(25_000, 50_000, pin={"predictors": "relief"},
                                 seconds_per_operation=seconds).caption
        assert "nothing is searched" in caption
        assert not re.search(r"\bhalving\b|\bfits\b", caption, re.IGNORECASE), caption


def test_the_search_plan_offers_a_larger_budget_only_where_a_model_has_settings_to_vary(
        ) -> None:
    captions = {model: search_plan_at(25_000, 50_000, model=model,
                                      seconds_per_operation=1e-15).caption
                for model in ("ols", "gradient_boosting")}
    assert "Give a larger suite.budget" in captions["gradient_boosting"]
    assert "Give a larger suite.budget" not in captions["ols"]
    assert "suite.add" in captions["ols"], "the setting to change"


@pytest.mark.parametrize("seconds_per_operation", [1e-15, 1e3])
def test_the_search_plan_offers_no_budget_where_every_model_is_pinned(
        seconds_per_operation: float) -> None:
    caption = search_plan_at(25_000, 50_000, pin={"predictors": "relief"},
                             seconds_per_operation=seconds_per_operation).caption
    assert "A different suite.budget wouldn't change it" in caption
    assert "suite.pin" in caption, "the setting to change"


def test_the_search_plan_names_no_setting_where_its_fits_should_take_the_minutes_asked_for(
        ) -> None:
    caption = search_plan_taking(search.DEFAULT_BUDGET_MINUTES).caption
    stated = [minutes for minutes in minutes_in(caption)
              if minutes == pytest.approx(search.DEFAULT_BUDGET_MINUTES, rel=0.1)]
    assert len(stated) >= 2, f"the minutes asked for and the time expected: {caption}"
    assert "suite.budget" not in caption


def test_a_first_run_s_search_plan_gives_no_time_but_the_minutes_asked_for() -> None:
    caption = search_plan_at(25_000, 50_000).caption
    assert set(minutes_in(caption)) == {search.DEFAULT_BUDGET_MINUTES}, caption
    assert "suite.budget" not in caption


@pytest.mark.parametrize("count", [1, 4])
def test_an_explore_plan_says_how_many_models_get_interaction_fits(
        tmp_path: Path, count: int) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    explore["suite"]["interaction_models"] = count
    result = plan_of(tmp_path, explore)
    said = " ".join([result.proposals[0].evidence,
                     *(artifact.caption for artifact in result.artifacts)])
    sentences = re.split(r"(?<=[.:])\s+", " ".join(said.split()))
    assert any("interaction" in sentence.lower() and re.search(rf"\b{count}\b", sentence)
               for sentence in sentences), said


def models_estimate_of(folder: Path, interactions: int, interaction_models: int) -> str:
    """The models step's row of an explore plan's time estimate, its counted and projected
    work, for one Target, at `suite.interactions` and `suite.interaction_models`."""
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    explore["suite"].update(interactions=interactions, interaction_models=interaction_models)
    result = plan_of(folder, explore)
    (estimate,) = [artifact for artifact in result.artifacts
                   if artifact.id == run_plan.ESTIMATE_ARTIFACT_ID]
    (row,) = estimate.data[estimate.data["step"] == "models"].to_dict("records")
    return " ".join(str(row.get(column, "")) for column in ("operations", "projected_work"))


@pytest.mark.parametrize("count", [1, 4])
def test_the_plan_s_estimate_counts_interaction_fits_for_the_best_models_only(
        tmp_path: Path, count: int) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    said = models_estimate_of(tmp_path, 10, count)
    sentences = re.split(r"(?<=[.:])\s+", " ".join(said.split()))
    assert any("interaction" in sentence.lower() and re.search(rf"\b{count}\b", sentence)
               for sentence in sentences), said


def test_the_plan_s_estimate_counts_no_interaction_fits_with_no_interactions(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    assert "interaction" not in models_estimate_of(tmp_path, 0, 3).lower()
    assert "interaction" in models_estimate_of(tmp_path, 10, 3).lower()


def test_a_plan_with_the_search_off_has_no_search_plan(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    assert search_plan_of(tmp_path, search_setting="off") is None


def search_plan_job(targets: int) -> Callable[[], None]:
    """Plan the search over `targets` number Targets of 250,000 rows, each with the same four
    Predictors, the columns already loaded: the plan loops over the Targets and their models."""
    values = pd.Series(np.arange(250_000, dtype=float))
    predictors = [f"measure_{index}" for index in range(4)]
    names = [f"target_{index}" for index in range(targets)]
    columns = dict.fromkeys([*predictors, *names], values)
    dataset = SimpleNamespace(columns=columns, types=dict.fromkeys(columns, "numeric"))
    content = explore_run_file(targets=dict.fromkeys(names, predictors), grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    roles = run_plan._roles_of(content)
    sizes = {"n": 250_000.0, "n_tr": 150_000.0}

    def plan() -> None:
        artifact = run_plan.search_plan_artifact(content["suite"], sizes, roles, [dataset],
                                                 None)
        assert "models" in set(artifact.data["stage"])

    return plan


@pytest.mark.slow
@pytest.mark.scaling
def test_the_search_plan_s_runtime_and_peak_track_the_targets() -> None:
    scaling.check_time_scales(search_plan_job, (8, 16))
    scaling.check_peak_flat(search_plan_job, (8, 16))


# --- What a split by each Grouping column would cost ------------------------------------------
# A table beside the Search plan, `run_plan.CATEGORY_SEARCHES_ID`: one row for each Target and
# Grouping column, with its `categories`, the `searches` a split makes (one for each category
# and one on all rows), their cost as `times_one_search`, and `expected_minutes`, empty before
# any run has finished.


def split_study(study: Path) -> None:
    """Orders of three sites and two shifts, each group with 600 Training rows or more. A
    fourth site has rows in the Validation part alone, so no search could learn from it."""
    table = orders_table({"north": 1_200, "south": 1_200, "east": 1_200, "new": 300})
    table["shift"] = np.where(np.arange(len(table)) // 2 % 2 == 0, "day", "night")
    part = np.where(np.arange(len(table)) % 2 == 0, "training", "validation")
    part[table["site"] == "new"] = "validation"
    write_clean_dataset(study, table, TYPES | {"shift": {"type": "categorical"}}, part=part)


def split_plan_of(study: Path, *, grouping: tuple[str, ...] = ("site", "shift"),
                  search_setting: str = "default") -> ArtifactData | None:
    """What the plan of an explore run says a split costs, or None where it says nothing."""
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=list(grouping),
                               periods=[], clean_datasets=[CLEAN])
    explore["suite"].update(search=search_setting, only=["ols"])
    return next((artifact for artifact in plan_of(study, explore).artifacts
                 if artifact.id == run_plan.CATEGORY_SEARCHES_ID), None)


def test_the_plan_says_how_many_searches_a_split_by_each_grouping_column_makes(
        tmp_path: Path) -> None:
    split_study(tmp_path)
    plan = split_plan_of(tmp_path)
    assert plan is not None
    assert plan.data["target"].tolist() == ["revenue", "revenue"]
    table = plan.data.set_index("grouping_column")
    assert table["categories"].to_dict() == {"site": 3, "shift": 2}
    assert table["searches"].to_dict() == {"site": 4, "shift": 3}
    # No search costs more than the one on all rows, and the split makes that one too.
    assert (table["times_one_search"] > 1).all()
    assert (table["times_one_search"] <= table["searches"]).all()


def test_the_split_plan_counts_only_the_categories_a_run_would_search(tmp_path: Path) -> None:
    # "short" has one Training row too few, and "shut" no Validation row to compare models on.
    fewest = branch.FEWEST_TRAINING_ROWS
    table = orders_table({"north": 2 * fewest, "south": 2 * fewest, "short": 2 * fewest - 2,
                          "shut": 2 * fewest})
    part = np.where(np.arange(len(table)) % 2 == 0, "training", "validation")
    part[table["site"] == "shut"] = "training"
    write_clean_dataset(tmp_path, table, TYPES, part=part)
    plan = split_plan_of(tmp_path, grouping=("site",))
    assert plan is not None
    assert plan.data[["categories", "searches"]].to_numpy().tolist() == [[2, 3]]
    assert plan.data["times_one_search"].item() <= 3


def test_the_split_plan_says_how_a_run_makes_these_searches(tmp_path: Path) -> None:
    split_study(tmp_path)
    plan = split_plan_of(tmp_path)
    assert plan is not None
    assert "suite.routing" in plan.caption
    assert "No run makes" not in plan.caption
    assert f"{branch.FEWEST_TRAINING_ROWS:,} Training rows" in plan.caption


def test_a_split_costs_more_searches_worth_where_a_stage_reads_only_some_of_the_rows(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    split_study(tmp_path)
    every_row = split_plan_of(tmp_path)
    monkeypatch.setattr(search, "STAGE_TRAINING_ROWS", 300)
    capped = split_plan_of(tmp_path)
    assert every_row is not None and capped is not None
    assert (capped.data["times_one_search"] > every_row.data["times_one_search"]).all()


def test_the_split_plan_says_that_n_segments_can_cost_n_searches(tmp_path: Path) -> None:
    split_study(tmp_path)
    plan = split_plan_of(tmp_path)
    assert plan is not None
    assert f"{search.STAGE_TRAINING_ROWS:,} Training rows" in plan.caption
    assert "up to" in plan.caption
    # Each search has the whole budget, so the caption keeps it in view.
    assert search.budget_text(search.DEFAULT_BUDGET_MINUTES) in plan.caption


def test_a_split_s_expected_time_follows_a_finished_run_s_speed_and_is_empty_before_one(
        tmp_path: Path) -> None:
    split_study(tmp_path)
    before = split_plan_of(tmp_path)
    assert before is not None
    assert before.data["expected_minutes"].isna().all()
    plant_finished_run(tmp_path, 1, 1e-6, {"models": 1e9})
    slow = split_plan_of(tmp_path)
    plant_finished_run(tmp_path, 2, 3e-6, {"models": 1e9})
    slower = split_plan_of(tmp_path)
    assert slow is not None and slower is not None
    assert (slow.data["expected_minutes"] > 0).all()
    assert (slower.data["expected_minutes"] / slow.data["expected_minutes"]).tolist() == (
        pytest.approx([3, 3]))
    # Both columns' times are counted in the same search on all rows.
    one_search = slow.data["expected_minutes"] / slow.data["times_one_search"]
    assert one_search[0] == pytest.approx(one_search[1])
    counts = ["target", "grouping_column", "categories", "searches", "times_one_search"]
    pd.testing.assert_frame_equal(slower.data[counts], before.data[counts])


@pytest.mark.parametrize(("grouping", "search_setting"), [((), "default"), (("site",), "off")])
def test_a_plan_with_nothing_to_split_or_search_says_nothing_of_a_split(
        tmp_path: Path, grouping: tuple[str, ...], search_setting: str) -> None:
    split_study(tmp_path)
    assert split_plan_of(tmp_path, grouping=grouping, search_setting=search_setting) is None


def split_plan_job(folder: Path, stores: int) -> Callable[[], object]:
    """Plan a run whose one Grouping column has `stores` stores, over the same 240,000 rows."""
    study = scaling.new_folder_in(folder)
    write_clean_dataset(study, orders_table({f"s{number}": 240_000 // stores
                                             for number in range(stores)}), TYPES)
    return lambda: split_plan_of(study, grouping=("site",)).data


@pytest.mark.slow
@pytest.mark.scaling
def test_the_split_plan_s_runtime_and_peak_track_the_categories(tmp_path: Path) -> None:
    scaling.check_time_scales(lambda stores: split_plan_job(tmp_path, stores), (150, 300))
    scaling.check_peak_flat(lambda stores: split_plan_job(tmp_path, stores), (150, 300))


# --- The leakage checks -----------------------------------------------------------------------


def leaky_table() -> pd.DataFrame:
    """Orders whose revenue each Unit's own level moves, with planted columns beside them:
    `revenue_echo`, revenue's own value nearly; `ticket`, an identifier on one row each;
    `outcome_date`, ten days after each order; `billing_date`, five days after each order,
    but three days after the outcome on three Training rows; and `review_score`. Every other
    row is in the Validation part, the first in the Training part."""
    table = orders_table({"north": 600, "south": 400})
    rng = np.random.default_rng(5)
    units = table["unit_id"].str[1:].astype(int).to_numpy()
    level = rng.normal(0, 10, 100)
    revenue = 50 + level[units] + rng.normal(0, 8, len(table))
    table["revenue"] = [f"{value:.2f}" for value in revenue]
    echo = revenue + rng.normal(0, 0.5, len(table))
    table["revenue_echo"] = [f"{value:.2f}" for value in echo]
    table["ticket"] = [f"T{row:05d}" for row in range(len(table))]
    ordered = pd.to_datetime(table["order_date"])
    outcome = ordered + pd.Timedelta(days=10)
    billing = ordered + pd.Timedelta(days=5)
    billing[[0, 2, 4]] = outcome[[0, 2, 4]] + pd.Timedelta(days=3)
    table["outcome_date"] = outcome.dt.strftime("%Y-%m-%d")
    table["billing_date"] = billing.dt.strftime("%Y-%m-%d")
    table["review_score"] = [str(value) for value in rng.integers(1, 6, len(table))]
    return table


LEAKY_TYPES = TYPES | {"revenue_echo": {"type": "numeric"}, "ticket": {"type": "identifier"},
                       "outcome_date": {"type": "date"}, "billing_date": {"type": "date"},
                       "review_score": {"type": "integer"}}


def leaky_plan(study: Path, predictors: list[str], workflow: str = "explore",
               change: dict[str, object] | None = None) -> StepResult:
    """The Run plan of a run with revenue as its Target and `predictors`, over the leaky
    orders written into `study`, its Run file's effects section updated by `change`."""
    write_clean_dataset(study, leaky_table(), LEAKY_TYPES)
    content = explore_run_file(targets={"revenue": predictors}, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    content["effects"].update(change or {})
    return plan_of(study, content, workflow)


def left_out_proposals(result: StepResult, column: str) -> list[Proposal]:
    """The plan's Proposals, beside the Run plan's own, to leave `column` out."""
    return [proposal for proposal in result.proposals
            if proposal.id != run_file.RUN_PLAN_ID and proposal.columns == [column]]


def test_a_too_good_predictor_is_proposed_out_with_a_warning(tmp_path: Path) -> None:
    result = leaky_plan(tmp_path, ["staff", "revenue_echo"])
    (proposal,) = left_out_proposals(result, "revenue_echo")
    assert proposal.warn and all("revenue_echo" in warning for warning in proposal.warn)
    assert "revenue_echo" in proposal.evidence and "revenue" in proposal.evidence
    assert left_out_proposals(result, "staff") == []
    assert result.proposals[0].id == run_file.RUN_PLAN_ID


def test_each_leave_out_proposal_cites_the_plan_s_table_of_its_findings(tmp_path: Path) -> None:
    result = leaky_plan(tmp_path, ["staff", "unit_id", "revenue_echo"])
    proposals = [*left_out_proposals(result, "revenue_echo"),
                 *left_out_proposals(result, "unit_id")]
    assert len(proposals) == 2
    (table,) = [artifact for artifact in result.artifacts
                if artifact.id == run_plan.LEAKAGE_ARTIFACT_ID]
    for proposal in proposals:
        assert proposal.artifact_ids == [run_plan.LEAKAGE_ARTIFACT_ID]
        (column,) = proposal.columns
        (row,) = table.data[table.data["Column"] == column].to_dict("records")
        assert row["Target"] == "revenue" and row["Finding"] in proposal.evidence


def test_the_leakage_audit_reads_no_row_the_split_left_out(tmp_path: Path) -> None:
    """`revenue_echo` gives revenue away on the rows the Split kept, and is noise on those it
    left out, in Training and Validation alike."""
    table = leaky_table()
    left_out = np.arange(len(table)) % 10 < 6
    noise = np.random.default_rng(8).normal(50, 13, len(table))
    noisy = table.assign(revenue_echo=np.where(
        left_out, [f"{value:.2f}" for value in noise], table["revenue_echo"]))
    content = explore_run_file(targets={"revenue": ["staff", "revenue_echo"]}, grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    found = []
    for name, rows in (("same", table), ("noisy", noisy)):
        study = tmp_path / name
        study.mkdir()
        write_clean_dataset(study, rows, LEAKY_TYPES, left_out=left_out)
        found.append([proposal.evidence for proposal in
                      left_out_proposals(plan_of(study, content), "revenue_echo")])
    assert len(found[0]) == 1
    assert found[1] == found[0]


def leave_out_decided(answer: str) -> dict[str, object]:
    """A Decision with `answer` on a `leave_out:` Proposal, as the Run file keeps it."""
    return {"answer": answer, "reason": "", "date": "2026-12-03", "new_value": None,
            "made_in_bulk": False, "stale": False}


def test_explore_reads_a_predictor_an_accepted_leave_out_names_no_further(
        tmp_path: Path) -> None:
    result = leaky_plan(tmp_path, ["staff", "revenue_echo"])
    (proposal,) = left_out_proposals(result, "revenue_echo")
    content = explore_run_file(targets={"revenue": ["staff", "revenue_echo"]}, grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    content["decisions"] = {proposal.id: leave_out_decided("accept"),
                            "leave_out:revenue:staff": leave_out_decided("reject")}
    step = next(step for step in workflows.EXPLORE.steps
                if step.function is steps_explore_dataset.clean_dataset_and_objective)
    # The step sees only the leave_out: Decisions, so a later one keeps it.
    content["decisions"]["prune:revenue:1"] = leave_out_decided("accept")
    sections = workflows.run_file_sections(step.reads, content)
    assert sorted(sections["decisions"]) == [proposal.id, "leave_out:revenue:staff"]
    explored = step.function(StepInputs(run_file=sections, study_folder=tmp_path))
    (profile,) = [artifact.data for artifact in explored.artifacts
                  if artifact.data.get("target") == "revenue" and "predictors" in artifact.data]
    assert profile["predictors"] == ["staff"]


def test_a_hypothesis_naming_a_predictor_left_out_is_refused_naming_it(tmp_path: Path) -> None:
    leaky_plan(tmp_path, ["staff", "revenue_echo"])
    content = explore_run_file(targets={"revenue": ["staff", "revenue_echo"]}, grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    content["objective"]["hypotheses"] = [
        {"claim": "The echo moves revenue", "target": "revenue",
         "predictors": ["revenue_echo"], "direction": "greater", "notes": ""}]
    content["decisions"] = {"leave_out:revenue:revenue_echo": leave_out_decided("accept")}
    with pytest.raises(Refused, match="revenue_echo.*left out"):
        steps_explore_dataset.clean_dataset_and_objective(
            StepInputs(run_file=content, study_folder=tmp_path))


def test_an_identifier_that_predicts_is_proposed_out(tmp_path: Path) -> None:
    result = leaky_plan(tmp_path, ["staff", "unit_id", "ticket"])
    (proposal,) = left_out_proposals(result, "unit_id")
    assert proposal.warn == [] and proposal.refuse == []
    assert "unit_id" in proposal.evidence
    # An identifier on one row each predicts nothing in the Validation part.
    assert left_out_proposals(result, "ticket") == []


def test_a_plan_whose_predictors_all_pass_proposes_leaving_none_out(tmp_path: Path) -> None:
    result = leaky_plan(tmp_path, ["staff", "review_score"])
    assert [proposal.id for proposal in result.proposals] == [run_file.RUN_PLAN_ID]


def test_a_date_recorded_after_the_outcome_is_refused_in_effects(tmp_path: Path) -> None:
    result = leaky_plan(tmp_path, ["staff", "order_date", "billing_date"], "effects",
                        {"outcome_time_column": "outcome_date"})
    refusals = result.proposals[0].refuse
    (refusal,) = [sentence for sentence in refusals if "billing_date" in sentence]
    assert "outcome_date" in refusal and "revenue" in refusal
    # order_date is always before the outcome.
    assert not any("order_date" in sentence for sentence in refusals)


def test_a_child_of_the_target_in_the_drawn_causal_graph_is_refused_as_a_predictor(
        tmp_path: Path) -> None:
    def node(name: str, columns: list[str]) -> graph.Node:
        return graph.Node(name=name, datasets=[
            graph.AttachedDataset(dataset=CLEAN, columns=columns, unit_key="unit_id")])

    drawn = graph.CausalGraph(
        version="causal-graph-1",
        nodes=[node("Staffing", ["staff"]), node("Revenue", ["revenue"]),
               node("Review", ["review_score", "billing_date"])],
        edges=[("Staffing", "Revenue"), ("Revenue", "Review"), ("Staffing", "Review")])
    graph.write_causal_graph(drawn, tmp_path)
    write_clean_dataset(tmp_path, leaky_table(), LEAKY_TYPES)
    content = explore_run_file(targets={"revenue": ["staff", "review_score"]}, grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    content["inputs"]["causal_graphs"] = ["causal-graph-1"]
    refusals = plan_of(tmp_path, content, "effects").proposals[0].refuse
    (refusal,) = [sentence for sentence in refusals if "review_score" in sentence]
    for words in ("revenue", "Review", "causal-graph-1"):
        assert words in refusal
    # Staffing causes Revenue: a parent, not a child.
    assert not any(re.search(r"\bstaff\b", sentence) for sentence in refusals)


# When each Predictor became known (0.6's ticket 36)


def a_known_time(column: str, known_at: str | None = None) -> dict[str, object]:
    """The Run file's word on when `column` was known: by the date `known_at`, or, with none,
    before the outcome."""
    return {"column": column, "known_at": known_at, "before_outcome": known_at is None,
            "notes": ""}


def timed_run_file(predictors: list[str], *named: dict[str, object], workflow: str = "explore",
                   scope: str = "full", target: str = "revenue",
                   outcome_time: str | None = "outcome_date") -> dict[str, object]:
    """A run of `target` over the leaky orders whose Run file names when columns were known."""
    content = explore_run_file(targets={target: predictors}, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    content["workflow"] = workflow
    content["analysis"]["explore"] = scope
    content["effects"]["outcome_time_column"] = outcome_time
    if named:
        content["columns"]["known_times"] = list(named)
    return content


def timed_plan(study: Path, content: dict[str, object]) -> StepResult:
    """The Run plan of `content` over the leaky orders, given only what the runner gives it."""
    write_clean_dataset(study, leaky_table(), LEAKY_TYPES)
    workflow = workflows.workflow_of(content)
    sections = workflows.run_file_sections(workflow.steps[0].reads, content)
    return plan_of(study, sections, content["workflow"])


def table_of(result: StepResult, artifact_id: str) -> ArtifactData:
    found = [artifact for artifact in result.artifacts if artifact.id == artifact_id]
    assert len(found) == 1, f"the plan makes no {artifact_id}"
    assert artifact_id in result.proposals[0].artifact_ids
    return found[0]


def known_times_of(result: StepResult) -> dict[str, dict[str, str]]:
    """What the plan lists of each Predictor's time, by its name."""
    table = table_of(result, KNOWN_TIMES_ID).data
    assert list(table.columns) == ["Target", "Predictor", "Known", "Why"]
    return {row["Predictor"]: row for row in table.to_dict("records")}


def leakage_check_of(result: StepResult, words: str) -> dict[str, str]:
    """The one row on the check named with `words`: whether it ran for its Target, and why."""
    table = table_of(result, LEAKAGE_CHECKS_ID).data
    assert list(table.columns) == ["Target", "Check", "Ran", "Why"]
    [row] = table[table["Check"].str.contains(words)].to_dict("records")
    return row


# order_date is before every outcome, and billing_date after it on three Training rows.
@pytest.mark.parametrize("workflow", ["explore", "effects"])
@pytest.mark.parametrize("column", ["revenue_echo", "review_score"])
def test_a_column_known_by_a_date_after_the_outcome_is_refused_whatever_its_score(
        tmp_path: Path, workflow: str, column: str) -> None:
    result = timed_plan(tmp_path, timed_run_file(
        ["staff", column], a_known_time(column, "billing_date"), workflow=workflow))
    [refusal] = result.proposals[0].refuse
    for words in (column, "billing_date", "outcome_date", "revenue", "3 Training rows"):
        assert words in refusal
    assert "later" in known_times_of(result)[column]["Known"]


@pytest.mark.parametrize("workflow", ["explore", "effects"])
@pytest.mark.parametrize("known_at", ["order_date", None])
def test_the_same_values_named_as_known_early_are_kept(
        tmp_path: Path, workflow: str, known_at: str | None) -> None:
    content = timed_run_file(["staff", "revenue_echo"], a_known_time("revenue_echo", known_at),
                             workflow=workflow)
    result = timed_plan(tmp_path, content)
    assert result.proposals[0].refuse == []
    listed = known_times_of(result)
    assert "before the outcome" in listed["revenue_echo"]["Known"]
    if known_at is not None:
        assert known_at in listed["revenue_echo"]["Why"]
    # The user's word alone isn't listed as a date that was checked is.
    is_word = known_at is None
    assert ("said to be" in listed["revenue_echo"]["Known"]) == is_word
    assert ("rests on your word" in listed["revenue_echo"]["Why"]) == is_word
    assert listed["staff"]["Known"] == "not known"
    if workflow == "explore":
        read = steps_explore_dataset.clean_dataset_and_objective(
            StepInputs(run_file=content, study_folder=tmp_path))
        [profile] = [artifact.data for artifact in read.artifacts
                     if artifact.id == "profile:explore-revenue"]
        assert profile["predictors"] == ["staff", "revenue_echo"]


@pytest.mark.parametrize(("workflow", "scope"), [("explore", "full"), ("explore", "eda"),
                                                 ("effects", "full")])
def test_a_column_with_no_time_is_listed_as_not_known_whatever_its_score(
        tmp_path: Path, workflow: str, scope: str) -> None:
    predictors = ["staff", "revenue_echo", "review_score"]
    result = timed_plan(tmp_path, timed_run_file(predictors, workflow=workflow, scope=scope))
    listed = known_times_of(result)
    assert list(listed) == predictors
    assert {row["Known"] for row in listed.values()} == {"not known"}
    assert "3 of the 3 listed are not known" in result.proposals[0].evidence
    assert {row["Target"] for row in listed.values()} == {"revenue"}


def test_a_named_date_with_no_outcome_time_to_compare_isn_t_shown_to_be_before_it(
        tmp_path: Path) -> None:
    result = timed_plan(tmp_path, timed_run_file(
        ["staff"], a_known_time("staff", "order_date"), outcome_time=None))
    row = known_times_of(result)["staff"]
    assert row["Known"] == "not shown to be before the outcome"
    assert "order_date" in row["Why"] and "outcome_time_column" in row["Why"]
    assert "0 of the 1 listed are not known" in result.proposals[0].evidence
    assert "1 is not shown to be before the outcome" in result.proposals[0].evidence


@pytest.mark.parametrize("known_at", ["site", "no_such_date"])
def test_a_known_time_that_names_no_date_column_is_refused(tmp_path: Path, known_at: str
                                                           ) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff"], a_known_time("staff", known_at)))
    [refusal] = result.proposals[0].refuse
    assert "staff" in refusal and known_at in refusal and "known_times" in refusal


def test_a_named_date_on_the_outcome_s_own_day_isn_t_shown_to_be_before_it(tmp_path: Path
                                                                            ) -> None:
    result = timed_plan(tmp_path, timed_run_file(
        ["staff"], a_known_time("staff", "outcome_date")))
    assert result.proposals[0].refuse == []
    row = known_times_of(result)["staff"]
    assert row["Known"] == "not shown to be before the outcome" and "same day" in row["Why"]


def test_a_known_time_for_no_predictor_is_warned_of(tmp_path: Path) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff"], a_known_time("staf")))
    [warning] = result.proposals[0].warn
    assert "staf," in warning and "known_times" in warning


@pytest.mark.parametrize("workflow", ["explore", "effects"])
@pytest.mark.parametrize("known_at", ["order_date", None])
def test_a_late_date_predictor_said_to_be_known_early_is_still_refused(
        tmp_path: Path, workflow: str, known_at: str | None) -> None:
    unnamed = timed_plan(tmp_path / "unnamed", timed_run_file(
        ["staff", "billing_date"], workflow=workflow))
    assert len(unnamed.proposals[0].refuse) == (workflow == "effects")
    assert known_times_of(unnamed)["billing_date"]["Known"] == "later than the outcome"
    named = timed_plan(tmp_path / "named", timed_run_file(
        ["staff", "billing_date"], a_known_time("billing_date", known_at), workflow=workflow))
    [refusal] = named.proposals[0].refuse
    assert "billing_date is later than outcome_date" in refusal and "known_times" in refusal
    assert known_times_of(named)["billing_date"]["Known"] == "later than the outcome"
    assert leakage_check_of(named, "named date")["Ran"] == "yes"


@pytest.mark.parametrize("scope", ["full", "eda"])
def test_a_late_date_predictor_nobody_named_is_warned_of_and_the_run_goes_on(
        tmp_path: Path, scope: str) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff", "billing_date"], scope=scope))
    plan = result.proposals[0]
    assert plan.refuse == []
    [warning] = plan.warn
    for words in ("billing_date", "revenue", "on 3 Training rows", "Only Training rows",
                  "Remove billing_date", "columns.known_times"):
        assert words in warning
    assert "1 is later than the outcome" in plan.evidence
    assert "found no problem" not in plan.evidence and "found nothing" not in plan.evidence


def test_a_date_later_only_on_held_out_rows_isn_t_read(tmp_path: Path) -> None:
    table = leaky_table()
    held_out = [row for row in range(len(table)) if row % 2 == 1]
    table["billing_date"] = table["order_date"]
    table.loc[held_out, "billing_date"] = "2099-01-01"
    write_clean_dataset(tmp_path, table, LEAKY_TYPES)
    result = plan_of(tmp_path, timed_run_file(["staff", "billing_date"]), "explore")
    assert result.proposals[0].warn == [] and result.proposals[0].refuse == []
    assert known_times_of(result)["billing_date"]["Known"] == "not known"


def test_a_plan_that_names_no_time_asks_the_same_and_a_named_one_is_asked_again(
        tmp_path: Path) -> None:
    predictors = ["staff", "review_score"]
    unnamed = timed_plan(tmp_path / "unnamed", timed_run_file(predictors))
    assert [proposal.id for proposal in unnamed.proposals] == [run_file.RUN_PLAN_ID]
    plan = unnamed.proposals[0]
    assert plan.refuse == [] and plan.warn == [] and "known_times" not in plan.change
    named = timed_plan(tmp_path / "named", timed_run_file(
        predictors, a_known_time("staff"))).proposals[0]
    assert named.change != plan.change


@pytest.mark.parametrize("column", ["revenue_echo", "unit_id"])
def test_a_flagged_column_s_question_asks_when_its_value_was_first_available(
        tmp_path: Path, column: str) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff", column]))
    [proposal] = left_out_proposals(result, column)
    asked = " ".join([proposal.evidence, *proposal.warn])
    assert re.search(r"[Ww]hen [^.?]*first available", asked)
    assert re.search(r"score (can't|doesn't|can not|cannot)", asked)


@pytest.mark.parametrize("known_at", ["order_date", None])
def test_a_flagged_column_s_question_says_that_naming_a_time_doesn_t_withdraw_it(
        tmp_path: Path, known_at: str | None) -> None:
    named = timed_plan(tmp_path / "named", timed_run_file(
        ["staff", "revenue_echo"], a_known_time("revenue_echo", known_at)))
    [proposal] = left_out_proposals(named, "revenue_echo")
    assert re.search(r"doesn't withdraw this Proposal, since", proposal.evidence)
    unnamed = timed_plan(tmp_path / "unnamed", timed_run_file(["staff", "revenue_echo"]))
    [proposal] = left_out_proposals(unnamed, "revenue_echo")
    assert "withdraw" not in proposal.evidence


def test_the_plan_s_evidence_names_the_leakage_checks_that_ran_and_what_they_found(
        tmp_path: Path) -> None:
    quiet = timed_plan(tmp_path / "quiet", timed_run_file(["staff"])).proposals[0].evidence
    assert re.search(r"one-column score and the search for a possible child of the Target ran, "
                     r"and found nothing", quiet)
    flagged = timed_plan(tmp_path / "flagged", timed_run_file(["staff", "revenue_echo"]))
    assert "found nothing" not in flagged.proposals[0].evidence
    assert "found at least one Predictor to look at" in flagged.proposals[0].evidence
    unscored = timed_plan(tmp_path / "eda", timed_run_file(["staff"], scope="eda"))
    assert "No leakage check ran" in unscored.proposals[0].evidence


def test_the_guide_names_the_leakage_checks_as_the_plan_s_table_does() -> None:
    entry = Path(__file__).parents[2] / "docs" / "guide" / "leakage-audit.md"
    words = " ".join(entry.read_text(encoding="utf-8").split()).lower()
    for check in (run_plan.SCORE_CHECK, run_plan.CHILD_CHECK, run_plan.DATE_CHECK,
                  run_plan.DRAWN_CHECK):
        assert f"**{check.lower()}:**" in words


def test_the_plan_says_which_leakage_checks_ran_and_that_no_warning_isn_t_safety(
        tmp_path: Path) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff", "review_score"]))
    for words in ("one-column score", "possible child"):
        assert leakage_check_of(result, words) | {"Ran": "yes", "Target": "revenue"} == (
            leakage_check_of(result, words))
    # No column is named with a date, so none was compared with the outcome's.
    assert leakage_check_of(result, "named date")["Ran"] == "no"
    caption = table_of(result, LEAKAGE_CHECKS_ID).caption
    assert re.search(r"no warning[^.]*(n't|\bnot\b)", caption)


def test_a_named_date_that_was_compared_is_said_to_have_been_checked(tmp_path: Path) -> None:
    result = timed_plan(tmp_path, timed_run_file(
        ["staff"], a_known_time("staff", "order_date")))
    assert leakage_check_of(result, "named date")["Ran"] == "yes"


# A score for several classes was measured first: it warns on true early readings, as the
# yes/no score does, so the plan says that none was made (the ticket's Comments).
def test_the_plan_says_the_one_column_score_didn_t_run_for_a_target_of_several_classes(
        tmp_path: Path) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff", "revenue"], target="site"))
    row = leakage_check_of(result, "one-column score")
    assert row["Ran"] == "no" and "classes" in row["Why"]
    assert leakage_check_of(result, "possible child")["Ran"] == "yes"


def test_a_plan_that_stops_before_any_model_says_that_it_scored_no_column(
        tmp_path: Path) -> None:
    result = timed_plan(tmp_path, timed_run_file(["staff"], scope="eda"))
    for words in ("one-column score", "possible child"):
        assert leakage_check_of(result, words)["Ran"] == "no"


# suite.only "best": the best of each family in the latest finished run's top slots

# The leaderboard of revenue a planted earlier run left, best first: in its top 10, two linear
# models, two forests and two single trees, each family's best first; knn, the neighbours'
# only model, at slot 11, past the top 10; and the baseline last.
EARLIER_BOARD = [
    ("gradient_boosting (full)", "boosted trees", 10.0, 9.5, 10.5),
    ("gradient_boosting (pruned)", "boosted trees", 10.5, 10.0, 11.0),
    ("ols (full)", "linear", 11.0, 10.5, 11.5),
    ("log_ols (full)", "linear", 11.2, 10.7, 11.7),
    ("random_forest (full)", "forests", 11.5, 11.0, 12.0),
    ("shallow_tree (full)", "single tree", 12.0, 11.5, 12.5),
    ("ols (pruned)", "linear", 12.5, 12.0, 13.0),
    ("quantile_median (full)", "quantile regression", 13.0, 12.5, 13.5),
    ("shallow_tree (pruned)", "single tree", 13.5, 13.0, 14.0),
    ("random_forest (pruned)", "forests", 14.0, 13.5, 14.5),
    ("knn (full)", "neighbours", 15.0, 14.5, 15.5),
    ("baseline (full)", "baseline", 20.0, 19.5, 20.5),
]
# The best of each family in its top 10, by their Run file names, and in its top 5.
BEST_IN_TOP_10 = ["gradient_boosting", "ols", "random_forest", "shallow_tree",
                  "quantile_median"]
BEST_IN_TOP_5 = ["gradient_boosting", "ols", "random_forest"]
BEST_TARGETS = {"revenue": ["staff", "site"]}


def plant_earlier_explore_run(study: Path, version: int, *,
                              targets: dict[str, list[str]] | None = None,
                              board: list[tuple[str, str, float, float, float]] | None = None,
                              leaderboard: int = 10, finished: bool = True) -> str:
    """An explore run in `study`, as the runner leaves one: its Run file naming `targets` and
    its leaderboard's `leaderboard` slots, and, in its Data packet, its Run summary and each
    Target's leaderboard ranked from `board`. A higher `version` started later; a run not
    `finished` has no Run summary or Report yet. Return its folder's name."""
    if targets is None:
        targets = BEST_TARGETS
    if board is None:
        board = EARLIER_BOARD
    plant_finished_run(study, version, 1e-6, planned_operations(study))
    folder = study / f"run-explore-orders-{version}"
    content = explore_run_file(targets=targets, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    content["suite"]["leaderboard"] = leaderboard
    run_file.write_run_file(content, folder / RUN_FILE)
    for target in targets:
        ranked = segments.leaderboard_of(number_candidates(board), size=leaderboard,
                                         yes_no=False)
        artifacts.write_artifact(ArtifactData(
            id=artifacts.artifact_id_of("table:leaderboard", target), kind="table",
            title=f"The leaderboard of {target}", caption="Every compared model, best first.",
            n=1000, data=ranked), folder / PACKET_FOLDER)
    if not finished:
        for path in (folder / PACKET_FOLDER).rglob("run-summary*"):
            path.unlink()
        (folder / "report.html").unlink()
    return folder.name


def best_plan(study: Path, targets: dict[str, list[str]] | None = None) -> StepResult:
    """The Run plan of an explore run over the Clean dataset in `study` whose suite.only is
    "best"."""
    if targets is None:
        targets = BEST_TARGETS
    explore = explore_run_file(targets=targets, grouping=[], periods=[], clean_datasets=[CLEAN])
    explore["suite"]["only"] = "best"
    return plan_of(study, explore)


def best_refusal(study: Path, targets: dict[str, list[str]] | None = None) -> str:
    """What a "best" run's plan refuses, whether it refuses the run at once or lists the
    refusal on its Proposal; empty where it refuses nothing."""
    try:
        result = best_plan(study, targets)
    except Refused as refused:
        return str(refused)
    return "\n".join(result.proposals[0].refuse)


def names_model(text: str, name: str) -> bool:
    """Whether `text` names the model `name`, by its Run file name or its title."""
    row = suite_models.model_row(name)
    return re.search(rf"(?<![a-z_]){re.escape(name)}(?![a-z_])", text) is not None or (
        row.title in text)


def test_a_best_plan_names_the_earlier_run_and_each_family_s_best_in_its_top_10(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    earlier = plant_earlier_explore_run(tmp_path, 1)
    proposal = best_plan(tmp_path).proposals[0]
    assert proposal.refuse == []
    assert earlier in proposal.evidence, "the plan says which run the models come from"
    for name in BEST_IN_TOP_10:
        assert names_model(proposal.evidence, name), name
    for name in ("log_ols", "knn"):
        assert not names_model(proposal.evidence, name), (
            f"{name}: a family's second best, or a family's best past the top 10")


def test_a_best_plan_s_search_counts_only_the_models_the_run_fits(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_earlier_explore_run(tmp_path, 1)
    plan = artifacts.artifact_of(best_plan(tmp_path), run_plan.SEARCH_PLAN_ID)
    models = set(plan.data.set_index("stage").at["models", "options"].split(", "))
    assert models == set(BEST_IN_TOP_10)
    assert "knn_predictors" not in set(plan.data["stage"]), "knn isn't fitted"


def test_the_plan_a_run_makes_counts_the_models_suite_only_and_suite_add_name(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    content = explore_run_file(targets=BEST_TARGETS, grouping=[], periods=[],
                               clean_datasets=[CLEAN])
    content["suite"].update(only=["ols"], add=["knn"])
    reads = workflows.EXPLORE.steps[0].reads
    given = StepInputs(columns={}, run_file=workflows.run_file_sections(reads, content),
                       earlier={}, study_folder=tmp_path)
    plan = artifacts.artifact_of(run_plan.run_plan_result(given, "explore"),
                                 run_plan.SEARCH_PLAN_ID)
    options = plan.data.set_index("stage")["options"]
    assert set(options["models"].split(", ")) == {"ols", "knn"}
    assert "knn_predictors" in options.index
    assert "the stages make fewer fits" in plan.caption, "where two lists come out the same"
    assert "counts a pinned model as searched" in plan.caption, "the run gives it no pin"


def test_a_best_plan_reads_the_top_slots_the_earlier_run_s_leaderboard_names(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_earlier_explore_run(tmp_path, 1, leaderboard=5)
    evidence = best_plan(tmp_path).proposals[0].evidence
    for name in BEST_IN_TOP_5:
        assert names_model(evidence, name), name
    for name in ("shallow_tree", "quantile_median"):
        assert not names_model(evidence, name), f"{name}: past that run's top 5"


def test_a_best_plan_reads_the_latest_finished_run_of_explore(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_earlier_explore_run(tmp_path, 1)
    # The latest finished run ranked only a linear model and the baseline; a later run hasn't
    # finished.
    latest = plant_earlier_explore_run(tmp_path, 2, board=[EARLIER_BOARD[2],
                                                           EARLIER_BOARD[-1]])
    unfinished = plant_earlier_explore_run(tmp_path, 3, finished=False)
    evidence = best_plan(tmp_path).proposals[0].evidence
    assert latest in evidence
    assert unfinished not in evidence
    assert names_model(evidence, "ols")
    assert not names_model(evidence, "gradient_boosting"), "the earlier run's, not the latest's"


def test_a_best_run_against_an_earlier_run_of_other_targets_is_refused_naming_them(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    earlier = plant_earlier_explore_run(tmp_path, 1, targets={"revenue": ["staff", "site"],
                                                              "late": ["site"]})
    refusal = best_refusal(tmp_path)
    assert re.search(r"\blate\b", refusal), refusal
    assert earlier in refusal


def test_a_best_run_against_an_earlier_run_of_other_predictors_is_refused_naming_them(
        tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_earlier_explore_run(tmp_path, 1, targets={"revenue": ["staff"]})
    refusal = best_refusal(tmp_path)
    assert re.search(r"\bsite\b", refusal), refusal
    assert re.search(r"\brevenue\b", refusal), "the Target whose Predictors differ"


def test_a_best_plan_s_sentences_pass_the_banned_wording_check(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_earlier_explore_run(tmp_path, 1)
    evidence = best_plan(tmp_path).proposals[0].evidence
    plant_earlier_explore_run(tmp_path, 2, targets={"revenue": ["staff"], "late": ["site"]})
    for sentence in (evidence, best_refusal(tmp_path)):
        assert sentence
        assert wording.banned_phrases_in(sentence, is_effects=False,
                                         inside_conditional=False) == []


# --- Each fit's memory, with the Run file's settings filled in --------------------------------
# The plan works out each fit's stated memory at the run's sizes with suite.settings filled in
# (`costs.model_cost_of`), and warns over 600 MB and over 1 GB, naming the setting to lower.
# Never a refusal, and the run never lowers a setting itself. `memory_warnings_of(run_file,
# sizes)` gives those warnings from the Run file and the sizes, by their names in the stated
# costs; the plan's Proposal carries them.

# A run 1,000,000 rows by 40 columns: one number Target, 39 Predictors, 40 design terms.
AT_A_MILLION_ROWS = {"n": 1_000_000, "n_tv": 800_000, "n_tr": 600_000, "n_v": 200_000,
                     "n_c": 200_000, "p": 39, "q": 40, "K": 1, "targets": 1}


def suite_run_file(add: list[str], settings: dict[str, object]) -> dict[str, object]:
    """An explore Run file of one number Target over the Clean dataset, its suite adding
    `add` with `settings`."""
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=[],
                               periods=[], clean_datasets=[CLEAN])
    explore["suite"]["add"] = add
    explore["suite"]["settings"] = settings
    return explore


def warnings_about(warnings: list[str], *words: str) -> list[str]:
    """The warnings that hold every one of `words`, read without case."""
    return [warning for warning in warnings
            if all(word.lower() in warning.lower() for word in words)]


def test_every_fit_at_its_defaults_on_a_million_rows_gives_no_memory_warning() -> None:
    explore = suite_run_file(["knn", "random_forest", "elastic_net", "approximate_kernel_svm"],
                             {})
    assert run_plan.memory_warnings_of(explore, AT_A_MILLION_ROWS) == []


def test_sample_rows_past_600_mb_warns_naming_sample_rows() -> None:
    explore = suite_run_file([], {"sample_rows": 500_000})
    warnings = run_plan.memory_warnings_of(explore, {**AT_A_MILLION_ROWS, "p": 150,
                                                     "q": 151})
    assert warnings_about(warnings, "sample_rows", "600 MB"), warnings


def test_sample_rows_past_1_gb_warns_naming_sample_rows() -> None:
    explore = suite_run_file([], {"sample_rows": 500_000})
    warnings = run_plan.memory_warnings_of(explore, {**AT_A_MILLION_ROWS, "p": 300,
                                                     "q": 301})
    assert warnings_about(warnings, "sample_rows", "1 GB"), warnings


def test_knn_s_rows_past_600_mb_warn_naming_knn_s_rows() -> None:
    explore = suite_run_file(["knn"], {"knn": {"rows": 100_000}})
    warnings = run_plan.memory_warnings_of(explore, {**AT_A_MILLION_ROWS, "q": 800})
    assert warnings_about(warnings, "knn", "rows", "600 MB"), warnings


def test_the_forest_past_1_gb_warns_naming_its_trees() -> None:
    explore = suite_run_file(["random_forest"], {"random_forest": {"trees": 20_000,
                                                                   "leaves": 5000}})
    warnings = run_plan.memory_warnings_of(explore, AT_A_MILLION_ROWS)
    assert warnings_about(warnings, "trees", "1 GB"), warnings


def test_a_model_the_run_doesn_t_fit_gives_no_memory_warning() -> None:
    explore = suite_run_file([], {"knn": {"rows": 100_000}})
    warnings = run_plan.memory_warnings_of(explore, {**AT_A_MILLION_ROWS, "q": 800})
    assert warnings_about(warnings, "knn") == [], warnings


@pytest.mark.parametrize(("trees", "limit"), [(10_000, "600 MB"), (20_000, "1 GB")])
def test_a_planted_run_file_s_memory_warning_shows_in_the_plan_never_as_a_refusal(
        tmp_path: Path, trees: int, limit: str) -> None:
    write_clean_dataset(tmp_path, orders_table({"north": 600, "south": 400}), TYPES)
    explore = suite_run_file(["random_forest"], {"random_forest": {"trees": trees,
                                                                   "leaves": 5000}})
    proposal = plan_of(tmp_path, explore).proposals[0]
    assert proposal.refuse == []
    assert warnings_about(proposal.warn, "trees", limit), proposal.warn
    assert explore["suite"]["settings"] == {"random_forest": {"trees": trees, "leaves": 5000}}


def test_a_planted_run_file_at_its_defaults_shows_no_memory_warning(tmp_path: Path) -> None:
    write_clean_dataset(tmp_path, orders_table({"north": 600, "south": 400}), TYPES)
    proposal = plan_of(tmp_path, suite_run_file(["random_forest"], {})).proposals[0]
    assert proposal.refuse == [] and proposal.warn == []


# --- A time-to-event Target (0.4's gap G3) ----------------------------------------------------

@pytest.mark.parametrize(("target", "columns"), [
    ({"start": "signup_date", "end": "churn_date"}, ("signup_date", "churn_date")),
    ({"start": "signup_date", "end": "churn_date", "censor_date": "2026-06-30"},
     ("signup_date", "churn_date")),
    ({"duration": "days_open", "event": "churned"}, ("days_open", "churned")),
])
@pytest.mark.parametrize("workflow", ["explore", "effects"])
def test_the_plan_reads_a_time_to_event_target_by_its_columns(
        target: dict[str, str], columns: tuple[str, str], workflow: str) -> None:
    explore = explore_run_file(targets={"revenue": ["staff"]}, grouping=["site"], periods=[],
                               clean_datasets=[])
    explore["objective"]["targets"].append({"target": target, "predictors": ["staff"],
                                            "notes": ""})
    assert run_file.problems_in_run_file(explore) == []
    result = plan_of(None, explore, workflow)
    [proposal] = result.proposals
    assert proposal.refuse == []
    sections = list(section_table(result).index)
    assert sections[:2] == ["revenue", "revenue by site"]
    added = sections[2:]
    assert len(added) == 2
    assert all(column in added[0] and column in added[1] for column in columns), added
    assert added[1].startswith(added[0]) and added[1].endswith(" by site")


# --- The detectable difference before anything runs -------------------------------------------

# Three sites, each meeting the floors, the smallest with a sixth of the rows.
DETECTABLE_SITE_ROWS = {"north": 1200, "south": 800, "small": 400}


def detectable_of(study: Path, table: pd.DataFrame, *, left_out: np.ndarray | None = None
                  ) -> tuple[float, float, str]:
    """The Run plan's detectable difference for revenue over every row and for its smallest
    Segment, read from its own section's row, and the Proposal's evidence. The Split left out
    the rows `left_out` marks."""
    study.mkdir(parents=True, exist_ok=True)
    write_clean_dataset(study, table, TYPES, left_out=left_out)
    explore = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    result = plan_of(study, explore)
    row = section_table(result).loc["revenue"]
    return (float(row["detectable_difference"]),
            float(row["smallest_segment_detectable_difference"]),
            result.proposals[0].evidence)


def _revenue_scaled(table: pd.DataFrame, rows: np.ndarray, times: float) -> pd.DataFrame:
    """`table` with revenue on `rows` times `times`, as Raw data strings."""
    scaled = table.copy()
    revenue = scaled["revenue"].astype(float).to_numpy(copy=True)
    revenue[rows] *= times
    scaled["revenue"] = [f"{value:.2f}" for value in revenue]
    return scaled


def test_the_run_plan_shows_each_target_s_detectable_difference_and_its_smallest_segment_s(
        tmp_path: Path) -> None:
    every_row, smallest, evidence = detectable_of(tmp_path, orders_table(DETECTABLE_SITE_ROWS))
    assert math.isfinite(every_row) and every_row > 0
    # The smallest site holds a sixth of the rows: its detectable difference is about the
    # square root of 6 times the one over every row.
    assert 2.2 < smallest / every_row < 2.8
    assert "detectable difference" in evidence


def test_the_run_plan_s_detectable_difference_reads_training_s_spread(tmp_path: Path) -> None:
    table = orders_table(DETECTABLE_SITE_ROWS)
    # write_clean_dataset puts every even row in Training and every odd row in Validation.
    training = np.arange(len(table)) % 2 == 0
    first = detectable_of(tmp_path / "first", table)[:2]
    wider_elsewhere = detectable_of(tmp_path / "elsewhere",
                                    _revenue_scaled(table, ~training, 5.0))[:2]
    wider_training = detectable_of(tmp_path / "training",
                                   _revenue_scaled(table, training, 3.0))[:2]
    assert wider_elsewhere == pytest.approx(first, rel=1e-9)
    assert wider_training == pytest.approx([3.0 * value for value in first], rel=1e-3)


def test_the_run_plan_s_detectable_difference_reads_no_row_the_split_left_out(
        tmp_path: Path) -> None:
    table = orders_table(DETECTABLE_SITE_ROWS)
    left_out = np.arange(len(table)) % 4 < 2
    every_row = detectable_of(tmp_path / "every", table)[0]
    kept = detectable_of(tmp_path / "kept", table, left_out=left_out)[:2]
    changed = detectable_of(tmp_path / "changed", _revenue_scaled(table, left_out, 5.0),
                            left_out=left_out)[:2]
    assert changed == pytest.approx(kept, rel=1e-9)
    # Half the Validation rows are left, so only a wider difference can be found.
    assert kept[0] > 1.2 * every_row


@pytest.mark.parametrize("name", ["FLOOR_ROWS", "FLOOR_UNITS"])
def test_the_segment_floors_are_one_constant_each(name: str) -> None:
    folder = Path(run_plan.__file__).parent
    written = [path.name for path in sorted(folder.rglob("*.py"))
               if re.search(rf"^{name}\s*=", path.read_text(encoding="utf-8"), re.MULTILINE)]
    assert len(written) == 1, written


def detectable_job(rows: int, groupings: int) -> Callable[[], None]:
    """Read a Target's detectable differences on `rows` rows with `groupings` Grouping
    columns of 50 groups each, the columns already loaded."""
    rng = np.random.default_rng(13)
    columns = {"target": pd.Series(rng.normal(10, 2, rows))}
    grouping = [f"group_{index}" for index in range(groupings)]
    for name in grouping:
        columns[name] = pd.Series(rng.integers(0, 50, rows).astype(str))
    dataset = SimpleNamespace(columns=columns, types={"target": "numeric"},
                              in_training=np.arange(rows) % 2 == 0,
                              in_validation=np.arange(rows) % 2 == 1)
    roles = SimpleNamespace(grouping_columns=grouping)

    def read() -> None:
        every_row, smallest = run_plan._detectable_of(run_plan._Section(target="target"),
                                                      dataset, roles, 0.95).values()
        assert smallest > every_row

    return read


@pytest.mark.slow
@pytest.mark.scaling
def test_the_detectable_difference_s_runtime_tracks_rows_and_its_peak_the_groupings() -> None:
    scaling.check_time_scales(lambda rows: detectable_job(rows, 4), scaling.ROWS)
    scaling.check_peak_flat(lambda groupings: detectable_job(250_000, groupings), (4, 8))


# --- The beginner readers' stops (0.5 build ticket 66) ---------------------------------------


def test_a_first_explore_estimate_says_how_many_steps_it_counts_and_that_the_models_wait(
        tmp_path: Path) -> None:
    # 08's reader, stop 1, as the user decided (D30): "this counts 3 of 9 steps; the model
    # steps aren't estimated yet".
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    result = estimate_plan(tmp_path)
    table = estimate_table(result)
    counted = int(np.isfinite(table["operations"]).sum())
    assert not math.isfinite(table.loc["models", "operations"])
    said = " ".join(result.proposals[0].evidence.split())
    assert f"this counts {counted} of {len(table)} steps" in said.replace("This", "this")
    # 0.6's beginner reader, stop 4: "under a minute" came sentences before what it leaves out.
    models_wait = "the model steps aren't estimated yet, and they take most of the time."
    assert models_wait in said
    assert said.index(models_wait) < said.index("the Run plan estimates")
    assert "the work counted in the Run plan" not in said


@pytest.mark.parametrize(("charges", "free"), [((1.0, 0.0, 0.0), "rounds 2 and 3"),
                                               ((1.0, 0.0, 1.0), "round 2")])
def test_the_search_plan_names_the_rounds_it_counts_no_fit_for(
        charges: tuple[float, ...], free: str) -> None:
    # 64's reader, stop 4.
    said = run_plan._rounds_text(charges)
    assert free in said, said
    assert "same rows" in said


def test_the_search_plan_says_shrink_removes_what_no_kept_model_was_shown_to_need() -> None:
    # 53's reader: "needs" claims more than an interval not above 0.
    said = run_plan._search_rounds_note({"rounds": "shrink"})
    assert "no surviving model needs" not in said
    assert re.search(r"no kept model was shown to need", said), said
