"""A Topic remains readable when a reader receives only one of its pages, and each of its
sections has one shape (D03, D05, D06, D41): its Headline, or a plain label where it has no
single finding, then its finding, its essential graph and How we know, folded; a page's empty
Analyst notes show as one control. `report_checks` holds D14's criteria 2 to 5 on any page."""

import dataclasses
import re
import tracemalloc
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest
import report_checks
import scaling

from eda_helper import notes, report_claims, report_pages, run_file
from eda_helper.report_figures import artifact_table_html
from eda_helper import page as page_module
from eda_helper.notes import NOTES_FILE
from eda_helper.page import ArticleSection, caption_id_of, data_table, figure
from eda_helper.records import ArtifactData
from eda_helper.report_claims import (NumberClaim, Pointer, headline_text, held,
                                         how_sure_text, not_checked, pointer_text)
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
        Section(key=f"candidate-{number}", label=f"Modèle {number}",
                finding=(f"<p>Result {number}</p>{EVIDENCE}{table}{padding_text}"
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
    section = Section(key="candidate-2", label="Comparison", finding="")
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
    sections = [Section(key=f"candidate-{i}", label="Model", finding=body) for i in range(20)]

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
        sections = [Section(key=f"candidate-{i}", label=f"Modèle {i}", finding=body)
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
    return {path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8")
            for path in folder.rglob("*.py")}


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


# --- A section's shape (D03, D05, D06, D41) ---------------------------------------------------


NOT_OPENED = "a Describe run doesn't open the rows set aside"
NOTE = "The van at the south site was off the road for 14 days in March <b>."
SOURCE_LINE = "Source: run-explore-orders-2; data: clean-orders-3"


def late_claim(number: int = 0, pointer: Pointer | None = None) -> NumberClaim:
    """A Headline's claim on planted numbers: the share of orders late at site `number`."""
    return NumberClaim(what=f"orders late at site {number}", number=19.4, level=0.95,
                       interval=(18.9, 20.0), unit="%",
                       pointer=pointer or Pointer(table=f"Late orders at site {number}"),
                       how_sure=not_checked(NOT_OPENED))


def essential_graph(number: int = 0) -> str:
    """The figure a section draws on its page: the late share at site `number`, its interval
    drawn as a bar's whisker."""
    artifact_id = f"graph:late-{number}"
    svg = (f'<svg viewBox="0 0 100 50" class="chart" role="img" '
           f'aria-labelledby="{caption_id_of(artifact_id)}">'
           '<line class="baseline" x1="0" y1="50" x2="100" y2="50"></line>'
           '<rect class="bar" x="10" y="20" width="20" height="30"><title>late: 19.4</title>'
           "</rect></svg>")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=f"Late share at site {number}",
                            caption="Bars start at zero.", n=20365,
                            data=pd.DataFrame({"late": [19.4]}), svg=svg)
    return figure(artifact, "Wilson score interval", [f"packet/late-{number}.csv"],
                  "<table></table>", SOURCE_LINE)


def shaped(count: int = 1, padding: int = 0, extra: int = 0, **limits: int
           ) -> list[TopicPage]:
    """`count` sections in the full shape, each with a Headline, a finding, its graph, How we
    know and an empty Analyst note; `padding` bytes in each finding and `extra` more in the
    first."""
    sections = [
        Section(key=f"candidate-{number}", label=f"Modèle {number}",
                headline=late_claim(number),
                finding=(f"<p>Result {number}</p>{'x' * padding}"
                      f"{'y' * extra if number == 0 else ''}"),
                graph=essential_graph(number),
                how_we_know="<p>Wilson score intervals at 95%.</p>", source_line=SOURCE_LINE,
                note_id=f"model_selection.candidate-{number}")
        for number in range(count)
    ]
    return render_topic(COMPARISON, context=CONTEXT, sections=sections, **limits)


def section_in(html: str, key: str) -> report_checks.Element:
    """The page's <section> for `key`, as a tree."""
    (found,) = [element for element in report_checks.elements_of(report_checks.tree_of(html))
                if element.tag == "section" and element.attributes.get("id") == key]
    return found


def of_class(root: report_checks.Element, css_class: str) -> list[report_checks.Element]:
    return [element for element in report_checks.elements_of(root)
            if css_class in element.classes()]


def note_controls_in(html: str) -> list[report_checks.Element]:
    """Each empty Analyst note control of the page `html`."""
    return of_class(report_checks.tree_of(html), "note-slot")


def test_a_section_on_a_single_finding_opens_with_its_headline() -> None:
    (written,) = shaped()
    section = section_in(written.html, "candidate-0")
    opening = next(child for child in section.children
                   if isinstance(child, report_checks.Element))
    assert opening.tag == "h2"
    # 06: the heading states the claim; its pointer is a line of its own under it.
    assert report_checks.text_of(opening).rstrip(".") == stated(late_claim(0))
    assert report_checks.sections_without_headline_in(written.html) == []


def test_a_section_with_no_single_finding_keeps_its_plain_label() -> None:
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[
        Section(key="plan", label="The run plan", finding="<p>Three models.</p>")])
    opening = next(child for child in section_in(written.html, "plan").children
                   if isinstance(child, report_checks.Element))
    assert (opening.tag, report_checks.text_of(opening)) == ("h2", "The run plan")
    assert report_checks.sections_without_headline_in(written.html) == []


def test_a_headline_s_pointer_never_names_the_section_it_opens() -> None:
    """Maintainer, 2026-12-17, from 01's beginner reader: a Headline points at a table or a
    Data packet file; pointing at its own section would point to itself."""
    with pytest.raises(ValueError, match="table|Data packet"):
        Section(key="late", label="Late orders", finding="<p>F</p>",
                headline=late_claim(0, Pointer(section="Late orders")))
    # 02's beginner reader, stop 6: the refusal states its rule, which holds for any section.
    with pytest.raises(ValueError, match=r"a table or a Data packet file, (not|never) at a "
                                         r"section\.") as refused:
        Section(key="late", label="Late orders", finding="<p>F</p>",
                headline=late_claim(0, Pointer(section="Late orders by site")))
    assert "it opens" not in str(refused.value)
    Section(key="late", label="Late orders", finding="<p>F</p>",
            headline=late_claim(0, Pointer(file="late.csv", row="north")))


def test_a_section_shows_its_finding_its_graph_then_how_we_know_folded() -> None:
    (written,) = shaped()
    html = written.html
    section = section_in(html, "candidate-0")
    children = [child for child in section.children if isinstance(child, report_checks.Element)]
    graph = next(index for index, child in enumerate(children) if child.tag == "figure")
    finding = next(index for index, child in enumerate(children)
                   if "Result 0" in report_checks.text_of(child))
    how = [index for index, child in enumerate(children) if child.tag == "details"
           and report_checks.text_of(child).strip().startswith("How we know")]
    assert how, "the section's How we know"
    assert finding < graph < how[-1]
    assert "open" not in children[how[-1]].attributes
    (source_line,) = of_class(children[how[-1]], "source-line")
    assert report_checks.text_of(source_line) == SOURCE_LINE
    assert report_checks.unfolded_how_we_know_in(html) == []
    assert report_checks.topic_page_without_figure_in(html) == []


def test_a_page_s_empty_analyst_notes_show_as_one_control() -> None:
    (written,) = shaped(count=3)
    (control,) = note_controls_in(written.html)
    said = report_checks.text_of(control)
    assert NOTES_FILE in said
    for number in range(3):
        assert f"model_selection.candidate-{number}" in said
    assert report_checks.extra_note_controls_in(written.html) == []


def test_a_written_note_shows_in_its_section_and_leaves_the_control() -> None:
    sections = [Section(key=f"candidate-{number}", label=f"Modèle {number}",
                        finding=f"<p>Result {number}</p>",
                        note_id=f"model_selection.candidate-{number}",
                        note=NOTE if number == 0 else None)
                for number in range(2)]
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=sections)
    (shown,) = of_class(section_in(written.html, "candidate-0"), "analyst-note")
    assert NOTE in report_checks.text_of(shown)
    assert NOTE not in written.html
    (control,) = note_controls_in(written.html)
    said = report_checks.text_of(control)
    assert "model_selection.candidate-1" in said
    assert "model_selection.candidate-0" not in said


