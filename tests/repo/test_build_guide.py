"""The Statistics guide's build, `tools/build_guide.py`, its coverage, its Model library page,
and the export's two refusals of a guide.

The builder's tests read synthetic entries written to a temporary folder; the coverage tests
read the repo's own entries in `docs/guide/` against the suite's tables and the Toolbox's
functions, and the generated page's Model library against `suite_models.MODELS`, and
show each check failing on a planted entry or row.
"""

from __future__ import annotations

import ast
import dataclasses
import datetime
import re
from pathlib import Path

import pytest

import build_guide
import export_main
import offline_policy
import toolbox_registry
from eda_helper import costs, graph_menu, page, suite_control_charts, suite_distributions
from eda_helper import suite_models
from eda_helper import suite_tests, suite_transforms
from eda_helper.guide import anchor_of
from eda_helper.wording import banned_phrases_in

ROOT = Path(__file__).resolve().parents[2]
HOSTILE = "</section><script>alert('x')</script> & \"quoted\" <!--"
# The Model library's rows, each linking to the synthetic sources' Method entry, so a page
# built from synthetic entries links only to anchors on it.
LIBRARY = tuple(dataclasses.replace(row, guide_entry="welch-t") for row in suite_models.MODELS)


@pytest.mark.parametrize(("name", "ending"), [
    ("holm", r"after Holm's adjustment over [\d,]+ declared hypotheses"),
    ("benjamini-hochberg", r"after Benjamini-Hochberg over [\d,]+ tests"),
])
def test_the_guide_shows_an_adjusted_p_value_at_the_end_of_a_claim(
        name: str, ending: str) -> None:
    source = (ROOT / "docs" / "guide" / f"{name}.md").read_text(encoding="utf-8")
    entry = build_guide.entry_of(name, source)
    reading = " ".join(dict(entry.parts)["Its effect size, and how to read it"].split())
    assert "interval" in reading
    assert re.search(r"n = [\d,]+; p = [01]\.\d{3}, [01]\.\d{3} " + ending + r"\)", reading)


def entry_text(title: str = "Welch's t-test", *, level: str = "Black Belt",
               kind: str = "Method", runs_as: str = "`suite_tests: welch_t`",
               source_checked: str = "no", going_further: bool = True,
               what_it_is: str = "A test of two means.") -> str:
    """A synthetic entry's Markdown, in the template's shape, with each part one line."""
    parts = [("What it is", what_it_is),
             ("When the Toolbox runs or proposes it", "explore runs it."),
             ("What it assumes, and how the Toolbox checks", "Independent rows."),
             ("Its effect size, and how to read it", "The difference in means."),
             ("What it can't tell you", "Why the means differ.")]
    if going_further:
        parts.append(("Going further", "Welch's degrees of freedom."))
    parts.append(("Sources", "- NIST/SEMATECH e-Handbook, 1.3.5.3."))
    body = "".join(f"## {heading}\n\n{text}\n\n" for heading, text in parts)
    return (f"# {title}\n\nLevel: {level}\nKind: {kind}\nRuns as: {runs_as}\n"
            f"Source checked: {source_checked}\n\n{body}")


