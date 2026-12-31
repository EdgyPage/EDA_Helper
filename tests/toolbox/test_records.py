"""The shared records, `eda_helper/records.py`: the shapes every step and writer shares.

Twenty-one build tickets code against these shapes at once, so each record's fields are held
here, by name and in order: changing one is a change to every ticket's contract. Each record is
a plain dataclass, built by keyword, with nothing in its class body but its fields. 0.2's
build ticket 03 added the three records 0.2's tickets share (a Run summary row, a Graph
request, a Source line) and the one function that writes a Source line as text.
"""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import records

ROOT = Path(__file__).resolve().parents[2]

# Each record's fields, in order, from v1-13 Q49, v1-14 Q96 and Q98, v1-16 Q102 to Q105, v1-31
# Q129 and gap G2, as build ticket 01 lists them.
FIELDS = {
    "Exposure": ["run", "dataset", "target", "status", "is_own"],
    "ExposureScope": ["dataset", "target", "row_ids", "columns", "lineage"],
    "Proposal": ["id", "step", "columns", "change", "evidence", "artifact_ids", "refuse",
                 "warn", "no_longer_made"],
    "Decision": ["proposal_id", "answer", "reason", "date", "new_value", "made_in_bulk",
                 "stale"],
    "ChangeRecord": ["column", "raw_columns", "reason", "artifact_id", "proposal_id", "kind",
                     "settings"],
    "LineageEntry": ["column", "step", "reason", "raw_columns", "artifact_id", "decision_id",
                     "left_as_it_was", "accepted_in_bulk"],
    "LogRow": ["number", "action", "by", "reason", "parameters", "step", "target", "model",
               "column", "dataset", "answer", "evidence", "replaces"],
    "RawFileRecord": ["source", "name", "bytes", "sha256"],
    "CleaningScriptRecord": ["file_name", "script_hash", "raw_source", "rows_in", "rows_out",
                             "columns_added", "columns_removed", "columns_changed", "text"],
    "ArtifactData": ["id", "kind", "title", "caption", "n", "data", "svg"],
    "Sample": ["rows", "population", "size", "method", "seed"],
    "LedgerEntry": ["method", "family", "shown", "target", "columns", "n", "estimate",
                    "interval", "p_value", "adjusted_p_value", "artifact_id", "note"],
    "Claim": ["text", "n", "primary", "citations", "target", "estimate", "interval",
              "effect_in_units", "units", "effect_standardized", "standardized_measure",
              "guide_entries", "assumptions", "greyed_reason", "checked_on_confirmation",
              "ledger_id"],
    "ColumnCacheToWrite": ["name", "chunks", "column_types", "sources", "raw_files"],
    "CleanDatasetToWrite": ["name", "cache_name", "cached_columns", "new_columns", "part",
                            "profile", "split_units"],
    "DerivedSetToWrite": ["name", "clean_dataset", "columns", "linked_columns"],
    "ModelToWrite": ["target", "fit", "rows", "branch"],
    "StepInputs": ["columns", "run_file", "earlier", "study_folder"],
    "StepResult": ["proposals", "artifacts", "change_records", "lineage_entries",
                   "ledger_entries", "claims", "cleaning_scripts", "samples", "log_rows",
                   "study_items", "sizes"],
    # 0.2's shared records: D05 Q11, D15 Q12 with D16's Comments, D14 and D01 Q15.
    "RunSummaryRow": ["step", "piece", "sitting", "start", "end", "seconds", "memory_peak_mib",
                      "rows", "columns", "big_o", "operations"],
    "GraphRequest": ["kind", "y", "x", "group", "parts", "table", "artifact_id", "model"],
    "SourceLine": ["run", "datasets", "columns", "rows_drawn", "rows_noun", "rows_left_out",
                   "left_out_because", "made_by", "artifact_id", "test", "ledger_id"],
    "SearchCandidate": ["model", "family", "stage_choices", "settings", "rung",
                        "validation_score", "validation_interval", "number"],
    "StageTrial": ["option", "stand_in", "validation_score", "validation_interval", "number"],
    "SearchStageResult": ["stage", "options", "trials", "choices", "comparisons",
                          "unscored"],
    "UnscoredTrial": ["option", "stand_in", "number", "refusal"],
    "StageComparison": ["stand_in", "current", "alternative", "gain", "interval", "reason"],
    "ModelCurve": ["model", "predictor", "values", "average_predictions",
                   "individual_predictions"],
    "LearningCurve": ["model", "training_rows", "validation_scores", "validation_intervals"],
    "CostCurve": ["thresholds", "expected_costs", "intervals", "chosen_threshold", "units"],
    "SearchPath": ["fits_spent", "best_validation_scores"],
    "UndirectedEdge": ["first", "second", "partial_correlation"],
}


