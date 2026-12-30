"""Read the overview that the publisher will place alongside the Topic pages."""

import inspect
import json
import re
from functools import partial
from html import unescape
from pathlib import Path
from statistics import median

import pytest
import report_checks
from scaling import allowed_growth, report_cost

from eda_helper import report_claims, workflows
from eda_helper.page import VIEWS
from eda_helper.paths import PACKET_FOLDER
from eda_helper.records import Exposure
from eda_helper.report_history import PUBLICATION
from eda_helper.report_claims import (NO_FINDINGS, Pointer, did_not_hold, estimate_text,
                                      few_findings_text, held, how_sure_text, measured,
                                      not_checked, pointer_text)
from eda_helper.report_evidence import Evidence, EvidenceIndex
from eda_helper.report_overview import Finding, WrittenFinding, render_overview
from eda_helper.report_pages import Section, TopicPage, render_topic
from eda_helper.report_topics import TOPICS, Contribution, PlannedTopic, planned_topics


def plans(*keys: str) -> tuple[PlannedTopic, ...]:
    contributions = tuple(Contribution(key=key, renderer=render_topic, required=("summary",))
                          for key in keys)
    return planned_topics(contributions, {"summary": 42}, run_file={})


def pages(key: str) -> list[TopicPage]:
    section = Section(key="rates", label="Weekly rates", finding="<p>42 orders.</p>")
    return render_topic(TOPICS[key], context="<p>Orders</p>", sections=[section])


def evidence(key: str) -> EvidenceIndex:
    return EvidenceIndex([Evidence(key="orders", destination=f"{key}.html#rates")])


