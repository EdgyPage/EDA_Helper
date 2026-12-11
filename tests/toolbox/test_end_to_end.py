"""End to end: all seven Workflows run in order on one example Study
(`eh.example_study`), as a person runs them, each through its real steps and its real Report.

- **prepare**, twice: the orders (`orders.zip`), its Run file written through a Dashboard edit
  (`run.edit.json`, applied with `apply_edit`), then `go`, `accept_all` and a Decision on the
  day-or-month date, to its Clean dataset `clean-orders-1`; and the staffing files, to
  `clean-staffing-1`.
- **explore** on `clean-orders-1`: two Targets, a number and a yes/no, a declared hypothesis,
  and site as the Grouping column.
- **describe** on `clean-orders-1`: the columns, their associations and weekly charts.
- **periods** on `clean-orders-1`, along `order_date`, site the Grouping column.
- **effects** on both Clean datasets, under a Causal graph from staffing to orders, both
  Targets. The staffing names each order by its Unit key, so each order takes its own site's
  staff.
- **experiment** on `clean-orders-1`: channel and priority as its Factors, order_value its
  Target, a declared hypothesis on priority; it reads every row and cuts no Split.
- **forecast** on `clean-orders-1`: each site's order value summed week by week, 13 weeks
  ahead, cut into its own Split of the weeks.

Each Report passes every check of `report_checks.py` (every Citation and every other packet
link opening its file among them), and lists each step's run time and memory peak. Each
finished run rebuilds the same Report from its checkpoints. A second effects run also resumes
inside a step; of two narrow explore runs, one stops in the middle of its guided search and
resumes to the other's Report; and a third effects run takes a Dashboard edit.

The example Study's Periods are never kept by the timeline's test (its blocks of neighbouring
weeks are long), so periods proposes no Period column and writes no Derived set on it.

Each run is made once for the file, and the whole file runs on one pytest-xdist worker
(`--dist loadscope`, in `pyproject.toml`), so no run is built twice at once. The suite's
bootstraps draw `RESAMPLES` resamples here rather than 2,000, as every example run of the suite
does; the steps are the real ones. The wide Study's memory checks are in
`test_memory_budget.py`.
"""

from __future__ import annotations

import contextlib
import csv
import dataclasses
import functools
import io
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

import eda_helper as eh
import eda_helper.run as runner
import report_checks
from eda_helper import intervals, run_file, run_plan, search, workflows
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.records import StepInputs, StepResult
from eda_helper.run import RECORD_FILE, Run
from eda_helper.study import Study

RESAMPLES = 20
# The most memory, in MiB, any step's piece may peak at on the example's 50,000 orders: far
# under the 1 GB in-use budget, which test_memory_budget.py measures on the wide Study.
MOST_MIB_ON_THE_EXAMPLE = 500
# More stops than any run here makes: a run still waiting after these never ends.
MOST_STOPS = 8
BILLING_FORMAT = {"type": "date", "format": "%d/%m/%Y"}
BILLING_REASON = "Billing is on the first of each month."
WARNED_REASON = "Checked; the numbers are as expected."
ORDER_PREDICTORS = ["site", "channel", "priority", "items", "distance_km", "travel_minutes",
                    "fuel_cost"]
EFFECTS_TARGETS = ["late", "order_value"]
GRAPH = "causal-graph-1"
# What effects warns of a dataset with no Unit key: a day's rows of several sites, and the
# Unit key it lacks.
STAFFING_ROWS_A_DAY = "staffing has more than one row on"
STAFFING_HAS_NO_UNIT_KEY = "staffing has no Unit key"
STEP_TIMES_FILE = "packet/table/run-summary.csv"
EXPERIMENT_FACTORS = ["channel", "priority"]
FORECAST_WEEKS = 13


@dataclasses.dataclass
class Ran:
    """A run done to its end: the run, its Workflow, what each call printed, its Report, and
    the runner's record of each step's time and memory."""

    run: Run
    workflow: str
    printed: list[str]

    @property
    def folder(self) -> Path:
        return self.run._folder

    @property
    def report_file(self) -> Path:
        return self.folder / "report.html"

    @property
    def text(self) -> str:
        return self.report_file.read_text(encoding="utf-8")

    @property
    def step_times(self) -> list[dict[str, object]]:
        record = json.loads((self.folder / RECORD_FILE).read_text(encoding="utf-8"))
        return record["step_times"]


