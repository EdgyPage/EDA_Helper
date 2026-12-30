"""The banned wording and the fixed sentences, `eda_helper/wording.py`: each banned phrase is
found in a sentence and not in its allowed form, causal verbs are allowed only in effects'
text inside "If the drawn graph is right", and in an experiment run's text inside "Since
<factor> was assigned at random" for a Factor only, and each fixed sentence fills its slots
and passes the banned check."""

from __future__ import annotations

import ast
import re
from operator import attrgetter
from pathlib import Path

import numpy as np
import pytest

import report_checks
from eda_helper import wording
from eda_helper.records import Sample
from eda_helper.refusals import Refused


def _found(text: str, *, is_effects: bool = False,
           inside_conditional: bool = False) -> list[str]:
    """The banned phrases in `text`, lower-cased, for a comparison that ignores case."""
    return [phrase.lower() for phrase in wording.banned_phrases_in(
        text, is_effects=is_effects, inside_conditional=inside_conditional)]


# Each banned phrase of v1-13 Q50 in a sentence a Report might write, with what is found.
BANNED_SENTENCES = [
    ("The gap between sites is statistically significant.", "statistically significant"),
    ("Delivery is significantly slower at harbour.", "significantly"),
    ("The result was not significant.", "significant"),
    ("A non-significant gap between sites.", "non-significant"),
    ("The significance of the gap is low.", "significance"),
    ("This proves that harbour is slower.", "proves"),
    ("The model proved the site is slower.", "proved"),
    ("We accept the null hypothesis.", "accept the null"),
    ("There is no difference between the sites.", "no difference"),
    ("No effect was seen at harbour.", "no effect"),
    ("There is no real difference in delay.", "no real difference"),
    ("The residuals are normal.", "are normal"),
    ("Delay looks roughly normal.", "looks roughly normal"),
    ("Delay is not normal.", "is not normal"),
    ("Delay is normally distributed.", "normally distributed"),
    ("Normality holds for the residuals.", "normality holds"),
    ("The average delay is 3 days.", "average"),
    ("Delay averaged 3 days.", "averaged"),
    ("Staffing causes delay.", "causes"),
    ("Delay was caused by staffing.", "caused"),
    ("Staffing is the root cause of delay.", "cause"),
    ("Weather drives returns.", "drives"),
    ("Staffing is the main driver of delay.", "driver"),
    ("Rain impacts delivery times.", "impacts"),
    ("The impact of rain is large.", "impact"),
    ("The effect of staffing is 2 days.", "effect of"),
    ("Staffing has an effect on delay.", "effect on"),
]


@pytest.mark.parametrize(("sentence", "phrase"), BANNED_SENTENCES)
def test_each_banned_phrase_is_found_in_a_sentence(sentence: str, phrase: str) -> None:
    assert phrase in _found(sentence)


# Each banned phrase's allowed form, or a word beside it that a Report needs.
ALLOWED_SENTENCES = [
    "A difference in delay between sites was not detected: 0.4 days (95% CI -0.2 to 1.0).",
    "The normal distribution fits delay best by AIC, ahead of the lognormal.",
    "A normal Q-Q plot of the residuals.",
    "The effect size is 0.3 days, Hedges' g 0.12.",
    "The effect sizes of each Predictor, largest first.",
    "The Causal graph causal-graph-2 has four Nodes.",
    "An effects run reads a list of Causal graphs.",
    "The mean delay is 3.1 days and the median 2 days.",
    "Delay improved at harbour, and staffing was approved.",
    "Staffing may affect delay, or something unmeasured affects both.",
    "No column checked explains the gap.",
    "It has no column whose effect can be estimated.",
]


@pytest.mark.parametrize("sentence", ALLOWED_SENTENCES)
def test_an_allowed_form_is_not_banned(sentence: str) -> None:
    assert _found(sentence) == []


