"""The page module, `eda_helper/page.py`: every page the Toolbox writes is built from its colour
tokens, base CSS, page shell, the article's parts, the Causal graph's CSS, figure captions, the
Citation chip and its preview, and its two escapes. The tests read pages the module builds."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import offline_policy
import report_checks
from eda_helper import page
from eda_helper.records import ArtifactData

TOOLBOX = Path(page.__file__).parent

# Text from the person's data that would break a page if written as it is: it ends a script,
# opens a tag with a handler, and opens a comment.
HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'


def graph_artifact(artifact_id: str, title: str) -> ArtifactData:
    """A graph Artifact as a chart file would make one: its SVG names its caption."""
    svg = (f'<svg viewBox="0 0 100 50" class="chart" role="img" '
           f'aria-labelledby="{page.escaped_text(page.caption_id_of(artifact_id))}">'
           f'<rect class="bar" x="0" y="10" width="20" height="40"><title>'
           f'{page.escaped_text(title)}</title></rect></svg>')
    return ArtifactData(id=artifact_id, kind="graph", title=title,
                        caption=f"Bars start at zero. {title}", n=12345,
                        data=pd.DataFrame({"bin_start": [0.0], "rows": [12345]}), svg=svg)


def sample_page(text: str) -> str:
    """A page that uses every part of the module, with `text` in every slot that takes text
    from the person's data or Run file."""
    artifact = graph_artifact(f"graph:{text}", f"Histogram of {text}")
    packet_file = f"packet/{text}.csv"
    chip = page.citation_chip(artifact, packet_file)
    figure = page.figure(artifact, page.escaped_text(f"Freedman-Diaconis bins of {text}"),
                         [f"packet/{text}.svg", packet_file],
                         f"<table><tr><td>{page.escaped_text(text)}</td></tr></table>",
                         f"Source: run-{text}")
    method = page.escaped_text(f"Wilson intervals of {text}")
    sections = [
        page.ArticleSection(anchor="summary", label=f"Summary of {text}",
                            headline=f"Orders late in {text}: 19.4%",
                            finding=f"<p>A claim {chip}</p>",
                            how_we_know=f"<p>{method}</p>", source_line=f"Source: run-{text}"),
        page.ArticleSection(anchor="data", label=f"Data: {text}", graph=figure,
                            finding=page.collapsed(f"Lineage of {text}", "<p>steps</p>")),
    ]
    body = (page.article(sections)
            + page.artifact_previews([artifact])
            + f'<script type="application/json" id="data">{page.json_in_script([text])}'
              "</script>")
    return page.page(f"Report on {text}", body, [page.CAUSAL_GRAPH_CSS],
                     [page.CITATION_SCRIPT])


