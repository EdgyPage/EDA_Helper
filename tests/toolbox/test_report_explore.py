"""explore's Report, `eda_helper/report_explore.py` (build ticket 45), written by the runner at
the end of an explore run, as a person runs one: `go`, then `accept_all`, then `go` again,
until the Report is written.

The tests read the Report of one explore run of the example Study (`eh.example_study`), prepared
to its Clean dataset and explored with three Targets (a number, a yes/no and an ordered
category), as build ticket 41's tests run it: the same Targets, hypothesis, Grouping column and
suite names, the suite's bootstraps drawn `RESAMPLES` times, made once for the file: at a tenth
of the example's orders fitting SMALL_SUITE (`example`), or, for the tests that need what the
full example plants found, at its full size and suite (`example_full`). A test that needs
another shape of run writes the Report again from that run's step results, changed as its test
says: the fills' Report from its models step run again with more values missing.
"""

from __future__ import annotations

import copy
import dataclasses
import html
import math
import re
import shutil
import warnings
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import pytest

import report_checks
from test_chart_contract import report_contract_problems_in
import eda_helper as eh
from eda_helper import (intervals, page, report, report_explore, report_explore_grid,
                        report_explore_models, report_explore_segments, report_explore_shared,
                        run_file, search, segments, steps_explore, steps_explore_model_rows,
                        steps_explore_models, suite_models, suite_tests, text, wording)
from eda_helper import workflows
from eda_helper.artifacts import artifact_id_of, write_artifact
from eda_helper.paths import PACKET_FOLDER
from eda_helper.records import (ArtifactData, Claim, Decision, LedgerEntry, StepInputs,
                                StepResult)
from eda_helper.run_plan import warning_ledger_entries
from test_report import assert_claim_ledger_row, claim_blocks_of
from test_segments import LONE_WINNER, number_candidates
from test_steps_explore import (
    HYPOTHESES,
    HYPOTHESIS,
    MISSINGNESS_FOUND,
    NARROWED,
    SMALL_SUITE,
    SUITE_ADD,
    TARGETS,
    UNITS,
    RESAMPLES,
    SEARCH_GAIN,
    card_id_of,
    decide_warned,
    edit_run_file,
    example_explore_run,
    fewer_resamples,
    go_to_the_end,
    keep_hypotheses_predictors,
    models_with_planted_missing,
    narrowed_run_file,
    new_explore_run,
    prepared_example,
    prepared_small_example,
    printed_by,
    read_content,
    understanding_inputs,
)

HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'
# The Report's sections, in the article's order.
SECTIONS = ["summary", "run-plan", "unusual-rows-and-drift", "targets",
            "target-order_5f_value", "target-late", "target-priority", "lineage",
            "what-it-read", "run-times-and-versions", "test-ledger", "methods"]


@dataclasses.dataclass
class Written:
    """An explore run's Report as the runner wrote it, its text, and the inputs it was
    written from."""

    report_file: Path
    text: str
    inputs: StepInputs


@contextmanager
def inputs_kept(kept: list[StepInputs]) -> Iterator[None]:
    """explore's Workflow with its real Report, each StepInputs it is given kept in `kept`,
    for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPage:
        kept.append(inputs)
        return report_explore.explore_report(inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "explore",
                      dataclasses.replace(workflows.EXPLORE, report=kept_and_written))
        yield


@pytest.fixture(scope="module")
def example_full(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run and its Report, at its full size and suite: for the tests
    that need what it plants found."""
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    return written_to_the_end(folder)


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The same run and Report of a smaller example fitting only SMALL_SUITE, as
    `test_steps_explore.explored` runs it: for the tests that read the Report's shape,
    not what the run finds."""
    folder = prepared_small_example(tmp_path_factory,
                                    tmp_path_factory.mktemp("example-small") / "study")
    return written_to_the_end(folder, only=SMALL_SUITE, decide=keep_hypotheses_predictors)


def written_to_the_end(folder: Path, *, only: list[str] | None = None,
                       decide: Callable[[eh.run.Run], None] = decide_warned) -> Written:
    """The explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named, run to its end and its Report."""
    run = example_explore_run(folder, only=only)
    kept: list[StepInputs] = []
    with inputs_kept(kept), fewer_resamples():
        go_to_the_end(run, decide)
    report_file = run._folder / "report.html"
    return Written(report_file=report_file, text=report_file.read_text(encoding="utf-8"),
                   inputs=kept[-1])


def written_again(example: Written, inputs: StepInputs, name: str) -> Written:
    """The Report written again from `inputs`, beside the example's, so its Citations open
    the same Data packet."""
    report_file = example.report_file.with_name(name)
    text = report_explore.explore_report(inputs).text
    report_file.write_text(text, encoding="utf-8")
    return Written(report_file=report_file, text=text, inputs=inputs)


def section_of(text: str, anchor: str) -> str:
    """The HTML of the page's section at `anchor`."""
    match = re.search(rf'<section id="{re.escape(anchor)}">(.*?)</section>', text, re.DOTALL)
    assert match is not None, anchor
    return match.group(1)


def part_of(text: str, target: str, key: str) -> str:
    """The HTML of one part of a Target's section, from its heading to the next part's."""
    body = section_of(text, report.target_anchor_of(target))
    anchor = f'id="{report.target_anchor_of(target)}-{key}"'
    assert anchor in body, (target, key)
    after = body[body.index(anchor):]
    following = re.search(r'<h3 id="', after[len(anchor):])
    if following is None:
        return after
    return after[:len(anchor) + following.start()]


def test_a_winner_warning_is_written_once_in_its_targets_model_section(
        example: Written) -> None:
    sentence = ("Winner <priority> comes first by the leaderboard on the Validation part, "
                "and runner comes first on the Confirmation part.")
    warning = ArtifactData(
        id="test:winner-check-facts-order_value", kind="test result", title="Winner checks",
        caption="", n=100, data={"winner": "Winner <priority>", "runner_up": "runner",
                                "confirmation_winner": "runner", "validation_share": 1.0,
                                "confirmation_share": 1.0, "rows": 100,
                                "target_type": "numeric", "distinct_predictions": {}})
    earlier = dict(example.inputs.earlier)
    confirmation = earlier["confirmation"]
    earlier["confirmation"] = dataclasses.replace(
        confirmation, artifacts=[item for item in confirmation.artifacts
                                 if item.id != warning.id] + [warning])
    inputs = dataclasses.replace(example.inputs, earlier=earlier)

    text = written_again(example, inputs, "winner-warning.html").text

    models = part_of(text, "order_value", "models")
    assert html.unescape(models).count(sentence) == 1
    assert "<priority>" not in models
    assert sentence not in html.unescape(part_of(text, "late", "models"))


def test_report_applies_edited_winner_limits_to_the_same_confirmation_facts() -> None:
    target = "order_value"
    facts = {"winner": "winner", "runner_up": "runner", "confirmation_winner": "winner",
             "validation_share": 0.6, "confirmation_share": 1.0, "rows": 100,
             "target_type": "numeric", "distinct_predictions": {"winner": 100}}
    observed = ArtifactData(id=f"test:winner-check-facts-{target}", kind="test result",
                            title="Winner checks", caption="", n=100, data=facts)
    tables = [("lead", ["group", "lead", "low", "high", "rows", "share"]),
              ("stability", ["model", "part", "share"]),
              ("predictions", ["model", "actual", "predicted", "rows", "distinct"])]
    artifacts = [observed] + [
        ArtifactData(id=f"table:winner-{name}-{target}", kind="table", title=name,
                     caption="", n=100, data=pd.DataFrame(columns=columns))
        for name, columns in tables]
    original = run_file.starting_run_file("explore")
    edited = original | {"suite": original["suite"] | {"winner_min_first_share": 0.7}}
    reads = workflows.WORKFLOWS["explore"].report_reads
    before = workflows.run_file_sections(reads, original)
    after = workflows.run_file_sections(reads, edited)
    inputs = StepInputs(run_file=before,
                        earlier={"confirmation": StepResult(artifacts=artifacts)})
    profile = {"target": target, "target_type": "numeric"}
    before_links = report.links_of(inputs, [])
    after_links = report.links_of(dataclasses.replace(inputs, run_file=after), [])

    assert report_explore_models._winner_warnings_of(
        profile, before_links, before["suite"]) == []
    warnings = report_explore_models._winner_warnings_of(profile, after_links, after["suite"])

    assert len(warnings) == 1
    assert "in 60.0% of the Unit resamples on the Validation part" in warnings[0]
    assert len(before_links.drawn) == 3
    assert {key: chart.artifact.svg for key, chart in before_links.drawn.items()} == {
        key: chart.artifact.svg for key, chart in after_links.drawn.items()}


def artifact_of(inputs: StepInputs, artifact_id: str) -> object:
    """The Artifact `artifact_id` some step of the run made."""
    found = [item for result in inputs.earlier.values() for item in result.artifacts
             if item.id == artifact_id]
    assert len(found) == 1, artifact_id
    return found[0]


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out and references read."""
    return html.unescape(re.sub(r"<[^>]+>", "", text))


# --- The checks every Report passes -----------------------------------------------------------


def test_the_example_report_passes_every_honesty_check(example: Written) -> None:
    assert report_checks.problems_in_report(example.report_file, is_effects=False) == []


def test_every_graph_of_the_example_report_keeps_the_chart_contract(example: Written) -> None:
    assert example.text.count('<figure class="figure">') > 0
    assert report_contract_problems_in(example.text) == []


def flat_text_of(part: str) -> str:
    """A part of the Report as the words a person reads, tags left out and spaces made one."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", part)).split())


COST_CURVE_TITLE = "Expected cost per row by decision threshold"
# Any words up to the sentence's end; a number's decimal point, as in "35.75 dollars", doesn't
# end it.
IN_SENTENCE = r"(?:[^.]|\.\d)*"


