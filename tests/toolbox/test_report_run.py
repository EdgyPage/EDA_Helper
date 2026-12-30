"""The Topic "How this run ran" (D12): every Workflow's Report shows its Run summary as a
Topic of its own, beside the full table the evidence library keeps.

It is tested through the Topic every Workflow contributes, rendered from a Run summary made
here, and, through `how_this_run_ran_problems`, on each Workflow's small walk in its own
Report test.
"""

import csv
import os
import platform
import re
from pathlib import Path

import pandas as pd
import pytest
import report_checks

from eda_helper import report, run_plan, workflows
from eda_helper.report_results import RUN_RECORD
from eda_helper.checkpoints import is_inner
from eda_helper.records import ArtifactData, RunSummaryRow, StepInputs, StepResult
from eda_helper.report_pages import Section
from eda_helper.report_topics import TOPICS
from eda_helper.run_summary import (ARTIFACT_ID, REFERENCE_MACHINE, STUDY_RUNS, estimate_text,
                                    now_and_earlier, run_summary_artifact)
from eda_helper.text import duration_text

NAME = "How this run ran"
REPO = Path(workflows.__file__).parents[1]


def topic_key() -> str:
    """The key of the Topic named "How this run ran"."""
    keys = [key for key, topic in TOPICS.items() if topic.name == NAME]
    assert len(keys) == 1, f"TOPICS holds {len(keys)} Topics named {NAME!r}"
    return keys[0]


def _plain(text: str) -> str:
    return " ".join(text.split())


def _time_forms(seconds: float) -> list[str]:
    """How a page may write a time of `seconds`: in seconds, in minutes from one up, or in
    hours from one up. Pieces that sum to half a tenth, such as 5.85, round up or down by the
    order they are added in, so both sides of `seconds` count."""
    sides = (seconds - 1e-6, seconds + 1e-6)
    if seconds >= 3600:
        return [duration_text(side / 3600, "hour") for side in sides]
    return [duration_text(side / size, unit) for side in sides
            for size, unit in ((1, "second"), (60, "minute"))]


def test_a_time_on_a_rounding_edge_is_read_either_way() -> None:
    assert {"5.8 seconds", "5.9 seconds"} <= set(_time_forms(5.85))
    assert set(_time_forms(5.87)) == {"5.9 seconds", "0.1 minutes"}


def _user_name() -> str:
    """The user running the tests, read as `getpass.getuser` reads it, from the first of its
    environment variables that is set (the code audit refuses an import of `getpass`)."""
    names = [os.environ.get(variable, "") for variable in ("LOGNAME", "USER", "LNAME",
                                                            "USERNAME")]
    return next((name for name in names if name), "")


def _computer_names() -> list[str]:
    """What would name the computer that ran the tests: its network name and its user."""
    return [name for name in (platform.node(), _user_name()) if len(name) > 2]


def _run_summary_lines(run_folder: Path) -> pd.DataFrame:
    """The run's Run summary, as the runner wrote it into the Data packet beside the run."""
    with (run_folder / "packet" / "table" / "run-summary.csv").open(
            encoding="utf-8", newline="") as file:
        lines = pd.DataFrame(list(csv.DictReader(file)))
    return lines.astype({"sitting": int, "seconds": float})


def how_this_run_ran_problems(run_folder: Path, workflow: str) -> list[str]:
    """What keeps the published Report of the run at `run_folder`, a run of the Workflow
    named `workflow`, from showing "How this run ran" from its Run summary: its page, each
    step of the run as it is now by its title and its time, the whole time, a Citation of the
    Run summary that opens its file, and nothing that names the computer."""
    key = topic_key()
    folder = report_checks.publication_folder(run_folder)
    pages = sorted(folder.glob(f"{key}*.html"))
    if not pages:
        return [f"No page {key}.html in {folder.name}"]
    html = "\n".join(page.read_text(encoding="utf-8") for page in pages)
    text = _plain(report_checks.text_of(report_checks.tree_of(html)))
    problems = []
    for page in pages:
        problems += report_checks.unresolved_citations_in(page.read_text(encoding="utf-8"),
                                                          folder)
    if ARTIFACT_ID not in html:
        problems.append(f"The page cites no {ARTIFACT_ID}")
    lines = _run_summary_lines(run_folder)
    steps = {step.function.__name__ for step in workflows.WORKFLOWS[workflow].steps}
    others = sorted(set(lines["step"]) - steps)
    if others:
        problems.append(f"The Run summary holds steps {workflow} doesn't have: {others}")
    now, _ = now_and_earlier(lines)
    now = now[~now["piece"].map(is_inner)]
    for step, group in now.groupby("step", sort=False):
        title = str(group["title"].iloc[0])
        seconds = float(group["seconds"].sum())
        if _plain(title) not in text:
            problems.append(f"{step}: its title {title!r} isn't on the page")
        if not any(form in text for form in _time_forms(seconds)):
            problems.append(f"{step}: its time, {duration_text(seconds)}, isn't on the page")
    total = float(now["seconds"].sum())
    if not any(form in text for form in _time_forms(total)):
        problems.append(f"The run's whole time, {duration_text(total)}, isn't on the page")
    problems += [f"The page names the computer: {name}" for name in _computer_names()
                 if _is_named_in(name, html)]
    return problems