class Elements(HTMLParser):
    """Every start tag of a page, with its attributes and whether it sits inside a
    `<template>`, which a browser never shows or runs."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[tuple[str, dict[str, str], bool]] = []
        self.templates_open = 0
        self.texts: dict[int, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {}
        for name, value in attrs:
            values[name] = value or ""
        self.found.append((tag, values, self.templates_open > 0))
        if tag == "template":
            self.templates_open += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "template":
            self.templates_open -= 1

    def handle_data(self, data: str) -> None:
        index = len(self.found) - 1
        self.texts[index] = self.texts.get(index, "") + data


def elements_of(text: str) -> Elements:
    """The page `text`, parsed."""
    parser = Elements()
    parser.feed(text)
    return parser


# --- The module's CSS, which names the colour tokens (their table's tests: test_text.py) ---


def test_the_module_s_own_css_names_each_colour_only_as_a_token() -> None:
    for css in (page.BASE_CSS, page.CAUSAL_GRAPH_CSS):
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", css)
        for name in re.findall(r"var\(--([\w-]+)\)", css):
            assert name in page.COLOURS, name


# --- The checks a page passes ---------------------------------------------------------------


def test_a_page_the_module_builds_has_no_problem() -> None:
    assert page.problems_in_page(sample_page("orders")) == []


def test_a_page_the_module_builds_loads_nothing_from_outside_its_own_file() -> None:
    assert offline_policy.external_references(sample_page("orders")) == []
    for piece in (page.BASE_CSS, page.CAUSAL_GRAPH_CSS, page.CITATION_SCRIPT,
                  page.tokens_css()):
        assert offline_policy.external_references(piece) == []


@pytest.mark.parametrize(("css", "body", "script", "problem"), [
    ("", '<p style="margin:0">x</p>', "", "style="),
    (".a{background:#fff}", "", "", "#fff"),
    (".a{color:red}", "", "", "red"),
    (".a{border:1px solid rgb(0,0,0)}", "", "", "rgb"),
    (".a{fill:var(--no-such-token)}", "", "", "no-such-token"),
    (".a{--mine:var(--page)}", "", "", "--mine"),
    (".a{color:var(--series-1)}", "", "", "series-1"),
    ("text.a{fill:var(--scale-3)}", "", "", "scale-3"),
    ("", '<svg><rect fill="#ff0000"/></svg>', "", "fill="),
    ("", "", "box.style.color = 'red';", "style.color"),
    ("", "", "box.setAttribute('fill', 'red');", "setAttribute"),
    ("", "", "box.innerHTML = '<i style=\"x\">';", "style="),
])
def test_each_break_of_the_page_rules_is_a_problem(css: str, body: str, script: str,
                                                   problem: str) -> None:
    scripts = []
    if script:
        scripts = [script]
    problems = page.problems_in_page(page.page("t", body, [css], scripts))
    assert len(problems) == 1, problems
    assert problem in problems[0]


def test_a_script_may_set_a_size_or_a_place_it_works_out() -> None:
    script = "box.style.left = '10px'; box.style.width = width + 'px';"
    assert page.problems_in_page(page.page("t", "", [], [script])) == []


def test_a_hex_value_in_the_page_s_text_is_not_a_colour() -> None:
    # An order number such as #abc123 is the person's data, not a colour.
    assert page.problems_in_page(page.page("t", "<p>Order #abc123</p>", [], [])) == []


# --- Escaping -------------------------------------------------------------------------------


def test_escaped_text_escapes_markup_and_both_quotes() -> None:
    assert page.escaped_text('<a href="x">\'&') == "&lt;a href=&quot;x&quot;&gt;&#x27;&amp;"


def test_json_in_script_holds_no_character_that_could_end_the_script() -> None:
    value = {"name": HOSTILE, "line": "a\u2028b\u2029c", "n": [1, 2.5, None, True]}
    written = page.json_in_script(value)
    for character in "<>&\u2028\u2029":
        assert character not in written
    assert json.loads(written) == value


def test_json_in_script_refuses_a_value_json_cannot_hold() -> None:
    with pytest.raises(ValueError):
        page.json_in_script({"skew": float("nan")})


def test_text_from_the_person_s_data_is_escaped_in_every_part() -> None:
    written = sample_page(HOSTILE)
    assert HOSTILE not in written
    assert "<b onmouseover" not in written
    assert "<!--" not in written
    assert 'alert("x")' not in written
    # Only the page's own scripts open and close: the data's </script> never ends one.
    assert written.count("<script") == written.count("</script>") == 2
    assert page.escaped_text(HOSTILE) in written
    for tag, attributes, _ in elements_of(written).found:
        for name in attributes:
            assert not name.startswith("on"), f"{tag} has {name}"


def test_the_data_in_a_script_reads_back_as_it_was_given() -> None:
    written = sample_page(HOSTILE)
    data_script = re.search(r'<script type="application/json" id="data">(.*?)</script>',
                            written, re.DOTALL)
    assert data_script is not None
    assert json.loads(data_script.group(1)) == [HOSTILE]


# --- The page shell -------------------------------------------------------------------------


def test_the_shell_puts_the_page_s_pieces_after_the_module_s_and_its_scripts_last() -> None:
    written = page.page("Report", "<p>body</p>", [".first{margin:0}", ".second{margin:1px}"],
                        ["// one", "// two"])
    assert written.startswith("<!doctype html>")
    assert '<html lang="en">' in written
    assert '<meta charset="utf-8">' in written
    tokens = written.index(page.tokens_css())
    base = written.index(page.BASE_CSS)
    first = written.index(".first{margin:0}")
    assert tokens < base < first < written.index(".second{margin:1px}")
    assert written.index("<p>body</p>") < written.index("// one") < written.index("// two")
    assert written.count("<script>") == 1
    assert written.rstrip().endswith("</script></body></html>")


def test_a_page_with_a_script_holds_the_element_builder_before_its_own_pieces() -> None:
    written = page.page("Report", "<p>body</p>", [], ["// one"])
    assert written.count(page.ELEMENT_SCRIPT) == 1
    assert written.index(page.ELEMENT_SCRIPT) < written.index("// one")
    for builder in ("function make(tag, properties, children)",
                    "function svgElement(tag, attributes, children)"):
        assert builder in page.ELEMENT_SCRIPT


def test_the_element_builder_writes_no_markup_and_no_address() -> None:
    """Text is added as text, and an SVG element takes the namespace of the page's own <svg>,
    so the builder writes no address the offline policy would refuse."""
    for writes_markup in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert writes_markup not in page.ELEMENT_SCRIPT
    assert offline_policy.URL.search(page.ELEMENT_SCRIPT) is None


def test_only_the_element_builder_creates_an_element() -> None:
    """The one element builder: no other script piece the page module writes makes its own
    element, and the chip's preview box is made by `make`."""
    assert "createElement" not in page.CITATION_SCRIPT
    assert "make('div'" in page.CITATION_SCRIPT


def test_a_page_with_no_script_piece_has_no_script() -> None:
    assert "<script" not in page.page("Report", "<p>body</p>", [], [])


def test_the_title_is_escaped() -> None:
    written = page.page("<i>orders</i>", "", [], [])
    assert "<title>&lt;i&gt;orders&lt;/i&gt;</title>" in written


# --- The article's parts --------------------------------------------------------------------


