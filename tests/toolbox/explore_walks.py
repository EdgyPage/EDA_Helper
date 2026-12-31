"""The walks the tests read, and the helpers that walk them.

A walk is a run of a Study taken from its first `go` to its Report as a person takes it: `go`,
then `accept_all` or `decide`, then `go` again. Each walk a module-scoped fixture reads is made
once for the code that makes it and kept on disk between test sessions (`walked_runs`, keyed on
the Toolbox and the test modules that make it, which tools/test_registry.py reads), and copied
into each fixture that reads it.

The full walks are the seven Workflows run on the example Study as test_end_to_end_<workflow>.py
runs each, one walk each (`example-<workflow>`). prepare's orders (`prepared_example`) and then
explore on its Clean dataset (`explored_study`) are the README's tutorial
(`docs/main-readme.md`) followed block by block in a work folder, as a person follows it
(`follow_tutorial`), so the tutorial is the run the tests read: an edit to it walks them again.
Describe, periods, effects (with the staffing prepared and a Causal graph drawn), experiment and
forecast are each an ORDERS_RUNS run on the prepared Study (`walked_study`), stopped after its
last Checkpoint, before its first Report, and resumed (`go_after_report_interruption`). A full
walk's tree is the tutorial's work folder, its Study at PRACTICE.

The other walks: the small explore walk (`walked_example`, at a tenth of the orders fitting
SMALL_SUITE, on `prepared_small_example`), and the small effects walk on the same prepared
Study (`estimated_small_example`), for the resume and edit runs (`end_to_end.py`); the
variants of the small explore walk, each rerun from its models step (`small_walk_rerun`): the
run narrowed by suite.only (`narrowed_written`) and the run at the confidence level 0.99
(`written_at_99`), and its models step run again with more of the example's values missing
(`planted_models_of`, `report_fills_models`, kept as its Checkpoint keeps it: `kept_result`);
and the planted Markov blankets' (`planted_blanket_walked`). The steps' tests read an explore
walk's stub Report's step results (`explored_example`), the Report's tests the real Report
the runner writes from the same run's Checkpoints (`written_example`). Every walk's code is
here, so a change to it makes the walks again.

The suite's bootstraps draw RESAMPLES resamples in every walk rather than 2,000; the steps are
the real ones.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import dataclasses
import functools
import io
import json
import re
import warnings
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scipy
import sklearn
import statsmodels

import eda_helper as eh
import eda_helper.run as runner
import report_checks
from eda_helper import cache as column_cache
from eda_helper import (clean_dataset, intervals, report, report_explore,
                        report_explore_leaderboards, run_file, steps_explore,
                        steps_explore_confirmation,
                        steps_explore_dataset, steps_explore_model_rows, steps_explore_models,
                        steps_explore_segments, suite_models, workflows)
from eda_helper import example as example_data
from eda_helper.checkpoints import saved_result, write_checkpoint
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.records import StepInputs, StepResult
from eda_helper.report_history import published_generation
from eda_helper.run import RECORD_FILE, Run

import copilot_eval
import export_main
import walked_runs
from test_run_plan import prepare_run_file


# The bootstraps' resamples in every walk: enough for an interval, few enough to run fast.
RESAMPLES = 20




TARGETS = {
    "order_value": ["site", "channel", "priority", "items", "distance_km", "travel_minutes",
                    "fuel_cost", "order_date_day_of_week"],
    "late": ["site", "channel", "priority", "items", "distance_km_log"],
    "priority": ["site", "channel", "items"],
}


# The units the Run file names for a Target (0.2 ticket 19 Q16); late and priority name none.
UNITS = {"order_value": "dollars"}
# The stated costs of a decision, in dollars, by actual class and then decided class: missing a
# late order costs 400 and a false alarm 50, so a calibrated model's cheapest cutoff for
# deciding "yes" is near 50 / 450, far below 0.5; and deciding a High priority order is Low or
# Medium costs far more than the other misses, so the cost-weighted rule decides High more
# often than the most likely class does.
COSTS = {"units": "dollars",
         "late": {"no": {"no": 0, "yes": 50}, "yes": {"no": 400, "yes": 0}},
         "priority": {"Low": {"Low": 0, "Medium": 20, "High": 40},
                      "Medium": {"Low": 150, "Medium": 0, "High": 20},
                      "High": {"Low": 600, "Medium": 300, "High": 0}}}


HYPOTHESIS = {"target": "order_value", "predictors": ["priority"],
              "claim": "Orders of higher priority are worth more.", "notes": ""}


# A declared hypothesis per direction: one the data bear out one-sided, one whose estimate goes
# the other way, and one on a test with no one-sided form, which is tested two-sided.
GREATER = {"target": "order_value", "predictors": ["items"], "direction": "greater",
           "claim": "Orders of more items are worth more.", "notes": ""}


OTHER_WAY = {"target": "late", "predictors": ["distance_km_log"], "direction": "less",
             "claim": "Orders that travel farther are late less often.", "notes": ""}


TWO_SIDED_ONLY = {"target": "late", "predictors": ["priority"], "direction": "less",
                  "claim": "Orders of higher priority are late less often.", "notes": ""}


HYPOTHESES = [HYPOTHESIS, GREATER, OTHER_WAY, TWO_SIDED_ONLY]


SUITE_ADD = ["western_electric_2", "two_way_anova:site:channel", "one_proportion:late:0.1",
             "control_chart:distance_km", "naive_bayes"]


# The models the small explore run fits: a regression for each Target's type and one tree.
SMALL_SUITE = ["baseline", "ols", "logit", "ordered_logit", "shallow_tree"]


@contextlib.contextmanager
def fewer_resamples() -> Iterator[None]:
    """The suite's bootstraps at RESAMPLES resamples, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", RESAMPLES)
        yield


@contextlib.contextmanager
def stub_report_in_place(results: list[dict[str, StepResult]], *,
                         winner_charts: bool = False) -> Iterator[None]:
    """The prepare and explore Workflows with a stub Report, which keeps the results it is
    given in `results`. When requested, it registers just the winner graphs in the packet, the
    predictions graph among them, which the Diagnostics page draws."""

    def stub_report(inputs: StepInputs) -> report.ReportPlan:
        results.append(inputs.earlier)
        links = None
        if winner_charts and "confirmation" in inputs.earlier:
            links = report.links_of(inputs, [])
            for profile in report_explore._profiles_of(inputs):
                report_explore_leaderboards._add_winner_graphs(profile, links)
                report_explore_leaderboards._winner_predictions_figure(profile, links)
        return report_checks.stub_report(inputs, links=links)

    with pytest.MonkeyPatch.context() as patch:
        for name, workflow in (("prepare", workflows.PREPARE), ("explore", workflows.EXPLORE)):
            patch.setitem(workflows.WORKFLOWS, name,
                          dataclasses.replace(workflow, report=stub_report, topics=()))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def read_content(run_folder: Path) -> dict[str, object]:
    """The run's Run file."""
    return run_file.read_run_file(run_folder / "run.json")


