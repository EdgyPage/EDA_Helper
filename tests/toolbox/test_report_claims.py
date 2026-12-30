"""The Principal finding's shared type, the templates its words come from, and the check every
Report's overview is held to (D04, D30, D37, D38, D43; D14 criterion 1).

`report_overview.Finding` can't be made without its number, interval, unit, pointer and how
sure it is; `report_claims` writes every Headline, Principal finding, pointer and how-sure line,
claiming no more than each interval allows; `report_checks.principal_findings_problems_in`
reads an overview's HTML for 1 to 5 findings (the line saying why under 3), each with a number
and its interval, or the one
line saying there are none, with no row counts, test statistics or bare ranks."""

import inspect
import math
from html import unescape

import pytest
import report_checks

from eda_helper import report_claims, workflows
from eda_helper.report_claims import (NO_FINDINGS, Pointer, did_not_hold, held, measured,
                                      not_checked)
from eda_helper.report_evidence import Evidence, EvidenceIndex
from eda_helper.report_overview import Finding, render_overview
from eda_helper.report_pages import Section, render_topic
from eda_helper.report_topics import TOPICS, Contribution, planned_topics
from eda_helper.text import MINUS

NOT_OPENED = "a Describe run doesn't open the rows set aside"
# What the rows set aside for checking found, on planted numbers.
HELD = held(-1.9, (-3.0, -0.7))
DID_NOT_HOLD = did_not_hold(48.2, (43.3, 53.1))
MEASURED = measured(-0.8, (-1.5, -0.1))


def planted() -> dict[str, object]:
    """A Principal finding's fields on planted numbers: the share of orders late, 19.4% (18.9%
    to 20.0%), pointing at its section, not checked on the rows set aside."""
    return {"topic": "eda", "evidence": "orders", "what": "orders late", "number": 19.4,
            "interval": (18.9, 20.0), "unit": "%", "level": 0.95,
            "pointer": Pointer(section="Patterns and relationships"),
            "how_sure": not_checked(NOT_OPENED)}


def finding(**changes: object) -> Finding:
    return Finding(**{**planted(), **changes})


# --- The shared type --------------------------------------------------------------------------


@pytest.mark.parametrize("missing", ["number", "interval", "unit", "pointer", "how_sure"])
def test_a_finding_cannot_be_made_without_what_it_requires(missing: str) -> None:
    fields = planted()
    del fields[missing]
    with pytest.raises(TypeError):
        Finding(**fields)


@pytest.mark.parametrize("changes", [
    {"interval": None},
    {"number": math.nan},
    {"interval": (math.nan, 20.0)},
    {"interval": (20.0, 18.9)},
])
def test_a_finding_without_a_number_and_interval_cannot_be_made(
        changes: dict[str, object]) -> None:
    with pytest.raises((TypeError, ValueError)):
        finding(**changes)


def test_a_findings_words_come_from_the_templates_with_its_number_and_interval() -> None:
    made = finding()
    assert made.text == report_claims.finding_text(made)
    assert "orders late" in made.text.lower()
    assert "19.4% (95% interval 18.9% to 20.0%)" in made.text


def test_a_difference_whose_interval_holds_zero_claims_no_direction() -> None:
    text = finding(what="late share, 6 staff less 4", number=0.4, interval=(-0.2, 1.0),
                   unit="percentage points", difference=True).text.lower()
    assert "higher" not in text and "lower" not in text
    assert "0.4" in text


@pytest.mark.parametrize("kind", [HELD, DID_NOT_HOLD, MEASURED])
def test_a_finding_carries_how_sure_it_is(kind: object) -> None:
    assert finding(how_sure=kind).how_sure == kind


def test_a_headline_is_the_claim_alone_with_its_number_and_interval() -> None:
    """05 and 06's beginner readers: a Headline is the claim alone, its number and interval;
    its pointer is the page's link under it, never part of the Headline's text."""
    made = finding()
    headline = report_claims.headline_text(made)
    assert "19.4% (95% interval 18.9% to 20.0%)" in headline
    assert headline.rstrip(".").endswith("20.0%)"), headline
    assert report_claims.pointer_text(made.pointer) not in headline
    assert "See the" not in headline and "Patterns and relationships" not in headline
    assert "not checked" not in headline.lower()
    lower = report_claims.headline_text(finding(
        what="late share, 6 staff less 4", number=-0.9, interval=(-1.6, -0.3),
        unit="percentage points", difference=True))
    assert (f"lower, at {MINUS}0.9 percentage points (95% interval {MINUS}1.6 to {MINUS}0.3)"
            in lower)