def test_a_phrase_is_found_as_it_is_written_in_the_order_it_appears() -> None:
    found = wording.banned_phrases_in(
        "Statistically Significant, this PROVES it.", is_effects=False,
        inside_conditional=False)
    assert found == ["Statistically Significant", "PROVES"]


def test_phrases_in_later_sentences_come_after_those_in_earlier_ones() -> None:
    found = _found("Delay at harbour is long, as the data prove. Average delay is 3 days.")
    assert found == ["prove", "average"]


def test_a_phrase_across_a_line_break_is_found() -> None:
    assert _found("The gap is statistically\nsignificant.") == ["statistically\nsignificant"]


def test_a_causal_verb_in_effects_inside_the_conditional_is_allowed() -> None:
    assert _found("staffing drives delay", is_effects=True, inside_conditional=True) == []


def test_a_causal_verb_in_effects_outside_the_conditional_is_banned() -> None:
    assert _found("Staffing drives delay.", is_effects=True, inside_conditional=False) == [
        "drives"]


def test_a_causal_verb_outside_effects_is_banned_even_inside_the_conditional() -> None:
    assert _found("staffing drives delay", is_effects=False, inside_conditional=True) == [
        "drives"]


def test_an_effects_sentence_that_opens_with_the_conditional_is_inside_it() -> None:
    text = ("If the drawn graph is right and complete, the effect of staffing is 2 days. "
            "Staffing drives delay.")
    assert _found(text, is_effects=True) == ["drives"]


def test_a_sentence_opening_with_the_conditional_outside_effects_is_still_banned() -> None:
    text = "If the drawn graph is right and complete, staffing drives delay."
    assert _found(text, is_effects=False) == ["drives"]


def test_wording_banned_everywhere_stays_banned_inside_the_conditional() -> None:
    text = "If the drawn graph is right and complete, the effect of staffing is significant."
    assert _found(text, is_effects=True, inside_conditional=True) == ["significant"]


def test_text_with_no_banned_wording_finds_nothing() -> None:
    assert _found("") == []
    assert _found("Delay at harbour: median 3 days, 90th percentile 7 days, n = 1,200.") == []


# Each fixed sentence, filled, with the text it must be exactly.


def test_not_detected_names_the_estimate_its_interval_and_n() -> None:
    sentence = wording.not_detected_sentence(
        "a difference in delivery days between north and south", "0.4 days",
        ("-0.2", "1.0 days"), 12400, detectable="0.6 days")
    assert sentence == (
        "Not detected: a difference in delivery days between north and south. The estimate is "
        "0.4 days (95% interval -0.2 to 1.0 days, n = 12,400), and the data are consistent "
        "with any value in that interval. With these rows, a difference of 0.6 days or more "
        "would have been found 80% of the time; a smaller one could be missed.")


def test_not_detected_with_a_stated_difference_gives_the_power_to_find_it() -> None:
    sentence = wording.not_detected_sentence(
        "a difference in delivery days between north and south", "0.4 days",
        ("-0.2", "1.0 days"), 12400, detectable="0.6 days", smallest_difference="0.5 days",
        power=0.64)
    assert sentence.startswith(
        "Not detected: a difference in delivery days between north and south. The estimate is "
        "0.4 days (95% interval -0.2 to 1.0 days, n = 12,400), and the data are consistent "
        "with any value in that interval. With these rows, a difference of 0.6 days or more "
        "would have been found 80% of the time; a smaller one could be missed.")
    added = sentence.split("could be missed.", 1)[1]
    assert "0.5 days" in added and "64.0%" in added and "the smallest you said matters" in added
    assert "Any difference is smaller than" not in sentence


def test_not_detected_says_alike_only_where_tost_found_it() -> None:
    sentence = wording.not_detected_sentence(
        "a difference in delivery days between north and south", "0.1 days",
        ("-0.2", "0.4 days"), 12400, detectable="0.3 days", smallest_difference="0.5 days",
        power=0.99, alike=True)
    assert ("Any difference is smaller than 0.5 days, the smallest you said matters "
            in sentence)
    assert "99.0%" in sentence


