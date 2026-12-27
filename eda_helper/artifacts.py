"""The one writer of the Data packet, and each Citation resolved to its file there.

Each Artifact is written under its id, which is stable from run to run, so a Citation, which
is an Artifact's id, opens the same file on every run. An id is a lower-case prefix, a colon
and a name, such as `table:revenue-quantiles`. The prefix names a folder of the Data packet
and the name names the file in it, since a file name can't hold a colon. The name is
letters, digits, `-`, `_` and `.`, starting with a letter or a digit.

- **A table** is a CSV file: `table:revenue-quantiles` is `table/revenue-quantiles.csv`.
- **A test result** is a JSON file: `test:welch-revenue-site` is
  `test/welch-revenue-site.json`.
- **A graph** is a standalone SVG file beside the data it draws, a CSV file for a table and
  a JSON file for values: `graph:distance` is `graph/distance.svg` and `graph/distance.csv`.
  The SVG file carries the colour tokens and the CSS the graph's classes name, so it draws as
  it does in the Report. For now, see a graph in its Report: a browser shows its SVG file,
  opened on its own, as text.

`citation_file_of` is the file a Citation opens (a graph's SVG, or the data file of anything
else), and refuses one that doesn't resolve; `unresolved_citations` lists every one that
doesn't; `packet_files_of` is all of an Artifact's files on disk, and `packet_path_of` the
paths a page links them by, as a figure's caption does. `artifact_of` is a later step's one
reader of an earlier step's Artifact, by its id.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path

import pandas as pd

from .records import ArtifactData, StepResult
from .refusals import refuse
from .text import tokens_css

# An Artifact's id: a lower-case prefix, the Data packet's folder for it, a colon, and the
# name of its file.
ARTIFACT_ID = re.compile(r"(?P<prefix>[a-z][a-z0-9-]*):(?P<name>[A-Za-z0-9][A-Za-z0-9_.-]*)")
# The suffixes an Artifact's files may have, in the order a Citation looks for them: a
# graph's SVG first, then a table's CSV, then a test result's JSON.
SUFFIXES = (".svg", ".csv", ".json")
KINDS = ("table", "test result", "graph")
# What the standalone SVG file of a graph starts with: it is an XML file of its own.
XML_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>\n'
SVG_START_TAG = re.compile(r"<svg\b[^>]*>")
# A graph's title and its Source line, its first children where it has them; matches empty
# where it has neither.
SVG_TITLE_AND_DESC = re.compile(r"(?:<title>[^<]*</title>)?(?:<desc>[^<]*</desc>)?")
# The Test ledger's name for a Run plan check: the Run plan writes its warnings under it, and
# the Report's shell lists it among the data checks.
CHECK_METHOD = "Run plan check"


def write_artifact(artifact: ArtifactData, packet_folder: Path, *,
                   graph_css: list[str] | None = None) -> Path:
    """Write `artifact` into the Data packet at `packet_folder`, under its id, and return
    the file a Citation of it opens. The one function that writes an Artifact.

    A table is written as CSV and a test result as JSON. A graph is written as its standalone
    SVG, returned, beside its data; `graph_css` are the CSS pieces of the chart that drew it,
    which its SVG file carries with the colour tokens. Any other file of the same id, left by
    an earlier run, is removed, so the id names one Artifact. An id or a kind that doesn't fit
    is a ValueError: it is a bug in the step that made the Artifact.
    """
    _check_kind_fits_data(artifact)
    stem_in_packet = _file_stem_of(artifact.id)
    if stem_in_packet is None:
        raise ValueError(f"The Artifact id {artifact.id!r} isn't a lower-case prefix, a colon "
                         "and a name of letters, digits, '-', '_' and '.', so it can't name a "
                         "file in the Data packet.")
    stem = packet_folder / stem_in_packet
    svg_text = None
    if artifact.kind == "graph":
        css = []
        if graph_css is not None:
            css = graph_css
        svg_text = standalone_svg_of(artifact.svg, css)
    stem.parent.mkdir(parents=True, exist_ok=True)
    _check_no_case_twin(stem)
    data_file = _write_data(artifact.data, stem)
    # The file a Citation opens: a graph's SVG, or anything else's data file.
    cited_file = data_file
    if svg_text is not None:
        cited_file = _file_of(stem, ".svg")
        cited_file.write_text(svg_text, encoding="utf-8", newline="\n")
    for suffix in SUFFIXES:
        old_file = _file_of(stem, suffix)
        if old_file not in (data_file, cited_file):
            old_file.unlink(missing_ok=True)
    return cited_file


def _check_kind_fits_data(artifact: ArtifactData) -> None:
    """Raise ValueError where `artifact`'s kind doesn't fit its data: a table holds a table,
    a test result holds values, and only a graph, and every graph, has its SVG."""
    if artifact.kind not in KINDS:
        raise ValueError(f"The Artifact {artifact.id} is of kind {artifact.kind!r}, which "
                         f"isn't one of {', '.join(KINDS)}.")
    if artifact.kind == "table" and not isinstance(artifact.data, pd.DataFrame):
        raise ValueError(f"The table {artifact.id} holds values, not a table.")
    if artifact.kind == "test result" and not isinstance(artifact.data, dict):
        raise ValueError(f"The test result {artifact.id} holds a table, not values.")
    if (artifact.kind == "graph") != (artifact.svg is not None):
        raise ValueError(f"The Artifact {artifact.id} is of kind {artifact.kind!r}, so it "
                         "must have an SVG if and only if it is a graph.")


def _file_stem_of(artifact_id: str) -> Path | None:
    """The path, inside the Data packet and without its suffix, of the files of the Artifact
    `artifact_id`, or None for an id that can't name a file."""
    match = ARTIFACT_ID.fullmatch(artifact_id)
    if match is None:
        return None
    return Path(match["prefix"]) / match["name"]