def test_a_difference_keeps_its_sign_beside_its_direction() -> None:
    """12's sweep: "lower by 0.9279 (95% interval 0.2546 to 1.6013)" printed the interval
    unsigned beside the signed Effect line and how-sure line (−1.601 to −0.2546), and readers
    in every view stopped on it; 16's reader stopped on a signed number under "lower by". A
    difference names its direction, then gives its number and interval with their signs."""
    lower = report_claims.difference_text("late share, 6 staff less 4", -0.9, (-1.6, -0.3),
                                          "percentage points", level=0.95)
    assert lower == (f"Late share, 6 staff less 4: lower, at {MINUS}0.9 percentage points "
                     f"(95% interval {MINUS}1.6 to {MINUS}0.3)")
    higher = report_claims.difference_text("order value, High less Low", 96.48, (85.77, 107.2),
                                           "", level=0.95)
    assert higher == ("Order value, High less Low: higher, at 96.48 "
                      "(95% interval 85.77 to 107.20)")
    within = report_claims.within_groups_text(
        "late share, 6 staff less 4", {"north": (-1.2, (-2.0, -0.4)),
                                       "harbour": (-6.3, (-10.6, -2.0))},
        "percentage points", "site", level=0.95)
    assert (f"north at {MINUS}1.2 percentage points (95% interval {MINUS}2.0 to {MINUS}0.4)"
            in within)
    assert f"harbour at {MINUS}6.3" in within and "lower within every site" in within
    for text in (lower, within):
        assert " by " not in text, text


# --- How sure ---------------------------------------------------------------------------------


def test_each_how_sure_line_says_what_the_rows_set_aside_found_with_its_number() -> None:
    assert (report_claims.how_sure_text(HELD, "points", level=0.95)
            == f"Consistent on the rows set aside for checking: {MINUS}1.9 points "
               f"(95% interval {MINUS}3.0 to {MINUS}0.7).")
    assert (report_claims.how_sure_text(DID_NOT_HOLD, "", level=0.95)
            == "Different on the rows set aside for checking: 48.2 "
               "(95% interval 43.3 to 53.1).")
    assert (report_claims.how_sure_text(MEASURED, "%", level=0.95)
            == f"Measured on the rows set aside for checking: {MINUS}0.8% "
               f"(95% interval {MINUS}1.5% to {MINUS}0.1%).")
    unchecked = report_claims.how_sure_text(not_checked(NOT_OPENED), "%", level=0.95).lower()
    assert "not checked" in unchecked and NOT_OPENED.lower() in unchecked


def test_not_checked_says_what_was_not_checked_before_its_reason() -> None:
    """06's beginner reader, stop 5: "Not checked: ..." under a number read as "this wasn't
    verified". The line says it was not checked on the rows set aside before it says why."""
    reason = "an experiment reads every eligible row and sets none aside to check a result on"
    line = report_claims.how_sure_text(not_checked(reason), "%", level=0.95)
    assert reason in line
    assert "rows set aside" in line[:line.index(reason)], line


@pytest.mark.parametrize("kind", report_claims.HOW_SURE_KINDS)
def test_each_how_sure_line_opens_with_its_kind_s_words(kind: str) -> None:
    """One set of how-sure words: each line opens with its kind's words from the one name
    Decide's group headings read them from too."""
    how_sure = {"held": HELD, "did not hold": DID_NOT_HOLD, "measured": MEASURED,
                "not checked": not_checked(NOT_OPENED)}[kind]
    words = report_claims.HOW_SURE_WORDS[kind]
    assert report_claims.how_sure_text(how_sure, "%", level=0.95).startswith(words), kind


def test_the_how_sure_words_say_what_was_seen_never_a_verdict() -> None:
    """0.6's beginner reader, stop 3: "Did not hold up" stood on an effect that was still
    large, and "Held up" on one that had doubled."""
    assert set(report_claims.HOW_SURE_WORDS) == set(report_claims.HOW_SURE_KINDS)
    assert report_claims.HOW_SURE_WORDS["held"] == "Consistent"
    assert report_claims.HOW_SURE_WORDS["did not hold"] == "Different"
    assert "held up" not in " ".join(report_claims.HOW_SURE_WORDS.values()).lower()