def test_a_yes_no_target_s_decision_from_costs_shows_its_threshold_curve_and_check(
        example: Written) -> None:
    models = flat_text_of(part_of(example.text, "late", "models"))
    assert re.search(r"At a threshold of 0\.\d+, chosen on Validation from your costs, the "
                     rf"expected cost is {IN_SENTENCE}dollars", models)
    assert "when deciding by the most likely class" in models
    assert COST_CURVE_TITLE in models
    section = flat_text_of(section_of(example.text, report.target_anchor_of("late")))
    assert re.search(r"Checked on Confirmation[^.]*expected cost", section)
    assert COST_CURVE_TITLE not in flat_text_of(part_of(example.text, "order_value",
                                                        "models"))
    assert "from your costs" not in flat_text_of(
        section_of(example.text, report.target_anchor_of("order_value")))


def test_a_three_class_target_s_report_sets_the_rule_s_cost_against_the_most_likely_class(
        example: Written) -> None:
    models = flat_text_of(part_of(example.text, "priority", "models"))
    assert re.search(rf"the cost-weighted rule gives an expected cost of {IN_SENTENCE}dollars"
                     rf"{IN_SENTENCE} per row, against {IN_SENTENCE} when deciding by the most "
                     r"likely class", models)
    assert COST_CURVE_TITLE not in models
    section = flat_text_of(section_of(example.text, report.target_anchor_of("priority")))
    assert re.search(r"Checked on Confirmation[^.]*expected cost", section)


def test_every_model_s_report_card_reads_its_validation_importance(example: Written) -> None:
    for target in TARGETS:
        body = part_of(example.text, target, "cards")
        cards = re.findall(r'<div class="model-card">(.*?)</div>', body, re.DOTALL)
        assert len(cards) == len(cards_of(example.inputs, target))
        for card in cards:
            words = shown(card).lower()
            assert "permutation importance" in words, words[:100]
            if "yardstick" in words:
                assert "no predictors" in words
            else:
                assert "validation" in words and "interval" in words
    assert "the model leans on" in shown(example.text).lower()


def test_a_full_model_s_importance_reports_the_proposed_collinear_group(
        example: Written) -> None:
    body = part_of(example.text, "order_value", "cards")
    fit = next(card for card in re.findall(r'<div class="model-card">(.*?)</div>',
                                          body, re.DOTALL)
               if "order_value-ols-full.json" in card)
    table_rows = [shown(row) for row in re.findall(r'<tr[^>]*>(.*?)</tr>', fit, re.DOTALL)]
    assert any(all(name in row for name in ("distance_km", "travel_minutes", "fuel_cost"))
               for row in table_rows)


def understanding_report(inputs: StepInputs) -> report.ReportPage:
    """Write the Report from the real models step and empty results for unrelated steps."""
    with fewer_resamples():
        models = steps_explore_models.models(inputs)
    workflow = workflows.EXPLORE
    earlier = {step.function.__name__: StepResult() for step in workflow.steps}
    earlier.update(inputs.earlier)
    earlier["models"] = models
    return report_explore.explore_report(dataclasses.replace(inputs, earlier=earlier))


@pytest.mark.parametrize(("width", "calendar", "count"), [(3, False, 3), (3, True, 5),
                                                         (7, False, 5)])
def test_default_model_curves_draw_up_to_five_important_predictors_of_the_best_model(
        tmp_path: Path, width: int, calendar: bool, count: int) -> None:
    inputs = understanding_inputs(tmp_path, width, calendar=calendar)
    # The plain fit's ols is the best model here: a search would drop the unused Predictor.
    inputs.run_file["suite"]["search"] = "off"
    page = understanding_report(inputs)
    curves = [chart.artifact for chart in page.charts
              if chart.artifact.title.startswith("Predicted value by ")]
    required = [f"Predicted value by reading_{index} for ols (full)"
                for index in range(width - 2, max(-1, width - 7), -1)]
    titles = [chart.title for chart in curves]
    assert len(titles) == count
    assert titles[:len(required)] == required
    if count == 3:
        assert titles[-1] == "Predicted value by reading_2 for ols (full)"
    if calendar:
        assert any("by order_date_" in title for title in titles)
    for chart in curves:
        assert chart.svg.count('class="individual"') == 50
        assert "less trustworthy" in chart.caption
        assert chart.title in shown(part_of(page.text, "value", "models"))


def test_learning_curves_show_both_defaults_and_the_named_extra_with_their_readings(
        tmp_path: Path) -> None:
    page = understanding_report(understanding_inputs(tmp_path, 3, learning=True))
    prefix = "Validation score by Training size for "
    curves = [chart.artifact.title.removeprefix(prefix) for chart in page.charts
              if chart.artifact.title.startswith(prefix)]
    assert set(curves) == {"ols (full)", "gradient_boosting (full)", "shallow_tree (full)"}
    assert len(curves) == 3
    assert {chart.artifact.title.rsplit(" for ", 1)[1] for chart in page.charts
            if chart.artifact.title.startswith("Predicted value by ")} == {"ols (full)"}
    models = shown(part_of(page.text, "value", "models")).lower()
    assert len(re.findall(
        r"(?:no measurable gain from more rows|improved the median miss|"
        r"worsened the median miss)", models)) == 3
    assert "12,500" in models and "25,000" in models


def test_named_learning_curve_has_its_own_refits_and_reports_its_validation_n(
        tmp_path: Path) -> None:
    inputs = understanding_inputs(tmp_path, 3, learning=True, calendar=False)
    suite = inputs.run_file["suite"]
    suite["only"] = ["ols"]
    suite["add"] = ["learning_curve:linear_svr", "learning_curve:logit"]
    page = understanding_report(inputs)
    charts = [chart for chart in page.charts
              if chart.artifact.title.endswith("for linear_svr (full)")]
    chart, = charts
    assert "240 Validation rows" in chart.source_line
    assert "12,500 and 25,000 rows" in chart.artifact.caption
    assert "25,200 complete rows" in chart.artifact.caption
    assert "seed 41" in chart.artifact.caption
    body = shown(part_of(page.text, "value", "models"))
    assert "Learning curve for logit. Logit does not fit Targets of type numeric" in body
    assert "linear_svr" not in shown(part_of(page.text, "value", "cards"))


def test_the_example_report_shows_a_blanket_for_each_target(example: Written) -> None:
    for target in TARGETS:
        body = shown(section_of(example.text, report.target_anchor_of(target))).lower()
        assert "markov blanket" in body, target
        assert "validation" in body[body.index("markov blanket"):], target


def test_the_example_report_draws_one_undirected_graph_of_the_number_columns(
        example: Written) -> None:
    elements = report_checks.elements_of(report_checks.tree_of(example.text))
    graphs = [element for element in elements
              if element.tag == "svg" and "undirected-graph" in element.classes()]
    assert len(graphs) == 1, "The Targets share one Clean dataset and numeric graph."
    (graph,) = graphs
    marks = report_checks.elements_of(graph)
    nodes = set()
    for node in marks:
        if node.tag == "g" and "node" in node.classes():
            (title,) = [item for item in report_checks.elements_of(node) if item.tag == "title"]
            nodes.add(report_checks.text_of(title))
    assert {"order_value", "items", "distance_km", "travel_minutes", "fuel_cost"} <= nodes
    assert nodes.isdisjoint({"site", "channel", "priority", "late"})
    assert all("marker-start" not in mark.attributes and "marker-end" not in mark.attributes
               for mark in marks)
    assert any("edge" in mark.classes() for mark in marks)

    words = " ".join(report_checks.text_outside_methods_of(example.text).split()).lower()
    assert "related once every other number column is adjusted for" in words


def test_its_sections_come_in_the_article_s_order(example_full: Written) -> None:
    anchors = re.findall(r'<section id="([^"]+)">', example_full.text)
    assert [anchor for anchor in anchors if not anchor.startswith("guide-")] == SECTIONS


def test_each_target_s_section_has_its_parts_in_order(example: Written) -> None:
    for target in TARGETS:
        body = section_of(example.text, report.target_anchor_of(target))
        anchor = report.target_anchor_of(target)
        keys = re.findall(rf'<h3 id="{re.escape(anchor)}-([a-z]+)">', body)
        assert keys == [key for key, _ in report_explore.PARTS], target


def test_every_data_packet_link_names_a_file_beside_the_report(example: Written) -> None:
    # Citations, each figure's own files and its sources', and each table's file.
    linked = set(re.findall(r'href="(packet/[^"]+)"', example.text))
    assert linked
    assert any(path.endswith(".svg") for path in linked), "the graphs the Report drew"
    missing = [path for path in sorted(linked)
               if not (example.report_file.parent / html.unescape(path)).is_file()]
    assert missing == []


def test_a_figure_links_its_own_files_then_the_table_it_was_drawn_from(
        example: Written) -> None:
    distributions = part_of(example.text, "order_value", "distributions")
    figure = re.search(r"<figcaption[^>]*><b>graph:levels-order_value-site</b>.*?"
                       r"</figcaption>", distributions, re.DOTALL)
    assert figure is not None
    files = re.findall(r'href="(packet/[^"]+)"', figure.group(0))
    assert files == ["packet/graph/levels-order_value-site.svg",
                     "packet/graph/levels-order_value-site.csv",
                     "packet/table/levels-order_value.csv"]


# --- What explore read, and the Run plan ------------------------------------------------------


def test_the_summary_names_the_clean_dataset_and_links_each_target(example: Written) -> None:
    summary = section_of(example.text, "summary")
    assert "clean-orders-1" in summary
    for target in TARGETS:
        assert f'href="#{report.target_anchor_of(target)}"' in summary


def test_the_summary_counts_the_declared_hypotheses_apart_from_the_scores(
        example: Written) -> None:
    summary = shown(section_of(example.text, "summary"))
    scored = [claim for claim in example.inputs.earlier["confirmation"].claims
              if claim.checked_on_confirmation]
    assert scored
    assert not any(claim.primary for claim in scored)
    claims = report.claims_of(example.inputs)
    declared = len(HYPOTHESES)
    assert (f"Of its {wording.count_of(len(claims), 'claim')}: {declared} primary, on a "
            f"declared hypothesis; {len(scored)} checked on the Confirmation part, the chosen "
            "models' scores, exploratory since the run chose those models itself; and "
            f"{len(claims) - declared - len(scored)} exploratory.") in summary
    assert "It was opened once for each Target, the once it is meant for." in summary


