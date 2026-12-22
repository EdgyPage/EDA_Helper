"""Report figures and tables, their Source lines and the drawings for Graph requests."""

from __future__ import annotations

from dataclasses import replace
from time import perf_counter

import numpy as np
import pandas as pd

from . import page
from .artifacts import packet_path_of
from .cache import read_column_index
from .charts_distributions import Chart, DrawnFor, level_counts_chart_of_counts
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, open_clean_dataset, rows_in_parts
from .graph_menu import (
    REQUEST_ID_TABLE_PREFIX, columns_of, datasets_requests_read, graph_chart, request_of,
)
from .paths import PACKET_FOLDER
from .records import ArtifactData, GRAPH_REQUEST, GraphRequest, StepInputs
from .refusals import Refused, refuse
from .report import ReportLinks
from .rules import sentence_of
from .run_file import MODEL_GRAPH_KIND, MOST_GRAPHS, refuse_beyond_training
from .suite_tests import STANDARD_TESTS, TESTS, ledger_id_of, ledger_note_of
from .text import number_text
from .wording import count_of, joined_as_list

# The seed of whatever a requested graph samples, such as a hexbin's dots, so a Report built
# again draws the same.
REQUEST_SEED = 0
# The words before the list of Graph requests the Report couldn't draw, each with why.
NOT_DRAWN_HEADING = "Not drawn, and why"
# The runner supplies the saved fitting evidence for one requested curve at a time.
MODEL_CURVE_SECTION = "load_model_curve"
# A table with more rows than this is shown collapsed, never cut.
LONG_TABLE_ROWS = 30
TEST_TITLES = {row.name: row.title for row in [*TESTS, *STANDARD_TESTS]}


def source_sentence(read: str, source_id: str) -> str:
    """A graph's caption's sentence on the step Artifact it was `read` from ("Drawn",
    "Counted", "Bins"): its id, and where its file is among the figure's Data packet links,
    after the graph's own."""
    return f"{read} from {source_id}, its file listed after the graph's own under Data packet."


def drawn_from(links: ReportLinks, source_id: str, *,
               ledger_ids: list[str] | None = None) -> DrawnFor:
    """What a graph drawn from the step Artifact `source_id` is drawn for: this run, the data
    it read, its Targets' units, the step that made `source_id` and the run's confidence
    level. An id no step made is a
    ValueError, a bug in the Report that asked. `ledger_ids` names the tests whose claims
    are drawn, where the figure has any."""
    if source_id not in links.made_by:
        raise ValueError(f"No step made the Artifact {source_id}, so no Source line can name "
                         "the step a graph of it was drawn by.")
    if ledger_ids is None:
        ledger_ids = []
    return DrawnFor(run=links.run, datasets=links.datasets, made_by=links.made_by[source_id],
                    units=links.units, level=links.level,
                    tests=_source_tests_of(links, ledger_ids))


def _source_tests_of(links: ReportLinks, ledger_ids: list[str]) -> tuple[tuple[str, str], ...]:
    """The test names and Test ledger IDs named on a graph's Source line."""
    methods = ((links.ledger[row].method, row) for row in dict.fromkeys(ledger_ids)
               if row in links.ledger)
    return tuple((TEST_TITLES.get(method, method), row) for method, row in methods)


def effect_ledger_id_of(row: dict[str, object], table_id: str,
                        links: ReportLinks) -> str | None:
    """Find the tested Claim's ledger row for an Effects table row, including older notes."""
    if row.get("note") or not row.get("reaches_target", True):
        return None
    fields = [str(row[key]) for key in ("graph", "node", "exposure", "segment")]
    ledger_id = ledger_id_of(table_id, ledger_note_of(*fields))
    if ledger_id in links.ledger:
        return ledger_id
    # Older Checkpoints can have the same fields joined without quoting.
    older_id = ledger_id_of(table_id, ", ".join(fields))
    if older_id in links.ledger:
        return older_id
    return None


# --- Figures and tables -----------------------------------------------------------------------