def _is_named_in(name: str, html: str) -> bool:
    """Whether `html` holds `name` as a word of its own: a user called "runner", as GitHub's is,
    isn't named by the style of a "runner-up"."""
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", html, re.IGNORECASE) is not None


# --- A Run summary made here ----------------------------------------------------------------

TITLES = {"profile": "Profile each column", "models": "Fit the models",
          "drift": "Check for drift"}


def _line(step: str, piece: str, sitting: int, seconds: float, memory: float = 100.0
          ) -> RunSummaryRow:
    return RunSummaryRow(step=step, piece=piece, sitting=sitting, start="2026-12-05T14:00:00Z",
                         end="2026-12-05T14:01:00Z", seconds=seconds, memory_peak_mib=memory,
                         rows=500, columns=8, big_o="O(n·p), n = 500, p = 8",
                         operations=4000.0)


# A run that stopped after its first sitting and carried on: sitting 1 profiled (12 s) and
# fitted yield's models (20 s), sitting 2 fitted yield's again (18 s), and scrap's (17 s),
# and checked for drift (5 s). As it is now, the steps took 12, 35 and 5 seconds, 52 in all;
# sitting 1 ran for 32 seconds and sitting 2 for 40.
LINES = [
    _line("profile", "all", 1, 12.0, 150.0),
    _line("models", "yield · ridge fit 1/2", 1, 8.0, 250.0),
    _line("models", "yield", 1, 20.0, 300.0),
    _line("models", "yield · ridge fit 1/2", 2, 7.0, 260.0),
    _line("models", "yield · forest fit 2/2", 2, 9.0, 330.0),
    _line("models", "yield · forest search stage 1/2", 2, 2.0, 330.0),
    _line("models", "yield", 2, 18.0, 340.0),
    _line("models", "scrap", 2, 17.0, 412.0),
    _line("drift", "all", 2, 5.0, 120.0),
]
NOW_SECONDS = {"profile": 12.0, "models": 35.0, "drift": 5.0}
SITTING_SECONDS = (32.0, 40.0)
ESTIMATE = pd.DataFrame({"step": ["profile", "models", "drift"],
                         "operations": [1e5, 1e6, 1e5], "seconds": [8.0, 40.0, 2.0],
                         "low_seconds": [6.0, 30.0, 2.0], "high_seconds": [12.0, 56.0, 4.0]})


def _inputs(lines: list[RunSummaryRow], estimated: pd.DataFrame) -> StepInputs:
    summary = run_summary_artifact(lines, TITLES, estimate=estimated)
    estimate = ArtifactData(id=run_plan.ESTIMATE_ARTIFACT_ID, kind="table",
                            title="The Run plan's estimate", caption="", n=len(estimated),
                            data=estimated)
    return StepInputs(run_file={report.RUN_FOLDER_SECTION: "run-explore-orders-1"},
                      earlier={run_plan.STEP: StepResult(artifacts=[estimate]),
                               RUN_RECORD: StepResult(artifacts=[summary])})


def _rendered(workflow: str = "explore", *, lines: list[RunSummaryRow] = LINES,
              estimate: pd.DataFrame = ESTIMATE) -> tuple[list[Section], report.ReportLinks]:
    key = topic_key()
    contribution = next(item for item in workflows.WORKFLOWS[workflow].topics
                        if item.key == key)
    inputs = _inputs(lines, estimate)
    links = report.links_of(inputs, [])
    return list(contribution.renderer(inputs, links)), links