def test_a_second_opening_of_the_confirmation_part_is_said_everywhere(
        example: Written) -> None:
    inputs = copy.deepcopy(example.inputs)
    run_record = inputs.earlier[report.RUN_RECORD]
    (openings,) = [item for item in run_record.artifacts if item.id == report.OPENINGS_ID]
    again = openings.data[openings.data["piece"] == "late"]
    twice = dataclasses.replace(openings,
                                data=pd.concat([openings.data, again], ignore_index=True))
    inputs.earlier[report.RUN_RECORD] = dataclasses.replace(
        run_record, artifacts=[twice if item is openings else item
                               for item in run_record.artifacts])
    written = written_again(example, inputs, "opened-twice.html")
    later = "a later opening's score may follow choices made after seeing the first"
    summary = shown(section_of(written.text, "summary"))
    assert ("was opened 1 time for order_value, 2 times for late and 1 time for priority: "
            f"{later}") in summary
    confirmation = shown(part_of(written.text, "late", "confirmation"))
    assert "The Confirmation part was opened 2 times for late, not the once" in confirmation
    late_claims = [claim for claim in re.findall(r"On the Confirmation part, [^<]*",
                                                 section_of(written.text, "summary"))
                   if " predicts late with " in claim]
    assert late_claims
    assert all("opened 2 times for late" in html.unescape(claim) for claim in late_claims)
    assert "opened once" not in " ".join(late_claims)
    assert "The Confirmation part was opened once for order_value" in summary


def test_each_declared_direction_shows_its_one_sided_claim_warning_or_other_way(
        example: Written) -> None:
    order_value = shown(section_of(example.text, report.target_anchor_of("order_value")))
    late = shown(section_of(example.text, report.target_anchor_of("late")))
    assert "lower bound, one-sided as declared" in order_value
    assert "went the other way from the one declared" in late
    assert "tested two-sided" in late


def test_no_one_sided_interval_shows_an_endless_end(example: Written) -> None:
    for part in (part_of(example.text, "order_value", "ranked"),
                 part_of(example.text, "late", "ranked"),
                 section_of(example.text, "test-ledger")):
        for end in ("inf", "endless"):
            assert not re.search(rf"\b{end}\b", shown(part)), end


def test_the_ledger_names_each_one_sided_test_s_direction(example: Written) -> None:
    ledger = report_checks.tree_of(section_of(example.text, "test-ledger"))
    rows = [report_checks.text_of(row) for row in report_checks.elements_of(ledger)
            if "ledger-row" in row.classes()]
    one_sided = [row for row in rows if "one-sided" in row]
    assert one_sided
    assert any("items" in row and "greater" in row for row in one_sided)
    assert any("distance_km_log" in row and "less" in row for row in one_sided)


def test_the_run_plan_shows_its_proposal_and_decision(example: Written) -> None:
    run_plan = section_of(example.text, "run-plan")
    assert 'id="proposal-run-plan"' in run_plan
    assert "Accepted in bulk" in run_plan
    assert "table:run-plan-groups" in run_plan


def test_a_rejected_leave_out_s_warning_shows_with_the_findings_it_was_made_from(
        example: Written) -> None:
    # The smaller example's plan offers to leave out items, which its walk rejects.
    run_plan = section_of(example.text, "run-plan")
    match = re.search(r'<div class="proposal" id="proposal-leave_5f_out.*?</div>', run_plan,
                      re.DOTALL)
    assert match is not None
    proposal = match.group(0)
    assert "<b>Warning:</b>" in proposal and "Rejected" in proposal
    assert "cite-missing" not in proposal
    assert "table:run-plan-leakage" in proposal


def test_a_run_plan_warning_s_reason_shows_with_its_proposal_and_in_the_ledger(
        example_full: Written) -> None:
    inputs = copy.deepcopy(example_full.inputs)
    planned = inputs.earlier["run_plan_proposal"]
    (proposal,) = planned.proposals
    proposal = dataclasses.replace(proposal, warn=["site has one level over 95% of the rows."])
    inputs.earlier["run_plan_proposal"] = dataclasses.replace(planned, proposals=[proposal])
    reason = "Checked with the sites' managers: one site does most of the work."
    inputs.run_file["decisions"]["run-plan"].update(reason=reason, made_in_bulk=False)
    decision = Decision(proposal_id="run-plan", **inputs.run_file["decisions"]["run-plan"])
    run_record = inputs.earlier[report.RUN_RECORD]
    inputs.earlier[report.RUN_RECORD] = dataclasses.replace(
        run_record, ledger_entries=[*run_record.ledger_entries,
                                    *warning_ledger_entries(proposal, decision)])
    written = written_again(example_full, inputs, "warned.html")
    assert "site has one level over 95% of the rows." in section_of(written.text, "run-plan")
    assert html.escape(reason, quote=True) in section_of(written.text, "test-ledger")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


def test_each_target_s_predictors_link_their_lineage_with_prepare_s_transforms(
        example: Written) -> None:
    read = part_of(example.text, "order_value", "read")
    for predictor in TARGETS["order_value"]:
        assert report.predictor_link(predictor) in read
    lineage = section_of(example.text, "lineage")
    log_lineage = lineage[lineage.index(f'id="{report.lineage_anchor_of("distance_km_log")}"'):]
    assert "Made from distance_km" in log_lineage[:log_lineage.index("</details>")]


def test_a_predictor_prepare_transformed_is_listed_as_transformed_with_its_reason(
        example: Written) -> None:
    # 0.2 ticket 19 Q1: distance_km_log, made by prepare's accepted transform, was listed as
    # "used as it was read" because the Report read the wrong Lineage step.
    models = part_of(example.text, "late", "models")
    listed = re.search(re.escape(report.predictor_link("distance_km_log")) + r" \(([^)]*)\): "
                       r"([^<]*)</li>", models)
    assert listed is not None
    assert listed.group(1) == "transformed"
    assert "no transform was offered" not in listed.group(2)
    assert "distance_km" in listed.group(2)


# --- Distributions ----------------------------------------------------------------------------


def test_each_category_s_levels_are_drawn_from_the_levels_table(example: Written) -> None:
    distributions = part_of(example.text, "order_value", "distributions")
    for column in ("site", "channel", "priority", "order_date_day_of_week"):
        assert f"Rows by {column}" in distributions
    assert "Drawn from table:levels-order_value" in distributions
    harbour = re.search(r"<title>harbour: ([\d,]+) rows", distributions)
    assert harbour is not None
    levels = artifact_of(example.inputs, "table:levels-order_value").data
    rows = levels.loc[(levels["column"] == "site") & (levels["level"] == "harbour"), "rows"]
    assert int(harbour.group(1).replace(",", "")) == int(rows.iloc[0])


def test_each_measure_s_fits_come_as_read_then_transformed(example_full: Written) -> None:
    distributions = part_of(example_full.text, "order_value", "distributions")
    fitted = re.findall(r"<b>table:fits-order_value-([a-z_]+)</b>", distributions)
    for column in ("order_value", "distance_km", "travel_minutes", "fuel_cost"):
        assert fitted[fitted.index(column) + 1] == f"{column}_log", fitted
    assert "<b>table:quantiles-order_value</b>" in distributions
    assert "<b>table:box-order_value-site</b>" in distributions


def test_each_weekly_control_chart_is_drawn_with_its_unusual_weeks_said(
        example: Written) -> None:
    distributions = part_of(example.text, "order_value", "distributions")
    for chart_id in ("graph:control-chart-order_value",
                     "graph:control-chart-order_value-distance_km"):
        assert f"<b>{chart_id}</b>" in distributions
    assert html.escape("Unusual against this process's own spread: the week of") in (
        distributions)
    assert "not from specification limits" in distributions


# --- Predictors ranked, associations, collinearity --------------------------------------------


def test_the_predictors_are_ranked_by_effect_size_each_opening_to_its_claim(
        example_full: Written) -> None:
    ranked = part_of(example_full.text, "order_value", "ranked")
    assert "graph:effect-sizes-order_value" in ranked
    ranking = artifact_of(example_full.inputs, "table:tests-ranked-order_value").data
    lines = re.findall(r"<summary>(\d+)\. ([^:<]+):", ranked)
    declared = [name for hypothesis in HYPOTHESES if hypothesis["target"] == "order_value"
                for name in hypothesis["predictors"]]
    # The declared hypotheses are ranked apart, first; then the exploratory Predictors.
    assert {name for _, name in lines[:len(declared)]} == set(declared)
    assert lines[len(declared):] == [(str(rank), name) for rank, name in zip(
        ranking["rank"], ranking["predictor"], strict=True)]
    assert "Assumptions checked" in ranked
    late = part_of(example_full.text, "late", "ranked")
    assert "one_proportion" in late
    assert re.search(r"<summary>1\. site: [^<]* 13\.\d+ percentage points \(95\.0% CI", late), (
        "a yes/no Target's share is written in percentage points")


def test_a_yes_no_target_s_ranking_says_how_an_odds_ratio_s_interval_is_chosen(
        example: Written) -> None:
    sentence = ("An odds ratio's interval is exact where a group has under 10 yes or under 10 "
                "no, else Woolf's log interval, which is close to the exact one there and "
                "quick at any size; each claim says which.")
    # Each claim's own odds ratio interval is held in test_suite_tests.py: the example has no
    # Predictor of two levels for late, so its claims carry no odds ratio.
    assert sentence in shown(part_of(example.text, "late", "ranked"))
    assert 'href="#guide-odds-ratio"' in part_of(example.text, "late", "ranked")
    assert sentence not in shown(part_of(example.text, "order_value", "ranked"))


def test_each_target_shows_its_difference_where_a_predictor_is_missing_and_the_ledger_lists_it(
        example: Written) -> None:
    ledger = shown(section_of(example.text, "test-ledger"))
    claims = [claim for result in example.inputs.earlier.values() for claim in result.claims]
    for target, predictor in MISSINGNESS_FOUND:
        artifact_id = artifact_id_of("test:missingness", target, predictor)
        (claim,) = [claim for claim in claims if artifact_id in claim.citations]
        written = shown(section_of(example.text, report.target_anchor_of(target)))
        assert f"Rows missing {predictor} " in written, (target, predictor)
        estimate = text.number_text(abs(claim.estimate))
        low, high = (text.number_text(abs(bound)) for bound in claim.interval)
        assert estimate in written, (target, predictor)
        assert low in written and high in written, (target, predictor)
        assert text.number_text(claim.estimate) in ledger, (target, predictor)
    late = shown(section_of(example.text, report.target_anchor_of("late")))
    assert re.search(r"Rows missing distance_km_log are late [\d.,]+ points (more|less) often",
                     late)


