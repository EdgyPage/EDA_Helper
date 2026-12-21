"""Publication of one large section per Topic under different memory budgets."""

from collections.abc import Callable
from pathlib import Path
from statistics import median

import pandas as pd
import pytest
import report_checks
from scaling import FLAT_PEAK_GROWTH, allowed_growth, check_time_scales, report_cost
from test_refusals import worded_in_rules
from test_report_overview import published_index_problems, row_of

from eda_helper import read, report, report_history
from eda_helper.report_figures import register_drawing
from eda_helper.paths import OVERVIEW
from eda_helper.charts_distributions import Chart
from eda_helper.records import ArtifactData, StepInputs
from eda_helper.refusals import Refused
from eda_helper.report_pages import Section
from eda_helper.report_pages import TopicPage
from eda_helper.report_publish import finish_overview, publish
from eda_helper.report_topics import TOPICS, Contribution
from eda_helper.run_file import starting_run_file


def publication(folder: Path, count: int, *, body: str = "",
                required: tuple[str, ...] = (),
                chosen: list[str] | None = None) -> Callable[[], Path]:
    folder.mkdir()
    content = starting_run_file("explore")
    content["report"].update(preferred_page_mib=1, warning_page_mib=2, memory_share=0.25,
                             topics=chosen)
    inputs = StepInputs(run_file={**content, report.NOTES_SECTION: {}},
                        study_folder=folder.parent)
    plan = report.ReportPlan(context="<p>Orders</p>", links=report.links_of(inputs, []))
    topics = list(TOPICS.values())[:count]
    contributions = []
    for topic in topics:
        section = Section(key=topic.sections[0], label=topic.question,
                          finding=body or "<p>" + "Orders " * 100_000 + "</p>")
        contributions.append(Contribution(key=topic.key, required=required,
                                          renderer=lambda inputs, links, item=section: [item]))

    def run() -> Path:
        return publish(folder, inputs, plan, tuple(contributions), content, rebuilt=False)

    return run


def test_warning_includes_the_bytes_of_resolved_library_links(tmp_path: Path) -> None:
    def topic_with_padding(folder: Path, padding: int) -> Path:
        body = 'x' * padding + '<a href="#guide-spearman-rho">Method</a>'
        publication(folder, 1, body=body)()
        return report_checks.topic_path(folder, next(iter(TOPICS)))

    sample = topic_with_padding(tmp_path / "sample", 0)
    assert 'href="library.html#guide-spearman-rho"' in sample.read_text(encoding="utf-8")
    topic = topic_with_padding(tmp_path / "orders", 2 * 2**20 + 1 - sample.stat().st_size)
    assert "exceeds 2 MiB and may open slowly" in topic.read_text(encoding="utf-8")



def test_the_overview_s_links_to_its_own_views_and_sections_stay_on_the_overview(
        tmp_path: Path) -> None:
    """A link that only switches the view, or lands on a section, is a link to the overview
    itself, and is checked there; a link to a Topic page goes into the Report's folder."""
    folder = tmp_path / "report-orders"
    folder.mkdir()
    (folder / "eda.html").write_text('<section id="plan"></section>', encoding="utf-8")
    written = finish_overview(folder, (
        '<h1>Report</h1><section id="top"></section><a href="?view=brief">Brief</a>'
        '<a href="?view=decide#top">Top</a><a href="#top">Top</a>'
        '<a href="eda.html#plan">Plan</a>'), warning_page_mib=2)
    for href in ("?view=brief", "?view=decide#top", "#top", "report-orders/eda.html#plan"):
        assert f'href="{href}"' in written, href
    (folder / OVERVIEW).write_text(written, encoding="utf-8")
    eda = TopicPage(filename="eda.html", section_keys=("plan",), oversized_sections=(),
                    warning="", html="")
    report_history.verify_pages(folder, [eda], written)