@pytest.mark.scaling
def test_overview_growth_with_principal_findings() -> None:
    jobs = []
    for count in (2048, 4096):
        findings = [WrittenFinding(topic="eda", text=f"Orders rose in region {i:04}",
                                   evidence="orders", targets=("Orders",))
                    for i in range(count)]
        render = partial(render_overview, plans("eda"), pages={"eda": pages("eda")},
                         index=evidence("eda"), findings=findings)
        html = render()
        citations = html.count('href="eda.html#rates">See evidence')
        assert citations == count
        assert html.count('href="eda.html#rates">Orders</a>') == 1
        jobs.append((count, citations, render))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(cost.observed_range, small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= allowed_growth() * small.peak_bytes


def test_excluded_detail_stays_private_but_the_affected_finding_keeps_its_warning() -> None:
    finding = WrittenFinding(topic="eda", text="Orders rose", evidence="orders",
                             warnings=("The mix changed",), limitations=("Only two weeks",),
                             targets=("Revenue", "Volume"))
    private = WrittenFinding(topic="data_stability", text="Private branch totals",
                             evidence="private")
    html = render_overview(
        plans("eda", "data_stability"), pages={"eda": pages("eda")},
        index=evidence("eda"), findings=[private, finding], excluded={"data_stability"},
        inapplicable={"confirmation": "No Confirmation rows"})
    assert "Private branch totals" not in html
    assert html.count("Orders rose") == 1
    text = unescape(re.sub("<[^>]+>", " ", html))
    start = text.index("Orders rose")
    question = text.index(TOPICS["eda"].question, start)
    assert "The mix changed" in text[start:question]
    assert "Only two weeks" in text[start:question]
    for target in ("Revenue", "Volume"):
        assert target in text[question:]
    for status in ("completed", "excluded", "inapplicable"):
        assert status in text[question:].lower()
    assert "No Confirmation rows" in text
    assert 'href="eda.html#rates"' in html[:html.index(TOPICS["eda"].question)]
    for key in ("data_stability", "confirmation", "model_selection"):
        assert f"{key}.html" not in html


def test_shared_result_keeps_each_targets_routes_and_qualifications_once() -> None:
    first = WrittenFinding(topic="eda", text="Orders rose", evidence="orders",
                           targets=("Revenue",), warnings=("The mix changed",),
                           limitations=("Only two weeks",))
    second = WrittenFinding(topic="eda", text="Orders rose", evidence="orders",
                            targets=("Volume",), warnings=("Counts provisional",),
                            limitations=("One store",))
    html = render_overview(plans("eda"), pages={"eda": pages("eda")},
                           index=evidence("eda"), findings=[first, second, first])
    for phrase in ("Orders rose", "See evidence", "The mix changed", "Only two weeks",
                   "Counts provisional", "One store"):
        assert html.count(phrase) == 1
    for target in ("Revenue", "Volume"):
        assert html.count(f'href="eda.html#rates">{target}</a>') == 1


def test_one_or_two_findings_are_shown_with_the_line_saying_only_that_many() -> None:
    """D44: fewer than 3 findings are shown, never dropped for the line saying there are none,
    with the line saying only that many came with a number and its interval."""
    finding = WrittenFinding(topic="eda", text="Orders rose", evidence="orders")
    html = render_overview(plans("eda"), pages={"eda": pages("eda")}, index=evidence("eda"),
                           findings=[finding])
    assert "Orders rose" in html
    assert few_findings_text(1) in unescape(html)
    assert NO_FINDINGS not in unescape(html)


def test_a_completed_topic_without_a_page_stops_publication() -> None:
    with pytest.raises(ValueError, match="eda"):
        render_overview(plans("eda"), pages={}, index=EvidenceIndex([]), findings=[])


def test_an_uncited_claim_stops_publication() -> None:
    claim = WrittenFinding(topic="eda", text="Orders rose", evidence="lost")
    with pytest.raises(ValueError, match="lost"):
        render_overview(plans("eda"), pages={"eda": pages("eda")},
                        index=evidence("eda"), findings=[claim])


def test_measure_and_group_link_to_the_same_forecast() -> None:
    key = "forecast_results"
    finding = WrittenFinding(topic=key, text="Expect 42 orders", evidence="orders",
                             measure="Orders <weekly>", group="North")
    html = render_overview(plans(key), pages={key: pages(key)}, index=evidence(key),
                           findings=[finding])
    assert html.count("Expect 42 orders") == 1
    assert "Orders <weekly>" not in html
    pattern = r'<a\b[^>]*href="forecast_results\.html#rates"[^>]*>(.*?)</a>'
    links = re.findall(pattern, html, re.S)
    assert any("Orders <weekly>" in unescape(label) for label in links)
    assert any("North" in label for label in links)


def test_ambiguous_routes_identify_the_numbered_principal_finding() -> None:
    key = "forecast_results"
    sections = [Section(key=name, label=name, finding="<p>Orders</p>")
                for name in ("weekly", "monthly")]
    rendered = render_topic(TOPICS[key], context="<p>Orders</p>", sections=sections)
    index = EvidenceIndex([Evidence(key=name, destination=f"{key}.html#{name}")
                           for name in ("weekly", "monthly")])
    findings = [WrittenFinding(topic=key, text=text, evidence=name, targets=("Sales",),
                               measure="Orders", group="North")
                for text, name in (("Monthly total", "monthly"), ("Weekly total", "weekly"))]
    html = render_overview(plans(key), pages={key: rendered}, index=index, findings=findings)
    assert any("Monthly total" in items and "Weekly total" in items
               for items in re.findall("<ol>(.*?)</ol>", html, re.S))
    for label in ("Sales", "Orders · North", "North · Orders"):
        assert f'href="{key}.html#monthly">{label} — finding 1</a>' in html
        assert f'href="{key}.html#weekly">{label} — finding 2</a>' in html


def test_uncertain_history_is_visible_alongside_possible_prior_exposure() -> None:
    exposures = [Exposure(run="legacy"), Exposure(run="recent", dataset="orders-v2",
                                                  target="Returns", status="possible")]
    html = render_overview(plans("eda"), pages={"eda": pages("eda")}, index=evidence("eda"),
                           findings=[], exposures=exposures)
    for word in ("legacy", "unknown", "recent", "orders-v2", "Returns", "possible", "exposure"):
        assert word.lower() in html.lower()


def test_render_overview_takes_no_failed_topics() -> None:
    """`ReportPlan.failed` is gone, so the overview is not told of failed Topics."""
    assert "failed" not in inspect.signature(render_overview).parameters


def test_the_topic_index_names_each_topic_by_its_short_name_beside_its_question() -> None:
    """D03: the index finds a Topic by its short name and keeps its question beside it,
    whether the Topic was completed, excluded or does not apply."""
    html = render_overview(
        plans("eda", "data_stability"), pages={"eda": pages("eda")},
        index=evidence("eda"), findings=[], excluded={"data_stability"},
        inapplicable={"confirmation": "No Confirmation rows"})
    for key in ("eda", "data_stability", "confirmation"):
        topic = TOPICS[key]
        entry = row_of(html, key)
        text = " ".join(report_checks.text_of(entry).split())
        assert text.startswith(topic.name), key
        assert topic.question in text, key
    link, = [element for element in report_checks.elements_of(row_of(html, "eda"))
             if element.tag == "a"]
    assert link.attributes["href"] == "eda.html"
    assert report_checks.text_of(link).strip() == TOPICS["eda"].name


def test_the_topic_index_keeps_a_workflow_s_own_question_beside_the_topic_s_name() -> None:
    own = "How did the estimates compare on rows set aside for checking?"
    planned = planned_topics((Contribution(key="confirmation", renderer=render_topic,
                                           required=("summary",), question=own),),
                             {"summary": 42}, run_file={})
    html = render_overview(planned, pages={"confirmation": pages("confirmation")},
                           index=evidence("confirmation"), findings=[])
    entry = row_of(html, "confirmation")
    link, = [element for element in report_checks.elements_of(entry) if element.tag == "a"]
    assert report_checks.text_of(link).strip() == "Confirmation"
    assert own in " ".join(report_checks.text_of(entry).split())
    assert TOPICS["confirmation"].question not in html


# --- The overview in three views (D37, D40) ---------------------------------------------------

# One Principal finding of each kind of how sure, each pointing to a different kind of place.
VIEWED_FINDINGS = (
    Finding(topic="eda", evidence="rates", what="the weekly order rate", number=42.5,
            interval=(40.5, 44.5), unit="orders", level=0.95,
            pointer=Pointer(section="Weekly rates"), how_sure=held(41.5, (39.5, 43.5)),
            warnings=("Eligible Training rows only.",)),
    Finding(topic="eda", evidence="late", what="the late share", number=12.5,
            interval=(10.5, 14.5), unit="%", level=0.95,
            pointer=Pointer(table="Late orders by site"), how_sure=measured(11.5, (9.5, 13.5))),
    Finding(topic="eda", evidence="gap", what="the gap between High and Low orders",
            number=96.5, interval=(85.5, 107.5), unit="", level=0.95, difference=True,
            pointer=Pointer(file=f"{PACKET_FOLDER}/test/grid.json", row="priority"),
            how_sure=not_checked("a Describe run doesn't open the rows set aside")),
    Finding(topic="eda", evidence="returns", what="the returns share", number=3.5,
            interval=(2.5, 4.5), unit="%", level=0.95, pointer=Pointer(section="Returns"),
            how_sure=did_not_hold(6.5, (5.5, 7.5))),
)
# The verdict each Decide group's heading opens with, by how sure its findings are.
VERDICTS = {"held": "consistent", "did not hold": "different", "measured": "measured",
            "not checked": "not checked"}
LONG_OPENING = ("<p>This explore run read the Clean dataset clean-orders-1 for 2 Targets, each "
                "with its own section: order_value, a number, and late, a yes or no. EDA used "
                "the eligible Training rows. The last step opened the Confirmation part to "
                "score the models chosen on the Validation part, once for each Target, the "
                "once it is meant for. Of its 641 claims, 1 is primary, on a declared "
                "hypothesis; 22 were checked on the Confirmation part; and 618 are "
                "exploratory, to be checked on fresh data before anyone acts on them.</p>"
                '<p class="notice">Two Targets share one model.</p>')


def viewed_overview(opening: str = "") -> str:
    index = EvidenceIndex([Evidence(key=finding.evidence,
                                    destination=f"eda.html#{finding.evidence}")
                           for finding in VIEWED_FINDINGS])
    return render_overview(plans("eda"), pages={"eda": pages("eda")}, index=index,
                           findings=VIEWED_FINDINGS, opening=opening)


def seen_text(element: report_checks.Element | str) -> str:
    """The text a reader sees of `element`: the inside of a folded `<details>` but its
    summary, the page's `<head>`, scripts and styles left out."""
    if isinstance(element, str):
        return element
    if element.tag in {"head", "script", "style", "template"}:
        return ""
    folded = element.tag == "details" and "open" not in element.attributes
    children = [child for child in element.children
                if not (folded and isinstance(child, report_checks.Element)
                        and child.tag != "summary")]
    return " ".join("".join(seen_text(child) for child in children).split())


def findings_in(root: report_checks.Element) -> report_checks.Element:
    section, = [element for element in report_checks.elements_of(root)
                if element.tag == "section" and element.attributes.get("id") == "findings"]
    return section


def item_of(root: report_checks.Element, finding: Finding) -> report_checks.Element:
    """The Principal findings' list item stating `finding`, found by what it measures."""
    item, = [element for element in report_checks.elements_of(findings_in(root))
             if element.tag == "li"
             and finding.what.lower() in report_checks.text_of(element).lower()]
    return item


def numbers_in(text: str) -> set[float]:
    return {float(number) for number in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))}