@pytest.mark.parametrize("level", [0.80, 0.95, 0.99])
def test_the_alike_clause_states_that_tost_runs_at_5_percent_whatever_the_run_s_level(
        level: float) -> None:
    # A reader assumes the run's level; TOST is fixed at 5% (the user's answer of 2026-12-09,
    # Q17), so the sentence says so.
    sentence = wording.not_detected_sentence(
        "a difference in delivery days between north and south", "0.1 days",
        ("-0.2", "0.4 days"), 12400, detectable="0.3 days", smallest_difference="0.5 days",
        power=0.99, alike=True, level=level)
    alike = sentence.split("Any difference is smaller than", 1)[1]
    assert re.search(r"(?<![\d.])5(\.0)?%", alike), alike


@pytest.mark.parametrize("stated", [{"smallest_difference": "0.5 days"}, {"power": 0.64},
                                    {"alike": True}])
def test_not_detected_refuses_a_stated_difference_without_its_power(stated: dict) -> None:
    with pytest.raises(Refused, match="give both or neither"):
        wording.not_detected_sentence("a difference in delay", "0.1 days", ("-0.2", "0.4"),
                                      100, detectable="0.3 days", **stated)


@pytest.mark.parametrize(("items", "joining", "expected"), [
    (["a"], "and", "a"), (["a", "b"], "and", "a and b"), (["a", "b", "c"], "and", "a, b and c"),
    (["a", "b", "c"], "or", "a, b or c")])
def test_a_list_is_joined_as_a_sentence_lists_it(items: list[str], joining: str,
                                                 expected: str) -> None:
    assert wording.joined_as_list(items, joining) == expected


def test_the_lead_is_worded_as_v1_25_decided() -> None:
    sentence = wording.lead_sentence("harbour", "4.2 days", "2.1 days")
    assert sentence == (
        "Lead for qualitative research, not a finding: at harbour, every model misses by more "
        "(90th-percentile error 4.2 days here, against 2.1 days overall). No column checked "
        "explains the gap, it persisted into later data, and the data checks are clean. "
        "Something here may not be measured.")


def test_a_partial_lead_with_two_years_names_the_check_it_could_not_make() -> None:
    sentence = wording.partial_lead_sentence("harbour", "4.2 days", "2.1 days",
                                             ["persistence_not_testable"])
    assert sentence == (
        "Partial Lead for qualitative research, not a finding: at harbour, every model misses "
        "by more (90th-percentile error 4.2 days here, against 2.1 days overall). No column "
        "checked explains the gap and the data checks are clean, but whether the gap persisted "
        "into later data is not testable with this much history (under 3 years). Something "
        "here may not be measured.")


def test_a_partial_lead_names_every_check_it_failed_in_the_lead_s_order() -> None:
    sentence = wording.partial_lead_sentence("harbour", "4.2 days", "2.1 days",
                                             ["data_checks", "not_persisted"])
    assert ("No column checked explains the gap, but the gap did not persist into later data "
            "and the data checks found a problem here.") in sentence


def test_a_partial_lead_that_failed_every_check_lists_them_alone() -> None:
    sentence = wording.partial_lead_sentence("harbour", "4.2 days", "2.1 days",
                                             ["columns", "not_persisted", "data_checks"])
    assert ("overall). A column checked may explain the gap, the gap did not persist into "
            "later data and the data checks found a problem here. Something") in sentence


@pytest.mark.parametrize("not_passed", [[], ["persisted_twice"],
                                        ["data_checks", "data_checks"],
                                        ["not_persisted", "persistence_not_testable"]])
def test_a_partial_lead_needs_known_checks_each_named_once(not_passed: list[str]) -> None:
    with pytest.raises(ValueError, match="partial Lead"):
        wording.partial_lead_sentence("harbour", "4.2 days", "2.1 days", not_passed)


