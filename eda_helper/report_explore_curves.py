"""The curves of each Target's *Models* part in explore's Report: the model and learning curves,
and the cost curve and decision a Target with stated costs reads.
"""

from __future__ import annotations

import math

from . import page, report
from .report_figures import add_figure, drawn_from, figure_drawn_from, table_or_collapsed_html
from .report_statements import claim_html
from .artifacts import artifact_id_of
from .charts_distributions import Chart
from .charts_models import cost_curve_chart, learning_curve_chart, model_curve_chart
from .records import CostCurve, LearningCurve, ModelCurve, StepInputs
from .report_explore_shared import MODELS, _artifacts_from
from .steps_explore_model_cards import LEARNING_CURVE_DATA, MODEL_CURVE_DATA
from .steps_explore_model_costs import (
    COST_CURVE, COST_CURVE_GRAPH, COST_DECISION, _cost_units_of,
)
from .text import number_text
from .wording import joined_as_list


def _cost_decision_html(inputs: StepInputs, links: report.ReportLinks, step: str,
                        decision_id: str) -> list[str]:
    """A decision from the stated costs, as the step `step` assessed it on its part: its
    Claim, the expected cost per row against deciding by the most likely class, and its
    table; nothing where the step made none."""
    decision = links.artifacts.get(decision_id)
    if decision is None:
        return []
    claims = [claim for claim in inputs.earlier[step].claims if decision_id in claim.citations]
    shown = [claim_html(claim, links, effect_label="Expected cost per row")
             for claim in claims]
    shown.append(table_or_collapsed_html(decision))
    return shown


def _cost_curve_html(inputs: StepInputs, links: report.ReportLinks,
                     target: str) -> list[str]:
    """A yes/no Target's expected cost per row at each decision threshold, drawn with the
    threshold chosen on the Validation part; nothing where there is no curve."""
    source = links.artifacts.get(artifact_id_of(COST_CURVE, target))
    if source is None:
        return []
    (decision,) = links.artifacts[artifact_id_of(COST_DECISION, target)].data.to_dict("records")
    table = source.data
    curve = CostCurve(thresholds=table["threshold"].tolist(),
                      expected_costs=table["expected_cost"].tolist(),
                      intervals=list(zip(table["low"], table["high"], strict=True)),
                      chosen_threshold=float(decision["threshold"]),
                      units=_cost_units_of(inputs.run_file))
    chart = cost_curve_chart(curve, artifact_id_of(COST_CURVE_GRAPH, target),
                             drawn_for=drawn_from(links, source.id))
    return [figure_drawn_from(chart, source, links)]


def _model_curves_html(inputs: StepInputs, links: report.ReportLinks, target: str, *,
                       yes_no: bool) -> list[str]:
    """Draw the best model's saved prediction curves in their importance order."""
    figures = []
    for source in _artifacts_from(inputs, MODELS, artifact_id_of(MODEL_CURVE_DATA, target)):
        if source.data.get("target", target) != target:
            continue
        curve = ModelCurve(**source.data["curve"])
        graph_id = source.id.replace("test:", "graph:", 1)
        chart = model_curve_chart(
            curve, target, graph_id, drawn_for=drawn_from(links, source.id),
            rows_drawn=source.n, rows_left_out=source.data["population"] - source.n,
            yes_no=yes_no)
        caption = f"{chart.artifact.caption} Validation sample seed {source.data['seed']}."
        figures.append(add_figure(chart, links, sources=[source], caption=caption))
    if figures and "partial-dependence-and-ice" in links.guide_titles:
        guide = report.guide_links(("partial-dependence-and-ice",), links)
        figures.insert(0, f"<p>{guide}</p>")
    if figures:
        figures.insert(0, "<p>The points follow an evenly spaced grid. Some Predictor values "
                       "on that grid may be absent from the Validation rows.</p>")
    return figures


