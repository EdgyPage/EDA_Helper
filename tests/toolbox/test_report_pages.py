"""A Topic remains readable when a reader receives only one of its pages."""

import re
import tracemalloc
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest
import scaling

from eda_helper import report_pages, run_file
from eda_helper.page import data_table
from eda_helper.records import ArtifactData
from eda_helper.report_pages import PageAssets, Section, TopicPage, render_topic
from eda_helper.report_topics import TOPICS


COMPARISON = TOPICS["model_selection"]
CONTEXT = "<p>Training orders only. Seasonal coverage is incomplete.</p>"
EVIDENCE = ('<p>Method: cross-validation. Warning: few returns.</p>'
            '<svg><title>Validation errors</title></svg>'
            '<table><tr><td>Preview 42</td></tr></table>')


def comparison(count: int = 1, padding: int = 0, detail: str = "", extra: int = 0,
               table: str = "", **limits: int) -> list[TopicPage]:
    padding_text = "x" * padding
    first_extra = "y" * extra
    sections = [
        Section(key=f"candidate-{number}", heading=f"Modèle {number}",
                body=(f"<p>Result {number}</p>{EVIDENCE}{table}{padding_text}"
                      f"{first_extra if number == 0 else ''}"),
                detail=detail, detail_href=f"data/{number}.csv" if detail else "")
        for number in range(count)
    ]
    return render_topic(COMPARISON, context=CONTEXT, sections=sections, **limits)


def test_evidence_index_resolves_the_same_section_after_a_page_break() -> None:
    key = "candidate-1"
    for limit, expected in [(2, "model_selection.html"), (1, "model_selection-2.html")]:
        pages = comparison(count=2, padding=530000, preferred_page_mib=limit)
        index = {section: f"{page.filename}#{section}"
                 for page in pages for section in page.section_keys}
        assert index[key] == f"{expected}#{key}"
        filename, anchor = index[key].split("#")
        owner, = [page for page in pages if page.filename == filename]
        assert f'id="{anchor}"' in owner.html
        assert "<p>Result 1</p>" in owner.html


def test_navigation_identifies_the_current_page() -> None:
    pages = comparison(count=3, padding=530000, preferred_page_mib=1)
    assert len(pages) == 3
    for number, page in enumerate(pages, start=1):
        assert f"Page {number}" in page.html


def test_duplicate_section_identifies_the_report_problem() -> None:
    section = Section(key="candidate-2", heading="Comparison", body="")
    with pytest.raises(ValueError, match="candidate-2.*model_selection.*Run file"):
        render_topic(COMPARISON, context=CONTEXT, sections=[section, section])


@pytest.mark.parametrize("table", ["", data_table(pd.DataFrame({"Score": range(100)}))])
def test_one_extra_byte_moves_the_whole_second_finding(table: str) -> None:
    base, = comparison(count=2, table=table)
    if table:
        assert base.html.count(".right-numbers>tbody") == 1
    padding, extra = divmod(2**20 - len(base.html.encode()), 2)
    exact, = comparison(count=2, table=table, padding=padding, extra=extra,
                        preferred_page_mib=1)
    assert len(exact.html.encode()) == 2**20
    split = comparison(count=2, table=table, padding=padding, extra=extra + 1,
                       preferred_page_mib=1)
    assert len(split) == 2
    for number, page in enumerate(split):
        anchor = f'id="candidate-{number}"'
        assert anchor in exact.html and anchor in page.html
        assert f"<p>Result {number}</p>{EVIDENCE}" in page.html


def test_every_continuation_stands_alone_and_links_to_the_next() -> None:
    pages = comparison(count=100, padding=24000, preferred_page_mib=1)
    assert 1 < len(pages) < 100
    assert len({page.filename for page in pages}) == len(pages)
    for page in pages:
        assert len(page.html.encode()) <= 2**20
        assert COMPARISON.question in page.html
        assert CONTEXT in page.html
        assert "<style" in page.html and "<article>" in page.html
        assert not page.oversized_sections
    for first, second in zip(pages, pages[1:]):
        assert f'href="{second.filename}' in first.html
        assert f'href="{first.filename}' in second.html
    for number in range(100):
        result = f"<p>Result {number}</p>"
        assert sum(page.html.count(result) for page in pages) == 1
        owner, = [page for page in pages if result in page.html]
        assert f"{result}{EVIDENCE}" in owner.html
        assert f'id="candidate-{number}"' in owner.html
        assert f'href="#candidate-{number}"' in owner.html


def test_linked_detail_gives_way_before_a_section_moves() -> None:
    detail = f"<p>Full ledger {'x' * 550000}</p>"
    full, = comparison(count=2, detail=detail)
    assert detail in full.html
    compact, = comparison(count=2, detail=detail, preferred_page_mib=1)
    assert len(compact.html.encode()) <= 2**20
    for number in range(2):
        assert f'id="candidate-{number}"' in compact.html
        assert f'href="data/{number}.csv"' in compact.html
        assert f"<p>Result {number}</p>{EVIDENCE}" in compact.html


