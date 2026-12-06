"""Comparing two finished runs of one Workflow, `eda_helper/comparing.py` (build ticket 27),
and the "Compared with <run>" section the Report's shell adds when a Run file's
`compare_with` names an earlier run.

The fast tests run a made-up explore Workflow through the real runner, as `test_run.py` does:
its steps return each Target's model scores, set by the test, and its Report is the shell's
`report_page` with no section of its own, so the section is the shell's. The Run files name a
Clean dataset the Study doesn't hold, so the section is read from the two runs' folders alone:
their Run files and Data packets. The slow test runs the example Study twice, the second run
at another confidence level, and writes the newer Report again with the Clean dataset removed.
"""

from __future__ import annotations

import contextlib
import dataclasses
import html
import io
import re
import shutil
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest

import report_checks
import eda_helper as eh
from eda_helper import comparing, report, run_file, workflows
from eda_helper.artifacts import artifact_id_of, write_artifact
from eda_helper.paths import PACKET_FOLDER
from eda_helper.records import ArtifactData, RunSummaryRow, StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.run_summary import run_summary_artifact
from eda_helper.text import number_text
from eda_helper.workflows import Step, Workflow

ANCHOR = "compared-with"
EARLIER = "run-explore-look-1"
NEWER = "run-explore-look-2"
STEP_TITLES = {"read_data": "Read the data", "models": "Fit the models"}
# Each Target's one model's R² on the Validation part, with its interval: (estimate, low,
# high). The earlier run had revenue only; the newer adds late, a Target the two don't share.
SCORES_THERE = {"revenue": (0.7768, 0.7521, 0.8014)}
SCORES_HERE = {"revenue": (0.8125, 0.7913, 0.8337), "late": (0.6543, 0.6211, 0.6875)}
REVENUE = {"target": "revenue", "predictors": ["staff"], "notes": ""}
LATE = {"target": "late", "predictors": ["staff"], "notes": ""}
# Words that rank one run over the other, which the section never uses: the two runs chose
# their models on Validation rows that may differ.
RANKING_WORDS = re.compile(
    r"\b(better|worse|best|worst|beats?|beaten|outperform\w*|improve\w*|superior|inferior|"
    r"wins?|won|higher than|lower than|more accurate|less accurate)\b", re.IGNORECASE)
# The tags that start or end a line of text as a page reads it: a sentence, a list item, a
# table row, a heading.
BLOCK_TAG = re.compile(
    r"</?(?:p|li|tr|h[1-6]|caption|summary|section|table|thead|tbody|ul|ol|div|details)\b"
    r"[^>]*>")


# --- The made-up Workflow, run by the real runner ---------------------------------------------


def scores_artifact(target: str, score: tuple[float, float, float]) -> ArtifactData:
    """`target`'s model scores, as explore's models step names them: one model, its R² and
    interval."""
    estimate, low, high = score
    table = pd.DataFrame([{"model": "ols", "row": "ols", "predictor_set": "full", "class": "",
                           "rows": 400, "units": 400, "r2": estimate, "r2_low": low,
                           "r2_high": high}])
    return ArtifactData(id=artifact_id_of("table:model-scores", target), kind="table",
                        title=f"Each model of {target}, scored on the Validation part",
                        caption="Each model scored on the Validation part's complete rows.",
                        n=400, data=table)


def read_data(inputs: StepInputs) -> StepResult:
    """The made-up Workflow's first step: it reads nothing and returns nothing."""
    return StepResult()


def models_step(scores: dict[str, tuple[float, float, float]]
                ) -> Callable[[StepInputs], StepResult]:
    """The made-up Workflow's models step, called once per Target: its model scores, from
    `scores`, by Target."""

    def models(inputs: StepInputs) -> StepResult:
        (target,) = [entry["target"] for entry in inputs.run_file["objective"]["targets"]]
        return StepResult(artifacts=[scores_artifact(target, scores[target])])

    return models


