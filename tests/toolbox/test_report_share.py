"""A selected Topic and its evidence can leave the Study together."""

import json
import shutil
from collections.abc import Callable
from dataclasses import replace
from itertools import count
from pathlib import Path
from statistics import median

import pytest
import report_checks
from scaling import allowed_growth, report_cost
from test_report import METHOD_ENTRIES, _ledger, calibration_table, graph_request
from test_refusals import worded_in_rules
from test_report_gallery import DRAWN_FOR
from test_run import Calls, edit_run_file, publication_run, write_note

from eda_helper import report, report_history, workflows
from eda_helper.graph_menu import graph_chart, request_of
from eda_helper.records import StepInputs
from eda_helper.refusals import Refused
from eda_helper.report_overview import Finding
from eda_helper.report_history import published_generation
from eda_helper.text import number_text


@pytest.fixture
def orders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Calls]:
    return _publish(tmp_path, monkeypatch, graph=True)


def _publish(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *,
             graph: bool = False, mixed: bool = False, names: int = 0,
             detail: str = "") -> tuple[Path, Calls]:
    calls = Calls()
    study = tmp_path / "study"
    study.mkdir()
    run, folder = publication_run(study, monkeypatch, "explore", calls, [], [])
    workflow = workflows.WORKFLOWS["explore"]
    if detail:
        edit_run_file(folder, lambda content: content["report"].update(
            preferred_page_mib=1, warning_page_mib=1))

    def plan(inputs: StepInputs) -> report.ReportPlan:
        original = workflow.report(inputs)
        finding, = original.findings
        rows = [replace(_ledger()[1], columns=["wait"], note=detail), _ledger()[2]]
        inputs.earlier["measure"] = replace(inputs.earlier["measure"], ledger_entries=rows)
        links = report.links_of(inputs, [])
        counts = links.artifacts["table:counts"]
        links.artifacts["table:model"] = replace(counts, id="table:model", title="model")
        table = calibration_table()
        source = "table:calibration-source"
        links.artifacts[source] = replace(counts, id=source, data=table, title="Calibration")
        request = request_of(graph_request("calibration", "actual_share", "predicted_share",
                                           table=source))
        chart = graph_chart(request, table, drawn_for=DRAWN_FOR, seed=7)
        findings = (
            Finding(topic="eda", text="Order checks", evidence="ledger-1"),
            replace(finding, warnings=("Returns are incomplete.",)),
            Finding(topic="data_quality", text="Private source finding",
                    evidence="table:model"),
        )
        return replace(original, links=links, opening=original.opening + detail,
                       graphs=((request, chart),) if graph else (),
                       extra_topics={request.artifact_id: ("eda",)},
                       data_names=["width", *(f"column-{i}" for i in range(names))],
                       qualifications=("Validation < 20 orders." + detail,),
                       artifact_topics={source: ("eda", "data_quality")} if mixed else {},
                       method_entries=METHOD_ENTRIES, findings=findings)

    monkeypatch.setitem(workflows.WORKFLOWS, "explore", replace(workflow, report=plan))
    run.go()
    write_note(folder, "eda.distributions", "Check backorders")
    write_note(folder, "data_quality.source_checks", "Private source note")
    run.go()
    return folder, calls


@pytest.mark.parametrize("large", [False, True])
def test_page_warnings_and_combined_size_follow_the_copy(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, large: bool) -> None:
    from eda_helper.report_share import export_topics

    folder, _ = _publish(tmp_path, monkeypatch, detail="Orders " * 160_000 if large else "")
    shared = export_topics(folder, tmp_path / "share", ["eda"])
    for entry in (folder / "overview.html", shared):
        generation, = entry.parent.glob("report-*")
        pages = [entry, *generation.glob("*.html")]
        total = sum(path.stat().st_size for path in pages)
        assert f"HTML pages total {number_text(total / 2**20)} MiB" in entry.read_text(
            encoding="utf-8")
        assert (entry.stat().st_size > 2**20) == large
        assert any(p.stat().st_size > 2**20 for p in generation.glob("library*.html")) == large
        for path in pages:
            html = path.read_text(encoding="utf-8")
            if path.stat().st_size > 2**20:
                assert "exceeds 1 MiB and may open slowly" in html
            else:
                assert "may open slowly" not in html


