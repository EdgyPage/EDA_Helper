"""End to end: all seven Workflows run on one example Study (`eh.example_study`), as a person
runs them, each through its real steps and its real Report, one test file a Workflow
(`test_end_to_end_<workflow>.py`), and what those files share.

- **prepare**, twice: the orders (`orders.zip`), as the README's tutorial prepares them, its
  blocks followed in order (`explore_walks.prepared_example`): `go`, `accept_all`, a Decision
  on the day-or-month date and one on the Split, to its Clean dataset `clean-orders-1`; and
  the staffing files, to `clean-staffing-1`, in effects' walk, so effects' file reads it.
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
file reads only its Workflow's walk and the prepare walk it builds on, so each full walk's
readers go to a shard of their own. Each run after the tutorial's two was stopped after its
last Checkpoint, before its first Report, and resumed. Each Report passes every check of
`report_checks.py` (every Citation and every other packet link opening its file among them),
and lists each step's run time and memory peak. Each finished run rebuilds the same Report
from its checkpoints: these tests are defined here, and each file runs them on the runs it
names in its `RUNS` (`pytest_generate_tests`). The resume and edit runs are on the small
example, a tenth of the orders: in effects' file, on its effects walk
(`explore_walks.estimated_small_example`: the staffing prepared and effects run), a second
effects run resumes inside a step and a third takes a Dashboard edit; in explore's, on its
prepare walk (`explore_walks.prepared_small_example`), of two narrow explore runs, one stops
in the middle of its guided search and resumes to the other's Report.

The example Study's Periods are never kept by the timeline's test (its blocks of neighbouring
weeks are long), so periods proposes no Period column and writes no Derived set on it.

Each walk is copied in once for its file, and each file runs on one pytest-xdist worker
(`--dist loadscope`, in `pyproject.toml`). The suite's bootstraps draw
`explore_walks.RESAMPLES` resamples here rather than 2,000, as every example run of the suite
does; the steps are the real ones. The wide Study's memory checks are in
`test_memory_budget.py`.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import re
from pathlib import Path

import pytest

import report_checks
from eda_helper import run_file, workflows
from eda_helper.run import RECORD_FILE, Run
from eda_helper.study import Study
from explore_walks import (estimated_small_example, opened_run, opened_study, ORDERS_RUNS,
                           printed_by, STUDY, tutorial_run_file, walked_study)
from test_report_run import how_this_run_ran_problems
from test_report_run_log import how_this_run_decided_problems

# The most memory, in MiB, any step's piece may peak at on the example's 50,000 orders: far
# under the 1 GB in-use budget, which test_memory_budget.py measures on the wide Study.
MOST_MIB_ON_THE_EXAMPLE = 500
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
        return report_checks.report_path(self.folder)

    @property
    def text(self) -> str:
        return report_checks.published_text(self.folder)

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


def walked_run(factory: pytest.TempPathFactory, walk: str) -> Ran:
    """The run of the full walk named `walk` (`walked_study`), copied in."""
    orders_run = ORDERS_RUNS[walk]
    folder = walked_study(factory, walk, walk_folder(factory, orders_run.workflow))
    return ran(folder, orders_run.workflow, orders_run.name)


def small_example_study(factory: pytest.TempPathFactory) -> Study:
    """effects' Study on the small example (`estimated_small_example`), for effects' resume
    and edit runs."""
    return opened_study(estimated_small_example(factory, walk_folder(factory, "small")))


def packet_rows(done: Ran, path: str) -> list[dict[str, str]]:
    """A table Artifact in the run's Data packet, one dict of text per row."""
    published = report_checks.publication_folder(done.folder)
    with (published / "packet" / path).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def unwritten_by(block: dict[str, dict[str, object]], content: dict[str, object]
                 ) -> list[str]:
    """Each value of `block` the Run file `content` doesn't hold as the block writes it."""
    return [f"{section}.{key}" for section, values in block.items()
            for key, value in values.items() if content[section][key] != value]


def tutorial_unwritten(done: Ran, section: str) -> list[str]:
    """Each value of the README tutorial's `section` block `done`'s Run file doesn't hold."""
    content = run_file.read_run_file(done.folder / "run.json")
    return unwritten_by(tutorial_run_file(section), content)


# Each run the end-to-end files make, by its fixture, and the Workflow it runs: each file names
# its own in its `RUNS`.
WORKFLOW_OF_EACH_RUN = {"prepared": "prepare", "staffing_prepared": "prepare",
                        "described": "describe", "explored": "explore", "searched": "periods",
                        "estimated": "effects", "experimented": "experiment",
                        "forecasted": "forecast"}


