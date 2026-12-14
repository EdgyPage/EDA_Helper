"""End to end: all seven Workflows run on one example Study (`eh.example_study`), as a person
runs them, each through its real steps and its real Report.

- **prepare**, twice: the orders (`orders.zip`), as the README's tutorial prepares them, its
  blocks followed in order (`explore_walks.prepared_example`): `go`, `accept_all`, a Decision
  on the day-or-month date and one on the Split, to its Clean dataset `clean-orders-1`; and
  the staffing files, to `clean-staffing-1`.
- **explore** on `clean-orders-1`, the tutorial's run (`explore_walks.explored_study`), its
  Run file written through a Dashboard edit (`run.edit.json`, applied with `apply_edit`): two
  Targets, a number and a yes/no, a declared hypothesis, site as the Grouping column and its
  search at the Run file's default.
- **describe** on `clean-orders-1`: the columns, their associations and weekly charts.
- **periods** on `clean-orders-1`, along `order_date`, site the Grouping column.
- **effects** on both Clean datasets, under a Causal graph from staffing to orders, both
  Targets. The staffing names each order by its Unit key, so each order takes its own site's
  staff.
- **experiment** on `clean-orders-1`: channel and priority as its Factors, order_value its
  Target, a declared hypothesis on priority; it reads every row and cuts no Split.
- **forecast** on `clean-orders-1`: each site's order value summed week by week, 13 weeks
  ahead, cut into its own Split of the weeks.

Each run is a full walk of `explore_walks`, one per Workflow (`example-<workflow>`), shared
with the other tests that read the example at its full size: the orders prepared once, and
each later Workflow run on a copy of that Study, the staffing prepared in effects' walk. Each
run after the tutorial's two was stopped after its last Checkpoint, before its first Report,
and resumed. Each Report
passes every check of `report_checks.py` (every Citation and every other packet link opening
its file among them), and lists each step's run time and memory peak. Each finished run
rebuilds the same Report from its checkpoints. The resume and edit runs are on the small
example (`explore_walks.estimated_small_example`: a tenth of the orders, the staffing prepared
and effects run): a second effects run resumes inside a step; of two narrow explore runs, one
stops in the middle of its guided search and resumes to the other's Report; and a third
effects run takes a Dashboard edit.

The example Study's Periods are never kept by the timeline's test (its blocks of neighbouring
weeks are long), so periods proposes no Period column and writes no Derived set on it.

Each walk is copied in once for the file, and the whole file runs on one pytest-xdist worker
(`--dist loadscope`, in `pyproject.toml`). The suite's bootstraps draw
`explore_walks.RESAMPLES` resamples here rather than 2,000, as every example run of the suite
does; the steps are the real ones. The wide Study's memory checks are in
`test_memory_budget.py`.
"""

from __future__ import annotations

import contextlib
import csv
import dataclasses
import functools
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

import report_checks
from eda_helper import run_file, run_plan, workflows
from eda_helper.records import StepInputs, StepResult
from eda_helper.run import RECORD_FILE, Run
from eda_helper.study import Study
from explore_walks import (apply_dashboard_edit, decide_the_dates, edit_run_file,
                           estimate_staffing, estimated_small_example, EXPERIMENT_FACTORS,
                           explored_study, fewer_resamples, go_to_the_end, new_run,
                           opened_run, opened_study, ORDERS_RUNS, prepared_example, printed_by,
                           run_folder_in, Stopped, STUDY, tutorial_run_file,
                           walked_study)
from test_steps_explore_search import StoppedSearch, stage_fits_counted

# The most memory, in MiB, any step's piece may peak at on the example's 50,000 orders: far
# under the 1 GB in-use budget, which test_memory_budget.py measures on the wide Study.
MOST_MIB_ON_THE_EXAMPLE = 500
# What effects warns of a dataset with no Unit key: a day's rows of several sites, and the
# Unit key it lacks.
STAFFING_ROWS_A_DAY = "staffing has more than one row on"
STAFFING_HAS_NO_UNIT_KEY = "staffing has no Unit key"
STEP_TIMES_FILE = "packet/table/run-summary.csv"