def test_the_graph_conditional_opens_a_claim() -> None:
    sentence = wording.graph_conditional_sentence(
        "moving staffing from 4 to 6 people drives delay down by 2 days (95% CI 1 to 3)")
    assert sentence == (
        "If the drawn graph is right and complete, moving staffing from 4 to 6 people drives "
        "delay down by 2 days (95% CI 1 to 3).")
    assert _found(sentence, is_effects=True) == []
    assert _found(sentence, is_effects=False) == ["drives"]


def test_an_unusual_point_is_against_its_own_spread_never_a_defect() -> None:
    sentence = wording.unusual_point_sentence("the week of 10 March 2025", "41.2",
                                              "individuals (I) chart", ("12.0", "38.9"))
    assert sentence == (
        "Unusual against this process's own spread: the week of 10 March 2025, at 41.2, is "
        "outside the individuals (I) chart's limits of 12.0 to 38.9, which come from the data "
        "itself, not from specification limits.")


def test_an_unsupported_edge_gives_its_strength_the_set_and_the_threshold() -> None:
    sentence = wording.unsupported_edge_sentence("staffing", "delay", "0.011",
                                                 ("0.004", "0.018"), ["region", "weekday"],
                                                 "0.02")
    assert sentence == (
        "Not supported by the data: the drawn edge from staffing to delay. Its strength, "
        "0.011 (95% interval 0.004 to 0.018) given region and weekday, is below the "
        "threshold of 0.02, the smallest strength the search keeps as a link.")


def test_an_unsupported_edge_given_nothing_names_no_set() -> None:
    sentence = wording.unsupported_edge_sentence("staffing", "delay", "0.011",
                                                 ("0.004", "0.018"), [], "0.02")
    assert "Its strength, 0.011 (95% interval 0.004 to 0.018), is below" in sentence


def test_a_set_of_three_is_listed_with_commas_and_a_last_and() -> None:
    sentence = wording.unsupported_edge_sentence("staffing", "delay", "0.011",
                                                 ("0.004", "0.018"),
                                                 ["region", "weekday", "season"], "0.02")
    assert "given region, weekday and season," in sentence


def test_a_recurring_period_from_two_years_is_exploratory() -> None:
    assert wording.recurring_period_sentence("weeks 48 to 52") == (
        "Recurring Period weeks 48 to 52: seen in both years, not tested on a held-out year, "
        "so it is exploratory only, never a primary finding.")


def test_a_sample_states_n_of_n_its_method_and_seed() -> None:
    sample = Sample(rows=np.arange(2000), population=1204311, size=2000,
                    method="simple random sample of rows, without replacement", seed=7)
    assert wording.sample_size_text(sample) == (
        "n = 2,000 of 1,204,311 rows (simple random sample of rows, without replacement, "
        "seed 7)")


def test_a_sample_of_every_row_says_so() -> None:
    sample = Sample(rows=np.arange(1500), population=1500, size=1500, method="every row",
                    seed=7)
    assert wording.sample_size_text(sample) == "n = 1,500 rows (every row, no sample drawn)"


def test_a_passing_graph_is_not_contradicted_never_confirmed() -> None:
    assert wording.not_contradicted_sentence("causal-graph-2", 7) == (
        "Not contradicted by the data: causal-graph-2. It leaves 7 pairs of Nodes unjoined, "
        "and for none of them do the data show a link as strong as the check's threshold, "
        "holding fixed the Nodes drawn as pointing into either one. A check like this can "
        "find a graph wrong but can't show it right.")
    assert ("leaves 1 pair of Nodes unjoined, and for that pair the data don't show a link"
            in wording.not_contradicted_sentence("causal-graph-2", 1))


def test_a_graph_with_nothing_to_check_is_never_called_not_contradicted() -> None:
    with pytest.raises(ValueError, match="unjoined"):
        wording.not_contradicted_sentence("causal-graph-2", 0)


def test_a_found_edge_may_affect_or_share_something_unmeasured() -> None:
    assert wording.found_edge_sentence("staffing", "delay", "0.05", ("0.04", "0.06")) == (
        "Found in the data: staffing may affect delay, or something unmeasured affects both "
        "(strength 0.05, 95% interval 0.04 to 0.06, the weakest it fell to over every "
        "set of other Nodes held fixed).")