def test_records_holds_exactly_these_records_with_these_fields_in_order() -> None:
    found = {name: [field.name for field in dataclasses.fields(value)]
             for name, value in vars(records).items()
             if isinstance(value, type) and dataclasses.is_dataclass(value)}
    assert found == FIELDS


def test_a_record_s_class_body_holds_only_its_docstring_and_its_fields() -> None:
    # No methods, properties or class variables beyond what a dataclass gives.
    tree = ast.parse((ROOT / "eda_helper" / "records.py").read_text(encoding="utf-8"))
    for record in [node for node in tree.body if isinstance(node, ast.ClassDef)]:
        docstring, *fields = record.body
        assert isinstance(docstring, ast.Expr), record.name
        assert isinstance(docstring.value, ast.Constant), record.name
        assert all(isinstance(field, ast.AnnAssign) for field in fields), record.name


def test_a_record_lists_the_fields_it_needs_before_those_with_a_default() -> None:
    # So a reader sees at a glance what building one takes.
    for name in FIELDS.keys() & vars(records).keys():
        has_default = [field.default is not dataclasses.MISSING
                       or field.default_factory is not dataclasses.MISSING
                       for field in dataclasses.fields(getattr(records, name))]
        assert has_default == sorted(has_default), name


def test_a_record_is_built_by_keyword_only() -> None:
    # A record of eight fields built by position is a record whose fields a reader can't see.
    for name in FIELDS.keys() & vars(records).keys():
        assert all(field.kw_only for field in dataclasses.fields(getattr(records, name))), name


def test_a_record_is_frozen_so_nothing_changes_it_once_it_is_made() -> None:
    for name in FIELDS.keys() & vars(records).keys():
        frozen = getattr(records, name).__dataclass_params__.frozen
        assert frozen, name


def test_a_run_summary_row_holds_one_piece_s_times_memory_size_and_work() -> None:
    row = records.RunSummaryRow(
        step="models", piece="late", sitting=2, start="2026-12-05T14:03:22Z",
        end="2026-12-05T14:05:01Z", seconds=99.2, memory_peak_mib=412.5, rows=196_400,
        columns=38, big_o="O(n·p²), n = 196,400, p = 38", operations=2.4e9)
    with pytest.raises(dataclasses.FrozenInstanceError):
        row.sitting = 1


def test_a_graph_request_holds_what_it_asks_for_and_its_artifact_id() -> None:
    from_columns = records.GraphRequest(
        kind="box", y="delivery_days", x="site", group=None, parts=["training", "validation"],
        table=None, artifact_id="graph:box-delivery_days-by-site")
    from_a_table = records.GraphRequest(
        kind="error_bars", y="mae", x="model", group=None, parts=["validation"],
        table="table:model-scores", artifact_id="graph:error_bars-model-scores-mae-by-model")
    assert from_columns.table is None
    assert from_columns.model is None
    assert from_a_table.table == "table:model-scores"


def test_a_model_curve_request_can_name_the_model() -> None:
    request = records.GraphRequest(
        kind="model_curve", y="delivery_days", x="order_weight", group=None,
        parts=["validation"], table=None, artifact_id="graph:model_curve-order_weight-ols",
        model="ols")
    assert request.model == "ols"


