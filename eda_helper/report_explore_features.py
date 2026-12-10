"""The features part of the *Models* in explore's Report: the features the models step made,
with their recipes, and its feature Proposals; and the *Text* part after it: the words of
each free-text Predictor that set a yes/no Target's levels apart.
"""

from __future__ import annotations

from . import page, report
from .artifacts import artifact_id_of
from .features import FEATURE_CATALOG
from .records import StepInputs
from .report_explore_shared import MODELS, _guide_links, _table_html
from .steps_explore import MODELS_PROFILE
from .steps_explore_features import FEATURE_PROPOSAL_PREFIX, FEATURE_TABLE, TOP_TERMS

TOP_TERMS_ENTRY = "top-terms"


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
            shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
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
