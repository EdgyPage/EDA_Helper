"""The runner, `eda_helper/run.py` (build ticket 37): a Run's `apply_edit`, `go`, `decide`
and `accept_all`, and the one runner that writes what each step returns.

Each test makes a Study in `tmp_path` and runs a made-up Workflow of stub steps on it, put in
place of explore's for the test, so no Workflow's real steps run. The stubs make synthetic
Proposals, Artifacts and columns, never real data.
"""

from __future__ import annotations

import ast
import csv
import dataclasses
import hashlib
import html
import json
import math
import os
import platform
import re
import time
import weakref
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import report_checks
from report_checks import file_names_in
from scaling import check_peak_flat, new_folder_in
from test_dashboard import take_away_of
from test_report import CLEAN, graph_request, write_orders_clean_dataset
from test_report_gallery import distribution

import eda_helper as eh
from eda_helper import bayesian_network
from eda_helper import charts_distributions, graph, notes, report, run_file, workflows, wording
from eda_helper.report_figures import requested_graphs
from eda_helper import (charts_models, clean_dataset, model_cards, steps_explore,
                        steps_explore_dataset, steps_explore_model_rows, steps_explore_models)
from eda_helper import suite_models, understanding
from eda_helper.report import ReportPlan
from eda_helper.report_exposure import prior_exposure
from eda_helper.report_overview import WrittenFinding
from eda_helper.report_pages import Section
from eda_helper.report_topics import Contribution
from test_report_exposure import scope
from eda_helper.records import (
    ArtifactData,
    ChangeRecord,
    LineageEntry,
    ModelToWrite,
    Proposal,
    StepInputs,
    StepResult,
)
from eda_helper.refusals import Refused
from eda_helper import run as run_module
from eda_helper.run import Run
from eda_helper.run_file import RunFolder
from eda_helper.run_log import lineage
from eda_helper.workflows import RUN_PLAN_TITLE, Step, Workflow

TARGETS = [{"target": "revenue", "predictors": ["staff"], "notes": ""},
           {"target": "late", "predictors": ["staff"], "notes": ""}]
REPORT_TEXT = "<p>The stub Report</p>"
# The folder pytest makes its temporary folders in is named for the user: pytest-of-<user>.
PYTEST_FOLDER = "pytest-of-"
MEBIBYTE = 2**20


# --- The made-up Workflow -------------------------------------------------------------------


class Calls:
    """Each call of a stub step, in order: the step's name and the Targets it was given."""

    def __init__(self) -> None:
        self.made: list[tuple[str, list[str]]] = []

    def steps_called(self) -> list[str]:
        """The names of the steps called, in order."""
        return [name for name, _ in self.made]


def stub_step(name: str, calls: Calls,
              result_of: Callable[[StepInputs], StepResult] | None = None
              ) -> Callable[[StepInputs], StepResult]:
    """A step named `name` that notes each call in `calls` and returns `result_of(inputs)`,
    or an empty result."""

    def step(inputs: StepInputs) -> StepResult:
        targets = []
        if "objective" in inputs.run_file:
            targets = [target["target"] for target in inputs.run_file["objective"]["targets"]]
        calls.made.append((name, targets))
        if result_of is None:
            return StepResult()
        return result_of(inputs)

    step.__name__ = name
    return step


def stub_report(inputs: StepInputs) -> ReportPlan:
    """The stub Workflow's Report: fixed text, and no graph."""
    return ReportPlan(context="", opening=REPORT_TEXT)


def proposal(proposal_id: str, step: str, *, change: dict[str, object] | None = None,
             refuse: list[str] | None = None, warn: list[str] | None = None) -> Proposal:
    """A Proposal of `step`, for a synthetic column."""
    if change is None:
        change = {"type": "numeric"}
    return Proposal(id=proposal_id, step=step, columns=["staff"], change=change,
                    evidence="99.8% of the values read as numbers.",
                    refuse=refuse or [], warn=warn or [])


def put_in_place(monkeypatch: pytest.MonkeyPatch, steps: list[Step]) -> None:
    """Put a Workflow of `steps` in place of explore's for this test."""
    workflow = Workflow(name="explore", start_materials=("synthetic data",),
                        end_goal="a stub Report", steps=tuple(steps), report=stub_report,
                        report_reads=("objective", "decisions"))
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", workflow)


def started_run(tmp_path: Path, targets: list[dict[str, object]] | None = None
                ) -> tuple[Run, Path]:
    """A new explore run in a new Study, its Objective naming `targets` (both of TARGETS if
    None), and the run's folder."""
    study = eh.new_study(tmp_path / "study")
    run = study.new_run("explore", "look")
    run_folder = tmp_path / "study" / "run-explore-look-1"
    edit_run_file(run_folder, lambda content: content["objective"].update(
        question="What relates to revenue?", targets=TARGETS if targets is None else targets))
    return run, run_folder


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def read_content(run_folder: Path) -> dict[str, object]:
    """The run's Run file."""
    return run_file.read_run_file(run_folder / "run.json")


# --- go: in order, per Target, to the Report --------------------------------------------------