def add_figure(chart: Chart, links: ReportLinks, *, sources: list[ArtifactData] | None = None,
               caption: str = "", method: str = "") -> str:
    """Add a graph the Report drew to `links.drawn`, and return it as a figure: the graph,
    its caption with its id, n, method and Data packet files (its own SVG and data, then those
    of `sources`, the step Artifacts it was drawn from), and the data it draws in a closed
    section (`page.figure`).

    `caption` and `method`, where given, replace the chart's own. The chart is kept in
    `links.drawn`, so the runner writes its files into the Data packet; a second graph of a
    different drawing under the same id is a ValueError, as its files would be one. So is a
    chart with no Source line, or with two series or more and no legend: a graph can't be
    shown without them."""
    artifact = chart.artifact
    if caption != "":
        artifact = replace(artifact, caption=" ".join(caption.split()))
        chart = replace(chart, artifact=artifact)
    if method == "":
        method = chart.method
    register_drawing(chart, links.drawn)
    files = packet_path_of(artifact, PACKET_FOLDER)
    if sources is not None:
        for source in sources:
            files += packet_path_of(source, PACKET_FOLDER)
    return figure_preview(chart, method, files)


def figure_drawn_from(chart: Chart, source: ArtifactData, links: ReportLinks) -> str:
    """A graph the Report drew from the step's table Artifact `source`, as a figure
    (`add_figure`) whose caption says so, linking the graph's own files and then
    that table's file in the Data packet."""
    caption = f"{chart.artifact.caption} {source_sentence('Drawn', source.id)}"
    return add_figure(chart, links, sources=[source], caption=caption)


def counts_figure(links: ReportLinks, counts: list[int], levels: list[str],
                  column: str, graph: str, source: ArtifactData, *, counted: str,
                  title: str = "", ordered: bool = False) -> str:
    """The rows at each of `levels`, `counts` of them counted from the Artifact `source`,
    drawn as bars under the id `graph`, `column` up their side and the graph titled `title`
    (else "Rows by `column`"), as a figure whose caption is `counted`, saying what each bar
    counts, and where the counts were read, linking the graph's own files and then
    `source`'s file in the Data packet."""
    chart = level_counts_chart_of_counts(
        counts, levels, 0, column, graph, drawn_for=drawn_from(links, source.id),
        ordered=ordered, title=title)
    caption = f"{counted} {source_sentence('Counted', source.id)}"
    return add_figure(chart, links, sources=[source], caption=caption)


def figure_preview(chart: Chart, method: str, files: list[str]) -> str:
    """Show the inline drawing where supplied, keeping the full graph in the packet, and the
    data it draws: its own table, or, where it made none, its Artifact's data's."""
    artifact = chart.artifact
    inline = artifact if chart.inline_svg is None else replace(artifact, svg=chart.inline_svg)
    table = chart.data_table
    if not table:
        table = page.data_table(artifact.data)
    return page.figure(inline, page.escaped_text(method), files, table, chart.source_line)


def register_drawing(chart: Chart, drawn: dict[str, Chart]) -> None:
    """Record a drawing in `drawn` for the Data packet, checking that it has a Source line,
    a legend where it needs one, and a graph id no different drawing uses."""
    artifact = chart.artifact
    if chart.source_line.strip() == "":
        raise ValueError(f"The graph {artifact.id} has no Source line: build it with "
                         "charts_distributions.source_line_of.")
    if len(chart.series) >= 2 and not chart.legend:
        raise ValueError(f"The graph {artifact.id} draws {len(chart.series)} series and "
                         "has no legend to name them.")
    earlier = drawn.get(artifact.id)
    if earlier is not None and earlier.artifact.svg != artifact.svg:
        raise ValueError(f"The Report drew two different graphs under the id {artifact.id}, "
                         "so one would overwrite the other's files in the Data packet.")
    drawn[artifact.id] = chart


