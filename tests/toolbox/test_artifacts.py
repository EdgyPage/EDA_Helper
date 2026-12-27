"""Artifacts, `eda_helper/artifacts.py`: the one writer of the Data packet, and each Citation
resolved to its file there (v1-16 Q105, v1-18).

Each test writes synthetic Artifacts made here into a Data packet folder in `tmp_path`.
"""

from __future__ import annotations

import csv
import dataclasses
import json
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
import pytest

import offline_policy
from eda_helper import artifacts, page
from eda_helper.records import ArtifactData, StepResult
from eda_helper.refusals import Refused

# The SVG namespace every standalone SVG file carries: an XML name, never fetched.
SVG_NAMESPACE = 'xmlns="http://www.w3.org/2000/svg"'

GRAPH_SVG = ('<svg viewBox="0 0 10 10" role="img" aria-labelledby="cap-graph-distance">'
             '<rect class="bar" x="1" y="1" width="2" height="8"><title>8 orders</title>'
             '</rect></svg>')


def a_table() -> ArtifactData:
    """A table of quantiles, by a plain row number."""
    data = pd.DataFrame({"quantile": [0.05, 0.5, 0.95], "revenue": [12.5, 40.0, 118.25]})
    return ArtifactData(id="table:revenue-quantiles", kind="table", title="Revenue quantiles",
                        caption="p5, median and p95.", n=1200, data=data)


def a_test_result() -> ArtifactData:
    """A Welch's t-test result."""
    data = {"statistic": 2.5, "df": 41.3, "p_value": 0.0164, "interval": (1.2, 9.8),
            "groups": ["north", "south"]}
    return ArtifactData(id="test:welch-revenue-site", kind="test result",
                        title="Revenue by site", caption="Welch's t.", n=80, data=data)


def a_graph(data: pd.DataFrame | dict[str, object] | None = None) -> ArtifactData:
    """A histogram of distance, with its counts as its data."""
    if data is None:
        data = pd.DataFrame({"left edge": [0.0, 0.25], "count": [8, 3]})
    return ArtifactData(id="graph:distance", kind="graph", title="Distance",
                        caption="Bins of 0.25 km.", n=11, data=data, svg=GRAPH_SVG)


def rows_of(csv_file: Path) -> list[list[str]]:
    """Each row of a CSV file, as text."""
    with csv_file.open(encoding="utf-8", newline="") as opened:
        return list(csv.reader(opened))


# --- One file per Artifact, under its id ------------------------------------------------------


def test_a_table_is_a_csv_file_under_its_id(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_table(), tmp_path)
    assert written == tmp_path / "table" / "revenue-quantiles.csv"
    assert rows_of(written) == [["quantile", "revenue"], ["0.05", "12.5"], ["0.5", "40.0"],
                                ["0.95", "118.25"]]


def test_a_table_keeps_an_index_that_names_its_rows(tmp_path: Path) -> None:
    table = a_table()
    index = pd.Index(["p5", "median", "p95"], name="quantile name")
    table = dataclasses.replace(table, data=table.data.set_index(index))
    written = artifacts.write_artifact(table, tmp_path)
    assert rows_of(written)[:2] == [["quantile name", "quantile", "revenue"],
                                    ["p5", "0.05", "12.5"]]


def test_a_csv_file_ends_its_lines_the_same_way_on_every_computer(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_table(), tmp_path)
    assert b"\r" not in written.read_bytes()


def test_a_test_result_is_a_json_file_under_its_id(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_test_result(), tmp_path)
    assert written == tmp_path / "test" / "welch-revenue-site.json"
    assert json.loads(written.read_text(encoding="utf-8")) == {
        "statistic": 2.5, "df": 41.3, "p_value": 0.0164, "interval": [1.2, 9.8],
        "groups": ["north", "south"]}