def _html(sections: list[Section]) -> str:
    return "\n".join(value for section in sections for value in vars(section).values()
                     if isinstance(value, str))


def _text(sections: list[Section]) -> str:
    return _plain(report_checks.text_of(report_checks.tree_of(_html(sections))))


def _holds(frame: pd.DataFrame, names: tuple[str, ...], seconds: float) -> bool:
    """Whether a row of `frame` names one of `names` and holds `seconds`."""
    for _, row in frame.iterrows():
        named = any(str(value) in names for value in row.to_numpy())
        timed = any(isinstance(value, int | float) and abs(float(value) - seconds) < 0.05
                    for value in row.to_numpy())
        if named and timed:
            return True
    return False


@pytest.mark.parametrize(("seconds", "written"), [
    (59.0, "59 seconds"), (90.0, "1.5 minutes"), (3600.0, "1 hour"), (10_800.0, "3 hours")])
def test_the_page_and_the_run_summary_write_the_run_s_time_alike(seconds: float,
                                                                 written: str) -> None:
    sections, links = _rendered(lines=[_line("profile", "all", 1, seconds)])
    said = f"The steps took {written}"
    assert said in links.artifacts[ARTIFACT_ID].caption
    estimate, = [section for section in sections if section.key == "estimate"]
    assert said in _text([estimate])
    assert f"{said} in all" in _text(sections)


# --- The Topic ------------------------------------------------------------------------------


def test_the_topic_is_named_how_this_run_ran_and_asks_its_question() -> None:
    topic = TOPICS[topic_key()]
    assert topic.question.endswith("?")
    assert re.search(r"\blong\b|\btime\b|\btake\b", topic.question), topic.question
    assert topic.sections and len(set(topic.sections)) == len(topic.sections)


@pytest.mark.parametrize("workflow", workflows.WORKFLOWS)
def test_every_workflow_contributes_the_topic(workflow: str) -> None:
    key = topic_key()
    contributions = [item for item in workflows.WORKFLOWS[workflow].topics if item.key == key]
    assert len(contributions) == 1, f"{workflow} contributes {key} {len(contributions)} times"
    assert contributions[0].applies is None or contributions[0].applies({})


def test_every_workflow_renders_it_with_one_renderer() -> None:
    key = topic_key()
    renderers = {item.renderer for workflow in workflows.WORKFLOWS.values()
                 for item in workflow.topics if item.key == key}
    assert len(renderers) == 1, renderers


@pytest.mark.parametrize("name", [NAME, "How this run decided"])
def test_the_glossary_defines_each_topic_on_the_run_itself(name: str) -> None:
    glossary = (REPO / "CONTEXT.md").read_text(encoding="utf-8")
    assert re.search(rf"^\*\*{name}\*\*:\n(?:The|A) Topic that", glossary, re.MULTILINE)


# --- What its page shows --------------------------------------------------------------------


def test_the_page_shows_each_step_s_time_and_the_whole_time() -> None:
    sections, _ = _rendered()
    text = _text(sections)
    for step, seconds in NOW_SECONDS.items():
        assert TITLES[step] in text, step
        assert duration_text(seconds) in text, (step, duration_text(seconds))
    assert duration_text(sum(NOW_SECONDS.values())) in text


def test_a_graph_draws_each_step_s_time_and_its_data_goes_in_the_data_packet() -> None:
    sections, links = _rendered()
    assert any(section.graph for section in sections)
    assert links.drawn, "the Topic drew no graph for the Data packet"
    assert any(all(_holds(chart.artifact.data, (step, TITLES[step]), seconds)
                   for step, seconds in NOW_SECONDS.items())
               for chart in links.drawn.values()), "no graph's data holds each step's time"


def test_the_page_shows_each_sitting() -> None:
    text = _text(_rendered()[0])
    assert "2 sittings with completed pieces" in text
    for seconds in SITTING_SECONDS:
        assert duration_text(seconds) in text, duration_text(seconds)
    assert "carried on where the one before stopped" not in text