def go_to_the_end(run: Run, decide: Callable[[Run], None] | None = None) -> list[str]:
    """Call `go`, and after each stop `accept_all` (and `decide`, where given), until the run
    is done; return what each `go` printed."""
    printed = []
    for _ in range(8):
        printed.append(printed_by(run.go))
        if "The run is done" in printed[-1]:
            return printed
        printed_by(run.accept_all)
        if decide is not None:
            printed_by(lambda: decide(run))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


# The reason each warned Proposal is accepted with, and the format and reason the
# day-or-month billing date is decided with, as the README walks them.
WARNED_REASON = "Checked; the numbers are as expected."
BILLING_FORMAT = {"type": "date", "format": "%d/%m/%Y"}
BILLING_REASON = "Billing is on the first of each month."


# A Decision on a number column's transform, written in the Run file by hand: its log.
LOG_BY_HAND = {"answer": "change", "reason": "Read it on a log scale.", "date": "2026-12-30",
               "new_value": 0, "made_in_bulk": False, "stale": False}


def decide_warned(run: Run) -> None:
    """Accept, with a reason, each open Proposal that warns (accept_all leaves those)."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["warn"] and proposal["id"] not in content["decisions"]:
            run.decide(proposal["id"], "accept", reason=WARNED_REASON)


def decide_the_dates(run: Run) -> None:
    """Decide the day-or-month billing date day first, where it is proposed and open, then
    `decide_warned`."""
    content = read_content(run._folder)
    if "type:billing_date" in [p["id"] for p in content["proposals"]] and (
            "type:billing_date" not in content["decisions"]):
        run.decide("type:billing_date", BILLING_FORMAT, reason=BILLING_REASON)
    decide_warned(run)


def prepared_study(folder: Path, raw: dict[str, pd.DataFrame] | None = None,
                   date_column: str = "order_date") -> Path:
    """A Study in `folder` whose prepare run has written its Clean dataset: the example
    Study's, with the log of its distance added by hand as the tutorial does, or one from the
    Raw data `raw` names, by file name. Return its folder."""
    decisions = {}
    if raw is None:
        study = eh.example_study(folder)
        sources = ["orders.zip"]
        decisions = {"transform:distance_km": dict(LOG_BY_HAND)}
    else:
        study = eh.new_study(folder)
        for name, table in raw.items():
            table.to_csv(folder / "raw" / name, index=False)
        sources = list(raw)
    printed_by(lambda: study.new_run("prepare", "first-look"))

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = sources
        content["split"]["date_column"] = date_column
        content["decisions"] |= decisions

    run_folder = folder / "run-prepare-first-look-1"
    edit_run_file(run_folder, name_the_data)
    run = opened_run(folder, "first-look")
    with stub_report_in_place([]):
        go_to_the_end(run, decide_the_dates)
    return folder


def newly_prepared_small_example(folder: Path) -> Path:
    """`prepared_study(folder)` of an example Study whose sites take a tenth of the orders
    (about 5,000): the same columns, problems and Split."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(example_data, "QUIET_DAY_ORDERS",
                      {site: orders / 10 for site, orders in
                       example_data.QUIET_DAY_ORDERS.items()})
        return prepared_study(folder)


def prepared_small_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """`newly_prepared_small_example`, prepared once for the code that makes it (`walked_runs`)
    and copied into `folder`."""
    return walked_runs.copied_build(factory, "prepared-small-example",
                                    newly_prepared_small_example, folder)


# What a step's saved result held before 0.6.
SAVED_BEFORE = {"proposals", "artifacts", "change_records", "lineage_entries", "ledger_entries",
                "claims", "cleaning_scripts", "samples"}


def as_saved_before(value: object) -> object:
    """A Checkpoint's JSON `value` as a version before 0.6 saved it: a step's result has only
    the parts it had then."""
    if isinstance(value, list):
        return [as_saved_before(held) for held in value]
    if not isinstance(value, dict):
        return value
    if {"proposals", "artifacts", "change_records"} <= set(value):
        value = {name: held for name, held in value.items() if name in SAVED_BEFORE}
    return {name: as_saved_before(held) for name, held in value.items()}


def save_as_before_0_6(run_folder: Path) -> None:
    """Leave the run in `run_folder` as a version before 0.6 left it: its Checkpoints without
    log rows, and its packets without the run log or the versions."""
    for path in (run_folder / "checkpoints").rglob("*.json"):
        saved = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(as_saved_before(saved), ensure_ascii=False),
                        encoding="utf-8")
    for packet in (run_folder / "packet", published_generation(run_folder) / "packet"):
        for name in ("run-log.csv", "run-log-actions.csv", "versions.json"):
            (packet / name).unlink(missing_ok=True)


def opened_run(folder: Path, slug: str) -> Run:
    """The run `slug` of the Study in `folder`, opened quietly."""
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder).open_run(slug)))
    return opened[0]


def new_explore_run(folder: Path, targets: dict[str, list[str]], *, slug: str = "explore",
                    hypotheses: list[dict[str, object]] | None = None,
                    grouping: list[str] | None = None,
                    suite_add: list[str] | None = None,
                    units: dict[str, str] | None = None,
                    costs: dict[str, object] | None = None, search: str = "off") -> Run:
    """A new explore run of the Study in `folder`, reading its Clean dataset, with `targets`
    and their Predictors, the `units` named for some of them, and the stated `costs` of
    deciding some of them, where given. Its `suite.search` is `search`, "off" unless given:
    the full explore walk, the tutorial's, searches at the Run file's default, and a test of
    the search turns it on in a run of its own, so no other walk repeats the search. Its
    `suite.interaction_models` is 1: only the setting's own tests fit more."""
    if units is None:
        units = {}
    printed_by(lambda: opened_study(folder).new_run("explore", slug))
    (run_folder,) = folder.glob(f"run-explore-{slug}-*")
    (clean_folder,) = folder.glob("clean-*")

    def write_objective(content: dict[str, object]) -> None:
        content["objective"]["question"] = ("What goes with each Target, and where do models "
                                            "miss?")
        content["objective"]["targets"] = [
            {"target": target, "predictors": predictors, "notes": ""}
            for target, predictors in targets.items()]
        for entry in content["objective"]["targets"]:
            if entry["target"] in units:
                entry["units"] = units[entry["target"]]
        content["objective"]["hypotheses"] = hypotheses or []
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["columns"]["grouping_columns"] = grouping or []
        content["suite"]["add"] = suite_add or []
        content["objective"]["costs"] = costs or {}
        content["suite"]["search"] = search
        content["suite"]["interaction_models"] = 1

    edit_run_file(run_folder, write_objective)
    return opened_run(folder, slug)


def opened_study(folder: Path) -> eh.study.Study:
    """The Study in `folder`, opened quietly."""
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder)))
    return opened[0]