def test_a_page_with_no_empty_note_shows_no_control() -> None:
    sections = [Section(key="written", label="Written", finding="<p>a</p>",
                        note_id="model_selection.written", note=NOTE),
                Section(key="no-note", label="Takes no note", finding="<p>b</p>")]
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=sections)
    assert note_controls_in(written.html) == []


def test_each_page_of_a_topic_has_one_control_for_its_own_empty_notes() -> None:
    pages = shaped(count=3, padding=530000, preferred_page_mib=1)
    assert len(pages) == 3
    for number, written in enumerate(pages):
        (control,) = note_controls_in(written.html)
        said = report_checks.text_of(control)
        assert f"model_selection.candidate-{number}" in said
        others = {f"model_selection.candidate-{other}" for other in range(3)} - {
            f"model_selection.candidate-{number}"}
        assert not [other for other in others if other in said]
        assert len(written.html.encode()) <= 2**20


def test_one_extra_byte_moves_the_whole_second_section_in_its_full_shape() -> None:
    base, = shaped(count=2)
    padding, extra = divmod(2**20 - len(base.html.encode()), 2)
    exact, = shaped(count=2, padding=padding, extra=extra, preferred_page_mib=1)
    assert len(exact.html.encode()) == 2**20
    split = shaped(count=2, padding=padding, extra=extra + 1, preferred_page_mib=1)
    assert len(split) == 2
    for number, written in enumerate(split):
        assert len(written.html.encode()) <= 2**20
        assert f'id="candidate-{number}"' in written.html
        assert len(note_controls_in(written.html)) == 1


def headed_second(padding: int = 0, extra: int = 0, **limits: int) -> list[TopicPage]:
    """Two sections, the first without a Headline and the second with one, so the page's
    trail lists both; `padding` bytes in each finding and `extra` more in the first."""
    sections = [Section(key="candidate-0", label="Modèle 0",
                        finding=f"<p>Result 0</p>{'x' * padding}{'y' * extra}"),
                Section(key="candidate-1", label="Modèle 1", headline=late_claim(1),
                        finding=f"<p>Result 1</p>{'x' * padding}")]
    return render_topic(COMPARISON, context=CONTEXT, sections=sections, **limits)


def test_a_trailed_page_counts_the_trail_line_of_a_section_without_a_headline() -> None:
    """The trail lists every section once one has a Headline, so a page counts the line of an
    earlier section that has none: the page fits its preferred size to the byte."""
    base, = headed_second()
    evidence = report_checks.in_view(base.html, "evidence")
    assert trail_of(evidence) == ["candidate-0", "candidate-1"]
    padding, extra = divmod(2**20 - len(base.html.encode()), 2)
    exact, = headed_second(padding, extra, preferred_page_mib=1)
    assert len(exact.html.encode()) == 2**20
    assert len(headed_second(padding, extra + 1, preferred_page_mib=1)) == 2