def shell_report(inputs: StepInputs) -> report.ReportPage:
    """The made-up Workflow's Report: the shell's page, with no section of its own."""
    links = report.links_of(inputs, [])
    return report.report_page(title="explore: revenue", inputs=inputs, links=links,
                              sections=[], lineage=[], method_entries={}, rows_dropped=[],
                              data_names=[], css=[])


def put_in_place(patch: pytest.MonkeyPatch,
                 scores: dict[str, tuple[float, float, float]]) -> None:
    """The made-up explore and prepare Workflows in place of the real ones, explore's models
    step returning `scores`."""
    explore = Workflow(
        name="explore", start_materials=("synthetic data",), end_goal="the shell's Report",
        steps=(Step(function=read_data, title=STEP_TITLES["read_data"], reads=("inputs",)),
               Step(function=models_step(scores), title=STEP_TITLES["models"],
                    reads=("objective",))),
        report=shell_report, report_reads=("objective", "inputs", "compare_with", "decisions"))
    prepare = Workflow(
        name="prepare", start_materials=("synthetic data",), end_goal="the shell's Report",
        steps=(Step(function=read_data, title=STEP_TITLES["read_data"], reads=("inputs",)),),
        report=shell_report, report_reads=("inputs", "compare_with", "decisions"))
    patch.setitem(workflows.WORKFLOWS, "explore", explore)
    patch.setitem(workflows.WORKFLOWS, "prepare", prepare)


def quietly(call: Callable[[], object]) -> object:
    """What `call` returns, with what it prints kept off the test's output."""
    with contextlib.redirect_stdout(io.StringIO()):
        return call()


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def started_explore_run(study_folder: Path, targets: list[dict[str, object]], *,
                        confidence: float = 0.95, compare_with: str | None = None
                        ) -> eh.run.Run:
    """A new explore run "look" of the Study, its Objective naming `targets` at the confidence
    level `confidence`, reading a Clean dataset the Study doesn't hold, and comparing with
    `compare_with`."""
    run = quietly(lambda: eh.open_study(study_folder).new_run("explore", "look"))

    def write(content: dict[str, object]) -> None:
        content["objective"].update(question="What relates to revenue?", targets=targets,
                                    confidence=confidence)
        content["inputs"]["clean_datasets"] = ["clean-orders-1"]
        content["compare_with"] = compare_with

    edit_run_file(run._folder, write)
    return run


@dataclasses.dataclass
class TwoRuns:
    """A Study holding two finished runs of the made-up explore Workflow, the newer comparing
    with the earlier, and the newer one's Report."""

    study_folder: Path
    newer_report: Path


@pytest.fixture
def study_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "study"
    quietly(lambda: eh.new_study(folder))
    return folder


