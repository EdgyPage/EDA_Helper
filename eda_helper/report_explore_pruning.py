"""The *Collinearity and pruning* part of each Target's section in explore's Report: the
VIFs and condition indices, with each pruning Proposal.
"""

from __future__ import annotations

from . import report
from .artifacts import artifact_id_of
from .records import StepInputs
from .run_file import eda_only
from .report_explore_shared import _guide_links, _table_html


# explore's step, by its function's name, whose results this part reads.
PRUNING = "collinearity_and_pruning"
# The Statistics guide's entries this part links.
COLLINEARITY_ENTRIES = ("vif", "gvif", "condition-indices", "vif-pruning")


def _collinearity_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> str:
    """How much the Predictors overlap, and each pruning Proposal with its Decision: the
    pruned models leave out what an accepted one drops, and the full models keep it."""
    shown = ["<p>How much the Predictors overlap, for the models: each one's variance "
             "inflation factor, and the combinations that nearly cancel out. A Proposal "
             "prunes a group that overlaps, dropping the highest in turn; the models are "
             "fitted on every Predictor (full) and on those the Decision keeps (pruned), and "
             f"both are shown. {_guide_links(COLLINEARITY_ENTRIES, links)}</p>"]
    eda = eda_only(inputs.run_file)
    if eda:
        shown = [f"<p>Predictor overlap on Training rows. "
                 f"{_guide_links(COLLINEARITY_ENTRIES, links)}</p>"]
    for prefix in ("table:collinearity", "table:condition-indices"):
        artifact = links.artifacts.get(artifact_id_of(prefix, target))
        if artifact is not None:
            shown.append(_table_html(artifact))
    if eda:
        return "\n".join(shown)
    pruning = [proposal for proposal in inputs.earlier[PRUNING].proposals
               if proposal.id.startswith(f"prune:{target}:")]
    if not pruning:
        shown.append("<p>No group of Predictors overlaps enough to propose pruning.</p>")
    for proposal in pruning:
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    return "\n".join(shown)