@pytest.fixture
def named_run(request: pytest.FixtureRequest, name: str) -> Ran:
    """The run the file's fixture `name` made, once for the file: built in the set-up of the
    first test that reads it, so its walk is timed as the test's set-up."""
    return request.getfixturevalue(name)


# The first Run plan uses shipped rates. A later one uses the Study's finished runs.
# Keep the scope of the counted work, the other steps and any extra work in the comparison.
DURATION = r"[\d.,]+ (?:seconds?|minutes?|hours?)"
STUDY_RANGE = rf"about {DURATION} \([\d.,]+ to [\d.,]+\)"
SHIPPED_SHORT = "under a minute on the reference machine"
SHIPPED_RANGE = rf"about {DURATION} on the reference machine \([\d.,]+ to {DURATION}\)"
ESTIMATED_TIME = rf"(?:{SHIPPED_SHORT}|{SHIPPED_RANGE}|under a minute|{STUDY_RANGE})"
COUNTED = r"(?:this run|the [\d,]+ of this run&#x27;s [\d,]+ steps it can count)"
MEDIAN = r"multiplies each step&#x27;s operations by the median of its seconds per operation"
STUDY_MEDIAN = (rf"{MEDIAN} in this Workflow&#x27;s last finished runs in the Study "
                r"\(up to 3\)")
SHIPPED_MEDIAN = rf"{MEDIAN} in the Runtime profile, measured on the reference machine"
ESTIMATE_SENTENCE = re.compile(
    rf"For {COUNTED}, the Run plan estimates "
    rf"(?:{SHIPPED_SHORT}\. It {SHIPPED_MEDIAN}"
    rf"|{SHIPPED_RANGE}\. The middle {SHIPPED_MEDIAN}; the range runs [^.<]+)\. "
    r"A slower or busier computer takes longer\. The Study holds no finished run of this "
    r"Workflow yet; once it does, its runs&#x27; rates replace these\."
    rf"|The Run plan estimates (?:under a minute for {COUNTED}\. It {STUDY_MEDIAN}"
    rf"|{STUDY_RANGE} for {COUNTED}\. The middle {STUDY_MEDIAN}, "
    r"and the range runs from its fastest to its slowest)\.")
# In "How this run ran", only a stated range has an explanation. Keep any limit on
# coverage, whether the reference machine's estimate states a range or not.
STUDY_RATES = r"It used rates from this Study's finished runs for the work it could count\."
SHIPPED_RATES = r"It used rates from the Runtime profile for the work it could count\."
PARTIAL_COVERAGE = r"( for the [\d,]+ of [\d,]+ steps the shipped rates cover)?"
RANGE_EXPLANATION = (r"The range in brackets shows the totals at each step's fastest and "
                     r"slowest recorded times per operation\.")
TOPIC_ESTIMATE = re.compile(
    r"(?:The Run plan|For those it) "
    rf"estimated (?:under a minute\. {STUDY_RATES}"
    rf"|{SHIPPED_SHORT}{PARTIAL_COVERAGE}\. {SHIPPED_RATES}"
    rf"|{STUDY_RANGE}\. {STUDY_RATES} {RANGE_EXPLANATION}"
    rf"|{SHIPPED_RANGE}{PARTIAL_COVERAGE}\. {SHIPPED_RATES} {RANGE_EXPLANATION})"
    r"(?= The steps took )")
ESTIMATE_TABLE = re.compile(
    r'<div class="artifact-table numbers"><p><b>table:run-plan-estimate</b>.*?</div></div>',
    re.DOTALL)
ESTIMATE_CELLS = re.compile(
    r'(?:<td class="num">[\d.,e+-]+</td>){3}'
    r"<td>(?:the reference machine|this Study&#x27;s finished runs)</td>")
# The Search plan's sentences on how long its work should take, at the speed measured in the
# Study's latest finished run of the Workflow.
SEARCH_TIME = re.compile(
    r"At the speed measured in this Workflow&#x27;s latest finished run in the Study, "
    r"[^<]*?(?=One row for each stage)")


WORKFLOWS_WITH_EXPOSURE = {"explore", "effects", "forecast", "periods"}


def assert_prior_exposure(done: Ran, earlier: Ran) -> None:
    """The overview names the earlier run that showed results for these same rows: this run
    itself, where its Report is written again."""
    overview = done.report_file.read_text(encoding="utf-8")
    assert '<a href="#exposure">Prior exposure</a>' in overview
    history = overview.split('<section id="exposure">')[1].split("</section>")[0]
    rows = re.findall(r"<li>(.*?)</li>", history)
    assert len(rows) == len(set(rows))
    said = ", "
    if earlier is done:
        said = " itself, whose Report was written before this one, "
    assert re.search(rf"<li>Run {re.escape(earlier.folder.name)}{said}[^<]+ — possible</li>",
                     history)