def states_its_number(text: str, finding: Finding) -> bool:
    """Whether `text` gives the finding's number and both ends of its interval."""
    return {finding.number, *finding.interval} <= numbers_in(text)


def place_of(pointer: Pointer) -> str:
    return pointer.section or pointer.table or pointer.file


def test_brief_states_each_finding_in_order_with_its_pointer_and_warnings_open() -> None:
    """D40: Brief is round 2's `a`: each Principal finding in plain words, in the run's order,
    with its number, interval and warnings in sight and where its detail is (D37); no group
    headings, which are Decide's."""
    brief = report_checks.in_view(viewed_overview(), "brief")
    items = [element for element in report_checks.elements_of(findings_in(brief))
             if element.tag == "li"]
    assert len(items) == len(VIEWED_FINDINGS)
    for item, finding in zip(items, VIEWED_FINDINGS, strict=True):
        text = seen_text(item)
        assert finding.what.lower() in text.lower()
        assert states_its_number(text, finding), text
        assert pointer_text(finding.pointer) in text, text
        for warning in finding.warnings:
            assert warning in text
    assert not [element for element in report_checks.elements_of(findings_in(brief))
                if element.tag == "h3"]


def test_decide_groups_the_findings_by_how_sure_under_a_heading_naming_the_verdict() -> None:
    """D40: Decide is round 2's `c`: the findings grouped by how sure they are, each group's
    heading opening with its verdict, every finding under the heading of its own kind."""
    decide = findings_in(report_checks.in_view(viewed_overview(), "decide"))
    heading_of: dict[str, str] = {}
    heading = None
    for element in report_checks.elements_of(decide):
        if element.tag == "h3":
            heading = seen_text(element).lower()
        elif element.tag == "li":
            assert heading is not None, "A Decide finding comes before any group heading."
            heading_of[seen_text(element).lower()] = heading
    for finding in VIEWED_FINDINGS:
        found = [heading for text, heading in heading_of.items()
                 if finding.what.lower() in text]
        assert len(found) == 1, finding.what
        assert found[0].startswith(VERDICTS[finding.how_sure.kind]), found[0]
    headings = [seen_text(element) for element in report_checks.elements_of(decide)
                if element.tag == "h3"]
    assert len(headings) == len(set(headings)) == len(VERDICTS)