def _file_of(stem: Path, suffix: str) -> Path:
    """The file `stem` names with `suffix` added. Not `Path.with_suffix`, which would replace
    whatever follows a `.` in an Artifact's name, so `table:a.b` and `table:a.c` would write
    one file."""
    return stem.parent / f"{stem.name}{suffix}"


def _write_data(data: pd.DataFrame | dict[str, object], stem: Path) -> Path:
    """Write an Artifact's `data` beside `stem`: a table as CSV, with its index only where
    the index names its rows, and values as JSON. Return the file written."""
    if isinstance(data, pd.DataFrame):
        data_file = _file_of(stem, ".csv")
        keeps_index = not isinstance(data.index, pd.RangeIndex)
        data.to_csv(data_file, index=keeps_index, encoding="utf-8", lineterminator="\n")
        return data_file
    data_file = _file_of(stem, ".json")
    # A test result is the Toolbox's own JSON, so a value JSON can't hold (NaN) is a bug.
    text = json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False)
    data_file.write_text(text, encoding="utf-8", newline="\n")
    return data_file


def _check_no_case_twin(stem: Path) -> None:
    """Refuse to write the files of `stem` beside an Artifact's files whose name differs from
    it only in letter case: a computer that ignores case, as Windows and macOS do, would write
    both Artifacts to one file."""
    for other in stem.parent.iterdir():
        if other.stem != stem.name and other.stem.lower() == stem.name.lower():
            prefix = stem.parent.name
            refuse(f"The Artifacts {prefix}:{other.stem} and {prefix}:{stem.name} differ only "
                   "in letter case, so on a computer that ignores case they would be one file "
                   "in the Data packet. Their names come from what they show, such as two "
                   "columns named Revenue and revenue: rename one of those columns in the data "
                   "so that the two names differ in more than case.")


def artifact_id_of(prefix: str, *parts: str) -> str:
    """An Artifact's id: `prefix`, then each of `parts` that isn't empty as `id_name_of`
    writes it, joined by "-", such as `table:fits-late-distance_km_log` ("ols (full)" is
    `ols-full`). Explore's steps and its Report build their ids with it."""
    return "-".join([prefix, *[id_name_of(part) for part in parts if part]])


def id_name_of(text: str) -> str:
    """`text`, such as a column's or a Clean dataset's name, as an Artifact id's name holds
    it: each run of anything but letters, digits, `_`, `.` and `-` made one `-`, and none at
    either end. "order value (£)" is `order-value`. A text with a letter that isn't one
    of A to Z, such as "π" or "ß", ends in a number made from its letters, so that two such
    names don't share an id. An accented one, such as "é", counts as the letter under its
    accent."""
    name = re.sub(r"[^A-Za-z0-9_.-]+", "-", text)
    if any(letter.isalnum() and not unicodedata.normalize("NFKD", letter)[0].isascii()
           for letter in text):
        # The FNV-1a hash, which the Dashboard works out too.
        number = 2166136261
        for letter in text:
            number = (number ^ ord(letter)) * 16777619 % 2**32
        name = f"{name}-{number:08x}"
    return name.strip("-")