@dataclasses.dataclass
class Explored:
    """The example Study's explore run, run to its end: the Study's and run's folders, what
    each `go` printed, what the packet held at each stop, every step's result, and the models
    each call scoring the Confirmation part was given, by Target. The full walk, run as
    test_end_to_end_explore.py runs it, keeps no record of its stops: its `printed`,
    `packet_at_stops` and `confirmed` are empty, and only the small walk's tests read them."""

    study_folder: Path
    run_folder: Path
    printed: list[str]
    packet_at_stops: list[list[str]]
    results: dict[str, StepResult]
    confirmed: dict[str, list[list[str]]]


def packet_files(run_folder: Path) -> list[str]:
    """Every file of the run's Data packet, by its path in the packet."""
    packet = run_folder / "packet"
    if not packet.is_dir():
        return []
    return sorted(path.relative_to(packet).as_posix() for path in packet.rglob("*.*"))


# What a shared walk kept beside its Study: its run's folder in the Study, what each `go`
# printed, the packet at each stop and the models each Confirmation scoring was given.
WALK_RECORD = "walk.json"


def walked_example(factory: pytest.TempPathFactory, into: Path, *,
                   small: bool = False) -> Path:
    """The example's explore run, copied into `into`, its Study at `into / STUDY`: the full
    walk (`explored_study`), or, where `small`, the run `explored_to_the_end` walks of
    `prepared_small_example` fitting SMALL_SUITE, walked once for the code that makes it
    (`walked_runs`), its WALK_RECORD beside the Study and its stub Report in place. Each
    fixture writes its own Report from the run's Checkpoints (`report_rebuilt`). Return the
    run's folder."""
    if small:
        def walk(tree: Path) -> None:
            folder = prepared_small_example(factory, tree / STUDY)
            walked = explored_to_the_end(folder, only=SMALL_SUITE,
                                         decide=keep_hypotheses_predictors)
            record = {"run_folder": walked.run_folder.relative_to(tree).as_posix(),
                      "printed": walked.printed, "packet_at_stops": walked.packet_at_stops,
                      "confirmed": walked.confirmed}
            (tree / WALK_RECORD).write_text(json.dumps(record), encoding="utf-8")

        walked_runs.copied_build(factory, "explored-small-example", walk, into)
        record = json.loads((into / WALK_RECORD).read_text(encoding="utf-8"))
        run_folder = into / record["run_folder"]
    else:
        run_folder = run_folder_in(explored_study(factory, into / STUDY))
    return run_folder


def report_rebuilt(run_folder: Path) -> None:
    """Call `go` on the explore run in `run_folder`, done before, so the Workflow's Report,
    as the caller has set it, is written again from the run's Checkpoints: no step runs."""
    run = opened_run(run_folder.parent, run_folder.name)
    with fewer_resamples():
        printed = printed_by(run.go)
    assert "Report rebuilt; no step ran." in printed, printed


def explored_example(factory: pytest.TempPathFactory, into: Path, *,
                     small: bool = False) -> Explored:
    """`walked_example`'s run: its stub Report written again from its Checkpoints, which
    gives every step's result, and, for the small walk, its WALK_RECORD."""
    run_folder = walked_example(factory, into, small=small)
    record = (json.loads((into / WALK_RECORD).read_text(encoding="utf-8")) if small
              else {"printed": [], "packet_at_stops": [], "confirmed": {}})
    results: list[dict[str, StepResult]] = []
    with stub_report_in_place(results, winner_charts=True):
        report_rebuilt(run_folder)
    return Explored(study_folder=run_folder.parent, run_folder=run_folder,
                    printed=record["printed"], packet_at_stops=record["packet_at_stops"],
                    results=results[-1], confirmed=record["confirmed"])


def keep_hypotheses_predictors(run: Run) -> None:
    """`decide_warned`, but rejecting each Proposal to leave a Predictor out: on the smaller
    example the Run plan offers to leave out items, which a declared hypothesis names."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["id"].startswith("leave_out:") and proposal["id"] not in (
                content["decisions"]):
            run.decide(proposal["id"], "reject", reason="A declared hypothesis names it.")
    decide_warned(run)


def example_explore_run(folder: Path, *, only: list[str] | None = None) -> Run:
    """A new explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named: the one place the small walks' suite
    settings are written."""
    run = new_explore_run(folder, TARGETS, slug=EXPLORE_SLUG, hypotheses=HYPOTHESES,
                          grouping=["site"], suite_add=SUITE_ADD, units=UNITS,
                          costs=COSTS)
    if only is not None:
        edit_run_file(run._folder, lambda content: content["suite"].update(only=only))
    return run


def explored_to_the_end(folder: Path, *, only: list[str] | None = None,
                        decide: Callable[[Run], None] = decide_warned) -> Explored:
    """The explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named, run to its end with a stub Report,
    `decide` deciding what `accept_all` leaves at each stop."""
    run = example_explore_run(folder, only=only)
    results: list[dict[str, StepResult]] = []
    printed = []
    packet_at_stops = []
    confirmed: dict[str, list[list[str]]] = {}
    scored_there = steps_explore_confirmation.confirmation_scores_of

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, *, keep_ranking_draws: bool = False
                ) -> suite_models.ModelScores:
        confirmed.setdefault(rows.target, []).append(list(chosen))
        return scored_there(fits, chosen, rows, seed, keep_ranking_draws=keep_ranking_draws)

    with (stub_report_in_place(results, winner_charts=True), fewer_resamples(),
          pytest.MonkeyPatch.context() as patch):
        patch.setattr(steps_explore_confirmation, "confirmation_scores_of", counted)
        for _ in range(8):
            printed.append(printed_by(run.go))
            packet_at_stops.append(packet_files(run._folder))
            if "The run is done" in printed[-1]:
                break
            printed_by(run.accept_all)
            printed_by(lambda: decide(run))
    return Explored(study_folder=folder, run_folder=run._folder, printed=printed,
                    packet_at_stops=packet_at_stops, results=results[-1],
                    confirmed=confirmed)


# --- The full walks: each Workflow on the example Study, as its end-to-end file runs it ----


# The Study's folder in the folder an explore fixture copies a walk into: a full walk's tree
# is its Study, and an explore fixture's folder holds the Study and what it kept beside it.
STUDY = "study"
# The small example's explore runs' name.
EXPLORE_SLUG = "first-look-explore"
EFFECTS_TARGETS = ["late", "order_value"]
GRAPH = "causal-graph-1"
EXPERIMENT_FACTORS = ["channel", "priority"]
FORECAST_WEEKS = 13


class Stopped(Exception):
    """The kernel stopping mid-step, as a person's interrupt or a full memory stops it."""