def test_decide_puts_a_line_under_each_finding_with_its_number_interval_and_place() -> None:
    """D40: under each finding Decide adds a line Brief doesn't show: the finding's number,
    its interval and where to look."""
    html = viewed_overview()
    brief = report_checks.in_view(html, "brief")
    decide = report_checks.in_view(html, "decide")
    for finding in VIEWED_FINDINGS:
        brief_item = item_of(brief, finding)
        brief_texts = {seen_text(element) for element in report_checks.elements_of(brief_item)}
        sentence = min((text for text in brief_texts if states_its_number(text, finding)),
                       key=len)
        decide_item = item_of(decide, finding)
        lines = [text for element in report_checks.elements_of(decide_item)[1:]
                 if (text := seen_text(element)) not in brief_texts
                 and sentence not in text and states_its_number(text, finding)
                 and place_of(finding.pointer) in text]
        assert lines, f"No line under {finding.what} in Decide."


def test_each_finding_keeps_one_route_to_its_detail_in_every_view() -> None:
    """D37, and 01's beginner reader: a finding's pointer is its one route to its detail, not
    the pointer and a "See evidence" link both."""
    html = viewed_overview()
    for view in VIEWS:
        root = report_checks.in_view(html, view)
        for finding in VIEWED_FINDINGS:
            item = item_of(root, finding)
            links = [element.attributes.get("href") for element
                     in report_checks.elements_of(item) if element.tag == "a"]
            assert links == [f"eda.html#{finding.evidence}"], (view, finding.what, links)
            assert "See evidence" not in seen_text(item), (view, finding.what)


