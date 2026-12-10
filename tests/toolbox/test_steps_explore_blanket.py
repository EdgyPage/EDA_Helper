"""explore's Markov blankets found from the Split, on a Study planted with a child of a Target
(`planted_blanket`, `explore_walks.planted_blanket_run`) and on small runs of their own.
"""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import report_checks

from eda_helper import (clean_dataset, report)
from eda_helper import steps_explore_dataset
from eda_helper.clean_dataset import open_clean_dataset, write_derived_set
from eda_helper.paths import SPLIT_UNITS_FILE
from eda_helper.records import (
    LineageEntry,
    StepInputs,
)
from eda_helper.run import Run

from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           planted_blanket_run, printed_by, read_content)


# --- Markov blankets found from the Split ----------------------------------------------------


@pytest.fixture(scope="module")
def planted_blanket(tmp_path_factory: pytest.TempPathFactory) -> Run:
    run = planted_blanket_run(tmp_path_factory.mktemp("blanket") / "study")

    def keep_columns(run: Run) -> None:
        content = read_content(run._folder)
        for proposal in content["proposals"]:
            if proposal["warn"] and proposal["id"] not in content["decisions"]:
                run.decide(proposal["id"], "reject", reason="Checked the recording time.")

    with fewer_resamples():
        go_to_the_end(run, keep_columns)
    return run


def test_explore_warns_and_offers_to_leave_out_a_found_child_without_refusing(
        planted_blanket: Run) -> None:
    content = read_content(planted_blanket._folder)
    offered = [proposal for proposal in content["proposals"]
               if proposal["change"] == {"target": "delay", "leave_out": "refund"}]
    assert len(offered) == 1, "Explore should flag the collider and offer to leave it out."
    (proposal,) = offered
    assert proposal["warn"]
    assert not proposal["refuse"]
    evidence = " ".join([proposal["evidence"], *proposal["warn"]]).lower()
    assert "refund" in evidence and "delay" in evidence
    assert "child" in evidence and "possible" in evidence
    assert (planted_blanket._folder / "report.html").exists()


def _blanket_table_in(text: str, target: str) -> report_checks.Element:
    anchor = report.target_anchor_of(target)
    section = re.search(rf'<section id="{re.escape(anchor)}">(.*?)</section>', text, re.DOTALL)
    assert section is not None
    root = report_checks.tree_of(section.group(1))
    words = report_checks.text_of(root).lower()
    assert "markov blanket" in words, target
    assert "validation" in words
    tables = [item for item in report_checks.elements_of(root) if item.tag == "table"]
    (table,) = [item for item in tables if any(
        header.tag == "th" and "strength" in report_checks.text_of(header).lower()
        for header in report_checks.elements_of(item))]
    return table


def _blanket_cells_of(table: report_checks.Element) -> dict[str, list[str]]:
    """Read the rendered values by the column name at the start of each member row."""
    cells = {}
    for row in report_checks.elements_of(table):
        if row.tag == "tr":
            values = [report_checks.text_of(item).strip()
                      for item in report_checks.elements_of(row) if item.tag == "td"]
            if values:
                cells[values[0]] = values[1:]
    return cells


def test_explore_shows_each_targets_training_blanket_measured_on_validation(
        planted_blanket: Run) -> None:
    text = (planted_blanket._folder / "report.html").read_text(encoding="utf-8")
    delay = _blanket_table_in(text, "delay")
    duration = _blanket_table_in(text, "duration")
    delay_cells = _blanket_cells_of(delay)
    assert set(delay_cells) == {"staff", "order_size", "refund"}
    assert set(_blanket_cells_of(duration)) == {"traffic"}
    # The other parent's adjusted link is much weaker in the 2,200 Validation rows
    # than in either other part. The additional Validation-only link stays out.
    values = " ".join(delay_cells["order_size"])
    strength, low, high = map(float, re.findall(r"0\.\d+", values)[:3])
    assert 0 <= low < strength < high < 0.30
    assert "2,200" in values or "2200" in values


def test_explore_graphs_a_planted_numeric_relationship_once_for_shared_targets(
        planted_blanket: Run) -> None:
    text = (planted_blanket._folder / "report.html").read_text(encoding="utf-8")
    marks = report_checks.elements_of(report_checks.tree_of(text))
    graphs = [mark for mark in marks
              if mark.tag == "svg" and "undirected-graph" in mark.classes()]
    assert len(graphs) == 1, "The two Targets share one Gaussian graphical model."
    edges = [report_checks.text_of(mark) for mark in report_checks.elements_of(graphs[0])
             if "edge" in mark.classes()]
    assert any("duration" in edge and "traffic" in edge for edge in edges)
    text = report_checks.text_of(graphs[0])
    assert "site" not in text
    assert "unit_id" not in text


def test_explore_fits_the_shared_number_graph_once_and_reuses_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run = planted_blanket_run(tmp_path / "study")
    fits = []
    fit = steps_explore_dataset.gaussian_graphical_model_of

    def counted(columns: dict[str, np.ndarray], **options: object) -> object:
        fits.append(list(columns))
        return fit(columns, **options)

    monkeypatch.setattr(steps_explore_dataset, "gaussian_graphical_model_of", counted)
    printed_by(run.go)
    printed_by(run.accept_all)
    printed_by(lambda: run.decide("leave_out:delay:refund", "accept",
                                 reason="Refund is recorded after delay."))
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
        printed_by(run.go)
    assert fits == [["delay", "staff", "order_size", "validation_only", "duration", "traffic"]]