def source_line(**changes: object) -> records.SourceLine:
    """A box plot's Source line, from an explore run, with `changes` made to it."""
    line = records.SourceLine(
        run="run-explore-orders-2", datasets=["clean-orders-3", "periods-weekly-2"],
        columns=["delivery_days", "site"], rows_drawn=196_400, rows_noun="rows",
        rows_left_out=1_200, left_out_because="missing delivery_days or site",
        made_by="distributions", artifact_id="graph:box-delivery_days-by-site")
    return dataclasses.replace(line, **changes)


def test_a_source_line_says_where_its_graph_came_from_in_one_line() -> None:
    assert records.source_line_text(source_line()) == (
        "Source: run-explore-orders-2; data: clean-orders-3, periods-weekly-2; columns: "
        "delivery_days, site; drawn from 196,400 rows; 1,200 left out (missing delivery_days "
        "or site); drawn by the distributions step; Artifact graph:box-delivery_days-by-site.")


def test_a_source_line_names_a_graph_request() -> None:
    text = records.source_line_text(source_line(
        datasets=["clean-orders-3"], columns=["delivery_days"], rows_drawn=1, rows_left_out=0,
        made_by=records.GRAPH_REQUEST, artifact_id="graph:histogram-delivery_days"))
    assert text == ("Source: run-explore-orders-2; data: clean-orders-3; columns: "
                    "delivery_days; drawn from 1 row; none left out; drawn for your Graph "
                    "request; Artifact graph:histogram-delivery_days.")


def test_a_source_line_names_the_claim_s_test_and_ledger_row() -> None:
    text = records.source_line_text(source_line(
        test="Welch's t-test", ledger_id="test:delivery-days-by-site"))
    assert "Welch's t-test" in text
    assert "Test ledger" in text
    assert "test:delivery-days-by-site" in text
    assert "p-value" not in text and "p =" not in text
    assert "\n" not in text


def test_a_source_line_without_a_test_omits_the_ledger_row() -> None:
    text = records.source_line_text(source_line(ledger_id="test:delivery-days-by-site"))
    assert text == records.source_line_text(source_line())


def test_a_step_that_finds_nothing_returns_an_empty_result_whose_lists_are_its_own() -> None:
    first = records.StepResult()
    second = records.StepResult()
    assert first == second
    found = dataclasses.asdict(first)
    assert found.pop("sizes") == {}
    assert all(value == [] for value in found.values())
    first.proposals.append(records.Proposal(
        id="type:order_date", step="type_proposals", columns=["order_date"],
        change={"type": "date", "format": "%Y-%m-%d"},
        evidence="99.8% of 7,300 values parse as dates written year-month-day."))
    assert second.proposals == []


def test_a_step_s_sizes_are_its_own_counts_by_the_stated_costs_names() -> None:
    # What the step met, such as its design's terms and each model's fits, for the Run
    # summary to count its stated work with; each result holds its own.
    met = records.StepResult(sizes={"q": 40, "lda_fits": 3})
    assert met.sizes == {"q": 40, "lda_fits": 3}
    first = records.StepResult()
    first.sizes["q"] = 12
    assert records.StepResult().sizes == {}


def test_a_proposal_carries_no_checks_unless_it_is_a_run_plan_with_some() -> None:
    proposal = records.Proposal(id="drop:notes", step="column_proposals", columns=["notes"],
                                change={"drop": True}, evidence="Every value is empty.")
    assert (proposal.artifact_ids, proposal.refuse, proposal.warn) == ([], [], [])
    run_plan = records.Proposal(
        id="run-plan", step="run_plan", columns=["site", "order_id"], change={},
        evidence="The Report's contents by Target and Grouping column.",
        refuse=["order_id is an identifier, so it can't be a Grouping column."],
        warn=["site has 64 levels: the top 49 and 'Other' are offered."])
    assert len(run_plan.refuse) == 1 and len(run_plan.warn) == 1


def test_a_decision_is_neither_bulk_nor_stale_unless_marked() -> None:
    decision = records.Decision(proposal_id="type:order_date", answer="accept",
                                reason="Dates are written year-month-day.", date="2026-12-03")
    assert decision.new_value is None
    assert not decision.made_in_bulk
    assert not decision.stale


