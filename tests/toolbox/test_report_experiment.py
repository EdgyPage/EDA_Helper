"""The experiment Workflow's Report, `eda_helper/report_experiment.py`, written by the runner
at the end of an experiment run, as a person runs one: `go`, which runs every step, then the
Report.

The tests read two Reports, each made once for the file: the replicated 2 x 2 factorial of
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
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import offline_policy
import report_checks
from eda_helper import page, report_experiment, wording
from test_steps_experiment import (
    BALANCE_COLUMN,
    FACTORIAL_OBJECTIVE,
    FACTORIAL_SECTION,
    FACTORS,
    Experimented,
    experiment_run,
    factor_clause,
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


def report_text(experimented: Experimented) -> str:
    return (experimented.run_folder / "report.html").read_text(encoding="utf-8")


def shown_text(text: str) -> str:
    """The text the Report shows outside its Methods appendix, its spaces made single."""
    return re.sub(r"\s+", " ", html.unescape(report_checks.text_outside_methods_of(text)))


def sentences_of(text: str) -> list[str]:
    """Each sentence the Report shows outside its Methods appendix."""
    return wording.SENTENCE_END.split(shown_text(text))


def problems_but_wording(report_file: Path) -> list[str]:
    """Every Report check but the banned wording, which an experiment's Report is held to with
    its Factors named (`banned_in`)."""
    text = report_file.read_text(encoding="utf-8")
    return [*report_checks.unresolved_citations_in(text, report_file.parent),
            *report_checks.numbers_without_n_in(text),
            *report_checks.bars_off_zero_in(text),
            *report_checks.stretched_bars_in(text),
            *report_checks.methods_without_guide_links_in(text),
            *report_checks.predictors_without_lineage_links_in(text),
            *page.problems_in_page(text),
            *offline_policy.external_references(text)]


def banned_in(experimented: Experimented, factors: list[str]) -> list[str]:
    """The banned wording the Report shows outside its Methods appendix, read as an experiment
    run's text whose Factors are `factors`."""
    return wording.banned_phrases_in(shown_text(report_text(experimented)), is_effects=False,
                                     inside_conditional=False, factors=factors)


# --- Every Report check -----------------------------------------------------------------------


@pytest.mark.parametrize("which", ["factorial", "troubled"])
def test_the_report_passes_every_report_check(which: str,
                                              request: pytest.FixtureRequest) -> None:
    experimented: Experimented = request.getfixturevalue(which)
    assert problems_but_wording(experimented.run_folder / "report.html") == []
    assert banned_in(experimented, experimented.section["factors"]) == []
    assert not PLANNING_RECORD.search(shown_text(report_text(experimented)))


# --- Claims inside the Factor clause ----------------------------------------------------------


def test_the_report_says_random_assignment_is_taken_as_stated(factorial: Experimented) -> None:
    # Random assignment can't be checked from the rows, so the Report says it reads it as the
    # Run file states it (the user's answer of 2026-12-09, Q22).
    assert "taken as stated" in shown_text(report_text(factorial))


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


def test_each_factor_s_best_level_is_named_inside_its_clause(factorial: Experimented) -> None:
    sentences = sentences_of(report_text(factorial))
    for factor in FACTORS:
        assert any(sentence.startswith(factor_clause(factor))
                   and re.search(r"\bbest\b", sentence) for sentence in sentences), factor


# --- Declared and exploratory -----------------------------------------------------------------


def test_the_declared_hypotheses_are_adjusted_by_holm_and_the_rest_marked_exploratory(
        factorial: Experimented) -> None:
    shown = shown_text(report_text(factorial))
    assert "Holm" in shown
    assert re.search(r"\bexploratory\b", shown, re.IGNORECASE)
    for hypothesis in FACTORIAL_OBJECTIVE["hypotheses"]:
        assert hypothesis["claim"] in shown, hypothesis["claim"]


# --- The checks, first, each a warning --------------------------------------------------------


def test_the_checks_come_before_any_effect(factorial: Experimented) -> None:
    shown = shown_text(report_text(factorial))
    check = re.search(r"sample ratio", shown, re.IGNORECASE)
    claims = [shown.find(factor_clause(factor)) for factor in FACTORS]
    assert check is not None
    assert all(at > check.start() for at in claims), (check.start(), claims)


def test_a_planned_experiment_s_checks_raise_no_warning(factorial: Experimented) -> None:
    shown = shown_text(report_text(factorial))
    assert SRM_WARNING not in shown
    assert "before treatment by" not in shown


def test_a_sample_ratio_mismatch_warns_and_the_run_reads_on(troubled: Experimented) -> None:
    shown = shown_text(report_text(troubled))
    assert SRM_WARNING in shown
    assert "check how rows were assigned before reading any effect" in shown
    assert shown.find(SRM_WARNING) < shown.find(factor_clause("variant"))


def test_groups_unlike_before_treatment_are_warned_of(troubled: Experimented) -> None:
    shown = shown_text(report_text(troubled))
    assert re.search(rf"{BALANCE_COLUMN} differs between \w+ and \w+ before treatment", shown)


def test_rows_that_missed_their_assignment_make_the_claim_intent_to_treat(
        troubled: Experimented) -> None:
    sentences = sentences_of(report_text(troubled))
    assert any(sentence.startswith(factor_clause("variant")) and "intent to treat" in sentence
               for sentence in sentences)


def test_a_yes_no_target_s_effect_is_given_in_points(troubled: Experimented) -> None:
    sentences = sentences_of(report_text(troubled))
    assert any(sentence.startswith(factor_clause("variant")) and re.search(r"\bpoints?\b",
                                                                          sentence)
               for sentence in sentences)
