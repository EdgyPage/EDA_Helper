"""explore's Report of the example Study at its full size and suite (`example_full`,
`explore_walks.written_example`, the explore full walk end to end reads, searched at the Run
file's default): the tests that need what the full example plants found, each Target's search
path, and the Report written again with suite settings changed (`with_settings`).
"""

from __future__ import annotations

import copy
import dataclasses
import html
import re

import pytest

import report_checks
from eda_helper import run_file, text, wording
from eda_helper.report_results import RUN_RECORD
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import (Decision)
from eda_helper.run_plan import warning_ledger_entries
from explore_walks import (read_content, TUTORIAL_HYPOTHESES, TUTORIAL_TARGETS, Written,
                           written_example)
from test_report_explore import (artifact_of,
                                 assert_each_lead_finding_says_what_confirmation_gave,
                                 assert_each_table_marks_the_changed_model,
                                 assert_each_topic_draws_its_essential_graph,
                                 assert_path_graph, assert_rung_rows,
                                 assert_the_overview_leads_with_principal_findings,
                                 assert_topic_order,
                                 assert_the_models_part_opens_with_each_changed_setting,
                                 DEPTH_LINE,
                                 assert_stage_tables, part_of, path_part,
                                 lead_findings_of, ledger_of, section_of, shown,
                                 WINNERS_CURSE, written_again)
from test_steps_explore_search import RUNGS_TABLE, SEARCH_PROFILE, STAGES_TABLE