def test_a_test_result_s_json_is_written_the_toolbox_s_one_way(tmp_path: Path) -> None:
    # Indented one space, each character as it is: the way every JSON file is written.
    result = a_test_result()
    result = dataclasses.replace(result, data={"groups": ["café", "north"], "p_value": 0.5})
    text = artifacts.write_artifact(result, tmp_path).read_text(encoding="utf-8")
    assert text == '{\n "groups": [\n  "café",\n  "north"\n ],\n "p_value": 0.5\n}'


def test_a_test_result_that_isn_t_json_is_a_bug(tmp_path: Path) -> None:
    result = a_test_result()
    result = dataclasses.replace(result, data={"p_value": float("nan")})
    with pytest.raises(ValueError):
        artifacts.write_artifact(result, tmp_path)


def test_a_graph_is_its_standalone_svg_beside_its_csv_data(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_graph(), tmp_path)
    assert written == tmp_path / "graph" / "distance.svg"
    assert rows_of(tmp_path / "graph" / "distance.csv") == [
        ["left edge", "count"], ["0.0", "8"], ["0.25", "3"]]


def test_a_graph_drawn_from_values_has_its_data_as_json(tmp_path: Path) -> None:
    artifacts.write_artifact(a_graph({"median": 4.0, "p95": 9.5}), tmp_path)
    saved = (tmp_path / "graph" / "distance.json").read_text(encoding="utf-8")
    assert json.loads(saved) == {"median": 4.0, "p95": 9.5}


def test_a_standalone_svg_holds_the_graph_and_the_colours_it_names(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_graph(), tmp_path,
                                       graph_css=[".bar{fill:var(--series-1)}"])
    text = written.read_text(encoding="utf-8")
    assert text.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<svg ')
    assert page.tokens_css() in text
    assert ".bar{fill:var(--series-1)}" in text
    assert '<rect class="bar" x="1" y="1" width="2" height="8"><title>8 orders</title>' in text
    assert text.endswith("</svg>\n")


def test_a_standalone_svg_keeps_its_title_and_source_line_first(tmp_path: Path) -> None:
    source = "Source: run-explore-orders-2; data: clean-orders-3; Artifact graph:distance."
    titled = GRAPH_SVG.replace(
        'aria-labelledby="cap-graph-distance">',
        f'aria-labelledby="cap-graph-distance"><title>Rows by distance</title>'
        f"<desc>{source}</desc>", 1)
    graph = dataclasses.replace(a_graph(), svg=titled)
    text = artifacts.write_artifact(graph, tmp_path).read_text(encoding="utf-8")
    tree = ElementTree.fromstring(text.split("\n", 1)[1])
    children = [element.tag.rsplit("}", 1)[-1] for element in tree]
    assert children[:3] == ["title", "desc", "style"]
    assert tree[1].text == source


def test_a_standalone_svg_carries_the_svg_namespace_once(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_graph(), tmp_path)
    text = written.read_text(encoding="utf-8")
    assert text.count(SVG_NAMESPACE) == 1
    assert text.split("\n")[1].startswith("<svg " + SVG_NAMESPACE)


def test_a_standalone_svg_loads_nothing_from_outside_itself(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_graph(), tmp_path,
                                       graph_css=[".bar{fill:var(--series-1)}"])
    text = written.read_text(encoding="utf-8")
    # The namespace is an XML name, never fetched: everything else is checked.
    assert offline_policy.external_references(text.replace(SVG_NAMESPACE, "")) == []


def test_a_graph_that_doesn_t_start_with_its_svg_tag_is_a_bug(tmp_path: Path) -> None:
    graph = a_graph()
    graph = dataclasses.replace(graph, svg="<div>" + GRAPH_SVG + "</div>")
    with pytest.raises(ValueError, match="<svg"):
        artifacts.write_artifact(graph, tmp_path)