# --- A level against the best level -----------------------------------------------------------

def _against_the_best(**changed: object) -> str:
    """The clause for site north against site east, the best site, with `changed` slots."""
    slots: dict[str, object] = {
        "exposure": "site", "target": "delivery days", "difference": "1.2 days",
        "interval": ("0.9", "1.5"), "direction": "higher", "level": 0.95}
    slots.update(changed)
    return wording.level_against_best_text("north", "east", **slots)


def test_a_level_against_the_best_names_both_levels_its_difference_and_interval() -> None:
    text = _against_the_best()

    assert "delivery days" in text
    assert "site north" in text
    assert "site east, the best site" in text
    assert "1.2 days higher" in text
    assert f"{wording.level_words(0.95, 'interval')} 0.9 to 1.5" in text
    assert not text.endswith(".")


def test_a_level_against_the_best_says_lower_and_the_run_s_level() -> None:
    text = _against_the_best(direction="lower", level=0.99)

    assert "1.2 days lower" in text
    assert wording.level_words(0.99, "interval") in text


def test_with_no_direction_that_is_better_no_level_is_called_best() -> None:
    text = _against_the_best(is_best=False)

    assert "best" not in text
    assert "site east, the site with the most rows" in text


def test_a_level_compared_again_is_against_the_level_the_earlier_estimate_used() -> None:
    text = _against_the_best(is_best=False, is_earlier=True)

    assert "best" not in text and "the most rows" not in text
    assert "site east, the site the earlier estimate compared with" in text


def test_a_level_against_the_best_reads_inside_the_drawn_graph_conditional() -> None:
    sentence = wording.graph_conditional_sentence(_against_the_best())

    assert sentence.startswith(f"{wording.GRAPH_CONDITIONAL}, ")
    assert wording.banned_phrases_in(sentence, is_effects=True, inside_conditional=False) == []


def test_a_direction_that_is_neither_higher_nor_lower_is_refused() -> None:
    with pytest.raises(ValueError, match="higher"):
        _against_the_best(direction="later")


# --- The Factor clause: an experiment run's causal claims -----------------------------------

# A claim about a Factor, in causal words, and the sentence the Factor clause opens with it.
FACTOR_CLAIM = "the compact layout drives late_rate down by 2.1 points (95% CI 1.2 to 3.0)"


def _factor_found(text: str, factors: list[str]) -> list[str]:
    """The banned phrases in an experiment run's `text` whose Factors are `factors`,
    lower-cased."""
    return [phrase.lower() for phrase in wording.banned_phrases_in(
        text, is_effects=False, inside_conditional=False, factors=factors)]


def test_the_factor_clause_opens_a_claim_about_a_factor() -> None:
    sentence = wording.factor_clause_sentence("layout", FACTOR_CLAIM)

    assert sentence == f"Since layout was assigned at random, {FACTOR_CLAIM}."


def test_where_the_assignment_looks_unplanned_the_claim_isn_t_opened_by_the_clause() -> None:
    sentence = wording.factor_clause_sentence("layout", FACTOR_CLAIM, looks_as_planned=False)

    assert sentence == ("The groups' sizes don't look like the planned assignment, so this may "
                        f"not be layout's doing: {FACTOR_CLAIM}.")
    assert _factor_found(sentence, ["layout"]) == ["drives"]


def test_causal_words_are_allowed_inside_the_factor_clause_of_a_factor() -> None:
    sentence = wording.factor_clause_sentence("layout", FACTOR_CLAIM)

    assert _factor_found(sentence, ["layout", "shift"]) == []


def test_causal_words_inside_the_clause_of_a_column_that_is_no_factor_are_banned() -> None:
    sentence = wording.factor_clause_sentence("layout", FACTOR_CLAIM)

    assert _factor_found(sentence, []) == ["drives"]
    assert _factor_found(sentence, ["shift"]) == ["drives"]
    assert _factor_found(sentence, ["lay"]) == ["drives"]


