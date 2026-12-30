"""The experiment Workflow's Report, `eda_helper/report_experiment.py`, written by the runner
at the end of an experiment run, as a person runs one: `go`, which runs every step, then the
Report.

The tests read a half fraction with aliased interactions, the replicated 2 x 2 factorial of
`test_steps_experiment.py`, temperature and pressure on cycle_time, its groups as planned and
alike before treatment; and a troubled A/B test of a new page on a yes/no Target, late, whose
groups came out 70 to 30 against a 50 to 50 plan, whose new group's machines were older before
treatment, and some of whose rows didn't get the page they were assigned.

What the Report must do: run its checks first and warn, never stop, when one fails; claim each
Factor's effect only inside "Since <factor> was assigned at random", with causal words nowhere
else, and never that clause for a column that wasn't assigned; say a claim is of being assigned
(intent to treat) where rows didn't get their assignment; give a yes/no Target's effects in
points; mark what no hypothesis declared exploratory and the declared ones adjusted by Holm's
method; name each Factor's best level; pass every Report check; and name no planning record.
"""

from __future__ import annotations

import html
import math
import re
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

import offline_policy
import report_checks
from test_report_overview import index_rows, published_index_problems, row_of
from test_report_run import how_this_run_ran_problems
from eda_helper import (designs, page, report, report_claims, report_experiment,
                        report_experiment_checks,
                        report_history, report_overview, report_topics, steps_experiment,
                        wording, workflows)
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.report_overview import Finding, WrittenFinding
from eda_helper.report_results import claims_of, ledger_entries_of
from test_report_describe import (headlines_not_drawn_in, sections_of,
                                  topic_pages_without_a_figure)
from test_report_explore import findings_section_of
from test_designs import LEVELS, fraction
from test_steps_experiment import (
    BALANCE_COLUMN,
    FACTORIAL_OBJECTIVE,
    FACTORIAL_SECTION,
    FACTORS,
    Experimented,
    experiment_run,
    factor_clause,
    factorial_runs,
    prepared_factorial,
)
from explore_walks import prepared_study

# What a planning record's name looks like, which nothing that ships names.
PLANNING_RECORD = re.compile(r"\b(?:D\d{2}|v0\db-\d+|v1b-\d+)\b|\bticket\b|work computer",
                             re.IGNORECASE)
# The troubled A/B test: its rows, the share the new page got against the plan's half, how
# much older its machines were before treatment, in standard deviations, and the share of its
# rows that didn't get the page.
TROUBLED_ROWS = 1_000
NEW_SHARE = 0.3
OLDER_BY = 1.0
MISSED_SHARE = 0.1
TROUBLED_OBJECTIVE = {
    "targets": [{"target": "late", "predictors": ["variant"], "better": "lower", "notes": ""}],
    "hypotheses": [{"target": "late", "predictors": ["variant"],
                    "claim": "The new page makes fewer orders late.", "direction": "two-sided",
                    "notes": ""}],
}
TROUBLED_SECTION = {"factors": ["variant"], "planned_shares": {"control": 0.5, "new": 0.5},
                    "balance_columns": [BALANCE_COLUMN], "compliance": "took_it"}
# The sample ratio check's warning, as the person reads it.
SRM_WARNING = "the groups' sizes differ from the plan more than chance allows"


def troubled_orders(seed: int = 11) -> pd.DataFrame:
    """An A/B test of a new page, 30% of its orders on the new page against a 50 to 50 plan;
    the new group's machines a standard deviation older before treatment; a tenth of the new
    group's orders never shown the page; late 30% of the time on the old page and 20% on the
    new."""
    rng = np.random.default_rng(seed)
    new = rng.random(TROUBLED_ROWS) < NEW_SHARE
    took_it = ~(new & (rng.random(TROUBLED_ROWS) < MISSED_SHARE))
    late = rng.random(TROUBLED_ROWS) < np.where(new & took_it, 0.2, 0.3)
    days = (pd.Timestamp("2024-01-01")
            + pd.to_timedelta(rng.integers(0, 360, TROUBLED_ROWS), "D"))
    return pd.DataFrame({
        "order_id": [f"o{number}" for number in range(TROUBLED_ROWS)],
        "order_date": days.strftime("%Y-%m-%d"),
        "variant": np.where(new, "new", "control"),
        BALANCE_COLUMN: np.round(rng.normal(5, 1, TROUBLED_ROWS) + OLDER_BY * new, 2),
        "took_it": took_it.astype(int), "late": late.astype(int)})


