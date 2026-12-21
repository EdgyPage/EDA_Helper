"""The features part of the *Models* in explore's Report: the features the models step made,
with their recipes, and its feature Proposals; and the *Text* part after it: the words of
each free-text Predictor that set a yes/no Target's levels apart; and the *Locations* part
after that: each location's Training rows in hexagons, by rows and by the Target's mean, the
Target by distance to the nearest site, and the warning where Validation sits on Training's
places.
"""

from __future__ import annotations

from . import page, report
from .report_figures import drawn_from
from .report_results import decision_of
from .report_statements import proposal_html
from .artifacts import artifact_id_of
from .charts_place import hexbin_chart, target_by_distance_chart
from .features import FEATURE_CATALOG
from .records import StepInputs
from .report_explore_shared import (
    MODELS, _available_guide_links, _figure_drawn_from, _guide_links, _table_html,
)
from .steps_explore import MODELS_PROFILE
from .steps_explore_features import (
    FEATURE_PROPOSAL_PREFIX, FEATURE_TABLE, PLACE_HEXAGONS, PLACES, TARGET_BY_DISTANCE,
    TOP_TERMS,
)

TOP_TERMS_ENTRY = "top-terms"
# The Statistics guide's entries the Locations part links.
LOCATION_ENTRIES = ("hexbin", "haversine-distance", "nearest-site", "grid-cell",
                    "location-clusters")


def _features_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Show the feature settings and each matching Proposal and Decision."""
    made = links.artifacts.get(artifact_id_of(FEATURE_TABLE, target))
    shown = []
    used = set()
    if made is not None:
        saved = artifact_id_of(MODELS_PROFILE, target)
        shown.append("<p>The Model cards name the features each fit reads. The feature table "
                     "summarizes the settings and the rules that limit which rows they use. "
                     "The models profile gives the exact fitted values. "
                     f"{report.citation_chips([made.id, saved], links)}</p>")
        used.update(made.data["feature"])
    for proposal in inputs.earlier[MODELS].proposals:
        if proposal.id.startswith(f"{FEATURE_PROPOSAL_PREFIX}{target}:"):
            shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                       links))
            used.add(proposal.change["feature"])
    warning_prefix = f"{artifact_id_of('test:feature-warning', target)}-"
    for key, artifact in links.artifacts.items():
        if key.startswith(warning_prefix):
            warning = page.escaped_text(artifact.data["warning"])
            shown.append(f'<p class="warning">{warning}</p>')
    possible = [entry.guide_entry for entry in FEATURE_CATALOG if entry.name in used]
    guides = tuple(dict.fromkeys(entry for entry in possible if entry in links.guide_titles))
    if guides:
        shown.append(f"<p>{_guide_links(guides, links)}</p>")
    return shown


def _text_html(links: report.ReportLinks, target: str) -> str:
    """Each free-text Predictor's top terms for the yes/no Target `target`, with the table they
    came from; empty where the models step found none."""
    prefix = f"{artifact_id_of(TOP_TERMS, target)}-"
    shown = []
    for key, artifact in links.artifacts.items():
        if key.startswith(prefix):
            shown.append(f"<p>{page.escaped_text(artifact.caption)} "
                         f"{report.citation_chips([artifact.id], links)}</p>")
            shown.append(_table_html(artifact))
    if shown and TOP_TERMS_ENTRY in links.guide_titles:
        shown.append(f"<p>{_guide_links((TOP_TERMS_ENTRY,), links)}</p>")
    return "\n".join(shown)


def _locations_html(links: report.ReportLinks, target: str) -> str:
    """Each location's views for the Target `target`, drawn from the models step's tables:
    its Training rows in hexagons, by rows and, where the Target is a measure or a yes/no, by
    its mean; the Target by distance to the nearest site, where the Study has sites; and the
    warning where Validation's rows sit on Training's places. Empty where no location was
    read."""
    prefix = f"{artifact_id_of(PLACES, target)}-"
    shown = []
    for key, place in links.artifacts.items():
        if not key.startswith(prefix):
            continue
        name = str(place.data["location"])
        shown.append(f"<p>{page.escaped_text(place.caption)} "
                     f"{report.citation_chips([place.id], links)}</p>")
        hexagons = links.artifacts[artifact_id_of(PLACE_HEXAGONS, target, name)]
        coloured = [("rows", None)]
        if hexagons.data["target_mean"].notna().any():
            coloured.append(("mean", target))
        for colour, by_target in coloured:
            chart = hexbin_chart(hexagons.data, str(place.data["latitude"]),
                                 str(place.data["longitude"]),
                                 artifact_id_of("graph:place-hexagons", target, name, colour),
                                 target=by_target,
                                 drawn_for=drawn_from(links, hexagons.id))
            shown.append(_figure_drawn_from(chart, hexagons, links))
        by_distance = links.artifacts.get(artifact_id_of(TARGET_BY_DISTANCE, target, name))
        if by_distance is not None:
            chart = target_by_distance_chart(
                by_distance.data, target, by_distance.id.replace("table:", "graph:", 1),
                drawn_for=drawn_from(links, by_distance.id))
            shown.append(_figure_drawn_from(chart, by_distance, links))
        if place.data["warning"]:
            shown.append(f'<p class="warning">{page.escaped_text(place.data["warning"])}</p>')
    guides = _available_guide_links(LOCATION_ENTRIES, links)
    if shown and guides:
        shown.append(f"<p>{guides}</p>")
    return "\n".join(shown)