def test_the_factor_clause_reaches_no_further_than_its_own_sentence() -> None:
    text = (f"{wording.factor_clause_sentence('layout', 'late_rate fell by 2.1 points')} "
            "Staffing drives late_rate too.")

    assert _factor_found(text, ["layout"]) == ["drives"]


def test_wording_banned_everywhere_stays_banned_inside_the_factor_clause() -> None:
    sentence = wording.factor_clause_sentence("layout", "the drop is significant")

    assert _factor_found(sentence, ["layout"]) == ["significant"]


def test_a_factor_named_with_the_signs_a_pattern_reads_opens_its_own_clause() -> None:
    sentence = wording.factor_clause_sentence("dose (mg)", FACTOR_CLAIM)

    assert _factor_found(sentence, ["dose (mg)"]) == []
    assert _factor_found(sentence, ["dose"]) == ["drives"]


def test_outside_an_experiment_run_no_factor_is_named_and_the_clause_allows_nothing() -> None:
    sentence = wording.factor_clause_sentence("layout", FACTOR_CLAIM)

    assert _found(sentence) == ["drives"]
    assert _found(sentence, is_effects=True) == ["drives"]


def test_an_effect_of_being_assigned_opens_with_the_clause_and_says_intent_to_treat() -> None:
    claim = "the compact layout changed late_rate by -2.1 points (95% CI -3.0 to -1.2)"
    sentence = wording.factor_clause_sentence("layout", claim, intent_to_treat=True)

    assert sentence.startswith("Since layout was assigned at random, ")
    assert claim in sentence
    assert "intent to treat" in sentence
    assert "being assigned" in sentence
    assert sentence.endswith(".")
    assert _factor_found(sentence, ["layout"]) == []


def test_without_intent_to_treat_the_claim_never_says_it() -> None:
    sentence = wording.factor_clause_sentence("layout", FACTOR_CLAIM)

    assert "intent to treat" not in sentence
    assert "being assigned" not in sentence


def _every_fixed_sentence() -> list[str]:
    """Each fixed sentence, filled with plain slot values."""
    every_row = Sample(rows=np.arange(10), population=10, size=10, method="every row", seed=1)
    return [
        wording.not_detected_sentence("a difference in delay", "0.4 days", ("-0.2", "1.0"),
                                      100, detectable="0.6 days"),
        wording.not_detected_sentence("a difference in delay", "0.4 days", ("-0.2", "1.0"),
                                      100, detectable="0.6 days",
                                      smallest_difference="0.5 days", power=0.64),
        wording.not_detected_sentence("a difference in delay", "0.1 days", ("-0.2", "0.4"),
                                      100, detectable="0.3 days",
                                      smallest_difference="0.5 days", power=0.99, alike=True),
        wording.lead_sentence("harbour", "4.2 days", "2.1 days"),
        *[wording.partial_lead_sentence("harbour", "4.2 days", "2.1 days", [check])
          for check in wording.LEAD_CHECKS_NOT_PASSED],
        wording.graph_conditional_sentence("moving staffing from 4 to 6 changes delay"),
        wording.unusual_point_sentence("week 10", "41.2", "I chart", ("12.0", "38.9")),
        wording.unsupported_edge_sentence("a", "b", "0.01", ("0.0", "0.02"), ["c"], "0.02"),
        wording.recurring_period_sentence("weeks 48 to 52"),
        wording.sample_size_text(every_row),
        wording.not_contradicted_sentence("causal-graph-2", 3),
        wording.found_edge_sentence("a", "b", "0.05", ("0.04", "0.06")),
        wording.level_against_best_text("north", "east", exposure="site",
                                        target="delivery days", difference="1.2 days",
                                        interval=("0.9", "1.5"), direction="higher"),
        wording.factor_clause_sentence("layout", "late_rate fell by 2.1 points"),
    ]