@contextlib.contextmanager
def stopped_at(workflow: str, step_name: str, target: str) -> Iterator[None]:
    """`workflow` with its step `step_name` stopping when it reaches `target`'s piece, for as
    long as the block runs."""
    real = workflows.WORKFLOWS[workflow]

    def stop_at_the_target(step_function: Callable[[StepInputs], StepResult]
                           ) -> Callable[[StepInputs], StepResult]:
        @functools.wraps(step_function)
        def stopping(inputs: StepInputs) -> StepResult:
            if inputs.run_file["objective"]["targets"][0]["target"] == target:
                raise Stopped(f"stopped inside {step_name} at {target}")
            return step_function(inputs)
        return stopping

    steps = tuple(dataclasses.replace(step, function=stop_at_the_target(step.function))
                  if step.function.__name__ == step_name else step for step in real.steps)
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, workflow, dataclasses.replace(real, steps=steps))
        yield


def new_run(folder: Path, workflow: str, name: str) -> Run:
    """A new run of `workflow` named `name` in the Study in `folder`, started quietly."""
    started = []
    printed_by(lambda: started.append(opened_study(folder).new_run(workflow, name)))
    return started[0]


def apply_dashboard_edit(run: Run, change: Callable[[dict[str, object]], None]) -> str:
    """Change the run's Run file as the Dashboard does: the edit saved as `run.edit.json` with
    the hash of the Run file it read, then applied with `apply_edit`; return what it printed."""
    current = read_content(run._folder)
    proposed = json.loads(json.dumps(current))
    change(proposed)
    edit = run._folder / "run.edit.json"
    edit.write_text(json.dumps({"base_hash": run_file.hash_of(current), "run_file": proposed}),
                    encoding="utf-8")
    return printed_by(lambda: run.apply_edit(edit))


def go_after_report_interruption(run: Run) -> list[str]:
    """Go to the end of `run`, deciding with `decide_the_dates`, stopped after its last
    Checkpoint, before its first Report is written, then resumed: the resumed run rebuilds
    the Report and runs no step. Return what each resumed `go` printed."""
    def stop_before_report(*args: object, **kwargs: object) -> None:
        raise Stopped("before the Report")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(runner, "_write_report", stop_before_report)
        with pytest.raises(Stopped, match="before the Report"):
            go_to_the_end(run, decide_the_dates)
    assert not report_checks.report_path(run._folder).exists()
    record = run._folder / RECORD_FILE
    saved = record.read_bytes()
    resumed = go_to_the_end(run, decide_the_dates)
    assert "Report rebuilt; no step ran." in resumed[0]
    assert record.read_bytes() == saved
    return resumed


def name_the_orders(content: dict[str, object]) -> None:
    content["inputs"]["raw_data_sources"] = ["orders.zip"]
    content["split"]["date_column"] = "order_date"


def name_the_staffing(content: dict[str, object]) -> None:
    content["inputs"]["raw_data_sources"] = ["staffing-1.csv", "staffing-2.csv"]
    content["split"]["date_column"] = "date"


def name_described_orders(content: dict[str, object]) -> None:
    """Describe the Clean orders with the same Grouping column and date at each size."""
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["columns"]["grouping_columns"] = ["site"]
    content["columns"]["period_columns"] = ["order_date"]


def search_the_orders(content: dict[str, object]) -> None:
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": ["channel", "items", "distance_km"],
         "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["columns"]["period_columns"] = ["order_date"]
    content["columns"]["grouping_columns"] = ["site"]


def estimate_staffing(content: dict[str, object]) -> None:
    content["objective"]["question"] = "How much do staff on shift and items change an order?"
    content["objective"]["targets"] = [
        {"target": target, "predictors": ["staff_scheduled", "items"], "notes": ""}
        for target in EFFECTS_TARGETS]
    content["inputs"]["clean_datasets"] = ["clean-staffing-1", "clean-orders-1"]
    content["inputs"]["causal_graphs"] = [GRAPH]
    content["columns"]["grouping_columns"] = ["site"]
    content["effects"]["outcome_time_column"] = "order_date"


def staffing_graph() -> CausalGraph:
    """The Causal graph the README has a person draw: staffing, then orders, which holds both
    Targets, each Node's dataset keyed by `order_id`."""
    nodes = [
        Node(name="staffing", datasets=[AttachedDataset(
            dataset="clean-staffing-1", columns=["date", "staff_scheduled"],
            unit_key="order_id")], exposures=["staff_scheduled"]),
        Node(name="orders", datasets=[AttachedDataset(
            dataset="clean-orders-1",
            columns=["order_date", "items", "priority", "site", *EFFECTS_TARGETS],
            unit_key="order_id")], exposures=["items"]),
    ]
    return CausalGraph(version=GRAPH, nodes=nodes, edges=[("staffing", "orders")])