def test_the_contents_rail_links_each_section_by_its_anchor() -> None:
    written = page.article([page.ArticleSection(anchor="summary", label="Summary",
                                                finding="<p>a</p>"),
                            page.ArticleSection(anchor="data", label="Data & Split",
                                                finding="<p>b</p>")])
    elements = elements_of(written)
    links = [attributes["href"] for tag, attributes, _ in elements.found if tag == "a"]
    anchors = [attributes["id"] for tag, attributes, _ in elements.found if tag == "section"]
    assert links == ["#summary", "#data"]
    assert anchors == ["summary", "data"]
    assert "Data &amp; Split" in written
    assert '<nav class="contents" aria-label="Contents">' in written


# --- A section's shape: Headline, finding, graph, How we know (D03, D05, D06) -----------------


HEADLINE = 'Orders late: 19.4%; 95% interval 18.9% to 20.0%. See the table "Late <by> site".'
SOURCE_LINE = "Source: run-explore-orders-2; data: clean-orders-3 <&>"


def shaped_section(**changes: str) -> page.ArticleSection:
    """A section with every part: its Headline, plain label, finding, essential graph, and
    How we know's method and Source line; `changes` replaces any of them."""
    graph = page.figure(graph_artifact("graph:late", "Late share by site"), "Wilson intervals",
                        ["packet/graph-late.csv"], "<table></table>", SOURCE)
    fields = {"anchor": "late", "label": "Late orders", "headline": HEADLINE,
              "finding": '<p class="finding">The late share differs by site.</p>',
              "graph": graph,
              "how_we_know": '<p class="method-note">Wilson score intervals at 95%.</p>',
              "source_line": SOURCE_LINE}
    return page.ArticleSection(**{**fields, **changes})


def section_of(written: str, anchor: str) -> report_checks.Element:
    """The article's <section> at `anchor`, as a tree."""
    (found,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
                if element.tag == "section" and element.attributes.get("id") == anchor]
    return found


def child_elements(element: report_checks.Element) -> list[report_checks.Element]:
    """The elements directly under `element`, in order."""
    return [child for child in element.children if isinstance(child, report_checks.Element)]


def how_we_know_of(element: report_checks.Element) -> list[report_checks.Element]:
    """Each <details> directly under `element` whose summary reads "How we know"."""
    return [child for child in child_elements(element) if child.tag == "details"
            and any(part.tag == "summary"
                    and " ".join(report_checks.text_of(part).split()) == "How we know"
                    for part in child_elements(child))]


def test_a_section_opens_with_its_headline_and_the_rail_names_it_by_its_label() -> None:
    written = page.article([shaped_section()])
    section = section_of(written, "late")
    # Nothing comes before the Headline: no text, no element.
    before = []
    for child in section.children:
        if isinstance(child, report_checks.Element):
            break
        before.append(child)
    assert not "".join(before).strip()
    opening = child_elements(section)[0]
    assert opening.tag == "h2"
    assert report_checks.text_of(opening) == HEADLINE
    assert page.escaped_text(HEADLINE) in written
    (rail,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
               if element.tag == "nav"]
    assert [report_checks.text_of(link) for link in report_checks.elements_of(rail)
            if link.tag == "a"] == ["Late orders"]


def test_a_section_with_no_single_finding_opens_with_its_plain_label() -> None:
    written = page.article([shaped_section(headline="")])
    opening = child_elements(section_of(written, "late"))[0]
    assert opening.tag == "h2"
    assert report_checks.text_of(opening) == "Late orders"


def test_a_section_shows_its_finding_then_its_graph_then_how_we_know() -> None:
    section = section_of(page.article([shaped_section()]), "late")
    children = child_elements(section)
    finding = next(index for index, child in enumerate(children)
                   if "finding" in child.classes())
    graph = next(index for index, child in enumerate(children) if child.tag == "figure")
    (how,) = how_we_know_of(section)
    assert 0 < finding < graph < children.index(how)


def test_how_we_know_is_folded_and_holds_the_method_then_the_source_line() -> None:
    written = page.article([shaped_section()])
    (how,) = how_we_know_of(section_of(written, "late"))
    assert "open" not in how.attributes
    inside = report_checks.elements_of(how)
    (method,) = [element for element in inside if "method-note" in element.classes()]
    (source_line,) = [element for element in inside if "source-line" in element.classes()]
    assert report_checks.text_of(source_line) == SOURCE_LINE
    assert inside.index(method) < inside.index(source_line)
    assert SOURCE_LINE not in written
    assert page.escaped_text(SOURCE_LINE) in written


def test_a_section_with_no_method_or_source_line_has_no_how_we_know() -> None:
    written = page.article([shaped_section(how_we_know="", source_line="", graph="")])
    assert "How we know" not in report_checks.text_of(section_of(written, "late"))


def test_a_section_with_only_a_source_line_still_folds_it_under_how_we_know() -> None:
    written = page.article([shaped_section(how_we_know="", graph="")])
    (how,) = how_we_know_of(section_of(written, "late"))
    assert "open" not in how.attributes
    assert [report_checks.text_of(element) for element in report_checks.elements_of(how)
            if "source-line" in element.classes()] == [SOURCE_LINE]