def test_a_target_s_named_units_are_written_in_its_report(example: Written) -> None:
    # 0.2 ticket 19 Q16: the Run file names order_value's units, "dollars". (A model's
    # back-transform, "back to order_value's units", names its scale, not its units.)
    for key in ("ranked", "leads"):
        written = shown(part_of(example.text, "order_value", key))
        assert "dollars" in written and "in order_value's units" not in written


def test_a_ranked_line_says_where_its_test_and_the_rank_test_disagree(
        example: Written) -> None:
    ranked = part_of(example.text, "order_value", "ranked")
    summaries = [html.unescape(summary)
                 for summary in re.findall(r"<summary>(.*?)</summary>", ranked)]
    lines = {re.sub(r":.*", "", line): line for line in summaries}
    ranking = artifact_of(example.inputs, "table:tests-ranked-order_value").data
    titles = {test.name: test.title for test in suite_tests.TESTS}
    disagreeing = ranking[ranking["tests agree"].isin([False])]
    agreeing = ranking[ranking["tests agree"].isin([True])]
    assert len(disagreeing) >= 1 and len(agreeing) >= 1
    cutoff = intervals.level_text(intervals.significance_level_of(0.95))
    for row in disagreeing.to_dict("records"):
        line = lines[f"{row['rank']}. {row['predictor']}"]
        assert line.endswith(
            f"; {titles[row['test']]} and {titles[row['rank test']]} have original p-values "
            f"on opposite sides of the {cutoff} cutoff"), line
    for row in agreeing.to_dict("records"):
        assert "opposite sides" not in lines[f"{row['rank']}. {row['predictor']}"]
    assert (f"original p-value below the {cutoff} cutoff and one at or above it"
            in shown(ranked))
    assert "<th>p-value</th>" not in ranked and "<th>rank test p-value</th>" not in ranked
    row = disagreeing.iloc[0].to_dict()
    assert "opposite sides of the 1.0% cutoff" in report_explore_grid._ranked_line(
        row, False, 0.99)
    assert "below the 1.0% cutoff" in report_explore_grid._disagreements_sentence(
        [artifact_of(example.inputs, "table:tests-ranked-order_value")], 0.99)


def test_the_associations_are_drawn_and_collinearity_shows_its_pruning_decision(
        example: Written) -> None:
    assert "graph:associations-order_value" in part_of(example.text, "order_value",
                                                       "associations")
    collinearity = part_of(example.text, "order_value", "collinearity")
    assert 'id="proposal-prune_3a_order_5f_value' in collinearity
    assert "table:condition-indices-order_value" in collinearity


# --- Models -----------------------------------------------------------------------------------


def test_every_model_s_misses_are_drawn_against_the_baseline_full_and_pruned(
        example: Written) -> None:
    models = part_of(example.text, "order_value", "models")
    assert "<b>graph:model-scores-order_value</b>" in models
    assert "of order_value by model, on the Validation part" in models
    for model in ("ols (full)", "ols (pruned)", "baseline (full)"):
        assert f"<title>{model}" in models
    assert "<title>quantile_p90" not in models
    assert "The pruned models read" in models


def test_the_models_say_once_that_their_overall_scores_are_weighted(example: Written) -> None:
    for target in TARGETS:
        models = part_of(example.text, target, "models")
        said = f"<p>{html.escape(steps_explore_model_rows.WEIGHTS_SENTENCE)}</p>"
        assert models.count(said) == 1, target
    scores = artifact_of(example.inputs, "table:model-scores-order_value")
    assert steps_explore_model_rows.WEIGHTS_SENTENCE in scores.caption


def test_no_model_is_ranked_by_a_mean_alone(example: Written) -> None:
    for target, measures in (("order_value", ("Median miss", "90th-percentile miss")),
                             ("late", ("AUC", "Calibration"))):
        models = part_of(example.text, target, "models")
        for measure in measures:
            assert measure in models
    # A number Target's mean errors sit beside its medians, which lead, and the page says why.
    models = shown(part_of(example.text, "order_value", "models"))
    assert models.index("median and 90th-percentile miss") < models.index(
        "mean absolute error")
    assert "so the medians lead" in models
    assert 'href="#guide-why-no-mean-for-skewed-data"' in part_of(example.text, "order_value",
                                                                  "models")


def test_the_model_checks_show_their_reasons_and_decided_proposals_inline(
        example: Written) -> None:
    models = part_of(example.text, "order_value", "models")
    assert 'id="proposal-model_3a_order_5f_value_3a_gamma_5f_regression"' in models
    # The models step waits for its Decisions (0.2 ticket 19, Q8), so no model Proposal is
    # left open: the run's accept_all at that stop accepted each one.
    assert "Open: waiting for its Decision" not in models
    assert "<b>Accepted in bulk, by run.accept_all(),</b>" in models
    # Every check of order_value proposes its model, channel's missing level taking its list to
    # 20 terms (elastic net's); late's random forest isn't.
    assert "<b>random_forest</b>, not proposed" in part_of(example.text, "late", "models")
    assert "<code>order_value</code>" in models


# --- Segments, Leads and the Confirmation part ------------------------------------------------


# --- The leaderboard -------------------------------------------------------------------------

# The planted lone winner's sentence: the family holding slots 2 to 9 named, then the winner,
# the only one of its family in the top 10.
LONE_WINNER_SENTENCE = (r"boosted trees[^.]*slots 2 to 9[^.]*knn \(full\)[^.]*the only one of "
                        r"its family in the top 10, and may be tuned to these rows")


def with_leaderboard(inputs: StepInputs, artifact_id: str, board: pd.DataFrame) -> StepInputs:
    """A copy of `inputs` whose leaderboard `artifact_id` holds `board`, whichever step made
    it."""
    planted = copy.deepcopy(inputs)
    for step, result in planted.earlier.items():
        if artifact_id in [item.id for item in result.artifacts]:
            planted.earlier[step] = dataclasses.replace(result, artifacts=[
                dataclasses.replace(item, data=board) if item.id == artifact_id else item
                for item in result.artifacts])
            return planted
    raise AssertionError(f"no step made {artifact_id}")


def planted_models_part(example: Written,
                        candidates: list[tuple[str, str, float, float, float]], name: str,
                        size: int = 10) -> tuple[Written, str]:
    """The example's Report written again with order_value's leaderboard ranked from the
    planted `candidates` and the Run file's leaderboard at `size` slots, and the text of
    order_value's models part."""
    board = segments.leaderboard_of(number_candidates(candidates), size=size, yes_no=False)
    planted = with_leaderboard(example.inputs, artifact_id_of("table:leaderboard",
                                                               "order_value"), board)
    planted.run_file["suite"]["leaderboard"] = size
    written = written_again(example, planted, name)
    return written, shown(part_of(written.text, "order_value", "models"))


@pytest.mark.parametrize("target", TARGETS)
def test_each_target_s_models_show_its_leaderboard_and_each_family_s_best(
        example: Written, target: str) -> None:
    models = part_of(example.text, target, "models")
    labels = [""]
    if target == "priority":
        labels = ["Low", "Medium", "High"]
    for label in labels:
        board_id = artifact_id_of("table:leaderboard", target, label)
        assert board_id in models, "every candidate, in its Data packet table"
        board = artifact_of(example.inputs, board_id).data
        assert str(board["model"].iloc[0]) in shown(models)
        if board.loc[board["slot"] > 1, "tied_with_winner"].astype(bool).any():
            assert "tied with the winner" in shown(models)
            assert "the Validation part can't rank them" in shown(models)
    assert "each family's best" in shown(models).lower()
    assert 'href="#guide-leaderboard"' in models


def test_a_planted_lone_winner_shows_its_ties_family_bests_and_its_sentence(
        example: Written) -> None:
    written, models = planted_models_part(example, LONE_WINNER, "lone-winner.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert re.search(r"the top 6 are within each other's intervals; the Validation part "
                     r"can't rank them", models, re.IGNORECASE)
    assert models.count("tied with the winner") >= 5, "slots 2 to 6 each marked"
    assert re.search(LONE_WINNER_SENTENCE, models, re.IGNORECASE)
    assert "boosted 9" in models
    assert "forest a" in models, "the forests' best, past slot 10"
    assert "forest b" not in models, "slot 12, neither shown nor its family's best"