@pytest.mark.parametrize(("kind", "data", "svg"), [
    ("graph", pd.DataFrame({"a": [1]}), None),
    ("table", {"a": 1}, None),
    ("test result", pd.DataFrame({"a": [1]}), None),
    ("table", pd.DataFrame({"a": [1]}), GRAPH_SVG),
    ("chart", pd.DataFrame({"a": [1]}), None),
])
def test_an_artifact_whose_kind_doesn_t_fit_its_data_is_a_bug(
        tmp_path: Path, kind: str, data: pd.DataFrame | dict[str, object],
        svg: str | None) -> None:
    artifact = ArtifactData(id="table:a", kind=kind, title="A", caption="", n=1, data=data,
                            svg=svg)
    with pytest.raises(ValueError):
        artifacts.write_artifact(artifact, tmp_path)


# --- Stable ids -------------------------------------------------------------------------------


def test_an_id_names_the_same_file_and_bytes_on_a_re_run(tmp_path: Path) -> None:
    first = artifacts.write_artifact(a_graph(), tmp_path / "run")
    first_bytes = (first.read_bytes(), first.with_suffix(".csv").read_bytes())
    again = artifacts.write_artifact(a_graph(), tmp_path / "run")
    elsewhere = artifacts.write_artifact(a_graph(), tmp_path / "another run")
    assert again == first
    assert (again.read_bytes(), again.with_suffix(".csv").read_bytes()) == first_bytes
    assert elsewhere.relative_to(tmp_path / "another run") == first.relative_to(
        tmp_path / "run")


def test_a_re_run_that_changes_an_artifact_s_kind_leaves_only_its_new_file(
        tmp_path: Path) -> None:
    artifacts.write_artifact(a_graph(), tmp_path)
    table = a_table()
    table = dataclasses.replace(table, id="graph:distance")
    artifacts.write_artifact(table, tmp_path)
    assert sorted(path.name for path in (tmp_path / "graph").iterdir()) == ["distance.csv"]
    assert artifacts.packet_files_of("graph:distance", tmp_path) == [
        tmp_path / "graph" / "distance.csv"]


@pytest.mark.parametrize("artifact_id", [
    "distance", "graph:", ":distance", "graph:a/b", "graph:a\\b", "graph:..", "graph:.hidden",
    "graph:two words", "graph:a:b", "Graph:distance", "graph:dist?x",
])
def test_an_id_that_can_t_be_a_file_name_is_a_bug(tmp_path: Path, artifact_id: str) -> None:
    graph = a_graph()
    graph = dataclasses.replace(graph, id=artifact_id)
    with pytest.raises(ValueError, match="id"):
        artifacts.write_artifact(graph, tmp_path)


def test_two_ids_that_differ_after_a_dot_write_two_files(tmp_path: Path) -> None:
    first = a_table()
    first = dataclasses.replace(first, id="table:revenue.by-site")
    second = a_table()
    second = dataclasses.replace(second, id="table:revenue.by-week")
    artifacts.write_artifact(first, tmp_path)
    artifacts.write_artifact(second, tmp_path)
    assert sorted(path.name for path in (tmp_path / "table").iterdir()) == [
        "revenue.by-site.csv", "revenue.by-week.csv"]
    assert artifacts.citation_file_of("table:revenue.by-site", tmp_path) == (
        tmp_path / "table" / "revenue.by-site.csv")
    assert artifacts.packet_path_of(first, "packet") == ["packet/table/revenue.by-site.csv"]


def test_an_id_name_keeps_letters_digits_and_the_three_marks() -> None:
    assert artifacts.id_name_of("order value (£)") == "order-value"
    assert artifacts.id_name_of("clean-orders-3/site.name") == "clean-orders-3-site.name"


def test_names_with_letters_beyond_a_to_z_have_an_id_each() -> None:
    names = ["名前", "π²", "温度A", "湿度A", "Maße", "Ma-e", "Łód", "Ød"]
    assert len({artifacts.id_name_of(name) for name in names}) == len(names)
    assert artifacts.id_name_of("π") == "450cc1df" and artifacts.id_name_of("l'été") == "l-t"


@pytest.mark.parametrize(("value", "expected"), [
    (2.5, 2.5), (3, 3.0), (None, None), (float("nan"), None), (float("inf"), None)])