def test_selected_topic_travels_with_only_its_evidence(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, calls = _publish(tmp_path, monkeypatch)
    destination = folder / "share"
    export_topics(folder, destination, ["eda"])
    moved = destination.rename(tmp_path / "share")
    entry = moved / "overview.html"
    overview = entry.read_text(encoding="utf-8")
    assert "Order totals" in overview and "Returns are incomplete." in overview
    assert '"width"' not in overview
    assert "Validation &lt; 20 orders." in overview
    assert "Excluded from this shared copy" in overview
    assert "Excluded" in overview and "/data_quality.html" not in overview
    assert "/library.html" in overview and "/eda.html" in overview
    assert "/packet/table/counts.csv" in overview
    generation = published_generation(moved)
    topic = (generation / "eda.html").read_text(encoding="utf-8")
    library = (generation / "library.html").read_text(encoding="utf-8")
    assert 'id="ledger-1"' in library and 'id="ledger-2"' not in library
    assert "Check backorders" in topic and "packet/table/preview.csv" in topic
    assert "Check backorders" in (generation / "packet/notes.md").read_text(encoding="utf-8")
    assert not list(moved.rglob("calibration-source.csv"))
    for name in ("counts", "preview"):
        copy, = moved.rglob(f"{name}.csv")
        original = published_generation(folder) / "packet/table" / copy.name
        assert copy.read_bytes() == original.read_bytes()
    for path in moved.rglob("*"):
        assert path.name not in ("data_quality.html", "model.csv")
        if path.is_file():
            assert b"Private source" not in path.read_bytes()
    assert not report_checks.problems_in_report(entry, is_effects=False)
    assert calls.steps_called() == ["measure"]


def test_graph_carries_its_table(orders: tuple[Path, Calls], tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, calls = orders
    shared = tmp_path / "graphs"
    entry = export_topics(folder, shared, ["eda"])
    assert not report_checks.problems_in_report(entry, is_effects=False)
    table, = shared.rglob("calibration-source.csv")
    original = published_generation(folder) / "packet/table" / table.name
    assert table.read_bytes() == original.read_bytes()
    assert len(list(shared.rglob("*.svg"))) == 1
    assert calls.steps_called() == ["measure"]


def test_shared_input_requires_all_its_topics(tmp_path: Path,
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    from eda_helper.report_share import export_topics

    folder, _ = _publish(tmp_path, monkeypatch, graph=True, mixed=True)
    with pytest.raises(Refused, match="data_quality"):
        export_topics(folder, tmp_path / "partial", ["eda"])
    export_topics(folder, tmp_path / "both", ["eda", "data_quality"])


@pytest.mark.scaling
def test_growth_with_run_wide_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from eda_helper.report_share import export_topics

    jobs = []
    destinations = count()
    for names in (16384, 32768):
        root = tmp_path / str(names)
        root.mkdir()
        folder, _ = _publish(root, monkeypatch, names=names)

        def share(run: Path = folder) -> None:
            entry = export_topics(run, tmp_path / f"copy-{next(destinations)}", ["eda"])
            assert "column-" not in entry.read_text(encoding="utf-8")

        jobs.append((names, 1, share))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(cost.observed_range, small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= 3 * small.peak_bytes


@pytest.mark.parametrize("fault", ["missing", "mixed", "changed", "ledger", "alias"])
def test_refuse_incomplete_or_unrelated_evidence(
        orders: tuple[Path, Calls], tmp_path: Path, fault: str) -> None:
    from eda_helper.report_share import export_topics

    folder, calls = orders
    generation = published_generation(folder)
    if fault == "missing":
        (generation / "packet/table/calibration-source.csv").unlink()
    elif fault == "alias":
        path = generation / "packet/table/calibration-source.csv"
        alias = path.rename(path.with_name("alias.csv"))
        try:
            path.symlink_to(alias)
        except OSError:
            pytest.skip("This machine cannot create symbolic links.")
    elif fault == "ledger":
        path = generation / "library.html"
        content = path.read_text(encoding="utf-8")
        assert "0.004" in content
        path.write_text(content.replace("0.004", "0.123"), encoding="utf-8")
    elif fault == "changed":
        path = generation / "packet/table/calibration-source.csv"
        path.write_text("private", encoding="utf-8")
    else:
        # The same physical file also contains a result outside the selected closure.
        manifest = report_history.publication_of(generation)
        for item in manifest["evidence"]:
            if item["key"] == "table:model":
                item["destination"] = "packet/table/calibration-source.csv"
        path = generation / report_history.PUBLICATION
        path.write_text(json.dumps(manifest), encoding="utf-8")
    destination = tmp_path / "share"
    with pytest.raises(Refused, match="library" if fault == "ledger" else "source") as refused:
        export_topics(folder, destination, ["eda"])
    assert worded_in_rules(str(refused.value))
    assert not destination.exists()
    assert calls.steps_called() == ["measure"]


def test_export_refusals_arrive_in_rules_words(tmp_path: Path,
                                               monkeypatch: pytest.MonkeyPatch) -> None:
    # A refusal from inside the export reaches the person word for word, not reworded as a
    # failed verification.
    from eda_helper.report_share import export_topics

    folder, calls = _publish(tmp_path, monkeypatch, graph=True, mixed=True)
    taken = tmp_path / "taken"
    taken.mkdir()
    for destination, topics in [(tmp_path / "text", "eda"), (tmp_path / "none", []),
                                (tmp_path / "unknown", ["eda", "orders"]),
                                (tmp_path / "partial", ["eda"]), (taken, ["eda"]),
                                (folder / "inside", ["eda"])]:
        with pytest.raises(Refused) as refused:
            export_topics(folder, destination, topics)
        assert worded_in_rules(str(refused.value)), str(refused.value)
        assert destination == taken or not destination.exists()
    assert calls.steps_called() == ["measure"]


def _rewrite_publication(folder: Path,
                         change: Callable[[dict[str, object]], object]) -> None:
    """Apply `change` to the published generation's record, as an older or damaged run's."""
    generation = published_generation(folder)
    manifest = report_history.publication_of(generation)
    change(manifest)
    path = generation / report_history.PUBLICATION
    path.write_text(json.dumps(manifest), encoding="utf-8")


def test_an_export_naming_no_topic_says_to_name_one(
        orders: tuple[Path, Calls], tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, _ = orders
    with pytest.raises(Refused, match="at least one Topic") as refused:
        export_topics(folder, tmp_path / "share", [])
    assert worded_in_rules(str(refused.value))


def test_a_report_with_no_completed_topic_says_there_is_nothing_to_export(
        orders: tuple[Path, Calls], tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, _ = orders
    _rewrite_publication(folder, lambda manifest: manifest.update(topics={}))
    with pytest.raises(Refused) as refused:
        export_topics(folder, tmp_path / "share", ["eda"])
    assert str(refused.value) == (
        "No Topic in this Report completed, so there is nothing to export.")
    assert worded_in_rules(str(refused.value))


def test_a_report_published_before_selective_sharing_says_a_new_run_makes_its_index(
        orders: tuple[Path, Calls], tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, _ = orders
    _rewrite_publication(folder, lambda manifest: manifest.pop(report_history.EVIDENCE_HASHES))
    with pytest.raises(Refused) as refused:
        export_topics(folder, tmp_path / "share", ["eda"])
    message = str(refused.value)
    assert worded_in_rules(message)
    assert "sharing records" not in message
    for words in ("selective sharing", "evidence index", "new run"):
        assert words in message, words


def test_a_report_that_cannot_be_verified_says_so_plainly_then_names_the_fault(
        orders: tuple[Path, Calls], tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, _ = orders
    source = published_generation(folder) / "packet/table/calibration-source.csv"
    source.write_text("private", encoding="utf-8")
    with pytest.raises(Refused) as refused:
        export_topics(folder, tmp_path / "share", ["eda"])
    message = str(refused.value)
    assert worded_in_rules(message)
    first, rest = message.split(". ", 1)
    assert "verified" in first and "packet/table/calibration-source.csv" not in first
    assert "packet/table/calibration-source.csv" in rest


def test_a_run_with_only_report_html_is_told_to_rebuild_it_before_exporting(
        orders: tuple[Path, Calls], tmp_path: Path) -> None:
    from eda_helper.report_share import export_topics

    folder, calls = orders
    shutil.rmtree(published_generation(folder))
    (folder / "overview.html").unlink()
    (folder / "report.html").write_bytes(b"Original Report")
    with pytest.raises(Refused, match=r"run\.rebuild_report\(\)") as refused:
        export_topics(folder, tmp_path / "share", ["eda"])
    assert worded_in_rules(str(refused.value))
    assert not (tmp_path / "share").exists()
    assert calls.steps_called() == ["measure"]