def test_go_runs_every_step_in_order_each_target_on_its_own_then_writes_the_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = Calls()
    put_in_place(monkeypatch, [
        Step(function=stub_step("read_data", calls), title="Read the data", reads=("inputs",)),
        Step(function=stub_step("per_target", calls), title="Look at each Target",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    capsys.readouterr()
    run.go()
    assert calls.made == [("read_data", []), ("per_target", ["revenue"]),
                          ("per_target", ["late"])]
    assert REPORT_TEXT in (run_folder / "overview.html").read_text(encoding="utf-8")
    assert not (run_folder / "report.html").exists()
    printed = capsys.readouterr().out
    assert "Step 1 of 2: Read the data" in printed
    assert "Step 2 of 2: Look at each Target" in printed
    assert "revenue: done in" in printed
    assert "late: done in" in printed
    assert "overview.html" in printed


def test_go_prints_each_run_file_warning_before_the_steps_and_runs_on(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = Calls()
    put_in_place(monkeypatch, [
        Step(function=stub_step("read_data", calls), title="Read the data", reads=("inputs",)),
    ])
    run, run_folder = started_run(tmp_path)
    edit_run_file(run_folder, lambda content: content["objective"].update(confidence=0.5))
    capsys.readouterr()
    run.go()
    printed = capsys.readouterr().out
    (warning,) = run_file.warnings_in_run_file(read_content(run_folder))
    assert f"Warning: {warning}" in printed
    assert printed.index("Warning:") < printed.index("Step 1 of 1")
    assert calls.made == [("read_data", [])]


def test_a_second_go_skips_every_step_done_and_writes_the_report_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    put_in_place(monkeypatch, [
        Step(function=stub_step("per_target", calls), title="Look at each Target",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    (run_folder / "overview.html").unlink()
    run.go()
    assert calls.steps_called() == ["per_target", "per_target"]
    assert (run_folder / "overview.html").is_file()


def test_a_decision_step_sees_every_target_at_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    put_in_place(monkeypatch, [
        Step(function=stub_step("prune", calls), title="Propose pruning",
             reads=("objective",), decision=True),
    ])
    run, _ = started_run(tmp_path)
    run.go()
    assert calls.made == [("prune", ["revenue", "late"])]


def test_each_target_s_hypotheses_go_with_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def hypotheses(inputs: StepInputs) -> StepResult:
        seen.append([hypothesis["target"]
                     for hypothesis in inputs.run_file["objective"]["hypotheses"]])
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("per_target", Calls(), hypotheses), title="Look",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    edit_run_file(run_folder, lambda content: content["objective"].update(hypotheses=[
        {"target": "late", "predictors": ["staff"], "claim": "More staff, fewer late.",
         "notes": ""}]))
    run.go()
    assert seen == [[], ["late"]]


def test_a_step_gets_its_run_file_sections_the_earlier_results_and_the_study_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[StepInputs] = []
    first_result = StepResult(ledger_entries=[])

    def first(inputs: StepInputs) -> StepResult:
        return first_result

    def second(inputs: StepInputs) -> StepResult:
        given.append(inputs)
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("first", Calls(), first), title="First", reads=("inputs",)),
        Step(function=stub_step("second", Calls(), second), title="Second",
             reads=("split", "suite")),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    assert list(given[0].run_file) == ["split", "suite", "analysis"]
    assert given[0].run_file["analysis"] == {"explore": "full"}
    assert given[0].run_file["suite"] == read_content(run_folder)["suite"]
    assert list(given[0].earlier) == ["first"]
    assert given[0].study_folder == tmp_path / "study"


def test_each_batch_folder_is_its_own_batch(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    batches: list[list[str]] = []

    def batch(inputs: StepInputs) -> StepResult:
        batches.append(inputs.run_file["inputs"]["batch_folders"])
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("read_data", Calls(), batch), title="Read",
             reads=("inputs",)),
    ])
    run, run_folder = started_run(tmp_path)
    edit_run_file(run_folder, lambda content: content["inputs"].update(
        batch_folders=["batch-2024", "batch-2025"]))
    run.go()
    assert batches == [["batch-2024"], ["batch-2025"]]


# --- Stopping at a Decision, and resuming ---------------------------------------------------


def two_step_decision_workflow(monkeypatch: pytest.MonkeyPatch, calls: Calls,
                               proposals: list[Proposal]) -> None:
    """A Workflow whose first step, a Decision, makes `proposals`, and whose second step,
    after it, reads the Decisions."""
    put_in_place(monkeypatch, [
        Step(function=stub_step("types", calls, lambda inputs: StepResult(
            proposals=proposals)), title="Propose each column's type", reads=("columns",),
            decision=True),
        Step(function=stub_step("after", calls), title="Use the types",
             reads=("decisions",)),
    ])


def test_go_stops_at_a_decision_and_says_how_to_answer(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = Calls()
    two_step_decision_workflow(monkeypatch, calls, [proposal("type:staff", "types")])
    run, run_folder = started_run(tmp_path)
    capsys.readouterr()
    run.go()
    assert calls.steps_called() == ["types"]
    assert [entry["id"] for entry in read_content(run_folder)["proposals"]] == ["type:staff"]
    assert not (run_folder / "overview.html").exists()
    printed = capsys.readouterr().out
    assert "type:staff" in printed
    assert "99.8% of the values read as numbers." in printed
    assert 'proposes {"type": "numeric"}' in printed
    assert 'run.decide("type:staff", "accept")' in printed
    assert "run.accept_all()" in printed


def test_go_without_a_decision_stops_there_again_without_running_the_step_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    two_step_decision_workflow(monkeypatch, calls, [proposal("type:staff", "types")])
    run, _ = started_run(tmp_path)
    run.go()
    run.go()
    assert calls.steps_called() == ["types"]


def test_go_resumes_after_decide_at_the_step_after_the_decision(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    two_step_decision_workflow(monkeypatch, calls, [proposal("type:staff", "types")])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("type:staff", "accept")
    run.go()
    assert calls.steps_called() == ["types", "after"]
    assert (run_folder / "overview.html").is_file()


def test_a_crash_inside_a_step_resumes_at_the_target_it_stopped_on(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    crashes = ["late"]

    def crash_once(inputs: StepInputs) -> StepResult:
        target = inputs.run_file["objective"]["targets"][0]["target"]
        if target in crashes:
            crashes.remove(target)
            raise MemoryError("the kernel ran out of memory")
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("models", calls, crash_once), title="Fit the models",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    with pytest.raises(MemoryError):
        run.go()
    run.go()
    assert calls.made == [("models", ["revenue"]), ("models", ["late"]),
                          ("models", ["late"])]
    assert (run_folder / "overview.html").is_file()


def test_a_proposal_whose_change_differs_marks_its_decision_stale_and_go_stops_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    changes = [{"type": "numeric"}, {"type": "integer"}]

    def propose(inputs: StepInputs) -> StepResult:
        return StepResult(proposals=[proposal("type:staff", "types", change=changes[0])])

    calls = Calls()
    put_in_place(monkeypatch, [
        Step(function=stub_step("types", calls, propose), title="Propose each column's type",
             reads=("columns",), decision=True),
        Step(function=stub_step("after", calls), title="Use the types", reads=("decisions",)),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("type:staff", "accept")
    changes.pop(0)
    edit_run_file(run_folder, lambda content: content["columns"].update(notes="look again"))
    run.go()
    assert read_content(run_folder)["decisions"]["type:staff"]["stale"] is True
    assert calls.steps_called() == ["types", "types"]


@pytest.mark.parametrize("step_name", ["models", "collinearity_and_pruning"])
def test_a_retained_feature_proposal_keeps_its_original_table_across_rebuilds(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, step_name: str) -> None:
    check = ArtifactData(id="table:feature-check-revenue-quantile_bins-staff", kind="table",
                         title="Bins", caption="Original comparison", n=3,
                         data=pd.DataFrame({"score": [0.3, 0.2]}))
    key = "feature:revenue:quantile_bins:staff"
    if step_name != "models":
        key = "prune:revenue:staff"
        check = dataclasses.replace(check, id="table:collinearity-revenue")
    choice = dataclasses.replace(proposal(key, step_name), artifact_ids=[check.id])
    calls = Calls()

    def propose(inputs: StepInputs) -> StepResult:
        if inputs.run_file["columns"]["notes"]:
            return StepResult()
        return StepResult(proposals=[choice], artifacts=[check])

    put_in_place(monkeypatch, [
        Step(function=stub_step(step_name, calls, propose), title="Check Predictors",
             reads=("objective", "columns"), decision=True),
    ])
    run, folder = started_run(tmp_path)
    run.go()
    original = folder / "packet/table" / (check.id.removeprefix("table:") + ".csv")
    expected = original.read_bytes()
    run.decide(choice.id, "accept")
    edit_run_file(folder, lambda content: content["columns"].update(notes="repeat"))
    for _ in range(2):
        run.go()
        assert read_content(folder)["proposals"][0]["no_longer_made"]
        table = report_checks.publication_folder(folder) / "packet/table"
        if step_name == "models":
            assert (table / original.name).read_bytes() == expected
        else:
            assert not (table / original.name).exists()
    assert calls.steps_called() == [step_name, step_name]


# --- decide and accept_all --------------------------------------------------------------------


def test_decide_writes_accept_reject_or_a_changed_value_with_its_reason_and_date(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [
        proposal("type:staff", "types"), proposal("type:site", "types"),
        proposal("order:size", "types", change={"order": ["S", "M", "L"]})])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("type:staff", "accept")
    run.decide("type:site", "reject", reason="it is a label, not a number")
    run.decide("order:size", ["Small", "Medium", "Large"])
    decisions = read_content(run_folder)["decisions"]
    assert decisions["type:staff"]["answer"] == "accept"
    assert decisions["type:site"] == {
        "answer": "reject", "reason": "it is a label, not a number",
        "date": decisions["type:site"]["date"], "new_value": None, "made_in_bulk": False,
        "stale": False}
    assert decisions["order:size"]["answer"] == "change"
    assert decisions["order:size"]["new_value"] == ["Small", "Medium", "Large"]
    assert len(decisions["type:staff"]["date"]) == len("2026-12-03")


def test_decide_refuses_an_id_no_proposal_has_and_lists_the_open_ones(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [proposal("type:staff", "types")])
    run, _ = started_run(tmp_path)
    run.go()
    with pytest.raises(Refused, match="type:staff"):
        run.decide("type:stafff", "accept")


def test_decide_refuses_change_without_its_value(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [proposal("type:staff", "types")])
    run, _ = started_run(tmp_path)
    run.go()
    with pytest.raises(Refused, match="value to use instead"):
        run.decide("type:staff", "change")


def test_a_warn_needs_a_reason(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    warned = proposal("type:staff", "types", warn=["1.1% of the values don't read as numbers."])
    two_step_decision_workflow(monkeypatch, Calls(), [warned])
    run, run_folder = started_run(tmp_path)
    run.go()
    with pytest.raises(Refused, match="needs a reason"):
        run.decide("type:staff", "accept")
    run.decide("type:staff", "accept", reason="the failures are typing errors")
    assert read_content(run_folder)["decisions"]["type:staff"]["answer"] == "accept"


# The answers a hint names for a warned Proposal, in place of "accept", which a warning such as
# a day-or-month date's leads on to a refusal at the next go (0.2 ticket 19 Q2, ticket 57).
ANSWER_HINT = ('<answer>, reason="..."): the answer is "accept", "reject", or the value to use '
               "instead")


def test_each_hint_for_a_warned_proposal_names_every_answer_not_only_accept(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    warned = proposal("type:billing_date", "types",
                      warn=["billing_date reads as a day or a month, never both."])
    two_step_decision_workflow(monkeypatch, Calls(), [warned])
    run, run_folder = started_run(tmp_path)
    capsys.readouterr()
    run.go()
    stopped = capsys.readouterr().out
    run.accept_all()
    printed = capsys.readouterr().out
    with pytest.raises(Refused) as no_reason:
        run.decide("type:billing_date", "accept")
    edit_run_file(run_folder, lambda content: content["decisions"].update({
        "type:billing_date": {"answer": "accept", "reason": "", "date": "2026-12-03",
                              "new_value": None, "made_in_bulk": True, "stale": False}}))
    with pytest.raises(Refused) as in_bulk:
        run.go()
    assert 'run.decide("type:billing_date", <answer>, reason="...")' in stopped
    assert '"accept", reason=' not in stopped
    for hint in (printed, str(no_reason.value), str(in_bulk.value)):
        assert f'run.decide("type:billing_date", {ANSWER_HINT}' in hint
        assert '"accept", reason=' not in hint


def test_a_refuse_can_be_rejected_but_never_accepted_or_changed(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    refused = proposal("role:unit_id", "types", refuse=["unit_id is an identifier."])
    two_step_decision_workflow(monkeypatch, Calls(), [refused])
    run, run_folder = started_run(tmp_path)
    run.go()
    for answer in ("accept", "categorical"):
        with pytest.raises(Refused, match="unit_id is an identifier."):
            run.decide("role:unit_id", answer, reason="I want it anyway")
    run.decide("role:unit_id", "reject")
    assert read_content(run_folder)["decisions"]["role:unit_id"]["answer"] == "reject"


def test_accept_all_accepts_in_bulk_only_what_needs_no_reason(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [
        proposal("type:staff", "types"), proposal("type:site", "types"),
        proposal("type:late", "types", warn=["2% of the values don't read as yes or no."]),
        proposal("role:unit_id", "types", refuse=["unit_id is an identifier."])])
    run, run_folder = started_run(tmp_path)
    run.go()
    capsys.readouterr()
    run.accept_all()
    decisions = read_content(run_folder)["decisions"]
    assert sorted(decisions) == ["type:site", "type:staff"]
    assert all(decision["made_in_bulk"] for decision in decisions.values())
    assert all(decision["answer"] == "accept" for decision in decisions.values())
    printed = capsys.readouterr().out
    assert "Proposals accepted in bulk: 2" in printed
    assert "type:late" in printed
    assert "role:unit_id" in printed
    assert "unit_id is an identifier." in printed


def test_accept_all_takes_a_stale_decision_again_but_leaves_a_made_one(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [
        proposal("type:staff", "types"), proposal("type:site", "types")])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("type:site", "reject", reason="a label")
    edit_run_file(run_folder, lambda content: content["decisions"]["type:site"].update(
        stale=True))
    run.accept_all()
    decisions = read_content(run_folder)["decisions"]
    assert decisions["type:site"]["answer"] == "accept"
    assert decisions["type:site"]["stale"] is False


# --- The Run plan's gate ----------------------------------------------------------------------


def run_plan_workflow(monkeypatch: pytest.MonkeyPatch, calls: Calls,
                      plan: Proposal) -> None:
    """A Workflow that opens with a Run plan proposing `plan`, then one suite step."""
    put_in_place(monkeypatch, [
        Step(function=stub_step("run_plan_proposal", calls, lambda inputs: StepResult(
            proposals=[plan])), title=RUN_PLAN_TITLE, reads=("objective", "columns"),
            decision=True),
        Step(function=stub_step("suite", calls), title="The suite", reads=("objective",)),
    ])


def test_no_suite_step_runs_before_the_run_plan_has_a_decision(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run_plan_workflow(monkeypatch, calls, proposal("run-plan", "run_plan_proposal"))
    run, _ = started_run(tmp_path)
    run.go()
    run.go()
    assert calls.steps_called() == ["run_plan_proposal"]
    run.accept_all()
    run.go()
    assert calls.steps_called() == ["run_plan_proposal", "suite", "suite"]


def test_accept_all_never_accepts_a_run_plan_that_refuses(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run_plan_workflow(monkeypatch, calls, proposal(
        "run-plan", "run_plan_proposal", refuse=["unit_id is an identifier."]))
    run, run_folder = started_run(tmp_path)
    run.go()
    run.accept_all()
    run.go()
    assert read_content(run_folder)["decisions"] == {}
    assert calls.steps_called() == ["run_plan_proposal"]


def test_a_rejected_run_plan_stops_the_run_until_the_run_file_changes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = Calls()
    run_plan_workflow(monkeypatch, calls, proposal("run-plan", "run_plan_proposal"))
    run, _ = started_run(tmp_path)
    run.go()
    run.decide("run-plan", "reject", reason="the wrong Grouping column")
    capsys.readouterr()
    run.go()
    assert calls.steps_called() == ["run_plan_proposal"]
    assert "rejected" in capsys.readouterr().out


def test_a_decision_written_by_hand_on_a_refusing_proposal_is_refused_at_go(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run_plan_workflow(monkeypatch, calls, proposal(
        "run-plan", "run_plan_proposal", refuse=["unit_id is an identifier."]))
    run, run_folder = started_run(tmp_path)
    run.go()
    edit_run_file(run_folder, lambda content: content["decisions"].update({"run-plan": {
        "answer": "accept", "reason": "", "date": "2026-12-03", "new_value": None,
        "made_in_bulk": False, "stale": False}}))
    with pytest.raises(Refused, match="unit_id is an identifier."):
        run.go()
    assert calls.steps_called() == ["run_plan_proposal"]


# --- Columns and their Lineage ----------------------------------------------------------------


def column_workflow(monkeypatch: pytest.MonkeyPatch, calls: Calls,
                    records: list[ChangeRecord], seen: list[list[str]]) -> None:
    """A Workflow whose Decision step proposes a transform, whose next step adds the new
    column with `records`, and whose last step notes the columns it is given in `seen`."""

    def add_column(inputs: StepInputs) -> StepResult:
        inputs.columns["log_staff"] = pd.Series([0.0, 0.69, 1.1], name="log_staff")
        return StepResult(change_records=records, artifacts=[ArtifactData(
            id="table:log-staff", kind="table", title="log staff", caption="The new column.",
            n=3, data=pd.DataFrame({"skew_before": [2.1], "skew_after": [0.1]}))])

    def last(inputs: StepInputs) -> StepResult:
        seen.append(sorted(inputs.columns))
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("transforms", calls, lambda inputs: StepResult(proposals=[
            proposal("transform:staff", "transforms", change={"transform": "log"})])),
            title="Propose transforms", reads=("columns",), decision=True),
        Step(function=stub_step("make_columns", calls, add_column), title="Make the columns",
             reads=("decisions",)),
        Step(function=stub_step("last", calls, last), title="Read the columns",
             reads=("decisions",)),
    ])


LOG_STAFF_RECORD = ChangeRecord(column="log_staff", raw_columns=["staff"],
                                reason="staff is skewed, and its log straightens it.",
                                artifact_id="table:log-staff", proposal_id="transform:staff")


def test_a_step_that_adds_a_column_without_a_change_record_is_refused(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    column_workflow(monkeypatch, calls, [], [])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("transform:staff", "accept")
    with pytest.raises(Refused, match="log_staff"):
        run.go()
    assert calls.steps_called() == ["transforms", "make_columns"]
    assert not (run_folder / "checkpoints" / "make_columns.json").exists()
    assert not (run_folder / "packet" / "table" / "log-staff.csv").exists()


def test_a_column_needs_its_proposal_accepted_before_a_step_makes_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    column_workflow(monkeypatch, calls, [LOG_STAFF_RECORD], [])
    run, _ = started_run(tmp_path)
    run.go()
    run.decide("transform:staff", "reject", reason="keep staff as it is")
    with pytest.raises(Refused, match="transform:staff"):
        run.go()


def test_a_recorded_column_reaches_later_steps_and_its_lineage_is_written(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []
    column_workflow(monkeypatch, Calls(), [LOG_STAFF_RECORD], seen)
    run, run_folder = started_run(tmp_path)
    run.go()
    run.accept_all()
    run.go()
    assert seen == [["log_staff"]]
    assert (run_folder / "packet" / "table" / "log-staff.csv").is_file()
    lineage = json.loads((run_folder / "lineage.json").read_text(encoding="utf-8"))
    assert [(entry["column"], entry["decision_id"], entry["accepted_in_bulk"])
            for entry in lineage["entries"]] == [("log_staff", "transform:staff", True)]


def test_a_rejected_proposal_leaves_its_columns_as_they_were_in_the_lineage(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [
        Step(function=stub_step("transforms", Calls(), lambda inputs: StepResult(proposals=[
            proposal("transform:staff", "transforms", change={"transform": "log"})])),
            title="Propose transforms", reads=("columns",), decision=True),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("transform:staff", "reject", reason="staff reads plainly as a count")
    run.go()
    lineage = json.loads((run_folder / "lineage.json").read_text(encoding="utf-8"))
    assert [(entry["column"], entry["left_as_it_was"], entry["reason"])
            for entry in lineage["entries"]] == [
        ("staff", True, "staff reads plainly as a count")]


def test_a_step_s_own_lineage_entries_are_written_too(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entry = LineageEntry(column="staff", step="prune", reason="kept: its VIF is 1.2",
                         raw_columns=["staff"], left_as_it_was=True)
    put_in_place(monkeypatch, [
        Step(function=stub_step("prune", Calls(), lambda inputs: StepResult(
            lineage_entries=[entry])), title="Prune", reads=()),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    lineage = json.loads((run_folder / "lineage.json").read_text(encoding="utf-8"))
    assert [item["reason"] for item in lineage["entries"]] == ["kept: its VIF is 1.2"]


def test_a_step_that_made_columns_runs_again_to_make_them_when_a_later_step_runs(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    seen: list[list[str]] = []
    column_workflow(monkeypatch, calls, [LOG_STAFF_RECORD], seen)
    run, run_folder = started_run(tmp_path)
    run.go()
    run.accept_all()
    run.go()
    (run_folder / "checkpoints" / "last.json").unlink()
    run.go()
    assert calls.steps_called() == ["transforms", "make_columns", "last", "make_columns",
                                    "last"]
    assert seen == [["log_staff"], ["log_staff"]]


# --- Artifacts, run times and the Confirmation part -------------------------------------------


def test_each_step_s_artifacts_and_its_run_time_and_memory_are_written(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    artifact = ArtifactData(id="test:welch-revenue-site", kind="test result",
                            title="Welch's test", caption="revenue by site", n=300,
                            data={"statistic": 2.5, "p_value": 0.013})
    put_in_place(monkeypatch, [
        Step(function=stub_step("tests", Calls(), lambda inputs: StepResult(
            artifacts=[artifact])), title="Test each Predictor", reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    run.go()
    written = json.loads((run_folder / "packet" / "test" / "welch-revenue-site.json")
                         .read_text(encoding="utf-8"))
    assert written == {"statistic": 2.5, "p_value": 0.013}
    (line,) = summary_lines(run_folder)
    assert list(line) == ["step", "title", "piece", "sitting", "start", "end", "seconds",
                          "memory_peak_mib", "rows", "columns", "big_o", "operations"]
    assert (line["step"], line["title"], line["piece"], line["sitting"]) == (
        "tests", "Test each Predictor", "revenue", "1")
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", line["start"])
    assert line["end"] >= line["start"]
    assert float(line["seconds"]) >= 0 and float(line["memory_peak_mib"]) >= 0
    # A made-up step has no stated cost, and read no Clean dataset.
    assert (line["rows"], line["columns"], line["big_o"]) == ("0", "0", "no stated cost")


def test_the_report_is_given_the_run_times_and_every_earlier_result(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[StepInputs] = []

    def given_report(inputs: StepInputs) -> ReportPlan:
        given.append(inputs)
        return ReportPlan(context="", opening=REPORT_TEXT)

    put_in_place(monkeypatch, [
        Step(function=stub_step("tests", Calls()), title="Test", reads=("objective",)),
    ])
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", Workflow(
        name="explore", start_materials=("x",), end_goal="y",
        steps=workflows.WORKFLOWS["explore"].steps, report=given_report,
        report_reads=("objective", "decisions")))
    run, _ = started_run(tmp_path)
    run.go()
    # The sections it reads, then the run's folder name, which each graph's Source line names,
    # and the Analyst notes.
    assert list(given[0].run_file) == ["objective", "decisions", "analysis", "run_folder",
                                       report.NOTES_SECTION]
    assert given[0].run_file["analysis"] == {"explore": "full"}
    assert given[0].run_file["run_folder"] == run._folder.name
    assert list(given[0].earlier) == ["tests", "run_record"]
    assert [artifact.id for artifact in given[0].earlier["run_record"].artifacts] == [
        "table:run-summary", "table:confirmation-openings"]


# --- The Run summary --------------------------------------------------------------------------


def summary_lines(run_folder: Path) -> list[dict[str, str]]:
    """Each line of the run's `table:run-summary` Artifact, as its CSV file holds it."""
    with (run_folder / "packet" / "table" / "run-summary.csv").open(
            encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def checkpoint_lines(run_folder: Path, step: str) -> list[dict[str, object]]:
    """The Run summary's lines a finished step's Checkpoint holds."""
    saved = json.loads((run_folder / "checkpoints" / f"{step}.json").read_text(
        encoding="utf-8"))
    return saved["run_summary"]


def test_each_piece_s_line_in_the_run_summary_is_the_line_its_checkpoint_holds(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [
        Step(function=stub_step("read_data", Calls()), title="Read the data",
             reads=("inputs",)),
        Step(function=stub_step("per_target", Calls()), title="Look at each Target",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    held = checkpoint_lines(run_folder, "read_data") + checkpoint_lines(run_folder,
                                                                        "per_target")
    shown = summary_lines(run_folder)
    assert [(line["step"], line["piece"]) for line in held] == [
        ("read_data", "all"), ("per_target", "revenue"), ("per_target", "late")]
    for checkpoint_line, artifact_line in zip(held, shown, strict=True):
        # A count of operations not counted is NaN in the Checkpoint and empty in the CSV.
        assert math.isnan(checkpoint_line.pop("operations"))
        assert artifact_line.pop("operations") == ""
        assert {key: str(value) for key, value in checkpoint_line.items()} == {
            key: value for key, value in artifact_line.items() if key != "title"}


def test_a_resumed_run_keeps_each_piece_s_own_sitting(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    crashes = ["late"]

    def crash_once(inputs: StepInputs) -> StepResult:
        target = inputs.run_file["objective"]["targets"][0]["target"]
        if target in crashes:
            crashes.remove(target)
            raise MemoryError("the kernel ran out of memory")
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("models", Calls(), crash_once), title="Fit the models",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    with pytest.raises(MemoryError):
        run.go()
    run.go()
    sittings = {line["piece"]: line["sitting"] for line in summary_lines(run_folder)}
    assert sittings == {"revenue": "1", "late": "2"}
    assert [line["sitting"] for line in checkpoint_lines(run_folder, "models")] == [1, 2]
    # A go() with no step left to run is no sitting: the lines stay as they were.
    run.go()
    assert {line["piece"]: line["sitting"] for line in summary_lines(run_folder)} == sittings


def ran_twice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A one-step run of one Target whose step ran in sitting 1 and, its Checkpoint gone,
    again in sitting 2; the run's folder."""
    put_in_place(monkeypatch, [
        Step(function=stub_step("tests", Calls()), title="Test each Predictor",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    run.go()
    (run_folder / "checkpoints" / "tests.json").unlink()
    run.go()
    return run_folder


def test_a_step_that_runs_again_in_a_later_sitting_keeps_each_sitting_s_line(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 0.5 ticket 03 (D02): a later sitting adds its lines and never replaces an earlier one's.
    run_folder = ran_twice(tmp_path, monkeypatch)
    record = json.loads((run_folder / "run-record.json").read_text(encoding="utf-8"))
    assert [(line["step"], line["piece"], line["sitting"])
            for line in record["step_times"]] == [("tests", "revenue", 1),
                                                  ("tests", "revenue", 2)]
    assert [(line["step"], line["piece"], line["sitting"])
            for line in summary_lines(run_folder)] == [("tests", "revenue", "1"),
                                                       ("tests", "revenue", "2")]


def test_the_report_shows_the_latest_sitting_s_line_as_now_and_the_earlier_one_as_earlier(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_folder = ran_twice(tmp_path, monkeypatch)
    text = report_checks.published_text(run_folder)
    found = re.search(r'<section id="run-summary">.*?</section>', text, re.DOTALL)
    assert found is not None
    summary = found.group()
    # The step's line from sitting 2 is the run as it is now; sitting 1's is shown after it,
    # under what says it is earlier.
    assert "sitting 2" in summary and "sitting 1" in summary, summary
    now, before = summary.index("sitting 2"), summary.index("sitting 1")
    assert now < before
    assert re.search(r"\bearlier\b", summary[now:before], re.IGNORECASE), summary


def user_of(study_folder: Path) -> str:
    """The user running the tests, as pytest names its folder of temporary folders,
    `pytest-of-<user>`, an ancestor of `study_folder`; "" where the folder is set otherwise."""
    folders = [part for part in study_folder.parts if part.startswith(PYTEST_FOLDER)]
    return folders[0].removeprefix(PYTEST_FOLDER) if folders else ""


def identifying_texts_in(text: str, study_folder: Path) -> list[str]:
    """Each thing `text` holds that says which computer ran a run: its host, its user, the
    Study's path on it, its operating system or processor, or its time zone (UTC, which every
    time is written in, names no computer). A release that is only a number, such as "11" on
    Windows 11, names nothing among the Run summary's numbers, so it is left out."""
    zones = [zone for zone in time.tzname if zone not in ("UTC", "GMT")]
    named = [platform.node(), user_of(study_folder), str(study_folder),
             study_folder.as_posix(), platform.system(), platform.release(),
             platform.processor(), *zones]
    return [name for name in named
            if name.strip() and not name.replace(".", "").isdigit() and name in text]


def test_the_run_summary_and_each_checkpoint_name_no_host_user_path_system_or_time_zone(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [
        Step(function=stub_step("per_target", Calls()), title="Look at each Target",
             reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path)
    run.go()
    study_folder = tmp_path / "study"
    artifact = (run_folder / "packet" / "table" / "run-summary.csv").read_text(
        encoding="utf-8")
    checkpoint = (run_folder / "checkpoints" / "per_target.json").read_text(encoding="utf-8")
    assert identifying_texts_in(artifact, study_folder) == []
    assert identifying_texts_in(checkpoint, study_folder) == []


@pytest.mark.parametrize("planted", ["host", "user", "path", "time zone"])
def test_the_check_finds_a_planted_host_user_path_or_time_zone(tmp_path: Path,
                                                               planted: str) -> None:
    zones = [zone for zone in time.tzname if zone not in ("UTC", "GMT")]
    if planted == "time zone" and not zones:
        pytest.skip("This computer's time zone is UTC, which names no computer.")
    if planted == "user" and not user_of(tmp_path):
        pytest.skip("pytest's temporary folders are set elsewhere, so they name no user.")
    text = {"host": platform.node(), "user": user_of(tmp_path),
            "path": str(tmp_path / "study" / "run-explore-look-1"),
            "time zone": next(iter(zones), "")}[planted]
    line = f"per_target,Look,revenue,1,2026-12-05T14:03:22Z,{text},0.1,1.0,0,0,x,"
    assert identifying_texts_in(line, tmp_path / "study") != []


@pytest.mark.scaling
def test_what_the_runner_keeps_grows_by_one_small_line_a_piece(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:

    def holding_one_mebibyte(inputs: StepInputs) -> StepResult:
        """A piece that holds 1 MiB while it runs, and lets it go."""
        block = bytearray(MEBIBYTE)
        del block
        return StepResult()

    put_in_place(monkeypatch, [
        Step(function=stub_step("per_target", Calls(), holding_one_mebibyte),
             title="Look at each Target", reads=("objective",)),
    ])

    def job_at(count: int) -> Callable[[], object]:
        targets = [{"target": f"target_{number}", "predictors": ["staff"], "notes": ""}
                   for number in range(count)]
        run, _ = started_run(new_folder_in(tmp_path) / f"{count}-targets", targets)
        return run.go

    check_peak_flat(job_at, (8, 16))


def test_opening_the_confirmation_part_a_second_time_warns(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [
        Step(function=stub_step("confirmation", Calls()), title="Score once on the "
             "Confirmation part", reads=("objective",)),
    ])
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    run.go()
    edit_run_file(run_folder, lambda content: content["objective"].update(notes="again"))
    with pytest.warns(UserWarning, match="Confirmation part.*2 times.*revenue"):
        run.go()
    openings = (run_folder / "packet" / "table" / "confirmation-openings.csv").read_text(
        encoding="utf-8").splitlines()
    assert len(openings) == 3


def test_the_study_overview_is_written_again_after_go(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, _ = started_run(tmp_path)
    (tmp_path / "study" / "overview.html").unlink()
    run.go()
    assert (tmp_path / "study" / "overview.html").is_file()


# --- apply_edit -----------------------------------------------------------------------------


def saved_edit(run_folder: Path, change: Callable[[dict[str, object]], None],
               base: dict[str, object] | None = None) -> Path:
    """An edit the Dashboard would save for the run's Run file as it is now (or as `base`),
    with `change` made to it."""
    current = read_content(run_folder)
    if base is None:
        base = current
    proposed = json.loads(json.dumps(current))
    change(proposed)
    edit_path = run_folder / "run.edit.json"
    edit_path.write_text(json.dumps({"base_hash": run_file.hash_of(base),
                                     "run_file": proposed}), encoding="utf-8")
    return edit_path


def test_apply_edit_shows_what_changes_writes_it_and_keeps_the_old_run_file(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    before = (run_folder / "run.json").read_bytes()
    edit_path = saved_edit(run_folder, lambda content: content["split"].update(seed=7))
    capsys.readouterr()
    run.apply_edit(edit_path)
    assert read_content(run_folder)["split"]["seed"] == 7
    assert before in [path.read_bytes() for path in (run_folder / "history").iterdir()]
    printed = capsys.readouterr().out
    assert "split" in printed
    assert "seed: was null, now 7" in printed


def test_apply_edit_takes_a_text_path_too(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    edit_path = saved_edit(run_folder, lambda content: content["split"].update(seed=7))
    run.apply_edit(str(edit_path))
    assert read_content(run_folder)["split"]["seed"] == 7


def test_apply_edit_refuses_an_edit_on_a_changed_base(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    base = read_content(run_folder)
    edit_run_file(run_folder, lambda content: content["objective"].update(notes="by hand"))
    edit_path = saved_edit(run_folder, lambda content: content["split"].update(seed=7),
                           base=base)
    with pytest.raises(Refused, match="has changed since the Dashboard opened it"):
        run.apply_edit(edit_path)
    assert read_content(run_folder)["objective"]["notes"] == "by hand"


def test_apply_edit_refuses_a_decision_that_accepts_a_refusing_proposal(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [
        proposal("role:unit_id", "types", refuse=["unit_id is an identifier."])])
    run, run_folder = started_run(tmp_path)
    run.go()
    edit_path = saved_edit(run_folder, lambda content: content["decisions"].update({
        "role:unit_id": {"answer": "accept", "reason": "", "date": "2026-12-03",
                         "new_value": None, "made_in_bulk": False, "stale": False}}))
    with pytest.raises(Refused, match="unit_id is an identifier."):
        run.apply_edit(edit_path)
    assert read_content(run_folder)["decisions"] == {}


# --- The take-away Dashboard ------------------------------------------------------------------
# The run's own Dashboard with its inputs inside, `dashboard-<run>.html` in its folder, written
# each time go stops at a Decision or finishes, and by apply_edit, so it matches the Run file;
# what it carries is tested in test_dashboard.py.


def take_away_run_file(run_folder: Path) -> dict[str, object]:
    """The Run file the run's take-away Dashboard embeds."""
    return take_away_of(run_folder)[1]["run_file"]


def test_go_writes_the_take_away_dashboard_when_it_stops_at_a_decision_and_when_it_finishes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [proposal("type:staff", "types")])
    run, run_folder = started_run(tmp_path)
    run.go()
    stopped = take_away_run_file(run_folder)
    assert stopped == read_content(run_folder)
    assert [entry["id"] for entry in stopped["proposals"]] == ["type:staff"]
    run.decide("type:staff", "accept")
    run.go()
    assert (run_folder / "overview.html").is_file()
    finished = take_away_run_file(run_folder)
    assert finished == read_content(run_folder)
    assert list(finished["decisions"]) == ["type:staff"]


def test_decide_and_accept_all_write_the_take_away_dashboard_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    two_step_decision_workflow(monkeypatch, Calls(), [proposal("type:staff", "types"),
                                                      proposal("type:site", "types")])
    run, run_folder = started_run(tmp_path)
    run.go()
    run.decide("type:staff", "accept")
    assert take_away_run_file(run_folder) == read_content(run_folder)
    assert list(take_away_run_file(run_folder)["decisions"]) == ["type:staff"]
    run.accept_all()
    assert take_away_run_file(run_folder) == read_content(run_folder)
    assert sorted(take_away_run_file(run_folder)["decisions"]) == ["type:site", "type:staff"]


def test_apply_edit_writes_the_take_away_dashboard_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    run.apply_edit(saved_edit(run_folder, lambda content: content["split"].update(seed=7)))
    assert take_away_run_file(run_folder) == read_content(run_folder)
    assert take_away_run_file(run_folder)["split"]["seed"] == 7


def graph_values(cause: str = "Staffing", effect: str = "Orders",
                 notes: str = "Staff on shift, then orders.") -> dict[str, object]:
    """A Causal graph as the Dashboard puts one in an edit: the values of its file, with no
    version, which the Study gives it."""
    def node(name: str, column: str) -> dict[str, object]:
        return {"name": name, "can_be_measured": True,
                "datasets": [{"dataset": "clean-orders-1", "columns": [column],
                              "unit_key": None}],
                "exposures": [], "recorded_before_exposure": [], "notes": ""}

    return {"nodes": [node(cause, "staff"), node(effect, "revenue")],
            "edges": [{"cause": cause, "effect": effect}], "notes": notes}


def edit_with_graphs(run_folder: Path, graphs: list[dict[str, object]],
                     change: Callable[[dict[str, object]], None] = lambda content: None,
                     base: dict[str, object] | None = None) -> Path:
    """An edit the Dashboard would save, as `saved_edit`, holding the Causal graphs `graphs`
    too."""
    edit_path = saved_edit(run_folder, change, base)
    edit = json.loads(edit_path.read_text(encoding="utf-8"))
    edit["causal_graphs"] = graphs
    edit_path.write_text(json.dumps(edit, indent=2), encoding="utf-8")
    return edit_path


def test_apply_edit_writes_each_causal_graph_as_the_study_s_next_version(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    study_folder = run_folder.parent
    (study_folder / "causal-graph-1.json").write_text(
        json.dumps(graph_values(notes="The first drawing."), indent=2) + "\n",
        encoding="utf-8")
    kept = (study_folder / "causal-graph-1.json").read_bytes()
    edited = graph_values(notes="Drawn again, on another computer.")
    added = graph_values("Weather", "Orders", notes="A second graph.")
    edit_path = edit_with_graphs(run_folder, [edited, added],
                                 lambda content: content["split"].update(seed=7))
    capsys.readouterr()
    run.apply_edit(edit_path)
    printed = capsys.readouterr().out
    assert (study_folder / "causal-graph-1.json").read_bytes() == kept
    for version, values in [("causal-graph-2", edited), ("causal-graph-3", added)]:
        written = graph.read_causal_graph(study_folder, version)
        assert (study_folder / f"{version}.json").read_text(encoding="utf-8") == (
            graph.causal_graph_text(written))
        assert json.loads(graph.causal_graph_text(written)) == values
        assert version in printed
    assert read_content(run_folder)["split"]["seed"] == 7
    assert "seed: was null, now 7" in printed


def test_apply_edit_writes_a_causal_graph_when_the_run_file_doesn_t_change(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    before = (run_folder / "run.json").read_bytes()
    capsys.readouterr()
    run.apply_edit(edit_with_graphs(run_folder, [graph_values()]))
    assert json.loads((run_folder.parent / "causal-graph-1.json").read_text(
        encoding="utf-8")) == graph_values()
    assert (run_folder / "run.json").read_bytes() == before
    assert "causal-graph-1" in capsys.readouterr().out


def test_apply_edit_refuses_a_causal_graph_the_graph_check_refuses_and_writes_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    looped = graph_values()
    looped["nodes"].insert(0, {**looped["nodes"][0], "name": "Weather"})
    looped["edges"] = [{"cause": "Weather", "effect": "Staffing"},
                       {"cause": "Staffing", "effect": "Weather"},
                       {"cause": "Staffing", "effect": "Orders"}]
    edit_path = edit_with_graphs(run_folder, [graph_values(), looped],
                                 lambda content: content["split"].update(seed=7))
    with pytest.raises(Refused, match="Weather"):
        run.apply_edit(edit_path)
    assert read_content(run_folder)["split"]["seed"] is None
    assert list(run_folder.parent.glob("causal-graph-*.json")) == []


def test_apply_edit_refuses_an_edit_from_a_changed_run_file_naming_the_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=())])
    run, run_folder = started_run(tmp_path)
    base = read_content(run_folder)
    edit_run_file(run_folder, lambda content: content["objective"].update(notes="by hand"))
    edit_path = saved_edit(run_folder, lambda content: content["split"].update(seed=7),
                           base=base)
    with pytest.raises(Refused, match="run-explore-look-1"):
        run.apply_edit(edit_path)
    assert read_content(run_folder)["objective"]["notes"] == "by hand"


# --- The Workflows the runner reads, and the words it writes ----------------------------------


def test_every_section_a_workflow_s_step_or_report_reads_is_a_run_file_section() -> None:
    for workflow in workflows.WORKFLOWS.values():
        for step in workflow.steps:
            sections = {read.partition(".")[0] for read in step.reads}
            assert sections <= set(run_file.SECTIONS), step.title
        sections = {read.partition(".")[0] for read in workflow.report_reads}
        assert sections <= set(run_file.SECTIONS), workflow.name


def test_a_change_to_the_models_settings_runs_explore_again_from_its_models_step(
        tmp_path: Path) -> None:
    eh.new_study(tmp_path)
    before = run_module.step_fingerprints_of(tmp_path, run_file.starting_run_file("explore"))
    chosen = run_file.starting_run_file("explore")
    chosen["suite"]["settings"] = {"lasso": {"penalty": 1.0}}
    chosen["suite"]["leaderboard"] = 20
    chosen["columns"]["fills"] = {"price": "median"}
    after = run_module.step_fingerprints_of(tmp_path, chosen)
    steps = list(before)
    first_changed = steps.index("models")
    for name in steps[:first_changed]:
        assert after[name] == before[name], name
    for name in steps[first_changed:]:
        assert after[name] != before[name], name


@pytest.mark.parametrize(("key", "models"), [("only", ["ols"]), ("add", ["knn"])])
def test_a_change_to_the_models_chosen_makes_the_run_plan_that_counts_them_again(
        tmp_path: Path, key: str, models: list[str]) -> None:
    eh.new_study(tmp_path)
    before = run_module.step_fingerprints_of(tmp_path, run_file.starting_run_file("explore"))
    chosen = run_file.starting_run_file("explore")
    chosen["suite"][key] = models
    after = run_module.step_fingerprints_of(tmp_path, chosen)
    assert after["run_plan_proposal"] != before["run_plan_proposal"]


def test_a_describe_run_starts_with_no_target_and_asks_for_its_clean_dataset(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # A describe run on its Clean dataset, to its Report, is test_steps_describe.py's.
    study = eh.new_study(tmp_path)
    run = study.new_run("describe", "first-look")
    run_folder = tmp_path / "run-describe-first-look-1"
    notebook = (run_folder / "run-describe-first-look-1.ipynb").read_text(encoding="utf-8")
    for step in workflows.WORKFLOWS["describe"].steps:
        assert json.dumps(step.title)[1:-1] in notebook
    with pytest.raises(Refused, match="describes one Clean dataset"):
        run.go()
    steps = workflows.WORKFLOWS["describe"].steps
    assert f"Step 1 of {len(steps)}: {steps[0].title}" in capsys.readouterr().out


def test_a_step_sees_only_the_keys_it_reads_of_a_section(tmp_path: Path) -> None:
    content = run_file.starting_run_file("explore")
    content["suite"]["only"] = ["ols"]
    step = next(step for step in workflows.EXPLORE.steps
                if step.function.__name__ == "distributions")
    assert workflows.run_file_sections(step.reads, content)["suite"] == {"add": []}


def test_the_runner_s_messages_pass_the_banned_wording_check() -> None:
    source = (Path(eh.__file__).parent / "run.py").read_text(encoding="utf-8")
    texts = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.JoinedStr):
            texts.append("".join(part.value if isinstance(part, ast.Constant) else "X"
                                 for part in node.values))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            texts.append(node.value)
    for text in texts:
        assert wording.banned_phrases_in(text, is_effects=False,
                                         inside_conditional=False) == [], text


def test_a_decided_run_plan_s_warnings_reach_the_report_s_test_ledger(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[StepInputs] = []

    def report(inputs: StepInputs) -> ReportPlan:
        given.append(inputs)
        return ReportPlan(context="", opening=REPORT_TEXT)

    plan = proposal("run-plan", "run_plan_proposal", warn=["site east has 40 rows."])
    run_plan_workflow(monkeypatch, Calls(), plan)
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", dataclasses.replace(
        workflows.WORKFLOWS["explore"], report=report))
    run, _ = started_run(tmp_path)
    run.go()
    run.accept_all()
    with pytest.raises(Refused, match="needs a reason"):
        run.decide("run-plan", "accept")
    run.decide("run-plan", "accept", reason="east is still worth seeing")
    run.go()
    notes = [entry.note for entry in given[0].earlier["run_record"].ledger_entries]
    assert notes == ["site east has 40 rows. Decision: accept, because east is still worth "
                     "seeing"]


# --- The runner's own record, written the one way ---------------------------------------------


def test_the_progress_writes_its_seconds_and_memory_as_every_number_a_person_reads(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:

    def slow_call(call: Callable[[], StepResult]) -> tuple[StepResult, float, float]:
        """The step's result, as if it took 1,234.56 seconds and 2,048.3 MiB at its peak."""
        return call(), 1234.56, 2048.3

    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=("objective",))])
    monkeypatch.setattr(run_module, "_measured_call", slow_call)
    run, _ = started_run(tmp_path, [TARGETS[0]])
    capsys.readouterr()
    run.go()
    assert "revenue: done in 1,235 s, Python's memory peak 2,048 MiB" in capsys.readouterr().out


def test_the_runner_s_record_is_json_written_the_one_way(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, [Step(function=stub_step("look", Calls()), title="Look",
                                    reads=("objective",))])
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    run.go()
    text = (run_folder / "run-record.json").read_text(encoding="utf-8")
    assert text == json.dumps(json.loads(text), ensure_ascii=False, indent=1)


def test_a_run_s_folder_is_a_record_in_the_one_spelling() -> None:
    assert RunFolder.__dataclass_params__.frozen
    assert all(field.kw_only for field in dataclasses.fields(RunFolder))


def test_run_model_on_a_run_that_fitted_no_model_is_refused_saying_so(tmp_path: Path) -> None:
    run, _ = started_run(tmp_path)
    with pytest.raises(Refused, match="revenue") as refused:
        run.model("revenue", "ols")
    assert "isn't built yet" not in str(refused.value)


# --- Saving each model a step hands the runner ------------------------------------------------

# How many floats each saved stub model holds: 8 MiB of them.
STUB_MODEL_FLOATS = 2**20


def stub_models(target: str, count: int) -> list[ModelToWrite]:
    """`count` stub fitted models of `target`, each holding STUB_MODEL_FLOATS floats, as a
    models step hands them to the runner to save."""
    return [ModelToWrite(target=target, fit=suite_models.FittedModel(
        name=f"model_{number} (full)", row=f"model_{number}", predictor_set="full",
        predictors=["staff"], sample=None, rows_used=10,
        estimator=np.full(STUB_MODEL_FLOATS, float(number))))
        for number in range(count)]


def put_models_step(monkeypatch: pytest.MonkeyPatch, count: int) -> None:
    """Put in place one models step whose piece hands the runner `count` stub models of
    revenue to save, made before the run."""
    models = stub_models("revenue", count)

    def handing(inputs: StepInputs) -> StepResult:
        return StepResult(study_items=list(models))

    put_in_place(monkeypatch, [Step(function=stub_step("models", Calls(), handing),
                                    title="Fit the models", reads=("objective",))])


def test_the_runner_saves_each_model_a_step_hands_it_with_its_hash(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_models_step(monkeypatch, 2)
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    run.go()
    models = run_folder / "models"
    recorded = json.loads((models / "models.json").read_text(encoding="utf-8"))
    assert sorted(recorded) == ["revenue/model_0-full.pkl", "revenue/model_1-full.pkl"]
    for path, sha256 in recorded.items():
        assert hashlib.sha256((models / path).read_bytes()).hexdigest() == sha256, path
    packet = run_folder / "packet"
    assert not list(packet.rglob("*.pkl"))


def test_a_rerun_s_models_replace_the_target_s_old_files_in_the_models_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_models_step(monkeypatch, 1)
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    models = run_folder / "models"
    (models / "revenue").mkdir(parents=True)
    (models / "revenue" / "ols (searched 3)-full.pkl").write_bytes(b"an earlier sitting's fit")
    (models / "models.json").write_text(
        json.dumps({"revenue/ols (searched 3)-full.pkl": "0" * 64}), encoding="utf-8")
    run.go()
    recorded = json.loads((models / "models.json").read_text(encoding="utf-8"))
    saved = sorted(path.relative_to(models).as_posix() for path in models.rglob("*.pkl"))
    assert saved == sorted(recorded) == ["revenue/model_0-full.pkl"]


def test_a_rerun_deletes_the_weights_of_each_model_it_drops(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_models_step(monkeypatch, 1)
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    models = run_folder / "models"
    (models / "revenue").mkdir(parents=True)
    dropped = [models / "revenue" / f"knn (searched 3)-full{ending}"
               for ending in (".pkl", ".npz", ".json")]
    for file in dropped:
        file.write_bytes(b"an earlier sitting's fit")
    (models / "models.json").write_text(
        json.dumps({"revenue/knn (searched 3)-full.pkl": "0" * 64}), encoding="utf-8")
    run.go()
    assert not [file.name for file in dropped if file.exists()]


def test_the_runner_releases_each_fit_before_saving_or_fitting_another(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    last_written: weakref.ReferenceType[suite_models.FittedModel] | None = None
    original_write = run_module.write_model_file

    def model_pieces(inputs: StepInputs, saved: steps_explore_model_rows.FitCheckpoints
                     ) -> Iterator[tuple[str, StepResult]]:
        for target_entry in inputs.run_file["objective"]["targets"]:
            assert last_written is None or last_written() is None
            target = target_entry["target"]
            yield target, StepResult(study_items=stub_models(target, 2))

    def write(path: Path, fit: suite_models.FittedModel) -> str:
        nonlocal last_written
        assert last_written is None or last_written() is None
        last_written = weakref.ref(fit)
        return original_write(path, fit)

    monkeypatch.setattr(run_module, "_model_results_of", model_pieces)
    monkeypatch.setattr(run_module, "write_model_file", write)
    step = Step(function=steps_explore_models.models, title="Fit the models",
                reads=("objective",), decision=True)
    put_in_place(monkeypatch, [step])
    run, run_folder = started_run(tmp_path, TARGETS)
    run.go()
    index = run_folder / "models" / "models.json"
    assert len(json.loads(index.read_text(encoding="utf-8"))) == 4


@pytest.mark.scaling
def test_saving_the_models_holds_memory_flat_as_the_models_double(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:

    def job_at(count: int) -> Callable[[], object]:
        put_models_step(monkeypatch, count)
        run, _ = started_run(new_folder_in(tmp_path) / f"{count}-models", [TARGETS[0]])
        return run.go

    check_peak_flat(job_at, (4, 8))


# --- Graph requests: the Report rebuilt with no step run --------------------------------------

BOX_ID = "graph:box-minutes-by-site"
SUMMARY_NOTE = "eda.summary"


def shell_report(inputs: StepInputs) -> ReportPlan:
    """Exercise requested graphs with real publication and small synthetic Topics."""
    links = report.links_of(inputs, [])
    graphs, notices, seconds = requested_graphs(inputs, links)
    return ReportPlan(context="", links=links, graphs=graphs, graph_seconds=seconds,
                      opening=notices, lineage=[], css=charts_distributions.CSS)


def graph_sections(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = [Section(key="summary", label="Summary", finding="<p>Orders</p>")]
    if inputs.run_file.get("graphs"):
        sections.append(Section(key="requests", label="Requests", finding="<p>Orders</p>"))
    return sections


def graphs_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, calls: Calls
               ) -> tuple[Run, Path]:
    """A new run of one stub step whose Report, built in the shell, reads the Run file's
    `graphs`, its Run file naming a synthetic Clean dataset in its Study."""
    workflow = Workflow(name="explore", start_materials=("synthetic data",),
                        end_goal="a Report built in the shell",
                        steps=(Step(function=stub_step("per_target", calls),
                                    title="Look at each Target", reads=("objective",)),),
                        report=shell_report,
                        topics=(Contribution(key="eda", required=(), renderer=graph_sections),),
                        report_reads=("objective", "inputs", "graphs", "decisions"))
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", workflow)
    run, run_folder = started_run(tmp_path)
    write_orders_clean_dataset(run_folder.parent, 800)
    edit_run_file(run_folder, lambda content: content["inputs"].update(clean_datasets=[CLEAN]))
    return run, run_folder


def set_graphs(run_folder: Path, graphs: list[dict[str, object]]) -> None:
    edit_run_file(run_folder, lambda content: content.update(graphs=graphs))


def report_html(run_folder: Path) -> str:
    return report_checks.published_text(run_folder)


def test_adding_a_request_to_a_finished_run_reruns_no_step_and_the_report_shows_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = Calls()
    run, run_folder = graphs_run(tmp_path, monkeypatch, calls)
    run.go()
    called = calls.steps_called()
    assert f"<b>{BOX_ID}</b>" not in report_html(run_folder)
    set_graphs(run_folder, [graph_request("box", "minutes", "site")])
    capsys.readouterr()
    run.go()
    assert calls.steps_called() == called
    assert "Report rebuilt; no step ran." in capsys.readouterr().out
    assert f"<b>{BOX_ID}</b>" in report_html(run_folder)
    assert (run_folder / "packet" / "graph" / "box-minutes-by-site.svg").is_file()


def _curve_clean_columns(folder: Path, target: str, *, with_network: bool, yes_no: bool
                         ) -> tuple[Path, dict[str, pd.Series]]:
    """Write the alternate Clean dataset only when the curve needs its extra columns."""
    clean = folder.parent / CLEAN
    run_file.write_run_file(run_file.starting_run_file("prepare"), clean / "run.json")
    lineage.write_lineage(clean, [], [])
    columns = clean_dataset.open_clean_dataset(clean)
    if with_network or yes_no:
        part = columns.pop(suite_models.PART_COLUMN)
        columns.pop("row_id")
        staff = pd.Series(np.random.default_rng(613).normal(3, 1, len(part)))
        columns["staff"] = staff.mask((part == "validation") & (columns["distance_km"] > 9))
        if yes_no:
            columns[target] = columns["minutes"] > 20
        clean = clean.with_name("clean-orders-4")
        clean_dataset.write_clean_dataset(
            clean, cache_folder=folder.parent / "cache-orders", cached_columns=["row_id"],
            new_columns=columns, part=part, lineage={}, profile={"rows": len(part)},
            run_file=clean.with_name(CLEAN) / "run.json")
        lineage.write_lineage(clean, [], [])
        columns = clean_dataset.open_clean_dataset(clean)
        edit_run_file(folder, lambda content: content["inputs"].update(
            clean_datasets=[clean.name]))
    if with_network:
        nodes = [
            graph.Node(name=name, datasets=[
                graph.AttachedDataset(dataset=clean.name, columns=names)])
            for name, names in (
                ("Routing", ["distance_km", "staff"]), ("Delivery", [target]))]
        graph.write_causal_graph(graph.CausalGraph(
            version="causal-graph-1", nodes=nodes, edges=[("Routing", "Delivery")]),
            folder.parent)
    return clean, columns


def finished_model_curve_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, calls: Calls, *,
                             with_network: bool = False, yes_no: bool = False,
                             ) -> tuple[Run, Path]:
    """Save real full and pruned fits after reading a synthetic Clean dataset."""
    run, folder = graphs_run(tmp_path, monkeypatch, calls)
    predictors = ["distance_km", "site"]
    target = "late" if yes_no else "minutes"
    kind = "boolean" if yes_no else "numeric"
    fit_family = suite_models.fit_logit if yes_no else suite_models.fit_ols
    edit_run_file(folder, lambda content: content["objective"].update(
        targets=[{"target": target, "predictors": predictors, "notes": ""}]))
    clean, columns = _curve_clean_columns(folder, target, with_network=with_network,
                                           yes_no=yes_no)

    def fit_and_draw(inputs: StepInputs) -> StepResult:
        sets = {"full": predictors, "pruned": ["distance_km"]}
        rows = suite_models.model_rows_of(columns, target, kind, sets,
                                         seed=steps_explore.SEED, level=0.95)
        drawn_for = charts_distributions.DrawnFor(
            run=folder.name, datasets=[clean.name], made_by="models", units={}, level=0.95)
        setup = {"predictor_sets": sets, "settings": {}, "fills": {}}
        fits = suite_models.ModelFits(fits=[fit_family(rows, name) for name in sets],
                                     warnings=[])
        if with_network:
            profile = steps_explore._profile_of(inputs.earlier, target)
            network = steps_explore_model_rows._named_network_of(
                folder.parent, profile, ["bayesian_network"], None, 0.95, {})
            rows, fits = steps_explore_model_rows._with_network_fit(rows, fits, network)
            assert rows.graph_rows is not None and network.version
            setup["causal_graph"] = network.version
        result = StepResult(artifacts=[steps_explore_models._model_setup_artifact(rows, setup)])
        for fit in fits.fits:
            fitted_rows = rows if fit.row != "bayesian_network" else rows.graph_rows
            assert fitted_rows is not None
            curve = understanding.model_curve_of(fit, fitted_rows, "distance_km")
            name = fit.row if fit.row == "bayesian_network" else fit.predictor_set
            drawn = int((fitted_rows.part == suite_models.VALIDATION).sum())
            chart = charts_models.model_curve_chart(
                curve, target, f"graph:default-curve-{name}", drawn_for=drawn_for,
                rows_drawn=drawn, rows_left_out=0, yes_no=yes_no)
            card = model_cards.model_card_of(fit, fitted_rows)
            result.artifacts.extend([card, chart.artifact])
            result.study_items.append(ModelToWrite(target=target, fit=fit, rows=rows))
        return result

    workflow = workflows.WORKFLOWS["explore"]
    profile = Step(
        function=stub_step(steps_explore.STEP_TWO, calls,
                           steps_explore_dataset.clean_dataset_and_objective),
        title="Read the Clean dataset and the Objective", reads=("objective", "inputs"),
        per_target=False)
    step = Step(function=stub_step("models", calls, fit_and_draw),
                title="Fit the models", reads=("objective",))
    monkeypatch.setitem(workflows.WORKFLOWS, "explore",
                        dataclasses.replace(
                            workflow, steps=(profile, step),
                            topics=(Contribution(key="model_evaluation", required=("models",),
                                                 renderer=graph_sections),)))
    run.go()
    return run, folder


@pytest.mark.parametrize(("model", "reference"), [
    ("ols", "full"), ("bayesian_network", "bayesian_network"),
])
def test_model_curve_replays_validation_with_missing_graph_parents(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, model: str, reference: str) -> None:
    calls = Calls()
    run, folder = finished_model_curve_run(tmp_path, monkeypatch, calls, with_network=True)
    called = list(calls.steps_called())
    request = graph_request("model_curve", "minutes", "distance_km", parts=["validation"])
    set_graphs(folder, [request | {"model": model}])

    def no_network_refit(*_args: object, **_kwargs: object) -> None:
        pytest.fail("A Graph request fitted the Bayesian network again.")

    monkeypatch.setattr(bayesian_network, "fit_network", no_network_refit)
    run.go()

    assert calls.steps_called() == called
    graphs = folder / "packet" / "graph"
    default = (graphs / f"default-curve-{reference}.csv").read_text(encoding="utf-8")
    (requested,) = graphs.glob("model_curve-*.csv")
    assert float(default.splitlines()[-1].split(",")[0]) < 9
    assert requested.read_text(encoding="utf-8") == default
    assert report_checks.problems_in_report(folder / "overview.html", is_effects=False) == []


def test_a_requested_curve_for_a_yes_no_target_labels_the_probability(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, folder = finished_model_curve_run(tmp_path, monkeypatch, Calls(), yes_no=True)
    request = graph_request("model_curve", "late", "distance_km", parts=["validation"])
    set_graphs(folder, [request | {"model": "logit"}])

    run.go()

    (svg,) = (folder / "packet" / "graph").glob("model_curve-*.svg")
    assert "Predicted chance of late being yes" in svg.read_text(encoding="utf-8")
    assert report_checks.problems_in_report(folder / "overview.html", is_effects=False) == []


@pytest.mark.parametrize(("model", "set_name"), [("ols", "full"), ("ols (pruned)", "pruned")])
def test_a_model_curve_request_draws_the_saved_models_curve_without_running_a_step(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        model: str, set_name: str,
) -> None:
    calls = Calls()
    run, folder = finished_model_curve_run(tmp_path, monkeypatch, calls)
    called = list(calls.steps_called())
    graph_files = folder / "packet" / "graph"
    ordinary = (graph_files / f"default-curve-{set_name}.svg").read_text(encoding="utf-8")
    request = graph_request("model_curve", "minutes", "distance_km", parts=["validation"])
    set_graphs(folder, [request | {"model": model}])
    capsys.readouterr()

    run.go()

    assert calls.steps_called() == called
    assert "Report rebuilt; no step ran." in capsys.readouterr().out
    (requested,) = graph_files.glob("model_curve-*.svg")
    rebuilt = report_checks.topic_path(folder, "model_evaluation").read_text(encoding="utf-8")
    assert requested.stem in rebuilt
    assert f"ols-{set_name}" in requested.stem
    assert rebuilt.count(".model-chart .curve{") == 1
    assert take_away_of(folder)[1]["fitted_models"] == {
        "minutes": ["ols (full)", "ols (pruned)"]}
    polylines = r'<polyline class="(?:curve|individual)" points="[^"]+"'
    expected = re.findall(polylines, ordinary)
    assert len(expected) == 51
    assert re.findall(polylines, requested.read_text(encoding="utf-8")) == expected
    other_set = "pruned" if set_name == "full" else "full"
    other = (graph_files / f"default-curve-{other_set}.svg").read_text(encoding="utf-8")
    assert re.findall(polylines, other) != expected


@pytest.mark.parametrize(("model", "predictor", "kind_that_fits", "reason"), [
    ("gradient_boosting", "distance_km", "binned_scatter", "The saved fits are"),
    ("ols", "channel", "box", "does not use 'channel'"),
])
def test_a_misfit_model_curve_request_names_the_graph_kinds_that_fit(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, model: str, predictor: str,
        kind_that_fits: str, reason: str,
) -> None:
    calls = Calls()
    run, folder = finished_model_curve_run(tmp_path, monkeypatch, calls)
    called = list(calls.steps_called())
    request = graph_request("model_curve", "minutes", predictor, parts=["validation"])
    set_graphs(folder, [request | {"model": model}])

    run.go()

    text = html.unescape(report_html(folder)).split("The rest of this Report stands.", 1)[1]
    assert predictor in text
    assert model in text
    assert kind_that_fits in text
    assert reason in text
    assert calls.steps_called() == called


def test_go_refuses_a_request_the_data_can_t_draw_before_any_step_runs(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run, run_folder = graphs_run(tmp_path, monkeypatch, calls)
    set_graphs(run_folder, [graph_request("box", "minutes", "site"),
                            graph_request("box", "delivery_minutes", "site")])
    with pytest.raises(Refused, match="delivery_minutes"):
        run.go()
    assert calls.steps_called() == []
    assert not (run_folder / "overview.html").exists()


def test_go_refuses_every_bad_request_at_once(tmp_path: Path,
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    set_graphs(run_folder, [graph_request("histogram", "site"),
                            graph_request("box", "delivery_minutes", "site")])
    with pytest.raises(Refused) as refused:
        run.go()
    assert "graphs item 1" in str(refused.value)
    assert "delivery_minutes" in str(refused.value)


def test_a_go_that_runs_a_step_prints_no_rebuilt_line(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    set_graphs(run_folder, [graph_request("box", "minutes", "site")])
    capsys.readouterr()
    run.go()
    printed = capsys.readouterr().out
    assert "Report rebuilt" not in printed
    assert f"<b>{BOX_ID}</b>" in report_html(run_folder)


def test_moving_a_request_in_the_list_keeps_its_id(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run, run_folder = graphs_run(tmp_path, monkeypatch, calls)
    box = graph_request("box", "minutes", "site")
    histogram = graph_request("histogram", "distance_km")
    set_graphs(run_folder, [box, histogram])
    run.go()
    first = report_html(run_folder)
    set_graphs(run_folder, [histogram, box])
    run.go()
    moved = report_html(run_folder)
    for artifact_id in (BOX_ID, "graph:histogram-distance_km"):
        assert f"<b>{artifact_id}</b>" in first
        assert f"<b>{artifact_id}</b>" in moved
    assert moved.index(f"<b>{BOX_ID}</b>") > moved.index("<b>graph:histogram-distance_km</b>")
    assert calls.steps_called() == ["per_target", "per_target"]


def test_a_duplicate_request_warns_and_the_report_draws_it_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    set_graphs(run_folder, [graph_request("box", "minutes", "site"),
                            graph_request("box", "minutes", "site",
                                          parts=["validation", "training"])])
    capsys.readouterr()
    run.go()
    assert "Warning: graphs: items 1 and 2 ask for the same graph" in capsys.readouterr().out
    assert report_html(run_folder).count(f"<b>{BOX_ID}</b>") == 1


# --- Analyst notes: notes.md, and the Report rebuilt with them --------------------------------

NOTE = "The van at the south site was off the road for 14 days in March."


def notes_text(run_folder: Path) -> str:
    return (run_folder / notes.NOTES_FILE).read_text(encoding="utf-8")


def note_headings(text: str) -> list[str]:
    """The ids `text`'s `## ` headings name, in order."""
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def write_note(run_folder: Path, section_id: str, note: str) -> None:
    """Write `note` under `section_id`'s heading in the run's notes.md, as a person would in a
    text editor, adding the heading where it has none."""
    text = notes_text(run_folder)
    heading = f"## {section_id}\n"
    if heading not in text:
        text = f"{text}\n{heading}\n"
    (run_folder / notes.NOTES_FILE).write_text(text.replace(heading, f"{heading}{note}\n", 1),
                                               encoding="utf-8", newline="\n")


def report_section_ids(run_folder: Path) -> list[str]:
    """Section identities as published on the EDA page."""
    page = report_checks.topic_path(run_folder, "eda").read_text(encoding="utf-8")
    return [f"eda.{key}" for key in re.findall(r'<section id="([^"]+)"', page)]


def test_go_writes_notes_md_the_first_time_with_a_heading_per_report_section(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    run.go()
    ids = report_section_ids(run_folder)
    assert SUMMARY_NOTE in ids
    assert note_headings(notes_text(run_folder)) == ids
    assert notes.read_notes(run_folder / notes.NOTES_FILE) == {}


def test_a_note_shows_under_its_section_after_go_with_no_step_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = Calls()
    run, run_folder = graphs_run(tmp_path, monkeypatch, calls)
    run.go()
    called = calls.steps_called()
    write_note(run_folder, SUMMARY_NOTE, NOTE)
    capsys.readouterr()
    run.go()
    assert calls.steps_called() == called
    assert "Report rebuilt; no step ran." in capsys.readouterr().out
    summary = re.search(r'<section id="summary">.*?</section>',
                        report_html(run_folder), re.DOTALL)
    assert summary is not None
    assert 'class="analyst-note"' in summary.group() and NOTE in summary.group()


def test_a_later_run_that_adds_a_section_adds_its_heading_and_keeps_the_note(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    run.go()
    write_note(run_folder, SUMMARY_NOTE, NOTE)
    written = notes_text(run_folder)
    assert "eda.requests" not in note_headings(written)
    set_graphs(run_folder, [graph_request("box", "minutes", "site")])
    run.go()
    text = notes_text(run_folder)
    assert "eda.requests" in report_section_ids(run_folder)
    assert note_headings(text).count("eda.requests") == 1
    assert f"## {SUMMARY_NOTE}\n{NOTE}\n" in text
    assert set(note_headings(written)) <= set(note_headings(text))
    assert notes.read_notes(run_folder / notes.NOTES_FILE) == {SUMMARY_NOTE: NOTE}
    assert NOTE in report_html(run_folder)


def test_a_note_on_a_graph_request_shows_until_the_request_is_taken_out(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    set_graphs(run_folder, [graph_request("box", "minutes", "site")])
    run.go()
    write_note(run_folder, BOX_ID, NOTE)
    run.go()
    assert NOTE in report_html(run_folder)
    set_graphs(run_folder, [graph_request("histogram", "distance_km")])
    run.go()
    assert NOTE not in report_html(run_folder)
    assert notes.read_notes(run_folder / notes.NOTES_FILE) == {BOX_ID: NOTE}


def test_the_notes_travel_in_the_data_packet(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    run.go()
    write_note(run_folder, SUMMARY_NOTE, NOTE)
    run.go()
    carried = report_checks.publication_folder(run_folder) / "packet" / notes.NOTES_FILE
    assert carried.is_file()
    assert notes.read_notes(carried) == {SUMMARY_NOTE: NOTE}


def test_the_report_is_handed_the_notes_whatever_sections_its_workflow_reads(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    handed: list[dict[str, object]] = []

    def noting_report(inputs: StepInputs) -> ReportPlan:
        handed.append(dict(inputs.run_file))
        return shell_report(inputs)

    run, run_folder = graphs_run(tmp_path, monkeypatch, Calls())
    workflow = dataclasses.replace(workflows.WORKFLOWS["explore"], report=noting_report)
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", workflow)
    run.go()
    write_note(run_folder, SUMMARY_NOTE, NOTE)
    run.go()
    assert handed[-1][report.NOTES_SECTION] == {SUMMARY_NOTE: NOTE}



def publication_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, workflow: str,
                    calls: Calls, rendered: list[str], faults: list[str], *,
                    shared_graph: bool = False) -> tuple[Run, Path]:
    """Two Topics share a step. The wider analysis also shows a held-out preview."""
    wide = "full" if workflow == "explore" else "whole_population"

    def wider(content: dict[str, object]) -> bool:
        return content["analysis"][workflow] == wide

    def measure(inputs: StepInputs) -> StepResult:
        rows = {"counts": 3, "preview": 2} if wider(inputs.run_file) else {"counts": 1}
        if "recount" in faults:
            rows["counts"] = 4
        return StepResult(artifacts=[
            ArtifactData(id=f"table:{key}", kind="table", title=key, caption="Orders",
                         n=count, data=pd.DataFrame({"orders": [count]}))
            for key, count in rows.items()])

    def plan(inputs: StepInputs) -> report.ReportPlan:
        previews = (scope(),) if wider(inputs.run_file) else ()
        graphs = (distribution(),) if shared_graph else ()
        return report.ReportPlan(
            context="<p>Order counts</p>", previews=previews,
            graphs=graphs, extra_topics={r.artifact_id: ("data_quality",) for r, _ in graphs},
            findings=(WrittenFinding(topic="eda", text="Order totals",
                                     evidence="table:counts"),))

    def distributions(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
        rendered.append("eda")
        if "render" in faults:
            raise RuntimeError("Cannot draw orders")
        if "empty" in faults:
            return []
        destinations = {("anchor",): "data_quality.html#absent",
                        ("overview",): "overview.html",
                        ("missing",): "packet/table/preview.csv"}
        destination = destinations.get(tuple(faults), "packet/table/counts.csv")
        count = inputs.earlier["measure"].artifacts[0].n
        body = f'<a href="{destination}">Orders</a><p>Counted {count} orders</p>'
        if wider(inputs.run_file):
            body += '<a href="packet/table/preview.csv">Held-out preview</a>'
        return [Section(key="distributions", label="Distribution", finding=body)]

    def checks(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
        rendered.append("quality")
        return [Section(key="source_checks", label="Source", finding="<p>Orders</p>")]

    step = Step(function=stub_step("measure", calls, measure), title="Count orders",
                reads=("inputs",))
    topics = (Contribution(key="eda", required=("measure",), renderer=distributions),
              Contribution(key="data_quality", required=("measure",), renderer=checks))
    definition = Workflow(name=workflow, start_materials=("Orders",), end_goal="Counts",
                          steps=(step,), report=plan, report_reads=("objective", "inputs"),
                          topics=topics)
    monkeypatch.setitem(workflows.WORKFLOWS, workflow, definition)
    study = eh.new_study(tmp_path)
    run = study.new_run(workflow, "orders")
    folder = tmp_path / f"run-{workflow}-orders-1"
    edit_run_file(folder, lambda content: content["analysis"].update({workflow: wide}))
    return run, folder


def published_orders(folder: Path, count: int) -> Path:
    """Follow both overview routes. The same evidence must open from the Topic."""
    overview = (folder / "overview.html").read_text(encoding="utf-8")
    links = re.findall(r'href="([^"]+)"', overview)
    topic, = {folder / link for link in links if link.endswith("/eda.html")}
    packet = topic.parent / "packet"
    counts = packet / "table/counts.csv"
    assert counts.relative_to(folder).as_posix() in links
    assert 'href="packet/table/counts.csv"' in topic.read_text(encoding="utf-8")
    assert counts.read_text(encoding="utf-8").splitlines() == ["orders", str(count)]
    assert (topic.parent / "data_quality.html").is_file()
    return topic


@pytest.mark.parametrize("selection", [None, ["eda"], []])
def test_export_topics_uses_the_run_file_selection_without_rerunning_steps(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, selection: list[str] | None) -> None:
    calls = Calls()
    run, folder = publication_run(tmp_path, monkeypatch, "explore", calls, [], [])
    run.go()
    published_orders(folder, 3)
    edit_run_file(folder, lambda content: content["report"].update(export_topics=selection))
    destination = tmp_path / "share"
    if selection == []:
        with pytest.raises(Refused, match="(?i)topic"):
            run.export_topics(destination)
        assert not destination.exists()
    else:
        entry = run.export_topics(destination)
        assert entry == destination / "overview.html"
        overview = entry.read_text(encoding="utf-8")
        assert "/eda.html" in overview
        assert ("/data_quality.html" in overview) == (selection is None)
        assert bool(list(destination.rglob("data_quality.html"))) == (selection is None)
    assert calls.steps_called() == ["measure"]
    published_orders(folder, 3)


def test_go_protects_historical_reports_even_for_a_new_workflow(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run, folder = graphs_run(tmp_path, monkeypatch, calls)
    historical = folder / "report.html"
    historical.write_bytes(b"Earlier findings")
    with pytest.raises(Refused, match="rebuild_report"):
        run.go()
    assert historical.read_bytes() == b"Earlier findings"
    assert not (folder / "overview.html").exists()
    assert not calls.steps_called()


def test_publication_retries_with_changed_evidence_under_the_same_settings(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    faults = []
    run, folder = publication_run(tmp_path, monkeypatch, "explore", calls, [], faults)
    run.go()
    published_orders(folder, 3)
    (folder / "checkpoints/measure.json").unlink()
    faults.extend(["recount", "render"])
    with pytest.raises(RuntimeError, match="Cannot draw orders"):
        run.go()
    published_orders(folder, 3)
    faults.clear()
    run.go()
    current = published_orders(folder, 4)
    assert "Counted 4 orders" in current.read_text(encoding="utf-8")
    assert calls.steps_called() == ["measure", "measure"]


def test_publication_reuses_a_retained_topic_when_only_selection_changes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rendered = []
    run, folder = publication_run(tmp_path, monkeypatch, "explore", Calls(), rendered, [])
    run.go()
    published_orders(folder, 3)
    rendered.clear()
    edit_run_file(folder, lambda content: content["report"].update(topics=["eda"]))
    run.go()
    overview = (folder / "overview.html").read_text(encoding="utf-8")
    assert "/eda.html" in overview
    assert "/data_quality.html" not in overview
    assert rendered == []


def test_publication_keeps_a_shared_graph_when_its_primary_topic_is_excluded(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, folder = publication_run(tmp_path, monkeypatch, "explore", Calls(), [], [],
                                  shared_graph=True)
    edit_run_file(folder, lambda content: content["report"].update(topics=["data_quality"]))
    run.go()
    overview = (folder / "overview.html").read_text(encoding="utf-8")
    gallery, = re.findall(r'href="([^"]+/gallery.html)"', overview)
    index = (folder / gallery).read_text(encoding="utf-8")
    assert 'href="eda.html#' not in index
    anchor, = re.findall(r'href="data_quality.html#([^"]+)"', index)
    page = (folder / gallery).with_name("data_quality.html")
    assert f'id="{anchor}"' in page.read_text(encoding="utf-8")


def test_publication_rebuilds_only_the_annotated_topic_from_checkpoints(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    rendered = []
    run, folder = publication_run(tmp_path, monkeypatch, "explore", calls, rendered, [])
    run.go()
    published_orders(folder, 3)
    assert not (folder / "report.html").exists()
    assert "eda.distributions" in note_headings(notes_text(folder))
    write_note(folder, "eda.distributions", "Investigate <orders>")
    rendered.clear()
    run.go()
    topic = published_orders(folder, 3)
    assert "Investigate &lt;orders&gt;" in topic.read_text(encoding="utf-8")
    assert (topic.parent / "packet/notes.md").read_text(encoding="utf-8") == notes_text(folder)
    assert calls.steps_called() == ["measure"]
    assert rendered == ["eda"]


@pytest.mark.parametrize(("workflow", "narrow", "fault"), [
    ("explore", "eda", "anchor"),
    ("explore", "eda", "overview"),
    ("explore", "eda", "missing"),
    ("describe", "training", "empty"),
    ("describe", "training", "render"),
    ("explore", "eda", "interrupt"),
])
def test_publication_preserves_the_last_complete_packet_until_the_switch(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, workflow: str, narrow: str,
        fault: str) -> None:
    faults = []
    run, folder = publication_run(tmp_path, monkeypatch, workflow, Calls(), [], faults)
    run.go()
    old = published_orders(folder, 3)
    entry = folder / "overview.html"
    original = entry.read_bytes()
    previous = {file: file.read_bytes() for file in old.parent.rglob("*") if file.is_file()}
    preview = old.parent / "packet/table/preview.csv"
    assert preview in previous
    assert [item.status for item in prior_exposure(tmp_path, scope())] == ["possible"]
    edit_run_file(folder, lambda content: content["analysis"].update({workflow: narrow}))
    replace = os.replace

    def interrupt(source: Path, destination: Path) -> None:
        if Path(destination) == entry:
            raise KeyboardInterrupt
        replace(source, destination)

    with monkeypatch.context() as patch:
        faults.append(fault)
        expected = (ValueError, Refused)
        if fault == "interrupt":
            patch.setattr(os, "replace", interrupt)
            expected = KeyboardInterrupt
        elif fault == "render":
            expected = RuntimeError
        with pytest.raises(expected):
            run.go()

    assert entry.read_bytes() == original
    assert published_orders(folder, 3) == old
    for file, data in previous.items():
        assert file.read_bytes() == data
    assert "possible" in {item.status for item in prior_exposure(tmp_path, scope())}

    faults.clear()
    run.go()
    current = published_orders(folder, 1)
    assert "Held-out preview" not in current.read_text(encoding="utf-8")
    assert not list(folder.rglob("preview.csv"))
    assert not old.exists()
    assert "possible" in {item.status for item in prior_exposure(tmp_path, scope())}


@pytest.mark.parametrize("missing_history", [False, True])
def test_publication_distinguishes_training_only_from_lost_exposure_history(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing_history: bool) -> None:
    run, folder = publication_run(tmp_path, monkeypatch, "describe", Calls(), [], [])
    edit_run_file(folder, lambda content: content["analysis"].update(describe="training"))
    if missing_history:
        (folder / "overview.html").write_text("Earlier results", encoding="utf-8")
        assert [item.status for item in prior_exposure(tmp_path, scope())] == ["unknown"]
    run.go()
    published_orders(folder, 1)
    statuses = [item.status for item in prior_exposure(tmp_path, scope())]
    assert statuses == (["unknown"] if missing_history else [])

def test_rejecting_optional_explore_work_preserves_checkpoints(tmp_path: Path) -> None:
    content = run_file.starting_run_file("explore")
    before = run_module.step_fingerprints_of(tmp_path, content)
    content["decisions"] = {
        "model:order_value:random_forest": {"answer": "reject"},
        "fill:order_value": {"answer": "reject"},
    }

    assert run_module.step_fingerprints_of(tmp_path, content) == before

    content["decisions"]["fill:order_value"]["answer"] = "accept"
    accepted = run_module.step_fingerprints_of(tmp_path, content)
    assert accepted["collinearity_and_pruning"] == before["collinearity_and_pruning"]
    assert accepted["models"] != before["models"]
    assert accepted["confirmation"] != before["confirmation"]


def test_go_s_docstring_tells_where_a_note_goes_as_the_page_shows_it() -> None:
    """Report readability build 13 (02's beginner reader, stop 3): each page lists its empty
    notes in one control, and a graph's Source line is folded, so `go`'s help names no
    placeholder box in each section and reads no id from a Source line."""
    from eda_helper.run import Run

    said = " ".join((Run.go.__doc__ or "").split())
    assert "placeholder" not in said, said
    assert "Source line" not in said, said
    assert "notes.md" in said, said


# --- The Run plan made again alone (0.5 build ticket 78) --------------------------------------

EXPLORE_STEPS = [step.function.__name__ for step in workflows.EXPLORE.steps]
BETWEEN = EXPLORE_STEPS[1:EXPLORE_STEPS.index("models")]
PLAN_AND_FROM_THE_MODELS_STEP = ["run_plan_proposal",
                                 *EXPLORE_STEPS[EXPLORE_STEPS.index("models"):]]
# A changed value of each `suite` key the Run plan reads. `add` names a model here.
PLAN_KEY_CHANGES = [("only", ["ols"]), ("add", ["knn"]), ("budget", "90 minutes"),
                    ("rounds", "off"), ("search", "off"), ("interaction_models", 1),
                    ("fit_weights", "stratum"), ("routing", "site")]
LEAVE_OUT_STAFF = "leave_out:revenue:staff"
# A run gone to its end twice scores the Confirmation part twice, and says so.
opened_twice = pytest.mark.filterwarnings(
    "ignore:The Confirmation part has now been opened:UserWarning")


def finished_explore(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, calls: Calls,
                     results: dict[str, Callable[[StepInputs], StepResult]] | None = None
                     ) -> tuple[Run, Path]:
    """An explore run of one Target gone to its end, `calls` emptied after it. Its steps are
    explore's own rows, each with a stub for its function: `results` gives what the stub of a
    step returns, where it isn't empty."""
    results = results or {}
    steps = [dataclasses.replace(step, function=stub_step(
        step.function.__name__, calls, results.get(step.function.__name__)))
        for step in workflows.EXPLORE.steps]
    monkeypatch.setitem(workflows.WORKFLOWS, "explore", dataclasses.replace(
        workflows.EXPLORE, steps=tuple(steps), report=stub_report, topics=()))
    run, run_folder = started_run(tmp_path, [TARGETS[0]])
    run.go()
    run.accept_all()
    run.go()
    assert list(dict.fromkeys(calls.steps_called())) == EXPLORE_STEPS
    calls.made.clear()
    return run, run_folder


def change_suite(run_folder: Path, key: str, value: object) -> None:
    """Change one `suite` key of the run's Run file."""
    edit_run_file(run_folder, lambda content: content["suite"].update({key: value}))


@opened_twice
@pytest.mark.parametrize(("key", "value"), PLAN_KEY_CHANGES)
def test_a_changed_run_plan_key_runs_the_run_plan_and_goes_on_from_the_models_step(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        key: str, value: object) -> None:
    calls = Calls()
    run, run_folder = finished_explore(tmp_path, monkeypatch, calls)
    change_suite(run_folder, key, value)
    capsys.readouterr()
    run.go()
    assert calls.steps_called() == PLAN_AND_FROM_THE_MODELS_STEP
    kept = [line for line in capsys.readouterr().out.splitlines()
            if line.endswith("done before, kept from its Checkpoint.")]
    assert [int(line.split()[1]) for line in kept] == [2, 3, 4, 5, 6]
    calls.made.clear()
    run.go()
    assert calls.steps_called() == [], "a run gone to its end again runs nothing"


@opened_twice
@pytest.mark.parametrize(("name", "first_step"), [
    ("control_chart:staff", "distributions"),
    ("capability:revenue:0:10", "distributions"),
    ("mahalanobis", "unusual_rows_and_drift"),
    ("one_variance:revenue:4", "predictors_against_targets"),
])
def test_a_technique_named_in_suite_add_goes_on_from_the_step_that_runs_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, first_step: str) -> None:
    # A step between reads `suite.add` for its own techniques, never for a model's name.
    calls = Calls()
    run, run_folder = finished_explore(tmp_path, monkeypatch, calls)
    change_suite(run_folder, "add", [name])
    run.go()
    assert calls.steps_called() == ["run_plan_proposal",
                                    *EXPLORE_STEPS[EXPLORE_STEPS.index(first_step):]]


def test_opening_a_run_says_the_run_plan_runs_again_and_where_the_run_goes_on(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, run_folder = finished_explore(tmp_path, monkeypatch, Calls())
    change_suite(run_folder, "only", ["ols"])
    capsys.readouterr()
    eh.open_study(run_folder.parent).open_run("look")
    lines = capsys.readouterr().out.splitlines()
    (heading,) = [line for line in lines if "run.go()" in line]
    assert "run_plan_proposal" in heading and "models" in heading
    # Each step's line: its state in the first nine characters, its name, then why.
    done = [line[9:] for line in lines if line.startswith("  done ")]
    again = [line[9:].partition(":")[0] for line in lines
             if line.startswith(("  next ", "  to do ")) and "runs again" in line]
    assert done == BETWEEN
    assert again == PLAN_AND_FROM_THE_MODELS_STEP


@pytest.mark.parametrize("changes", [
    {"only": ["ols"]}, {"budget": "20 minutes", "leaderboard": 12}])
def test_opening_a_run_names_the_run_file_keys_that_changed(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        changes: dict[str, object]) -> None:
    # 78's beginner reader, stop 3 (0.5 build ticket 66).
    _, run_folder = finished_explore(tmp_path, monkeypatch, Calls())
    for key, value in changes.items():
        change_suite(run_folder, key, value)
    capsys.readouterr()
    eh.open_study(run_folder.parent).open_run("look")
    printed = capsys.readouterr().out
    named = {key for key in ("only", "add", "search", "rounds", "budget", "leaderboard", "pin")
             if f"suite.{key}" in printed}
    assert named == set(changes)


# Each part of the Run plan's result a later step reads: its Markov blanket, by the models step,
# and the Decisions on its `leave_out:` Proposals, by the steps from the second on.


@opened_twice
def test_the_models_step_is_given_the_remade_run_plan_s_blanket(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given = []

    def plan(inputs: StepInputs) -> StepResult:
        return StepResult(artifacts=[ArtifactData(
            id="record:markov-blanket-source-revenue", kind="test result", title="Blanket",
            caption="Staff.", n=10,
            data={"selected_predictors": inputs.run_file["suite"]["only"]})])

    def fit(inputs: StepInputs) -> StepResult:
        (blanket,) = inputs.earlier["run_plan_proposal"].artifacts
        given.append(blanket.data["selected_predictors"])
        return StepResult()

    calls = Calls()
    run, run_folder = finished_explore(tmp_path, monkeypatch, calls,
                                       {"run_plan_proposal": plan, "models": fit})
    change_suite(run_folder, "only", ["ols"])
    run.go()
    assert given == [None, ["ols"]]
    assert calls.steps_called() == PLAN_AND_FROM_THE_MODELS_STEP


def test_no_step_between_reads_the_run_plan_s_result() -> None:
    folder = Path(steps_explore.__file__).parent
    readers = set()
    for path in folder.glob("steps_explore*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Constant) and node.value == "run_plan_proposal"
                    or isinstance(node, ast.alias) and node.name == "RUN_PLAN_STEP"):
                readers.add(path.stem)
    assert readers == {"steps_explore_search"}, (
        "a step before the models step that reads the Run plan's result must run again when "
        "a change to that result reaches it")


def test_the_models_step_reads_every_suite_key_the_run_plan_reads() -> None:
    steps = {step.function.__name__: step for step in workflows.EXPLORE.steps}
    plan_keys = {read for read in steps["run_plan_proposal"].reads if read.startswith("suite.")}
    assert plan_keys == {f"suite.{key}" for key, _ in PLAN_KEY_CHANGES}
    assert plan_keys <= set(steps["models"].reads)


def leaving_out_staff(why_of: Callable[[StepInputs], str]
                      ) -> Callable[[StepInputs], StepResult]:
    """A stub Run plan proposing to leave staff out, its change holding `why_of(inputs)`."""
    return lambda inputs: StepResult(proposals=[proposal(
        LEAVE_OUT_STAFF, "run_plan_proposal",
        change={"target": "revenue", "leave_out": "staff", "why": why_of(inputs)})])


@opened_twice
def test_a_remade_run_plan_that_keeps_its_proposal_keeps_its_decision_and_the_steps_between(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run, run_folder = finished_explore(tmp_path, monkeypatch, calls, {
        "run_plan_proposal": leaving_out_staff(lambda inputs: "echo")})
    change_suite(run_folder, "only", ["ols"])
    run.go()
    assert calls.steps_called() == PLAN_AND_FROM_THE_MODELS_STEP


@opened_twice
def test_a_remade_run_plan_that_changes_a_proposal_runs_the_steps_that_read_it_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run, run_folder = finished_explore(tmp_path, monkeypatch, calls, {
        "run_plan_proposal": leaving_out_staff(
            lambda inputs: json.dumps(inputs.run_file["suite"]["only"]))})
    change_suite(run_folder, "only", ["ols"])
    run.go()
    assert calls.steps_called() == ["run_plan_proposal"], "the run waits for the new Decision"
    # The same answer on the same day: the Decision reads as before, the Proposal doesn't.
    run.accept_all()
    run.go()
    assert calls.steps_called() == EXPLORE_STEPS


@opened_twice
def test_a_changed_decision_on_a_leave_out_proposal_runs_again_from_the_second_step(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    run, _ = finished_explore(tmp_path, monkeypatch, calls, {
        "run_plan_proposal": leaving_out_staff(lambda inputs: "echo")})
    run.decide(LEAVE_OUT_STAFF, "reject", reason="It is known beforehand.")
    run.go()
    assert calls.steps_called() == EXPLORE_STEPS[1:]


@pytest.mark.parametrize(("section", "key", "value"), [
    ("inputs", "clean_datasets", ["clean-orders-2"]),
    ("objective", "targets", [{"target": "revenue", "predictors": ["site"], "notes": ""}]),
    ("objective", "confidence", 0.9),
])
def test_a_changed_dataset_predictor_list_or_confidence_level_reruns_every_step(
        tmp_path: Path, section: str, key: str, value: object) -> None:
    # A changed Split is a new version of the Clean dataset, so a changed `inputs`.
    content = run_file.starting_run_file("explore")
    before = run_module.step_fingerprints_of(tmp_path, content)
    content[section][key] = value
    after = run_module.step_fingerprints_of(tmp_path, content)
    assert [name for name in after if after[name] == before[name]] == []


@opened_twice
def test_a_run_gone_on_from_the_models_step_equals_a_new_run_file_for_file(
        tmp_path: Path) -> None:
    # Imported here: those modules' own helpers import this one.
    from explore_walks import decide_warned, fewer_resamples, go_to_the_end, new_explore_run
    from test_steps_explore_drift import _shifted_explore_study

    changed, new = tmp_path / "changed", tmp_path / "new"
    runs = []
    for folder in (changed, new):
        eh.new_study(folder)
        _shifted_explore_study(folder)
        run = new_explore_run(folder, {"value": ["amount", "reading_0"]})
        edit_run_file(run._folder, lambda content: content["suite"].update(interactions=0))
        runs.append(run)
    changed_run, new_run = runs
    with fewer_resamples():
        change_suite(changed_run._folder, "only", ["ols"])
        go_to_the_end(changed_run, decide_warned)
        change_suite(changed_run._folder, "only", ["ols", "shallow_tree"])
        printed = "".join(go_to_the_end(changed_run, decide_warned))
        # The same Run file, its Decisions too, so the new run goes to its end in one go.
        run_file.write_run_file(read_content(changed_run._folder), new_run._folder / "run.json")
        go_to_the_end(new_run, decide_warned)
    assert results_by_file(changed_run._folder) == results_by_file(new_run._folder)
    for number in range(2, 7):
        (first, *_) = [line for line in printed.splitlines()
                       if line.startswith(f"Step {number} of 9: ")]
        assert first.endswith("done before, kept from its Checkpoint."), first


# What differs between two runs of one Run file: each run's own times, memory and sittings, and
# its log and the register and performance log made from it, which keep what it decided and
# tried before the Run file changed.
OWN_RECORDS = ("run-summary", "run-step-times", "confirmation-openings", "run-plan-estimate",
               "run-log", "model-register", "performance-log")


def by_identifier(text: str, identifiers: dict[str, str]) -> str:
    """`text` with each model named by its identifier in place of its number, given
    `identifiers` by the name of the model's files. The lines of a script wrap by the length of
    that name, so every space is one."""
    for name, model in identifiers.items():
        number = name.removeprefix("model-")
        text = re.sub(rf"\bmodel(-|__){number}(?!\d)", model, text)
        text = re.sub(rf'"number": {number}\b', f'"number": "{model}"', text)
        # A leaderboard holds the number after the identifier.
        text = text.replace(f",{model},{number},", f",{model},,")
        # The kept predictions name each model's column by its fit's number.
        text = re.sub(rf"\bfit-{number}(?!\d)", f"fit-{model}", text)
    return " ".join(text.split())


def results_by_file(run_folder: Path) -> dict[str, str]:
    """Each result file's hash, by its path in the run's folder: the Data packet's tables and
    tests, and the models, all but the run's own records of its time and the trace's hashes.
    A model is named by its identifier: its number counts the fits the run made before its Run
    file changed too."""
    identifiers = {name: model for model, name in file_names_in(run_folder / "packet").items()}
    found = {}
    for folder in ("packet", "models"):
        for path in sorted((run_folder / folder).rglob("*")):
            if path.is_file() and not path.stem.startswith(OWN_RECORDS):
                name = by_identifier(path.relative_to(run_folder).as_posix(), identifiers)
                content = path.read_bytes()
                if path.suffix in (".csv", ".json", ".md", ".py"):
                    content = by_identifier(content.decode("utf-8"),
                                            identifiers).encode("utf-8")
                if name == "packet/trace.json":
                    # A file that names a model by its number has a hash of its own in each
                    # run. So each hash is checked to be its file's, and the files are compared.
                    for traced, entry in json.loads(path.read_text("utf-8"))["files"].items():
                        assert entry["sha256"] == run_file.hash_of_file(
                            run_folder / "packet" / traced)
                    trace = json.loads(content)
                    trace["files"] = {traced: entry["step"]
                                      for traced, entry in trace["files"].items()
                                      if not Path(traced).stem.startswith(OWN_RECORDS)}
                    content = json.dumps(trace).encode("utf-8")
                found[name] = hashlib.sha256(content).hexdigest()
    assert found
    return found