def test_the_source_line_is_written_small_and_in_monospace() -> None:
    rules = [(selector, body) for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}",
                                                               page.BASE_CSS)
             if ".source-line" in selector]
    assert rules, "the base CSS styles the Source line"
    declarations = ";".join(body for _, body in rules)
    assert "monospace" in declarations
    sizes = [float(size) for size in re.findall(r"(?:font-size:|font:)\s*(\d+(?:\.\d+)?)px",
                                                declarations)]
    body_size = float(re.search(r"body\{[^}]*font:(\d+)px", page.BASE_CSS).group(1))
    assert sizes and max(sizes) < body_size


def test_the_rail_sticks_and_the_page_is_one_column_below_about_900_px() -> None:
    assert re.search(r"\.contents\{[^}]*position:sticky", page.BASE_CSS)
    narrow = re.search(r"@media \(max-width:900px\)\{(.*?\})\}", page.BASE_CSS, re.DOTALL)
    assert narrow is not None
    assert ".article-grid{grid-template-columns:minmax(0,1fr)}" in narrow.group(1)
    assert ".contents{position:static}" in narrow.group(1)


def test_every_section_of_the_article_is_laid_out_so_a_link_into_a_closed_part_lands() -> None:
    assert "content-visibility" not in page.BASE_CSS


def test_a_guide_entry_s_facts_and_level_are_styled_on_any_page() -> None:
    assert re.search(r"\.facts\{", page.BASE_CSS)
    assert re.search(r"\.level\{", page.BASE_CSS)


def test_a_table_is_written_with_its_text_escaped_and_its_numbers_right_aligned() -> None:
    table = page.data_table(pd.DataFrame({"name": ["<b>", None], "n": [1_204, np.nan],
                                          "share": [0.123456789, np.float32(0.25)]}), "A note")
    assert "<caption>A note</caption>" in table
    assert "<td>&lt;b&gt;</td>" in table
    assert '<td class="num">1,204</td>' in table and '<td class="num">0.1235</td>' in table
    assert '<td class="num">0.25</td>' in table and table.count("<td></td>") == 2


def test_a_table_writes_a_negative_number_with_a_true_minus() -> None:
    # text.number_text writes each number; its own tests are in test_text.py.
    table = page.data_table(pd.DataFrame({"gap": [-1.5]}))
    assert '<td class="num">−1.5</td>' in table


def test_a_table_writes_and_escapes_the_p_values_in_designated_columns() -> None:
    data = pd.DataFrame({"p-value": [0.0008, 0.35], "ordinary value": [0.0008, 0.35]})
    table = page.data_table(data, p_value_columns=frozenset({"p-value"}))
    assert '<td class="num">&lt; 0.001</td><td class="num">below 0.001</td>' in table
    assert '<td class="num">0.350</td><td class="num">0.35</td>' in table
    assert data["p-value"].tolist() == [0.0008, 0.35]


def test_a_table_writes_an_html_cell_as_it_is_with_its_own_class() -> None:
    cells = pd.DataFrame({"method": [page.HtmlCell(html='<a href="#guide-ols">OLS</a>',
                                                   css_class="method"),
                                     page.HtmlCell(html="<b>check</b>")],
                          "note": ["<i>", "plain"]})
    table = page.data_table(cells)
    assert '<td class="method"><a href="#guide-ols">OLS</a></td>' in table
    assert "<td><b>check</b></td>" in table and "<td>&lt;i&gt;</td>" in table


def test_a_large_numeric_table_keeps_its_cell_values_links_and_alignment() -> None:
    link = '<a href="#guide-ols">OLS</a>'
    data = pd.DataFrame({
        "number": [-1.5] * 20, "p_value": [0.0008] * 20, "seed": [20240101] * 20,
        "notes": ["<check>"] * 20, "link": [page.HtmlCell(html=link)] * 20,
        "methods": [page.HtmlCell(html=link, css_class="method")] * 20,
        "missing": [None] * 20})
    table = page.data_table(data, table_class="scores", p_value_columns=page.P_VALUE_COLUMNS)
    assert table.startswith('<table class="scores right-numbers"><thead>')
    assert "<th>number</th><th>p_value</th><th>seed</th><th>notes</th>" in table
    row = ('<td>−1.5</td><td>&lt; 0.001</td><td>20240101</td>'
           f'<td class="text">&lt;check&gt;</td><td class="text">{link}</td>'
           f'<td class="method">{link}</td><td></td>')
    assert table.count(row) == len(data)
    written = page.page("Scores", table, [], [])
    assert ".right-numbers>tbody>tr>td:not([class]){text-align:right;" in written
    text_heavy = page.data_table(data.drop(columns=["p_value", "seed"]))
    assert text_heavy.startswith("<table><thead>")
    assert '<td class="num">−1.5</td>' in text_heavy


def test_a_table_takes_a_class_for_itself_and_for_each_row() -> None:
    table = page.data_table(pd.DataFrame({"n": [1, 2]}), row_classes=["ledger-row numbers", ""],
                            table_class="ledger")
    assert table.startswith('<table class="ledger"><thead>')
    assert '<tr class="ledger-row numbers"><td class="num">1</td></tr>' in table
    assert '<tr><td class="num">2</td></tr>' in table