def json_number_of(value: float | None) -> float | None:
    """A number as an Artifact's JSON holds it: None where it is missing or endless (None,
    NaN or an infinity), else a float."""
    if value is None or not math.isfinite(value):
        return None
    return float(value)


def standalone_svg_of(svg: str, css: list[str]) -> str:
    """A graph's `svg`, as drawn for the Report, as a standalone SVG file: an XML declaration,
    then the graph with a `<style>` holding the colour tokens and `css`, the CSS pieces its
    classes name, after its `<title>` and its `<desc>` (its Source line), which stay its first
    children so the file says what it is and where it came from, and the SVG namespace on its
    `<svg>` tag, without which a browser shows the file as text. The namespace is an XML name,
    never fetched. A graph that doesn't start with its `<svg>` tag is a ValueError."""
    start = SVG_START_TAG.match(svg.strip())
    if start is None:
        raise ValueError("A graph's SVG must start with its <svg> tag.")
    style_text = "".join([tokens_css(), *css])
    if "]]>" in style_text:
        raise ValueError("A graph's CSS can't hold ']]>', which would end its <style> early.")
    style = f"<style><![CDATA[{style_text}]]></style>"
    graph = svg.strip()
    start_tag = graph[:start.end()]
    if "xmlns=" not in start_tag:
        start_tag = f'<svg xmlns="http://www.w3.org/2000/svg"{start_tag[len("<svg"):]}'
    named = SVG_TITLE_AND_DESC.match(graph, start.end())
    return f"{XML_DECLARATION}{start_tag}{named.group(0)}{style}{graph[named.end():]}\n"


def packet_path_of(artifact: ArtifactData, packet_folder: str) -> list[str]:
    """The Artifact's files in the Data packet, as a page links them from beside the folder
    `packet_folder`, named as `write_artifact` writes them: a graph's SVG and then its data, a
    table's CSV, a test result's JSON. The one copy of the Data packet's naming rule for a
    page. An id that can't name a file is a ValueError."""
    stem_in_packet = _file_stem_of(artifact.id)
    if stem_in_packet is None:
        raise ValueError(f"The Artifact id {artifact.id!r} can't name a file in the Data "
                         "packet.")
    stem = f"{packet_folder}/{stem_in_packet.as_posix()}"
    data_file = f"{stem}.json"
    if isinstance(artifact.data, pd.DataFrame):
        data_file = f"{stem}.csv"
    if artifact.kind == "graph":
        return [f"{stem}.svg", data_file]
    return [data_file]


def packet_files_of(artifact_id: str, packet_folder: Path) -> list[Path]:
    """The files the Artifact `artifact_id` has in the Data packet at `packet_folder`: a
    graph's SVG, then its data; anything else's one data file. An empty list where the id
    names no Artifact there."""
    stem_in_packet = _file_stem_of(artifact_id)
    if stem_in_packet is None:
        return []
    stem = packet_folder / stem_in_packet
    return [_file_of(stem, suffix) for suffix in SUFFIXES if _file_of(stem, suffix).is_file()]


def citation_file_of(artifact_id: str, packet_folder: Path) -> Path:
    """The file a Citation of `artifact_id` opens in the Data packet at `packet_folder`: a
    graph's SVG, or anything else's data file. A Citation that names no Artifact there is
    refused."""
    files = packet_files_of(artifact_id, packet_folder)
    if not files:
        refuse(f"The Citation {artifact_id} names no Artifact in the Data packet at "
               f"{packet_folder}, so the claim that cites it has nothing behind it. The step "
               "that makes the claim must also return the Artifact it cites.")
    return files[0]


def unresolved_citations(citations: list[str], packet_folder: Path) -> list[str]:
    """Each of `citations` that names no Artifact in the Data packet at `packet_folder`, in
    the order given."""
    return [citation for citation in citations
            if not packet_files_of(citation, packet_folder)]


def artifact_of(result: StepResult, artifact_id: str,
                missing_ok: bool = False) -> ArtifactData | None:
    """The Artifact `artifact_id` of a step's `result`, as a later step reads it. Where the
    step made none: None when `missing_ok`, for an Artifact the step makes only sometimes
    (such as a test of a search too short to search); otherwise a ValueError, a fault in the
    step that should have made it. The one reader of an earlier step's Artifact by its id."""
    for artifact in result.artifacts:
        if artifact.id == artifact_id:
            return artifact
    if missing_ok:
        return None
    raise ValueError(f"No Artifact {artifact_id} in the step's result: a fault in the step "
                     "that should have made it.")