def test_a_winner_whose_family_holds_another_top_slot_gets_no_lone_winner_sentence(
        example: Written) -> None:
    # The winner's family holds slot 2 too, and no interval reaches the winner's.
    shared = [(model, "neighbours" if model == "boosted 2" else family, median, median - 0.05,
               median + 0.05) for model, family, median, _, _ in LONE_WINNER]
    written, models = planted_models_part(example, shared, "shared-family.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert "may be tuned to these rows" not in models
    assert "can't rank them" not in models


def test_the_leaderboard_shows_as_many_slots_as_the_run_file_names(
        example: Written) -> None:
    written, models = planted_models_part(example, LONE_WINNER, "five-slots.html", size=5)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert "boosted 5" in models
    assert "boosted 6" not in models, "slot 6, past the 5 the Run file names"
    assert re.search(r"slots 2 to 5[^.]*the only one of its family in the top 5", models)



# --- The search beside the plain fit ----------------------------------------------------------

# What the Report says where the winner's gain over the plain fit has an interval holding 0.
NOT_CONFIRMED = ("the search's gain wasn't confirmed: the plain fit does about as well on the "
                 "Confirmation part")


def with_search_gain(inputs: StepInputs, low: float, high: float) -> StepInputs:
    """A copy of `inputs` whose Confirmation step compares order_value's leaderboard winner
    with its best plain fit at a gain from `low` to `high`."""
    planted = copy.deepcopy(inputs)
    board = artifact_of(planted, artifact_id_of("table:leaderboard", "order_value")).data
    plain = board.loc[board["plain_fit"].astype(bool), "model"].iloc[0]
    gain_id = artifact_id_of(SEARCH_GAIN, "order_value")
    gain = ArtifactData(id=gain_id, kind="table", title="The search's gain over the plain fit",
                        caption="The winner's gain over the plain fit on Confirmation.",
                        n=100, data=pd.DataFrame([{
                            "winner": board["model"].iloc[0], "plain_fit": plain,
                            "measure": "median_error", "gain": (low + high) / 2,
                            "gain_low": low, "gain_high": high}]))
    confirmation = planted.earlier["confirmation"]
    kept = [item for item in confirmation.artifacts if item.id != gain_id]
    planted.earlier["confirmation"] = dataclasses.replace(confirmation,
                                                          artifacts=[*kept, gain])
    return planted


def written_with_search_gain(example: Written, low: float, high: float, folder: Path
                            ) -> Written:
    """The Report written in `folder` from `with_search_gain(example.inputs, low, high)`,
    beside a copy of the example's Data packet holding the planted gain: the walks run with
    the search off, so their Confirmation writes no gain of its own."""
    planted = with_search_gain(example.inputs, low, high)
    packet = folder / PACKET_FOLDER
    shutil.copytree(example.report_file.parent / PACKET_FOLDER, packet)
    write_artifact(artifact_of(planted, artifact_id_of(SEARCH_GAIN, "order_value")), packet)
    report_file = folder / "report.html"
    text = report_explore.explore_report(planted).text
    report_file.write_text(text, encoding="utf-8")
    return Written(report_file=report_file, text=text, inputs=planted)


def test_a_search_gain_whose_interval_includes_0_is_said_not_confirmed(
        example: Written, tmp_path: Path) -> None:
    written = written_with_search_gain(example, -0.4, 0.9, tmp_path)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert NOT_CONFIRMED in confirmation
    assert "Checked on Confirmation" in confirmation


def test_a_confirmed_search_gain_says_nothing_of_the_plain_fit_doing_as_well(
        example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, 0.2, 0.9),
                            "gain-confirmed.html")
    assert NOT_CONFIRMED not in shown(part_of(written.text, "order_value", "confirmation"))