def test_one_sitting_times_the_recorded_steps_only() -> None:
    # The second sitting stopped after a fit, before the piece finished.
    lines = [line for line in LINES if line.sitting == 1]
    lines.append(_line("models", "scrap · ridge fit 1/2", 2, 7.0))
    sections, _ = _rendered(lines=lines)
    text = _text([section for section in sections if section.key == "sittings"])
    assert "one sitting with completed pieces" in text
    assert "32 seconds" in text and "7 seconds" not in text
    assert "recorded" in text and "run.go(), which took" not in text


def test_the_page_names_the_long_step_s_targets_fits_and_search_stages() -> None:
    text = _text(_rendered()[0])
    for part in ("yield", "scrap", "ridge fit", "forest fit", "forest search stage"):
        assert part in text, part


def test_the_page_shows_the_peak_memory() -> None:
    text = _text(_rendered()[0])
    assert re.search(r"\b412(\.0)? MiB\b", text), "no peak memory of 412 MiB"


@pytest.mark.parametrize(("source", "rates"), [
    (STUDY_RUNS, STUDY_RUNS), (REFERENCE_MACHINE, "the Runtime profile"),
])
@pytest.mark.parametrize("has_range", [True, False])
def test_the_page_sets_the_run_plan_s_estimate_beside_the_time_taken(
        source: str, rates: str, has_range: bool) -> None:
    estimate = ESTIMATE.assign(rates_from=source)
    if not has_range:
        estimate["high_seconds"] = [10.0, 45.0, 3.0]
    sections, _ = _rendered(estimate=estimate)
    text = _text([section for section in sections if section.key == "estimate"])
    estimated = estimate_text(estimate)
    assert estimated is not None and estimated in text, estimated
    assert duration_text(sum(NOW_SECONDS.values())) in text
    assert f"rates from {rates} for the work it could count" in text
    assert (REFERENCE_MACHINE in text) == (source == REFERENCE_MACHINE)
    if has_range:
        assert "range in brackets" in text and "fastest and slowest" in text
    else:
        assert "under a minute" in text and "brackets" not in text


def test_the_page_cites_the_full_run_summary_in_the_evidence_library() -> None:
    sections, _ = _rendered()
    assert ARTIFACT_ID in _html(sections)


def test_the_page_names_nothing_of_the_computer() -> None:
    html = _html(_rendered()[0]).lower()
    assert [name for name in _computer_names() if _is_named_in(name, html)] == []


# --- The beginner readers' stops (0.5 build ticket 66) ---------------------------------------


def _section_text(key: str, **asked: object) -> str:
    sections, _ = _rendered(**asked)
    return _text([section for section in sections if section.key == key])


def test_the_parts_inside_a_step_are_not_said_never_to_add_up() -> None:
    # 11's reader, stop 4: on a forecast's page they did add to the step's time.
    text = _section_text("inside_steps")
    assert "don't add to the step's" not in text
    assert "already counts" in text


def test_a_forecast_s_parts_are_said_to_be_counted_across_its_measures() -> None:
    # 11's reader, stop 4: "order_value · forecast 1/2", with no 2/2 for order_value.
    lines = [_line("models", "yield · forecast 1/2", 1, 4.5),
             _line("models", "scrap · forecast 2/2", 1, 16.0), _line("models", "all", 1, 20.5)]
    assert "measure" in _section_text("inside_steps", workflow="forecast", lines=lines)


def test_the_page_says_why_a_later_sitting_ran_a_piece_again() -> None:
    # 11's reader, stop 3.
    text = _section_text("sittings")
    assert re.search(r"\b(?:because|since|such as|where|when)\b[^.]*\b(?:Decision|changed)",
                     text), text


def test_the_page_says_first_which_steps_the_estimate_leaves_out() -> None:
    """0.6's beginner reader, stop 4: "under a minute" stood beside a run of an hour."""
    estimate = ESTIMATE.assign(rates_from=REFERENCE_MACHINE)
    estimate.loc[estimate["step"] == "models",
                 ["operations", "seconds", "low_seconds", "high_seconds"]] = float("nan")
    sections, _ = _rendered(estimate=estimate)
    text = _text([section for section in sections if section.key == "estimate"])
    assert ("The Run plan counted 2 of 3 steps, and not the model steps, which take most of "
            "the time. For those it estimated under a minute") in text