def test_the_note_control_lists_each_empty_note_by_its_label_beside_its_exact_heading(
        ) -> None:
    """02's beginner reader, stops 1 and 2: a bare list of encoded ids, far from the sections
    they name, left the reader guessing `order_5f_value`. Each empty note is listed by the
    label the page shows for its section, beside the exact `## id` to write in notes.md; a
    requested graph's line gives the graph's id. The control comes after the page's
    content."""
    named = [("read", "What explore read", "eda.target-order_5f_value-read"),
             ("box", "Box plot of minutes by site", "graph:box-minutes-by-site")]
    sections = [Section(key=key, label=label, finding=f"<p>{key}</p>", note_id=note_id)
                for key, label, note_id in named]
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=sections)
    (control,) = note_controls_in(written.html)
    items = [element for element in report_checks.elements_of(control) if element.tag == "li"]
    assert len(items) == len(named)
    for item, (_, label, note_id) in zip(items, named):
        said = report_checks.text_of(item)
        assert label in said, said
        assert [report_checks.text_of(element) for element in report_checks.elements_of(item)
                if element.tag == "code"] == [f"## {note_id}"]
    assert written.html.index("</article>") < written.html.index('class="note-slot"')


def test_the_note_control_s_words_are_written_by_notes() -> None:
    """notes.py owns notes, so it writes the note control's words; the page only places the
    control."""
    source = Path(report_pages.__file__).read_text(encoding="utf-8")
    assert "NOTES_FILE" not in source
    assert callable(getattr(notes, "note_control", None))


def test_a_written_note_shows_as_the_person_typed_it_never_as_html() -> None:
    typed = '<a href="#evidence">East & north</a>'
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[
        Section(key="east", label="East", finding="<p>a</p>", note_id="model_selection.east",
                note=typed)])
    (shown,) = of_class(section_in(written.html, "east"), "analyst-note")
    assert typed in report_checks.text_of(shown)
    assert '<a href="#evidence">' not in written.html


def test_section_and_article_section_name_a_section_s_parts_alike() -> None:
    """02's beginner reader, stops 4 and 5: one name for a section's label, one for its
    finding, and the glossary's Source line, never "provenance" or a second "heading"."""
    for kind in (Section, ArticleSection):
        names = {field.name for field in dataclasses.fields(kind)}
        assert {"label", "finding", "source_line"} <= names, kind
        assert not names & {"heading", "body", "provenance"}, kind


# --- D14's criteria 2 to 5, each on a planted page --------------------------------------------


def planted_page(*sections: str, before: str = "") -> str:
    """A Topic page holding `sections` in its article, `before` between its title and it."""
    return (f"<!doctype html><html><body><main><h1>Which models were compared?</h1>{before}"
            '<div class="article-grid"><nav class="contents"><ol><li><a href="#a">A</a></li>'
            f"</ol></nav><article>{''.join(sections)}</article></div></main></body></html>")


HEADLINED = ('<section id="a"><h2>Orders late: 19.4%; 95% interval 18.9% to 20.0%.</h2>'
             "<p>Result</p></section>")
LABELLED = '<section id="plan"><h2>The run plan</h2><p>Three models.</p></section>'
FIGURE = ('<figure class="figure"><svg class="chart"></svg><figcaption>Late share. '
          '<span class="figure-n">n = 20,365</span></figcaption></figure>')
HOW_WE_KNOW = ('<details class="how-we-know"><summary>How we know</summary><p>Wilson.</p>'
               '<p class="source-line">Source: run-1</p></details>')
NOTE_SLOT = '<p class="note-slot">No Analyst note yet: write one in notes.md.</p>'


def test_a_page_whose_sections_open_with_a_headline_or_a_label_passes_criterion_2() -> None:
    assert report_checks.sections_without_headline_in(planted_page(HEADLINED, LABELLED)) == []


@pytest.mark.parametrize("section", [
    '<section id="broken"><p>The finding first.</p><h2>Late orders</h2></section>',
    '<section id="broken">Loose words<h2>Late orders</h2></section>',
    '<section id="broken"><h2> </h2><p>Result</p></section>',
    '<section id="broken"><div><h2>Late orders</h2></div></section>',
    '<section id="broken"></section>',
])
def test_a_section_that_opens_with_anything_else_fails_criterion_2(section: str) -> None:
    problems = report_checks.sections_without_headline_in(planted_page(HEADLINED, section))
    assert len(problems) == 1
    assert "broken" in problems[0]


@pytest.mark.parametrize("planted", [
    planted_page(HEADLINED.replace("<p>Result</p>", f"<p>Result</p>{FIGURE}")),
    planted_page(LABELLED, before='<p class="nothing-to-draw">This Topic has nothing to '
                                  "draw.</p>"),
])
def test_a_topic_page_that_draws_a_figure_or_has_nothing_to_draw_passes_criterion_3(
        planted: str) -> None:
    assert report_checks.topic_page_without_figure_in(planted) == []


@pytest.mark.parametrize("planted", [
    planted_page(HEADLINED, LABELLED),
    # A figure in a Citation chip's preview is never drawn on the page.
    planted_page(HEADLINED) + f'<template id="preview-graph:late">{FIGURE}</template>',
])
def test_a_topic_page_that_draws_no_figure_fails_criterion_3(planted: str) -> None:
    assert len(report_checks.topic_page_without_figure_in(planted)) == 1


@pytest.mark.parametrize("planted", [
    planted_page(HEADLINED.replace("<p>Result</p>", f"<p>Result</p>{HOW_WE_KNOW}")),
    planted_page(HEADLINED.replace("<p>Result</p>", f"<p>Result</p>{FIGURE}{HOW_WE_KNOW}")),
    planted_page(LABELLED),
])
def test_a_page_whose_how_we_know_is_folded_passes_criterion_4(planted: str) -> None:
    assert report_checks.unfolded_how_we_know_in(planted) == []


@pytest.mark.parametrize("how", [
    HOW_WE_KNOW.replace('class="how-we-know"', 'class="how-we-know" open'),
    "<h3>How we know</h3><p>Wilson.</p>",
    "<p><b>How we know</b></p><p>Wilson.</p>",
])
def test_a_how_we_know_shown_unfolded_fails_criterion_4(how: str) -> None:
    planted = planted_page(HEADLINED.replace("<p>Result</p>", f"<p>Result</p>{how}"))
    assert len(report_checks.unfolded_how_we_know_in(planted)) == 1