def test_every_fixed_sentence_passes_the_banned_check_outside_effects() -> None:
    for sentence in _every_fixed_sentence():
        assert _found(sentence) == [], sentence


# --- Counts ---------------------------------------------------------------------------------

def test_a_count_of_one_takes_the_noun_alone() -> None:
    assert wording.count_of(1, "Proposal") == "1 Proposal"


@pytest.mark.parametrize(("count", "expected"), [(0, "0 Proposals"), (2, "2 Proposals"),
                                                  (12345, "12,345 Proposals")])
def test_any_other_count_takes_the_plural_with_thousands_separators(count: int,
                                                                   expected: str) -> None:
    assert wording.count_of(count, "Proposal") == expected


# --- The messages the Toolbox's modules write ---------------------------------------------

# The modules besides the Report's own whose user-facing strings (messages, evidence,
# refusals, warnings, step descriptions) were reworded to pass the banned check.
REWORDED_MODULES = ("column_types", "graph", "graph_data", "units", "workflows")
TOOLBOX = Path(wording.__file__).parent


def _message_strings(path: Path) -> list[tuple[int, str]]:
    """Every string a module writes outside its docstrings, with its line; the slots of an
    f-string become "X", and one of under 25 characters (a key, a label) is left out."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                  if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef))
                  and ast.get_docstring(node, clean=False) is not None}
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            found.append((node.lineno, "".join(
                part.value if isinstance(part, ast.Constant) else "X" for part in node.values)))
        elif (isinstance(node, ast.Constant) and isinstance(node.value, str)
              and id(node) not in docstrings):
            found.append((node.lineno, node.value))
    return [(line, text) for line, text in found if len(text) >= 25]


@pytest.mark.parametrize("path", [*(TOOLBOX / f"{module}.py" for module in REWORDED_MODULES),
                                  *report_checks.report_modules()],
                         ids=attrgetter("stem"))
def test_the_strings_a_module_writes_pass_the_banned_check(path: Path) -> None:
    """Held as an effects run's text outside "If the drawn graph is right", the strictest
    reading, since graph.py, graph_data.py, units.py and workflows.py serve effects."""
    for line, text in _message_strings(path):
        assert _found(text, is_effects=True) == [], f"{path.name}:{line}: {text}"


# --- The confidence level ---------------------------------------------------------------------

# The run's level as a sentence writes it: an interval's name and the bar a claim is
# judged at, 1 minus the level.
LEVEL_WORDS = [
    (0.95, "interval", "95% interval"), (0.99, "interval", "99% interval"),
    (0.90, "interval", "90% interval"), (0.999, "interval", "99.9% interval"),
    (0.95, "judged", "judged at 5%"), (0.99, "judged", "judged at 1%"),
    (0.90, "judged", "judged at 10%"), (0.999, "judged", "judged at 0.1%"),
]


@pytest.mark.parametrize(("level", "form", "expected"), LEVEL_WORDS)
def test_the_level_is_written_from_the_run_s_level(level: float, form: str,
                                                   expected: str) -> None:
    assert wording.level_words(level, form) == expected


def test_a_sentence_with_an_interval_writes_the_run_s_level() -> None:
    sentences = [
        wording.not_detected_sentence("a difference in delay", "0.4 days", ("-0.2", "1.0"), 100,
                                      detectable="0.6 days", level=0.99),
        wording.unsupported_edge_sentence("a", "b", "0.01", ("0.0", "0.02"), ["c"], "0.02",
                                          level=0.99),
        wording.found_edge_sentence("a", "b", "0.05", ("0.04", "0.06"), level=0.99),
    ]
    assert "(99% interval -0.2 to 1.0, n = 100)" in sentences[0]
    assert "0.01 (99% interval 0.0 to 0.02) given c" in sentences[1]
    assert "strength 0.05, 99% interval 0.04 to 0.06" in sentences[2]
    for sentence in sentences:
        assert "95%" not in sentence, sentence
