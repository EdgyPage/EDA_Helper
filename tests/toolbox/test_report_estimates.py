"""Report generation and Workflow estimates from comparable measurements."""

import inspect
import json
from functools import partial
from pathlib import Path
from statistics import median

import pytest
from scaling import allowed_growth, report_cost
from test_report_gallery import distribution
from test_run_plan import (CLEAN, TYPES, explore_run_file, orders_table, plant_runs,
                           write_clean_dataset)

from eda_helper import new_study, report, report_history, run_summary, runtime_growth
from eda_helper.notes import NOTES_FILE, read_notes
from eda_helper.paths import OVERVIEW, PACKET_FOLDER, RUN_FILE
from eda_helper.records import StepInputs
from eda_helper.report_pages import Section
from eda_helper.report_publish import publish
from eda_helper.report_topics import TOPICS, Contribution
from eda_helper.run_file import starting_run_file, write_run_file


def test_pending_plan_matches_finished_work_only_with_the_same_decisions(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tmp_path = tmp_path / "study"
    study = new_study(tmp_path)
    write_clean_dataset(tmp_path, orders_table(), TYPES)
    plant_runs(tmp_path, [900, 1800])
    content = explore_run_file(targets={"revenue": ["staff", "site"]}, grouping=["site"],
                               periods=[], clean_datasets=[CLEAN])
    content["objective"]["question"] = "What relates to revenue?"
    sizes = run_summary.dataset_sizes_of(content, tmp_path).sizes
    for version in (1, 2):
        run = tmp_path / f"run-explore-orders-{version}"
        folder = run / "report-12345678"
        folder.mkdir()
        finished = {**content, "decisions": {"run-plan": {"answer": "accept"}}}
        metrics = {"workload": run_summary.workload_key(finished, sizes["n"], sizes["c"]),
                   "graph_seconds": version, "assembly_seconds": 2, "verification_seconds": 1}
        manifest = {"run": run.name, "generation": folder.name, "metrics": metrics}
        index = folder / report_history.PUBLICATION
        index.write_text(json.dumps(manifest), encoding="utf-8")
        (run / OVERVIEW).write_text(f'<a href="{folder.name}/library.html">Library</a>',
                                    encoding="utf-8")
    pending = tmp_path / "run-explore-orders-3"
    run = study.new_run("explore", "orders")
    write_run_file(content, pending / RUN_FILE)
    run.go()
    evidence = capsys.readouterr().out
    assert "relative to run-explore-orders-2" in evidence
    assert "graphs 0.5×" in evidence
    assert "whole Workflow" in evidence
    finished["decisions"]["leave_out:staff"] = {"answer": "accept"}
    metrics["workload"] = run_summary.workload_key(finished, sizes["n"], sizes["c"])
    index.write_text(json.dumps(manifest), encoding="utf-8")
    run.go()
    assert "need a baseline" in capsys.readouterr().out


def test_replacement_keeps_the_previous_generation_and_time_in_its_comparison(
        tmp_path: Path) -> None:
    run = tmp_path / "run-explore-orders-1"
    run.mkdir()
    content = starting_run_file("explore")
    inputs = StepInputs(run_file={**content, report.NOTES_SECTION: {}}, study_folder=tmp_path)
    section = Section(key=TOPICS["eda"].sections[0], label="Days", finding="<p>Orders</p>")
    topic = Contribution(key="eda", required=(), renderer=lambda inputs, links: [section])
    plan = report.ReportPlan(context="<p>Orders</p>", graph_seconds=1)
    entry = publish(run, inputs, plan, (topic,), content, rebuilt=False)
    previous = report_history.published_folder(entry)
    first = report_history.report_metrics(run)
    seconds = 1 + first["assembly_seconds"] + first["verification_seconds"]
    publish(run, inputs, plan, (topic,), content, rebuilt=False)
    current = report_history.report_metrics(run)
    assert not previous.exists()
    assert current["baseline_generation"] == previous.name
    assert current["baseline_seconds"] == seconds
    assert current["generation_ratio"] == pytest.approx(
        (1 + current["assembly_seconds"] + current["verification_seconds"]) / seconds)


def test_generation_costs_follow_the_published_selection(tmp_path: Path) -> None:
    content = starting_run_file("explore")
    request, chart = distribution()
    plan = report.ReportPlan(context="<p>Orders</p>", graphs=((request, chart),),
                             extra_topics={request.artifact_id: ("preparation_impact",)})
    contributions = []
    for key in ("eda", "preparation_impact"):
        section = Section(key=TOPICS[key].sections[0], label="Days", finding="<p>Orders</p>")
        contributions.append(Contribution(key=key, required=(),
                                          renderer=lambda inputs, links, item=section: [item]))

    for selection, generated, fresh, reused in [(None, 2, 2, 1), (["eda"], 1, 0, 0)]:
        content["report"]["topics"] = selection
        notes = read_notes(tmp_path / NOTES_FILE)
        inputs = StepInputs(run_file={**content, report.NOTES_SECTION: notes},
                            study_folder=tmp_path.parent)
        overview = publish(tmp_path, inputs, plan, tuple(contributions), content,
                           rebuilt=selection is not None)
        folder, = tmp_path.glob("report-*")
        sizes = [page.stat().st_size for page in [overview, *folder.glob("*.html")]]
        packet = folder / PACKET_FOLDER
        metrics = report_history.report_metrics(tmp_path)
        assert metrics["applicable_topics"] == 2
        assert metrics["generated_topics"] == generated
        assert metrics["rebuilt_topics"] == fresh
        # The overview, gallery and library each occupy one more page.
        assert metrics["pages"] == len(sizes) == generated + 3
        assert metrics["unique_artifacts"] == 1
        assert metrics["reused_artifacts"] == reused
        assert metrics["html_bytes"] == sum(sizes)
        assert metrics["largest_page_bytes"] == max(sizes)
        assert metrics["packet_bytes"] == sum(
            path.stat().st_size for path in packet.rglob("*") if path.is_file())
        assert metrics["assembly_seconds"] > 0
        assert metrics["verification_seconds"] > 0
        # The publisher received an already drawn chart.
        assert metrics["graph_seconds"] is None
        assert metrics["generation_ratio"] is None
        library = (folder / "library.html").read_text(encoding="utf-8").lower()
        assert "applicable topics" in library and "generated topics" in library


BASELINE = {"analysis": (0, 6), "graphs": (4, 8), "assembly": (8, 9),
            "verification": (9, 10)}
LARGER = {"analysis": (0, 12), "graphs": (4, 16), "assembly": (16, 17),
          "verification": (17, 21)}


def test_estimate_weights_the_observed_time_once_per_workload() -> None:
    # 10 and 21 seconds of elapsed work. Adding the components gives 12 and 29.
    estimate = run_summary.compare_components(
        baseline=BASELINE, name="orders-1", workload="Explore, two histograms",
        samples=[LARGER, BASELINE, LARGER])
    assert estimate.ratios == {"analysis": 2, "graphs": 3, "assembly": 1, "verification": 4}
    assert estimate.total_ratio == pytest.approx(2.1)
    assert estimate.total_range == pytest.approx((1, 2.1))
    assert estimate.name == "orders-1"
    assert estimate.workload == "Explore, two histograms"


@pytest.mark.scaling
def test_estimate_scales_with_comparable_history() -> None:
    """Double the history with four overlapping or adjacent intervals per Run."""
    jobs = []
    for count in (24_576, 49_152):
        samples = [BASELINE, LARGER] * (count // 2)
        compare = partial(run_summary.compare_components, baseline=BASELINE,
                          name="orders-1", workload="Explore", samples=samples)
        estimate = compare()
        assert estimate.total_range == pytest.approx((1, 2.1))
        assert estimate.total_ratio == pytest.approx(1.55)
        jobs.append((count, count * 4, compare))
    cost = report_cost(jobs, rows=0, repeats=5)
    print(cost)
    small, large = cost.samples
    assert median(cost.ratios) <= allowed_growth()
    # Exact medians retain one ratio per sample.
    assert large.peak_bytes <= allowed_growth() * small.peak_bytes


def test_estimate_keeps_supported_components_without_a_total() -> None:
    partial = dict(LARGER)
    del partial["verification"]
    estimate = run_summary.compare_components(
        baseline=BASELINE, name="orders-1", workload="Explore", samples=[partial])
    assert estimate.ratios == {"analysis": 2, "graphs": 3, "assembly": 1}
    assert estimate.total_ratio is None
    assert "verification" in estimate.reason.lower()


def test_components_are_compared_from_run_summary_alone() -> None:
    """One home for the comparison: `runtime_growth` doesn't re-export it, and it compares
    one workload, so it takes no second one to check against."""
    assert not hasattr(runtime_growth, "compare_components")
    parameters = inspect.signature(run_summary.compare_components).parameters
    assert "proposed_workload" not in parameters


@pytest.mark.parametrize("name, samples", [("orders-1", []), ("", [LARGER])])
def test_missing_history_or_baseline_yields_no_ratio(name, samples) -> None:
    estimate = run_summary.compare_components(
        baseline=BASELINE, name=name, workload="Explore", samples=samples)
    assert not estimate.ratios
    assert estimate.total_ratio is None
    assert estimate.reason