def test_a_table_given_row_classes_needs_one_for_each_row() -> None:
    with pytest.raises(ValueError):
        page.data_table(pd.DataFrame({"n": [1, 2]}), row_classes=["only one"])


def test_a_collapsed_section_starts_closed() -> None:
    written = page.collapsed("How this was computed", "<p>OLS</p>")
    assert written.startswith('<details class="collapsed"><summary>How this was computed')
    assert " open" not in written


# --- Figures --------------------------------------------------------------------------------


SOURCE = "Source: run-explore-orders-2; data: clean-orders-3 <&>"


def test_a_figure_s_caption_carries_its_id_n_and_data_packet_files() -> None:
    artifact = graph_artifact("graph:distance", "Histogram of distance_km")
    written = page.figure(artifact, "Freedman-Diaconis bins of 0.25 km",
                          ["packet/graph-distance.svg", "packet/graph-distance.csv"],
                          "<table><tr><td>0.0</td><td>12345</td></tr></table>", SOURCE)
    caption = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", written, re.DOTALL)
    assert caption is not None
    assert f'id="{page.caption_id_of("graph:distance")}"' in written
    for part in ("graph:distance", "Histogram of distance_km", "n = 12,345",
                 'href="packet/graph-distance.svg"', 'href="packet/graph-distance.csv"',
                 "Bars start at zero."):
        assert part in caption.group(1), part
    assert artifact.svg in written
    assert re.search(r"<details[^>]*><summary>[^<]+</summary><table>", written)


def test_a_figure_folds_its_method_and_source_line_into_how_we_know() -> None:
    """The method and the source line are How we know, not the caption (D05): the caption keeps
    the graph's id, title, caption, n and files; How we know is closed, its Source line
    escaped."""
    written = page.figure(graph_artifact("graph:distance", "Histogram"),
                          "Freedman-Diaconis bins of 0.25 km", ["packet/graph-distance.svg"],
                          "<table></table>", SOURCE)
    caption = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", written, re.DOTALL)
    assert caption is not None
    assert "Freedman-Diaconis" not in caption.group(1)
    assert page.escaped_text(SOURCE) not in caption.group(1)
    (graph,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
                if element.tag == "figure"]
    (how,) = how_we_know_of(graph)
    assert "open" not in how.attributes
    assert "Freedman-Diaconis bins of 0.25 km" in report_checks.text_of(how)
    assert [report_checks.text_of(element) for element in report_checks.elements_of(how)
            if "source-line" in element.classes()] == [SOURCE]
    assert page.escaped_text(SOURCE) in written


@pytest.mark.parametrize("method", ["Freedman-Diaconis bins of 0.25 km",
                                    "Freedman-Diaconis bins of 0.25 km."])
def test_a_figure_s_method_line_is_a_sentence_with_one_closing_period(method: str) -> None:
    """02's beginner reader, stop 8: a method line reads as a sentence, its period once."""
    written = page.figure(graph_artifact("graph:distance", "Histogram"), method,
                          ["packet/graph-distance.svg"], "<table></table>", SOURCE)
    (graph,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
                if element.tag == "figure"]
    (how,) = how_we_know_of(graph)
    said = report_checks.text_of(how)
    assert "Freedman-Diaconis bins of 0.25 km." in said, said
    assert "km.." not in said, said


def test_how_we_know_and_a_figure_take_the_method_by_one_name_and_one_contract() -> None:
    """02's beginner reader, stop 7: `method` was HTML in `how_we_know_html` and text in
    `figure`. Both take it by one name, and treat the same method the same way."""
    assert list(inspect.signature(page.how_we_know_html).parameters) == ["method",
                                                                          "source_line"]
    assert "method" in inspect.signature(page.figure).parameters
    method = "Wilson <b>intervals</b> at 95% & more"
    folded = page.how_we_know_html(method, SOURCE)
    drawn = page.figure(graph_artifact("graph:late", "Late"), method, ["packet/late.csv"],
                        "<table></table>", SOURCE)
    assert ("<b>intervals</b>" in folded) == ("<b>intervals</b>" in drawn)


def test_no_file_of_the_toolbox_calls_the_source_line_provenance() -> None:
    """The glossary's Source line has one name (02's beginner reader, stop 4): no name, class
    or doc in the Toolbox's folder says "provenance", the word the glossary avoids."""
    folder = Path(page.__file__).parent
    found = [path.name for path in sorted(folder.iterdir())
             if path.is_file() and "provenance" in path.read_text(encoding="utf-8").lower()]
    assert found == []


def test_a_figure_needs_its_graph() -> None:
    artifact = graph_artifact("graph:distance", "Histogram")
    artifact = dataclasses.replace(artifact, svg=None)
    with pytest.raises(ValueError):
        page.figure(artifact, "bins", ["packet/graph-distance.csv"], "<table></table>", SOURCE)


# --- The Citation chip ----------------------------------------------------------------------