def _learning_curves_html(inputs: StepInputs, links: report.ReportLinks,
                          target: str) -> list[str]:
    """Draw saved Validation scores and read the last change in words."""
    figures = []
    for source in _artifacts_from(inputs, MODELS, artifact_id_of(LEARNING_CURVE_DATA, target)):
        if source.data.get("target", target) != target:
            continue
        if "unavailable_reason" in source.data:
            reason = source.data["unavailable_reason"]
            figures.append(f"<p>{page.escaped_text(reason)}</p>")
            continue
        curve = _learning_curve_from_json(source.data["curve"])
        drawn_for = drawn_from(links, source.id)
        measure = source.data["measure"]
        units = drawn_for.units.get(target, "") if measure == "median_error" else ""
        graph_id = source.id.replace("test:", "graph:", 1)
        chart = learning_curve_chart(curve, graph_id, drawn_for=drawn_for,
                                     score_title=_SCORE_TITLES[measure], score_units=units,
                                     validation_rows=source.data.get("validation_rows"))
        reading = f"{curve.model}. {_learning_reading(curve, source.data)}"
        figures.append(f"<p>{page.escaped_text(reading)}</p>")
        figures.extend(f"<p>{page.escaped_text(warning)}</p>"
                       for warning in source.data["warnings"])
        caption = _learning_caption(chart, source.data)
        figures.append(add_figure(chart, links, sources=[source], caption=caption))
    if figures and "learning-curves" in links.guide_titles:
        figures.insert(0, f"<p>{report.guide_links(('learning-curves',), links)}</p>")
    if figures:
        figures.insert(0, _learning_request_html())
    return figures


def _learning_request_html() -> str:
    """Give the defaults and an exact Run file example for an added curve."""
    example = page.escaped_text('{"suite": {"add": ["learning_curve:shallow_tree"]}}')
    return ("<p>The default learning curves are for gradient boosting and the explanatory "
            "model, such as OLS for a Target typed numeric or Logit for a yes/no Target. "
            "For a shallow tree's learning curve, add "
            "<code>learning_curve:shallow_tree</code> to the Run file's <code>suite.add</code> "
            f"list. <code>{example}</code></p>")


def _learning_reading(curve: LearningCurve, saved: dict[str, object]) -> str:
    """Explain why only one score is shown when the saved rung counts tell us."""
    planned = saved.get("planned_training_rows", [])
    scored = [size for size, score in zip(curve.training_rows, curve.validation_scores,
                                          strict=True) if math.isfinite(score)]
    if len(scored) == 1 and planned:
        size = number_text(scored[0])
        if len(planned) == 1:
            return (f"Only one Training size was available, {size} rows. The curve shows its "
                    "Validation score. Comparing scores needs two sizes.")
        return (f"Only the fit on {size} Training rows produced a Validation score. "
                "Comparing scores needs two sizes.")
    if not scored and planned and saved.get("validation_rows", 0):
        return "None of the eligible Training sizes produced a Validation score."
    return saved["sentence"]


def _learning_curve_from_json(saved: dict[str, object]) -> LearningCurve:
    """Read saved scores and bounds using the float and tuple values the chart expects."""
    scores = [math.nan if score is None else float(score)
              for score in saved["validation_scores"]]
    bounds = []
    for low, high in saved["validation_intervals"]:
        limits = (math.nan if low is None else float(low),
                  math.nan if high is None else float(high))
        bounds.append(limits)
    return LearningCurve(model=saved["model"], training_rows=saved["training_rows"],
                          validation_scores=scores, validation_intervals=bounds)


def _learning_caption(chart: Chart, saved: dict[str, object]) -> str:
    """State the Validation n and how eligible Training rows supplied the nested samples."""
    if "validation_rows" not in saved:
        return chart.artifact.caption
    validation = number_text(saved["validation_rows"])
    training = number_text(saved["training_population"])
    planned = [number_text(size) for size in saved["planned_training_rows"]]
    caption = (f"{chart.artifact.caption} Scores use the same complete Validation rows "
               f"(n = {validation}). The Training part had {training} complete rows.")
    if len(planned) == 1:
        caption += (f" The eligible Training size was {planned[0]} rows. The sample was drawn "
                    f"with seed {saved['training_seed']}.")
    elif planned:
        caption += (f" Eligible Training sizes were {joined_as_list(planned)} rows. "
                    "Each larger sample offered to the fitter contains the smaller one "
                    f"(seed {saved['training_seed']}).")
    return caption


_SCORE_TITLES = {"median_error": "Median miss", "auc": "AUC", "log_loss": "Log loss"}