@pytest.mark.parametrize("controls", [0, 1])
def test_a_page_with_at_most_one_empty_note_control_passes_criterion_5(controls: int) -> None:
    planted = planted_page(HEADLINED, LABELLED, before=NOTE_SLOT * controls)
    assert report_checks.extra_note_controls_in(planted) == []


def test_a_page_with_an_empty_note_box_a_section_fails_criterion_5() -> None:
    planted = planted_page(HEADLINED.replace("</section>", f"{NOTE_SLOT}</section>"),
                           LABELLED.replace("</section>", f"{NOTE_SLOT}</section>"))
    assert len(report_checks.extra_note_controls_in(planted)) == 1


def heading_and_subtitle(html: str) -> tuple[str, str, str]:
    """The page `html`'s title, its one `<h1>`'s text and the text of the element after it."""
    root = report_checks.tree_of(html)
    title = next(element for element in report_checks.elements_of(root)
                 if element.tag == "title")
    heading, = [element for element in report_checks.elements_of(root) if element.tag == "h1"]
    parent = next(element for element in report_checks.elements_of(root)
                  if heading in element.children)
    after = parent.children[parent.children.index(heading) + 1:]
    subtitle = next(child for child in after if isinstance(child, report_checks.Element))
    assert "subtitle" in subtitle.classes()
    return (report_checks.text_of(title), report_checks.text_of(heading),
            report_checks.text_of(subtitle))


def test_every_page_of_a_topic_is_titled_by_its_short_name_with_its_question_beneath() -> None:
    """D03: a Topic is found by its answer; its short name is the page's title and heading,
    its question a one-line subtitle under it, on each page of the Topic."""
    pages = comparison(count=20, padding=60000, preferred_page_mib=1)
    assert len(pages) > 1
    for page in pages:
        title, heading, subtitle = heading_and_subtitle(page.html)
        assert heading == COMPARISON.name == "Model selection"
        assert title.startswith(COMPARISON.name)
        assert subtitle == COMPARISON.question


def test_a_workflow_s_own_question_is_the_subtitle_under_the_topic_s_name() -> None:
    """D03: the questions a Workflow asks in its own words stay, as the subtitle."""
    own = dataclasses.replace(TOPICS["confirmation"],
                              question="How did the estimates compare on rows set aside "
                                       "for checking?")
    (page,) = render_topic(own, context=CONTEXT, sections=[
        Section(key="independent_checks", label="Checks", finding="<p>Held.</p>")])
    _, heading, subtitle = heading_and_subtitle(page.html)
    assert (heading, subtitle) == ("Confirmation", own.question)


# --- The three Report views on every page (D17 to D20, D29) -----------------------------------


def test_every_page_of_a_topic_declares_the_three_views_and_opens_with_the_view_bar() -> None:
    pages = comparison(count=20, padding=60000, preferred_page_mib=1)
    assert len(pages) > 1
    for written in pages:
        assert report_checks.page_without_views_in(written.html) == []
        assert written.html.count(page_module.VIEWS_SCRIPT) == 1


def test_a_page_with_no_citation_still_switches_views() -> None:
    """The overview and the library are rendered as Topic pages are, chip or none."""
    html = PageAssets().render("Report overview", "<main><h1>Report overview</h1></main>")
    assert report_checks.page_without_views_in(html) == []
    assert page_module.VIEWS_SCRIPT in html


def test_a_section_a_view_leaves_out_carries_its_views_on_the_topic_page() -> None:
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[
        Section(key="exposure", label="Prior exposure", finding="<p>Before the change.</p>",
                show=("decide", "evidence")),
        Section(key="plan", label="Run plan", finding="<p>Three models.</p>")])
    assert section_in(written.html, "exposure").attributes["data-show"] == "decide evidence"
    assert "data-show" not in section_in(written.html, "plan").attributes


def test_a_topic_page_in_its_full_shape_passes_the_cross_check_and_criterion_6() -> None:
    for written in shaped(count=3):
        assert report_checks.hidden_by_a_view_in(written.html) == []
        assert report_checks.words_before_headline_in(written.html) == []


# --- D29 read without a browser, D18's cross-check and D14's criterion 6 ----------------------


def viewed_page(*sections: str, before: str = "") -> str:
    """`planted_page`, declaring the three Report views on its `<html>`."""
    return planted_page(*sections, before=before).replace(
        "<html>", '<html data-views="brief decide evidence">', 1)


VIEW_BAR = ('<nav class="view-bar" aria-label="Report view">'
            + "".join(f'<a href="?view={view}" data-view="{view}">{view.title()}</a>'
                      for view in ("brief", "decide", "evidence")) + "</nav>")
LAYERED = ('<section id="a"><h2>Orders late: 19.4%; 95% interval 18.9% to 20.0%.</h2>'
           '<p data-show="evidence">Only in Evidence.</p>'
           '<details data-open="decide evidence"><summary>The table</summary><p>Rows.</p>'
           "</details>"
           '<ul><li>first</li><li data-first="brief">second</li></ul></section>')


def texts_tagged(root: report_checks.Element, tag: str) -> list[str]:
    return [report_checks.text_of(element) for element in report_checks.elements_of(root)
            if element.tag == tag]


def details_open_in(root: report_checks.Element) -> list[bool]:
    return ["open" in element.attributes for element in report_checks.elements_of(root)
            if element.tag == "details"]


def test_a_view_is_read_as_its_attributes_say() -> None:
    """D29, as the page's script and the sweep's `render` apply it: `data-show` leaves a part
    out of the views it doesn't list, `data-open` opens a fold in the views it lists and folds
    it in the rest, and `data-first` puts a part before its siblings in the views it lists."""
    brief = report_checks.in_view(viewed_page(LAYERED), "brief")
    assert "Only in Evidence." not in report_checks.text_of(brief)
    assert details_open_in(brief) == [False]
    assert texts_tagged(brief, "li") == ["A", "second", "first"]
    evidence = report_checks.in_view(viewed_page(LAYERED), "evidence")
    assert "Only in Evidence." in report_checks.text_of(evidence)
    assert details_open_in(evidence) == [True]
    assert texts_tagged(evidence, "li") == ["A", "first", "second"]