def artifact_table_html(artifact: ArtifactData) -> str:
    """A table Artifact as the page shows it: its id, title, caption, n and Data packet file,
    then every row of its table, text escaped and numbers right-aligned."""
    data_file = packet_path_of(artifact, PACKET_FOLDER)[0]
    table = page.data_table(artifact.data, p_value_columns=page.P_VALUE_COLUMNS)
    return (f'<div class="artifact-table numbers"><p><b>{page.escaped_text(artifact.id)}</b> '
            f"{page.escaped_text(artifact.title)}. {page.escaped_text(artifact.caption)} "
            f'<span class="n">n = {number_text(artifact.n)}</span>. '
            f"Data packet: {page.packet_link(data_file)}</p>"
            f'<div class="table-scroll">{table}</div></div>')


def table_or_collapsed_html(artifact: ArtifactData) -> str:
    """A table Artifact as the page shows it: whole, or collapsed where it is long (never
    cut)."""
    rows = len(artifact.data)
    if rows > LONG_TABLE_ROWS:
        return page.collapsed(f"{artifact.title}: {count_of(rows, 'table row')}, open to read",
                              artifact_table_html(artifact))
    return artifact_table_html(artifact)


def collapsed_table(artifact: ArtifactData) -> str:
    """A table Artifact behind a line that opens it."""
    return page.collapsed(f"{artifact.title}: open to read", artifact_table_html(artifact))


def chart_notes_of(table: pd.DataFrame) -> tuple[int, list[str]]:
    """A control chart's rows left out for having no value, and its notes, as a step's
    control chart table keeps them in its first row (`rows_missing`, `notes`), for drawing
    the chart again from the table."""
    notes = [str(note) for note in table["notes"].iloc[:1] if str(note)]
    return int(table["rows_missing"].iloc[0]), notes


# --- Graph requests --------------------------------------------------------------------------


def requested_graphs(inputs: StepInputs, links: ReportLinks
                     ) -> tuple[tuple[tuple[GraphRequest, Chart], ...], str, float]:
    """Return unique drawings, notices and elapsed seconds for processing requests."""
    started = perf_counter()
    requests: dict[str, GraphRequest] = {}
    not_drawn: list[tuple[str, str]] = []
    for number, item in enumerate(inputs.run_file.get("graphs", []), start=1):
        label = f"graphs item {number}"
        try:
            request = request_of(item, label=label)
        except Refused as refused:
            not_drawn.append((label, str(refused)))
            continue
        requests.setdefault(request.artifact_id, request)
    drawn_for = DrawnFor(run=links.run, datasets=links.datasets, made_by=GRAPH_REQUEST,
                         units=links.units, level=links.level)
    ordered = list(requests.values())
    pairs = []
    for request in ordered[:MOST_GRAPHS]:
        try:
            chart = _requested_chart(request, inputs, links, drawn_for)
        except Refused as refused:
            not_drawn.append((request.artifact_id, str(refused)))
            continue
        pairs.append((request, chart))
    past = _past_limit_html(ordered[MOST_GRAPHS:])
    return tuple(pairs), f"{past}{_not_drawn_html(not_drawn)}", perf_counter() - started


def _requested_chart(request: GraphRequest, inputs: StepInputs, links: ReportLinks,
                     drawn_for: DrawnFor) -> Chart:
    """The graph `request` asks for, drawn from the run table it names or the columns it
    names; refused where it can't be drawn."""
    refuse_beyond_training(inputs.run_file, request.kind, request.parts)
    if request.kind == MODEL_GRAPH_KIND:
        load = inputs.run_file.get(MODEL_CURVE_SECTION)
        if not callable(load):
            refuse("A model curve needs a saved model from this run.")
        return graph_chart(request, load(request), drawn_for=drawn_for, seed=REQUEST_SEED)
    if request.table:
        table = _run_table_of(request, links)
        if request.kind == "effects" and "segment" in table:
            # The graph uses the last row for each exposure under each graph.
            drawn = table.drop_duplicates(["graph", "node", "exposure"], keep="last")
            drawn_ids = [effect_ledger_id_of(row, request.table, links)
                         for row in drawn.to_dict("records")]
            ledger_ids = [ledger_id for ledger_id in drawn_ids if ledger_id is not None]
            drawn_for = replace(drawn_for, tests=_source_tests_of(links, ledger_ids))
        return graph_chart(request, table, drawn_for=drawn_for, seed=REQUEST_SEED)
    return graph_chart(request, _request_columns(request, inputs), drawn_for=drawn_for,
                       seed=REQUEST_SEED)