@pytest.mark.parametrize(("number", "change", "change_interval", "said"), [
    (48.2, -7.0, (-13.1, -0.9), "48.2 (95% interval 45.0 to 51.0), smaller by 7 (95% "
                                "interval 1 to 13)."),
    (-5.0, 7.0, (0.9, 13.1), "smaller by 7 (95% interval 1 to 13)."),
    (62.2, 7.0, (0.9, 13.1), "larger by 7 (95% interval 1 to 13)."),
    (-3.0, -7.0, (-13.1, -0.9), "of the other sign and apart by 7 (95% interval 1 to 13)."),
])
def test_an_estimate_that_changed_says_which_way_and_by_how_much(
        number: float, change: float, change_interval: tuple[float, float], said: str) -> None:
    interval = (45.0, 51.0) if number == 48.2 else (number - 3, number + 3)
    how_sure = report_claims.compared_again(number, interval, change=change,
                                            change_interval=change_interval)
    assert how_sure.kind == "did not hold"
    line = report_claims.how_sure_text(how_sure, "", level=0.95)
    assert line.startswith("Different on the rows set aside for checking: ")
    assert line.endswith(said), line


def test_an_estimate_whose_change_holds_zero_is_consistent_with_the_caution() -> None:
    how_sure = report_claims.compared_again(-1.9, (-3.0, -0.7), change=-0.4,
                                            change_interval=(-0.9, 0.1))
    assert how_sure.kind == "held"
    assert report_claims.how_sure_text(how_sure, "points", level=0.95) == (
        f"Consistent on the rows set aside for checking: {MINUS}1.9 points (95% interval "
        f"{MINUS}3.0 to {MINUS}0.7). It differs by {MINUS}0.4 points (95% interval {MINUS}0.9 "
        "to 0.1), an interval that holds 0. A wide interval holds 0 easily, so this doesn't "
        "show that the two are the same.")


def test_a_miss_beside_the_overall_one_says_which_side_of_it() -> None:
    above = report_claims.how_sure_text(held(3.0, (2.0, 4.0), overall=1.2), "days", level=0.95)
    assert above.endswith("(95% interval 2 to 4), above the overall figure there, 1.2 days.")
    below = report_claims.how_sure_text(did_not_hold(0.5, (0.2, 0.8), overall=1.2), "",
                                        level=0.95)
    assert below.endswith("(95% interval 0.2 to 0.8), below the overall figure there, 1.2.")


@pytest.mark.parametrize("kind", ["held", "did not hold", "measured"])
def test_what_the_rows_set_aside_found_needs_its_number_and_interval(kind: str) -> None:
    with pytest.raises(ValueError):
        report_claims.HowSure(kind=kind)
    with pytest.raises(ValueError):
        report_claims.HowSure(kind="not checked", reason=NOT_OPENED, number=1.0,
                              interval=(0.5, 1.5))


def test_not_checked_needs_its_reason() -> None:
    with pytest.raises(ValueError):
        not_checked("")


def test_a_claim_and_a_check_whose_intervals_both_hold_zero_say_no_direction() -> None:
    # 09's reader, stop 2: a difference that shows no direction can't be called consistent with
    # the Confirmation part, whose own interval shows none either. It says what each gave.
    unit = "percentage points"
    neither = finding(what="late share, 6 staff less 4", number=0.4, interval=(-0.2, 1.0),
                      unit=unit, difference=True, how_sure=held(0.3, (-0.4, 1.0)))
    text = report_claims.finding_text(neither)
    assert "consistent" not in text.lower()
    for number, interval in [(0.4, (-0.2, 1.0)), (0.3, (-0.4, 1.0))]:
        assert report_claims.estimate_text(number, interval, unit, level=0.95) in text
    cleared = finding(what="late share, 6 staff less 4", number=0.9, interval=(0.3, 1.6),
                      unit=unit, difference=True, how_sure=held(0.8, (0.2, 1.4)))
    assert "Consistent on" in report_claims.finding_text(cleared)


# --- Pointers (D37) ---------------------------------------------------------------------------


def test_a_pointer_names_the_section_the_table_or_the_packet_file_and_its_row() -> None:
    section = report_claims.pointer_text(Pointer(section="Effect estimation"))
    assert "Effect estimation" in section
    table = report_claims.pointer_text(Pointer(table="Missing values by column"))
    assert "Missing values by column" in table and "table" in table.lower()
    row = report_claims.pointer_text(Pointer(file="effects.csv", row="north"))
    assert "effects.csv" in row and "north" in row and "data packet" in row.lower()


