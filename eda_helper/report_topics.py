"""Shared Report questions and the evidence each Workflow contributes to them."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter


@dataclass(frozen=True, kw_only=True)
class Topic:
    """One reader question. Section keys are local to this Topic."""

    key: str
    question: str
    sections: tuple[str, ...]


def topic_registry(topics: tuple[Topic, ...]) -> dict[str, Topic]:
    registry = {}
    for topic in topics:
        if topic.key in registry:
            raise ValueError(f"Duplicate Topic {topic.key}")
        if len(set(topic.sections)) != len(topic.sections):
            raise ValueError(f"Duplicate section in Topic {topic.key}")
        registry[topic.key] = topic
    return registry


TOPICS = topic_registry((
    Topic(key="eda",
          question="What patterns and relationships appear in the observed data?",
          sections=("distributions", "relationships", "overlap", "preparation_comparison")),
    Topic(key="data_stability",
          question="How do distributions change across populations or over time?",
          sections=("population_shifts", "drift")),
    Topic(key="process_performance",
          question="Is the process stable and capable of meeting its specifications?",
          sections=("control_charts", "capability")),
    Topic(key="feature_engineering",
          question="How were Predictors created, transformed or pruned?",
          sections=("derived_predictors", "transforms", "pruning")),
    Topic(key="model_selection",
          question="Which models were compared and why was one chosen?",
          sections=("candidates", "choice")),
    Topic(key="model_evaluation",
          question="How well does the chosen model perform and where does it make errors?",
          sections=("scores", "errors")),
    Topic(key="segments_and_leads",
          question="Where does every model perform worse than in other groups, "
                   "and what might the data fail to measure?",
          sections=("segment_errors", "leads")),
    Topic(key="confirmation",
          question="What held up when checked on independent data?",
          sections=("independent_checks",)),
    Topic(key="data_quality",
          question="Can I trust the source data?",
          sections=("source_checks", "warnings")),
    Topic(key="data_preparation",
          question="What changed, what was excluded and why?",
          sections=("changes", "exclusions")),
    Topic(key="population_and_sampling",
          question="Which observations are represented and how were they split "
                   "between Training, Validation and Confirmation?",
          sections=("population", "split")),
    Topic(key="preparation_impact",
          question="How did cleaning, exclusions and the Split affect the population "
                   "and its distributions?",
          sections=("row_counts", "distribution_shifts", "group_shares")),
    Topic(key="population_structure",
          question="Which rows form similar groups and which observations stand out?",
          sections=("similar_rows", "unusual_rows")),
    Topic(key="research_opportunities",
          question="Which Targets and hypotheses merit further investigation?",
          sections=("candidate_targets", "hypotheses")),
    Topic(key="causal_structure",
          question="Which causal relationships does the proposed graph assume?",
          sections=("nodes", "assumptions")),
    Topic(key="graph_evaluation",
          question="Does the observed evidence contradict those assumptions?",
          sections=("contradictions", "checks")),
    Topic(key="effect_estimation",
          question="How large were the effects and how precise were the estimates?",
          sections=("estimates", "uncertainty")),
    Topic(key="robustness_and_sensitivity",
          question="How do estimates depend on the assumptions examined?",
          sections=("assumptions", "sensitivity")),
    Topic(key="what_if_analysis",
          question="What outcomes and uncertainty accompany each requested scenario?",
          sections=("scenarios", "uncertainty")),
    Topic(key="temporal_structure",
          question="What patterns and cycles appear over time?",
          sections=("trends", "cycles")),
    Topic(key="change_detection",
          question="Did the pattern change, and if so, when?",
          sections=("shifts",)),
    Topic(key="period_comparisons",
          question="How do outcomes compare across Periods distinguished by changes "
                   "in Predictor distributions?",
          sections=("outcomes",)),
    Topic(key="recurrence_and_validation",
          question="Did the patterns recur in later observations?",
          sections=("recurrence", "later_observations")),
    Topic(key="experimental_design",
          question="What was the experiment designed to establish?",
          sections=("factors", "assignment_plan")),
    Topic(key="design_integrity",
          question="How closely did assignment, balance and compliance follow the plan?",
          sections=("assignment", "balance", "compliance")),
    Topic(key="hypothesis_testing",
          question="What did the tests of the declared hypotheses show?",
          sections=("declared_tests",)),
    Topic(key="interactions",
          question="How did each Factor's effects vary across other Factors?",
          sections=("factor_pairs",)),
    Topic(key="diagnostics",
          question="Were the statistical assumptions reasonable?",
          sections=("assumptions", "residuals")),
    Topic(key="forecast_results",
          question="What values and ranges should we plan for in each future week?",
          sections=("weekly_forecasts", "prediction_intervals")),
))


@dataclass(frozen=True, kw_only=True)
class Contribution:
    """A Workflow supplies a section renderer and names its evidence by step key.

    The Workflow owns the renderer's inputs. A question can be more specific
    when the same Topic answers a different application of the shared question.
    """

    key: str
    renderer: Callable[..., object]
    required: tuple[str, ...]
    optional: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    question: str = ""
    uses_links: bool = False
    applies: Callable[[dict[str, object]], bool] | None = None


@dataclass(frozen=True, kw_only=True)
class PlannedTopic:
    key: str
    question: str
    sections: tuple[str, ...]
    renderer: Callable[..., object]
    missing_evidence: tuple[str, ...]
    uses_links: bool = False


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
            key=key, question=question, sections=topic.sections, renderer=item.renderer,
            uses_links=item.uses_links,
            missing_evidence=tuple(dict.fromkeys(missing_evidence)))
    return tuple(planned[key] for key in by_key)