def experiment_on_the_orders(content: dict[str, object]) -> None:
    content["objective"]["question"] = "Do an order's channel and priority change its value?"
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": EXPERIMENT_FACTORS, "notes": ""}]
    content["objective"]["hypotheses"] = [
        {"target": "order_value", "predictors": ["priority"],
         "claim": "Orders of higher priority are worth more.", "direction": "two-sided",
         "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["experiment"]["factors"] = EXPERIMENT_FACTORS


def forecast_the_orders(content: dict[str, object]) -> None:
    content["objective"]["question"] = ("What will each site's orders be worth in the weeks "
                                        "ahead?")
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["forecast"].update(date="order_date", group="site", horizon=FORECAST_WEEKS,
                               measures=[{"measure": "order_value", "how": "sum"}])


# --- The README's tutorial: the full prepare and explore walks ----------------------------
#
# The tutorial is run as a person follows it, in a work folder: each ```python block in
# order, in the notebook its first line names (`# In first-steps.ipynb`, the person's own
# notebook in the work folder, or `# In run-....ipynb`, a run's Workflow notebook, in its
# run's folder), and each ```json block written into the Run file of the run started last, as a
# text editor would, or saved as the Dashboard's `run.edit.json` when the next block applies an
# edit. A `run.go()` block whose first line says "again at each stop" is run as its text says:
# step 4's cell, `run.accept_all()`, and `run.go()` again, at each stop, until the run is done.
# The offline policy refuses `exec`, so a block's statements are read with `ast` and each
# public call made directly through the Copilot evaluation's table of them
# (`copilot_eval.PUBLIC_CALLS`), its arguments read with `ast.literal_eval`.

TUTORIAL = Path(__file__).resolve().parents[2] / export_main.README_TEMPLATE
# The Study the tutorial makes in the work folder.
PRACTICE = "practice"
# The heading the tutorial's explore part starts at: the blocks before it walk prepare, the
# rest explore and the steps after it.
EXPLORE_PART = "\n## explore"
# The person's own notebook, which sits in the work folder beside `eda_helper/`.
OWN_NOTEBOOK = "first-steps.ipynb"
# What the tutorial has a person run in their own notebook after its kernel restarted, as the
# explore walk's notebook is, started on a copy of the prepare walk.
KERNEL_RESTARTED = f'import eda_helper as eh\nstudy = eh.open_study("{PRACTICE}")'
# The first line of every Python block: the notebook it runs in.
NOTEBOOK_LINE = re.compile(r"# In (\S+\.ipynb)")
# A go block run again after step 4's cell at each stop, until the run is done.
AT_EACH_STOP = "again at each stop"
RUN_WAITS = "the run waits here for your Decision"
RUN_IS_DONE = "The run is done"
LEFT_FOR_YOU = "Left for you"
# More stops than any run of the tutorial makes: a run still waiting after these never ends.
MOST_STOPS = 8
STARTED = re.compile(r"Started the run (\S+)\. ")
BLOCK = re.compile(r"^```(\w*)\n(.*?)^```", re.DOTALL | re.MULTILINE)
# The libraries the setup's check prints, by the names a notebook imports them as.
LIBRARIES = {"numpy": np, "pandas": pd, "scipy": scipy, "sklearn": sklearn,
             "statsmodels": statsmodels}
# The two lines of a Workflow notebook's first cell that aren't public names (build 48).
PATH_LINES = [ast.dump(statement) for statement in
              ast.parse('import sys\nsys.path.insert(0, "../..")').body]


def tutorial_text() -> str:
    return TUTORIAL.read_text(encoding="utf-8")


def blocks_of(text: str) -> list[tuple[str, str]]:
    """Each fenced block of the README, as its language and its text, in order."""
    return BLOCK.findall(text)


def python_blocks(text: str) -> list[str]:
    return [code for language, code in blocks_of(text) if language == "python"]


def tutorial_parts() -> tuple[str, str]:
    """The tutorial before its explore part, and the explore part from its heading on."""
    before, heading, explore_part = tutorial_text().partition(EXPLORE_PART)
    assert heading, f"The tutorial has no heading starting {EXPLORE_PART.strip()!r}."
    return before, heading + explore_part


def tutorial_run_file(section: str) -> dict[str, dict[str, object]]:
    """The tutorial's one JSON block that writes the Run file's `section`."""
    (block,) = [block for block in (json.loads(code) for language, code
                                    in blocks_of(tutorial_text()) if language == "json")
                if section in block]
    return block


# The name the tutorial gives its explore run (its step 14).
TUTORIAL_EXPLORE_RUN = "order-value"


def tutorial_edit(section: str) -> Callable[[dict[str, object]], None]:
    """The tutorial's JSON block that writes the Run file's `section`, as a hand edit."""
    block = tutorial_run_file(section)
    return lambda content: write_sections(block, content)


def notebook_of(code: str) -> str:
    """The notebook a Python block runs in, from its first line."""
    match = NOTEBOOK_LINE.match(code)
    assert match is not None, f"A Python block doesn't start by naming its notebook:\n{code}"
    return match.group(1)


def calls_in(code: str) -> list[str]:
    """The name of each call a block makes, in order, such as "go" for `run.go()`."""
    names = []
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            names.append(node.func.attr)
    return names


@dataclasses.dataclass
class Notebook:
    """One notebook of the tutorial: the folder it runs in and its names so far."""

    folder: Path
    names: dict[str, object]


@dataclasses.dataclass
class Tutorial:
    """The work folder the tutorial was followed in, its Study at `work / PRACTICE`, and what
    each block printed."""

    work: Path
    printed: list[str]


def library_version_printed(call: ast.Call) -> str:
    """The text of the setup's `print("numpy", numpy.__version__)`."""
    parts = []
    for argument in call.args:
        if isinstance(argument, ast.Attribute):
            assert isinstance(argument.value, ast.Name), ast.unparse(argument)
            parts.append(str(getattr(LIBRARIES[argument.value.id], argument.attr)))
        else:
            parts.append(str(ast.literal_eval(argument)))
    return " ".join(parts)


def make_call(call: ast.Call, notebook: Notebook) -> object:
    """Make the public call `call` directly, as the notebook would."""
    assert isinstance(call.func, ast.Attribute), ast.unparse(call)
    owner = call.func.value
    assert isinstance(owner, ast.Name), ast.unparse(call)
    function = copilot_eval.PUBLIC_CALLS[call.func.attr]
    arguments = [ast.literal_eval(argument) for argument in call.args]
    keywords = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    if notebook.names[owner.id] is eh:
        return function(*arguments, **keywords)
    return function(notebook.names[owner.id], *arguments, **keywords)


def run_statement(statement: ast.stmt, notebook: Notebook, work: Path) -> None:
    """Run one statement of a block, as Python would in the notebook's folder."""
    if isinstance(statement, ast.Import):
        for alias in statement.names:
            if alias.name == "eda_helper":
                assert alias.asname == "eh"
                notebook.names["eh"] = eh
            elif alias.name != "sys":
                notebook.names[alias.name] = LIBRARIES[alias.name]
    elif ast.dump(statement) in PATH_LINES:
        # The Workflow notebook's line finds the Toolbox two folders up: the work folder,
        # which holds eda_helper/ in the README's layout.
        assert (notebook.folder / "../..").resolve() == work.resolve()
    elif isinstance(statement, ast.Assign):
        (target,) = statement.targets
        assert isinstance(target, ast.Name) and isinstance(statement.value, ast.Call)
        notebook.names[target.id] = make_call(statement.value, notebook)
    else:
        assert isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call), (
            ast.unparse(statement))
        call = statement.value
        if isinstance(call.func, ast.Name) and call.func.id == "print":
            print(library_version_printed(call))
        else:
            make_call(call, notebook)


def run_block(code: str, notebook: Notebook, work: Path) -> str:
    """Run a block's statements in order in the notebook's folder; return what it printed."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), pytest.MonkeyPatch.context() as patch:
        patch.chdir(notebook.folder)
        for statement in ast.parse(code).body:
            run_statement(statement, notebook, work)
    return printed.getvalue()


def go_until_done(code: str, notebook: Notebook, work: Path) -> list[str]:
    """Run a go block as its first line says: at each stop, step 4's cell, then the block
    again, until the run is done, or until step 4's cell leaves a Proposal under "Left for
    you", which the README's next block decides, as its step 11 does the Split. Return what
    each cell printed."""
    printed = [run_block(code, notebook, work)]
    for _ in range(MOST_STOPS):
        if RUN_IS_DONE in printed[-1]:
            return printed
        assert RUN_WAITS in printed[-1], printed[-1]
        printed.append(run_block("run.accept_all()", notebook, work))
        if LEFT_FOR_YOU in printed[-1]:
            return printed
        printed.append(run_block(code, notebook, work))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def path_named(name: str, work: Path) -> Path:
    """The one file or folder named `name` anywhere in the work folder."""
    (path,) = work.rglob(name)
    return path


def notebook_folder(name: str, work: Path) -> Path:
    """The folder the notebook `name` runs in: the work folder for the person's own, the
    run's folder for a Workflow notebook."""
    if name == OWN_NOTEBOOK:
        return work
    return path_named(name, work).parent


def edit_is_applied_next(blocks: list[tuple[str, str]], number: int) -> bool:
    """Whether the next Python block after block `number` applies a Dashboard edit, so a JSON
    block there is saved as `run.edit.json` rather than written into `run.json`."""
    later = [code for language, code in blocks[number + 1:] if language == "python"]
    return bool(later) and "apply_edit" in calls_in(later[0])


def write_sections(edit: dict[str, object], content: dict[str, object]) -> None:
    """Write a JSON block's sections into the Run file's `content`: a section that is a dict
    is merged into the section already there, any other value replaces it."""
    for section, value in copy.deepcopy(edit).items():
        if isinstance(value, dict):
            content[section].update(value)
        else:
            content[section] = value


def write_run_file(edit: dict[str, object], run_folder: Path, as_an_edit: bool) -> None:
    """Write a JSON block's sections into the run's Run file, as a text editor would, or save
    them as the Dashboard's `run.edit.json` in the run's folder."""
    current = run_file.read_run_file(run_folder / "run.json")
    proposed = json.loads(json.dumps(current))
    write_sections(edit, proposed)
    if as_an_edit:
        text = json.dumps({"base_hash": run_file.hash_of(current), "run_file": proposed},
                          indent=2)
        (run_folder / "run.edit.json").write_text(text, encoding="utf-8")
    else:
        run_file.write_run_file(proposed, run_folder / "run.json")


def follow_tutorial(text: str, work: Path, notebooks: dict[str, Notebook]) -> list[str]:
    """Follow the blocks of the tutorial's `text` in order in `work`, in `notebooks` and any
    others a block names; return what each cell printed."""
    blocks = blocks_of(text)
    printed: list[str] = []
    started_run: Path | None = None
    for number, (language, code) in enumerate(blocks):
        if language == "text":
            # A drawing of the folders, nothing to run.
            continue
        if language == "json":
            assert started_run is not None, "A Run file is written before any run is started."
            as_an_edit = edit_is_applied_next(blocks, number)
            write_run_file(json.loads(code), started_run, as_an_edit)
            continue
        assert language == "python", f"A block that isn't Python, JSON or text:\n{code}"
        name = notebook_of(code)
        if name not in notebooks:
            notebooks[name] = Notebook(folder=notebook_folder(name, work), names={})
        if AT_EACH_STOP in code.splitlines()[0]:
            printed += go_until_done(code, notebooks[name], work)
        else:
            printed.append(run_block(code, notebooks[name], work))
        for match in STARTED.finditer(printed[-1]):
            started_run = path_named(match.group(1), work)
    return printed


def write_printed(work: Path, printed: list[str]) -> None:
    """Keep what the tutorial printed in its work folder's WALK_RECORD."""
    (work / WALK_RECORD).write_text(json.dumps({"printed": printed}), encoding="utf-8")


def read_printed(work: Path) -> list[str]:
    """What the tutorial followed in `work` printed, from its WALK_RECORD."""
    return json.loads((work / WALK_RECORD).read_text(encoding="utf-8"))["printed"]


def prepared_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """The full prepare walk (`example-prepare`): the tutorial's blocks before its explore
    part followed in the work folder `folder`, which makes the example Study, prepares its
    orders to `clean-orders-1` and writes it as a CSV file. Walked once for the code that
    makes it (`walked_runs`) and copied into `folder`; return the Study's folder in it."""

    def walk(work: Path) -> None:
        work.mkdir(parents=True)
        before_explore, _ = tutorial_parts()
        with fewer_resamples():
            printed = follow_tutorial(before_explore, work, {})
        write_printed(work, printed)

    walked_runs.copied_build(factory, "example-prepare", walk, folder)
    return folder / PRACTICE


def explored_study(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """The full explore walk (`example-explore`): the prepare walk, then the rest of the
    tutorial's blocks followed in its work folder, the person's notebook restarted as the
    tutorial says, copied into `folder`; return the Study's folder in it."""

    def walk(work: Path) -> None:
        prepared_example(factory, work)
        own = Notebook(folder=work, names={})
        run_block(KERNEL_RESTARTED, own, work)
        _, explore_part = tutorial_parts()
        with fewer_resamples():
            printed = follow_tutorial(explore_part, work,
                                        {OWN_NOTEBOOK: own})
        write_printed(work, read_printed(work) + printed)

    walked_runs.copied_build(factory, "example-explore", walk, folder)
    return folder / PRACTICE


def tutorial_walked(factory: pytest.TempPathFactory) -> Tutorial:
    """The README's tutorial followed to its end, the full explore walk, copied into a work
    folder of its own, with what each of its blocks printed."""
    work = factory.mktemp("tutorial")
    explored_study(factory, work)
    return Tutorial(work=work, printed=read_printed(work))


# The tutorial's explore run's Targets, by name, and its declared hypotheses.
TUTORIAL_TARGETS = tuple(entry["target"] for entry
                         in tutorial_run_file("objective")["objective"]["targets"])
TUTORIAL_HYPOTHESES = tutorial_run_file("objective")["objective"]["hypotheses"]


def prepared_staffing(study: Path,
                      go: Callable[[Run], object] = go_after_report_interruption) -> None:
    """The example's staffing files prepared in `study`, its run gone to its end by `go`, and
    the README's Causal graph drawn."""
    staffing = new_run(study, "prepare", "staffing")
    edit_run_file(staffing._folder, name_the_staffing)
    go(staffing)
    write_causal_graph(staffing_graph(), study)


@dataclasses.dataclass(frozen=True)
class OrdersRun:
    """A full walk's run on the prepared example: its Workflow, its run's name, the hand edit
    to its Run file, whether its bootstraps draw RESAMPLES, and what is done in the Study
    before it."""

    workflow: str
    name: str
    change: Callable[[dict[str, object]], None]
    fewer_resamples: bool = False
    before: Callable[[Path], None] | None = None


# The full walks run on the prepared example's Clean orders, by the walk's name, which
# tools/run_tests.py reads where a caller writes it.
ORDERS_RUNS = {
    "example-describe": OrdersRun("describe", "orders", name_described_orders,
                                  fewer_resamples=True),
    "example-periods": OrdersRun("periods", "busy-weeks", search_the_orders),
    "example-effects": OrdersRun("effects", "staffing", estimate_staffing,
                                 before=prepared_staffing),
    "example-experiment": OrdersRun("experiment", "channel-and-priority",
                                    experiment_on_the_orders, fewer_resamples=True),
    "example-forecast": OrdersRun("forecast", "site-values", forecast_the_orders),
}


def orders_run_walked(study: Path, orders_run: OrdersRun, go: Callable[[Run], object]
                      ) -> None:
    """`orders_run` in the prepared `study`: what it does before, then its run, its Run file
    changed by hand and gone to its end by `go`, its bootstraps drawn RESAMPLES where it says
    so."""
    if orders_run.before is not None:
        orders_run.before(study)
    run = new_run(study, orders_run.workflow, orders_run.name)
    edit_run_file(run._folder, orders_run.change)
    with fewer_resamples() if orders_run.fewer_resamples else contextlib.nullcontext():
        go(run)


def walked_study(factory: pytest.TempPathFactory, walk: str, folder: Path) -> Path:
    """The full walk named `walk` of ORDERS_RUNS: the prepared example, then its run, its Run
    file changed by hand and gone to its end after a stop before its Report. Walked once for
    the code that makes it and copied into `folder`; return the Study's folder in it."""
    def walked(work: Path) -> None:
        study = prepared_example(factory, work)
        orders_run_walked(study, ORDERS_RUNS[walk], go_after_report_interruption)

    walked_runs.copied_build(factory, walk, walked, folder)
    return folder / PRACTICE


def estimated_small_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """The small effects walk (`estimated-small-example`): on `prepared_small_example`, the
    staffing prepared and the Causal graph drawn (`prepared_staffing`), then effects' run of
    the full walk (ORDERS_RUNS' `example-effects`) gone to its end. Walked once for the code
    that makes it and copied into `folder`; return it."""
    def walk(study: Path) -> None:
        prepared_small_example(factory, study)
        orders_run_walked(study, ORDERS_RUNS["example-effects"],
                          lambda run: go_to_the_end(run, decide_the_dates))

    return walked_runs.copied_build(factory, "estimated-small-example", walk, folder)


# --- suite.only: a run narrowed to a list, or to the best of an earlier run ------------------


# A narrowed run's list: gradient boosting for every Target, OLS for the number Target, the
# Logit for the yes/no one and the ordered Logit for the ordered category; Poisson regression
# reads only a count Target, which this run has none of.
NARROWED = ["gradient_boosting", "ols", "logit", "ordered_logit", "poisson"]


def narrowed_run_file(content: dict[str, object], only: list[str] | str) -> None:
    """Narrow the Run file `content` to `only` (a list of models, or "best"), with no model
    added beyond it: none named in suite.add, no model Proposal accepted."""
    content["suite"]["only"] = only
    models = {row.name for row in suite_models.MODELS}
    content["suite"]["add"] = [name for name in content["suite"]["add"] if name not in models]
    content["decisions"] = {proposal_id: decision
                            for proposal_id, decision in content["decisions"].items()
                            if not proposal_id.startswith("model:")}


# --- Fills: a model's missing values given a value, on the Training part only ----------------


# The share of each column's rows the fills' tests make missing, beyond those the example
# already misses: enough that order_value's and late's complete rows would drop more than 10%
# of the Training part, distance_km costing more rows than travel_minutes; with distance_km
# filled, order_value's drop under 10% again.
PLANTED_MISSING = {"distance_km": 0.15, "distance_km_log": 0.15, "travel_minutes": 0.04}


ACCEPTED = {"answer": "accept", "reason": "Fill them rather than drop the rows.",
            "date": "2026-12-06", "new_value": None, "made_in_bulk": False, "stale": False}


@contextlib.contextmanager
def planted_missing() -> Iterator[None]:
    """The Clean dataset explore's steps open with PLANTED_MISSING's share of each column's
    rows missing, the same rows each time it is opened, for as long as the block runs."""
    opened = clean_dataset.open_clean_dataset

    def with_missing(folder: Path, names: list[str] | None = None) -> dict[str, pd.Series]:
        columns = opened(folder, names)
        for seed, (name, share) in enumerate(PLANTED_MISSING.items()):
            if name in columns:
                values = columns[name].to_numpy(dtype=np.float64, copy=True)
                values[np.random.default_rng(seed).random(len(values)) < share] = np.nan
                columns[name] = pd.Series(values, name=name)
        return columns

    with pytest.MonkeyPatch.context() as patch:
        for module in (steps_explore, steps_explore_dataset, steps_explore_model_rows,
                       steps_explore_segments):
            patch.setattr(module, "open_clean_dataset", with_missing)
        yield


def models_with_planted_missing(inputs: StepInputs) -> StepResult:
    """The models step run on `inputs` with PLANTED_MISSING planted."""
    with planted_missing(), fewer_resamples():
        return steps_explore_models.models(inputs)


def order_value_models_planted(explored: Explored,
                               change: Callable[[dict[str, object]], None] | None = None
                               ) -> StepResult:
    """The models step of the example's explore run run again for order_value alone, with
    PLANTED_MISSING planted, the search off and its Run file changed by `change`, where
    given."""
    content = read_content(explored.run_folder)
    content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                       if entry["target"] == "order_value"]
    content["suite"]["search"] = "off"
    if change is not None:
        change(content)
    return models_with_planted_missing(StepInputs(run_file=content, earlier=explored.results,
                                                  study_folder=explored.study_folder))


# --- Markov blankets found from the Split ----------------------------------------------------


def _blanket_part(rows: int, seed: int, *, other_parent_weight: float,
                  held_out_weight: float) -> pd.DataFrame:
    """A child of delay and order_size, and a separate Target with its own Predictor."""
    rng = np.random.default_rng(seed)
    (staff, delay_noise, order_size, refund_noise, validation_noise, traffic,
     duration_noise) = rng.normal(size=(7, rows))
    delay = 0.8 * staff + delay_noise
    return pd.DataFrame({
        "staff": staff, "delay": delay, "order_size": order_size,
        "refund": 1.2 * delay + other_parent_weight * order_size + refund_noise,
        "validation_only": held_out_weight * delay + validation_noise,
        "traffic": traffic, "duration": traffic + duration_noise,
        "site": rng.choice(["north", "south", "east"], size=rows),
    })


def planted_blanket_run(folder: Path) -> Run:
    """Make an Explore run with a known Split and no drawn Causal graph."""
    eh.new_study(folder)
    rows_by_part = [4000, 2200, 1300]
    training = _blanket_part(rows_by_part[0], 31, other_parent_weight=1, held_out_weight=0)
    validation = _blanket_part(
        rows_by_part[1], 52, other_parent_weight=0.15, held_out_weight=1.5)
    confirmation = _blanket_part(
        rows_by_part[2], 73, other_parent_weight=1.5, held_out_weight=0)
    table = pd.concat([training, validation, confirmation], ignore_index=True)
    table["unit_id"] = (np.arange(len(table)) // 5).astype(str)
    types = {name: {"type": "numeric"} for name in table}
    types["site"] = {"type": "categorical"}
    types["unit_id"] = {"type": "identifier"}
    cache_folder = folder / "cache-orders"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare_run_file("unit_id"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / "clean-orders-1", cache_folder=cache_folder, cached_columns=list(table),
        new_columns={}, part=pd.Series(np.repeat(clean_dataset.PARTS, rows_by_part)),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    run = new_explore_run(folder, {
        "delay": ["staff", "order_size", "refund", "validation_only", "site"],
        "duration": ["traffic", "site"],
    })
    edit_run_file(run._folder, lambda content: content["suite"].update(only=["ols"]))
    return run


@dataclasses.dataclass
class Written:
    """An explore run's Report as the runner wrote it, its text, and the inputs it was
    written from."""

    report_file: Path
    text: str
    inputs: StepInputs


@contextlib.contextmanager
def inputs_kept(kept: list[StepInputs]) -> Iterator[None]:
    """explore's Workflow with its real Report, each StepInputs it is given kept in `kept`,
    for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPlan:
        kept.append(inputs)
        return report_explore.explore_report(inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "explore",
                      dataclasses.replace(workflows.EXPLORE, report=kept_and_written))
        yield


def written_example(factory: pytest.TempPathFactory, into: Path, *,
                    small: bool = False) -> Written:
    """The explore run `walked_example` walks once for the steps' and the Report's tests,
    copied into `into`, and the Report the runner writes from its Checkpoints."""
    return report_written(walked_example(factory, into, small=small))


def report_written(run_folder: Path) -> Written:
    """The explore run in `run_folder`, done before, and the Report the runner writes again
    from its Checkpoints."""
    kept: list[StepInputs] = []
    with inputs_kept(kept):
        report_rebuilt(run_folder)
    return Written(report_file=report_checks.report_path(run_folder),
                   text=report_checks.published_text(run_folder),
                   inputs=kept[-1])


def run_folder_in(folder: Path) -> Path:
    """The one explore run's folder of the Study in `folder`."""
    (run_folder,) = folder.glob("run-explore-*")
    return run_folder


def small_walk_rerun(factory: pytest.TempPathFactory, name: str,
                     change: Callable[[dict[str, object]], None],
                     go: Callable[[Run], None]) -> Path:
    """The small explore walk (`walked_example`) copied, its Run file changed by `change` and
    gone to its end again by `go`, which reruns the steps the change reaches (its models step
    on): the variant `name`, walked once for the code that makes it. Return its run's
    folder."""

    def walk(tree: Path) -> None:
        run_folder = walked_example(factory, tree, small=True)
        edit_run_file(run_folder, change)
        run = opened_run(run_folder.parent, run_folder.name)
        # The rerun reaches the Confirmation part again, which warns that it was opened twice.
        with fewer_resamples(), warnings.catch_warnings():
            warnings.filterwarnings("ignore", "The Confirmation part has now been opened",
                                    UserWarning)
            go(run)

    into = factory.mktemp(name)
    walked_runs.copied_build(factory, name, walk, into)
    return run_folder_in(into / STUDY)


def narrowed_written(factory: pytest.TempPathFactory) -> Written:
    """The small example's explore run (`small_walk_rerun`) run again narrowed to the models
    NARROWED names, its search off as the small walk's is, and its Report."""
    return report_written(small_walk_rerun(
        factory, "narrowed-example", lambda content: narrowed_run_file(content, NARROWED),
        go_to_the_end_keeping_the_list))


def written_at_99(factory: pytest.TempPathFactory) -> Written:
    """The small example's explore run (`small_walk_rerun`) run again at the confidence level
    0.99, its bootstraps drawn RESAMPLES times, and its Report."""

    def set_the_level(content: dict[str, object]) -> None:
        content["objective"]["confidence"] = 0.99

    def go(run: Run) -> None:
        with more_resamples_as_few():
            go_to_the_end(run, keep_hypotheses_predictors)

    run_folder = small_walk_rerun(factory, "explored-example-99", set_the_level, go)
    with more_resamples_as_few():
        return report_written(run_folder)


@contextlib.contextmanager
def more_resamples_as_few() -> Iterator[None]:
    """The bootstraps at a level past 97.5% drawn RESAMPLES times too, for as long as the
    block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "MORE_RESAMPLES", RESAMPLES)
        yield


def kept_result(factory: pytest.TempPathFactory, name: str,
                result_of: Callable[[], StepResult]) -> StepResult:
    """`result_of()`, a step's result, made once for the code that makes it (`walked_runs`)
    and kept as the step's Checkpoint keeps it: all but its study items and sizes."""

    def build(tree: Path) -> None:
        write_checkpoint(tree, name, name, result_of())

    into = factory.mktemp(name)
    walked_runs.copied_build(factory, name, build, into)
    result = saved_result(into, name, name)
    assert result is not None, name
    return result


def planted_models_of(factory: pytest.TempPathFactory, explored_small: Explored, *,
                      filled: bool = False) -> StepResult:
    """`order_value_models_planted` of the small example's explore run (`explored_small`), the
    fill it proposes accepted where `filled`: made once for the code that makes it."""

    def accept_the_fill(content: dict[str, object]) -> None:
        content["decisions"]["fill:order_value"] = dict(ACCEPTED)

    return kept_result(factory, "filled-models" if filled else "planted-models",
                       lambda: order_value_models_planted(
                           explored_small, accept_the_fill if filled else None))


def report_fills_models(factory: pytest.TempPathFactory, example_small: Written) -> StepResult:
    """The models step of the small example's explore run (`example_small`, its Report's
    inputs) run again with PLANTED_MISSING planted, the search off and the Run file's
    columns.fills filling distance_km with its median: made once for the code that makes
    it."""

    def models() -> StepResult:
        content = read_content(example_small.report_file.parent)
        content["columns"]["fills"] = {"distance_km": "median"}
        content["suite"]["search"] = "off"
        planted = copy.deepcopy(example_small.inputs)
        return models_with_planted_missing(dataclasses.replace(planted, run_file=content))

    return kept_result(factory, "report-fills-models", models)


def planted_blanket_walked(factory: pytest.TempPathFactory) -> Run:
    """The planted Markov blankets' explore run (`planted_blanket_run`) gone to its end,
    rejecting each warned Proposal: walked once for the code that makes it."""

    def keep_columns(run: Run) -> None:
        content = read_content(run._folder)
        for proposal in content["proposals"]:
            if proposal["warn"] and proposal["id"] not in content["decisions"]:
                run.decide(proposal["id"], "reject", reason="Checked the recording time.")

    def walk(tree: Path) -> None:
        run = planted_blanket_run(tree / STUDY)
        with fewer_resamples():
            go_to_the_end(run, keep_columns)

    into = factory.mktemp("blanket")
    walked_runs.copied_build(factory, "planted-blanket", walk, into)
    run_folder = run_folder_in(into / STUDY)
    return opened_run(run_folder.parent, run_folder.name)


def go_to_the_end_keeping_the_list(run: eh.run.Run) -> None:
    """Call `go` until the run is done, rejecting each model Proposal (so the run fits only
    the models its list names) and accepting the rest."""
    for _ in range(8):
        if "The run is done" in printed_by(run.go):
            return
        content = run_file.read_run_file(run._folder / "run.json")
        for proposal in content["proposals"]:
            if proposal["id"].startswith("model:") and proposal["id"] not in (
                    content["decisions"]):
                printed_by(lambda proposal_id=proposal["id"]: run.decide(
                    proposal_id, "reject", reason="The run fits only the models it names."))
        printed_by(run.accept_all)
        printed_by(lambda: decide_warned(run))
    raise AssertionError("The narrowed run never finished.")