def test_the_overview_says_once_in_every_view_that_the_data_packet_holds_every_table() -> None:
    """D37: the overview says once, in sight in every view, that the Data packet holds every
    table, and names where it is: its folder."""
    html = viewed_overview()
    for view in VIEWS:
        root = report_checks.in_view(html, view)
        assert seen_text(root).lower().count("every table") == 1, view
        smallest = min((element for element in report_checks.elements_of(root)
                        if "every table" in seen_text(element).lower()),
                       key=lambda element: len(seen_text(element)))
        said = seen_text(smallest)
        assert "data packet" in said.lower(), said
        hrefs = [element.attributes.get("href", "")
                 for element in report_checks.elements_of(smallest) if element.tag == "a"]
        named = re.search(rf"\b{PACKET_FOLDER}\b", re.sub("(?i)data packet", "", said))
        assert named or any(href.startswith(PACKET_FOLDER) for href in hrefs), said


def test_brief_and_decide_reach_the_first_headline_within_about_60_words() -> None:
    """D14's criterion 6 on the overview: a long opening doesn't stand before the Principal
    findings in Brief or Decide, while Evidence shows all of it and no view hides a finding,
    a warning or a notice (D18)."""
    html = viewed_overview(LONG_OPENING)
    assert report_checks.words_before_headline_in(html) == []
    assert report_checks.hidden_by_a_view_in(html) == []
    assert report_checks.page_without_views_in(html) == []
    evidence = seen_text(report_checks.in_view(html, "evidence"))
    assert "618 are exploratory" in evidence
    assert "Two Targets share one model." in evidence
    for finding in VIEWED_FINDINGS:
        assert finding.text in evidence
        for warning in finding.warnings:
            assert warning in evidence


def test_the_run_s_opening_has_an_id_a_reader_can_cite() -> None:
    """12's sweep: "About this run" held the claim counts and the ranking rule with no id a
    reader could cite. It keeps its place before the Principal findings, since its notices
    (a Confirmation part opened more than once, Proposals still open) qualify them (18's
    beginner reader), and gets an id."""
    html = viewed_overview(LONG_OPENING)
    about = html[html.index('id="about"'):]
    assert about.index("About this run") < about.index("618 are exploratory")
    assert html.index('id="about"') < html.index("Principal findings")
    assert report_checks.words_before_headline_in(html) == []


# --- 05 and 06's leftovers: the views' polish (build ticket 16) ------------------------------

# The run's order, unlike the order of the kinds of how sure: not checked, did not hold, held,
# measured.
RUN_ORDER = (VIEWED_FINDINGS[2], VIEWED_FINDINGS[3], VIEWED_FINDINGS[0], VIEWED_FINDINGS[1])
# A file a link's words name: a path or a file name with its extension.
NAMED_FILE = re.compile(r"[\w./-]+\.(?:csv|json|svg|html)\b")


def overview_of(findings: tuple[Finding, ...], **options: object) -> str:
    index = EvidenceIndex([Evidence(key=finding.evidence,
                                    destination=f"eda.html#{finding.evidence}")
                           for finding in findings])
    return render_overview(plans("eda"), pages={"eda": pages("eda")}, index=index,
                           findings=findings, **options)


def numbered_items(root: report_checks.Element) -> list[tuple[int, report_checks.Element]]:
    """Each list item under `root` with the number a browser gives it: its `value`, else one
    on from the item before it in its list, the first its list's `start`, else 1."""
    numbered = []
    for element in report_checks.elements_of(root):
        if element.tag != "ol":
            continue
        number = int(element.attributes.get("start") or 1)
        for item in element.children:
            if isinstance(item, report_checks.Element) and item.tag == "li":
                number = int(item.attributes.get("value") or number)
                numbered.append((number, item))
                number += 1
    return numbered


def number_of(root: report_checks.Element, finding: Finding) -> int:
    found = [number for number, item in numbered_items(findings_in(root))
             if finding.what.lower() in report_checks.text_of(item).lower()]
    assert len(found) == 1, (finding.what, found)
    return found[0]