def test_a_citation_chip_is_a_working_link_with_scripts_off() -> None:
    written = sample_page("orders")
    elements = elements_of(written)
    chips = [(attributes, inside) for tag, attributes, inside in elements.found
             if tag == "a" and "cite" in attributes.get("class", "").split()]
    chips_on_page = [attributes for attributes, inside in chips if not inside]
    assert len(chips_on_page) == 1
    assert chips_on_page[0]["href"] == "packet/orders.csv"
    assert chips_on_page[0]["data-artifact"] == "graph:orders"
    assert chips_on_page[0]["data-preview"] == page.preview_id_of("graph:orders")
    # The preview it opens sits in a <template>, which a page without scripts never shows.
    templates = [attributes["id"] for tag, attributes, _ in elements.found
                 if tag == "template"]
    assert templates == [page.preview_id_of("graph:orders")]


def test_a_preview_holds_the_artifact_s_title_graph_and_caption() -> None:
    artifact = graph_artifact("graph:distance", "Histogram of distance_km")
    written = page.artifact_previews([artifact])
    assert written.startswith(f'<template id="{page.preview_id_of("graph:distance")}">')
    for part in ("Histogram of distance_km", artifact.svg, "Bars start at zero."):
        assert part in written


def test_the_chip_s_script_opens_the_preview_on_hover_and_on_keyboard_focus() -> None:
    script = page.CITATION_SCRIPT
    for event in ("mouseenter", "focus", "mouseleave", "blur", "keydown"):
        assert f"'{event}'" in script, event
    assert "Escape" in script
    assert "role" in script and "tooltip" in script
    assert "aria-describedby" in script
    # It writes no markup from text: it copies the escaped <template> the page holds.
    assert "innerHTML" not in script
    assert "content.cloneNode(true)" in script


# --- The Causal graph -----------------------------------------------------------------------


def test_the_causal_graph_s_css_draws_nodes_and_edges_from_the_tokens() -> None:
    css = page.CAUSAL_GRAPH_CSS
    for selector in (".node rect", ".node text", ".edge", ".arrowhead"):
        assert selector in css, selector
    for name in ("node-fill", "node-edge", "edge"):
        assert f"var(--{name})" in css


# --- What the module refuses to write -------------------------------------------------------


@pytest.mark.parametrize(("css", "script"), [
    ([".a{margin:0}</style><p>x</p>"], []),
    ([], ["const a = 1;</script><p>x</p>"]),
    ([], ["const a = '</SCRIPT >';"]),
])
def test_a_piece_that_would_end_its_own_block_is_refused(css: list[str],
                                                         script: list[str]) -> None:
    with pytest.raises(ValueError):
        page.page("t", "", css, script)


@pytest.mark.parametrize("packet_file", [
    "javascript:alert(1)", "https://example.invalid/a.csv", "//elsewhere/a.csv", "/a.csv",
    "graph:distance.csv", "C:/packet/a.csv",
])
def test_a_link_into_the_data_packet_must_be_a_path_beside_the_page(packet_file: str) -> None:
    artifact = graph_artifact("graph:distance", "Histogram")
    with pytest.raises(ValueError):
        page.citation_chip(artifact, packet_file)
    with pytest.raises(ValueError):
        page.figure(artifact, "bins", [packet_file], "<table></table>", SOURCE)


def test_a_packet_path_may_hold_a_colon_after_its_first_folder() -> None:
    artifact = graph_artifact("graph:distance", "Histogram")
    assert 'href="packet/graph:distance.csv"' in page.citation_chip(
        artifact, "packet/graph:distance.csv")


def test_a_seed_is_written_whole_with_no_commas() -> None:
    table = page.data_table(pd.DataFrame({"rows": [20240101], "seed": [20240101]}))
    assert '<td class="num">20,240,101</td><td class="num">20240101</td>' in table


def test_link_html_escapes_its_href_and_label_as_escaped_text_does() -> None:
    assert page.link_html('a&b "c".html#x', "<Fit> & 'odds'") == (
        '<a href="a&amp;b &quot;c&quot;.html#x">&lt;Fit&gt; &amp; &#x27;odds&#x27;</a>')


def test_a_packet_link_names_its_file_and_stays_in_the_page_s_folder() -> None:
    assert page.packet_link("packet/graph/distance.svg") == (
        '<a href="packet/graph/distance.svg">distance.svg</a>')
    with pytest.raises(ValueError, match="page's folder"):
        page.packet_link("/etc/passwd")


@pytest.mark.parametrize("module", [
    "report", "report_claims", "report_explore_models", "report_explore_shared",
    "report_figures", "report_gallery", "report_overview", "report_pages",
    "report_periods_weeks", "report_results", "report_share", "report_statements",
])
def test_report_modules_build_no_link_by_hand(module: str) -> None:
    """A link to another file is `page.link_html`'s, so its href and label are escaped."""
    source = (TOOLBOX / f"{module}.py").read_text(encoding="utf-8")
    assert '<a href="{' not in source


@pytest.mark.parametrize("module", ["report_describe.py", "report_describe_shared.py",
                                    "report_describe_distributions.py",
                                    "report_describe_relationships.py",
                                    "report_describe_process.py", "report_effects.py",
                                    "report_experiment.py", "report_explore_cards.py",
                                    "page.py"])