@dataclasses.dataclass
class Ran:
    """A run done to its end: the run and its Workflow, its Report, and the runner's record of
    each step's time and memory."""

    run: Run
    workflow: str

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


def ran(study_folder: Path, workflow: str, name: str) -> Ran:
    """The first run of `workflow` named `name` in the Study in `study_folder`, opened."""
    return Ran(run=opened_run(study_folder, f"run-{workflow}-{name}-1"), workflow=workflow)


def walk_folder(factory: pytest.TempPathFactory, workflow: str) -> Path:
    """A new folder for the Study of `workflow`'s full walk."""
    return factory.mktemp(workflow) / STUDY


# --- Each run, a full walk copied in once ---------------------------------------------------


def walked_run(factory: pytest.TempPathFactory, walk: str) -> Ran:
    """The run of the full walk named `walk` (`walked_study`), copied in."""
    orders_run = ORDERS_RUNS[walk]
    folder = walked_study(factory, walk, walk_folder(factory, orders_run.workflow))
    return ran(folder, orders_run.workflow, orders_run.name)


@pytest.fixture(scope="module")
def study(tmp_path_factory: pytest.TempPathFactory) -> Study:
    """effects' Study: the orders and the staffing prepared, the Causal graph drawn and
    effects run."""
    return opened_study(walked_study(tmp_path_factory, "example-effects",
                                     walk_folder(tmp_path_factory, "effects")))