def _run_table_of(request: GraphRequest, links: ReportLinks) -> pd.DataFrame:
    """The Data packet table `request` draws from, refused where no step of the run made it."""
    table = links.artifacts.get(str(request.table))
    if table is None or not isinstance(table.data, pd.DataFrame):
        tables = [artifact_id for artifact_id, artifact in links.artifacts.items()
                  if artifact_id.startswith(REQUEST_ID_TABLE_PREFIX)
                  and isinstance(artifact.data, pd.DataFrame)]
        tables_text = "none"
        if tables:
            tables_text = joined_as_list(tables)
        refuse(f"The Graph request {request.artifact_id} draws from {request.table}, but this "
               f"run wrote no such table. Its tables are: {tables_text}.")
    return table.data


def _request_columns(request: GraphRequest, inputs: StepInputs) -> dict[str, pd.Series]:
    """The columns `request` names, read from the first Clean dataset the Run file names and
    its Derived sets, at the versions the run read, on only the rows of the parts it names.
    Only those columns and Split metadata are opened; a column none of them holds is
    refused, naming the columns they do."""
    dataset_names = datasets_requests_read(inputs.run_file)
    if inputs.study_folder is None or not dataset_names:
        refuse(f"The Graph request {request.artifact_id} draws columns of a Clean dataset, but "
               "the Run file's inputs name none.")
    folders = [inputs.study_folder / str(name) for name in dataset_names]
    named = columns_of(request)
    opened_columns: dict[str, pd.Series] = {}
    for folder in folders:
        wanted = [column for column in named if column not in opened_columns]
        opened_columns.update(open_clean_dataset(folder, wanted))
    missing = [column for column in named if column not in opened_columns]
    if missing:
        held_names = []
        for folder in folders:
            held_names += [str(entry["name"]) for entry in read_column_index(folder)["columns"]]
        read_from = f"of {joined_as_list([str(name) for name in dataset_names])}"
        refuse(sentence_of("graph_menu", "no_column", column=missing[0], read_from=read_from,
                           columns=", ".join(held_names)))
    if "analysis" in inputs.run_file:
        split = open_clean_dataset(folders[0], [PART_COLUMN, LEFT_OUT_COLUMN])
        keep = rows_in_parts(split, request.parts)
    else:
        part = open_clean_dataset(folders[0], [PART_COLUMN])[PART_COLUMN]
        keep = part.isin(request.parts).to_numpy()
    positions = np.flatnonzero(keep)
    return {column: series.iloc[positions].reset_index(drop=True)
            for column, series in opened_columns.items()}


def _past_limit_html(excess: list[GraphRequest]) -> str:
    """List requests beyond the Report's drawing limit."""
    if not excess:
        return ""
    listed = "".join(f"<li><b>{page.escaped_text(request.artifact_id)}</b></li>"
                     for request in excess)
    return (f"<p>A Report draws only the first {number_text(MOST_GRAPHS)} Graph requests. "
            f"Not drawn: the {count_of(len(excess), 'request')} after them, listed "
            f"here.</p><ul>{listed}</ul>")


def _not_drawn_html(not_drawn: list[tuple[str, str]]) -> str:
    """The list of the Graph requests the Report couldn't draw, each its id (or its place in
    the list) with why, after a line saying how to fix them without running a step; none
    where every request was drawn."""
    if not not_drawn:
        return ""
    listed = "".join(f"<li><b>{page.escaped_text(name)}</b> {page.escaped_text(why)}</li>"
                     for name, why in not_drawn)
    return (f'<p class="notice">{NOT_DRAWN_HEADING}: '
            f"{count_of(len(not_drawn), 'Graph request')}. The rest of this Report stands. Fix "
            "each in the Run file's graphs and run go() again: the Report is rebuilt with no "
            f"step run.</p><ul>{listed}</ul>")
