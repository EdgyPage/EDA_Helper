"""Place already drawn Graph requests in Topics and link to their finished pages."""

from collections.abc import Collection
from dataclasses import dataclass

from .charts_distributions import Chart
from .graph_menu import guide_entry_of
from .guide import anchor_of
from .notes import note_html
from .page import escaped_text, link_html
from .records import GraphRequest
from .report import figure_preview, register_drawing
from .report_evidence import Evidence, artifact_evidence
from .report_pages import Section, TopicPage
from .report_topics import TOPICS
from .run_file import MODEL_GRAPH_KIND
from .wording import joined_as_list


_SPECIAL_TOPICS = {
    MODEL_GRAPH_KIND: "model_evaluation",
    "calibration": "model_evaluation",
    "effects": "effect_estimation",
    "weekly_line": "temporal_structure",
    "interaction": "interactions",
    "main_effects": "hypothesis_testing",
    "effects_pareto": "hypothesis_testing",
    "half_normal": "diagnostics",
}


@dataclass(frozen=True, kw_only=True)
class GraphGallery:
    sections: dict[str, list[Section]]
    evidence: list[Evidence]
    placements: dict[str, dict[str, tuple[str, str]]]

    def for_topics(self, keys: Collection[str]) -> "GraphGallery":
        """A copy placing each graph only in the Topics `keys`; a graph placed in none of
        them leaves the gallery."""
        placements = {}
        for graph, places in self.placements.items():
            placements[graph] = {topic: place for topic, place in places.items()
                                 if topic in keys}
        return GraphGallery(
            sections={topic: list(found) for topic, found in self.sections.items()
                      if topic in keys},
            evidence=[graph for graph in self.evidence if placements[graph.key]],
            placements=placements)

    def index(self, pages: list[TopicPage]) -> Section:
        """Resolve each placement only after the publisher has split the Topics."""
        files = {}
        for page in pages:
            files.update(dict.fromkeys(page.section_keys, page.filename))
        items = []
        for graph in self.evidence:
            links = []
            for topic, (key, label) in self.placements[graph.key].items():
                if key not in files:
                    raise ValueError(f"No page in the {topic} Topic includes {graph.key}.")
                links.append(link_html(f"{files[key]}#{key}", label))
            items.append(f'<li>{escaped_text(graph.label)} {" · ".join(links)}</li>')
        return Section(key="graph_gallery", heading="Graph gallery",
                       body=f'<ul>{"".join(items)}</ul>')


def _source_of(request: GraphRequest) -> str:
    if request.table:
        return f"the saved table {request.table}"
    if request.kind == MODEL_GRAPH_KIND:
        return "Validation"
    if not request.parts:
        return ""
    return joined_as_list([part.capitalize() for part in request.parts])


def graph_gallery(pairs: list[tuple[GraphRequest, Chart]], *, packet_folder: str,
                  notes: dict[str, str],
                  extra_topics: dict[str, tuple[str, ...]] | None = None) -> GraphGallery:
    """Share one figure body and packet identity across all placements of a request.

    The publisher resolves local guide anchors against the paginated Evidence library.
    """
    if extra_topics is None:
        extra_topics = {}
    sections: dict[str, list[Section]] = {}
    evidence = []
    placements = {}
    drawings = {}
    for request, chart in pairs:
        key = request.artifact_id
        artifact = chart.artifact
        if key != artifact.id:
            raise ValueError("The drawing belongs to a different Graph request. "
                             f"Expected {key} but received {artifact.id}.")
        register_drawing(chart, drawings)
        if key in placements:
            continue
        graph = artifact_evidence(artifact, packet_folder)
        evidence.append(graph)
        body = figure_preview(chart, chart.method, [graph.destination, *graph.companions])
        source = _source_of(request)
        heading = artifact.title
        if source:
            heading += f" ({source})"
            prefix = "Drawn" if request.table else "Rows"
            body += f"<p>{prefix} from {escaped_text(source)}.</p>"
        entry = guide_entry_of(request)
        if entry:
            body += (f'<p>Read {link_html(f"#{anchor_of(entry)}", "how to use the graph")} '
                     "in the guide.</p>")
        body += note_html(key, notes.get(key), noun="graph")
        primary = _SPECIAL_TOPICS.get(request.kind, "eda")
        placements[key] = {}
        for topic in dict.fromkeys((primary, *extra_topics.get(key, ()))):
            if topic not in TOPICS:
                raise ValueError(f"Unknown Topic {topic} for {key}")
            anchor = f"{topic}-{key}"
            question = TOPICS[topic].question
            label = f"{source} — {question}" if source else question
            placements[key][topic] = (anchor, label)
            section = Section(key=anchor, heading=heading, body=body)
            sections.setdefault(topic, []).append(section)
    return GraphGallery(sections=sections, evidence=evidence, placements=placements)