# --- How a person runs a Workflow ------------------------------------------------------------


def printed_by(call: Callable[[], object]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def new_run(study: Study, workflow: str, name: str) -> Run:
    """A new run of `workflow` in `study`, started quietly."""
    started = []
    printed_by(lambda: started.append(study.new_run(workflow, name)))
    return started[0]


def edit_run_file(run: Run, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    path = run._folder / "run.json"
    content = run_file.read_run_file(path)
    change(content)
    run_file.write_run_file(content, path)


def apply_dashboard_edit(run: Run, change: Callable[[dict[str, object]], None]) -> str:
    """Change the run's Run file as the Dashboard does: the edit saved as `run.edit.json` with
    the hash of the Run file it read, then applied with `apply_edit`; return what it printed."""
    path = run._folder / "run.json"
    current = run_file.read_run_file(path)
    proposed = json.loads(json.dumps(current))
    change(proposed)
    edit = run._folder / "run.edit.json"
    edit.write_text(json.dumps({"base_hash": run_file.hash_of(current), "run_file": proposed}),
                    encoding="utf-8")
    return printed_by(lambda: run.apply_edit(edit))


def answer_what_waits(run: Run) -> None:
    """Accept every Proposal that needs no reason, change the day-or-month date to day first,
    and accept each warned Proposal with a reason, as the README walks them."""
    printed_by(run.accept_all)
    content = run_file.read_run_file(run._folder / "run.json")
    for proposal in content["proposals"]:
        if proposal["id"] in content["decisions"]:
            continue
        if proposal["id"] == "type:billing_date":
            printed_by(lambda: run.decide("type:billing_date", BILLING_FORMAT,
                                          reason=BILLING_REASON))
        elif proposal["warn"]:
            printed_by(lambda proposal=proposal: run.decide(proposal["id"], "accept",
                                                            reason=WARNED_REASON))


def go_to_the_end(run: Run, workflow: str, *,
                  answer: Callable[[Run], None] = answer_what_waits) -> Ran:
    """Call `go`, then use `answer` at each stop until the run is done."""
    printed = []
    for _ in range(MOST_STOPS):
        printed.append(printed_by(run.go))
        if "The run is done" in printed[-1]:
            return Ran(run=run, workflow=workflow, printed=printed)
        answer(run)
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


@contextlib.contextmanager
def fewer_resamples() -> Iterator[None]:
    """The suite's bootstraps at RESAMPLES resamples, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", RESAMPLES)
        yield


# --- Each run, made once ----------------------------------------------------------------------


def name_the_orders(content: dict[str, object]) -> None:
    content["inputs"]["raw_data_sources"] = ["orders.zip"]
    content["split"]["date_column"] = "order_date"


def name_the_staffing(content: dict[str, object]) -> None:
    content["inputs"]["raw_data_sources"] = ["staffing-1.csv", "staffing-2.csv"]
    content["split"]["date_column"] = "date"


def explore_the_orders(content: dict[str, object]) -> None:
    content["objective"]["question"] = "What goes with an order's value, and with its lateness?"
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": ORDER_PREDICTORS, "notes": ""},
        {"target": "late", "predictors": ["site", "channel", "priority", "items"],
         "notes": ""}]
    content["objective"]["hypotheses"] = [
        {"target": "order_value", "predictors": ["priority"],
         "claim": "Orders of higher priority are worth more.", "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["columns"]["grouping_columns"] = ["site"]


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


@pytest.fixture(scope="module")
def study(tmp_path_factory: pytest.TempPathFactory) -> Study:
    return eh.example_study(tmp_path_factory.mktemp("end-to-end") / "practice")


@pytest.fixture(scope="module")
def prepared(study: Study) -> Ran:
    run = new_run(study, "prepare", "orders")
    applied = apply_dashboard_edit(run, name_the_orders)
    assert "raw_data_sources" in applied
    return go_after_report_interruption(run, "prepare")


@pytest.fixture(scope="module")
def staffing_prepared(study: Study, prepared: Ran) -> Ran:
    run = new_run(study, "prepare", "staffing")
    edit_run_file(run, name_the_staffing)
    return go_after_report_interruption(run, "prepare")


@pytest.fixture(scope="module")
def explored(study: Study, prepared: Ran) -> Ran:
    run = new_run(study, "explore", "orders")
    edit_run_file(run, explore_the_orders)
    with fewer_resamples():
        return go_after_report_interruption(run, "explore")


def name_described_orders(content: dict[str, object]) -> None:
    """Describe the Clean orders with the same Grouping column and date at each size."""
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["columns"]["grouping_columns"] = ["site"]
    content["columns"]["period_columns"] = ["order_date"]


@pytest.fixture(scope="module")
def described(study: Study, prepared: Ran) -> Ran:
    run = new_run(study, "describe", "orders")
    edit_run_file(run, name_described_orders)
    with fewer_resamples():
        return go_after_report_interruption(run, "describe")


@pytest.fixture(scope="module")
def searched(study: Study, prepared: Ran) -> Ran:
    run = new_run(study, "periods", "busy-weeks")
    edit_run_file(run, search_the_orders)
    return go_after_report_interruption(run, "periods")


@pytest.fixture(scope="module")
def estimated(study: Study, prepared: Ran, staffing_prepared: Ran) -> Ran:
    write_causal_graph(staffing_graph(), study._folder)
    run = new_run(study, "effects", "staffing")
    edit_run_file(run, estimate_staffing)
    return go_after_report_interruption(run, "effects")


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


@pytest.fixture(scope="module")
def experimented(study: Study, prepared: Ran) -> Ran:
    run = new_run(study, "experiment", "channel-and-priority")
    edit_run_file(run, experiment_on_the_orders)
    with fewer_resamples():
        return go_after_report_interruption(run, "experiment")


def forecast_the_orders(content: dict[str, object]) -> None:
    content["objective"]["question"] = ("What will each site's orders be worth in the weeks "
                                        "ahead?")
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["forecast"].update(date="order_date", group="site", horizon=FORECAST_WEEKS,
                               measures=[{"measure": "order_value", "how": "sum"}])


@pytest.fixture(scope="module")
def forecasted(study: Study, prepared: Ran) -> Ran:
    run = new_run(study, "forecast", "site-values")
    edit_run_file(run, forecast_the_orders)
    return go_after_report_interruption(run, "forecast")


# Each run the file makes, by its fixture, and the Workflow it runs.
WORKFLOW_OF_EACH_RUN = {"prepared": "prepare", "staffing_prepared": "prepare",
                        "described": "describe", "explored": "explore", "searched": "periods",
                        "estimated": "effects", "experimented": "experiment",
                        "forecasted": "forecast"}
EVERY_RUN = list(WORKFLOW_OF_EACH_RUN)


def run_named(request: pytest.FixtureRequest, name: str) -> Ran:
    """The run the fixture `name` made, once for the file."""
    return request.getfixturevalue(name)


# --- Every Report -----------------------------------------------------------------------------


def test_the_runs_take_in_every_workflow() -> None:
    assert set(WORKFLOW_OF_EACH_RUN.values()) == set(workflows.WORKFLOWS)
    assert set(workflows.WORKFLOWS) <= set(workflows.BUILT_WORKFLOWS)


@pytest.mark.parametrize("name", EVERY_RUN)
def test_each_run_is_of_its_workflow(request: pytest.FixtureRequest, name: str) -> None:
    done = run_named(request, name)
    assert done.workflow == WORKFLOW_OF_EACH_RUN[name]
    assert done.folder.name.startswith(f"run-{done.workflow}-")


@pytest.mark.parametrize("name", EVERY_RUN)
def test_each_report_passes_every_report_check(request: pytest.FixtureRequest,
                                               name: str) -> None:
    done = run_named(request, name)
    assert report_checks.problems_in_report(done.report_file,
                                            is_effects=done.workflow == "effects") == []


@pytest.mark.parametrize("name", EVERY_RUN)
def test_every_citation_and_packet_link_opens_its_file(request: pytest.FixtureRequest,
                                                       name: str) -> None:
    done = run_named(request, name)
    links = re.findall(r'href="(packet/[^"]+)"', done.text)
    assert links
    assert report_checks.unresolved_citations_in(done.text, done.folder) == []
    assert all((done.folder / link).is_file() for link in links)


@pytest.mark.parametrize("name", EVERY_RUN)
def test_each_report_lists_every_step_s_run_time_and_memory_peak(
        request: pytest.FixtureRequest, name: str) -> None:
    done = run_named(request, name)
    steps = [step.function.__name__ for step in workflows.WORKFLOWS[done.workflow].steps]
    with (done.folder / STEP_TIMES_FILE).open(encoding="utf-8", newline="") as file:
        listed = list(csv.DictReader(file))
    assert {row["step"] for row in listed} == set(steps)
    assert all(float(row["seconds"]) >= 0 and float(row["memory_peak_mib"]) >= 0
               for row in listed)
    assert STEP_TIMES_FILE in done.text


@pytest.mark.parametrize("name", EVERY_RUN)
def test_every_step_keeps_far_under_the_memory_budget_on_the_example(
        request: pytest.FixtureRequest, name: str) -> None:
    for entry in run_named(request, name).step_times:
        assert entry["memory_peak_mib"] < MOST_MIB_ON_THE_EXAMPLE, entry


# --- Each Workflow's run ----------------------------------------------------------------------


def test_prepare_writes_each_clean_dataset_the_later_runs_read(
        study: Study, prepared: Ran, staffing_prepared: Ran, explored: Ran, searched: Ran,
        estimated: Ran) -> None:
    folder = study._folder
    assert (folder / "clean-orders-1").is_dir()
    assert (folder / "clean-staffing-1").is_dir()
    for later in (explored, searched):
        assert "Clean datasets: clean-orders-1." in later.text
    assert "Clean datasets: clean-staffing-1, clean-orders-1;" in estimated.text


def test_explore_finds_the_lead_planted_at_harbour(explored: Ran) -> None:
    assert "site = harbour" in explored.text
    assert "Partial Lead for qualitative research" in explored.text


def test_periods_takes_the_orders_as_one_period_and_raises_the_harbour_lead(
        searched: Ran) -> None:
    # The orders carry no planted Periods, so each search's timeline test keeps none; no
    # Period column is proposed, so no Derived set is written.
    assert "the data are taken as one Period" in searched.text
    leads = packet_rows(searched, "table/leads-clean-orders-1-order_value-site.csv")
    assert "site = harbour" in {row["segment"] for row in leads}
    assert not list(searched.folder.parent.glob("periods-*"))


def test_effects_gives_each_order_its_own_site_s_staff_with_no_keyless_warning(
        estimated: Ran) -> None:
    assert "If the drawn graph is right" in estimated.text
    # staffing is keyed by order_id, so no Unit takes another site's row of the day.
    assert STAFFING_ROWS_A_DAY not in estimated.text
    assert STAFFING_HAS_NO_UNIT_KEY not in estimated.text
    run = run_file.read_run_file(estimated.folder / "run.json")
    assert not any(proposal["id"].startswith("calendar_node:")
                   for proposal in run["proposals"])
    # Every order counted at orders has its own staffing row counted too.
    nodes = {row["Node"]: row for row in packet_rows(estimated, "table/units-by-node.csv")}
    assert nodes["staffing"]["Unit key"] == "order_id"
    assert (nodes["staffing"]["Units with an event counted"]
            == nodes["orders"]["Units with an event counted"])


def test_experiment_reads_every_order_and_cuts_no_split(experimented: Ran) -> None:
    text = re.sub(r"\s+", " ", experimented.text)
    assert ("experiment read every row of the Clean dataset <code>clean-orders-1</code>: "
            "no Split is cut") in text
    for factor in EXPERIMENT_FACTORS:
        assert factor in text


def test_forecast_cuts_its_own_split_from_the_weeks_of_the_orders(forecasted: Ran) -> None:
    text = re.sub(r"\s+", " ", forecasted.text)
    assert "forecast read every row of the Clean dataset <code>clean-orders-1</code>" in text
    assert "It cuts its own Split from the weeks, never from the Clean dataset" in text
    assert "harbour" in text  # one of the sites it forecasts, by name


def packet_rows(done: Ran, path: str) -> list[dict[str, str]]:
    """A table Artifact in the run's Data packet, one dict of text per row."""
    with (done.folder / "packet" / path).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


# --- A run stopped inside a step, and run again -----------------------------------------------


class Stopped(Exception):
    """The kernel stopping mid-step, as a person's interrupt or a full memory stops it."""


def go_after_report_interruption(run: Run, workflow: str) -> Ran:
    """Stop after the last checkpoint, before the first Report is written, and resume."""
    def stop_before_report(*args: object, **kwargs: object) -> None:
        raise Stopped("before the Report")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(runner, "_write_report", stop_before_report)
        with pytest.raises(Stopped, match="before the Report"):
            go_to_the_end(run, workflow)
    done = Ran(run=run, workflow=workflow, printed=[])
    assert not done.report_file.exists()
    record = done.folder / RECORD_FILE
    saved = record.read_bytes()
    resumed = go_to_the_end(run, workflow)
    assert "Report rebuilt; no step ran." in resumed.printed[0]
    assert record.read_bytes() == saved
    return resumed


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


# The Run plan's time estimate, its sentence and its table, which read the Study's earlier
# finished runs: a run made after another of its Workflow estimates a time where the first
# could only give each step's share of the work.
ESTIMATE_SENTENCE = re.compile(
    r"(?:The Study holds no finished run of this Workflow yet that counted its steps&#x27;"
    r"|The Run plan can&#x27;t estimate yet\.)[^<]*?"
    r"The shares use rough operation counts at this run&#x27;s sizes \([^<]*?\)\."
    r"|The Run plan estimates about [^<]*?"
    r"and the range runs from its fastest to its slowest\.")
ESTIMATE_TABLE = re.compile(
    r'<div class="artifact-table numbers"><p><b>table:run-plan-estimate</b>.*?</div></div>',
    re.DOTALL)
# The Search plan's allowance and the fits it plans, read at the seconds per operation of the
# Study's latest finished run of the Workflow.
SEARCH_ALLOWANCE = re.compile(
    r"At the seconds per operation of this Workflow&#x27;s latest finished run in the Study, "
    r"it allows about [^<]*? model fits\.")


def comparable_text_of(done: Ran) -> str:
    """The Report's text with what differs from run to run taken out: the run's own name and
    folder, its Run summary, whose times differ every run, and the Run plan's time estimate
    and the Search plan's allowance, which differ with the runs the Study held before it."""
    text = done.text.replace(done.folder.name, "<run>")
    text = ESTIMATE_SENTENCE.sub("<estimate>", text)
    text = SEARCH_ALLOWANCE.sub("<allowance>", text)
    text = ESTIMATE_TABLE.sub("<estimate table>", text)
    return re.sub(r'<section id="run-times-and-versions">.*?</section>', "", text,
                  flags=re.DOTALL)


@pytest.mark.parametrize("name", EVERY_RUN)
def test_each_report_rebuilds_from_checkpoints(
        request: pytest.FixtureRequest, name: str) -> None:
    done = run_named(request, name)
    before = comparable_text_of(done)
    record = done.folder / RECORD_FILE
    previous_record = record.read_bytes()
    assert "Report rebuilt; no step ran." in printed_by(done.run.go)
    assert record.read_bytes() == previous_record
    assert comparable_text_of(done) == before


def test_a_run_stopped_inside_a_step_carries_on_and_writes_the_same_report(
        study: Study, estimated: Ran) -> None:
    run = new_run(study, "effects", "staffing")
    edit_run_file(run, estimate_staffing)
    answered = run_file.read_run_file(estimated.folder / "run.json")["decisions"]
    edit_run_file(run, lambda content: content.update(decisions=answered))
    with stopped_at("effects", "node_effects", "order_value"), pytest.raises(Stopped):
        printed_by(run.go)
    assert not (run._folder / "report.html").is_file()
    resumed = go_to_the_end(run, "effects")
    assert "late: done before, kept from its Checkpoint." in resumed.printed[0]
    assert comparable_text_of(resumed) == comparable_text_of(estimated)


STAGE_FITS_BEFORE_THE_STOP = 2
# The narrow explore both runs of the stopped search's test make: one Target, one model and a
# small budget, so each spends little beyond its guided search's stage fits, which its
# stand-ins make whatever models the suite names.
NARROW_SUITE = {"only": ["ols"], "budget": "2 minutes", "interaction_models": 1}


def explore_the_orders_narrowly(content: dict[str, object]) -> None:
    content["objective"]["question"] = "What goes with an order's value?"
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": ["site", "channel", "priority", "items"],
         "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["suite"].update(NARROW_SUITE)


@contextlib.contextmanager
def stopped_mid_search(fits: int) -> Iterator[None]:
    """The guided search stopping after `fits` of its stage fits, as a person's interrupt
    stops it, for as long as the block runs."""
    real = search.run_search

    def stopping(*args: object, fit_stage: Callable[..., object], **kwargs: object) -> object:
        fitted = 0

        def fit_then_stop(*fit_args: object) -> object:
            nonlocal fitted
            if fitted == fits:
                raise Stopped(f"stopped mid-search after {fits} stage fits")
            fitted += 1
            return fit_stage(*fit_args)
        return real(*args, fit_stage=fit_then_stop, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(search, "run_search", stopping)
        yield


def decided_on_any_day(done: Ran) -> str:
    """`comparable_text_of` the run, the days its Decisions were given set aside: two runs
    answered at their stops may answer on either side of midnight."""
    text = comparable_text_of(done)
    decisions = run_file.read_run_file(done.folder / "run.json")["decisions"]
    for day in {decision["date"] for decision in decisions.values()}:
        text = re.sub(rf"(</b> on |<td>){re.escape(day)}\b", r"\1<day>", text)
    return text


def test_explore_stopped_mid_search_carries_on_and_writes_the_same_report(
        study: Study, prepared: Ran) -> None:
    # Two narrow explore runs started the same way, one never stopped and one stopped
    # mid-search: each with its Decisions answered at its stops, since Decisions given before
    # the first go change which stages the search tries, and its plans reading no earlier
    # finished run's rates, since its Search plan's fits follow them.
    with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(run_plan, "earlier_rates", lambda *args: [])
        never_stopped = new_run(study, "explore", "narrow")
        edit_run_file(never_stopped, explore_the_orders_narrowly)
        unstopped = go_to_the_end(never_stopped, "explore")
        run = new_run(study, "explore", "narrow")
        edit_run_file(run, explore_the_orders_narrowly)
        with (stopped_mid_search(STAGE_FITS_BEFORE_THE_STOP),
              pytest.raises(Stopped, match="mid-search")):
            go_to_the_end(run, "explore")
        assert not (run._folder / "report.html").is_file()
        resumed = go_to_the_end(run, "explore")
    assert "done before, kept from its Checkpoint." in resumed.printed[0]
    assert decided_on_any_day(resumed) == decided_on_any_day(unstopped)


# --- A Dashboard edit -------------------------------------------------------------------------


def test_a_dashboard_edit_changes_what_the_next_go_does(study: Study, estimated: Ran) -> None:
    run = new_run(study, "effects", "staffing-by-priority")
    edit_run_file(run, estimate_staffing)
    first = go_to_the_end(run, "effects")
    assert "site = harbour" in first.text
    printed = apply_dashboard_edit(run, lambda content: content["columns"].update(
        grouping_columns=["priority"]))
    assert "grouping_columns" in printed
    # The Run plan's Decision went stale with the change, so the next go stops there again.
    again = printed_by(run.go)
    assert "run-plan" in again and "The run is done" not in again
    # Its estimates are made again, so the Confirmation part opens a second time, and says so.
    with pytest.warns(UserWarning, match="opened 2 times"):
        edited = go_to_the_end(run, "effects")
    assert "priority = High" in edited.text
    assert "site = harbour" not in edited.text