def test_each_link_is_built_by_link_html(module: str) -> None:
    # A link to another file or place is written by page.link_html alone, never by hand.
    tree = ast.parse((Path(page.__file__).parent / module).read_text(encoding="utf-8"))
    builders = [node for node in ast.walk(tree)
                if isinstance(node, ast.FunctionDef) and node.name == "link_html"]
    inside = {id(node) for builder in builders for node in ast.walk(builder)}
    found = [node.lineno for node in ast.walk(tree)
             if isinstance(node, ast.Constant) and isinstance(node.value, str)
             and "<a href" in node.value and id(node) not in inside]
    assert found == []


# --- The three Report views (D17 to D20, D29, D33, D40) ------------------------------------


def views_page(body: str = "<main><h1>Report</h1><p>body</p></main>") -> str:
    """A page with the three Report views, holding `body`."""
    return page.page("Report", body, [], [], views=True)


def html_element_of(written: str) -> report_checks.Element:
    (found,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
                if element.tag == "html"]
    return found


def print_rules_of(css: str) -> list[str]:
    """The rules inside each `@media print` block of `css`."""
    return re.findall(r"@media print\s*\{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}", css)


def test_the_views_are_named_by_depth_and_a_page_opens_in_evidence() -> None:
    """D19 and D20: Brief, Decide, Evidence; the analyst who ran it reads Evidence first."""
    assert page.VIEWS == ("brief", "decide", "evidence")
    assert page.OPENING_VIEW == "evidence"


def test_a_page_with_views_declares_them_on_its_html() -> None:
    """D29: `data-views` on the `<html>`; with no view chosen yet, the page shows Evidence."""
    root = html_element_of(views_page())
    assert root.attributes["lang"] == "en"
    assert root.attributes["data-views"] == "brief decide evidence"
    assert root.attributes.get("data-view", page.OPENING_VIEW) == page.OPENING_VIEW
    if "data-view" not in root.attributes:
        assert "html:not([data-view])" in page.VIEWS_CSS


def test_a_page_without_views_has_no_view_bar_and_no_view_script() -> None:
    """The Dashboard and the Statistics guide have no Report views."""
    written = page.page("Guide", "<p>body</p>", [], [])
    assert "data-views" not in written
    assert "view-bar" not in written
    assert "<script" not in written


def test_a_page_with_views_opens_with_a_view_bar_linking_each_view() -> None:
    written = views_page()
    (bar,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
              if "view-bar" in element.classes()]
    assert bar.tag == "nav"
    links = [element for element in report_checks.elements_of(bar) if element.tag == "a"]
    assert [link.attributes["data-view"] for link in links] == list(page.VIEWS)
    assert [report_checks.text_of(link) for link in links] == ["Brief", "Decide", "Evidence"]
    for link in links:
        assert link.attributes["href"] == f"?view={link.attributes['data-view']}"
    assert written.index("view-bar") < written.index("<h1>Report</h1>")


def test_a_page_with_views_holds_their_script_and_styles_once() -> None:
    """Every page switches views, one with no Citation chip too; the script and styles are
    inline, as every page's are."""
    written = views_page()
    assert written.count(page.VIEWS_SCRIPT) == 1
    assert written.count(page.VIEWS_CSS) == 1
    assert written.count("<script>") == 1
    assert written.index(page.ELEMENT_SCRIPT) < written.index(page.VIEWS_SCRIPT)
    with_piece = page.page("Report", "<p>body</p>", [], [page.CITATION_SCRIPT], views=True)
    assert with_piece.count(page.VIEWS_SCRIPT) == 1
    assert with_piece.count("<script>") == 1


def test_a_page_with_views_keeps_the_page_rules_and_loads_nothing_from_outside() -> None:
    written = views_page()
    assert page.problems_in_page(written) == []
    assert offline_policy.external_references(written) == []
    for piece in (page.VIEWS_CSS, page.VIEWS_SCRIPT):
        assert offline_policy.external_references(piece) == []
    for name in re.findall(r"var\(--([\w-]+)\)", page.VIEWS_CSS):
        assert name in page.COLOURS, name
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", page.VIEWS_CSS)


def test_the_view_script_writes_no_markup_no_address_and_makes_no_element_of_its_own() -> None:
    for writes_markup in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert writes_markup not in page.VIEWS_SCRIPT
    assert offline_policy.URL.search(page.VIEWS_SCRIPT) is None
    assert "createElement" not in page.VIEWS_SCRIPT
    assert page.END_OF_SCRIPT.search(page.VIEWS_SCRIPT) is None


def test_the_view_script_keeps_the_view_in_the_address_and_the_reader_s_place() -> None:
    """D20 and 12's round 2 `c`: the address keeps the view in its query and the section in
    its `#id`, rewritten in place so Back doesn't step through switches; where it can't be
    rewritten, the view lives in sessionStorage. A part the new view hides lands on the
    nearest part both views show: an enclosing part, a part of the same `data-place`, or the
    stub of a section hidden whole. Each `<details>` opens in the views its `data-open`
    lists."""
    script = page.VIEWS_SCRIPT
    for piece in ("history.replaceState", "sessionStorage", "location.hash", "view=",
                  "data-place", "data-stub-for", "data-open", "data-view"):
        assert piece in script, piece
    assert re.search(rf"""['"]{page.OPENING_VIEW}['"]""", script)


