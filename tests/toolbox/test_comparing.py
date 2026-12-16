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

import numpy as np
import pandas as pd
import pytest

import report_checks
import scaling
import eda_helper as eh
from eda_helper import comparing, report, run_file, workflows
from eda_helper.artifacts import artifact_id_of, write_artifact
from eda_helper.paths import PACKET_FOLDER
from eda_helper.records import ArtifactData, RunSummaryRow, StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.run_summary import run_summary_artifact
from eda_helper.segments import BEST_MODELS_PREFIX, error_measures_of
from eda_helper.split import CONFIRMATION, TRAINING, VALIDATION
from eda_helper.intervals import level_text
from eda_helper.text import number_text, texts_at_one_precision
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
# A time-to-event Target, which saves no models, so neither run's scores name it.
DAYS_OPEN = {"target": {"duration": "days_open", "event": "churned"}, "predictors": ["staff"],
             "notes": ""}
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
    `scores`, by Target, and none for a Target `scores` doesn't name."""

    def models(inputs: StepInputs) -> StepResult:
        (target,) = [run_file.target_name(entry["target"])
                     for entry in inputs.run_file["objective"]["targets"]]
        if target not in scores:
            return StepResult()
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
                        confidence: float = 0.95, compare_with: str | None = None,
                        clean_dataset: str = "clean-orders-1") -> eh.run.Run:
    """A new explore run "look" of the Study, its Objective naming `targets` at the confidence
    level `confidence`, reading `clean_dataset`, a Clean dataset the Study doesn't hold, and
    comparing with `compare_with`."""
    run = quietly(lambda: eh.open_study(study_folder).new_run("explore", "look"))

    def write(content: dict[str, object]) -> None:
        content["objective"].update(question="What relates to revenue?", targets=targets,
                                    confidence=confidence)
        content["inputs"]["clean_datasets"] = [clean_dataset]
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
    return TwoRuns(study_folder=study_folder,
                   newer_report=report_checks.report_path(newer._folder))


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
    earlier_report = report_checks.report_path(two_runs.study_folder / EARLIER)
    earlier_text = earlier_report.read_text(encoding="utf-8")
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
    assert lines_holding(section, STEP_TITLES["models"], "42 seconds", "31 seconds")
    assert lines_holding(section, STEP_TITLES["read_data"], "1.5 seconds", "0.8 seconds")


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
    text = report_checks.report_path(run._folder).read_text(encoding="utf-8")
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
    assert report_checks.report_path(prepare._folder).is_file()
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
    from explore_walks import (inputs_kept)
    from explore_walks import (UNITS, decide_warned, fewer_resamples, go_to_the_end,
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
    report_file = report_checks.report_path(second._folder)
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
    # reads only the two runs' Run files and Data packets. Only the paired difference, which
    # the run's loader gives from both runs' saved models, isn't among them.
    body = comparing.compared_with_html(folder, second._folder.name, first._folder.name)
    for item in [*folder.glob("clean-*"), *folder.glob("typed-columns-*")]:
        shutil.rmtree(item)
    assert comparing.compared_with_html(folder, second._folder.name, first._folder.name) == body
    assert "<h3>The paired difference</h3>" in section
    unpaired = re.sub(r"<h3>The paired difference</h3>.*?(?=<h3>)", "", section,
                      flags=re.DOTALL)
    assert " ".join(shown(body).split()) in " ".join(shown(unpaired).split())


# --- The paired difference -------------------------------------------------------------------
#
# When two runs read the same Clean dataset and the same Split, the runner has both runs' saved
# models predict the same Validation rows and hands `comparing` the numbers: each row's actual
# value and Unit, and each compared model's predictions in each run. `comparing` measures each
# error measure's difference, newer less earlier, on the same Unit resamples.

PAIRED_ROWS = 2_001
PAIRED_UNITS = 400
PAIRED_LEVEL = 0.95
PAIRED_SEED = 7


def paired_rows(seed: int = 3, *, newer_shift: float = -0.4,
                rows: int = PAIRED_ROWS
                ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """A Target's Validation rows as both runs' models predict them: (actual, units, the earlier
    run's predictions, the newer run's), each row's miss mostly shared by the two runs, so the
    two runs' misses rise and fall together, and the newer run's misses `newer_shift` larger in
    size (smaller where below 0)."""
    rng = np.random.default_rng(seed)
    units = rng.integers(0, PAIRED_UNITS, rows)
    actual = rng.normal(10.0, 3.0, rows) + rng.normal(0.0, 2.0, PAIRED_UNITS)[units]
    shared_miss = np.abs(rng.normal(0.0, 2.0, rows)) + 1.0
    earlier_miss = shared_miss + rng.normal(0.0, 0.05, rows)
    newer_miss = shared_miss + newer_shift + rng.normal(0.0, 0.05, rows)
    sign = np.where(rng.random(rows) < 0.5, -1.0, 1.0)
    return actual, units, actual + sign * earlier_miss, actual + sign * newer_miss


def paired_target(models: int = 1, *, newer_shift: float = -0.4,
                  rows: int = PAIRED_ROWS) -> comparing.PairedTarget:
    """The numbers the runner hands `comparing` for the Target "days": `models` models present
    in both runs under one name, "gradient boosting" first, on the same Validation rows."""
    actual, units, earlier, newer = paired_rows(newer_shift=newer_shift, rows=rows)
    names = ["gradient boosting", *[f"model {index}" for index in range(1, models)]]
    return comparing.PairedTarget(
        target="days", actual=actual, units=units,
        models=[comparing.PairedModel(earlier=name, newer=name, earlier_predicted=earlier,
                                      newer_predicted=newer) for name in names])


def paired_text(paired: list[comparing.PairedTarget]) -> str:
    """The paired difference's part for the Targets `paired` as its text reads, on one line,
    with no space just inside a bracket or before a comma or full stop."""
    text = " ".join(shown(comparing.paired_difference_html(
        paired, level=PAIRED_LEVEL, seed=PAIRED_SEED)).split())
    return re.sub(r"\s+([),.])", r"\1", re.sub(r"\(\s+", "(", text))


def median_line(differences: pd.DataFrame, model: str = "gradient boosting") -> pd.Series:
    """The paired difference of the median miss for `model`."""
    found = differences[(differences["newer"] == model)
                        & (differences["measure"] == "median_error")]
    assert len(found) == 1, differences
    return found.iloc[0]


def test_the_paired_difference_is_newer_less_earlier_for_each_error_measure() -> None:
    paired = paired_target()
    differences = comparing.paired_differences_of(paired, level=PAIRED_LEVEL, seed=PAIRED_SEED)
    assert {"median_error", "p90_error"} <= set(differences["measure"])
    assert set(differences["rows"]) == {PAIRED_ROWS}
    (model,) = paired.models
    earlier = error_measures_of(paired.actual, model.earlier_predicted, paired.units,
                                PAIRED_SEED, level=PAIRED_LEVEL)
    newer = error_measures_of(paired.actual, model.newer_predicted, paired.units, PAIRED_SEED,
                              level=PAIRED_LEVEL)
    for line in differences.itertuples():
        assert line.difference == pytest.approx(newer[line.measure][0]
                                                - earlier[line.measure][0], abs=1e-9)
    line = median_line(differences)
    assert line["low"] < line["difference"] < line["high"] < 0


def test_two_runs_on_one_split_give_a_paired_interval_narrower_than_the_unpaired_one() -> None:
    paired = paired_target()
    line = median_line(comparing.paired_differences_of(paired, level=PAIRED_LEVEL,
                                                       seed=PAIRED_SEED))
    (model,) = paired.models
    widths = []
    for predicted in (model.earlier_predicted, model.newer_predicted):
        _, low, high = error_measures_of(paired.actual, predicted, paired.units, PAIRED_SEED,
                                         level=PAIRED_LEVEL)["median_error"]
        widths.append(high - low)
    # The unpaired difference's interval is at least as wide as either run's own; paired, the
    # misses the two runs share cancel on each resample. Only partly: each run's median can
    # fall on a different row, so the paired width keeps a floor near a third of either run's.
    assert line["high"] - line["low"] < min(widths) / 2


def test_the_paired_resamples_follow_the_confidence_level() -> None:
    paired = paired_target()
    at_95 = median_line(comparing.paired_differences_of(paired, level=0.95, seed=PAIRED_SEED))
    at_99 = median_line(comparing.paired_differences_of(paired, level=0.99, seed=PAIRED_SEED))
    assert at_99["difference"] == pytest.approx(at_95["difference"])
    assert at_99["high"] - at_99["low"] > at_95["high"] - at_95["low"]


def test_the_paired_sentence_says_how_much_less_the_newer_run_misses_on_these_rows() -> None:
    paired = paired_target()
    line = median_line(comparing.paired_differences_of(paired, level=PAIRED_LEVEL,
                                                       seed=PAIRED_SEED))
    text = paired_text([paired])
    estimate, low, high = texts_at_one_precision(-line["difference"], -line["high"],
                                                 -line["low"])
    assert (f"On these Validation rows (n = {number_text(PAIRED_ROWS)}), the newer run's "
            f"gradient boosting misses by {estimate} less at the median "
            f"({level_text(PAIRED_LEVEL)} interval {low} to {high})") in text, text
    assert ("Both runs chose their models on these rows, so each run's own score may be "
            "slightly flattering; the difference is a description of these rows.") in text
    assert not RANKING_WORDS.search(text), RANKING_WORDS.search(text)


def test_the_paired_sentence_says_more_where_the_newer_run_misses_more() -> None:
    paired = paired_target(newer_shift=0.4)
    line = median_line(comparing.paired_differences_of(paired, level=PAIRED_LEVEL,
                                                       seed=PAIRED_SEED))
    text = paired_text([paired])
    estimate, low, high = texts_at_one_precision(line["difference"], line["low"],
                                                 line["high"])
    assert (f"the newer run's gradient boosting misses by {estimate} more at the median "
            f"({level_text(PAIRED_LEVEL)} interval {low} to {high})") in text, text


def test_compared_are_each_run_s_best_model_and_each_model_shared_by_name_and_predictors(
        ) -> None:
    earlier = {"random forest": ("staff", "region"), "ols": ("staff",),
               "lasso": ("staff", "region"), "gradient boosting": ("staff", "region")}
    newer = {"gradient boosting": ("staff", "region"), "ols": ("staff", "season"),
             "lasso": ("staff", "region"), "knn": ("staff",)}
    compared = comparing.models_compared(earlier, newer, earlier_best="random forest",
                                         newer_best="gradient boosting")
    # The two best first, then each model both runs fitted under one name on one Predictor
    # list: ols changed its Predictors, so it isn't paired; knn is the newer run's alone.
    assert compared[0] == ("random forest", "gradient boosting")
    assert sorted(compared[1:]) == [("gradient boosting", "gradient boosting"),
                                    ("lasso", "lasso")]


def test_compared_models_hold_each_pair_once_where_both_runs_chose_the_same_model() -> None:
    both = {"ols": ("staff",), "lasso": ("staff",)}
    compared = comparing.models_compared(both, both, earlier_best="ols", newer_best="ols")
    assert compared == [("ols", "ols"), ("lasso", "lasso")]


def test_the_paired_rows_are_the_validation_part_and_no_confirmation_row_is_read() -> None:
    parts = np.array([TRAINING, VALIDATION, CONFIRMATION] * 30 + [VALIDATION] * 5,
                     dtype=np.int8)
    positions = comparing.paired_rows_of(parts, parts.copy())
    assert positions is not None
    read = dict(zip(*np.unique(parts[positions], return_counts=True)))
    assert read == {VALIDATION: 35}
    assert np.array_equal(positions, np.flatnonzero(parts == VALIDATION))


def test_two_runs_whose_splits_place_a_row_in_another_part_get_no_paired_rows() -> None:
    parts = np.array([TRAINING, VALIDATION, CONFIRMATION] * 30, dtype=np.int8)
    moved = parts.copy()
    moved[2] = VALIDATION
    assert comparing.paired_rows_of(parts, moved) is None
    assert comparing.paired_rows_of(parts, parts[:-3]) is None


def test_two_runs_on_different_clean_dataset_versions_show_side_by_side_and_the_reason(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_THERE)
    quietly(started_explore_run(study_folder, [REVENUE], clean_dataset="clean-orders-3").go)
    put_in_place(monkeypatch, SCORES_HERE)
    newer = started_explore_run(study_folder, [REVENUE], compare_with=EARLIER,
                                clean_dataset="clean-orders-4")
    quietly(newer.go)
    section = section_of(report_checks.published_text(newer._folder))
    assert lines_holding(section, "can't be compared row by row",
                         "the runs read clean-orders-3 and clean-orders-4")
    assert lines_holding(section, "ols, r2:", number_text(0.8125), number_text(0.7768))


def test_two_runs_on_one_clean_dataset_give_no_reason_sentence(two_runs: TwoRuns) -> None:
    assert not lines_holding(newer_section(two_runs), "can't be compared row by row")


def test_shared_targets_the_runs_can_t_pair_each_say_why_in_a_plain_sentence(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_THERE)
    quietly(started_explore_run(study_folder, [REVENUE, DAYS_OPEN]).go)
    newer = started_explore_run(study_folder, [REVENUE, DAYS_OPEN], compare_with=EARLIER)
    quietly(newer.go)
    section = section_of(report_checks.published_text(newer._folder))
    assert lines_holding(section, "days_open until churned isn't compared row by row",
                         "a time-to-event Target's models predict shares without the event")
    assert lines_holding(section, "revenue isn't compared row by row",
                         "saved no model of this Target")
    assert not lines_holding(section, "Validation rows, the newer run's")


def test_two_runs_split_with_different_settings_show_side_by_side_and_the_reason(
        study_folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    put_in_place(monkeypatch, SCORES_THERE)
    quietly(started_explore_run(study_folder, [REVENUE]).go)
    put_in_place(monkeypatch, SCORES_HERE)
    newer = started_explore_run(study_folder, [REVENUE], compare_with=EARLIER)
    edit_run_file(newer._folder, lambda content: content["split"].update(seed=5))
    quietly(newer.go)
    section = section_of(report_checks.published_text(newer._folder))
    assert lines_holding(section, "can't be compared row by row",
                         "the runs split their rows with different settings")


def paired_job(models: int) -> Callable[[], object]:
    """The paired difference of `models` models on 20,000 Validation rows, the numbers made
    before the job is measured."""
    paired = paired_target(models, rows=20_000)
    return lambda: comparing.paired_differences_of(paired, level=PAIRED_LEVEL, seed=PAIRED_SEED)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_paired_difference_scales_along_models_and_its_peak_stays_flat() -> None:
    scaling.check_time_scales(paired_job, (4, 8))
    scaling.check_peak_flat(paired_job, (4, 8))


# --- The user's answers of 2026-12-09 (Q10, Q13, Q14) ----------------------------------------

# A number as the paired sentences write it, its sign a true minus or a plain one.
NUMBER = re.compile(r"[\u2212-]?\d[\d,]*(?:\.\d+)?")


def median_sentence(text: str) -> str:
    """The paired sentence of the median miss, from "misses" to the end of its interval."""
    median = text.find("at the median")
    start = text.rfind("misses ", 0, median)
    assert -1 < start < median, text
    end = median + len("at the median")
    if text.startswith(" (", end):
        end = text.index(")", end) + 1
    return text[start:end]


def test_two_runs_models_are_paired_by_name_and_predictors_whatever_their_settings() -> None:
    # Pairing reads only the name and the Predictor list: a model whose settings changed
    # between the runs is still the same model, and the section says so.
    earlier = {"gradient boosting": ("staff", "region")}
    newer = {"gradient boosting": ("staff", "region")}
    assert comparing.models_compared(earlier, newer, earlier_best="gradient boosting",
                                     newer_best="gradient boosting") == [
        ("gradient boosting", "gradient boosting")]
    text = paired_text([paired_target()])
    assert "whatever their settings" in text, text


def test_the_large_miss_share_is_left_out_of_the_pairing() -> None:
    differences = comparing.paired_differences_of(paired_target(), level=PAIRED_LEVEL,
                                                  seed=PAIRED_SEED)
    assert "large_miss_share" not in set(differences["measure"])


def test_a_less_sentence_whose_interval_holds_0_says_about_the_same() -> None:
    paired = paired_target(newer_shift=0.0)
    line = median_line(comparing.paired_differences_of(paired, level=PAIRED_LEVEL,
                                                       seed=PAIRED_SEED))
    assert line["low"] <= 0 <= line["high"], line
    text = paired_text([paired])
    sentence = median_sentence(text)
    assert "about the same" in sentence, sentence
    assert "less at the median" not in sentence and "more at the median" not in sentence


def test_the_paired_median_sentence_carries_the_target_s_unit() -> None:
    paired = dataclasses.replace(paired_target(), measured_in="days")
    line = median_line(comparing.paired_differences_of(paired, level=PAIRED_LEVEL,
                                                       seed=PAIRED_SEED))
    text = paired_text([paired])
    assert f"by {number_text(-line['difference'])} days less at the median" in text, text


def test_the_paired_median_sentence_writes_its_numbers_at_one_precision() -> None:
    for shift in (-0.4, 0.4, -0.004):
        text = paired_text([paired_target(newer_shift=shift)])
        sentence = median_sentence(text)
        # The level, "95%", is a setting rather than a number the sentence measures.
        numbers = NUMBER.findall(sentence.replace(f"{level_text(PAIRED_LEVEL)} interval", ""))
        assert len(numbers) == 3, sentence
        places = {len(number.partition(".")[2]) for number in numbers}
        assert len(places) == 1, sentence


# --- The review of the paired difference's wiring (2026-12-10) --------------------------------


def best_models_table(folder: Path, lines: list[tuple[str, str]]) -> None:
    """A best-models table of the Target "days" in the Data packet of the run in `folder`, a
    line for each (segment, best model) of `lines`, in their order."""
    table = pd.DataFrame([{"segment": segment, "ranked": segment != "overall",
                           "best_model": model, "note": ""} for segment, model in lines])
    write_artifact(ArtifactData(id=artifact_id_of(BEST_MODELS_PREFIX, "days"), kind="table",
                                title="The best model of days", caption="Chosen.", n=400,
                                data=table), folder / PACKET_FOLDER)


def test_each_run_s_chosen_model_is_its_best_models_overall_line_not_the_first(
        tmp_path: Path) -> None:
    best_models_table(tmp_path, [("staff > 3", "lasso"), ("overall", "gradient boosting")])
    assert comparing.best_model_of(tmp_path, "days") == "gradient boosting"


def test_a_run_without_a_best_models_table_has_no_chosen_model(tmp_path: Path) -> None:
    assert comparing.best_model_of(tmp_path, "days") is None


def test_the_model_each_run_chose_leads_its_target_and_is_said_so() -> None:
    paired = dataclasses.replace(paired_target(), chosen=("gradient boosting",
                                                          "gradient boosting"))
    text = paired_text([paired])
    assert "The model each run chose. On these Validation rows" in text, text
    assert "the first line sets the model each run chose side by side" in text, text


def test_a_chosen_model_one_run_didn_t_save_gets_a_sentence_not_silence() -> None:
    paired = dataclasses.replace(paired_target(),
                                 chosen=("bayesian network", "gradient boosting"))
    text = paired_text([paired])
    assert ("The model each run chose, the earlier run's bayesian network and the newer run's "
            "gradient boosting, isn't compared row by row") in text, text
    assert "Validation rows (n = 2,001), the newer run's gradient boosting misses" in text


def test_a_model_predicting_the_same_in_both_runs_says_so_instead_of_its_zeros() -> None:
    actual, units, earlier, newer = paired_rows()
    paired = comparing.PairedTarget(
        target="days", actual=actual, units=units,
        models=[comparing.PairedModel(earlier="gradient boosting", newer="gradient boosting",
                                      earlier_predicted=earlier, newer_predicted=newer),
                comparing.PairedModel(earlier="baseline", newer="baseline",
                                      earlier_predicted=earlier,
                                      newer_predicted=earlier.copy())])
    text = paired_text([paired])
    assert ("baseline isn't compared row by row: it predicts each of these rows the same in "
            "both runs") in text, text
    assert "the newer run's baseline" not in text


def test_the_paired_difference_says_it_is_at_this_run_s_confidence_level() -> None:
    text = paired_text([paired_target()])
    assert f"at this run's confidence level, {level_text(PAIRED_LEVEL)}" in text, text


def test_every_paired_measure_carries_the_target_s_unit_and_which_sign_says_what() -> None:
    paired = dataclasses.replace(paired_target(), measured_in="days")
    text = paired_text([paired])
    for measure in ("p90 error", "bias"):
        sentence = text[text.index(f"{measure}, newer less earlier:"):]
        sentence = sentence[:sentence.index(".", sentence.index(")")) + 1]
        assert re.search(rf"{measure}, newer less earlier: \S+ days \(", sentence), sentence
    assert "below 0 where the newer run's model misses less" in text
    assert "read each run's bias above by its distance from 0" in text
    assert "skill, newer less earlier:" in text
    assert "above 0 where the newer run's model misses less" in text


def test_each_paired_difference_is_weighted_as_the_scores_are() -> None:
    plain = paired_target()
    weights = np.where(plain.units % 2 == 0, 3.0, 0.5)
    weighted = dataclasses.replace(plain, weights=weights)
    differences = comparing.paired_differences_of(weighted, level=PAIRED_LEVEL,
                                                  seed=PAIRED_SEED)
    (model,) = weighted.models
    earlier = error_measures_of(weighted.actual, model.earlier_predicted, weighted.units,
                                PAIRED_SEED, level=PAIRED_LEVEL, weights=weights)
    newer = error_measures_of(weighted.actual, model.newer_predicted, weighted.units,
                              PAIRED_SEED, level=PAIRED_LEVEL, weights=weights)
    for line in differences.itertuples():
        assert line.difference == pytest.approx(newer[line.measure][0]
                                                - earlier[line.measure][0], abs=1e-9)
    unweighted = comparing.paired_differences_of(plain, level=PAIRED_LEVEL, seed=PAIRED_SEED)
    assert not np.allclose(differences["difference"], unweighted["difference"])