@pytest.mark.parametrize("fields", [{}, {"file": "effects.csv"}])
def test_a_pointer_that_names_nowhere_cannot_be_made(fields: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        Pointer(**fields)


# --- Templates on planted numbers (D30) -------------------------------------------------------


def test_an_estimate_is_written_with_its_unit_and_interval_at_one_precision() -> None:
    assert (report_claims.estimate_text(19.4, (18.9, 20.0), "%", level=0.95)
            == "19.4% (95% interval 18.9% to 20.0%)")
    assert (report_claims.estimate_text(-0.9, (-1.6, -0.3), "percentage points", level=0.95)
            == f"{MINUS}0.9 percentage points (95% interval {MINUS}1.6 to {MINUS}0.3)")


def test_a_claim_states_its_own_level_never_a_fixed_95() -> None:
    assert (report_claims.estimate_text(19.4, (18.6, 20.2), "%", level=0.99)
            == "19.4% (99% interval 18.6% to 20.2%)")
    at_90 = finding(level=0.9, interval=(19.0, 19.8))
    assert "90% interval 19.0% to 19.8%" in report_claims.finding_text(at_90)
    assert "95%" not in report_claims.finding_text(at_90)
    held_at_90 = finding(level=0.9, how_sure=held(-1.9, (-2.8, -0.9)), unit="points",
                         number=-1.0, interval=(-1.5, -0.5))
    assert "90% interval" in report_claims.finding_text(held_at_90)
    assert "95%" not in report_claims.finding_text(held_at_90)


def test_an_estimate_or_an_end_just_below_0_keeps_its_digits() -> None:
    texts = report_claims.estimate_and_interval_texts
    assert texts(-0.0004, (-0.001478, 0.0006)) == [
        f"{MINUS}0.0004", f"{MINUS}0.001478", "below 0.001"]
    assert texts(-0.002, (-0.004, -0.0004)) == [
        f"{MINUS}0.002", f"{MINUS}0.004", f"{MINUS}0.0004"]


@pytest.mark.parametrize("level", [0, 1, 1.5, -0.1])
def test_a_claims_level_is_a_proportion_between_0_and_1(level: float) -> None:
    with pytest.raises(ValueError):
        finding(level=level)


def test_an_interval_is_written_with_enough_places_to_show_its_width() -> None:
    twelve = report_claims.estimate_text(12, (11.6, 12.4), "", level=0.95)
    assert twelve == "12.0 (95% interval 11.6 to 12.4)"
    assert report_claims.estimate_text(3, (3, 3), "", level=0.95) == "3 (95% interval 3 to 3)"


def test_an_estimate_outside_its_own_interval_is_refused() -> None:
    with pytest.raises(ValueError, match="outside"):
        report_claims.check_estimate(0.087, (0.1097, 0.1328))
    with pytest.raises(ValueError):
        finding(number=21.0)


@pytest.mark.parametrize(("number", "interval", "stateable"), [
    (19.4, (18.9, 20.0), True),
    (3.0, (3.0, 3.0), True),
    (0.087, (0.1097, 0.1328), False),
    (math.nan, (18.9, 20.0), False),
    (19.4, (math.inf, 20.0), False),
    (19.4, (20.0, 18.9), False),
])
def test_whether_an_estimate_can_be_stated_is_check_estimate_s_answer(
        number: float, interval: tuple[float, float], stateable: bool) -> None:
    # One predicate in report_claims, where each Workflow wrapped check_estimate in its own
    # try/except (09's Standards review).
    assert report_claims.is_stateable(number, interval) is stateable


def test_a_graph_s_caption_states_its_headline_s_number_through_one_template() -> None:
    # Effects', experiment's and describe's graphs each wrote this sentence their own way
    # (09's Standards review); the number reads as the Headline writes it (07's stop 5).
    caption = "Each dot is an estimate with its interval."
    assert report_claims.caption_stating(caption, None) == caption
    headline = finding()
    stated = report_claims.caption_stating(caption, headline)
    assert stated.startswith(caption)
    assert headline.what in stated
    assert report_claims.estimate_text(headline.number, headline.interval, headline.unit,
                                       level=headline.level) in stated


def test_a_difference_names_its_direction_only_where_the_interval_clears_zero() -> None:
    higher = report_claims.difference_text("mean order value, High less Low", 96.48,
                                           (85.77, 107.2), "", level=0.95).lower()
    assert "higher" in higher and "lower" not in higher and "96.48" in higher
    lower = report_claims.difference_text("late share, 6 staff less 4", -0.9, (-1.6, -0.3),
                                          "percentage points", level=0.95).lower()
    assert "lower" in lower and "higher" not in lower and "0.9" in lower
    unclear = report_claims.difference_text("late share at west, 6 staff less 4", 3.5,
                                            (-0.5, 7.6), "percentage points",
                                            level=0.95).lower()
    assert "higher" not in unclear and "lower" not in unclear
    assert "3.5" in unclear and "7.6" in unclear


def test_within_every_group_only_where_no_groups_interval_holds_zero() -> None:
    every = report_claims.within_groups_text(
        "late share, 6 staff less 4",
        {"north": (8.4, (6.5, 10.3)), "west": (3.6, (0.4, 7.6))},
        "percentage points", "site", level=0.95).lower()
    assert "within every site" in every
    one_holds_zero = report_claims.within_groups_text(
        "late share, 6 staff less 4",
        {"north": (8.4, (6.5, 10.3)), "west": (3.5, (-0.5, 7.6))},
        "percentage points", "site", level=0.95).lower()
    assert "every" not in one_holds_zero
    assert "west" in one_holds_zero
    opposite = report_claims.within_groups_text(
        "late share, 6 staff less 4",
        {"north": (8.4, (6.5, 10.3)), "south": (-2.1, (-3.0, -1.2))},
        "percentage points", "site", level=0.95).lower()
    assert "every" not in opposite


RANKING = (("Region", 0.31), ("Priority", 0.22), ("Channel", 0.05))


def test_a_rank_is_stated_with_its_score_and_first_only_where_the_table_puts_it_first() -> None:
    first = report_claims.ranked_text("Region", RANKING, "importance")
    assert first == "Region ranks first by importance, at 0.31; Priority is next, at 0.22."
    second = report_claims.ranked_text("Priority", RANKING, "importance")
    assert second == ("Priority ranks 2nd of 3 by importance, at 0.22; Region ranks first, "
                      "at 0.31.")
    assert "most" not in (first + second).lower()


# --- The shared check (D04, D14 criterion 1) --------------------------------------------------


GOOD = (
    "Orders late: 19.4% (95% interval 18.9% to 20.0%)",
    "Mean order value is higher at High than Low by 96.48 (95% interval 85.77 to 107.2)",
    "Late share is lower with 6 staff than 4 by 0.9 percentage points (95% interval 0.3 to "
    "1.6)",
    "AUC on the rows set aside: 0.6813 (95% interval 0.6694 to 0.6933)",
    "Median miss on the rows set aside: 49.86 (95% interval 48.34 to 51.36)",
)


def overview(findings_body: str | None) -> str:
    """An overview page as `render_overview` lays it out, its Principal findings section
    holding `findings_body`, or no such section where it is None."""
    sections = []
    if findings_body is not None:
        sections.append(f'<section id="findings"><h2>Principal findings</h2>\n{findings_body}'
                        "\n</section>")
    sections.append('<section id="topics"><h2>Topic index</h2>\n<ul><li><a href="eda.html">'
                    "What do the data look like?</a> — Completed</li></ul>\n</section>")
    body = "\n".join(sections)
    return ("<!DOCTYPE html><html><head><title>Report overview</title></head><body>"
            f"<h1>Report overview</h1><div class=\"article-grid\"><article>\n{body}\n"
            "</article></div></body></html>")


def listed(*texts: str) -> str:
    items = "".join(f'<li><p>{text} <a href="eda.html#rates">See evidence</a></p></li>'
                    for text in texts)
    return overview(f"<ol>{items}</ol>")


@pytest.mark.parametrize("count", [3, 4, 5])
def test_three_to_five_findings_each_with_a_number_and_interval_pass(count: int) -> None:
    assert report_checks.principal_findings_problems_in(listed(*GOOD[:count])) == []


@pytest.mark.parametrize("count", [1, 2])
def test_one_or_two_findings_pass_with_the_line_saying_only_that_many_held_a_number(
        count: int) -> None:
    """D44: a run with only 1 or 2 numbers with intervals shows them, and says so."""
    line = f"<p>{report_claims.few_findings_text(count)}</p>"
    assert report_checks.principal_findings_problems_in(
        listed(*GOOD[:count]).replace("</ol>", f"</ol>{line}")) == []


def test_the_few_findings_line_says_how_many_and_why() -> None:
    assert report_claims.few_findings_text(1) == (
        "Only 1 of this run's results came with both a number and its interval, so it has "
        "1 Principal finding, not the usual 3 to 5.")
    assert "2 Principal findings" in report_claims.few_findings_text(2)
    for count in (0, 3):
        with pytest.raises(ValueError):
            report_claims.few_findings_text(count)


def test_the_one_line_saying_there_are_none_passes() -> None:
    assert report_checks.principal_findings_problems_in(overview(f"<p>{NO_FINDINGS}</p>")) == []


@pytest.mark.parametrize("page", [
    pytest.param(overview(None), id="no findings section"),
    pytest.param(listed(*GOOD[:2]), id="two findings with no line saying why"),
    pytest.param(listed(*GOOD, "Orders cancelled: 2.0% (95% interval 1.9% to 2.2%)"),
                 id="six findings"),
    pytest.param(listed(*GOOD[:2], "Orders late rose"), id="no number"),
    pytest.param(listed(*GOOD[:2], "Orders late: 19.4%"), id="no interval"),
    pytest.param(listed(*GOOD[:2], "Orders late rose (95% interval 1.2 to 3.4)"),
                 id="an interval with no number"),
    pytest.param(listed(*GOOD[:2], "EDA for Revenue used 20,787 eligible Training rows."),
                 id="explore's row-count lead"),
    pytest.param(listed(*GOOD[:2], "3,954 rows are late: 19.4% (95% interval 18.9% to "
                                   "20.0%)"), id="a row count beside an interval"),
    pytest.param(listed(*GOOD[:2], "Orders late: 19.4% (95% interval 18.9% to 20.0%), n = "
                                   "20,365"), id="n ="),
    pytest.param(listed(*GOOD[:2], "Order value differs by priority: 96.48 (95% interval "
                                   "85.77 to 107.2), p < 0.001"), id="a p-value"),
    pytest.param(listed(*GOOD[:2], "Order value differs by priority: 96.48 (95% interval "
                                   "85.77 to 107.2), t = 17.6"), id="a test statistic"),
    pytest.param(listed(*GOOD[:2], "gradient_boosting ranked first for order_value on "
                                   "Validation."), id="a bare rank"),
])
def test_an_overview_that_breaks_d04_is_found(page: str) -> None:
    problems = report_checks.principal_findings_problems_in(page)
    assert problems != []
    assert all(isinstance(problem, str) and problem for problem in problems)


def test_findings_made_through_the_shared_type_pass_the_check_on_a_rendered_overview() -> None:
    contributions = (Contribution(key="eda", renderer=render_topic, required=("summary",)),)
    plans = planned_topics(contributions, {"summary": 42}, run_file={})
    pages = render_topic(TOPICS["eda"], context="<p>Orders</p>", sections=[
        Section(key="rates", label="Weekly rates", finding="<p>42 orders.</p>")])
    index = EvidenceIndex([Evidence(key="orders", destination="eda.html#rates")])
    findings = [
        finding(),
        finding(what="mean order value, High less Low", number=96.48,
                interval=(85.77, 107.2), unit="", difference=True, how_sure=HELD),
        finding(what="late share, 6 staff less 4", number=-0.9, interval=(-1.6, -0.3),
                unit="percentage points", difference=True, how_sure=MEASURED,
                pointer=Pointer(file="effects.csv", row="overall")),
    ]
    html = render_overview(plans, pages={"eda": pages}, index=index, findings=findings)
    assert report_checks.principal_findings_problems_in(html) == []
    assert "19.4% (95% interval 18.9% to 20.0%)" in unescape(html)


@pytest.mark.parametrize("name", sorted(workflows.WORKFLOWS))
def test_each_workflow_picks_its_principal_findings_in_one_function(name: str) -> None:
    # D45: which findings lead a Report is chosen in one `_principal_findings` in each
    # Workflow's Report code, the seam a later change edits once.
    code = inspect.getmodule(workflows.WORKFLOWS[name].report)
    assert callable(getattr(code, "_principal_findings", None)), code.__name__
    assert not hasattr(code, "_findings"), code.__name__
