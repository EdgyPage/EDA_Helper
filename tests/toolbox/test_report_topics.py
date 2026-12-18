"""Report Topics answer the same questions across Workflows and runs."""

import re
from dataclasses import replace
from pathlib import Path

import pytest

from eda_helper import workflows
from eda_helper.report_topics import Contribution

DECLARED = {"objective": {"hypotheses": [{"claim": "Temperature affects yield"}]}}


@pytest.mark.parametrize(("workflow", "core"), [
    ("prepare", "data_quality data_preparation population_and_sampling preparation_impact"),
    ("describe", "eda population_structure research_opportunities"),
    ("explore", "eda data_stability process_performance feature_engineering model_selection "
                "model_evaluation segments_and_leads confirmation"),
    ("effects", "causal_structure graph_evaluation effect_estimation "
                "robustness_and_sensitivity what_if_analysis confirmation"),
    ("periods", "temporal_structure change_detection period_comparisons "
                "recurrence_and_validation segments_and_leads"),
    ("experiment", "experimental_design design_integrity hypothesis_testing effect_estimation "
                   "interactions diagnostics"),
    ("forecast", "temporal_structure model_selection forecast_results confirmation"),
])
def test_workflow_topics_in_reading_order(workflow: str, core: str) -> None:
    from eda_helper import report_topics

    contributions = workflows.WORKFLOWS[workflow].topics
    keys = [item.key for item in contributions]
    assert [key for key in keys if key in core.split()] == core.split()
    if workflow in {"experiment", "periods"}:
        assert "confirmation" not in keys
    for key in keys:
        topic = report_topics.TOPICS[key]
        assert topic.question.endswith("?")
        assert topic.sections and len(set(topic.sections)) == len(topic.sections)


@pytest.mark.parametrize("workflow", workflows.WORKFLOWS)
def test_only_missing_required_evidence_stops_a_topic(workflow: str) -> None:
    from eda_helper import report_topics

    contributions = workflows.WORKFLOWS[workflow].topics
    required = {name: ("finding",) for item in contributions for name in item.required}
    plan = report_topics.planned_topics(contributions, required, run_file=DECLARED)
    assert [entry.key for entry in plan] == [item.key for item in contributions]
    assert all(not entry.missing_evidence and callable(entry.renderer) for entry in plan)
    assert any(item.optional for item in contributions)

    first = next(item for item in contributions if item.required)
    absent = first.required[0]
    del required[absent]
    incomplete = report_topics.planned_topics(contributions, required, run_file=DECLARED)
    affected = next(entry for entry in incomplete if entry.key == first.key)
    assert absent in affected.missing_evidence


def test_exploratory_pairs_alone_do_not_answer_declared_hypotheses() -> None:
    from eda_helper import report_topics

    evidence = {"predictors_against_targets": ("exploratory pair",)}
    run_file = {"objective": {"hypotheses": []}}
    plan = report_topics.planned_topics(workflows.EXPLORE.topics, evidence, run_file=run_file)
    assert "hypothesis_testing" not in {item.key for item in plan}
    assert "eda" in {item.key for item in plan}


@pytest.mark.parametrize(("step", "affected"), [
    ("weekly_distances", {"temporal_structure", "change_detection"}),
    ("found_periods", {"change_detection", "period_comparisons", "recurrence_and_validation"}),
    ("held_out_tests", {"change_detection", "period_comparisons", "recurrence_and_validation"}),
    ("dated_clean_dataset", {"temporal_structure", "segments_and_leads"}),
])
def test_periods_reports_missing_inputs(step: str, affected: set[str]) -> None:
    from eda_helper import report_topics

    plan = report_topics.planned_topics(workflows.PERIODS.topics, {}, run_file={})
    assert {item.key for item in plan if step in item.missing_evidence} == affected


def test_more_targets_and_candidates_keep_one_model_comparison() -> None:
    from eda_helper import report_topics

    contributions = workflows.EXPLORE.topics
    selection = next(item for item in contributions if item.key == "model_selection")
    evidence = {name: [("yield", "base")] for item in contributions for name in item.required}
    before = report_topics.planned_topics(contributions, evidence, run_file=DECLARED)
    evidence[selection.required[0]].extend(("cost", f"model-{i}") for i in range(100))
    after = report_topics.planned_topics(contributions, evidence, run_file=DECLARED)
    keys = [entry.key for entry in after]
    assert keys == [entry.key for entry in before]
    assert keys.count("model_selection") == 1


def test_each_topic_has_one_identity_and_distinct_sections() -> None:
    """What the import-time registry checked, held here: each Topic is filed under its own
    key, once, and names each of its sections once."""
    from eda_helper import report_topics

    assert not hasattr(report_topics, "topic_registry")
    for key, topic in report_topics.TOPICS.items():
        assert topic.key == key
        assert len(set(topic.sections)) == len(topic.sections), key