def test_the_leaderboard_shows_each_candidate_s_stage_choices_and_the_plain_fit(
        example: Written) -> None:
    candidates = number_candidates(LONE_WINNER)
    candidates["plain_fit"] = candidates["model"] == "ols (full)"
    for stage in search.stage_options_of("numeric"):
        candidates[stage] = "plain fit's"
    candidates["interactions"] = ["0" if plain else "10" for plain in candidates["plain_fit"]]
    board = segments.leaderboard_of(candidates, size=10, yes_no=False)
    planted = with_leaderboard(example.inputs, artifact_id_of("table:leaderboard",
                                                               "order_value"), board)
    written = written_again(example, planted, "stage-choices.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    models = part_of(written.text, "order_value", "models")
    after = models[models.index("The leaderboard of"):]
    top = after[after.index("<table"):after.index("</table>")]
    assert re.search(r"<th[^>]*>\s*interactions\s*</th>", top), "a stage's choice"
    assert "plain fit" in shown(top), "the plain fit's row, marked"


@pytest.mark.slow
def test_the_example_report_at_search_off_passes_every_honesty_check(
        example_full: Written) -> None:
    # The walks run with the search off (`example_explore_run`), so the full one is this run.
    assert read_content(example_full.report_file.parent)["suite"]["search"] == "off"
    report_file = example_full.report_file
    assert report_checks.problems_in_report(report_file, is_effects=False) == []
    assert NOT_CONFIRMED not in report_file.read_text(encoding="utf-8")

def test_segment_gaps_are_drawn_as_dots_for_every_view(example: Written) -> None:
    for target, views in (("order_value", 1), ("late", 1), ("priority", 3)):
        segments = part_of(example.text, target, "segments")
        graphs = re.findall(r'<svg[^>]*class="chart dots segment-gaps"[^>]*>.*?</svg>',
                            segments, re.DOTALL)
        assert len(graphs) == views, target
        for graph in graphs:
            assert "<rect" not in graph
            assert 'class="dot' in graph



def with_period_segment_columns(example: Written, columns: list[str]) -> StepInputs:
    """The example Report's inputs with saved Segment roles for its number Target."""
    earlier = dict(example.inputs.earlier)
    step = earlier["segments_and_leads"]
    artifacts = [dataclasses.replace(item, data=item.data | {"period_columns": columns})
                 if item.id == "profile:segments-order_value" else item
                 for item in step.artifacts]
    earlier["segments_and_leads"] = dataclasses.replace(step, artifacts=artifacts)
    return dataclasses.replace(example.inputs, earlier=earlier)


def test_an_explore_report_without_period_segments_is_unchanged_byte_for_byte(
        example: Written) -> None:
    rendered = report_explore.explore_report(with_period_segment_columns(example, [])).text
    assert rendered.encode("utf-8") == example.report_file.read_bytes()


def test_the_segments_report_explains_the_period_set_s_outside_level(example: Written) -> None:
    rendered = report_explore.explore_report(
        with_period_segment_columns(example, ["period"])).text
    section = part_of(rendered, "order_value", "segments")
    assert "Each level of a selected Period column is a separate Segment." in section
    assert "<code>outside</code> holds rows the saved Period set left without an assigned" in (
        section)
    assert "Each level of a selected Period column" not in part_of(rendered, "late", "segments")


def test_segments_under_the_floors_are_named_as_using_the_overall_model(
        example: Written) -> None:
    segments = part_of(example.text, "order_value", "segments")
    best = artifact_of(example.inputs, "table:best-models-order_value").data
    overall = best.loc[best["segment"] == "overall", "best_model"].iloc[0]
    assert f"use the overall model, {html.escape(overall)}" in segments
    unranked = best.loc[~best["ranked"] & (best["segment"] != "overall"), "segment"]
    assert html.escape(str(unranked.iloc[0]), quote=True) in segments


def test_each_lead_reads_in_ticket_21_s_wording_with_the_share_its_columns_close(
        example: Written) -> None:
    leads_part = part_of(example.text, "order_value", "leads")
    leads = artifact_of(example.inputs, "table:leads-order_value").data
    assert len(leads) >= 1
    opening = wording.LEAD_OPENING.split("{segment}")[0]
    for row in leads.to_dict("records"):
        assert row["sentence"].startswith(f"Partial Lead {opening}")
        assert row["sentence"].endswith(wording.LEAD_CLOSING)
        assert html.escape(row["sentence"], quote=True) in leads_part
    blocks = re.findall(r'<div class="lead numbers">(.*?)</div>', leads_part, re.DOTALL)
    assert len(blocks) == len(leads)
    first = leads.iloc[0]
    share = page.number_text(first["gap_closed_by_columns"])
    assert f"Share of the gap the columns close: {share}" in blocks[0]
    for block, problems in zip(blocks, leads["data_problems"], strict=True):
        said = "The data checks found no problem here."
        if isinstance(problems, str) and problems:
            said = f"Data problems: {html.escape(problems, quote=True)}"
        assert said in block
    assert "No Lead for late" in part_of(example.text, "late", "leads")


def test_the_confirmation_part_shows_its_openings_scores_and_claims(example: Written) -> None:
    for target in TARGETS:
        confirmation = part_of(example.text, target, "confirmation")
        opened = f"The Confirmation part was opened once for {target}"
        assert opened in confirmation
        assert f"graph:confirmation-scores-{target}" in confirmation
        sentences = re.findall(r"On the Confirmation part, [^<]*", confirmation)
        claims = [sentence for sentence in sentences if " predicts " in sentence]
        assert claims
        assert all(opened in claim for claim in claims)
        assert 'href="#guide-skill-against-baseline"' in confirmation
        scored_on = rf"of {target}[^<]* by model, on the (\w+) part"
        assert set(re.findall(scored_on, confirmation)) == {"Confirmation"}
    assert "graph:segments-confirmation-order_value" in part_of(example.text, "order_value",
                                                                "confirmation")


def test_a_target_of_classes_shows_each_model_s_confusion_matrix_on_both_parts(
        example: Written) -> None:
    for target in ("late", "priority"):
        models = part_of(example.text, target, "models")
        scores = artifact_of(example.inputs, f"table:model-scores-{target}").data
        for model in scores["model"].unique():
            assert f"<b>{artifact_id_of('table:confusion', target, model)}</b>" in models
        assert "most likely class" in models
        for entry in ("confusion-matrix", "accuracy-and-balanced-accuracy",
                      "precision-recall-f1", "log-loss"):
            assert f'href="#guide-{entry}"' in models, (target, entry)
        for measure in ("balanced_accuracy", "precision", "recall", "f1", "log_loss"):
            assert f">{measure}<" in models, (target, measure)
        confirmation = part_of(example.text, target, "confirmation")
        assert f"<b>table:confirmation-confusion-{target}-" in confirmation
        assert "error-percentiles" not in models + confirmation


def test_a_number_target_shows_its_mean_errors_r_squared_and_error_distributions(
        example: Written) -> None:
    models = part_of(example.text, "order_value", "models")
    for measure in ("mean_absolute_error", "root_mean_squared_error", "r_squared"):
        assert f">{measure}<" in models
    for entry in ("mae-and-rmse", "r-squared", "error-distribution", "freedman-diaconis-bins"):
        assert f'href="#guide-{entry}"' in models, entry
    assert "<b>table:error-percentiles-order_value</b>" in models
    best = artifact_of(example.inputs, "table:best-models-order_value").data
    for model in best["best_model"].unique():
        graph = artifact_id_of("graph:error-bins", "order_value", model)
        assert f"<b>{graph}</b>" in models
    assert "Freedman–Diaconis" in shown(models)
    confirmation = part_of(example.text, "order_value", "confirmation")
    assert "<b>table:confirmation-error-percentiles-order_value</b>" in confirmation
    assert "<b>graph:confirmation-error-bins-order_value-" in confirmation
    assert "confusion" not in models + confirmation


def test_the_chosen_models_scores_are_marked_checked_on_confirmation_never_primary(
        example: Written) -> None:
    for target in TARGETS:
        confirmation = part_of(example.text, target, "confirmation")
        assert '<span class="badge checked">Checked on Confirmation</span>' in confirmation
        assert "badge primary" not in confirmation
        assert "a primary claim" not in confirmation


# --- The Test ledger, numbers and escaping ----------------------------------------------------


def _tested_predictor_claims(example: Written) -> list[tuple[Claim, LedgerEntry]]:
    """The grid's main tests, named tests, and missingness findings that give p-values."""
    result = example.inputs.earlier["predictors_against_targets"]
    by_artifact = {entry.artifact_id: entry for entry in result.ledger_entries
                   if entry.adjusted_p_value is not None or
                   ((entry.artifact_id or "").startswith("test:named-") and
                    pd.notna(entry.p_value))}
    return [(claim, by_artifact[citation]) for claim in result.claims
            for citation in claim.citations if citation in by_artifact]


def test_the_example_s_tested_predictor_claims_link_their_own_p_values(
        example: Written) -> None:
    root = report_checks.tree_of(example.text)
    tested = _tested_predictor_claims(example)
    assert {entry.family for _, entry in tested} == {"declared", "exploratory"}
    assert any(entry.artifact_id.startswith("test:missingness-") for _, entry in tested)
    assert any(entry.artifact_id.startswith("test:named-") for _, entry in tested)
    assert all(claim.ledger_id for claim, _ in tested)
    assert len({claim.ledger_id for claim, _ in tested}) == len(tested)
    for claim, entry in tested:
        blocks = claim_blocks_of(root, claim.text)
        assert blocks, claim.text
        for block in blocks:
            assert_claim_ledger_row(root, block, entry)
            if entry.adjusted_p_value is not None:
                adjustment = (r"after Holm's adjustment over [\d,]+ declared hypothes(?:is|es)"
                              if claim.primary else r"after Benjamini-Hochberg over [\d,]+ "
                              r"tests?")
                assert re.search(adjustment, report_checks.text_of(block))


@pytest.mark.slow
def test_a_claim_finishes_its_interval_and_n_with_the_ledgers_p_value(
        example_at_99: Written) -> None:
    root = report_checks.tree_of(example_at_99.text)
    tested = _tested_predictor_claims(example_at_99)
    tiny = [(claim, entry) for claim, entry in tested
            if entry.p_value is not None and entry.p_value < 0.001
            and claim.interval is not None
            and claim.effect_in_units is not None and claim.units == "dollars"
            and claim.interval[0] != float("-inf") and claim.interval[1] != float("inf")]
    assert tiny
    claim, _ = tiny[0]
    blocks = claim_blocks_of(root, claim.text)
    assert blocks
    for block in blocks:
        sentence = report_checks.text_of(block)
        assert re.search(r"\(99(?:\.0)?% interval [^;]*, n = [\d,]+; p < 0\.001", sentence)


def test_a_test_of_a_found_segment_has_a_claim_with_its_p_values(example: Written) -> None:
    result = example.inputs.earlier["segments_and_leads"]
    root = report_checks.tree_of(example.text)
    summary = section_of(example.text, "summary")
    assert "tested Segment comparisons" in shown(summary)
    segment_tests = shown(part_of(example.text, "order_value", "segments"))
    assert "all rows on this part, including the Segment" in segment_tests
    assert "The test asks whether the Segment's share is higher." in segment_tests
    links = report.links_of(example.inputs, [])
    blocks = _segment_claim_blocks(root, links, example.inputs)
    assert blocks
    found_tests = {}
    for artifact in result.artifacts:
        if not artifact.id.startswith("table:segments-"):
            continue
        table = artifact.data
        found = table.loc[table["kind"].isin(["tree", "scan"]) & table["p_value"].notna()]
        for row in found.to_dict("records"):
            key = (row["rows"], row["p_value"], row["bh_adjusted_p_value"])
            found_tests.setdefault(key, set()).add(row["segment"])
    assert found_tests
    entries = [(entry, found_tests[(entry.n, entry.p_value, entry.adjusted_p_value)])
               for entry in result.ledger_entries
               if (entry.n, entry.p_value, entry.adjusted_p_value) in found_tests]
    assert entries
    for claim in result.claims:
        if claim.ledger_id is None:
            continue
        for entry, names in entries:
            if claim.n == entry.n and any(name in claim.text for name in names):
                anchor = links.ledger_anchors.get(claim.ledger_id)
                if anchor in blocks:
                    assert_claim_ledger_row(root, blocks[anchor], entry)
                    assert "treats the observed overall share as fixed" in claim.text
                    assert "treats the observed overall share as fixed" in entry.note
                    assert claim.text not in html.unescape(summary)
                    anchor = report.target_anchor_of(claim.target)
                    assert f'href="#{anchor}-segments"' in summary
                    return
    pytest.fail("No displayed claim links to a Test ledger row for a tested found Segment")


def _segment_claim_blocks(root: report_checks.Element, links: report.ReportLinks,
                           inputs: StepInputs) -> dict[str, report_checks.Element]:
    """Find every tested Segment Claim once, with a link to its own ledger row."""
    claims = inputs.earlier["segments_and_leads"].claims + inputs.earlier["confirmation"].claims
    anchors = []
    for claim in claims:
        test = links.ledger.get(claim.ledger_id)
        if test is not None and test.method == segments.SEGMENT_TEST_METHOD:
            anchors.append(links.ledger_anchors[claim.ledger_id])
    blocks = {}
    observed = Counter()
    for block in report_checks.elements_of(root):
        if block.tag != "li" or "claim" not in block.classes():
            continue
        (anchor,) = [element.attributes["href"][1:]
                     for element in report_checks.elements_of(block) if element.tag == "a"]
        observed[anchor] += 1
        blocks[anchor] = block
    expected = Counter(anchors)
    assert observed == expected
    assert set(observed) <= report_checks.ids_of(root)
    assert all(count == 1 for count in expected.values())
    return blocks


def test_segment_claim_routing_reads_citations_once_across_views(
        monkeypatch: pytest.MonkeyPatch) -> None:
    class CountedCitations(list):
        reads = 0

        def __iter__(self):
            self.reads += 1
            return super().__iter__()

    views = [str(index) for index in range(40)]
    claims = [Claim(text=f"Segment {index}", primary=False, n=30,
                    citations=CountedCitations(
                        [f"table:segments-value-{views[index % len(views)]}-linear"]))
              for index in range(400)]
    profile = ArtifactData(id=artifact_id_of(steps_explore.SEGMENTS_PROFILE, "value"),
                           kind="test result", title="", caption="", n=len(views),
                           data={"compared_models": {label: ["linear"] for label in views}})
    tables = [ArtifactData(id=f"table:segments-value-{label}-linear", kind="table", title="",
                           caption="", n=1, data=pd.DataFrame({"segment": ["overall"]}))
              for label in views]
    inputs = StepInputs(
        earlier={"segments_and_leads": StepResult(artifacts=[profile, *tables])}, run_file={})
    links = report.links_of(inputs, [])
    shown = []

    def group_html(model: str, table_id: str, routed: list[Claim],
                   links: report.ReportLinks) -> str:
        shown.append(routed)
        return ""

    monkeypatch.setattr(report_explore_segments, "_segment_group_html", group_html)
    by_table = report_explore._claims_by_table(claims)
    for label in views:
        view = report_explore_shared._View(label=label, whose=label, yes_no=True)
        report_explore_segments._segment_evidence_html(links, "value", view, by_table)
    assert shown == [claims[index::len(views)] for index in range(len(views))]
    assert sum(claim.citations.reads for claim in claims) == len(claims)


def test_the_segments_part_cites_only_the_segment_tables_its_step_wrote() -> None:
    scores = ArtifactData(id="table:model-scores-value", kind="table", title="", caption="",
                          n=2, data=pd.DataFrame(
                              {"class": ["", ""], "row": ["ols", "tree"],
                               "model": ["linear", "tree (with interactions)"]}))
    written = artifact_id_of("table:segments", "value", "", "linear")
    table = ArtifactData(id=written, kind="table", title="", caption="", n=10,
                         data=pd.DataFrame({"segment": ["overall"], "large_miss_share": [0.1]}))
    profile = ArtifactData(id=artifact_id_of(steps_explore.SEGMENTS_PROFILE, "value"),
                           kind="test result", title="", caption="", n=10,
                           data={"target": "value", "grouping": [],
                                 "discovery_models": {"": "linear"},
                                 "compared_models": {"": ["linear"]}})
    inputs = StepInputs(earlier={"models": StepResult(artifacts=[scores]),
                                 "segments_and_leads": StepResult(artifacts=[profile, table])},
                        run_file={})
    view = report_explore_shared._View(label="", whose="value", yes_no=False)
    shown = report_explore_segments._segment_evidence_html(report.links_of(inputs, []), "value",
                                                           view, {})
    assert f'data-artifact="{written}"' in shown
    assert "cite-missing" not in shown, "a model scored without a Segment table isn't cited"


def test_a_tested_claims_figure_names_its_test_and_ledger_row_without_a_p_value(
        example: Written) -> None:
    section = part_of(example.text, "order_value", "ranked")
    (figure,) = [block for block in re.findall(r"<figure\b.*?</figure>", section, re.DOTALL)
                 if "graph:effect-sizes-order_value" in block]
    elements = report_checks.elements_of(report_checks.tree_of(figure))
    (caption,) = [element for element in elements if "figure-source" in element.classes()]
    (description,) = [element for element in elements if element.tag == "desc"]
    tested = [(claim, entry) for claim, entry in _tested_predictor_claims(example)
              if claim.target == "order_value" and claim.ledger_id]
    assert tested
    titles = {row.name: row.title for row in suite_tests.TESTS}
    for source in (caption, description):
        rendered = report_checks.text_of(source)
        assert any((entry.method in rendered
                    or titles.get(entry.method, entry.method) in rendered)
                   and claim.ledger_id in rendered
                   for claim, entry in tested), rendered
        assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", rendered)


def test_confirmation_model_score_intervals_have_no_p_value_or_ledger_link(
        example: Written) -> None:
    result = example.inputs.earlier["confirmation"]
    scores = [claim for claim in result.claims
              if "skill-against-baseline" in claim.guide_entries]
    assert scores
    root = report_checks.tree_of(example.text)
    row_ids = {element.attributes["id"] for element in report_checks.elements_of(root)
               if "ledger-row" in element.classes() and "id" in element.attributes}
    assert all(claim.interval is not None and claim.ledger_id is None for claim in scores)
    blocks = [element for element in report_checks.elements_of(root)
              if "claim" in element.classes()
              and "predicts" in report_checks.text_of(element)
              and "On the Confirmation part" in report_checks.text_of(element)]
    assert blocks
    for block in blocks:
        message = report_checks.text_of(block)
        assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", message)
        assert not any(element.attributes.get("href", "")[1:] in row_ids
                       for element in report_checks.elements_of(block) if element.tag == "a")


def test_every_ledger_method_links_its_guide_entry(example: Written) -> None:
    ledger = section_of(example.text, "test-ledger")
    for entry in ("two-way-anova", "one-proportion", "welch-anova", "games-howell"):
        assert f'href="#guide-{entry}"' in ledger
    assert '<td class="method">' in ledger
    assert not re.search(r'<td class="method">[^<]', ledger)


def test_the_report_writes_its_numbers_with_a_true_minus(example: Written) -> None:
    models = part_of(example.text, "order_value", "models")
    assert re.search(r'<td class="num">−\d', models)
    assert not re.search(r'<td class="num">-\d', example.text)


def test_a_level_built_to_break_a_page_is_escaped(example: Written) -> None:
    inputs = copy.deepcopy(example.inputs)
    levels = artifact_of(inputs, "table:levels-order_value").data
    levels.loc[levels["level"] == "harbour", "level"] = HOSTILE
    written = written_again(example, inputs, "hostile.html")
    assert HOSTILE not in written.text
    assert html.escape(HOSTILE, quote=True) in written.text
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


# --- One way per recurring choice -------------------------------------------------------------


def test_what_explore_read_writes_its_years_and_rows_as_every_number_a_person_reads(
        example: Written) -> None:
    profile = artifact_of(example.inputs, artifact_id_of(steps_explore.PROFILE, "late")).data
    read = shown(part_of(example.text, "late", "read"))
    years = text.duration_text(float(profile["years_of_history"]), "year")
    assert f"over {years} of history." in read
    training = text.number_text(profile["rows_by_part"]["training"])
    assert f"Training part ({training} rows)" in read


# --- The run's confidence level ---------------------------------------------------------------


@pytest.fixture(scope="module")
def example_at_99(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run at the confidence level 0.99, its bootstraps drawn
    `RESAMPLES` times."""
    folder = prepared_example(tmp_path_factory,
                              tmp_path_factory.mktemp("example-99") / "study")
    slug = "first-look-explore"
    first = new_explore_run(folder, TARGETS, slug=slug, hypotheses=[HYPOTHESIS],
                            grouping=["site"], suite_add=SUITE_ADD, units=UNITS)

    def set_the_level(content: dict[str, object]) -> None:
        content["objective"]["confidence"] = 0.99

    edit_run_file(first._folder, set_the_level)
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder).open_run(slug)))
    kept: list[StepInputs] = []
    with (inputs_kept(kept), fewer_resamples(), pytest.MonkeyPatch.context() as patch):
        patch.setattr(intervals, "MORE_RESAMPLES", RESAMPLES)
        go_to_the_end(opened[0], decide_warned)
    report_file = opened[0]._folder / "report.html"
    return Written(report_file=report_file, text=report_file.read_text(encoding="utf-8"),
                   inputs=kept[-1])


@pytest.mark.slow
def test_a_run_at_99_writes_its_level_and_never_95(example_at_99: Written) -> None:
    plain = shown(example_at_99.text)
    assert ("Every interval here is a 99.0% interval. Hypothesis tests are judged at 1.0%."
            in plain)
    # The Methods appendix's guide entries keep their worked examples' own "95%".
    assert "95.0%" not in report_checks.text_outside_methods_of(example_at_99.text)
    assert "99.0% CI" in plain and "99.0% interval" in plain


# --- A run narrowed by the Run file's suite.only ----------------------------------------------


def go_to_the_end_keeping_the_list(run: eh.run.Run) -> None:
    """Call `go` until the run is done, rejecting each model Proposal (so the run fits only
    the models its list names) and accepting the rest."""
    for _ in range(8):
        if "The run is done" in printed_by(run.go):
            return
        content = run_file.read_run_file(run._folder / "run.json")
        for proposal in content["proposals"]:
            if proposal["id"].startswith("model:") and proposal["id"] not in (
                    content["decisions"]):
                printed_by(lambda proposal_id=proposal["id"]: run.decide(
                    proposal_id, "reject", reason="The run fits only the models it names."))
        printed_by(run.accept_all)
        printed_by(lambda: decide_warned(run))
    raise AssertionError("The narrowed run never finished.")


@pytest.fixture(scope="module")
def narrowed(example_full: Written, tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run, copied and run again narrowed to the models NARROWED
    names."""
    folder = tmp_path_factory.mktemp("narrowed") / "study"
    shutil.copytree(example_full.report_file.parent.parent, folder)
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder).open_run("first-look-explore")))
    run = opened[0]
    edit_run_file(run._folder, lambda content: narrowed_run_file(content, NARROWED))
    kept: list[StepInputs] = []
    # The rerun reaches the Confirmation part again, which warns that it was opened twice.
    with inputs_kept(kept), fewer_resamples(), warnings.catch_warnings():
        warnings.filterwarnings("ignore", "The Confirmation part has now been opened",
                                UserWarning)
        go_to_the_end_keeping_the_list(run)
    report_file = run._folder / "report.html"
    return Written(report_file=report_file, text=report_file.read_text(encoding="utf-8"),
                   inputs=kept[-1])


