"""Read the overview that the publisher will place alongside the Topic pages."""

import inspect
import re
from functools import partial
from html import unescape
from statistics import median

import pytest
from scaling import allowed_growth, report_cost

from eda_helper.records import Exposure
from eda_helper.report_claims import NO_FINDINGS, few_findings_text
from eda_helper.report_evidence import Evidence, EvidenceIndex
from eda_helper.report_overview import WrittenFinding, render_overview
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