def test_a_page_without_views_is_read_as_evidence_in_every_view() -> None:
    brief = report_checks.in_view(planted_page(LAYERED), "brief")
    assert "Only in Evidence." in report_checks.text_of(brief)
    assert texts_tagged(brief, "li") == ["A", "first", "second"]


def test_a_page_that_declares_its_views_and_links_each_from_its_view_bar_passes() -> None:
    assert report_checks.page_without_views_in(viewed_page(HEADLINED, before=VIEW_BAR)) == []


@pytest.mark.parametrize("planted", [
    planted_page(HEADLINED, before=VIEW_BAR),
    viewed_page(HEADLINED),
    viewed_page(HEADLINED, before=VIEW_BAR.replace(
        '<a href="?view=decide" data-view="decide">Decide</a>', "")),
    viewed_page(HEADLINED, before=VIEW_BAR).replace("brief decide evidence", "brief evidence"),
])
def test_a_page_missing_its_views_or_a_view_s_link_fails(planted: str) -> None:
    assert len(report_checks.page_without_views_in(planted)) == 1


CHIP = ('<a class="cite" href="packet/table/late.csv" data-artifact="table:late" '
        'data-preview="preview-table:late">table:late</a>')
FINDINGS = ('<section id="findings"><h2>Principal findings</h2><ol>'
            f"<li><p>Orders late: 19.4%; 95% interval 18.9% to 20.0%. {CHIP}</p>"
            '<p class="notice">Exploratory: it shows no cause.</p></li></ol></section>')
TOPIC = (f'<section id="late"><h2>Late orders</h2><p>South is slower. {CHIP}</p>'
         '<p class="warning">Few returns.</p></section>')


def test_views_that_fold_or_leave_out_only_plain_parts_pass_the_cross_check() -> None:
    notice = '<p class="notice">Exploratory: it shows no cause.</p>'
    folded = FINDINGS.replace(notice, '<details data-open="evidence"><summary>Caveat</summary>'
                                      f"{notice}</details>")
    planted = viewed_page(folded, TOPIC,
                          '<section id="plan" data-show="evidence"><h2>Run plan</h2>'
                          "<p>Three models.</p></section>")
    assert report_checks.hidden_by_a_view_in(planted) == []


@pytest.mark.parametrize(("planted", "views", "what"), [
    (viewed_page(FINDINGS.replace("<li>", '<li data-show="evidence">'), TOPIC),
     ("brief", "decide"), "19.4%"),
    (viewed_page(FINDINGS.replace('<p class="notice">',
                                  '<p class="notice" data-show="decide evidence">'), TOPIC),
     ("brief",), "no cause"),
    (viewed_page(FINDINGS, TOPIC.replace('<p class="warning">',
                                         '<p class="warning" data-show="evidence">')),
     ("brief", "decide"), "Few returns"),
    (viewed_page(FINDINGS.replace(CHIP, ""), TOPIC.replace(
        "<p>South is slower.", '<p>South is slower.<span data-show="decide evidence">')
        .replace("</a></p>", "</a></span></p>")),
     ("brief",), "table:late"),
])
def test_a_view_that_leaves_out_a_principal_finding_a_warning_or_a_chip_fails(
        planted: str, views: tuple[str, ...], what: str) -> None:
    """D18: every view shows every Principal finding, every warning beside one and the
    Citation chip on every claim; a view may fold but never remove."""
    problems = report_checks.hidden_by_a_view_in(planted)
    for view in views:
        assert any(view in problem.lower() and what in problem for problem in problems), view
    for problem in problems:
        assert any(view in problem.lower() for view in views), problem


WORDS = " ".join(["word"] * 30)


def test_a_page_with_at_most_about_60_words_before_its_first_headline_passes_criterion_6(
        ) -> None:
    """Counted as Brief and Decide show the page: parts they leave out, the inside of a folded
    part, the page's title and its navigation don't count."""
    before = (f"<p>{WORDS}</p>"
              f'<p data-show="evidence">{WORDS} {WORDS} {WORDS}</p>'
              f"<details><summary>Context</summary><p>{WORDS} {WORDS}</p></details>"
              f'<nav aria-label="Topic pages">{WORDS} {WORDS} {WORDS}</nav>')
    planted = viewed_page(HEADLINED, before=before).replace(
        "<h1>Which models were compared?</h1>", f"<h1>{WORDS} {WORDS} {WORDS}</h1>")
    assert report_checks.words_before_headline_in(planted) == []


@pytest.mark.parametrize(("shown_in", "views"), [
    ("brief decide evidence", ("brief", "decide")),
    ("decide evidence", ("decide",)),
])
def test_a_page_with_many_more_words_before_its_first_headline_fails_criterion_6(
        shown_in: str, views: tuple[str, ...]) -> None:
    planted = viewed_page(HEADLINED, before=f'<p data-show="{shown_in}">{WORDS} {WORDS} '
                                            f"{WORDS}</p>")
    problems = report_checks.words_before_headline_in(planted)
    assert len(problems) == len(views), problems
    for view in views:
        assert any(view in problem.lower() for problem in problems), view


def test_a_section_with_nothing_to_draw_says_why_through_the_pages_one_note() -> None:
    # Report readability build 14: every Workflow's Report writes this line, so it is made
    # where a Topic page is, not in the shared Topics' renderers.
    note = report_pages.nothing_to_draw_note('No graph: <b> & "rows"')
    assert note.startswith('<p class="nothing-to-draw">')
    assert "No graph: &lt;b&gt; &amp;" in note
    assert report_pages.nothing_to_draw_note.__module__ == report_pages.__name__