def _split_graph_sources(folder: Path) -> tuple[np.ndarray, np.ndarray]:
    """A dataset for the blanket and a second source chosen after leaving out refund."""
    original = open_clean_dataset(folder / "clean-orders-1")
    parts = original[clean_dataset.PART_COLUMN]
    marked = pd.Series(False, index=parts.index)
    marked.iloc[[0, 1, 4000, 4001]] = True
    units = np.arange(len(parts)) // 4
    full = [name for name in original if name != clean_dataset.PART_COLUMN]
    for dataset, names in [
        ("clean-orders-2", full),
        ("clean-review-1", ["delay", "staff", "order_size", "site", "unit_id"]),
    ]:
        clean_dataset.write_clean_dataset(
            folder / dataset, cache_folder=folder / "cache-orders", cached_columns=names,
            new_columns={clean_dataset.LEFT_OUT_COLUMN: marked}, part=parts,
            lineage={"entries": [], "cleaning_scripts": []}, profile={},
            run_file=folder / "prepare.json", split_units=units)
    validation_only = original["validation_only"].copy()
    validation_only.iloc[2:42] = np.nan
    entry = LineageEntry(column="validation_only", step="features",
                         reason="Copied the column and removed values from 40 rows",
                         raw_columns=["validation_only"])
    write_derived_set(folder / "features-review-1", folder / "clean-review-1",
                      {"validation_only": validation_only},
                      {"entries": [dataclasses.asdict(entry)], "cleaning_scripts": []})
    return np.flatnonzero((parts == "training").to_numpy() & ~marked.to_numpy()), units


def test_explore_keeps_blanket_evidence_after_a_decision_moves_the_target(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "study"
    run = planted_blanket_run(folder)
    expected_rows, expected_units = _split_graph_sources(folder)

    def new_sources(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = ["clean-review-1", "clean-orders-2"]
        content["inputs"]["derived_sets"] = ["features-review-1"]

    edit_run_file(run._folder, new_sources)
    fits = []
    fit = steps_explore_dataset.gaussian_graphical_model_of

    def counted(columns: dict[str, np.ndarray], *, training: np.ndarray,
                unit_codes: np.ndarray, seed: int) -> object:
        np.testing.assert_array_equal(training, expected_rows)
        np.testing.assert_array_equal(unit_codes, expected_units)
        fits.append(set(columns))
        return fit(columns, training=training, unit_codes=unit_codes, seed=seed)

    monkeypatch.setattr(steps_explore_dataset, "gaussian_graphical_model_of", counted)
    printed_by(run.go)
    proposal_id = "leave_out:delay:refund"
    (proposal,) = [item for item in read_content(run._folder)["proposals"]
                   if item["id"] == proposal_id]
    assert any("Training search in clean-orders-2" in sentence for sentence in proposal["warn"])
    printed_by(run.accept_all)
    printed_by(lambda: run.decide(proposal_id, "accept", reason="Refund follows delay."))
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
        printed_by(run.go)
    assert fits == [
        {"delay", "staff", "order_size", "validation_only"}, {"duration", "traffic"},
    ]
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    words = " ".join(report_checks.text_of(report_checks.tree_of(text)).split())
    assert "Source data for the blanket is clean-orders-2." in words
    assert "validation_only from features-review-1" in words
    assert "The fit considered all 3,998 eligible Training rows." in words
    assert "40 eligible Training rows had a missing" in words
    assert "kept number Predictors across all Targets that use this Clean dataset" in words
    table = _blanket_table_in(text, "delay")
    delay = _blanket_cells_of(table)
    assert "2,198" in delay["refund"] or "2198" in delay["refund"]
    assert "550" in delay["refund"]
    refund = f"#{report.lineage_anchor_of('refund')}"
    assert any(item.attributes.get("href") == refund
               for item in report_checks.elements_of(table))
    source_file = "packet/record/markov-blanket-source-delay.json"
    assert f'href="{source_file}"' in text
    source = json.loads((run._folder / source_file).read_text(encoding="utf-8"))
    assert source["clean_dataset"] == source["column_sources"]["refund"] == "clean-orders-2"
    assert "The blanket read this column from clean-orders-2" in words
    fitted = f"#{report.lineage_anchor_of('validation_only')}"
    assert f'href="{fitted}">validation_only</a> from features-review-1' in text
    assert "The number graph read this column from features-review-1" in words


@pytest.mark.parametrize("damaged_saved_units", [False, True])
def test_the_number_graph_explains_when_legacy_units_cannot_be_recovered(
        tmp_path: Path, damaged_saved_units: bool) -> None:
    folder = tmp_path / "study"
    run = planted_blanket_run(folder)
    clean = folder / "clean-orders-1"
    edit_run_file(clean, lambda content: content["split"].update(unit_key="missing_unit"))
    if damaged_saved_units:
        np.save(clean / SPLIT_UNITS_FILE, np.array([-1]))
    result = steps_explore_dataset.clean_dataset_and_objective(
        StepInputs(run_file=read_content(run._folder), study_folder=folder))
    fit, = [item for item in result.artifacts if item.id.startswith("record:number-graph-")]
    assert fit.data["sample"] is None
    assert fit.data["penalty"] is None
    assert "needs the saved Unit groups" in fit.data["why_not_fitted"]