@pytest.fixture(scope="module")
def example_full(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run and its Report, at its full size and suite: for the tests
    that need what it plants found."""
    return written_example(tmp_path_factory, tmp_path_factory.mktemp("example"))


# --- The checks every Report passes -----------------------------------------------------------


def test_topics_keep_the_targets_in_order(example_full: Written) -> None:
    assert_topic_order(example_full, TUTORIAL_TARGETS)


def test_the_overview_leads_with_principal_findings_passing_the_shared_check(
        example_full: Written) -> None:
    assert_the_overview_leads_with_principal_findings(example_full)


def test_the_lead_at_harbour_is_a_finding_saying_what_the_confirmation_part_gave(
        example_full: Written) -> None:
    # The prototypes' third finding: order_value's models miss most at harbour, a Lead found
    # on the Validation part; where the Confirmation part re-scored its Segment, the finding
    # says what it gave there (report-readability build 14).
    leads = lead_findings_of(example_full)
    assert any("harbour" in finding.text for finding in leads), [f.text for f in leads]
    assert_each_lead_finding_says_what_confirmation_gave(example_full)


def test_each_topic_draws_its_essential_graph(example_full: Written) -> None:
    assert_each_topic_draws_its_essential_graph(example_full)


# --- What explore read, and the Run plan ------------------------------------------------------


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
    run_record = inputs.earlier[RUN_RECORD]
    inputs.earlier[RUN_RECORD] = dataclasses.replace(
        run_record, ledger_entries=[*run_record.ledger_entries,
                                    *warning_ledger_entries(proposal, decision)])
    written = written_again(example_full, inputs, "warned.html")
    assert "site has one level over 95% of the rows." in section_of(written.text, "run-plan")
    assert html.escape(reason, quote=True) in ledger_of(written.text)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


# --- Distributions ----------------------------------------------------------------------------


def test_each_measure_s_fits_come_as_read_then_transformed(example_full: Written) -> None:
    distributions = part_of(example_full.text, "order_value", "distributions")
    fitted = re.findall(r"<b>table:fits-order_value-([a-z_]+)</b>", distributions)
    for column in ("order_value", "distance_km", "travel_minutes", "fuel_cost"):
        assert fitted[fitted.index(column) + 1] == f"{column}_log", fitted
    assert "<b>table:quantiles-order_value</b>" in distributions
    assert "<b>table:box-order_value-site</b>" in distributions


# --- Predictors ranked, associations, collinearity --------------------------------------------


def test_the_predictors_are_ranked_by_effect_size_each_opening_to_its_claim(
        example_full: Written) -> None:
    ranked = part_of(example_full.text, "order_value", "ranked")
    assert "graph:effect-sizes-order_value" in ranked
    ranking = artifact_of(example_full.inputs, "table:tests-ranked-order_value").data
    lines = re.findall(r"<summary>(\d+)\. ([^:<]+):", ranked)
    declared = [name for hypothesis in TUTORIAL_HYPOTHESES
                if hypothesis["target"] == "order_value" for name in hypothesis["predictors"]]
    # The declared hypotheses are ranked apart, first; then the exploratory Predictors.
    assert {name for _, name in lines[:len(declared)]} == set(declared)
    assert lines[len(declared):] == [(str(rank), name) for rank, name in zip(
        ranking["rank"], ranking["predictor"], strict=True)]
    assert "Assumptions checked" in ranked
    late = part_of(example_full.text, "late", "ranked")
    # The top Predictor can change with the eligible Training population.
    ranked_late = artifact_of(example_full.inputs, "table:tests-ranked-late").data
    assert set(ranked_late["ranked by"]) == {"the Target's units"}
    assert ranked_late["estimate"].abs().is_monotonic_decreasing
    top = ranked_late.iloc[0]
    predictor = re.escape(top["predictor"])
    points = re.escape(text.number_text(100 * top["estimate"]))
    first = rf"<summary>1\. {predictor}: [^<]* {points} percentage points \(95% interval"
    assert re.search(first, late), "a yes/no Target's share is written in percentage points"


# --- The search beside the plain fit ----------------------------------------------------------


def test_the_full_walk_searches_at_the_run_file_s_default(example_full: Written) -> None:
    default = run_file.starting_run_file("explore")["suite"]["search"]
    assert read_content(example_full.report_file.parent)["suite"]["search"] == default


@pytest.mark.slow
def test_the_example_report_at_the_default_search_passes_every_honesty_check(
        example_full: Written) -> None:
    report_file = example_full.report_file
    assert report_checks.problems_in_report(report_file, is_effects=False) == []


@pytest.mark.slow
def test_the_example_at_default_shows_each_target_s_search_path(
        example_full: Written) -> None:
    written = example_full
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    targets = [entry["target"] for entry in
               read_content(written.report_file.parent)["objective"]["targets"]]
    for target in targets:
        stages = artifact_of(written.inputs, artifact_id_of(STAGES_TABLE, target)).data
        rungs = artifact_of(written.inputs, artifact_id_of(RUNGS_TABLE, target)).data
        tried = artifact_of(written.inputs, artifact_id_of(SEARCH_PROFILE, target)).data
        part = path_part(written.text, target)
        assert_stage_tables(part, {
            stage: (sorted(set(rows["option"].astype(str))),
                    set(rows.loc[rows["chosen"].astype(bool), "option"].astype(str)))
            for stage, rows in stages.groupby("stage")})
        assert_rung_rows(part, [(row.model, row.rung, row.entered, row.went_on)
                                for row in rungs.itertuples()])
        assert_path_graph(part)
        first = rungs[rungs["rung"] == 1]["entered"].sum()
        assert tried["candidates"] == first, "every candidate entered the first round"
        assert WINNERS_CURSE.format(count=tried["candidates"]) in " ".join(
            shown(part).split()), target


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


def test_a_report_with_settings_changed_passes_every_honesty_check(
        with_settings: Written) -> None:
    assert report_checks.problems_in_report(with_settings.report_file, is_effects=False) == []


@pytest.mark.parametrize("target", TUTORIAL_TARGETS)
def test_the_models_part_opens_with_one_line_per_changed_setting(with_settings: Written,
                                                                 target: str) -> None:
    # Gradient boosting's leaves, set to their default, are not a change.
    assert_the_models_part_opens_with_each_changed_setting(with_settings, target,
                                                          [BOOSTING_LINE, DEPTH_LINE])


@pytest.mark.parametrize("target", TUTORIAL_TARGETS)
def test_each_table_marks_a_model_whose_setting_changed_linking_to_its_line(
        with_settings: Written, target: str) -> None:
    assert_each_table_marks_the_changed_model(with_settings, target, BOOSTING_LINE)


def test_the_settings_lines_pass_the_banned_wording_check(with_settings: Written) -> None:
    read = shown(part_of(with_settings.text, "order_value", "models"))
    lines = re.findall(r"[^.]*set in the Run file\.", read)
    assert lines
    for line in lines:
        assert wording.banned_phrases_in(line, is_effects=False,
                                         inside_conditional=False) == []


# --- Model cards ------------------------------------------------------------------------------


def test_a_card_shows_every_setting_with_its_default_beside_it(example_full: Written) -> None:
    read = shown(part_of(example_full.text, "order_value", "cards"))
    for setting in run_file.SETTINGS["gradient_boosting"].values():
        line = f"{setting.shown_as(setting.default)} (default {setting.default_text})"
        assert line in read, line


def test_a_default_report_s_cards_say_nothing_of_suite_only(example_full: Written) -> None:
    for target in TUTORIAL_TARGETS:
        assert "chosen by suite.only" not in shown(part_of(example_full.text, target, "cards"))