def test_the_view_styles_show_and_order_each_part_by_its_attributes() -> None:
    """D29: `data-show` shows a part only in the views it lists; `data-first` puts it before
    its siblings in the views it lists."""
    for view in page.VIEWS:
        assert re.search(rf"""data-show~=['"]?{view}\b""", page.VIEWS_CSS), view
        assert re.search(rf"""data-first~=['"]?{view}\b""", page.VIEWS_CSS), view


def test_printing_prints_the_view_on_screen_with_its_folded_parts_folded() -> None:
    """D20: no print rule shows what the view leaves out or opens what it folds, and the view
    bar, a control, isn't printed."""
    rules = [rule for css in (page.BASE_CSS, page.VIEWS_CSS) for rule in print_rules_of(css)]
    assert any(".view-bar" in rule and "display:none" in rule.replace(" ", "")
               for rule in rules)
    for rule in rules:
        assert "data-show" not in rule
        assert "details" not in rule
    assert "beforeprint" not in page.VIEWS_SCRIPT


def test_a_section_every_view_shows_carries_no_view_attribute() -> None:
    written = page.article([page.ArticleSection(anchor="plan", label="Run plan",
                                                finding="<p>Three models.</p>")])
    assert "data-show" not in written
    assert "data-stub-for" not in written


def test_a_section_some_views_leave_out_leaves_a_stub_switching_to_one_that_shows_it() -> None:
    """A section a view hides whole leaves a one-line stub in that view, naming the section,
    that switches to the first view showing it and lands on the section."""
    written = page.article([
        page.ArticleSection(anchor="exposure", label="Prior exposure",
                            finding="<p>Shifts before the change.</p>",
                            show=("decide", "evidence")),
        page.ArticleSection(anchor="plan", label="Run plan", finding="<p>Three models.</p>")])
    elements = report_checks.elements_of(report_checks.tree_of(written))
    sections = {element.attributes["id"]: element for element in elements
                if element.tag == "section"}
    assert sections["exposure"].attributes["data-show"] == "decide evidence"
    assert "data-show" not in sections["plan"].attributes
    (stub,) = [element for element in elements
               if element.attributes.get("data-stub-for") == "exposure"]
    assert stub.attributes["data-show"] == "brief"
    assert "Prior exposure" in report_checks.text_of(stub)
    (link,) = [element for element in report_checks.elements_of(stub) if element.tag == "a"]
    assert link.attributes["data-view"] == "decide"
    assert link.attributes["href"] == "?view=decide#exposure"
    assert written.index('data-stub-for="exposure"') < written.index('id="exposure"')


def test_a_section_shown_in_a_view_that_isn_t_one_is_refused() -> None:
    with pytest.raises(ValueError, match="summary"):
        page.ArticleSection(anchor="plan", label="Run plan", finding="<p>x</p>",
                            show=("summary",)).html()


def test_with_scripts_off_the_view_bar_marks_the_view_the_page_shows() -> None:
    """With scripts off a page shows Evidence, and its bar says so."""
    elements = report_checks.elements_of(report_checks.tree_of(views_page()))
    (bar,) = [element for element in elements if "view-bar" in element.classes()]
    current = [element.attributes["data-view"] for element in report_checks.elements_of(bar)
               if element.attributes.get("aria-current") == "true"]
    assert current == [page.OPENING_VIEW]


def test_a_printed_page_names_its_view_and_what_it_shows() -> None:
    """A printed Brief or Decide says which view it is, since a view leaves parts out."""
    rules = "".join(print_rules_of(page.VIEWS_CSS))
    for view in page.VIEWS:
        assert re.search(rf"html\[data-view={view}\] body::before[^{{]*\{{content:"
                         rf"'Printed in the {view.title()} view: {page.VIEW_SHOWS[view]}\.'",
                         rules), view
    assert re.search(rf"html:not\(\[data-view\]\) body::before\{{content:'Printed in the "
                     rf"{page.OPENING_VIEW.title()} view", rules)


def test_the_stub_of_a_section_that_opens_with_its_headline_names_it_by_the_headline() -> None:
    """The reader sees the section by its Headline, so its stub names it so, not by the
    contents rail's label."""
    written = page.ArticleSection(anchor="exposure", label="Prior exposure",
                                  headline="Run A saw held-out rows.",
                                  finding="<p>Before the change.</p>",
                                  show=("evidence",)).stub()
    (stub,) = [element for element in report_checks.elements_of(report_checks.tree_of(written))
               if element.attributes.get("data-stub-for") == "exposure"]
    assert "Run A saw held-out rows." in report_checks.text_of(stub)
    assert "Prior exposure" not in report_checks.text_of(stub)
    (link,) = [element for element in report_checks.elements_of(stub) if element.tag == "a"]
    assert link.attributes["href"] == "?view=evidence#exposure"
    assert report_checks.text_of(link) == "Show this section in the Evidence view."