@pytest.mark.parametrize(("limit", "settings"), [
    (10, {}), (1, {"preferred_page_mib": 1, "warning_page_mib": 1})])
def test_warning_counts_final_utf8_bytes(limit: int, settings: dict[str, int]) -> None:
    base, = comparison(**settings)
    boundary = limit * 2**20
    padding = boundary - len(base.html.encode())
    exact, = comparison(padding=padding, **settings)
    assert "Modèle" in exact.html
    assert len(exact.html.encode()) == boundary
    assert not exact.warning
    above, = comparison(padding=padding + 1, **settings)
    assert above.warning
    assert tuple(above.oversized_sections) == ("candidate-0",)
    assert "x" * (padding + 1) in above.html


def test_preferred_size_includes_the_contents_and_multibyte_labels() -> None:
    base, = comparison()
    padding = 5 * 2**20 - len(base.html.encode())
    exact, = comparison(padding=padding)
    assert len(exact.html.encode()) == 5 * 2**20
    assert not exact.oversized_sections
    above, = comparison(padding=padding + 1)
    assert tuple(above.oversized_sections) == ("candidate-0",)
    assert not above.warning


@pytest.mark.scaling
def test_preview_bytes_scale_with_graph_size() -> None:
    body = '<span data-artifact="graph:error">Error</span>'
    sections = [Section(key=f"candidate-{i}", heading="Model", body=body) for i in range(20)]

    def job_at(kib: int) -> Callable[[], list[TopicPage]]:
        svg = f"<svg><title>{'é' * (kib * 512)}</title></svg>"
        graph = ArtifactData(id="graph:error", kind="graph", title="Error", caption="",
                             n=1, data={"error": 1}, svg=svg)
        assets = PageAssets(artifacts={graph.id: graph})
        return lambda: render_topic(COMPARISON, context=CONTEXT, sections=sections,
                                    assets=assets, preferred_page_mib=1)

    sizes = (400, 800)
    scaling.check_time_scales(job_at, sizes)
    for size in sizes:
        page, = job_at(size)()
        assert page.html.count("<template ") == 1
        assert page.html.count("é") >= size * 512
        assert len(page.section_keys) == 20


@pytest.mark.scaling
def test_rendering_twice_as_many_sections() -> None:
    def job_at(count: int) -> Callable[[], list[TopicPage]]:
        body = f"{EVIDENCE}{'x' * 24000}"
        sections = [Section(key=f"candidate-{i}", heading=f"Modèle {i}", body=body)
                    for i in range(count)]
        return lambda: render_topic(COMPARISON, context=CONTEXT, sections=sections,
                                    preferred_page_mib=1)

    sizes = (200, 400)
    scaling.check_time_scales(job_at, sizes)
    peaks = []
    for count in sizes:
        job = job_at(count)
        tracemalloc.start()
        try:
            pages = job()
            retained, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        assert [key for page in pages for key in page.section_keys] == [
            f"candidate-{i}" for i in range(count)]
        print(f"{count} sections, {len(pages)} pages, {retained} retained bytes, "
              f"{peak} peak bytes, {peak - retained} bytes above retained")
        peaks.append(peak)
    assert peaks[1] <= scaling.allowed_growth() * peaks[0]


def _toolbox_sources() -> dict[str, str]:
    folder = Path(report_pages.__file__).parent
    return {path.name: path.read_text(encoding="utf-8") for path in folder.glob("*.py")}


def test_page_filename_numbers_every_page_after_the_first() -> None:
    assert [report_pages.page_filename("library", number) for number in (1, 2, 10)] == [
        "library.html", "library-2.html", "library-10.html"]


def test_page_pattern_matches_only_its_keys_pages() -> None:
    pattern = re.compile(report_pages.page_pattern("library"))
    assert all(pattern.fullmatch(name)
               for name in ("library.html", "library-2.html", "library-10.html"))
    assert not any(pattern.fullmatch(name)
                   for name in ("library-.html", "library-x.html", "gallery.html",
                                "my-library.html", "library.htm"))


def test_one_function_names_a_page() -> None:
    """`page_filename` and `page_pattern` are the only builders of a page's file name."""
    sources = _toolbox_sources()
    numbered = [name for name, source in sources.items()
                if 'else f"-{number}"' in source]
    assert numbered == ["report_pages.py"]
    assert not [name for name, source in sources.items()
                if re.search(r"library\((?:\?:)?-\\d", source)]


def test_report_defaults_are_the_run_files_report_section() -> None:
    assert report_pages.REPORT_DEFAULTS == run_file.LATER_KEYS["section_keys"]["report"]


def test_one_read_of_the_report_settings() -> None:
    sources = _toolbox_sources()
    readers = [name for name, source in sources.items()
               if re.search(r'section_keys"\]\["report"\]', source)]
    assert readers == ["report_pages.py"]