CONFIRMATION_QUESTIONS = {
    "explore": "How did the selected results score on rows set aside for checking?",
    "effects": "How did the estimates compare on rows set aside for checking?",
    "forecast": "How accurately did the selected method predict unseen weeks?",
}


def _confirmation_question(workflow: str) -> str:
    from eda_helper import report_topics

    topics = workflows.WORKFLOWS[workflow].topics
    item, = [item for item in topics if item.key == "confirmation"]
    return item.question or report_topics.TOPICS["confirmation"].question


def test_each_workflow_asks_its_own_confirmation_question() -> None:
    # The user's decision, ticket 11: Explore asks the Topic's own question, and Effects and
    # Forecast ask what their Confirmation sections show, through Contribution.question.
    from eda_helper import report_topics

    assert report_topics.TOPICS["confirmation"].question == CONFIRMATION_QUESTIONS["explore"]
    assert {workflow: _confirmation_question(workflow)
            for workflow in CONFIRMATION_QUESTIONS} == CONFIRMATION_QUESTIONS
    assert {workflow for workflow, flow in workflows.WORKFLOWS.items()
            if any(item.key == "confirmation" for item in flow.topics)} == set(
        CONFIRMATION_QUESTIONS)


def test_ambiguous_or_unbound_workflow_contributions_are_refused() -> None:
    from eda_helper import report_topics

    eda = next(item for item in workflows.DESCRIBE.topics if item.key == "eda")
    evidence = dict.fromkeys(eda.required, ("finding",))
    with pytest.raises(ValueError, match="eda"):
        report_topics.planned_topics((eda, eda), evidence, run_file=DECLARED)
    with pytest.raises(ValueError, match="eda"):
        report_topics.planned_topics(
            (replace(eda, renderer=None),), evidence, run_file=DECLARED
        )


def test_circular_topic_dependencies_are_refused() -> None:
    from eda_helper import report_topics

    first, second, *_ = workflows.PREPARE.topics
    cycle = (replace(first, depends_on=(second.key,)), replace(second, depends_on=(first.key,)))
    with pytest.raises(ValueError, match="(?i)cycl"):
        report_topics.planned_topics(cycle, {}, run_file=DECLARED)


def test_each_confirmation_question_is_quoted_in_its_workflow_s_own_words() -> None:
    # The ADR's Topic table of each Workflow and the README quote that Workflow's question.

    repo = Path(workflows.__file__).parents[1]
    adr = (repo / "docs/adr/0002-report-topics.md").read_text(encoding="utf-8")
    for workflow, question in CONFIRMATION_QUESTIONS.items():
        table = adr.split(f"## {workflow.capitalize()} Topics", 1)[1].split("\n## ", 1)[0]
        rows = [line for line in table.splitlines() if line.startswith("| Confirmation |")]
        assert rows == [f"| Confirmation | {question} |"], (workflow, rows)
    readme = " ".join((repo / "docs/main-readme.md").read_text(encoding="utf-8").split())
    assert 'Open "Confirmation"' in readme
    for text in (adr, readme):
        assert "Which findings held up" not in text


# D03: the short names 12's round 2 prototype gave the Topics its readers opened
# (`Prototype/report-readability/views/build_views.py`'s SHORT), but the three 03's reader
# found misleading, which `test_a_topic_s_name_claims_no_more_than_its_page_shows` holds.
PROTOTYPE_NAMES = {
    "data_quality": "Data quality",
    "eda": "Patterns and relationships",
    "process_performance": "Process performance",
    "population_structure": "Population structure",
    "research_opportunities": "Research opportunities",
    "data_stability": "Data stability",
    "hypothesis_testing": "Hypothesis tests",
    "feature_engineering": "Feature engineering",
    "model_selection": "Model selection",
    "model_evaluation": "Model evaluation",
    "diagnostics": "Model checks",
    "confirmation": "Confirmation",
    "graph_evaluation": "Graph checks",
    "effect_estimation": "Effect estimation",
}


def test_every_topic_is_found_by_a_short_name_its_question_says_what_it_is_for() -> None:
    """D03: each Topic has a short name for the rail, the index and the page's title, and
    keeps its question for the subtitle."""
    from eda_helper import report_topics

    names = {key: topic.name for key, topic in report_topics.TOPICS.items()}
    for key, name in names.items():
        question = report_topics.TOPICS[key].question
        assert name and name == name.strip() and name[0].isupper(), key
        assert "?" not in name and len(name.split()) <= 4 and len(name) <= 30, (key, name)
        assert question.endswith("?") and name != question, key
    assert len(set(names.values())) == len(names)
    assert {key: names[key] for key in PROTOTYPE_NAMES} == PROTOTYPE_NAMES