def decide_line_of(html: str, finding: Finding) -> str:
    """The line Decide shows under `finding` and Brief doesn't: the shortest part of its item
    Brief doesn't show that gives the finding's number and interval."""
    brief_texts = {seen_text(element) for element in report_checks.elements_of(
        item_of(report_checks.in_view(html, "brief"), finding))}
    decide_item = item_of(report_checks.in_view(html, "decide"), finding)
    lines = [text for element in report_checks.elements_of(decide_item)[1:]
             if (text := seen_text(element)) not in brief_texts
             and states_its_number(text, finding)]
    assert lines, f"No line under {finding.what} in Decide."
    return min(lines, key=len)


def test_findings_keep_the_run_s_numbers_in_every_view() -> None:
    """05's beginner reader, stops 5 and 6: Decide read 4, 1, 2, 3 and every view had sorted
    the findings by how sure. Each finding keeps its number in the run's order in every view,
    while Decide brings what came out different first."""
    html = overview_of(RUN_ORDER)
    for view in VIEWS:
        root = report_checks.in_view(html, view)
        for place, finding in enumerate(RUN_ORDER, start=1):
            assert number_of(root, finding) == place, (view, finding.what)
    decide = report_checks.in_view(html, "decide")
    first = [item for _, item in numbered_items(findings_in(decide))][0]
    assert "returns share" in report_checks.text_of(first).lower()


def test_decide_s_headings_read_the_how_sure_lines_words() -> None:
    """One set of how-sure words: each Decide group's heading opens with the words its
    findings' how-sure lines open with, from `report_claims.HOW_SURE_WORDS`."""
    decide = findings_in(report_checks.in_view(viewed_overview(), "decide"))
    headings = [seen_text(element) for element in report_checks.elements_of(decide)
                if element.tag == "h3"]
    for finding in VIEWED_FINDINGS:
        words = report_claims.HOW_SURE_WORDS[finding.how_sure.kind]
        line = how_sure_text(finding.how_sure, finding.unit, level=finding.level,
                             claimed=finding.interval)
        assert line.startswith(words), line
        assert [heading for heading in headings if heading.startswith(words)], (words,
                                                                                headings)


@pytest.mark.parametrize("finding", [finding for finding in VIEWED_FINDINGS
                                     if finding.how_sure.kind != "not checked"],
                         ids=lambda finding: finding.how_sure.kind)
def test_decide_s_line_gives_the_checking_number_beside_the_claim_s(finding: Finding) -> None:
    """05's beginner reader, stops 2 and 3: Decide's line repeated the sentence above it and
    called a number that came out different "Estimate", leaving out the number the rows set
    aside gave. The line gives that number beside the claim's, and doesn't repeat the how-sure
    sentence."""
    line = decide_line_of(viewed_overview(), finding)
    checked = estimate_text(finding.how_sure.number, finding.how_sure.interval, finding.unit,
                            level=finding.level)
    assert checked in line, line
    said = how_sure_text(finding.how_sure, finding.unit, level=finding.level,
                         claimed=finding.interval)
    assert said not in line, line


def test_decide_s_line_calls_a_number_that_came_out_different_what_it_is() -> None:
    finding = VIEWED_FINDINGS[3]
    assert finding.how_sure.kind == "did not hold"
    line = decide_line_of(viewed_overview(), finding)
    claimed = estimate_text(finding.number, finding.interval, finding.unit, level=finding.level)
    assert claimed in line, line
    assert "different there" in line[:line.index(claimed)].lower(), line


def test_a_pointer_names_what_its_link_opens() -> None:
    """05's beginner reader, stop 8: 'See the "priority" row of packet/test/grid.json' linked
    to eda.html#gap. A link whose words name a file opens that file."""
    html = viewed_overview()
    for view in VIEWS:
        root = report_checks.in_view(html, view)
        for finding in VIEWED_FINDINGS:
            for link in report_checks.elements_of(item_of(root, finding)):
                if link.tag != "a":
                    continue
                opened = link.attributes.get("href", "").split("#")[0].rsplit("/", 1)[-1]
                for named in NAMED_FILE.findall(seen_text(link)):
                    assert named.rsplit("/", 1)[-1] == opened, (view, seen_text(link),
                                                                 link.attributes.get("href"))