def test_a_json_number_is_none_where_it_is_missing_or_endless(
        value: float | None, expected: float | None) -> None:
    assert artifacts.json_number_of(value) == expected


def test_two_ids_that_differ_only_in_letter_case_are_refused(tmp_path: Path) -> None:
    artifacts.write_artifact(a_graph(), tmp_path)
    twin = a_graph()
    twin = dataclasses.replace(twin, id="graph:Distance")
    with pytest.raises(Refused, match="graph:Distance"):
        artifacts.write_artifact(twin, tmp_path)


def test_a_packet_file_s_path_is_one_a_page_can_link(tmp_path: Path) -> None:
    written = artifacts.write_artifact(a_graph(), tmp_path / "packet")
    link = written.relative_to(tmp_path).as_posix()
    assert page.packet_href(link) == "packet/graph/distance.svg"


# --- Citations --------------------------------------------------------------------------------


def test_a_citation_resolves_to_its_artifact_s_file(tmp_path: Path) -> None:
    artifacts.write_artifact(a_table(), tmp_path)
    artifacts.write_artifact(a_graph(), tmp_path)
    assert artifacts.citation_file_of("table:revenue-quantiles", tmp_path) == (
        tmp_path / "table" / "revenue-quantiles.csv")
    assert artifacts.citation_file_of("graph:distance", tmp_path) == (
        tmp_path / "graph" / "distance.svg")


def test_a_graph_s_packet_files_are_its_svg_then_its_data(tmp_path: Path) -> None:
    artifacts.write_artifact(a_graph(), tmp_path)
    assert artifacts.packet_files_of("graph:distance", tmp_path) == [
        tmp_path / "graph" / "distance.svg", tmp_path / "graph" / "distance.csv"]


def test_a_citation_that_doesn_t_resolve_is_refused(tmp_path: Path) -> None:
    artifacts.write_artifact(a_table(), tmp_path)
    with pytest.raises(Refused, match="graph:missing"):
        artifacts.citation_file_of("graph:missing", tmp_path)


def test_every_citation_that_doesn_t_resolve_is_listed(tmp_path: Path) -> None:
    artifacts.write_artifact(a_table(), tmp_path)
    artifacts.write_artifact(a_graph(), tmp_path)
    citations = ["graph:distance", "graph:missing", "table:revenue-quantiles", "no id",
                 "graph:../table/revenue-quantiles"]
    assert artifacts.unresolved_citations(citations, tmp_path) == [
        "graph:missing", "no id", "graph:../table/revenue-quantiles"]


def test_a_page_links_an_artifact_s_files_by_the_packet_s_naming_rule() -> None:
    assert artifacts.packet_path_of(a_graph(), "packet") == ["packet/graph/distance.svg",
                                                             "packet/graph/distance.csv"]
    assert artifacts.packet_path_of(a_table(), "packet") == [
        "packet/table/revenue-quantiles.csv"]
    assert artifacts.packet_path_of(a_test_result(), "packet") == [
        "packet/test/welch-revenue-site.json"]
    nameless = a_table()
    nameless = dataclasses.replace(nameless, id="Not An Id")
    with pytest.raises(ValueError, match="can't name a file"):
        artifacts.packet_path_of(nameless, "packet")


def test_an_earlier_step_s_artifact_is_found_by_its_id_and_a_missing_one_is_a_fault() -> None:
    table = a_table()
    result = StepResult(artifacts=[table])
    assert artifacts.artifact_of(result, table.id) is table
    assert artifacts.artifact_of(result, "table:missing", missing_ok=True) is None
    with pytest.raises(ValueError, match="No Artifact table:missing"):
        artifacts.artifact_of(result, "table:missing")


def test_a_run_plan_check_has_one_name_in_the_test_ledger() -> None:
    # The Run plan writes its warnings to the Test ledger under this name, and the Report's
    # shell lists it among the data checks by it.
    assert artifacts.CHECK_METHOD == "Run plan check"