@pytest.fixture
def two_runs(study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> TwoRuns:
    put_in_place(monkeypatch, SCORES_THERE)
    earlier = started_explore_run(study_folder, [REVENUE])
    quietly(earlier.go)
    put_in_place(monkeypatch, SCORES_HERE)
    newer = started_explore_run(study_folder, [REVENUE, LATE], confidence=0.9,
                                compare_with=EARLIER)
    quietly(newer.go)
    assert newer._folder.name == NEWER
    return TwoRuns(study_folder=study_folder, newer_report=newer._folder / "report.html")


def section_of(text: str, anchor: str = ANCHOR) -> str:
    """The HTML of the page's section at `anchor`."""
    found = re.search(rf'<section id="{re.escape(anchor)}">(.*?)</section>', text, re.DOTALL)
    assert found is not None, anchor
    return found.group(1)


def shown(text: str) -> str:
    """HTML as its text reads, tags taken out and references read."""
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def lines_of(section: str) -> list[str]:
    """Each line of text of a section's HTML: a sentence, list item, table row or heading."""
    return [" ".join(shown(piece).split()) for piece in BLOCK_TAG.split(section)
            if shown(piece).strip()]


def lines_holding(section: str, *texts: str) -> list[str]:
    """The lines of `section` that hold every one of `texts`."""
    return [line for line in lines_of(section) if all(text in line for text in texts)]


def newer_section(two_runs: TwoRuns) -> str:
    """The "Compared with" section of the newer run's Report."""
    return section_of(two_runs.newer_report.read_text(encoding="utf-8"))


# --- The section ------------------------------------------------------------------------------


def test_the_newer_report_gains_a_compared_with_section_naming_the_earlier_run(
        two_runs: TwoRuns) -> None:
    text = two_runs.newer_report.read_text(encoding="utf-8")
    assert f'<section id="{ANCHOR}"><h2>Compared with {EARLIER}</h2>' in text
    earlier_text = (two_runs.study_folder / EARLIER / "report.html").read_text(encoding="utf-8")
    assert f'id="{ANCHOR}"' not in earlier_text


def test_the_section_shows_what_differs_in_the_two_run_files_section_by_section(
        two_runs: TwoRuns) -> None:
    section = newer_section(two_runs)
    assert "objective" in shown(section)
    changed = lines_holding(section, "confidence", "0.95")
    assert [line for line in changed if re.search(r"\b0\.9\b(?!5)", line)], lines_of(section)
    # A key the two Run files hold alike isn't named as a difference.
    assert "grouping_columns" not in shown(section)


def test_each_shared_target_s_scores_show_side_by_side_each_with_its_own_interval(
        two_runs: TwoRuns) -> None:
    section = newer_section(two_runs)
    here, there = SCORES_HERE["revenue"], SCORES_THERE["revenue"]
    assert lines_holding(section, "revenue") or lines_holding(section, "ols")
    assert lines_holding(section, number_text(here[0]), number_text(there[0])), \
        lines_of(section)
    for bound in (*here[1:], *there[1:]):
        assert number_text(bound) in shown(section)
    # Each interval at its own run's confidence level.
    assert "90%" in shown(section)
    assert "95%" in shown(section)
    # late is a Target of the newer run only: its scores have nothing to sit beside.
    assert number_text(SCORES_HERE["late"][0]) not in shown(section)


def test_the_section_shows_the_two_run_summaries_times_per_step(two_runs: TwoRuns) -> None:
    # Each run's Run summary written again with known seconds: two pieces of the models step,
    # and the whole of read_data.
    seconds = {EARLIER: {"read_data": [0.75], "models": [10.0, 21.25]},
               NEWER: {"read_data": [1.5], "models": [12.5, 30.0]}}
    for folder_name, by_step in seconds.items():
        lines = [RunSummaryRow(step=step, piece=piece, sitting=1, start="2026-12-05T14:03:22Z",
                               end="2026-12-05T14:03:52Z", seconds=value,
                               memory_peak_mib=40.5, rows=400, columns=3,
                               big_o="O(n), n = 400", operations=400.0)
                 for step, values in by_step.items()
                 for piece, value in zip(["revenue", "late"], values, strict=False)]
        write_artifact(run_summary_artifact(lines, STEP_TITLES),
                       two_runs.study_folder / folder_name / PACKET_FOLDER)
    section = comparing.compared_with_html(two_runs.study_folder, NEWER, EARLIER)
    assert lines_holding(section, STEP_TITLES["models"], "42.5", "31.25"), lines_of(section)
    assert lines_holding(section, STEP_TITLES["read_data"], "1.5", "0.75"), lines_of(section)


def test_the_section_describes_each_run_and_never_ranks_one_over_the_other(
        two_runs: TwoRuns) -> None:
    text = shown(newer_section(two_runs))
    assert EARLIER in text
    assert RANKING_WORDS.findall(text) == []


def test_the_report_with_the_section_passes_every_report_check(two_runs: TwoRuns) -> None:
    assert report_checks.problems_in_report(two_runs.newer_report, is_effects=False) == []


def test_the_section_is_read_from_the_runs_folders_with_no_clean_dataset_in_the_study(
        two_runs: TwoRuns) -> None:
    named = run_file.read_run_file(two_runs.study_folder / NEWER / "run.json")
    assert named["inputs"]["clean_datasets"] == ["clean-orders-1"]
    assert list(two_runs.study_folder.glob("clean-*")) == []
    assert newer_section(two_runs)


def test_a_run_compared_with_nothing_gains_no_section(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_THERE)
    run = started_explore_run(study_folder, [REVENUE])
    quietly(run.go)
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    assert f'id="{ANCHOR}"' not in text
    assert "Compared with" not in text


# --- Refused unless the earlier run is a finished run of the same Workflow in this Study ------


def test_comparing_with_an_unfinished_run_is_refused_with_the_reason(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_HERE)
    started_explore_run(study_folder, [REVENUE])
    newer = started_explore_run(study_folder, [REVENUE], compare_with=EARLIER)
    with pytest.raises(Refused, match=re.escape(EARLIER)) as refused:
        quietly(newer.go)
    assert "finish" in str(refused.value)


def test_comparing_with_another_workflow_s_run_is_refused_with_the_reason(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_HERE)
    prepare = quietly(lambda: eh.open_study(study_folder).new_run("prepare", "look"))
    quietly(prepare.go)
    assert (prepare._folder / "report.html").is_file()
    newer = started_explore_run(study_folder, [REVENUE], compare_with=prepare._folder.name)
    with pytest.raises(Refused, match=re.escape(prepare._folder.name)) as refused:
        quietly(newer.go)
    assert "prepare" in str(refused.value).replace(prepare._folder.name, "")


def test_comparing_with_a_run_the_study_lacks_is_refused_with_the_reason(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_HERE)
    newer = started_explore_run(study_folder, [REVENUE], compare_with="run-explore-gone-1")
    with pytest.raises(Refused, match="run-explore-gone-1") as refused:
        quietly(newer.go)
    assert "Study" in str(refused.value)


def test_compared_with_html_refuses_as_the_report_does(study_folder: Path) -> None:
    with pytest.raises(Refused, match="run-explore-gone-1"):
        comparing.compared_with_html(study_folder, NEWER, "run-explore-gone-1")


# --- Two runs of the example ------------------------------------------------------------------


@pytest.mark.slow
def test_two_runs_of_the_example_give_the_section_read_from_their_data_packets(
        tmp_path: Path) -> None:
    from test_report_explore import inputs_kept
    from test_steps_explore import (UNITS, decide_warned, fewer_resamples, go_to_the_end,
                                    new_explore_run, prepared_study)

    targets = {"order_value": ["site", "items", "distance_km"]}
    folder = prepared_study(tmp_path / "study")
    first = new_explore_run(folder, targets, slug="first", units=UNITS)
    with fewer_resamples():
        go_to_the_end(first, decide_warned)
    second = new_explore_run(folder, targets, slug="second", units=UNITS)

    def changed(content: dict[str, object]) -> None:
        content["objective"]["confidence"] = 0.9
        content["compare_with"] = first._folder.name

    edit_run_file(second._folder, changed)
    kept: list[StepInputs] = []
    with inputs_kept(kept), fewer_resamples():
        go_to_the_end(second, decide_warned)
    report_file = second._folder / "report.html"
    text = report_file.read_text(encoding="utf-8")
    section = section_of(text)
    assert f"<h2>Compared with {first._folder.name}</h2>" in text
    assert "order_value" in shown(section)
    assert lines_holding(section, "confidence", "0.95")
    # The section's own words rank neither run; explore's step titles, which it quotes to
    # name each step's seconds, are the Workflow's names for its steps.
    words = shown(section)
    for step in workflows.EXPLORE.steps:
        words = words.replace(step.title, "")
    assert RANKING_WORDS.findall(words) == []
    assert report_checks.problems_in_report(report_file, is_effects=False) == []
    # The Clean dataset and its column caches removed, the section is written the same: it
    # reads only the two runs' Run files and Data packets.
    body = comparing.compared_with_html(folder, second._folder.name, first._folder.name)
    for item in [*folder.glob("clean-*"), *folder.glob("typed-columns-*")]:
        shutil.rmtree(item)
    assert comparing.compared_with_html(folder, second._folder.name, first._folder.name) == body
    assert shown(body) in shown(section)
