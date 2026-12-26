"""Shared Report questions and the evidence each Workflow contributes to them."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter


@dataclass(frozen=True, kw_only=True)
class Topic:
    """One Report page, found by its short `name`: the name titles the Topic's pages and
    index entry, and the reader's question, where it has one, is the subtitle under it (the
    evidence library and the gallery have none). A Topic that draws no graph says why in
    `no_graph`, which ends each of its pages. Section keys are local to this Topic."""

    key: str
    name: str
    question: str
    sections: tuple[str, ...]
    no_graph: str = ""


TOPICS = {topic.key: topic for topic in (
    Topic(key="eda",
          name="Patterns and relationships",
          question="What patterns and relationships appear in the observed data?",
          sections=("distributions", "relationships", "overlap", "preparation_comparison")),
    Topic(key="data_stability",
          name="Data stability",
          question="How do distributions change across populations or over time?",
          sections=("population_shifts", "drift")),
    Topic(key="process_performance",
          name="Process performance",
          question="Is the process stable and capable of meeting its specifications?",
          sections=("control_charts", "capability")),
    Topic(key="feature_engineering",
          name="Feature engineering",
          question="How were Predictors created, transformed or pruned?",
          sections=("derived_predictors", "transforms", "pruning")),
    Topic(key="model_selection",
          name="Model selection",
          question="Which models were compared and why was one chosen?",
          sections=("candidates", "choice")),
    Topic(key="model_evaluation",
          name="Model evaluation",
          question="How well does the chosen model perform and where does it make errors?",
          sections=("scores", "errors")),
    Topic(key="segments_and_leads",
          name="Segments where models miss",
          question="Where do the models checked for Leads all miss by more than overall, "
                   "and what might the data fail to measure?",
          sections=("segment_errors", "leads")),
    Topic(key="confirmation",
          name="Confirmation",
          question="How did the selected results score on rows set aside for checking?",
          sections=("independent_checks",)),
    Topic(key="data_quality",
          name="Data quality",
          question="Can I trust the source data?",
          sections=("source_checks", "warnings")),
    Topic(key="data_preparation",
          name="Data preparation",
          question="What changed, what was excluded and why?",
          sections=("changes", "exclusions")),
    Topic(key="population_and_sampling",
          name="Population and sampling",
          question="Which observations are represented and how were they split "
                   "between Training, Validation and Confirmation?",
          sections=("population", "split")),
    Topic(key="preparation_impact",
          name="Before and after preparation",
          question="How did cleaning, exclusions and the Split affect the population "
                   "and its distributions?",
          sections=("row_counts", "distribution_shifts", "group_shares")),
    Topic(key="population_structure",
          name="Population structure",
          question="Which rows form similar groups and which observations stand out?",
          sections=("similar_rows", "unusual_rows")),
    Topic(key="research_opportunities",
          name="Research opportunities",
          question="Which Targets and hypotheses merit further investigation?",
          sections=("candidate_targets", "hypotheses")),
    Topic(key="causal_structure",
          name="Proposed causal graph",
          question="Which causal relationships does the proposed graph assume?",
          sections=("nodes", "assumptions")),
    Topic(key="graph_evaluation",
          name="Graph checks",
          question="Does the observed evidence contradict the proposed graph's assumptions?",
          sections=("contradictions", "checks")),
    Topic(key="experimental_design",
          name="Experimental design",
          question="What was the experiment designed to establish?",
          sections=("factors", "assignment_plan")),
    Topic(key="design_integrity",
          name="Design integrity",
          question="How closely did assignment, balance and compliance follow the plan?",
          sections=("assignment", "balance", "compliance")),
    Topic(key="effect_estimation",
          name="Effect estimation",
          question="How large were the effects and how precise were the estimates?",
          sections=("estimates", "uncertainty")),
    Topic(key="robustness_and_sensitivity",
          name="Sensitivity to assumptions",
          question="How do estimates depend on the assumptions examined?",
          sections=("assumptions", "sensitivity")),
    Topic(key="what_if_analysis",
          name="What-if analysis",
          question="What outcomes and uncertainty accompany each requested scenario?",
          sections=("scenarios", "uncertainty")),
    Topic(key="temporal_structure",
          name="Patterns over time",
          question="What patterns and cycles appear over time?",
          sections=("trends", "cycles")),
    Topic(key="change_detection",
          name="Change detection",
          question="Did the pattern change, and if so, when?",
          sections=("shifts",)),
    Topic(key="period_comparisons",
          name="Period comparisons",
          question="How do outcomes compare across Periods distinguished by changes "
                   "in Predictor distributions?",
          sections=("outcomes",)),
    Topic(key="recurrence_and_validation",
          name="Recurrence",
          question="Did the patterns recur in later observations?",
          sections=("recurrence", "later_observations")),
    Topic(key="hypothesis_testing",
          name="Hypothesis tests",
          question="What did the tests of the declared hypotheses show?",
          sections=("declared_tests",)),
    Topic(key="interactions",
          name="Factor interactions",
          question="How did each Factor's effects vary across other Factors?",
          sections=("factor_pairs",)),
    Topic(key="diagnostics",
          name="Model checks",
          question="Were the statistical assumptions reasonable?",
          sections=("assumptions", "residuals")),
    Topic(key="forecast_results",
          name="Forecasts",
          question="What values and ranges should we plan for in each future week?",
          sections=("weekly_forecasts", "prediction_intervals")),
    Topic(key="how_this_run_decided",
          name="How this run decided",
          question="What did this run decide, who decided it, and why?",
          sections=("picked", "left_out", "log_contents", "log", "lives", "actions"),
          no_graph="This Topic draws no graph: it reads the run log, a list of decisions in "
                   "words."),
    Topic(key="how_this_run_ran",
          name="How this run ran",
          question="How long did each part of this run take, and how much memory did it use?",
          sections=("step_times", "sittings", "inside_steps", "memory", "estimate")),
)}


@dataclass(frozen=True, kw_only=True)
class Contribution:
    """A Workflow supplies a section renderer and names its evidence by step key.

    Its `question` can be more specific than the Topic's when the same Topic answers a
    different application of the shared question; it is the subtitle under the Topic's name.

    The renderer takes the step inputs and the Report's links; the Workflow owns its inputs.
    """

    key: str
    renderer: Callable[..., object]
    required: tuple[str, ...]
    optional: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    question: str = ""
    applies: Callable[[dict[str, object]], bool] | None = None


@dataclass(frozen=True, kw_only=True)
class PlannedTopic:
    key: str
    name: str
    question: str
    sections: tuple[str, ...]
    renderer: Callable[..., object]
    missing_evidence: tuple[str, ...]


def planned_topics(contributions: tuple[Contribution, ...], evidence: Mapping[str, object],
                   *, run_file: dict[str, object]) -> tuple[PlannedTopic, ...]:
    """Keep applicable Topics in reading order and flag gaps even on dependent Topics."""
    by_key = {}
    seen = set()
    for item in contributions:
        if item.key not in TOPICS or item.key in seen:
            raise ValueError(f"Unknown or duplicate Topic {item.key}")
        seen.add(item.key)
        if item.applies is not None and not item.applies(run_file):
            continue
        if not callable(item.renderer):
            raise ValueError(f"Missing renderer for Topic {item.key}")
        by_key[item.key] = item

    dependencies = {item.key: item.depends_on for item in by_key.values()}
    planned = {}
    try:
        order = tuple(TopologicalSorter(dependencies).static_order())
    except CycleError as error:
        raise ValueError(f"Topic dependency cycle {error.args[1]}") from error
    for key in order:
        if key not in by_key:
            raise ValueError(f"Missing Topic dependency {key}")
        item = by_key[key]
        topic = TOPICS[key]
        missing_evidence = [name for name in item.required if evidence.get(name) is None]
        for dependency in item.depends_on:
            missing_evidence.extend(planned[dependency].missing_evidence)
        question = topic.question
        if item.question:
            question = item.question
        planned[key] = PlannedTopic(
            key=key, name=topic.name, question=question,
            sections=topic.sections, renderer=item.renderer,
            missing_evidence=tuple(dict.fromkeys(missing_evidence)))
    return tuple(planned[key] for key in by_key)


# Why a Topic's index row links no page, so a Report shows every Topic the Toolbox can fill:
# each kind of reason written once. Another Workflow fills it, this one would with a setting,
# the Reporting scope left it out, or the evidence couldn't be made. Each says what would
# fill it.
def elsewhere_reason(workflows: Sequence[str]) -> str:
    """A Topic this Workflow never fills: the `workflows` that can, by name. Whether one
    does can depend on its settings."""
    if not workflows:
        return "No Workflow covers it yet."
    names = workflows[-1]
    if len(workflows) > 1:
        names = f"{', '.join(workflows[:-1])} or {names}"
    return f"Another Workflow can cover it: the {names} Workflow."


def setting_reason(why: str, setting: str, change: str) -> str:
    """A Topic this Workflow fills with another setting: `why` this run didn't, then the
    `change` to the Run file's `setting`, spelled as the Run file spells it, that would."""
    return f"{why} {change} in {setting} to cover it."


# A Workflow's Hypothesis tests when the Run file declares none.
NO_HYPOTHESIS_REASON = setting_reason("The Objective declares no hypothesis.",
                                      "objective.hypotheses", "Declare one")


def scope_reason(key: str) -> str:
    """A Topic this run's Reporting scope left out, by its `key`."""
    return (f'This run\'s report.topics left it out: add this Topic\'s key, "{key}", to '
            "publish it.")


def unmade_reason(what: str) -> str:
    """A Topic whose evidence couldn't be made: `what` is missing."""
    return f"{what} The warnings in the run's notebook may say why."