# --- Topic pages in three views (D40) ---------------------------------------------------------
# Brief is round 2's `a`: each section's Headline and finding with its pointer, How we know and
# the tables folded. Decide is `c`'s: the line under each finding with its numbers. Evidence is
# `c`'s: the Topic as its question, its answer, then the trail of its evidence.


LATE_TABLE = ('<div class="table-scroll">'
              + data_table(pd.DataFrame({"Site": ["north", "south"],
                                         "Late orders": [412, 388]}))
              + "</div>")
NUMBERS_LINE = ("Difference: 1.2 percentage points (95% interval 0.4 to 2.0 percentage points, "
                "n = 20,365).")
METHOD = "Method: Wilson score interval"
CARD = ('<div class="claim"><p class="claim-text">North is later than south.</p>'
        f'<p class="claim-numbers">{NUMBERS_LINE}</p>'
        f'<p class="claim-links"><span class="method">{METHOD}</span>. Evidence: {CHIP}</p>'
        "</div>")


def stated(claim: NumberClaim) -> str:
    """The claim a Headline states, its number and interval, without the pointer."""
    return headline_text(claim).removesuffix(f" {pointer_text(claim.pointer)}").rstrip(".")


def said(element: report_checks.Element) -> str:
    return " ".join(report_checks.text_of(element).split())


def in_views(*claims: NumberClaim) -> TopicPage:
    """One page: a section in the full shape per claim, its finding holding a claim's card
    and a table, then a section with no single finding."""
    sections = [
        Section(key=f"late-{number}", label=f"Late orders {number}", headline=claim,
                finding=f"<p>Result {number}</p>{CARD}{LATE_TABLE}",
                graph=essential_graph(number),
                how_we_know="<p>Wilson score intervals at 95%.</p>", source_line=SOURCE_LINE)
        for number, claim in enumerate(claims or (late_claim(0),))]
    sections.append(Section(key="plan", label="The run plan", finding="<p>Three models.</p>"))
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=sections)
    return written


def section_of(root: report_checks.Element, key: str) -> report_checks.Element:
    (found,) = [element for element in report_checks.elements_of(root)
                if element.tag == "section" and element.attributes.get("id") == key]
    return found


def under_headline(root: report_checks.Element, key: str) -> list[report_checks.Element]:
    """The parts of the section `key` between its Headline, which must open it, and its
    finding."""
    children = [child for child in section_of(root, key).children
                if isinstance(child, report_checks.Element)]
    assert children[0].tag == "h2"
    parts = []
    for child in children[1:]:
        if said(child).startswith("Result"):
            return parts
        parts.append(child)
    raise AssertionError(f"The section {key!r} shows no finding.")


@pytest.mark.parametrize("pointer", [Pointer(table="Late orders at site 0"),
                                     Pointer(file="late-0.csv", row="north")])
def test_a_headline_states_its_claim_and_its_pointer_is_a_link_on_its_own_line(
        pointer: Pointer) -> None:
    """02's beginner reader, stop 13: a heading reading "See the table ..." with no link. The
    Headline's claim is the heading, its interval in sight, and its pointer a link under it,
    in every view."""
    claim = late_claim(0, pointer)
    html = in_views(claim).html
    for view in page_module.VIEWS:
        shown = report_checks.in_view(html, view)
        heading = [child for child in section_of(shown, "late-0").children
                   if isinstance(child, report_checks.Element)][0]
        assert said(heading).rstrip(".") == stated(claim), view
        assert "95% interval 18.9% to 20.0%" in said(heading), view
        assert "See the" not in said(heading), view
        pointers = [part for part in under_headline(shown, "late-0")
                    if said(part) == pointer_text(pointer)]
        assert len(pointers) == 1, (view,
                                    [said(part) for part in under_headline(shown, "late-0")])
        assert any(element.tag == "a" and element.attributes.get("href")
                   for element in report_checks.elements_of(pointers[0])), view


@pytest.mark.parametrize("how_sure", [not_checked(NOT_OPENED), held(19.1, (18.2, 20.0))])
def test_a_section_s_how_sure_line_is_right_under_its_headline_in_every_view(
        how_sure: report_claims.HowSure) -> None:
    """02's beginner reader, stop 13: a reader of the Headline alone gets its number with as
    much doubt as the finding has."""
    claim = dataclasses.replace(late_claim(0), how_sure=how_sure)
    expected = how_sure_text(how_sure, claim.unit, level=claim.level)
    html = in_views(claim).html
    for view in page_module.VIEWS:
        lines = [said(part) for part in under_headline(report_checks.in_view(html, view),
                                                        "late-0")]
        assert expected in lines, (view, lines)


def test_brief_shows_each_headline_and_finding_and_folds_how_we_know_and_the_tables() -> None:
    html = in_views(late_claim(0), late_claim(1)).html
    for view in page_module.VIEWS:
        shown = report_checks.in_view(html, view)
        for number in range(2):
            section = section_of(shown, f"late-{number}")
            assert said(section).count(f"Result {number}") == 1, view
            assert said(section).count("North is later than south.") == 1, view
            folds = folded_tables_in(section)
            assert len(folds) == 1, (view, folds)
            assert all(open_ is (view != "brief") for open_ in folds), (view, folds)
            how = [element for element in report_checks.elements_of(section)
                   if element.tag == "details" and said(element).startswith("How we know")]
            assert how and not any("open" in element.attributes for element in how), view
    assert report_checks.hidden_by_a_view_in(html) == []


def folded_tables_in(root: report_checks.Element) -> list[bool]:
    """For each planted table (the one naming north and south) under `root`, whether it shows
    open: True where no folded `<details>` holds it."""
    found = []

    def walk(element: report_checks.Element, closed: bool) -> None:
        closed = closed or (element.tag == "details" and "open" not in element.attributes)
        if element.tag == "table" and "north" in said(element):
            found.append(not closed)
            return
        for child in element.children:
            if isinstance(child, report_checks.Element):
                walk(child, closed)

    walk(root, False)
    return found