def _overrides() -> list[tuple[str, Contribution]]:
    return [(name, item) for name, flow in workflows.WORKFLOWS.items()
            for item in flow.topics if item.question]


def test_the_six_overridden_questions_stay_as_subtitles_under_the_topic_s_name() -> None:
    """D03: a Workflow that asks its own question of a Topic keeps it, as the subtitle under
    the Topic's one short name."""
    from eda_helper import report_topics

    overrides = _overrides()
    assert len(overrides) == 6
    for workflow, item in overrides:
        alone = replace(item, depends_on=(), applies=None)
        evidence = dict.fromkeys((*item.required, *item.optional), ("finding",))
        planned, = report_topics.planned_topics((alone,), evidence, run_file=DECLARED)
        topic = report_topics.TOPICS[item.key]
        assert (planned.name, planned.question) == (topic.name, item.question), workflow
        assert planned.question != topic.question, workflow


def test_a_topic_asked_in_its_own_words_is_named_and_subtitled_by_the_topic() -> None:
    from eda_helper import report_topics

    eda = next(item for item in workflows.DESCRIBE.topics if item.key == "eda")
    evidence = dict.fromkeys(eda.required, ("finding",))
    planned, = report_topics.planned_topics((replace(eda, depends_on=()),), evidence,
                                            run_file=DECLARED)
    topic = report_topics.TOPICS["eda"]
    assert (planned.name, planned.question) == (topic.name, topic.question)



# --- Topics named by their names (report-readability build 15, 03's reader) ------------------

REPO = Path(workflows.__file__).parents[1]


def _names() -> dict[str, str]:
    from eda_helper import report_topics

    return {key: topic.name for key, topic in report_topics.TOPICS.items()}


def _questions() -> set[str]:
    from eda_helper import report_topics

    asked = {topic.question for topic in report_topics.TOPICS.values() if topic.question}
    return asked | {item.question for _, item in _overrides()}


def _readme() -> str:
    return " ".join((REPO / "docs/main-readme.md").read_text(encoding="utf-8").split())


def test_the_readme_opens_each_topic_by_its_name() -> None:
    # The README's Report steps sent the reader to Topics by their questions, which the pages
    # now show only as grey subtitles under each Topic's name.
    readme = _readme()
    for question in _questions():
        assert question not in readme, question
    assert not re.search(r"\bOpen the [^.\"]*?question\b", readme)
    assert "by question" not in readme
    opened = re.findall(r'\bOpen "([^"]+)"', readme)
    assert opened
    assert set(opened) <= set(_names().values()), sorted(set(opened) - set(_names().values()))


def test_the_readme_s_report_steps_name_the_three_views() -> None:
    # 04's reader: the Report steps say each page has the Brief, Decide and Evidence bar, what
    # each view shows, and that Evidence shows everything.
    readme = _readme()
    for view in ("Brief", "Decide"):
        assert re.search(rf"\b{view}\b", readme), view
    assert re.search(r"\bEvidence\b[^.]*\beverything\b", readme)


def test_the_adr_names_each_topic_as_the_toolbox_does() -> None:
    adr = (REPO / "docs/adr/0002-report-topics.md").read_text(encoding="utf-8")
    names = set(_names().values())
    tables = re.findall(r"^## \w+ Topics.*?(?=^## )", adr, re.DOTALL | re.MULTILINE)
    assert tables
    rows = [line.split("|")[1].strip() for table in tables for line in table.splitlines()
            if line.startswith("| ") and not line.startswith("| Topic |")
            and not line.startswith("| Prepare Topic |")]
    assert rows
    assert set(rows) <= names, sorted(set(rows) - names)


def test_the_glossary_defines_each_topic_by_its_name() -> None:
    # 03's reader looked up Robustness, Recurrence, Hypothesis tests, Model checks and
    # Forecasts in CONTEXT.md and found other words, and no Model checks or Graph checks.
    glossary = (REPO / "CONTEXT.md").read_text(encoding="utf-8")
    defined = re.findall(r"^\*\*([^*]+)\*\*:\n(?:The|A) Topic that", glossary, re.MULTILINE)
    assert defined
    assert set(defined) <= set(_names().values()), sorted(set(defined) - set(_names().values()))
    for name in ("Model checks", "Graph checks"):
        assert f"**{name}**:" in glossary, name


def test_a_topic_s_name_claims_no_more_than_its_page_shows() -> None:
    # 03's reader: lower-case "leads" hides the glossary's Lead; "Causal structure" read alone
    # sounds like causes the Toolbox found, where the page shows the graph the person drew;
    # "Robustness" reads as a verdict that the result is robust.
    names = _names()
    assert not re.search(r"\bleads?\b", names["segments_and_leads"])
    assert names["causal_structure"] != "Causal structure"
    assert names["robustness_and_sensitivity"] != "Robustness"
