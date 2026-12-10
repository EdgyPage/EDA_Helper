"""The *Confirmation part* of each Target's section in explore's Report: how many times it
was opened, the chosen models' scores there (drawn), their confusion matrices or error
distributions, their claims, the decision from the stated costs checked there, and the found
Segments scored again.
"""

from __future__ import annotations

from . import page, report
from .artifacts import artifact_id_of
from .records import Claim, StepInputs
from .report_explore_models import (
    _chosen_models_of, _cost_decision_html, _errors_figure, _score_details_html,
)
from .report_explore_segments import _gaps_chart, _segment_comparisons_html
from .report_explore_shared import (
    CONFIRMATION, CONFIRMATION_PART, _View, _artifacts_from, _figure_drawn_from,
    _openings_count_of, _openings_sentence, _table_html,
)
from .steps_explore_models import CONFIRMATION_COST_CONFUSION, CONFIRMATION_COST_DECISION


# --- The Confirmation part --------------------------------------------------------------------


def _confirmation_html(inputs: StepInputs, links: report.ReportLinks,
                       profile: dict[str, object], views: list[_View],
                       claims_by_table: dict[str, list[Claim]]) -> str:
    """How many times the Confirmation part was opened for the Target, the chosen models'
    scores there (drawn, with their confusion matrices or error distributions, and their
    claims), the decision from the stated costs checked there, and the found Segments scored
    again there."""
    target = str(profile["target"])
    shown = [_openings_html(links, target)]
    scores = links.artifacts.get(artifact_id_of("table:confirmation-scores", target))
    if scores is not None:
        shown += [_errors_figure(scores, view, links) for view in views]
        shown.append(_table_html(scores))
        chosen = _chosen_models_of(links, target, views)
        shown += _score_details_html(links, target, CONFIRMATION_PART, chosen, chosen)
    claims = claims_by_table.get(scores.id, ()) if scores is not None else ()
    if claims:
        shown.append("<p>Each chosen model's score on the Confirmation part: a fair score, "
                     "since no choosing saw these rows, but an exploratory claim, because the "
                     "run chose these models itself on the Validation part and only a "
                     "hypothesis the Objective declared before the run can be primary.</p>")
        shown.append(report.claims_html(claims, links))
    shown += _cost_decision_html(inputs, links, CONFIRMATION,
                                 artifact_id_of(CONFIRMATION_COST_DECISION, target))
    redrawn = links.artifacts.get(artifact_id_of(CONFIRMATION_COST_CONFUSION, target))
    if redrawn is not None:
        shown.append(_table_html(redrawn))
    for view in views:
        again = links.artifacts.get(artifact_id_of("table:segments-confirmation", target,
                                               view.label))
        if again is not None:
            shown.append(f"<p>{page.escaped_text(again.caption)}</p>")
            shown.append(_figure_drawn_from(_gaps_chart(again, view, CONFIRMATION_PART, links),
                                            again, links))
            shown.append(_segment_comparisons_html([("Chosen model", again.id)],
                                                   claims_by_table, CONFIRMATION_PART, links))
    calibration = _artifacts_from(inputs, CONFIRMATION,
                                  artifact_id_of("table:confirmation-calibration", target))
    if calibration:
        shown.append(report.how_computed("".join(report.artifact_table_html(artifact)
                                                 for artifact in calibration)))
    return "\n".join(shown)


def _openings_html(links: report.ReportLinks, target: str) -> str:
    """How many times the run opened the Confirmation part for `target`, from the runner's
    record."""
    count = _openings_count_of(links, target)
    if count is None:
        return "<p>The runner's record of the Confirmation part wasn't given.</p>"
    return (f"<p>{page.escaped_text(_openings_sentence(count, target))} Evidence: "
            f"{report.citation_chips([report.OPENINGS_ID], links)}</p>")