def test_decide_adds_the_line_under_each_finding_and_evidence_its_method() -> None:
    html = in_views().html
    texts = {view: said(section_of(report_checks.in_view(html, view), "late-0"))
             for view in page_module.VIEWS}
    assert NUMBERS_LINE not in texts["brief"]
    assert NUMBERS_LINE in texts["decide"] and NUMBERS_LINE in texts["evidence"]
    assert METHOD not in texts["brief"] and METHOD not in texts["decide"]
    assert METHOD in texts["evidence"]
    # A view leaves out the line and the method, never the Citation chip beside them.
    assert report_checks.hidden_by_a_view_in(html) == []


def opening_of(root: report_checks.Element) -> list[report_checks.Element]:
    """The parts of the page `root` after its heading and before its sections, the view bar
    left out."""
    (holder,) = [element for element in report_checks.elements_of(root)
                 if any(isinstance(child, report_checks.Element)
                        and "article-grid" in child.classes() for child in element.children)]
    parts = []
    for child in holder.children:
        if not isinstance(child, report_checks.Element):
            continue
        if "article-grid" in child.classes():
            return parts
        if child.tag != "h1" and "view-bar" not in child.classes():
            parts.append(child)
    return parts


def trail_of(root: report_checks.Element) -> list[str]:
    """The sections the page's opening links, by their ids, in order."""
    return [element.attributes["href"].rsplit("#", 1)[1]
            for part in opening_of(root) for element in report_checks.elements_of(part)
            if element.tag == "a" and "#" in element.attributes.get("href", "")]


def test_evidence_opens_with_the_question_its_answer_then_the_trail_of_evidence() -> None:
    claims = (late_claim(0), late_claim(1))
    written = in_views(*claims)
    evidence = report_checks.in_view(written.html, "evidence")
    opening = " ".join(said(part) for part in opening_of(evidence))
    assert COMPARISON.question in opening
    assert trail_of(evidence) == ["late-0", "late-1", "plan"]
    for claim in claims:
        assert stated(claim) in opening, opening
    assert opening.index(COMPARISON.question) < opening.index(stated(claims[0]))
    for view in ("brief", "decide"):
        shown = report_checks.in_view(written.html, view)
        assert trail_of(shown) == [], view
        brief_opening = " ".join(said(part) for part in opening_of(shown))
        assert not any(stated(claim) in brief_opening for claim in claims), view
    assert report_checks.words_before_headline_in(written.html) == []


def test_each_page_of_a_long_topic_trails_its_own_sections() -> None:
    pages = shaped(count=20, padding=60000, preferred_page_mib=1)
    assert len(pages) > 1
    for written in pages:
        evidence = report_checks.in_view(written.html, "evidence")
        assert trail_of(evidence) == list(written.section_keys), written.filename


PRINT_CONTENT = re.compile(r"([^{}]+)\{content:'([^']*)'")


def printed_lines_of(html: str, view: str) -> list[str]:
    """What the page `html` prints above itself in the view `view`: each print rule's
    `content` whose selector names the view."""
    lines = []
    for block in html.split("@media print")[1:]:
        block = block.split("</style>", 1)[0]
        for selectors, content in PRINT_CONTENT.findall(block):
            if any(selector.strip().startswith(f"html[data-view={view}]")
                   for selector in selectors.split(",")):
                lines.append(content)
    return lines


@pytest.mark.parametrize("view", ["brief", "decide"])
def test_a_page_printed_in_brief_or_decide_says_evidence_holds_what_it_left_out(
        view: str) -> None:
    """04's beginner reader, second pass, point 7: under the view's name, a printed page says
    it left parts out and that Evidence holds them."""
    lines = printed_lines_of(in_views().html, view)
    assert lines, view
    assert any("Evidence" in line for line in lines), lines


def test_the_views_of_a_topic_page_nest_and_differ() -> None:
    """Each view shows every part the shorter one does, and more: Brief's text is all in
    Decide, Decide's all in Evidence (12's probe of round 2's pages)."""
    html = in_views(late_claim(0), late_claim(1)).html

    def texts(view: str) -> Counter[str]:
        return Counter(" ".join(child.split())
                       for element in report_checks.elements_of(
                           report_checks.in_view(html, view))
                       if element.tag not in report_checks.NOT_SHOWN_TAGS
                       for child in element.children
                       if isinstance(child, str) and child.strip())

    brief, decide, evidence = (texts(view) for view in page_module.VIEWS)
    assert not brief - decide, brief - decide
    assert not decide - evidence, decide - evidence
    assert decide - brief and evidence - decide


# --- 05 and 06's leftovers: the views' polish (build ticket 16) ------------------------------

LATE_ARTIFACT = ArtifactData(id="table:late-orders", kind="table", title="Late orders by site",
                             caption="Each site's late orders, planted.", n=800,
                             data=pd.DataFrame({"Site": ["north", "south"],
                                                "Late orders": [412, 388]}))


def plain_page() -> TopicPage:
    """A Topic page whose sections have no Headline and nothing a view leaves out."""
    sections = [Section(key="rates", label="Weekly rates", finding="<p>42 orders a week.</p>"),
                Section(key="plan", label="The run plan", finding="<p>Three models.</p>")]
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=sections)
    return written


def test_no_headline_holds_its_pointer_on_a_page() -> None:
    """A Headline's `<h2>` is its claim alone: `headline_text` gives no pointer, so the page
    cuts none off, and the shared check finds none."""
    for pointer in (Pointer(table="Late orders at site 0"),
                    Pointer(file="late-0.csv", row="north")):
        html = in_views(late_claim(0, pointer)).html
        assert report_checks.headlines_with_pointers_in(html) == []
        claim = late_claim(0, pointer)
        assert headline_text(claim).rstrip(".") == stated(claim)