def drawing_job(folder: Path, count: int, renders: list[int], *,
                rebuilt: bool) -> Callable[[], Path]:
    folder.mkdir()
    content = starting_run_file("explore")
    inputs = StepInputs(run_file={**content, report.NOTES_SECTION: {}},
                        study_folder=folder.parent)
    plan = report.ReportPlan(context="<p>Orders</p>", links=report.links_of(inputs, []))
    topic = next(iter(TOPICS.values()))
    charts = []
    for i in range(count):
        graph = ArtifactData(id=f"graph:orders-{i}", kind="graph", title="Orders",
                             caption="Daily orders", n=1, data=pd.DataFrame({"orders": [i]}),
                             svg=f"<svg><title>Orders {i}</title><desc>Daily</desc></svg>")
        charts.append(Chart(artifact=graph, method="Count", data_table="", css=[],
                            x_title="Day", y_title="Orders", series=["Orders"],
                            legend=[], source_line="Daily"))

    def render(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
        renders.append(len(charts))
        for chart in charts:
            register_drawing(chart, links.drawn)
        return [Section(key=topic.sections[0], label="Orders", finding="<p>Daily</p>")]

    item = Contribution(key=topic.key, required=(), renderer=render)
    return lambda: publish(folder, inputs, plan, (item,), content, rebuilt=rebuilt)


@pytest.mark.parametrize("suffix", ["svg", "csv"])
def test_rebuild_reuses_only_intact_drawings(tmp_path: Path, suffix: str) -> None:
    renders = []
    folder = tmp_path / "orders"
    run = drawing_job(folder, 2, renders, rebuilt=True)

    def files() -> dict[str, bytes]:
        generation, = folder.glob("report-*")
        return {path.name: path.read_bytes() for path in generation.rglob("*")
                if path.suffix in (".csv", ".svg")}

    run()
    original = files()
    assert len(original) == 4
    run()
    assert renders == [2]
    assert files() == original
    next(folder.glob(f"report-*/**/*.{suffix}")).write_bytes(b"damaged")
    run()
    assert renders == [2, 2]
    assert files() == original


@pytest.mark.scaling
@pytest.mark.parametrize("rebuilt", [False, True])
def test_drawing_persistence_scales_with_graph_count(tmp_path: Path, rebuilt: bool) -> None:
    def job_at(count: int) -> Callable[[], Path]:
        renders = []
        folder = tmp_path / str(count)
        run = drawing_job(folder, count, renders, rebuilt=rebuilt)
        run()
        assert renders == [count]
        generation, = folder.glob("report-*")
        for suffix in ("svg", "csv"):
            assert len(list(generation.rglob(f"*.{suffix}"))) == count

        def measured() -> Path:
            renders.clear()
            result = run()
            assert renders == ([] if rebuilt else [count])
            return result

        return measured

    check_time_scales(job_at, (16, 32))


def test_publication_keeps_pages_identical_across_budgets(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def pages(mib: int) -> dict[str, str]:
        monkeypatch.setattr(read, "_available_memory_bytes", lambda: mib * 2**20)
        folder = tmp_path / str(mib)
        entry = publication(folder, 4)()
        generation, = folder.glob("report-*")
        result = {page.name: page.read_text(encoding="utf-8")
                  for page in generation.glob("*.html")}
        overview = entry.read_text(encoding="utf-8")
        result[entry.name] = overview.replace(generation.name, "current")
        metrics = report_history.report_metrics(folder)
        sizes = [path.stat().st_size for path in [entry, *generation.glob("*.html")]]
        assert metrics["html_bytes"] == sum(sizes)
        assert metrics["largest_page_bytes"] == max(sizes)
        assert "may open slowly" not in overview
        assert "Check the file size limit" in overview
        assert metrics["generated_topics"] == 4
        assert metrics["pages"] == len(result)
        result["library.html"] = report_checks.checked_generation_metrics(
            result["library.html"], generation)
        return result

    assert pages(4) == pages(64)


@pytest.mark.scaling
def test_publication_scales_with_topic_count(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A quarter of 4 MiB allows one estimated page per batch."""
    monkeypatch.setattr(read, "_available_memory_bytes", lambda: 4 * 2**20)
    jobs = [(count, count, publication(tmp_path / str(count), count)) for count in (8, 16)]
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(cost)
    for sample in cost.samples:
        generation, = (tmp_path / str(sample.requests)).glob("report-*")
        pages = {page.stem for page in generation.glob("*.html")}
        assert pages == set(list(TOPICS)[:sample.operations]) | {"library"}
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= FLAT_PEAK_GROWTH * small.peak_bytes


def test_missing_evidence_is_refused_in_rules_words(tmp_path: Path) -> None:
    # A step that left no results is the person's to rerun, so publication refuses.
    folder = tmp_path / "orders"
    with pytest.raises(Refused) as refused:
        publication(folder, 1, body="<p>Orders</p>", required=("measure",))()
    assert "measure" in str(refused.value)
    assert worded_in_rules(str(refused.value))
    assert not list(folder.glob("report-*"))


def test_notes_changed_while_publishing_are_refused_in_rules_words(tmp_path: Path) -> None:
    # The Run file's notes were read before publication; a notes file that says otherwise was
    # edited meanwhile, which another run.go() takes in.
    folder = tmp_path / "orders"
    run = publication(folder, 1, body="<p>Orders</p>")
    (folder / "notes.md").write_text(f"## {next(iter(TOPICS))}.edited\nWritten meanwhile\n",
                                     encoding="utf-8")
    with pytest.raises(Refused) as refused:
        run()
    assert worded_in_rules(str(refused.value))


def test_a_published_index_and_its_record_hold_every_topic(tmp_path: Path) -> None:
    """D11: a Report filling two Topics, one of them left out by its Reporting scope, lists
    every Topic in its index, and its publication.json records each, so a shared copy rebuilt
    from it lists every Topic too."""
    first, second = list(TOPICS)[:2]
    folder = tmp_path / "orders"
    entry = publication(folder, 2, body="<p>Orders</p>", chosen=[first])()
    assert published_index_problems(entry) == []
    overview = entry.read_text(encoding="utf-8")
    assert "report.topics" in report_checks.text_of(row_of(overview, second))
    generation, = folder.glob("report-*")
    assert {page.stem for page in generation.glob("*.html")} == {first, "library"}