def fitted_in(written: Written) -> list[str]:
    """The models of NARROWED that read some Target of the run's, by their Run file names."""
    types = {artifact_of(written.inputs, f"profile:explore-{target}").data["target_type"]
             for target in TARGETS}
    return [name for name in NARROWED
            if types & set(suite_models.model_row(name).target_types)]


def names_model(words: str, name: str) -> bool:
    """Whether `words` name the model `name`, by its Run file name or its title."""
    row = suite_models.model_row(name)
    return re.search(rf"(?<![a-z_]){re.escape(name)}(?![a-z_])", words) is not None or (
        row.title in words)


def test_a_narrowed_report_passes_every_honesty_check(narrowed: Written) -> None:
    assert report_checks.problems_in_report(narrowed.report_file, is_effects=False) == []


def test_a_narrowed_report_opens_saying_how_many_models_it_fit_and_which(
        narrowed: Written) -> None:
    summary = shown(section_of(narrowed.text, "summary"))
    match = re.search(r"This run fit (\d+) of (\d+) models: ([^.]*)", summary)
    assert match is not None, summary[:600]
    fitted = fitted_in(narrowed)
    assert int(match.group(1)) == len(fitted), "Poisson regression fits no Target, so isn't"
    assert int(match.group(2)) > len(fitted)
    for name in fitted:
        assert names_model(match.group(3), name), name
    assert not names_model(match.group(3), "poisson")
    assert wording.banned_phrases_in(match.group(0), is_effects=False,
                                     inside_conditional=False) == []


def test_every_comparison_in_a_narrowed_report_names_only_the_models_fitted(
        narrowed: Written) -> None:
    plain = shown(narrowed.text)
    fitted = set(fitted_in(narrowed)) | {"baseline"}
    for row in suite_models.MODELS:
        if row.name not in fitted:
            for set_name in ("full", "pruned"):
                assert f"{row.name} ({set_name})" not in plain, row.name
    for target in TARGETS:
        models = shown(part_of(narrowed.text, target, "models"))
        assert any(f"{name} (full)" in models for name in fitted - {"baseline"}), target


def test_a_narrowed_run_s_leads_are_still_found_worded_among_the_models_fit(
        narrowed: Written) -> None:
    leads_part = part_of(narrowed.text, "order_value", "leads")
    found = artifact_of(narrowed.inputs, "table:leads-order_value").data
    assert len(found) >= 1, "the planted Lead at harbour, among the models fit"
    for row in found.to_dict("records"):
        assert re.search(r"among the \d+ models fit", row["sentence"]), row["sentence"]
        assert html.escape(row["sentence"], quote=True) in leads_part


# --- Settings changed in the Run file ---------------------------------------------------------
# The models part opens with one line per setting the Run file's suite.settings changes from
# its default, and the model's name in each table carries a mark linking to that line.

CHANGED_SETTINGS = {"gradient_boosting": {"iterations": 300, "leaves": 31},
                    "shallow_tree": {"depth": 4}}
BOOSTING_LINE = "Gradient boosting: 300 iterations (default 100), set in the Run file."


@pytest.fixture(scope="module")
def with_settings(example_full: Written) -> Written:
    """The example's Report written again with gradient boosting's iterations and the shallow
    tree's depth changed in its Run file, and gradient boosting's leaves set to their
    default."""
    planted = copy.deepcopy(example_full.inputs)
    planted.run_file["suite"]["settings"] = copy.deepcopy(CHANGED_SETTINGS)
    return written_again(example_full, planted, "with-settings.html")


def line_anchor(models: str, line: str) -> str:
    """The id of the element holding `line` in the models part's HTML `models`."""
    start = page.escaped_text(line.split(":", 1)[0]) + ":"
    assert start in models, "the line is in the models part"
    at = models.index(start)
    ids = re.findall(r'id="([^"]+)"', models[:at])
    assert ids, "the line has an anchor"
    return ids[-1]


def test_a_report_with_settings_changed_passes_every_honesty_check(
        with_settings: Written) -> None:
    assert report_checks.problems_in_report(with_settings.report_file, is_effects=False) == []


@pytest.mark.parametrize("target", TARGETS)
def test_the_models_part_opens_with_one_line_per_changed_setting(with_settings: Written,
                                                                 target: str) -> None:
    models = part_of(with_settings.text, target, "models")
    read = shown(models)
    assert read.count(BOOSTING_LINE) == 1
    assert read.count("set in the Run file.") == 2, "leaves, set to its default, isn't changed"
    assert re.search(r"depth 4 \(default 3\), set in the Run file\.", read)
    scores = artifact_id_of("table:model-scores", target)
    assert models.index("set in the Run file.") < models.index(scores), "the part opens with it"


