"""Publication of one large section per Topic under different memory budgets."""

from collections.abc import Callable
from pathlib import Path
from statistics import median

import pytest
from scaling import FLAT_PEAK_GROWTH, allowed_growth, report_cost

from eda_helper import read, report
from eda_helper.records import StepInputs
from eda_helper.report_pages import Section
from eda_helper.report_publish import publish
from eda_helper.report_topics import TOPICS, Contribution
from eda_helper.run_file import starting_run_file


def publication(folder: Path, count: int) -> Callable[[], Path]:
    folder.mkdir()
    content = starting_run_file("explore")
    content["report"].update(preferred_page_mib=1, warning_page_mib=2, memory_share=0.25)
    inputs = StepInputs(run_file={**content, report.NOTES_SECTION: {}},
                        study_folder=folder.parent)
    plan = report.ReportPlan(context="<p>Orders</p>", links=report.links_of(inputs, []))
    topics = list(TOPICS.values())[:count]
    contributions = []
    for topic in topics:
        section = Section(key=topic.sections[0], heading=topic.question,
                          body="<p>" + "Orders " * 100_000 + "</p>")
        contributions.append(Contribution(key=topic.key, required=(),
                                          renderer=lambda inputs, item=section: [item]))

    def run() -> Path:
        return publish(folder, inputs, plan, tuple(contributions), content, rebuilt=False)

    return run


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