def write_entries(root: Path, entries: dict[str, str]) -> Path:
    """Write each of `entries`, a name with its Markdown, into `root`'s docs/guide/, beside
    the files the page is built by; return `root`."""
    folder = root / build_guide.GUIDE_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in entries.items():
        (folder / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")
    for path in build_guide.BUILT_BY:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(f"# {path}\n", encoding="utf-8", newline="\n")
    return root


# --- Reading an entry -------------------------------------------------------------------------


def test_an_entry_is_read_into_its_title_facts_and_parts() -> None:
    entry = build_guide.entry_of("welch-t", entry_text())

    assert entry.name == "welch-t"
    assert entry.title == "Welch's t-test"
    assert (entry.level, entry.kind, entry.source_checked) == ("Black Belt", "Method", False)
    assert entry.runs_as == ["suite_tests: welch_t"]
    assert [heading for heading, _ in entry.parts] == list(build_guide.PARTS)
    assert entry.parts[0] == ("What it is", "A test of two means.")


def test_runs_as_may_name_several_rows_and_functions_over_two_lines() -> None:
    text = entry_text(runs_as="`suite_control_charts: i_mr`, `collinearity.vif_table`,\n"
                              "`suite_control_charts: c`")

    assert build_guide.entry_of("x", text).runs_as == [
        "suite_control_charts: i_mr", "collinearity.vif_table", "suite_control_charts: c"]


def test_an_idea_runs_as_an_idea_and_names_nothing() -> None:
    entry = build_guide.entry_of("the-split", entry_text(kind="Idea", runs_as="an Idea"))

    assert (entry.kind, entry.runs_as) == ("Idea", [])


def test_a_green_belt_entry_may_leave_out_going_further() -> None:
    entry = build_guide.entry_of("x", entry_text(level="Green Belt", going_further=False))

    assert "Going further" not in [heading for heading, _ in entry.parts]


def test_crlf_line_ends_read_the_same() -> None:
    text = entry_text()

    assert build_guide.entry_of("x", text.replace("\n", "\r\n")) == build_guide.entry_of(
        "x", text)


def refusal_of_entry(text: str) -> str:
    """The message of the build's refusal of the entry `text`."""
    with pytest.raises(ValueError, match=r"^docs/guide/x\.md") as refused:
        build_guide.entry_of("x", text)
    return str(refused.value)


@pytest.mark.parametrize(("text", "says"), [
    (entry_text().replace("# Welch's t-test", "Welch's t-test"), "# "),
    (entry_text(level="Expert"), "Level"),
    (entry_text(kind="Recipe"), "Kind"),
    (entry_text(source_checked="maybe"), "Source checked"),
    (entry_text().replace("Source checked: no\n", ""), "Source checked"),
    (entry_text(kind="Idea"), "an Idea"),
    (entry_text(runs_as="an Idea"), "Runs as"),
    (entry_text(runs_as="`welch_t`"), "Runs as"),
    (entry_text(runs_as="`suite_tests: welch_t` and more"), "Runs as"),
    (entry_text(going_further=False), "Going further"),
    (entry_text().replace("## What it can't tell you", "## Limits"), "What it can't tell you"),
    (entry_text(what_it_is="See https://example.org for more."), "https://"),
    (entry_text(what_it_is="### A heading of its own"), "### A heading"),
    (entry_text(what_it_is="1. A numbered step"), "1. A numbered"),
    (entry_text(what_it_is="```"), "```"),
    (entry_text(what_it_is="* A starred item"), "* A starred"),
    (entry_text(what_it_is="See [the page](en.wikipedia.org)."), "[the page]"),
])
def test_an_entry_the_template_does_not_shape_is_refused_saying_what(text: str,
                                                                    says: str) -> None:
    assert says in refusal_of_entry(text)


def test_an_empty_part_is_refused() -> None:
    assert "What it is" in refusal_of_entry(entry_text(what_it_is=""))


# --- The Markdown an entry may use ------------------------------------------------------------


def test_paragraphs_are_joined_lines_split_by_blank_lines() -> None:
    assert build_guide.html_of("One line\nand the next.\n\nA second.") == (
        "<p>One line and the next.</p>\n<p>A second.</p>")


def test_a_list_keeps_each_item_s_continued_lines() -> None:
    assert build_guide.html_of("Before:\n\n- **A**, the first\n  and more.\n- `b` second.") == (
        "<p>Before:</p>\n<ul><li><strong>A</strong>, the first and more.</li>"
        "<li><code>b</code> second.</li></ul>")


def test_code_is_left_as_written_inside_it() -> None:
    assert build_guide.html_of("Call `f(**kwargs)` and **bold**.") == (
        "<p>Call <code>f(**kwargs)</code> and <strong>bold</strong>.</p>")


def test_text_is_escaped_in_prose_and_in_code() -> None:
    shown = build_guide.html_of(f"{HOSTILE} `{HOSTILE}`")

    assert "<script>" not in shown
    assert "</section>" not in shown
    assert "<!--" not in shown
    assert shown.count("&lt;script&gt;") == 2


# --- The page ---------------------------------------------------------------------------------


@pytest.fixture
def sources(tmp_path: Path) -> Path:
    """A synthetic repo top holding two entries, a Method and an Idea."""
    return write_entries(tmp_path / "repo", {
        "welch-t": entry_text(),
        "the-split": entry_text("The Split", level="Green Belt", kind="Idea",
                                runs_as="an Idea", source_checked="yes",
                                going_further=False),
    })


def test_the_page_has_the_model_library_at_the_top_then_an_entry_at_each_anchor_ideas_first(
        sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    anchors = re.findall(r'<section id="([^"]+)">', shown)
    assert anchors == ["about-this-guide", build_guide.MODEL_LIBRARY_ANCHOR,
                       build_guide.GRAPH_MENU_ANCHOR, "guide-the-split", "guide-welch-t"]


def test_the_page_passes_the_page_module_s_checks_and_reaches_nothing(sources: Path) -> None:
    shown = build_guide.guide_page(sources)

    assert page.problems_in_page(shown) == []
    assert offline_policy.external_references(shown) == []


def test_a_hostile_string_in_an_entry_is_shown_as_text(tmp_path: Path) -> None:
    root = write_entries(tmp_path, {"welch-t": entry_text(HOSTILE, what_it_is=HOSTILE)})

    shown = build_guide.guide_page(root)

    assert "<script>" not in shown
    assert shown.count("</section>") == len(re.findall(r"<section\b", shown))
    assert page.problems_in_page(shown) == []


def test_every_link_on_the_page_resolves_to_an_anchor_on_it(sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    links = re.findall(r'href="#([^"]+)"', shown)
    ids = set(re.findall(r'id="([^"]+)"', shown))
    assert links
    assert [link for link in links if link not in ids] == []


def test_each_entry_shows_its_level_kind_what_it_runs_as_and_its_source_check(
        sources: Path) -> None:
    shown = build_guide.guide_page(sources)

    assert "Black Belt" in shown
    assert "<code>suite_tests: welch_t</code>" in shown
    assert "Source checked: no" in shown
    assert "Source checked: yes" in shown


def test_the_page_says_which_entries_are_unchecked(sources: Path) -> None:
    assert build_guide.unchecked_entries_in(build_guide.guide_page(sources)) == [
        "guide-welch-t"]


def test_the_template_and_other_files_in_the_folder_are_not_entries(sources: Path) -> None:
    folder = sources / build_guide.GUIDE_FOLDER
    (folder / "_template.md").write_text("# <Name>\n", encoding="utf-8")
    (folder / "notes.txt").write_text("not an entry\n", encoding="utf-8")

    assert [entry.name for entry in build_guide.entries_in(folder)] == ["the-split", "welch-t"]


def test_the_build_writes_the_page(sources: Path) -> None:
    build_guide.write_guide_page(sources)

    written = (sources / build_guide.PAGE).read_text(encoding="utf-8")
    assert written == build_guide.guide_page(sources)


# --- The Model library page -------------------------------------------------------------------


def model_rows_in(page_text: str) -> list[str]:
    """The name of each model the guide's Model library table lists, in its order."""
    return re.findall(r'<tr data-model="([^"]+)"', page_text)


def model_row_html(page_text: str, name: str) -> str:
    """The Model library table's row of the model `name`, as HTML."""
    found = re.search(rf'<tr data-model="{re.escape(name)}"[^>]*>(.*?)</tr>', page_text,
                      re.DOTALL)
    assert found is not None, name
    return found.group(1)


def model_library_section(page_text: str) -> str:
    """The guide's Model library section, as HTML."""
    found = re.search(rf'<section id="{build_guide.MODEL_LIBRARY_ANCHOR}">(.*?)</section>',
                      page_text, re.DOTALL)
    assert found is not None
    return found.group(1)


def library_problems(page_text: str, models: tuple[suite_models.ModelRow, ...]) -> list[str]:
    """Where the guide's Model library page and the Model library part: a row of `models`
    the page doesn't list, and a model the page lists that `models` lacks."""
    listed = model_rows_in(page_text)
    names = [row.name for row in models]
    return ([f"{name} is in MODELS but not on the guide's Model library page."
             for name in names if name not in listed]
            + [f"{name} is on the guide's Model library page but not in MODELS."
               for name in listed if name not in names])


def test_the_model_library_page_lists_every_row_in_the_table_s_order(sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    assert model_rows_in(shown) == [row.name for row in LIBRARY]
    assert "<h2>Model library</h2>" in shown


def test_each_row_shows_what_it_is_for_its_types_tier_family_cost_settings_and_entry(
        sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    for row in LIBRARY:
        html = model_row_html(shown, row.name)
        assert page.escaped_text(row.purpose) in html, row.name
        assert all(target_type in html for target_type in row.target_types), row.name
        assert page.escaped_text(row.tier) in html, row.name
        assert page.escaped_text(row.family) in html, row.name
        assert page.escaped_text(costs.big_o_of(row.name)) in html, row.name
        for setting in row.settings:
            assert setting.name in html, (row.name, setting.name)
            for text in (setting.default_text, setting.range_text):
                assert page.escaped_text(text) in html, (row.name, setting.name)
        assert f'href="#{anchor_of(row.guide_entry)}"' in html, row.name


def test_the_out_rows_are_listed_with_their_reasons(sources: Path) -> None:
    section = model_library_section(build_guide.guide_page(sources, models=LIBRARY))

    out = [row for row in LIBRARY if row.tier == suite_models.OUT]
    assert out
    for row in out:
        assert page.escaped_text(row.out_reason) in section, row.name


def test_the_model_library_page_has_no_script(sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    assert "<script" not in model_library_section(shown)
    assert page.problems_in_page(shown) == []
    assert offline_policy.external_references(shown) == []


def test_a_hostile_string_in_a_model_row_is_shown_as_text(sources: Path) -> None:
    hostile = (dataclasses.replace(LIBRARY[0], purpose=HOSTILE), *LIBRARY[1:])

    shown = build_guide.guide_page(sources, models=hostile)

    assert "<script>" not in shown
    assert page.problems_in_page(shown) == []


def test_the_page_is_built_from_the_models_table_unless_given_others(sources: Path) -> None:
    shown = build_guide.guide_page(sources)

    assert model_rows_in(shown) == [row.name for row in suite_models.MODELS]


@pytest.mark.parametrize("path", ["eda_helper/suite_models.py", "eda_helper/rules.json"])
def test_the_models_table_s_files_are_among_the_page_s_sources(path: str) -> None:
    assert path in build_guide.BUILT_BY


def test_the_guide_s_model_library_page_lists_every_row_of_models() -> None:
    shown = build_guide.guide_page(ROOT)

    assert library_problems(shown, suite_models.MODELS) == []
    assert model_rows_in(shown) == [row.name for row in suite_models.MODELS]


def test_a_planted_row_missing_from_the_guide_s_page_is_found() -> None:
    shown = build_guide.guide_page(ROOT)
    planted = dataclasses.replace(suite_models.model_row("ols"), name="planted_model")

    assert library_problems(shown, (*suite_models.MODELS, planted)) == [
        "planted_model is in MODELS but not on the guide's Model library page."]


# --- The Graph menu page ----------------------------------------------------------------------


def menu_rows_in(page_text: str) -> list[str]:
    """The name of each kind the guide's Graph menu table lists, in its order."""
    return re.findall(r'<tr data-kind="([^"]+)"', page_text)


def menu_row_html(page_text: str, name: str) -> str:
    """The Graph menu table's row of the kind `name`, as HTML."""
    found = re.search(rf'<tr data-kind="{re.escape(name)}"[^>]*>(.*?)</tr>', page_text,
                      re.DOTALL)
    assert found is not None, name
    return found.group(1)


def graph_menu_section(page_text: str) -> str:
    """The guide's Graph menu section, as HTML."""
    found = re.search(rf'<section id="{build_guide.GRAPH_MENU_ANCHOR}">(.*?)</section>',
                      page_text, re.DOTALL)
    assert found is not None
    return found.group(1)


def menu_problems(page_text: str, menu: tuple[graph_menu.MenuKind, ...]) -> list[str]:
    """Where the guide's Graph menu page and the Graph menu part: a kind of `menu` the page
    doesn't list, and a kind the page lists that `menu` lacks."""
    listed = menu_rows_in(page_text)
    names = [kind.name for kind in menu]
    return ([f"{name} is in the Graph menu but not on the guide's Graph menu page."
             for name in names if name not in listed]
            + [f"{name} is on the guide's Graph menu page but not in the Graph menu."
               for name in listed if name not in names])


def test_the_graph_menu_page_lists_every_kind_in_the_menu_s_order(sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    assert menu_rows_in(shown) == [kind.name for kind in graph_menu.MENU]
    assert "<h2>Graph menu</h2>" in shown


def test_each_kind_shows_its_title_what_it_takes_and_whether_it_takes_a_group(
        sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    for kind in graph_menu.MENU:
        html = menu_row_html(shown, kind.name)
        assert page.escaped_text(kind.title) in html, kind.name
        if kind.table is None:
            for column_type in (kind.y, kind.x):
                assert column_type is None or column_type in html, kind.name
        else:
            assert page.escaped_text(kind.table) in html, kind.name
    grouped = {"yes" in menu_row_html(shown, kind.name).split("<td>")[-1]
               for kind in graph_menu.MENU if kind.group}
    ungrouped = {"yes" in menu_row_html(shown, kind.name).split("<td>")[-1]
                 for kind in graph_menu.MENU if not kind.group}
    # The last cell says whether the kind takes a group: "yes" or "no".
    assert (grouped, ungrouped) == ({True}, {False})


def test_the_graph_menu_page_says_the_group_rule(sources: Path) -> None:
    section = graph_menu_section(build_guide.guide_page(sources, models=LIBRARY))

    assert "8 levels" in section and "top 7" in section


def test_the_graph_menu_page_has_no_script(sources: Path) -> None:
    shown = build_guide.guide_page(sources, models=LIBRARY)

    assert "<script" not in graph_menu_section(shown)
    assert page.problems_in_page(shown) == []
    assert offline_policy.external_references(shown) == []


def test_a_hostile_string_in_a_menu_kind_is_shown_as_text(sources: Path) -> None:
    hostile = (dataclasses.replace(graph_menu.MENU[0], title=HOSTILE), *graph_menu.MENU[1:])

    shown = build_guide.guide_page(sources, models=LIBRARY, menu=hostile)

    assert "<script>" not in shown
    assert page.problems_in_page(shown) == []


def test_the_page_is_built_from_the_graph_menu_unless_given_another(sources: Path) -> None:
    shorter = graph_menu.MENU[:3]

    assert menu_rows_in(build_guide.guide_page(sources, models=LIBRARY, menu=shorter)) == [
        kind.name for kind in shorter]
    assert menu_rows_in(build_guide.guide_page(sources, models=LIBRARY)) == [
        kind.name for kind in graph_menu.MENU]


@pytest.mark.parametrize("path", ["eda_helper/graph_menu.py", "eda_helper/rules.json"])
def test_the_graph_menu_s_files_are_among_the_page_s_sources(path: str) -> None:
    assert path in build_guide.BUILT_BY


def test_the_guide_s_graph_menu_page_lists_every_kind_of_the_menu() -> None:
    shown = build_guide.guide_page(ROOT)

    assert menu_problems(shown, graph_menu.MENU) == []
    assert menu_rows_in(shown) == [kind.name for kind in graph_menu.MENU]


def test_a_planted_kind_missing_from_the_guide_s_page_is_found() -> None:
    shown = build_guide.guide_page(ROOT)
    planted = dataclasses.replace(graph_menu.MENU[0], name="planted_kind")

    assert menu_problems(shown, (*graph_menu.MENU, planted)) == [
        "planted_kind is in the Graph menu but not on the guide's Graph menu page."]


@pytest.mark.parametrize("function", ["charts_findings.weekly_line_chart",
                                      "charts_distributions.two_category_heatmap_chart"])
def test_each_new_kind_of_graph_has_a_guide_entry_naming_what_draws_it(
        entries: list[build_guide.Entry], function: str) -> None:
    assert [entry.name for entry in entries if function in entry.runs_as]


# --- The page's fingerprint of its sources ----------------------------------------------------


def test_the_page_records_the_sources_fingerprint_of_its_sources(sources: Path) -> None:
    shown = build_guide.guide_page(sources)

    recorded = build_guide.sources_fingerprint_in(shown)

    assert recorded == build_guide.sources_fingerprint_of(sources)


@pytest.mark.parametrize("changed", ["docs/guide/welch-t.md", "docs/guide/new-entry.md",
                                     *build_guide.BUILT_BY])
def test_a_changed_source_changes_the_fingerprint(sources: Path, changed: str) -> None:
    before = build_guide.sources_fingerprint_of(sources)
    with (sources / changed).open("a", encoding="utf-8") as file:
        file.write("One more line.\n")

    assert build_guide.sources_fingerprint_of(sources) != before


def test_the_fingerprint_reads_crlf_and_lf_the_same(sources: Path) -> None:
    before = build_guide.sources_fingerprint_of(sources)
    path = sources / "docs/guide/welch-t.md"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

    assert build_guide.sources_fingerprint_of(sources) == before


def test_a_page_without_a_fingerprint_has_none() -> None:
    assert build_guide.sources_fingerprint_in("<!doctype html><p>Not built</p>") is None


# --- The coverage test (v1-29 Q119, gap G5) ---------------------------------------------------

# The suite's tables, one module each (ADR 0001); a table is any list of rows in one of them.
TABLE_MODULES = (suite_tests, suite_models, suite_transforms, suite_distributions,
                 suite_control_charts)


def is_table(value: object) -> bool:
    """Whether a module's `value` is one of the suite's tables: a list or tuple of rows,
    each a dataclass instance with a `name`."""
    if not isinstance(value, (list, tuple)) or not value:
        return False
    return all(dataclasses.is_dataclass(row) and hasattr(row, "name") for row in value)


def guide_entry_of(row: object) -> str | None:
    """The guide entry a suite row names as its own, as its `guide_entry` or `guide` field
    does; None for a row that names none."""
    if hasattr(row, "guide_entry"):
        return getattr(row, "guide_entry")
    if hasattr(row, "guide"):
        return getattr(row, "guide")
    return None


def suite_rows() -> dict[str, str | None]:
    """Each row of every suite table, as an entry's "Runs as" names it, such as
    "suite_distributions: normal", with the guide entry the row names as its own."""
    rows = {}
    for module in TABLE_MODULES:
        table_name = module.__name__.removeprefix("eda_helper.")
        for value in vars(module).values():
            if is_table(value):
                rows |= {f"{table_name}: {row.name}": guide_entry_of(row) for row in value}
    return rows


def toolbox_functions() -> set[str]:
    """Each function defined at the top of a Toolbox file, as an entry's "Runs as" names
    one, such as "collinearity.vif_table", read from the files' text."""
    functions = set()
    for path in sorted((ROOT / "eda_helper").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        functions |= {f"{path.stem}.{node.name}" for node in tree.body
                      if isinstance(node, ast.FunctionDef)}
    return functions


def coverage_problems(entries: list[build_guide.Entry], rows: dict[str, str | None],
                      functions: set[str]) -> list[str]:
    """Where the guide and the suite part: a row no entry names, a row naming as its own an
    entry that doesn't name it, and an entry naming a row or function the Toolbox lacks.
    Ideas name nothing, which the build holds."""
    problems = []
    for row, own_entry in rows.items():
        naming = [entry.name for entry in entries if row in entry.runs_as]
        if not naming:
            problems.append(f"{row} has no guide entry naming it in its Runs as line.")
        elif own_entry is not None and own_entry not in naming:
            problems.append(f"{row} names the entry {own_entry}, but only {naming} name it.")
    for entry in entries:
        for named in entry.runs_as:
            if named not in rows and named not in functions:
                problems.append(f"docs/guide/{entry.name}.md runs as {named}, which no suite "
                                "table has as a row and no Toolbox file defines.")
    return problems


@pytest.fixture(scope="module")
def entries() -> list[build_guide.Entry]:
    """The repo's own entries, each read by the build, which refuses one without its four
    facts, its source check among them, or its parts."""
    return build_guide.entries_in(ROOT / build_guide.GUIDE_FOLDER)


def test_every_suite_row_has_an_entry_and_every_entry_names_a_row_a_function_or_is_an_idea(
        entries: list[build_guide.Entry]) -> None:
    assert coverage_problems(entries, suite_rows(), toolbox_functions()) == []


def test_the_coverage_reads_the_tables_written_so_far() -> None:
    rows = suite_rows()

    assert rows["suite_distributions: normal"] == "normal-distribution"
    assert rows["suite_control_charts: western_electric_2"] == "western-electric-rules"
    assert rows["suite_transforms: box_cox"] == "box-cox"


def test_a_planted_row_with_no_entry_is_found(entries: list[build_guide.Entry]) -> None:
    rows = {**suite_rows(), "suite_tests: planted_test": None}

    assert coverage_problems(entries, rows, toolbox_functions()) == [
        "suite_tests: planted_test has no guide entry naming it in its Runs as line."]


def test_a_row_naming_an_entry_that_does_not_name_it_is_found(
        entries: list[build_guide.Entry]) -> None:
    rows = {**suite_rows(), "suite_distributions: normal": "vif"}

    assert coverage_problems(entries, rows, toolbox_functions()) == [
        "suite_distributions: normal names the entry vif, but only ['normal-distribution'] "
        "name it."]


@pytest.mark.parametrize("named", ["`suite_tests: no_such_row`", "`collinearity.no_such`"])
def test_a_planted_entry_naming_no_row_or_function_is_found(
        entries: list[build_guide.Entry], named: str) -> None:
    planted = build_guide.entry_of("planted", entry_text(runs_as=named))

    assert coverage_problems([*entries, planted], suite_rows(), toolbox_functions()) == [
        f"docs/guide/planted.md runs as {named.strip('`')}, which no suite table has as a "
        "row and no Toolbox file defines."]


# Eta squared became an Idea when no step reported it any more: the correlation ratio and the
# test grid show omega squared, the measure that corrects it.
IDEAS = ("the-split", "periods", "adjustment-sets", "why-no-significant",
         "why-no-stepwise", "why-no-mean-for-skewed-data", "if-the-drawn-graph-is-right",
         "eta-squared", "replay-script", "reader-note")


def test_the_ideas_have_their_entries(entries: list[build_guide.Entry]) -> None:
    ideas = [entry.name for entry in entries if entry.kind == "Idea"]

    assert sorted(ideas) == sorted(IDEAS)


# The entries on reading a graph's bins, whiskers, hexagons and intervals (0.2 ticket 19's
# Q30), each a Method that runs as the function that bins, draws or makes it: the Wilson
# interval's is the public `wilson_interval` every graph of a share calls (report-readability
# build 14).
GRAPH_READING_ENTRIES = {
    "freedman-diaconis-bins": "cache.histogram_of",
    "tukey-whiskers": "charts_distributions.box_plot_chart",
    "hexbin": "charts_distributions.hexbin_chart",
    "wilson-interval": "charts_findings.wilson_interval",
}


@pytest.mark.parametrize(("name", "function"), GRAPH_READING_ENTRIES.items())
def test_each_graph_reading_entry_runs_as_what_draws_it_its_sources_checked(
        entries: list[build_guide.Entry], name: str, function: str) -> None:
    [entry] = [entry for entry in entries if entry.name == name]

    assert (entry.kind, entry.runs_as, entry.source_checked) == ("Method", [function], True)


def test_the_periods_entry_says_no_run_needs_periods_as_the_glossary_does() -> None:
    text = (ROOT / build_guide.GUIDE_FOLDER / "periods.md").read_text(encoding="utf-8")

    assert "no run needs Periods" in (ROOT / "CONTEXT.md").read_text(encoding="utf-8")
    assert "no run needs Periods" in text
    assert "never imposed" not in text



# --- The banned wording and the glossary's words, in every entry ------------------------------

# The one allowance the banned check makes: an Idea that explains why a word is banned may name
# that word, in double quotes, as the word itself. Anywhere else, and unquoted even there, the
# word is found as usual.
QUOTED_MENTIONS = {
    "why-no-significant": ('"significant"', '"statistically significant"',
                           '"Statistical significance"'),
    "why-no-mean-for-skewed-data": ('"average"',),
    "if-the-drawn-graph-is-right": ('"causes"', '"drives"', '"impact"', '"the effect of"'),
}


def banned_in_entry(name: str, text: str) -> list[str]:
    """Each banned phrase in the entry `name`'s Markdown `text`, held as text outside an
    effects run, the strictest reading, with only its own quoted mentions left out."""
    for mention in QUOTED_MENTIONS.get(name, ()):
        text = text.replace(mention, "")
    return banned_phrases_in(text, is_effects=False, inside_conditional=False)


def entry_files() -> list[Path]:
    """Each entry's Markdown file in the repo."""
    return [path for path in sorted((ROOT / build_guide.GUIDE_FOLDER).glob("*.md"))
            if not path.name.startswith("_")]


@pytest.mark.parametrize("path", entry_files(), ids=lambda path: path.stem)
def test_no_entry_holds_banned_wording(path: Path) -> None:
    assert banned_in_entry(path.stem, path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(("name", "text", "found"), [
    ("why-no-significant", 'Never "significant".', []),
    ("why-no-significant", "The gap was significant.", ["significant"]),
    ("vif", 'Never "significant".', ["significant"]),
    ("if-the-drawn-graph-is-right", "Distance causes delay.", ["causes"]),
])
def test_only_an_idea_s_own_quoted_mention_is_left_out(name: str, text: str,
                                                       found: list[str]) -> None:
    assert banned_in_entry(name, text) == found


# Words the glossary avoids for one of its own things, which the guide uses in another,
# ordinary sense it needs, so the check leaves them be. Every other word the glossary says to
# avoid is held, as written there and in its case: a word added there is held here at once.
ORDINARY_WORDS = frozenset({
    # Statistics' own words: a log transform, x and y, a distribution's parameters, a control
    # chart's process and subgroups, a reference distribution, a variable, a prediction, an
    # assumption, an analysis of variance, a case of a rule, a choice among values,
    # a relationship between two columns.
    "log", "x", "y", "parameters", "process", "subgroup", "reference", "variable",
    "prediction", "assumption", "analysis", "case", "choice", "relationship",
    # Words inside the glossary's own: a Cleaning script; a Segment made by a cluster; the
    # seasons a seasonal business has, which a Period may follow.
    "script", "cluster", "season",
    # Plain English: a job a column does, a project's history, a cache, a package of software,
    # a setting of a dial, a slice of the data, a record of what ran, an entry's sources,
    # curves, rows or rules that join.
    "job", "project", "purpose", "history", "cache", "package", "setting", "slice", "record",
    "source", "join",
})


def avoided_words() -> list[str]:
    """Every word the glossary, CONTEXT.md, says to avoid, but the ordinary ones."""
    words = []
    for line in (ROOT / "CONTEXT.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("_Avoid_:"):
            listed = re.sub(r"\([^)]*\)", "", line.removeprefix("_Avoid_:"))
            words += [word.strip() for word in listed.split(",") if word.strip()]
    return sorted(set(words) - ORDINARY_WORDS)


def avoided_words_in(text: str) -> list[str]:
    """Each word the glossary avoids that `text` uses, as a whole word, in its case."""
    # These guide entries cite exact Toolbox names, Run file fields and source addresses.
    text = re.sub(
        r"(?m)^Runs as: .*$",
        lambda line: re.sub(r"`features\.(?:apply_feature|fit_features|"
                            r"proposed_number_features|read_holidays)`", "", line[0]),
        text,
    )
    text = re.sub(r"`columns\.features\.(?:date_pairs|holidays)`", "", text)
    text = re.sub(r"\bdocs\.python\.org/3/library/datetime\.html#datetime\.date"
                  r"(?:\.isocalendar)?\b", "", text)
    # The plural of the glossary's own term, Rote feature.
    text = re.sub(r"\b[Rr]ote\s+features\b", "", text)
    # Statistics' own name for how many directions rows spread in, not a Grouping column.
    text = re.sub(r"\b[Ii]ntrinsic\s+dimension\b", "", text)
    return [word for word in avoided_words() if re.search(rf"\b{re.escape(word)}\b", text)]


@pytest.mark.parametrize("path", entry_files(), ids=lambda path: path.stem)
def test_no_entry_uses_a_word_the_glossary_avoids(path: Path) -> None:
    assert avoided_words_in(path.read_text(encoding="utf-8")) == []


def test_a_planted_avoided_word_is_found() -> None:
    assert avoided_words_in("Scores on the test set, and the features.") == [
        "features", "test set"]


def test_exact_feature_names_in_guide_metadata_are_allowed_but_prose_is_checked() -> None:
    """The glossary check skips exact code names and citations, and checks ordinary words."""
    references = (
        "Runs as: `features.apply_feature`\n"
        "See `columns.features.holidays` and "
        "docs.python.org/3/library/datetime.html#datetime.date.isocalendar."
    )
    assert avoided_words_in(references) == []
    assert avoided_words_in(f"{references}\nThese features use a library.") == [
        "features", "library"]
    assert avoided_words_in("Runs as: `features.unrelated_method`") == ["features"]


# --- The export's two refusals (v1-29 Q120, reading R2) ---------------------------------------


@pytest.fixture
def main_tree(sources: Path, tmp_path: Path) -> Path:
    """Main's tree, as the export builds it from `sources`, holding the guide built there,
    with every entry's sources checked."""
    for path in (sources / build_guide.GUIDE_FOLDER).glob("*.md"):
        path.write_text(path.read_text(encoding="utf-8").replace(
            "Source checked: no", "Source checked: yes"), encoding="utf-8", newline="\n")
    into = tmp_path / "main"
    (into / "eda_helper").mkdir(parents=True)
    (into / build_guide.PAGE).write_text(build_guide.guide_page(sources), encoding="utf-8")
    return into


def test_a_fresh_guide_whose_sources_are_all_checked_is_exported(sources: Path,
                                                                 main_tree: Path) -> None:
    export_main.check_guide(sources, main_tree)


def test_a_tree_without_the_guide_is_left_to_the_registry_s_check(sources: Path,
                                                                 tmp_path: Path) -> None:
    export_main.check_guide(sources, tmp_path)


def test_a_guide_holding_an_unchecked_source_is_refused(sources: Path, main_tree: Path) -> None:
    path = sources / "docs/guide/welch-t.md"
    path.write_text(entry_text(source_checked="no"), encoding="utf-8", newline="\n")
    (main_tree / build_guide.PAGE).write_text(build_guide.guide_page(sources),
                                              encoding="utf-8")

    with pytest.raises(export_main.ExportRefused, match="Source checked: no") as refused:
        export_main.check_guide(sources, main_tree)
    assert "guide-welch-t" in str(refused.value)
    assert "guide-the-split" not in str(refused.value)


@pytest.mark.parametrize("changed", ["docs/guide/the-split.md", *build_guide.BUILT_BY])
def test_a_guide_older_than_its_sources_is_refused(sources: Path, main_tree: Path,
                                                   changed: str) -> None:
    with (sources / changed).open("a", encoding="utf-8") as file:
        file.write("One more line.\n")

    with pytest.raises(export_main.ExportRefused, match="older than its sources") as refused:
        export_main.check_guide(sources, main_tree)
    assert "tools/build_guide.py" in str(refused.value)


def test_the_build_of_main_s_tree_refuses_an_unchecked_guide(
        sources: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(toolbox_registry, "FILES", ("__init__.py", "version.txt", "guide.html",
                                                    "guide.py", "page.py", "suite_models.py",
                                                    "graph_menu.py", "rules.json"))
    files = {"eda_helper/__init__.py": '"""A synthetic Toolbox."""\n',
             "eda_helper/version.txt": "EDA Helper 0.1.0\n",
             "eda_helper/guide.html": build_guide.guide_page(sources),
             "docs/main-readme.md": "# EDA Helper\n\nThis is <!-- VERSION -->.\n",
             "CHANGES.md": "# Changes\n", "LICENSE": "MIT No Attribution\n",
             "requirements.txt": "numpy==2.1.3\n",
             ".github/workflows/nightly.yml": "name: nightly\npermissions:\n  contents: read\n"}
    for path, text in files.items():
        (sources / path).parent.mkdir(parents=True, exist_ok=True)
        (sources / path).write_text(text, encoding="utf-8", newline="\n")

    with pytest.raises(export_main.ExportRefused, match="Source checked: no"):
        export_main.build(sources, tmp_path / "main", datetime.datetime(2026, 12, 4, 9, 0),
                          "0" * 40)


def test_the_total_effect_model_entry_words_both_verdicts_by_the_95_percent_interval() -> None:
    # The fix wave's decisions: "consistent with the earlier estimate" in place of "held up",
    # "no measurable change" for a check of the graph, and "clearly away from 0" said as an
    # interval that leaves out 0.
    text = " ".join((ROOT / build_guide.GUIDE_FOLDER / "total-effect-model.md").read_text(
        encoding="utf-8").split())
    assert ("consistent with the earlier estimate where the 95% interval of the difference "
            "(the Confirmation estimate less the earlier one) holds 0") in text
    assert "no measurable change" in text
    assert ("An estimate whose 95% interval leaves out 0 suggests the graph is missing a "
            "path") in text
    for old in ("held up", "hold up", "holding up", "same result", "clearly away"):
        assert old not in text.lower(), old