def test_the_packet_line_links_the_data_packet_s_folder() -> None:
    """05's beginner reader, stop 9: the line under the Topic index named the Data packet's
    folder but didn't link it."""
    html = viewed_overview()
    for view in VIEWS:
        root = report_checks.in_view(html, view)
        topics, = [element for element in report_checks.elements_of(root)
                   if element.tag == "section" and element.attributes.get("id") == "topics"]
        line = min((element for element in report_checks.elements_of(topics)
                    if "data packet" in seen_text(element).lower()),
                   key=lambda element: len(seen_text(element)))
        hrefs = [element.attributes.get("href", "") for element
                 in report_checks.elements_of(line) if element.tag == "a"]
        assert any(href.rstrip("/") == PACKET_FOLDER or href.startswith(f"{PACKET_FOLDER}/")
                   for href in hrefs), (view, seen_text(line), hrefs)


def declared_lines_in(html: str, view: str) -> list[str]:
    """Each sentence of the Principal findings, as the view `view` shows them, that names the
    declared tests."""
    text = seen_text(findings_in(report_checks.in_view(html, view)))
    return [sentence for sentence in re.split(r"(?<=\.) ", text)
            if "declared" in sentence.lower()]


def test_the_overview_says_how_many_declared_tests_its_findings_leave_out() -> None:
    """15's leftover: a run that declares more tests than lead its overview (explore's) says
    so under its Principal findings, with how many, from the Report's plan."""
    html = overview_of(VIEWED_FINDINGS, declared_tests_left_out=2)
    for view in VIEWS:
        lines = declared_lines_in(html, view)
        assert len(lines) == 1, (view, lines)
        assert re.search(r"\b2\b", lines[0]), lines[0]
    assert all(declared_lines_in(viewed_overview(), view) == [] for view in VIEWS)


def index_rows(root: report_checks.Element) -> list[report_checks.Element]:
    """The Topic index's rows under `root`, in the page's order: each list item or table row
    of the index's section that no other row holds, a table's heading row left out."""
    index, = [element for element in report_checks.elements_of(root)
              if element.tag == "section" and element.attributes.get("id") == "topics"]

    def rows_in(element: report_checks.Element) -> list[report_checks.Element]:
        found = []
        for child in element.children:
            if isinstance(child, str):
                continue
            if child.tag == "li" or (child.tag == "tr" and any(
                    item.tag == "td" for item in report_checks.elements_of(child))):
                found.append(child)
            else:
                found += rows_in(child)
        return found

    return rows_in(index)


def plain(text: str) -> str:
    return " ".join(text.split())


def _reason_of(row: report_checks.Element, key: str) -> str:
    """What a Topic's row says beyond the Topic's name and its question."""
    text = plain(report_checks.text_of(row))
    for part in (TOPICS[key].name, TOPICS[key].question):
        text = text.replace(part, " ", 1)
    return plain(text.strip(" ()—-:"))


def _page_links(row: report_checks.Element) -> list[str]:
    return [element.attributes.get("href", "") for element in report_checks.elements_of(row)
            if element.tag == "a"
            and re.search(r"(^|/)[a-z_]+(-\d+)?\.html$", element.attributes.get("href", ""))]


def _named_in(record: object) -> set[str]:
    """Every string a record holds, as a value or as a mapping's key."""
    if isinstance(record, str):
        return {record}
    if isinstance(record, dict):
        return set(record) | {name for value in record.values() for name in _named_in(value)}
    if isinstance(record, list):
        return {name for value in record for name in _named_in(value)}
    return set()


def index_problems(html: str, *, filled_by: str | None = None) -> list[str]:
    """What keeps the overview `html`'s Topic index from listing every Topic of `TOPICS`, in
    `TOPICS`' order (D11): each row opens with its Topic's name, and either links the Topic's
    page or, unfilled, links no page and says why and what would fill it. When `filled_by`
    names the Workflow that published it, a row for a Topic that Workflow never fills names a
    Workflow that does."""
    rows = index_rows(report_checks.tree_of(html))
    problems = []
    if len(rows) != len(TOPICS):
        problems.append(f"{len(rows)} rows for {len(TOPICS)} Topics")
    contributed = ({item.key for item in workflows.WORKFLOWS[filled_by].topics}
                   if filled_by else set())
    for (key, topic), row in zip(TOPICS.items(), rows, strict=False):
        text = plain(report_checks.text_of(row))
        if not text.startswith(topic.name):
            problems.append(f"{key}: the row in its place reads {text[:60]!r}")
            continue
        if _page_links(row):
            continue
        reason = _reason_of(row, key)
        if len(reason.split()) < 3:
            problems.append(f"{key}: no reason, only {reason!r}")
        if filled_by and key not in contributed:
            fillers = [workflow.name for workflow in workflows.WORKFLOWS.values()
                       if any(item.key == key for item in workflow.topics)]
            if not any(re.search(rf"\b{name}\b", reason) for name in fillers):
                problems.append(f"{key}: names none of {fillers} in {reason!r}")
    return problems