def test_step_inputs_carry_columns_run_file_sections_and_earlier_results() -> None:
    earlier = records.StepResult()
    inputs = records.StepInputs(
        columns={"revenue": pd.Series(np.array([12.5, 80.0, 3.25]), name="revenue")},
        run_file={"objective": {"question": "What relates to revenue?"}},
        earlier={"raw_data_profile": earlier})
    assert inputs.study_folder is None
    assert inputs.earlier["raw_data_profile"] is earlier
    assert inputs.columns["revenue"].tolist() == [12.5, 80.0, 3.25]


def test_an_artifact_holds_a_table_or_a_test_result_and_a_graph_also_its_svg() -> None:
    table = records.ArtifactData(id="table:revenue-quantiles", kind="table",
                                 title="Quantiles of revenue", caption="n = 3", n=3,
                                 data=pd.DataFrame({"quantile": [0.5], "revenue": [12.5]}))
    test_result = records.ArtifactData(id="test:revenue-by-site", kind="test result",
                                       title="Welch's ANOVA", caption="n = 3", n=3,
                                       data={"statistic": 4.2, "p_value": 0.03})
    assert table.svg is None and test_result.svg is None


def test_a_claim_and_a_ledger_entry_keep_what_the_report_must_show() -> None:
    claim = records.Claim(
        text="Revenue at site B is higher than at site A.", target="revenue", n=1200,
        estimate=18.0, interval=(9.5, 26.5), effect_in_units=18.0, units="dollars",
        effect_standardized=0.31, standardized_measure="Hedges' g", primary=False,
        citations=["test:revenue-by-site"], guide_entries=["guide-welch-t"],
        assumptions={"variances equal (Levene)": False})
    assert claim.greyed_reason is None
    assert claim.ledger_id is None
    entry = records.LedgerEntry(method="welch_t", target="revenue", columns=["site"], n=1200,
                                estimate=18.0, interval=(9.5, 26.5), p_value=0.004,
                                adjusted_p_value=0.02, family="exploratory", shown=True,
                                artifact_id="test:revenue-by-site")
    assert entry.note == ""


def test_a_tested_claim_can_point_to_its_ledger_entry() -> None:
    claim = records.Claim(
        text="Typical delivery time was two days longer at site B.", n=200, primary=False,
        citations=[], ledger_id="test:delivery-days-by-site")
    assert claim.ledger_id == "test:delivery-days-by-site"


def test_a_search_stage_records_each_stand_in_s_score_and_its_own_choice() -> None:
    trials = [
        records.StageTrial(option="full", stand_in="ols", validation_score=2.2,
                           validation_interval=(2.0, 2.4)),
        records.StageTrial(option="pruned", stand_in="ols", validation_score=2.5,
                           validation_interval=(2.3, 2.7)),
        records.StageTrial(option="full", stand_in="gradient_boosting", validation_score=2.4,
                           validation_interval=(2.2, 2.6)),
        records.StageTrial(option="pruned", stand_in="gradient_boosting", validation_score=2.1,
                           validation_interval=(1.9, 2.3)),
    ]
    stage = records.SearchStageResult(
        stage="predictors", options=["full", "pruned"], trials=trials,
        choices={"ols": "full", "gradient_boosting": "pruned"})
    assert {trial.stand_in: (trial.validation_score, trial.validation_interval)
            for trial in stage.trials if stage.choices[trial.stand_in] == trial.option} == {
                "ols": (2.2, (2.0, 2.4)), "gradient_boosting": (2.1, (1.9, 2.3)),
            }


def test_a_search_candidate_records_its_validation_score_and_fit_choices() -> None:
    candidate = records.SearchCandidate(
        model="gradient_boosting", family="boosted trees",
        stage_choices={"predictors": "pruned"}, settings={"max_iter": 100}, rung=3,
        validation_score=2.1,
        validation_interval=(1.9, 2.3))
    assert candidate.stage_choices == {"predictors": "pruned"}
    assert candidate.settings == {"max_iter": 100}
    assert candidate.rung == 3
    assert (candidate.validation_score, candidate.validation_interval) == (2.1, (1.9, 2.3))
