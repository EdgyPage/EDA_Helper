"""A saved Report remains readable after edits and a move."""

import ast
import json
import re
import shutil
from itertools import count
from pathlib import Path

import pytest
import scaling
from test_refusals import worded_in_rules
from test_run import Calls, notes_text, publication_run, published_orders, write_note

import eda_helper as eh
from eda_helper import report_history
from eda_helper.paths import OVERVIEW
from eda_helper.refusals import Refused
from eda_helper.report_evidence import Evidence
from eda_helper.report_pages import TopicPage

TOOLBOX = Path(eh.__file__).parent
# The ticket's modules: a frozen record among them is never filled after it is made.
SPLIT = ("report_publish", "report_history", "run_summary", "report_build", "report_gallery")
# The publisher's other jobs, which it calls and no longer holds.
NOT_PUBLISHING = ("_Topics", "_read_previous", "published_generation", "verify_snapshot",
                  "check_pages", "verify_pages", "links_in", "_measure", "_generation_cost",
                  "_generation_comparison", "_show_metrics", "_save_index")
# The publication record's reader, metrics and names, kept where the record is written.
RECORD_NAMES = ("publication_of", "published_folder", "report_metrics", "PUBLICATION",
                "GENERATION")


def test_snapshot_keeps_the_published_pages_notes_and_evidence_after_replacement(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    faults = []
    run, folder = publication_run(tmp_path, monkeypatch, "explore", calls, [], faults)
    run.go()
    first = published_orders(folder, 3)
    write_note(folder, "eda.distributions", "Check backorders")
    run.go()
    assert not first.parent.exists()
    previous = published_orders(folder, 3)
    original = notes_text(folder)
    entry = run.snapshot_report("baseline")
    assert entry.name == "overview.html"
    assert "baseline" in entry.parts
    write_note(folder, "eda.distributions", "Added December")
    (folder / "checkpoints/measure.json").unlink()
    faults.append("recount")
    run.go()
    current = published_orders(folder, 4)
    assert "Added December" in current.read_text(encoding="utf-8")
    assert not previous.parent.exists()
    with pytest.raises(Refused, match="baseline") as refused:
        run.snapshot_report("baseline")
    assert worded_in_rules(str(refused.value))
    saved = published_orders(entry.parent, 3)
    page = saved.read_text(encoding="utf-8")
    assert "Check backorders" in page and "Added December" not in page
    assert (saved.parent / "packet/notes.md").read_text(encoding="utf-8") == original
    assert calls.steps_called() == ["measure", "measure"]


@pytest.mark.parametrize("missing", ["eda.html", "packet/table/counts.csv", "packet/notes.md"])
def test_snapshot_refuses_an_incomplete_copy(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: str) -> None:
    run, folder = publication_run(tmp_path, monkeypatch, "explore", Calls(), [], [])
    run.go()
    with pytest.raises(Refused, match="trailing") as refused:
        run.snapshot_report("baseline ")
    assert worded_in_rules(str(refused.value))
    with pytest.raises(Refused) as refused:
        run.snapshot_report("-baseline")
    assert worded_in_rules(str(refused.value))
    (published_orders(folder, 3).parent / missing).unlink()
    with pytest.raises(Refused, match="incomplete") as refused:
        run.snapshot_report("baseline")
    assert worded_in_rules(str(refused.value))
    assert not list(folder.rglob("baseline"))


@pytest.mark.scaling
def test_snapshot_cost_as_packet_files_double(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, folder = publication_run(tmp_path, monkeypatch, "explore", Calls(), [], [])
    run.go()
    packet = published_orders(folder, 3).parent / "packet"
    names = count()

    def job_at(files: int):
        for index in range(files):
            (packet / f"extra-{index}.csv").write_bytes(b"n\n" + b"1\n" * 2048)
        entry = run.snapshot_report(str(next(names)))
        assert len(list(entry.parent.rglob("extra-*.csv"))) == files
        return lambda: run.snapshot_report(str(next(names)))

    scaling.check_time_scales(job_at, (32, 64))


@pytest.mark.parametrize("missing", [False, True])
def test_moved_historical_run_only_rebuilds_on_request_from_saved_results(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: bool) -> None:
    calls = Calls()
    study = tmp_path / "original"
    study.mkdir()
    run, folder = publication_run(study, monkeypatch, "explore", calls, [], [])
    run.go()
    shutil.rmtree(published_orders(folder, 3).parent)
    (folder / "overview.html").unlink()
    for path in folder.glob("exposure-*"):
        path.unlink()
    (folder / "report.html").write_bytes(b"Original Report")
    (folder / "packet").mkdir(exist_ok=True)
    (folder / "packet/orders.csv").write_bytes(b"orders\n3\n")
    if missing:
        (folder / "checkpoints/measure.json").unlink()
    moved = study.rename(tmp_path / "moved")
    folder = moved / folder.name
    originals = {path: path.read_bytes() for path in folder.rglob("*") if path.is_file()}
    reopened = eh.open_study(moved).open_run("orders")
    with pytest.raises(Refused, match="rebuild_report"):
        reopened.go()
    with pytest.raises(Refused, match="overview.html") as refused:
        reopened.snapshot_report("baseline")
    assert worded_in_rules(str(refused.value))
    assert not list(folder.rglob("overview.html"))
    if missing:
        with pytest.raises(Refused, match="measure") as refused:
            reopened.rebuild_report()
        assert worded_in_rules(str(refused.value))
        assert not list(folder.rglob("overview.html"))
    else:
        entry = reopened.rebuild_report()
        assert entry.name == "overview.html"
        published_orders(entry.parent, 3)
        assert (f"Run {folder.name} itself, whose Report was written before this one — unknown"
                in entry.read_text(encoding="utf-8"))
    assert calls.steps_called() == ["measure"]
    for path, content in originals.items():
        assert path.read_bytes() == content


def module_tree(name: str) -> ast.Module:
    return ast.parse((TOOLBOX / f"{name}.py").read_text(encoding="utf-8"))


def defined_names(tree: ast.Module) -> set[str]:
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names.update(target.id for target in targets if isinstance(target, ast.Name))
    return names


def imported_modules(tree: ast.Module) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            found.add(node.module or "")
            found.update(f"{node.module or ''}.{alias.name}".lstrip(".")
                         for alias in node.names)
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return {name.rpartition(".")[2] if name.startswith("eda_helper.") else name
            for name in found}


def test_report_history_holds_the_manifest_and_never_imports_the_publisher() -> None:
    tree = module_tree("report_history")
    assert "report_publish" not in imported_modules(tree)
    assert {"published_generation", "verify_snapshot", "check_pages", "verify_pages",
            "TopicRecord"} <= defined_names(tree)


def test_the_publisher_keeps_the_folder_switch_and_calls_the_rest() -> None:
    names = defined_names(module_tree("report_publish"))
    assert {"publish", "_refresh_packet"} <= names
    assert names.isdisjoint(NOT_PUBLISHING), sorted(names & set(NOT_PUBLISHING))


def test_the_publication_record_is_read_in_one_place() -> None:
    defining = {}
    reading = set()
    for path in sorted(TOOLBOX.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for name in defined_names(tree) & set(RECORD_NAMES):
            defining.setdefault(name, set()).add(path.stem)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and (
                    node.func.attr in ("read_text", "open", "read_bytes")):
                segment = ast.get_source_segment(source, node) or ""
                if "PUBLICATION" in segment or "publication.json" in segment:
                    reading.add(path.stem)
    assert defining == {name: {"report_history"} for name in RECORD_NAMES}
    assert reading == {"report_history"}


def test_a_frozen_record_is_never_filled_after_it_is_made() -> None:
    found = []
    for module in SPLIT:
        for node in ast.walk(module_tree(module)):
            if not isinstance(node, ast.ClassDef) or not any(
                    isinstance(d, ast.Call) and any(k.arg == "frozen" and getattr(
                        k.value, "value", False) for k in d.keywords)
                    for d in node.decorator_list):
                continue
            for item in node.body:
                value = getattr(item, "value", None)
                if isinstance(value, ast.Call) and any(
                        k.arg == "default_factory" and getattr(k.value, "id", "") in (
                            "dict", "list", "set") for k in value.keywords):
                    found.append(f"{module}.{node.name}.{item.target.id}")
    assert found == []


def test_no_module_but_the_gallery_s_own_changes_a_built_gallery() -> None:
    for module in ("report_publish", "report_history", "report_build"):
        source = (TOOLBOX / f"{module}.py").read_text(encoding="utf-8")
        assert ".evidence[:]" not in source and "placements.pop(" not in source, module


SAVED_TOPIC = {
    "headings": ["eda.relationships", "eda.graph_gallery"],
    "drawings": [{"key": "graph:days", "destination": "packet/graphs/days.svg",
                  "label": "Days", "requires": ["table:days"],
                  "companions": ["packet/graphs/days.csv"]}],
    "drawing_hashes": {"packet/graphs/days.svg": "a1", "packet/graphs/days.csv": "b2"},
    "references": ["model_evaluation.html"],
    "pages": [{"filename": "eda.html", "html": "", "section_keys": ["relationships"],
               "oversized_sections": [], "warning": False},
              {"filename": "eda-2.html", "html": "", "section_keys": ["eda-graph:days"],
               "oversized_sections": ["eda-graph:days"], "warning": True}],
    "fingerprint": "f" * 64,
    "hashes": {"eda.html": "c3", "eda-2.html": "d4"},
}


def test_a_topic_record_reads_and_writes_the_saved_manifest_s_form() -> None:
    from eda_helper.report_history import TopicRecord
    record = TopicRecord.read(json.loads(json.dumps(SAVED_TOPIC)))
    assert record.pages == (
        TopicPage(filename="eda.html", html="", section_keys=("relationships",),
                  oversized_sections=(), warning=False),
        TopicPage(filename="eda-2.html", html="", section_keys=("eda-graph:days",),
                  oversized_sections=("eda-graph:days",), warning=True))
    assert record.drawings == (
        Evidence(key="graph:days", destination="packet/graphs/days.svg", label="Days",
                 requires=("table:days",), companions=("packet/graphs/days.csv",)),)
    assert record.fingerprint == SAVED_TOPIC["fingerprint"]
    assert list(record.references) == SAVED_TOPIC["references"]
    assert list(record.headings) == SAVED_TOPIC["headings"]
    assert record.hashes == SAVED_TOPIC["hashes"]
    assert record.drawing_hashes == SAVED_TOPIC["drawing_hashes"]
    written = json.loads(json.dumps(record.written()))
    assert written == SAVED_TOPIC
    assert TopicRecord.read(written) == record


def test_the_manifest_s_topic_fields_are_read_only_by_the_topic_record() -> None:
    keys = ("pages", "hashes", "drawing_hashes", "references", "fingerprint", "headings",
            "drawings")
    for module in ("report_publish", "report_history", "report_share"):
        source = (TOOLBOX / f"{module}.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        record = next((node for node in tree.body if isinstance(node, ast.ClassDef)
                       and node.name == "TopicRecord"), None)
        if record is not None:
            lines = source.splitlines()
            del lines[record.lineno - 1:record.end_lineno]
            source = "\n".join(lines)
        for key in keys:
            assert f'["{key}"]' not in source and f'get("{key}"' not in source, (module, key)
        if module != "report_history":
            assert "TopicPage(**" not in source and "Evidence(**" not in source, module


def topic_page_linking(folder: Path, href: str) -> TopicPage:
    """A Topic page, `eda.html`, holding one section and one link to `href`."""
    folder.mkdir()
    (folder / "eda.html").write_text(f'<section id="plan"></section><a href="{href}">x</a>',
                                     encoding="utf-8")
    return TopicPage(filename="eda.html", section_keys=("plan",), oversized_sections=(),
                     warning="", html="")


@pytest.mark.parametrize("href", ["?view=decide#plan", "?view=evidence"])
def test_a_topic_page_s_link_to_its_own_view_is_checked_on_that_page(tmp_path: Path,
                                                                   href: str) -> None:
    folder = tmp_path / "report-orders"
    eda = topic_page_linking(folder, href)
    (folder / OVERVIEW).write_text("<h1>Report</h1>", encoding="utf-8")
    report_history.verify_pages(folder, [eda], "<h1>Report</h1>")


@pytest.mark.parametrize(("href", "fault"), [("?view=decide#missing", "eda.html#missing"),
                                              ("?view=summary", "Invalid Report path")])
def test_a_view_link_to_no_section_or_no_view_is_refused(tmp_path: Path, href: str,
                                                         fault: str) -> None:
    folder = tmp_path / "report-orders"
    eda = topic_page_linking(folder, href)
    with pytest.raises(ValueError, match=re.escape(fault)):
        report_history.verify_pages(folder, [eda], "<h1>Report</h1>")