@pytest.mark.parametrize("target", TARGETS)
def test_each_table_marks_a_model_whose_setting_changed_linking_to_its_line(
        with_settings: Written, target: str) -> None:
    models = part_of(with_settings.text, target, "models")
    anchor = line_anchor(models, BOOSTING_LINE)
    assert with_settings.text.count(f'id="{anchor}"') == 1, "one anchor on the whole page"
    scores_at = models.index(artifact_id_of("table:model-scores", target))
    assert f'href="#{anchor}"' in models[scores_at:], "the scores table marks it"
    board = artifact_id_of("table:leaderboard", target, "Low" if target == "priority" else "")
    board_at = models.index(board)
    assert f'href="#{anchor}"' in models[board_at:], "the leaderboard marks it"


def test_a_run_of_every_default_states_no_setting(example: Written) -> None:
    assert "set in the Run file" not in shown(example.text)


def test_the_settings_lines_pass_the_banned_wording_check(with_settings: Written) -> None:
    read = shown(part_of(with_settings.text, "order_value", "models"))
    lines = re.findall(r"[^.]*set in the Run file\.", read)
    assert lines
    for line in lines:
        assert wording.banned_phrases_in(line, is_effects=False,
                                         inside_conditional=False) == []


# --- Fills ------------------------------------------------------------------------------------


FILL_SENTENCE = (r"filled with the Training median [\d.,]+ where missing \([\d,]+ rows\); "
                 r"distance_km_was_missing marks them")


@pytest.fixture(scope="module")
def with_fills(example_full: Written) -> Written:
    """The example's Report written again after its models step ran again with more of the
    example's values missing (`test_steps_explore.PLANTED_MISSING`) and the Run file's
    columns.fills filling distance_km with its median: order_value's models fill it, and
    late's, reading distance_km_log, would drop more than 10% of the Training part and
    propose a fill. Its own Data packet keeps the other steps' Artifacts and holds the rerun's
    model Artifacts and the graphs this Report drew."""
    content = read_content(example_full.report_file.parent)
    content["columns"]["fills"] = {"distance_km": "median"}
    planted = copy.deepcopy(example_full.inputs)
    planted.earlier["models"] = models_with_planted_missing(
        dataclasses.replace(planted, run_file=content))
    report_file = example_full.report_file.parent / "fills" / "with-fills.html"
    packet = report_file.parent / PACKET_FOLDER
    shutil.copytree(example_full.report_file.parent / PACKET_FOLDER, packet)
    for item in planted.earlier["models"].artifacts:
        write_artifact(item, packet)
    written = report_explore.explore_report(planted)
    for chart in written.charts:
        write_artifact(chart.artifact, packet, graph_css=chart.css)
    report_file.write_text(written.text, encoding="utf-8")
    return Written(report_file=report_file, text=written.text, inputs=planted)


def test_a_report_with_fills_passes_every_honesty_check(with_fills: Written) -> None:
    assert report_checks.problems_in_report(with_fills.report_file, is_effects=False) == []


def test_a_model_score_s_n_says_how_many_of_its_rows_hold_a_filled_value(
        with_fills: Written) -> None:
    models = shown(part_of(with_fills.text, "order_value", "models"))
    scores = artifact_of(with_fills.inputs, artifact_id_of("table:model-scores", "order_value"))
    stated = rf"n = {re.escape(text.number_text(scores.n))} rows \([\d,]+ with a filled value\)"
    assert re.search(stated, models), "the scores' n counts the rows holding a filled value"


def test_a_filled_predictor_s_lineage_says_its_fill_and_its_indicator(
        with_fills: Written) -> None:
    assert re.search(FILL_SENTENCE, shown(section_of(with_fills.text, "lineage")))


def test_a_fill_proposal_shows_in_its_target_s_models_part(with_fills: Written) -> None:
    models = part_of(with_fills.text, "late", "models")
    assert "<code>fill:late</code>" in models
    read = shown(models)
    assert "distance_km_log" in read
    assert "median" in read


def test_the_fills_link_their_guide_entry_once_the_guide_page_holds_it(
        with_fills: Written) -> None:
    links = report.links_of(with_fills.inputs, [])
    lacking = dataclasses.replace(links, guide_titles={
        name: title for name, title in links.guide_titles.items()
        if name != report_explore_models.FILL_ENTRY})
    without = report_explore_models._fills_html(with_fills.inputs, lacking, "late")
    assert without, "late's models propose a fill"
    assert all(report_explore_models.FILL_ENTRY not in part for part in without), (
        "no link opens an entry the guide page lacks")
    titles = links.guide_titles | {report_explore_models.FILL_ENTRY: "Filling missing values"}
    held = dataclasses.replace(links, guide_titles=titles)
    linked = "\n".join(report_explore_models._fills_html(with_fills.inputs, held, "late"))
    assert f'href="#guide-{report_explore_models.FILL_ENTRY}"' in linked


def test_the_fill_wording_passes_the_banned_wording_check(with_fills: Written) -> None:
    lineage = shown(section_of(with_fills.text, "lineage"))
    sentences = re.findall(FILL_SENTENCE, lineage)
    assert sentences
    for sentence in sentences:
        assert wording.banned_phrases_in(sentence, is_effects=False,
                                         inside_conditional=False) == []


# --- Model cards ------------------------------------------------------------------------------


def cards_of(inputs: StepInputs, target: str) -> dict[str, dict[str, object]]:
    """The Model cards explore's models step made for `target`, by id, as their data."""
    prefix = card_id_of(target, "") + "-"
    return {item.id: item.data for item in inputs.earlier["models"].artifacts
            if item.id.startswith(prefix)}


def test_each_target_s_model_cards_come_right_after_its_models() -> None:
    keys = [key for key, _ in report_explore.PARTS]
    assert keys[keys.index("models") + 1] == "cards"
    assert dict(report_explore.PARTS)["cards"] == "Model cards"


@pytest.mark.parametrize("target", TARGETS)
def test_each_model_s_card_is_shown_linking_its_json_copy(example: Written,
                                                         target: str) -> None:
    part = part_of(example.text, target, "cards")
    cards = cards_of(example.inputs, target)
    assert cards, target
    for card_id in cards:
        assert f'href="packet/model-card/{card_id.split(":", 1)[1]}.json"' in part, card_id


@pytest.mark.parametrize("target", TARGETS)
def test_each_card_s_predictors_link_their_lineage(example: Written, target: str) -> None:
    part = part_of(example.text, target, "cards")
    for card in cards_of(example.inputs, target).values():
        for entry in card["predictors"]:
            assert f'href="#{report.lineage_anchor_of(entry["name"])}"' in part, entry["name"]


def test_rote_group_count_is_named_and_linked_from_each_model_that_used_it(
        example: Written) -> None:
    part = part_of(example.text, "order_value", "cards")
    anchor = report.lineage_anchor_of("site_count")
    assert f'id="{anchor}"' in section_of(example.text, "lineage")
    elements = report_checks.elements_of(report_checks.tree_of(part))
    cards = [item for item in elements if "model-card" in item.classes()]
    fitted = [card for card in cards
              if "It reads no Predictor." not in report_checks.text_of(card)]
    assert fitted
    for card in fitted:
        links = {item.attributes.get("href") for item in report_checks.elements_of(card)}
        assert f"#{anchor}" in links


def test_a_closed_form_card_shows_its_formula_link_and_coefficients(example: Written) -> None:
    read = shown(part_of(example.text, "late", "cards"))
    card = cards_of(example.inputs, "late")[card_id_of("late",
                                                            "logit (full)")]
    profile = artifact_id_of(steps_explore.MODELS_PROFILE, "late")
    setup = artifact_of(example.inputs, profile).data
    generated = set()
    for feature in setup["features"]:
        generated.update(feature["names"])
    assert card["formula"] in read
    unavailable = []
    for entry in card["coefficients"]:
        term, coefficient = entry["term"], entry["coefficient"]
        assert math.isfinite(coefficient) and text.number_text(coefficient) in read, term
        low, high = entry["interval_low"], entry["interval_high"]
        if low is None and high is None:
            assert term in generated and coefficient == 0, term
            unavailable.append(term)
        else:
            assert low is not None and high is not None, term
            assert math.isfinite(low) and text.number_text(low) in read, term
            assert math.isfinite(high) and text.number_text(high) in read, term
    assert unavailable
    assert "An empty interval means it was unavailable for that coefficient." in read


def test_a_transformed_predictor_s_lambda_is_shown_on_its_card(example: Written) -> None:
    read = shown(part_of(example.text, "late", "cards"))
    assert "distance_km_log" in read
    assert "λ 0" in read


def test_the_shallow_tree_s_card_shows_each_of_its_rules(example: Written) -> None:
    read = shown(part_of(example.text, "order_value", "cards"))
    card = cards_of(example.inputs, "order_value")[
        card_id_of("order_value", "shallow_tree (full)")]
    for rule in card["rules"]:
        assert rule["rule"] in read, rule["rule"]


def test_a_card_shows_every_setting_with_its_default_beside_it(example_full: Written) -> None:
    read = shown(part_of(example_full.text, "order_value", "cards"))
    for setting in run_file.SETTINGS["gradient_boosting"].values():
        line = f"{setting.shown_as(setting.default)} (default {setting.default_text})"
        assert line in read, line


def test_a_card_with_no_formula_shows_its_permutation_importances_and_their_sample(
        example: Written) -> None:
    read = shown(part_of(example.text, "late", "cards"))
    card = cards_of(example.inputs, "late")[card_id_of("late",
                                                            "naive_bayes (full)")]
    assert "permutation importance" in read.lower()
    assert text.number_text(card["importances"]["sample"]["size"]) in read
    assert "Validation" in read
    for entry in card["importances"]["table"]:
        assert text.number_text(entry["importance"]) in read, entry["predictor"]


def test_a_narrowed_report_s_cards_say_suite_only_chose_their_models(narrowed: Written) -> None:
    for target in TARGETS:
        read = shown(part_of(narrowed.text, target, "cards"))
        assert "chosen by suite.only" in read, target


def test_a_default_report_s_cards_say_nothing_of_suite_only(example_full: Written) -> None:
    for target in TARGETS:
        assert "chosen by suite.only" not in shown(part_of(example_full.text, target, "cards"))