@pytest.fixture(scope="module")
def factorial(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    folder = prepared_factorial(tmp_path_factory.mktemp("factorial") / "study")
    return experiment_run(folder, "two-by-two", FACTORIAL_OBJECTIVE, FACTORIAL_SECTION,
                          report_experiment.experiment_report)


@pytest.fixture(scope="module")
def troubled(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    folder = prepared_study(tmp_path_factory.mktemp("troubled") / "study",
                            {"orders.csv": troubled_orders()})
    return experiment_run(folder, "new-page", TROUBLED_OBJECTIVE, TROUBLED_SECTION,
                          report_experiment.experiment_report)


@pytest.fixture(scope="module")
def aliased(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    rows = factorial_runs()
    half = fraction(len(rows) // 8, np.random.default_rng(12))
    rows[list(LEVELS)] = half[list(LEVELS)]
    rows["cycle_time"] = half["yield"]
    folder = prepared_study(tmp_path_factory.mktemp("aliased") / "study",
                            {"runs.csv": rows}, date_column="run_date")
    target = dict(FACTORIAL_OBJECTIVE["targets"][0], predictors=list(LEVELS))
    interaction = dict(FACTORIAL_OBJECTIVE["hypotheses"][0], predictors=FACTORS,
                       claim="Temperature and pressure interact.")
    objective = dict(FACTORIAL_OBJECTIVE, targets=[target],
                     hypotheses=[*FACTORIAL_OBJECTIVE["hypotheses"], interaction])
    return experiment_run(folder, "half", objective, {"factors": list(LEVELS)},
                          report_experiment.experiment_report)


def unplanned_clause(factor: str) -> str:
    """How a claim about `factor` opens where the groups' sizes don't fit the plan."""
    return wording.UNPLANNED_CLAUSE.format(factor=factor)


def report_text(experimented: Experimented) -> str:
    return report_checks.published_text(experimented.run_folder)


def topic(experimented: Experimented, key: str) -> str:
    path = report_checks.topic_path(experimented.run_folder, key)
    return shown_text(path.read_text(encoding="utf-8"))


def shown_text(text: str) -> str:
    """The text the Report shows outside its Methods appendix, its spaces made single."""
    return re.sub(r"\s+", " ", html.unescape(report_checks.text_outside_methods_of(text)))


def sentences_of(text: str) -> list[str]:
    """Each sentence the Report shows outside its Methods appendix."""
    return wording.SENTENCE_END.split(shown_text(text))


def problems_but_wording(report_file: Path) -> list[str]:
    """Every Report check but the banned wording, which an experiment's Report is held to with
    its Factors named (`banned_in`)."""
    folder = report_checks.publication_folder(report_file.parent)
    text = report_checks.published_text(report_file.parent)
    pages = [path.read_text(encoding="utf-8") for path in [report_file, *folder.glob("*.html")]]
    return [*report_checks.unresolved_citations_in(text, folder),
            *report_checks.numbers_without_n_in(text),
            *report_checks.bars_off_zero_in(text),
            *report_checks.stretched_bars_in(text),
            *report_checks.methods_without_guide_links_in(text),
            *report_checks.predictors_without_lineage_links_in(text),
            *(problem for content in pages for problem in page.problems_in_page(content)),
            *(problem for content in pages for problem in (
                *report_checks.headlines_with_pointers_in(content),
                *report_checks.interval_names_in(content))),
            *(problem for path in folder.glob("*.html") for problem in
              report_checks.views_alike_in(path.read_text(encoding="utf-8"))),
            *offline_policy.external_references(text)]


def banned_in(experimented: Experimented, factors: list[str]) -> list[str]:
    """The banned wording the Report shows outside its Methods appendix, read as an experiment
    run's text whose Factors are `factors`."""
    return wording.banned_phrases_in(shown_text(report_text(experimented)), is_effects=False,
                                     inside_conditional=False, factors=factors)


# --- Every Report check -----------------------------------------------------------------------


@pytest.mark.parametrize("which", ["factorial", "troubled", "aliased"])
def test_the_report_passes_every_report_check(which: str,
                                              request: pytest.FixtureRequest) -> None:
    experimented: Experimented = request.getfixturevalue(which)
    assert problems_but_wording(report_checks.report_path(experimented.run_folder)) == []
    assert banned_in(experimented, experimented.section["factors"]) == []
    assert not PLANNING_RECORD.search(shown_text(report_text(experimented)))


def test_saved_experiment_publishes_six_topics_without_a_holdout(
        factorial: Experimented) -> None:
    plan = report_experiment.experiment_report(factorial.inputs)
    assert isinstance(plan, report.ReportPlan)
    assert plan.graph_seconds is not None
    overview = report_checks.report_path(factorial.run_folder).read_text(encoding="utf-8")
    for key in ("experimental_design", "design_integrity", "hypothesis_testing",
                "effect_estimation", "interactions", "diagnostics"):
        assert f"{key}.html" in overview
        assert topic(factorial, key)
    assert "residual" in topic(factorial, "diagnostics").lower()
    for key in ("split", "confirmation"):
        assert not report_checks.topic_path(factorial.run_folder, key).exists()


def test_aliases_follow_the_interactions_they_limit(aliased: Experimented) -> None:
    overview = report_checks.report_path(aliased.run_folder).read_text(encoding="utf-8")
    assert "temperature x pressure is aliased with speed x catalyst" in shown_text(overview)
    assert factor_clause("temperature") in shown_text(overview)
    assert "temperature x pressure (declared)" in shown_text(overview)
    assert "No principal findings" not in shown_text(overview)
    assert re.search(r'href="[^"]+#ledger-\d+">Test ledger row', overview)
    for key in ("experimental_design", "interactions", "hypothesis_testing",
                "effect_estimation"):
        shown = topic(aliased, key)
        assert "temperature x pressure is aliased with speed x catalyst" in shown
        assert "read as one" in shown
    effects = topic(aliased, "effect_estimation")
    assert "Holm" in effects
    assert "Benjamini-Hochberg" in effects
    assert "Exploratory" in effects[:effects.index(factor_clause("speed"))]
    assert effects.count("Test ledger row") >= 4


def test_one_factor_leaves_no_interactions_page(troubled: Experimented) -> None:
    overview = report_checks.report_path(troubled.run_folder).read_text(encoding="utf-8")
    assert "Inapplicable" in overview and "only one Factor" in overview
    # 10's beginner reader: naming a Factor after the run doesn't make it an assigned one.
    assert "Name a second Factor in experiment.factors to cover it" not in shown_text(overview)
    assert not report_checks.topic_path(troubled.run_folder, "interactions").exists()


def test_no_declarations_leave_only_exploratory_estimates(tmp_path: Path) -> None:
    folder = prepared_factorial(tmp_path / "study")
    objective = dict(FACTORIAL_OBJECTIVE, hypotheses=[])
    run = experiment_run(folder, "explore", objective, FACTORIAL_SECTION,
                         report_experiment.experiment_report)
    overview = report_checks.report_path(run.run_folder).read_text(encoding="utf-8")
    assert "Inapplicable" in overview and "no hypothesis" in overview
    assert not report_checks.topic_path(run.run_folder, "hypothesis_testing").exists()
    assert "objective.hypotheses" in report_checks.text_of(
        row_of(overview, "hypothesis_testing"))
    assert "Benjamini-Hochberg" in topic(run, "effect_estimation")


@pytest.mark.parametrize(("which", "topics", "reads", "fits"), [
    ("factorial", ["experimental_design", "hypothesis_testing"], 0, 0),
    ("factorial", ["effect_estimation", "interactions"], 1, 0),
    ("factorial", ["experimental_design", "design_integrity", "hypothesis_testing",
                   "effect_estimation", "interactions", "diagnostics"], 1, 1),
    ("troubled", ["diagnostics"], 0, 0),
])
def test_only_selected_plots_read_rows_and_only_numeric_diagnostics_refit(
        which: str, topics: list[str], reads: int, fits: int,
        request: pytest.FixtureRequest) -> None:
    inputs = request.getfixturevalue(which).inputs
    with (patch.object(steps_experiment, "open_clean_dataset",
                       wraps=steps_experiment.open_clean_dataset) as opened,
          patch.object(report_experiment, "fitted_effects",
                       wraps=report_experiment.fitted_effects) as fitted):
        plan = report_experiment.experiment_report(inputs)
        for key in topics:
            assert getattr(report_experiment, key)(inputs, replace(plan.links, drawn={}))
        assert opened.call_count == reads
        assert fitted.call_count == fits


# --- Claims inside the Factor clause ----------------------------------------------------------


def test_the_report_says_random_assignment_is_taken_as_stated(factorial: Experimented) -> None:
    # Random assignment can't be checked from the rows, so the Report says it reads it as the
    # Run file states it (the user's answer of 2026-12-09, Q22).
    assert "taken as stated" in shown_text(report_text(factorial))


@pytest.mark.parametrize(("outside", "said"), [
    (0, ""), (1, "1 of the {rows} rows is in no combination, since it has no value of"),
    (7, "7 of the {rows} rows are in no combination, since they have no value of")])
def test_the_design_says_how_many_rows_are_in_no_combination(
        factorial: Experimented, outside: int, said: str) -> None:
    # 0.6's ticket 30: the table's n and the sum of its rows differed with no word on why.
    links = report.links_of(factorial.inputs, [])
    cells = links.artifacts[steps_experiment.CELLS_ID]
    read = links.artifacts[steps_experiment.READ_ID]
    rows = int(cells.data["rows"].sum()) + outside
    links.artifacts[read.id] = replace(read, data={**read.data, "rows": rows})
    # The checks' page too, where the smaller count stands.
    for part in (report_experiment_checks.design_html(factorial.inputs.run_file["experiment"],
                                                      links),
                 report_experiment_checks.checks_html(links)):
        read_there = shown_text(part)
        if outside:
            assert said.format(rows=f"{rows:,}") in read_there
        assert ("in no combination" in read_there) == bool(outside)


def test_each_factor_s_claim_opens_with_its_clause(factorial: Experimented) -> None:
    sentences = sentences_of(report_text(factorial))
    for factor in FACTORS:
        assert any(sentence.startswith(factor_clause(factor)) for sentence in sentences), factor


def test_causal_words_appear_only_inside_the_factor_clause(factorial: Experimented) -> None:
    """Read with no Factor named, every causal word the Report holds is found; each sits in a
    sentence that opens with a Factor's clause."""
    shown = shown_text(report_text(factorial))
    assert wording.banned_phrases_in(shown, is_effects=False, inside_conditional=False,
                                     factors=FACTORS) == []
    for sentence in sentences_of(report_text(factorial)):
        if wording.banned_phrases_in(sentence, is_effects=False, inside_conditional=False):
            assert any(sentence.startswith(factor_clause(factor)) for factor in FACTORS), (
                sentence)


def test_a_column_that_was_not_assigned_never_opens_the_clause(factorial: Experimented) -> None:
    shown = shown_text(report_text(factorial))
    opened = set(re.findall(r"Since (.+?) was assigned at random", shown))
    assert opened <= set(FACTORS), opened
    assert factor_clause(BALANCE_COLUMN) not in shown


@pytest.fixture(scope="module")
def three_pressures(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    """The factorial with a third level of pressure, where temperature does nothing."""
    rows = factorial_runs()
    third = np.arange(len(rows)) % 3 == 0
    rows.loc[third, "pressure"] = "medium"
    rows.loc[third & (rows["temperature"] == "high"), "cycle_time"] += 4
    folder = prepared_study(tmp_path_factory.mktemp("three") / "study",
                            {"runs.csv": rows}, date_column="run_date")
    return experiment_run(folder, "two-by-three", FACTORIAL_OBJECTIVE, FACTORIAL_SECTION,
                          report_experiment.experiment_report)


def test_an_effect_read_at_one_level_of_another_factor_says_which(
        three_pressures: Experimented) -> None:
    """89: with interactions fitted, a Factor's effect is read at the first level of each other
    Factor of more than two levels, not averaged over them, and the Report didn't say so."""
    columns = open_clean_dataset(three_pressures.clean_folder)
    rows = pd.DataFrame({name: columns[name] for name in ["cycle_time", *FACTORS]})
    first = designs.design_of(columns, FACTORS).levels["pressure"][0]
    means = rows[rows["pressure"] == first].groupby("temperature", observed=True)[
        "cycle_time"].mean()
    [claim] = [claim for claim in three_pressures.inputs.earlier["experiment_effects"].claims
               if claim.text.startswith(factor_clause("temperature"))]
    assert abs(claim.estimate) == pytest.approx(abs(means["high"] - means["low"]))
    said = f"with pressure at {first}"
    assert said in claim.text
    plan = report_experiment.experiment_report(three_pressures.inputs)
    named = {finding.measure: finding.what for finding in plan.findings}
    assert said in named["temperature"]
    assert "with temperature at" not in named["pressure"], "a 2-level Factor is averaged over"
    effects = topic(three_pressures, "effect_estimation")
    assert "read at that Factor's first level" in effects
    assert "plain means" in effects, "why the two tables' differences are not the same"


def test_each_factor_s_best_level_is_named_inside_its_clause(factorial: Experimented) -> None:
    sentences = sentences_of(report_text(factorial))
    for factor in FACTORS:
        assert any(sentence.startswith(factor_clause(factor))
                   and re.search(r"\bbest\b", sentence) for sentence in sentences), factor


# Hsu's method by its own name, which holds "best" as a name, not as a verdict on a level.
HSU_METHOD = "multiple comparisons with the best"


def test_no_sentence_on_hsu_s_comparison_calls_a_level_best(factorial: Experimented) -> None:
    """06's beginner reader: "compared with its best level by Hsu's ..." sat over tables whose
    captions say no level is called best. A sentence on Hsu's comparison calls no level best,
    its method's name aside."""
    page_html = report_checks.topic_path(factorial.run_folder, "effect_estimation").read_text(
        encoding="utf-8")
    paragraphs = [" ".join(report_checks.text_of(element).split())
                  for element in report_checks.elements_of(report_checks.tree_of(page_html))
                  if element.tag == "p" and "Hsu" in report_checks.text_of(element)]
    named = [sentence for paragraph in paragraphs
             for sentence in wording.SENTENCE_END.split(paragraph) if "Hsu" in sentence]
    assert named
    for sentence in named:
        assert not re.search(r"\bbest\b", sentence.replace(HSU_METHOD, "")), sentence


@pytest.mark.parametrize("key", ["effect_estimation", "hypothesis_testing"])
def test_brief_says_changed_only_inside_the_factor_clause(
        factorial: Experimented, key: str) -> None:
    """06's beginner reader: Brief showed "moving priority from Low to High changed order_value
    by 78.07" with nothing saying why it may. A randomised Factor's effect is a change it made
    (D46), so each "changed" Brief shows sits in a sentence the Factor clause opens."""
    path = report_checks.topic_path(factorial.run_folder, key)
    brief = report_checks.seen_text_of(
        report_checks.in_view(path.read_text(encoding="utf-8"), "brief"))
    for sentence in wording.SENTENCE_END.split(brief):
        if re.search(r"\bchanged\b", sentence):
            assert re.search(r"Since \w+ was assigned at random, moving \w+ from", sentence), (
                sentence)


# --- Declared and exploratory -----------------------------------------------------------------


def test_the_declared_hypotheses_are_adjusted_by_holm_and_the_rest_marked_exploratory(
        factorial: Experimented) -> None:
    shown = topic(factorial, "hypothesis_testing")
    assert "Holm" in shown
    assert "best level of" not in shown
    interactions = topic(factorial, "interactions")
    assert "a check of the groups' sizes, not adjusted" not in interactions
    assert "Test ledger row" in interactions
    assert "temperature" in interactions and "pressure" in interactions
    assert re.search(r"\bexploratory\b", interactions, re.IGNORECASE)
    assert re.search("Benjamini.Hochberg", interactions)
    for hypothesis in FACTORIAL_OBJECTIVE["hypotheses"]:
        assert hypothesis["claim"] in shown, hypothesis["claim"]


# --- The checks, first, each a warning --------------------------------------------------------


def test_the_checks_come_before_any_effect(factorial: Experimented) -> None:
    # Both the reading order publication.json records and the index a reader follows.
    index = index_rows(report_checks.tree_of(overview_of(factorial)))
    named = [report_checks.text_of(row).strip() for row in index]
    places = {key: next(place for place, name in enumerate(named)
                        if name.startswith(report_topics.TOPICS[key].name))
              for key in ("experimental_design", "design_integrity", "hypothesis_testing",
                          "effect_estimation", "interactions")}
    assert max(places["experimental_design"], places["design_integrity"]) < min(
        places["hypothesis_testing"], places["effect_estimation"], places["interactions"])
    folder = report_checks.publication_folder(factorial.run_folder)
    order = list(report_history.publication_of(folder)["overview"]["questions"])
    checks = order.index("design_integrity")
    assert checks < order.index("effect_estimation")
    assert checks < order.index("hypothesis_testing")
    assert "sample ratio" in topic(factorial, "design_integrity").lower()
    for factor in FACTORS:
        assert factor_clause(factor) in topic(factorial, "effect_estimation")


def test_a_planned_experiment_s_checks_raise_no_warning(factorial: Experimented) -> None:
    shown = shown_text(report_text(factorial))
    assert SRM_WARNING not in shown
    assert "before treatment by" not in shown


def test_a_sample_ratio_mismatch_warns_and_the_run_reads_on(troubled: Experimented) -> None:
    shown = topic(troubled, "effect_estimation")
    assert SRM_WARNING in shown
    assert "check how rows were assigned before reading any effect" in shown
    assert -1 < shown.find(SRM_WARNING) < shown.find(unplanned_clause("variant"))


def test_groups_of_the_wrong_sizes_are_never_said_to_be_assigned_at_random(
        troubled: Experimented) -> None:
    """The small example's page said "Since channel was assigned at random" beside a check that
    says how the rows were assigned must be looked at first."""
    shown = shown_text(report_text(troubled))
    assert factor_clause("variant") not in shown
    assert not re.search(r"\bchanged late\b", shown)
    said = [sentence for sentence in sentences_of(report_text(troubled))
            if sentence.startswith(unplanned_clause("variant"))]
    assert any("late differs by" in each for each in said)
    assert any("best level of variant" in each for each in said)


def test_design_warnings_reach_the_declared_test_and_estimate(troubled: Experimented) -> None:
    for key in ("design_integrity", "hypothesis_testing", "effect_estimation"):
        shown = topic(troubled, key)
        assert SRM_WARNING in shown
        assert BALANCE_COLUMN in shown
        assert "intent to treat" in shown


def test_design_warnings_leave_each_topic_s_headline_near_its_top(
        troubled: Experimented) -> None:
    # Every warning stays on each Topic page, under a one-line summary, so the Brief and
    # Decide views reach the first Headline within about 60 words (report_checks' criterion 6).
    folder = report_checks.publication_folder(troubled.run_folder)
    for path in folder.glob("*.html"):
        html_text = path.read_text(encoding="utf-8")
        if "<h2" in html_text:
            assert report_checks.words_before_headline_in(html_text) == [], path.name
    assert SRM_WARNING in topic(troubled, "effect_estimation")


def test_groups_unlike_before_treatment_are_warned_of(troubled: Experimented) -> None:
    shown = shown_text(report_text(troubled))
    assert re.search(rf"{BALANCE_COLUMN} differs between \w+ and \w+ before treatment", shown)


def test_rows_that_missed_their_assignment_make_the_claim_intent_to_treat(
        troubled: Experimented) -> None:
    sentences = sentences_of(report_text(troubled))
    clause = unplanned_clause("variant")
    assert any(sentence.startswith(clause) and "intent to treat" in sentence
               for sentence in sentences)


def test_a_yes_no_target_s_effect_is_given_in_points(troubled: Experimented) -> None:
    sentences = sentences_of(report_text(troubled))
    assert any(sentence.startswith(unplanned_clause("variant")) and re.search(r"\bpoints?\b",
                                                                             sentence)
               for sentence in sentences)


# --- Principal findings, Headlines and each section's essential graph (D04, D06, D41, D43) ----


def findings_of(experimented: Experimented) -> list[Finding | WrittenFinding]:
    """The Principal findings experiment's Report leads its overview with."""
    return list(report_experiment.experiment_report(experimented.inputs).findings)


def overview_of(experimented: Experimented) -> str:
    return report_checks.report_path(experimented.run_folder).read_text(encoding="utf-8")


def same(first: float, second: float) -> bool:
    return math.isclose(first, second, rel_tol=1e-9, abs_tol=1e-12)


@pytest.mark.parametrize("which", ["factorial", "troubled", "aliased"])
def test_the_overview_leads_with_principal_findings_passing_the_shared_check(
        which: str, request: pytest.FixtureRequest) -> None:
    # Experiment opened on Prior exposure with no finding; its effects come with intervals.
    overview = overview_of(request.getfixturevalue(which))
    assert report_checks.principal_findings_problems_in(overview) == []
    assert report_claims.NO_FINDINGS not in findings_section_of(overview)


@pytest.mark.parametrize("which", ["factorial", "troubled"])
def test_every_principal_finding_is_a_result_of_the_run_in_report_claims_words(
        which: str, request: pytest.FixtureRequest) -> None:
    experimented: Experimented = request.getfixturevalue(which)
    findings = findings_of(experimented)
    assert findings
    # The run's results: its claims, and its Test ledger entries, an interaction's among them.
    claims = [result for result in [*claims_of(experimented.inputs),
                                    *ledger_entries_of(experimented.inputs)]
              if result.estimate is not None and result.interval is not None]
    shown = findings_section_of(overview_of(experimented))
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        assert finding.text == report_claims.finding_text(finding)
        assert " ".join(finding.text.split()) in shown
        # Its number and interval are a result the run's steps made, not one of its own.
        assert any(same(claim.estimate, finding.number)
                   and same(claim.interval[0], finding.interval[0])
                   and same(claim.interval[1], finding.interval[1])
                   for claim in claims), finding.text


def test_a_finding_says_it_was_not_checked_on_rows_set_aside(factorial: Experimented) -> None:
    # An experiment reads every eligible row and sets none aside (no Split, no Confirmation).
    findings = findings_of(factorial)
    assert findings
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        assert finding.how_sure.kind == "not checked"
        assert finding.how_sure.reason


def test_the_design_s_warnings_travel_with_each_finding(troubled: Experimented) -> None:
    # Assignment limitations stay with every reading of the experiment, its overview's too.
    findings = findings_of(troubled)
    assert findings
    assert SRM_WARNING in findings_section_of(overview_of(troubled))
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        assert any(SRM_WARNING in warning for warning in finding.warnings), finding.text


@pytest.mark.parametrize("which", ["factorial", "troubled"])
def test_each_section_with_a_headline_draws_its_number_and_interval(
        which: str, request: pytest.FixtureRequest) -> None:
    experimented: Experimented = request.getfixturevalue(which)
    plan = report_experiment.experiment_report(experimented.inputs)
    sections = sections_of(workflows.EXPERIMENT, experimented.inputs, plan.links)
    assert any(section.headline is not None for section in sections)
    assert headlines_not_drawn_in(sections) == []


@pytest.mark.parametrize("which", ["factorial", "troubled", "aliased"])
def test_each_topic_page_draws_its_essential_graph(which: str,
                                                   request: pytest.FixtureRequest) -> None:
    experimented: Experimented = request.getfixturevalue(which)
    assert topic_pages_without_a_figure(report_checks.report_path(experimented.run_folder),
                                        workflows.EXPERIMENT) == []


# --- Which findings lead, each line once, and the graphs (report-readability build 15) -------

# The aliased run's declared interaction, and the words of an alias line.
INTERACTION = "temperature x pressure"
ALIASED_WITH = "is aliased with"


def artifacts_of(experimented: Experimented) -> dict[str, object]:
    """Every Artifact the run's steps saved, by id."""
    return {artifact.id: artifact for step in experimented.inputs.earlier.values()
            for artifact in step.artifacts}


def test_the_aliased_run_leads_with_its_declared_interaction(aliased: Experimented) -> None:
    # 09's reader: the aliased run passed over the declared, large temperature x pressure
    # interaction for two null exploratory effects. A declared test's effect leads before an
    # exploratory one, an interaction's among them.
    findings = findings_of(aliased)
    assert all(isinstance(finding, report_overview.Finding) for finding in findings)
    declared = [finding.topic == "hypothesis_testing" for finding in findings]
    assert declared == sorted(declared, reverse=True), [finding.what for finding in findings]
    interaction = [finding for finding in findings if INTERACTION in finding.what]
    assert interaction, [finding.what for finding in findings]
    first, = interaction
    assert first.topic == "hypothesis_testing"
    table = artifacts_of(aliased)[first.evidence].data
    row = table[table["term"] == INTERACTION].iloc[0]
    assert same(float(row["effect"]), first.number)
    assert same(float(row["lower"]), first.interval[0])
    assert same(float(row["upper"]), first.interval[1])


def test_the_alias_lines_are_said_once_under_the_findings(aliased: Experimented) -> None:
    # 09's reader: the same 3 alias lines sat under every finding, 12 lines in all, about
    # interactions a main effect isn't. They are said once, under the list.
    findings = findings_of(aliased)
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        if " x " not in finding.what:
            assert not any(ALIASED_WITH in limitation for limitation in finding.limitations), (
                finding.what)
    assert "temperature x pressure is aliased with speed x catalyst" in findings_section_of(
        overview_of(aliased))


@pytest.mark.parametrize("which", ["factorial", "troubled", "aliased"])
def test_the_line_on_few_findings_agrees_with_the_table_it_points_to(
        which: str, request: pytest.FixtureRequest) -> None:
    # 09's reader: "Only 2 of this run's results came with both a number and its interval"
    # beside an effects table holding a third row with both, temperature x pressure.
    experimented: Experimented = request.getfixturevalue(which)
    findings = findings_of(experimented)
    if len(findings) >= report_claims.FEWEST_FINDINGS:
        assert "results came with both a number and its interval" not in (
            findings_section_of(overview_of(experimented)))
        return
    artifacts = artifacts_of(experimented)
    stated = 0
    for table_id in dict.fromkeys(finding.evidence for finding in findings):
        rows = artifacts[table_id].data
        stated += int((np.isfinite(rows["effect"].astype(float))
                       & np.isfinite(rows["lower"].astype(float))
                       & np.isfinite(rows["upper"].astype(float))).sum())
    assert len(findings) == stated, [finding.what for finding in findings]


@pytest.mark.parametrize("which", ["factorial", "troubled"])
def test_each_graph_lists_each_data_packet_file_once(which: str,
                                                     request: pytest.FixtureRequest) -> None:
    # 09's reader, stop 17: "Data packet: experiment-cells.svg · experiment-cells.csv ·
    # experiment-cells.csv".
    experimented: Experimented = request.getfixturevalue(which)
    report_file = report_checks.report_path(experimented.run_folder)
    folder = report_checks.publication_folder(experimented.run_folder)
    for path in [report_file, *folder.glob("*.html")]:
        content = path.read_text(encoding="utf-8")
        for files in re.findall(r'class="figure-files">Data packet: (.*?)</span>', content,
                                re.DOTALL):
            names = re.findall(r">([^<]+)</a>", files)
            assert len(names) == len(set(names)), (path.name, names)


def test_hypothesis_testing_draws_the_pareto_of_the_saved_effects(
        factorial: Experimented) -> None:
    # The Pareto of the effects is drawn from the saved table, with a zero line, where the
    # declared hypotheses are tested; the page no longer says it draws no graph of its own.
    content = report_checks.topic_path(factorial.run_folder,
                                       "hypothesis_testing").read_text(encoding="utf-8")
    assert "effects-pareto" in content
    assert "draws no graph of its own" not in shown_text(content)


def test_the_index_lists_every_topic_filled_or_with_its_reason(
        factorial: Experimented) -> None:
    """D11: experiment's small walk publishes an index listing every Topic, each linking its
    page or saying why this run didn't fill it and what would, naming the Workflow that
    fills a Topic experiment never does."""
    entry = report_checks.report_path(factorial.run_folder)
    assert published_index_problems(entry, "experiment") == []


def test_the_report_shows_how_this_run_ran(factorial: Experimented) -> None:
    """D12: experiment's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(factorial.run_folder, "experiment") == []