def _publication_text_of(done: Ran) -> str:
    """A rebuild keeps its plan and step times. Check the sizes and time spent writing
    this particular Report separately. A rebuild can reuse Topics and have a new baseline."""
    folder = report_checks.publication_folder(done.folder)
    text = report_checks.checked_html_total(done.text, folder)
    text = report_checks.checked_generation_metrics(text, folder)
    text = re.sub(r'<p class="generation-metrics">[^<]*</p>', "", text, count=1)
    text = text.replace(done.folder.name, "<run>")
    if done.workflow in WORKFLOWS_WITH_EXPOSURE:
        text = text.replace('<li><a href="#exposure">Prior exposure</a></li>', "")
        text = re.sub(r'<section id="exposure">.*?</section>\n', "", text, flags=re.DOTALL)
    return text


def comparable_text_of(done: Ran) -> str:
    """Compare separate runs. Check each one's measured times against its own Run summary
    before setting them aside, including the times in the summary's preview caption."""
    assert how_this_run_ran_problems(done.folder, done.workflow) == []
    assert how_this_run_decided_problems(done.folder, done.workflow) == []
    text = _publication_text_of(done)
    text = ESTIMATE_SENTENCE.sub("<estimate>", text)
    text = SEARCH_TIME.sub("<search time> ", text)
    text = ESTIMATE_TABLE.sub(lambda table: ESTIMATE_CELLS.sub("<rates>", table[0]), text)
    text = TOPIC_ESTIMATE.sub(r"The Run plan estimated <time>\1\2.", text)
    text = re.sub(rf"(The Run plan|For those it) estimated {ESTIMATED_TIME}",
                  r"\1 estimated <time>", text)
    text = re.sub(rf"(The steps took|Earlier sittings also spent) {DURATION}", r"\1 <time>",
                  text)
    # The time chart, longest pieces, sittings and memory peak vary with the run.
    summary = (r'<section id="(run-summary|step_times|sittings|inside_steps|memory)">'
               r'.*?</section>')
    return re.sub(summary, r'<section id="\1"></section>', text, flags=re.DOTALL)


# --- Every Report: the tests each file imports, run on its RUNS -------------------------------


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    """Each test defined here, once for each run its file names in its `RUNS`."""
    if metafunc.definition.function.__module__ == __name__:
        metafunc.parametrize("name", metafunc.module.RUNS)


def test_each_run_is_of_its_workflow(named_run: Ran, name: str) -> None:
    assert named_run.workflow == WORKFLOW_OF_EACH_RUN[name]
    assert named_run.folder.name.startswith(f"run-{named_run.workflow}-")


def test_each_report_passes_every_report_check(named_run: Ran) -> None:
    assert report_checks.problems_in_report(named_run.report_file,
                                            is_effects=named_run.workflow == "effects") == []


def test_every_citation_and_packet_link_opens_its_file(named_run: Ran) -> None:
    links = re.findall(r'href="(packet/[^"]+)"', named_run.text)
    assert links
    published = report_checks.publication_folder(named_run.folder)
    assert report_checks.unresolved_citations_in(named_run.text, published) == []
    assert all((published / link).is_file() for link in links)


def test_each_report_lists_every_step_s_run_time_and_memory_peak(named_run: Ran) -> None:
    steps = [step.function.__name__ for step in workflows.WORKFLOWS[named_run.workflow].steps]
    published = report_checks.publication_folder(named_run.folder)
    with (published / STEP_TIMES_FILE).open(encoding="utf-8", newline="") as file:
        listed = list(csv.DictReader(file))
    assert {row["step"] for row in listed} == set(steps)
    assert all(float(row["seconds"]) >= 0 and float(row["memory_peak_mib"]) >= 0
               for row in listed)
    assert STEP_TIMES_FILE in named_run.text


def test_every_step_keeps_far_under_the_memory_budget_on_the_example(named_run: Ran) -> None:
    for entry in named_run.step_times:
        assert entry["memory_peak_mib"] < MOST_MIB_ON_THE_EXAMPLE, entry


def test_each_report_rebuilds_from_checkpoints(named_run: Ran) -> None:
    before = _publication_text_of(named_run)
    inventory = report_checks.saved_report_inventory(named_run.run)
    assert inventory.artifacts
    assert not inventory.dangling_citations
    record = named_run.folder / RECORD_FILE
    previous_record = record.read_bytes()
    assert "Report rebuilt; no step ran." in printed_by(named_run.run.go)
    assert record.read_bytes() == previous_record
    if named_run.workflow in WORKFLOWS_WITH_EXPOSURE:
        assert_prior_exposure(named_run, named_run)
    assert _publication_text_of(named_run) == before
    assert report_checks.saved_report_inventory(named_run.run) == inventory