def test_the_shared_check_finds_a_headline_holding_its_pointer() -> None:
    section = ArticleSection(anchor="late", label="Late orders",
                             headline='Orders late: 19.4%. See the table "Late orders".')
    html = page_module.page("Late", page_module.article([section]), [], [], views=True)
    assert report_checks.headlines_with_pointers_in(html)


def test_a_pointer_to_a_table_names_the_file_its_link_opens() -> None:
    """06's beginner reader, stop 6: 'See the table "table:associations".' opened
    packet/table/associations.csv. A pointer's link names what it opens."""
    claim = late_claim(0, Pointer(table=LATE_ARTIFACT.id))
    section = Section(key="late-0", label="Late orders 0", headline=claim,
                      finding="<p>Result 0</p>", graph=essential_graph(0))
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[section],
                              assets=PageAssets(artifacts={LATE_ARTIFACT.id: LATE_ARTIFACT}))
    links = [element for element in report_checks.elements_of(
                 section_of(report_checks.tree_of(written.html), "late-0"))
             if element.tag == "a" and said(element).startswith("See the")]
    assert links
    for link in links:
        href = link.attributes.get("href", "")
        if not href.startswith("#"):
            assert href.rsplit("/", 1)[-1] in said(link), (said(link), href)


def caption_folds_of(root: report_checks.Element, caption: str) -> list[bool]:
    """For each smallest element under `root` holding `caption`, whether a folded `<details>`
    holds it."""
    found = []

    def walk(element: report_checks.Element, closed: bool) -> None:
        closed = closed or (element.tag == "details" and "open" not in element.attributes)
        inner = [child for child in element.children if isinstance(child, report_checks.Element)
                 and caption in said(child)]
        if caption in said(element) and not inner:
            found.append(closed)
            return
        for child in inner:
            walk(child, closed)

    walk(root, False)
    return found


def test_a_table_s_caption_sits_inside_its_fold() -> None:
    """06's beginner reader, stop 7: in Brief a table's caption stayed outside the fold that
    holds its table."""
    section = Section(key="late", label="Late orders",
                      finding=f"<p>Result 0</p>{artifact_table_html(LATE_ARTIFACT)}")
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[section])
    brief = report_checks.in_view(written.html, "brief")
    assert folded_tables_in(brief) == [False]
    folds = caption_folds_of(section_of(brief, "late"), LATE_ARTIFACT.caption)
    assert folds == [True], folds


def test_a_graph_s_caption_from_page_figure_folds_in_brief_and_opens_in_decide() -> None:
    """Brief folds a graph's caption past its Artifact id and title by the markup
    `page.figure` writes, which Decide opens, so the two views differ: a change to that
    markup that stops the fold fails here."""
    section = Section(key="late", label="Late orders",
                      finding=f"<p>Result 0</p>{essential_graph(0)}")
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[section])
    folds = {view: caption_folds_of(section_of(report_checks.in_view(written.html, view),
                                               "late"), "Bars start at zero.")
             for view in ("brief", "decide")}
    assert folds == {"brief": [True], "decide": [False]}, folds


def test_evidence_leaves_out_the_section_list_where_no_section_has_a_headline() -> None:
    """06's beginner reader, stop 2: on a page with no Headline the trail only repeated
    Contents."""
    evidence = report_checks.in_view(plain_page().html, "evidence")
    opening = " ".join(said(part) for part in opening_of(evidence))
    assert COMPARISON.question in opening
    assert trail_of(evidence) == [], opening


@pytest.mark.parametrize("view", ["brief", "decide"])
def test_a_page_no_view_shortens_prints_no_notice_of_parts_left_out(view: str) -> None:
    """06's beginner reader, stop 8: a page printed in Brief or Decide said it left parts out
    where it had left nothing out."""
    html = plain_page().html
    shown = report_checks.seen_text_of(report_checks.in_view(html, view))
    assert shown == report_checks.seen_text_of(report_checks.in_view(html, "evidence"))
    lines = printed_lines_of(html, view)
    assert not [line for line in lines if "leave" in line.lower()], lines


def test_the_shared_check_finds_brief_and_decide_alike_where_evidence_shows_more() -> None:
    """The view bar promises each view goes deeper: on a page holding a finding, Decide shows
    more than Brief wherever Evidence does. A page with no finding, such as one of Proposals
    only, has nothing for Decide to add (the maintainer's narrowing)."""
    finding = f'<p>North is later. <span class="method">{METHOD}</span>.</p>'
    method_only = Section(key="late", label="Late orders", headline=late_claim(0),
                          finding=finding)
    (alike,) = render_topic(COMPARISON, context=CONTEXT, sections=[method_only])
    assert report_checks.views_alike_in(alike.html)
    no_finding = Section(key="late", label="Late orders", finding=finding)
    (unclaimed,) = render_topic(COMPARISON, context=CONTEXT, sections=[no_finding])
    assert report_checks.views_alike_in(unclaimed.html) == []
    assert report_checks.views_alike_in(in_views(late_claim(0)).html) == []
    assert report_checks.views_alike_in(plain_page().html) == []


def test_the_shared_check_finds_an_interval_named_two_ways() -> None:
    """06's beginner reader, stop 10: "95% CI" sat on the line above "95% interval"."""
    both = Section(key="late", label="Late orders",
                   finding="<p>Late share 19.4% (95% CI 18.9% to 20.0%).</p>"
                           "<p>Effect: 19.4% (95% interval 18.9% to 20.0%, n = 800).</p>")
    (written,) = render_topic(COMPARISON, context=CONTEXT, sections=[both])
    assert report_checks.interval_names_in(written.html)
    assert report_checks.interval_names_in(in_views(late_claim(0)).html) == []