def published_index_problems(entry: Path, workflow: str | None = None) -> list[str]:
    """`index_problems` of the overview at `entry`, and what keeps the Report's
    `publication.json` from recording every Topic, so a shared copy rebuilt from it lists
    every Topic too."""
    problems = index_problems(entry.read_text(encoding="utf-8"), filled_by=workflow)
    generation = report_checks.publication_folder(entry.parent)
    record = json.loads((generation / PUBLICATION).read_text(encoding="utf-8"))["overview"]
    named = _named_in({name: value for name, value in record.items() if name != "findings"})
    problems += [f"{key}: not in publication.json's overview record"
                 for key in TOPICS if key not in named]
    return problems


def row_of(html: str, key: str, view: str | None = None) -> report_checks.Element:
    """The Topic index's row of the Topic `key`, as the Report view `view` shows it."""
    root = report_checks.in_view(html, view) if view else report_checks.tree_of(html)
    rows = [row for row in index_rows(root)
            if plain(report_checks.text_of(row)).startswith(TOPICS[key].name + " ")
            or plain(report_checks.text_of(row)) == TOPICS[key].name]
    assert len(rows) == 1, (key, len(rows))
    return rows[0]


def test_the_index_lists_every_topic_in_the_toolbox_s_order() -> None:
    """D11: whatever a Workflow fills, its index lists every Topic `TOPICS` holds, in
    `TOPICS`' order, so a new Topic can't be left out. A filled Topic links its page; an
    unfilled one is a row with no page, saying why and what would fill it."""
    filled = ("data_stability", "eda")
    html = render_overview(plans(*filled), pages={key: pages(key) for key in filled},
                           index=evidence("eda"), findings=[],
                           inapplicable={"confirmation": "No Confirmation rows"})
    assert index_problems(html) == []
    rows = index_rows(report_checks.tree_of(html))
    assert [plain(report_checks.text_of(row)).startswith(topic.name)
            for topic, row in zip(TOPICS.values(), rows, strict=True)] == [True] * len(TOPICS)
    for key, row in zip(TOPICS, rows, strict=True):
        links = _page_links(row)
        if key in filled:
            assert links == [f"{key}.html"], key
        else:
            assert links == [], key
    assert "No Confirmation rows" in _reason_of(row_of(html, "confirmation"), "confirmation")


def test_a_topic_left_out_by_the_reporting_scope_names_the_setting_that_brings_it_back(
) -> None:
    """D11: a Topic the Run file's Reporting scope leaves out says so, naming the setting as
    the Run file spells it."""
    html = render_overview(plans("eda", "data_stability"), pages={"eda": pages("eda")},
                           index=evidence("eda"), findings=[], excluded={"data_stability"})
    assert "report.topics" in _reason_of(row_of(html, "data_stability"), "data_stability")
    assert _page_links(row_of(html, "data_stability")) == []


def test_the_evidence_view_shows_every_topic_s_row_open() -> None:
    """Evidence, the view a reader checks a Report in, shows a row for every Topic and each
    unfilled row's reason unfolded; Brief and Decide show the rows as fits them."""
    html = render_overview(plans("eda"), pages={"eda": pages("eda")}, index=evidence("eda"),
                           findings=[], inapplicable={"confirmation": "No Confirmation rows"})
    rows = index_rows(report_checks.in_view(html, "evidence"))
    names = [plain(seen_text(row)) for row in rows]
    assert len(names) == len(TOPICS)
    for topic, name in zip(TOPICS.values(), names, strict=True):
        assert name.startswith(topic.name), name
    assert "No Confirmation rows" in seen_text(row_of(html, "confirmation", "evidence"))