@pytest.fixture(scope="module")
def prepared(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    folder = prepared_example(tmp_path_factory, walk_folder(tmp_path_factory, "prepare"))
    return ran(folder, "prepare", "orders")


@pytest.fixture(scope="module")
def staffing_prepared(study: Study) -> Ran:
    return ran(study._folder, "prepare", "staffing")


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    folder = explored_study(tmp_path_factory, walk_folder(tmp_path_factory, "explore"))
    return Ran(run=opened_run(folder, run_folder_in(folder).name), workflow="explore")


@pytest.fixture(scope="module")
def described(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    return walked_run(tmp_path_factory, "example-describe")


@pytest.fixture(scope="module")
def searched(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    return walked_run(tmp_path_factory, "example-periods")


@pytest.fixture(scope="module")
def estimated(study: Study) -> Ran:
    return ran(study._folder, "effects", ORDERS_RUNS["example-effects"].name)


@pytest.fixture(scope="module")
def experimented(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    return walked_run(tmp_path_factory, "example-experiment")


@pytest.fixture(scope="module")
def forecasted(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    return walked_run(tmp_path_factory, "example-forecast")


@pytest.fixture(scope="module")
def small_study(tmp_path_factory: pytest.TempPathFactory) -> Study:
    """effects' Study on the small example (`estimated_small_example`), for the resume and edit
    runs."""
    return opened_study(estimated_small_example(tmp_path_factory,
                                                walk_folder(tmp_path_factory, "small")))


@pytest.fixture(scope="module")
def small_estimated(small_study: Study) -> Ran:
    """effects' run in `small_study`: the run the resume and edit runs are compared with."""
    return ran(small_study._folder, "effects", ORDERS_RUNS["example-effects"].name)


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


def unwritten_by(block: dict[str, dict[str, object]], content: dict[str, object]
                 ) -> list[str]:
    """Each value of `block` the Run file `content` doesn't hold as the block writes it."""
    return [f"{section}.{key}" for section, values in block.items()
            for key, value in values.items() if content[section][key] != value]


@pytest.mark.parametrize(("name", "section"), [("prepared", "split"),
                                               ("explored", "objective")])
def test_prepare_and_explore_are_the_runs_the_readme_tutorial_walks(
        request: pytest.FixtureRequest, name: str, section: str) -> None:
    done = run_named(request, name)
    content = run_file.read_run_file(done.folder / "run.json")
    assert unwritten_by(tutorial_run_file(section), content) == []


def test_explore_has_two_targets_a_declared_hypothesis_and_site_as_its_grouping(
        explored: Ran) -> None:
    content = run_file.read_run_file(explored.folder / "run.json")
    assert len(content["objective"]["targets"]) >= 2
    assert content["objective"]["hypotheses"]
    assert content["columns"]["grouping_columns"] == ["site"]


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
        small_study: Study, small_estimated: Ran) -> None:
    run = new_run(small_study._folder, "effects", "staffing")
    edit_run_file(run._folder, estimate_staffing)
    answered = run_file.read_run_file(small_estimated.folder / "run.json")["decisions"]
    edit_run_file(run._folder, lambda content: content.update(decisions=answered))
    with stopped_at("effects", "node_effects", "order_value"), pytest.raises(Stopped):
        printed_by(run.go)
    assert not (run._folder / "report.html").is_file()
    printed = go_to_the_end(run, decide_the_dates)
    assert "late: done before, kept from its Checkpoint." in printed[0]
    assert comparable_text_of(Ran(run, "effects")) == comparable_text_of(small_estimated)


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


def decided_on_any_day(done: Ran) -> str:
    """`comparable_text_of` the run, the days its Decisions were given set aside: two runs
    answered at their stops may answer on either side of midnight."""
    text = comparable_text_of(done)
    decisions = run_file.read_run_file(done.folder / "run.json")["decisions"]
    for day in {decision["date"] for decision in decisions.values()}:
        text = re.sub(rf"(</b> on |<td>){re.escape(day)}\b", r"\1<day>", text)
    return text


def test_explore_stopped_mid_search_carries_on_and_writes_the_same_report(
        small_study: Study) -> None:
    # Two narrow explore runs started the same way, one never stopped and one stopped
    # mid-search: each with its Decisions answered at its stops, since Decisions given before
    # the first go change which stages the search tries, and its plans reading no earlier
    # finished run's rates, since its Search plan's fits follow them.
    with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(run_plan, "earlier_rates", lambda *args: [])
        never_stopped = new_run(small_study._folder, "explore", "narrow")
        edit_run_file(never_stopped._folder, explore_the_orders_narrowly)
        with stage_fits_counted() as whole:
            go_to_the_end(never_stopped, decide_the_dates)
        unstopped = Ran(never_stopped, "explore")
        run = new_run(small_study._folder, "explore", "narrow")
        edit_run_file(run._folder, explore_the_orders_narrowly)
        with (stage_fits_counted(stop_after=STAGE_FITS_BEFORE_THE_STOP),
              pytest.raises(StoppedSearch, match="mid-search")):
            go_to_the_end(run, decide_the_dates)
        assert not (run._folder / "report.html").is_file()
        with stage_fits_counted() as after:
            printed = go_to_the_end(run, decide_the_dates)
        resumed = Ran(run, "explore")
    assert "done before, kept from its Checkpoint." in printed[0]
    assert after.made == whole.made - STAGE_FITS_BEFORE_THE_STOP, (
        "the stage fits made before the stop, kept from their Checkpoints")
    assert decided_on_any_day(resumed) == decided_on_any_day(unstopped)


# --- A Dashboard edit -------------------------------------------------------------------------


def test_a_dashboard_edit_changes_what_the_next_go_does(small_study: Study) -> None:
    run = new_run(small_study._folder, "effects", "staffing-by-priority")
    edit_run_file(run._folder, estimate_staffing)
    go_to_the_end(run, decide_the_dates)
    first = Ran(run, "effects")
    assert "site = harbour" in first.text
    printed = apply_dashboard_edit(run, lambda content: content["columns"].update(
        grouping_columns=["priority"]))
    assert "grouping_columns" in printed
    # The Run plan's Decision went stale with the change, so the next go stops there again.
    again = printed_by(run.go)
    assert "run-plan" in again and "The run is done" not in again
    # Its estimates are made again, so the Confirmation part opens a second time, and says so.
    with pytest.warns(UserWarning, match="opened 2 times"):
        go_to_the_end(run, decide_the_dates)
    edited = Ran(run, "effects")
    assert "priority = High" in edited.text
    assert "site = harbour" not in edited.text
