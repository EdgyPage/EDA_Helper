"""prepare's Report, `eda_helper/report_prepare.py` (build ticket 44), written by the runner at
the end of a prepare run, as a person runs one: `go`, then `accept_all` or `decide`, then `go`
again, until the Clean dataset is exported and the Report written.

Most tests read the Report of one prepare run of the example Study (`eh.example_study`), made
once for the file, and the step results it was written from; a test that needs a Proposal
still open writes the Report again from those results, its Decision taken out. The rest make
small synthetic Raw data of their own: a value no type reads, built to break a page, and a
Split with no date.

Each Workflow's example Report is held here to the honesty and chart-contract checks, one test
each over the Reports `tools/test_registry.py` lists: here, beside prepare's, the costliest of
them to write, so only the others' are written again on this file's worker.
"""

from __future__ import annotations

import contextlib
import csv
import dataclasses
import functools
import html
import io
import json
import re
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import explore_walks
import report_checks
from test_report_overview import published_index_problems
from test_report_run import how_this_run_ran_problems
import test_registry
from test_chart_contract import report_contract_problems_in
from test_report_describe import example as describe_example  # noqa: F401 (a fixture)
from test_report_describe import (
    draws_raw_against_clean, headlines_not_drawn_in, sections_of, topic_pages_without_a_figure,
)
from eda_helper import (clean_dataset, column_types, report, report_prepare,
                        report_overview, report_prepare_shared, report_shared_topics,
                        report_topics, run_file, report_publish, workflows)
from eda_helper.records import StepInputs
from eda_helper.report_pages import Section
from eda_helper.refusals import Refused
from eda_helper.run_log import lineage
from eda_helper.text import number_text
from eda_helper.run import Run

HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'
# The example's Raw data columns, in the order orders.zip holds them.
ORDERS_COLUMNS = ["order_id", "order_date", "billing_date", "site", "channel", "priority",
                  "supplier", "items", "distance_km", "travel_minutes", "fuel_cost",
                  "order_value", "late", "currency"]
BILLING_DATE_DECISION = {"type": "date", "format": "%d/%m/%Y"}
BILLING_DATE_REASON = "Billing is on the first of each month, so the day comes first."
SPLIT_REASON = "A few small suppliers fall below the floors; close enough for a first look."
FUEL_PER_KM = {"name": "fuel_cost_per_km", "operation": "ratio",
               "columns": ["fuel_cost", "distance_km"], "notes": ""}


# --- Running prepare ------------------------------------------------------------------------


@dataclasses.dataclass
class Written:
    """A prepare run's Report as the runner wrote it, its text, and the inputs it was
    written from."""

    report_file: Path
    text: str
    inputs: StepInputs


@contextlib.contextmanager
def inputs_kept(kept: list[StepInputs]) -> Iterator[None]:
    """prepare's Workflow with its real Report, each StepInputs it is given kept in `kept`,
    for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPlan:
        kept.append(inputs)
        return report_prepare.prepare_report(inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "prepare",
                      dataclasses.replace(workflows.PREPARE, report=kept_and_written))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def decide_billing_date(run: Run) -> None:
    """The example's Proposals that warn: billing_date reads both day first and month first,
    so the person chooses; and the Split, whose strata by supplier miss the floors, which
    the person accepts with a reason (0.2 ticket 19 Q3)."""
    content = run_file.read_run_file(run._folder / "run.json")
    decisions = content["decisions"]
    if "type:billing_date" not in decisions:
        run.decide("type:billing_date", BILLING_DATE_DECISION, reason=BILLING_DATE_REASON)
    proposed = [proposal["id"] for proposal in content["proposals"]]
    if "split" in proposed and "split" not in decisions:
        run.decide("split", "accept", reason=SPLIT_REASON)


def written_to_the_end(run: Run, decide: Callable[[Run], None] | None = None, *,
                       decide_first: Callable[[Run], None] | None = None) -> Written:
    """Call `go`, and after each stop `decide_first` (where given), `accept_all` (and
    `decide`, where given), until the run writes its Report; return it."""
    kept: list[StepInputs] = []
    with inputs_kept(kept):
        for _ in range(8):
            if "The run is done" in printed_by(run.go):
                report_file = run._folder / "overview.html"
                assert report_file.is_file()
                return Written(report_file=report_file,
                               text=report_checks.published_text(run._folder),
                               inputs=kept[-1])
            if decide_first is not None:
                printed_by(functools.partial(decide_first, run))
            printed_by(run.accept_all)
            if decide is not None:
                printed_by(functools.partial(decide, run))
    raise AssertionError("The run never finished.")


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Written:
    folder = tmp_path_factory.mktemp("example") / "study"
    study = eh.example_study(folder)
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("prepare", "first-look")

    printed_by(start)

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.zip"]
        content["split"]["date_column"] = "order_date"
        content["combinations"] = [FUEL_PER_KM]
        content["decisions"]["transform:distance_km"] = dict(explore_walks.LOG_BY_HAND)

    edit_run_file(run._folder, name_the_data)
    return written_to_the_end(run, decide_billing_date)


def small_orders(rows: int = 2_190) -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string: a date over two years, a site, a
    Unit key, a whole number with gaps, a skewed positive measure with a few values built to
    break a page, and a yes/no column with "N/A" in it, `rows` of them, seeded."""
    rng = np.random.default_rng(7)
    days = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    dates = days[np.arange(rows) % len(days)]
    staff = rng.poisson(8, rows).astype(str).astype(object)
    staff[rng.random(rows) < 0.03] = ""
    revenue = np.array([f"{value:.2f}" for value in rng.lognormal(4, 0.8, rows)], dtype=object)
    revenue[::400] = HOSTILE
    late = np.where(rng.random(rows) < 0.2, "yes", "no").astype(object)
    late[rng.random(rows) < 0.02] = "N/A"
    return pd.DataFrame({"order_date": dates.strftime("%Y-%m-%d"),
                         "site": rng.choice(["north", "south", "east"], rows),
                         "order_id": [f"R{number:06d}" for number in range(rows)],
                         "staff": staff, "revenue": revenue, "late": late}, dtype=object)


def small_run(tmp_path: Path, change: Callable[[dict[str, object]], None],
              raw: pd.DataFrame | None = None) -> Run:
    """A prepare run in a new Study whose Raw data is `raw`, `small_orders()` where not
    given, its Run file changed by `change`."""
    study = eh.new_study(tmp_path / "study")
    if raw is None:
        raw = small_orders()
    (tmp_path / "study" / "raw" / "orders.csv").write_text(
        raw.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("prepare", "small")

    printed_by(start)

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.csv"]
        change(content)

    edit_run_file(run._folder, name_the_data)
    return run


def split_by_order_date(content: dict[str, object]) -> None:
    """Draw the Split by its order date."""
    content["split"]["date_column"] = "order_date"


def left_as_it_is(content: dict[str, object]) -> None:
    """Change nothing in the Run file."""


def decide_the_split_without_dates(run: Run) -> None:
    """Accept a Split drawn with no date column, which warns while the data has dates."""
    content = run_file.read_run_file(run._folder / "run.json")
    proposed = [proposal["id"] for proposal in content["proposals"]]
    if "split" in proposed and "split" not in content["decisions"]:
        run.decide("split", "accept", reason="Each order stands alone here.")


def cards_of(text: str) -> list[str]:
    """Each column card of a Report's HTML, in order."""
    return re.findall(r'<div class="column-card[^"]*"[^>]*>.*?<!-- end of card -->', text,
                      re.DOTALL)


def card_of(text: str, column: str) -> str:
    """The card of `column` in a Report's HTML."""
    (card,) = [card for card in cards_of(text)
               if f'<h3 class="card-heading"><code>{html.escape(column)}</code>' in card]
    return card


def found(pattern: str, text: str, group: int = 0) -> str:
    """The text `pattern` matches first in `text` (its `group`), failing the test where it
    matches nothing."""
    match = re.search(pattern, text, re.DOTALL)
    assert match is not None, pattern
    return match.group(group)


def confirmation_sentence_of(text: str) -> str:
    """The sentence a Report's Split section shows on what the Confirmation score means."""
    return found(r'<p class="confirmation-sentence">(.*?)</p>', section_of(text, "split"), 1)


def section_of(text: str, anchor: str) -> str:
    """The section of a Report's HTML at `anchor`."""
    match = re.search(rf'<section id="{anchor}">.*?</section>', text, re.DOTALL)
    assert match is not None, anchor
    return match.group()


# --- The whole Report -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def explore_example(tmp_path_factory: pytest.TempPathFactory) -> explore_walks.Written:
    """explore's example Report, as `test_report_explore.py`'s `example` writes it: a fixture
    of this file's own, since that file's imports lead back here."""
    return explore_walks.written_example(tmp_path_factory,
                                         tmp_path_factory.mktemp("example-small"), small=True)


# Each Workflow's example Report, by its module in test_registry.WORKFLOW_REPORTS, as the
# fixture that writes it. A Workflow's Report joins the two checks below by being registered
# there and its example named here; the other Workflows' Reports are checked in their own
# files.
EXAMPLE_REPORTS = {"report_prepare": "example", "report_describe": "describe_example",
                   "report_explore": "explore_example"}
# The other Workflows' Reports, each checked in its own test_report_<workflow>.py.
REPORTS_CHECKED_IN_THEIR_OWN_FILES = ("report_effects", "report_periods", "report_experiment",
                                      "report_forecast")


def examples_in(modules: tuple[str, ...]) -> list[str]:
    """Those of the Report modules `modules` whose example Report is named here."""
    return [module for module in modules if module in EXAMPLE_REPORTS]


def test_each_registered_workflow_s_report_is_checked_here_or_in_its_own_file() -> None:
    held = {*EXAMPLE_REPORTS, *REPORTS_CHECKED_IN_THEIR_OWN_FILES}
    assert sorted(set(test_registry.WORKFLOW_REPORTS) - held) == []


@pytest.mark.parametrize("module", examples_in(test_registry.WORKFLOW_REPORTS))
def test_each_workflow_s_example_report_passes_every_honesty_check(
        module: str, request: pytest.FixtureRequest) -> None:
    example = request.getfixturevalue(EXAMPLE_REPORTS[module])
    assert report_checks.problems_in_report(example.report_file, is_effects=False) == []


@pytest.mark.parametrize("module", examples_in(test_registry.WORKFLOW_REPORTS))
def test_every_graph_of_each_workflow_s_example_report_keeps_the_chart_contract(
        module: str, request: pytest.FixtureRequest) -> None:
    example = request.getfixturevalue(EXAMPLE_REPORTS[module])
    assert example.text.count('<figure class="figure">') > 0
    assert report_contract_problems_in(example.text) == []


def topic(written: Written, key: str) -> str:
    path = report_checks.topic_path(written.report_file.parent, key)
    return path.read_text(encoding="utf-8")


def test_overview_links_the_four_prepare_topics_in_order(example: Written) -> None:
    overview = example.report_file.read_text(encoding="utf-8")
    keys = ("data_quality", "data_preparation", "population_and_sampling", "preparation_impact")
    positions = [overview.index(f'/{key}.html"') for key in keys]
    assert positions == sorted(positions)
    assert "profile:data-quality" in topic(example, "data_quality")
    assert "type:billing_date" in topic(example, "data_preparation")
    assert "table:split-coverage" in topic(example, "population_and_sampling")
    assert "Training" in topic(example, "preparation_impact")
    assert not (example.report_file.parent / "report.html").exists()


def topic_sections(inputs: StepInputs, key: str) -> str:
    contribution = next(item for item in workflows.PREPARE.topics if item.key == key)
    links = report.links_of(inputs, report_prepare_shared._clean_dataset_columns(inputs))
    report_prepare.register_preparation(report_prepare._clean_folder(inputs), links)
    return "".join(section.finding for section in contribution.renderer(inputs, links))


def test_the_summary_says_what_the_run_made(example: Written) -> None:
    summary = example.report_file.read_text(encoding="utf-8")
    assert "clean-orders-1" in summary
    assert "50,183 rows" in summary
    assert "14 columns" in summary
    assert "this run makes no claim." in summary
    # Build 44's stop: no claim, so no paragraph on the claims' badges, and said once.
    assert summary.count("makes no claim") == 1
    assert "badge primary" not in summary


def test_the_summary_warns_of_raw_data_changed_while_the_run_was_under_way(
        tmp_path: Path, example: Written) -> None:
    run = small_run(tmp_path, split_by_order_date)
    raw_file = tmp_path / "study" / "raw" / "orders.csv"
    printed_by(run.go)
    raw_file.write_bytes(raw_file.read_bytes().replace(b"north", b"south", 1))
    written = written_to_the_end(run)
    warning = "raw/orders.csv changed while this prepare run was under way"
    assert warning in written.text
    assert "start a new prepare run" in written.text
    assert "changed while this prepare run" not in example.text


def test_prepare_places_requested_graphs_and_explains_refusals(
        example: Written, tmp_path: Path) -> None:
    request = {"kind": "histogram", "y": "items", "x": None, "group": None,
               "parts": ["training"], "table": None}
    content = example.inputs.run_file
    sources = {**content["inputs"], "clean_datasets": ["clean-orders-1"]}
    graphs = [request, {**request, "y": "absent_column"}]
    inputs = dataclasses.replace(example.inputs, run_file={**content, "inputs": sources,
                                                           "graphs": graphs})
    plan = report_prepare.prepare_report(inputs)
    (drawn, _), = plan.graphs
    assert plan.graph_seconds is not None and plan.graph_seconds >= 0
    assert plan.extra_topics[drawn.artifact_id] == ("data_preparation",)
    assert "absent_column" in plan.opening
    settings = run_file.read_run_file(example.report_file.parent / "run.json")
    settings.update(inputs=sources, graphs=graphs)
    with pytest.raises(Refused, match="graphs: .*prepare"):
        report_publish.publish(tmp_path, inputs, plan, workflows.PREPARE.topics, settings,
                               rebuilt=False)


def test_the_raw_data_section_lists_each_source_with_its_rows(example: Written) -> None:
    raw = section_of(example.text, "raw-data")
    assert "orders.zip" in raw
    assert "50,183" in raw
    assert 'data-artifact="profile:raw-data"' in raw
    assert "No Cleaning script ran" in raw


def prepare_sections(inputs: StepInputs) -> list[Section]:
    """Every section of prepare's Topics, rendered from `inputs` as its Report renders them."""
    links = report.links_of(inputs, report_prepare_shared._clean_dataset_columns(inputs))
    report_prepare.register_preparation(report_prepare._clean_folder(inputs), links)
    return sections_of(workflows.PREPARE, inputs, links)


def test_the_overview_leads_with_its_principal_findings_or_says_it_has_none(
        example: Written) -> None:
    plan = report_prepare.prepare_report(example.inputs)
    assert all(isinstance(finding, report_overview.Finding) for finding in plan.findings)
    overview = example.report_file.read_text(encoding="utf-8")
    assert report_checks.principal_findings_problems_in(overview) == []


def test_each_section_with_a_headline_draws_its_number_and_interval(example: Written) -> None:
    assert headlines_not_drawn_in(prepare_sections(example.inputs)) == []


def test_the_summary_s_scope_line_never_contradicts_the_intervals_drawn(
        example: Written) -> None:
    # 07's second reader, stops 2 and 3: "This run makes no claim about a wider population"
    # stood above graphs drawing 95% Wilson intervals, which only mean something of rows
    # beyond these.
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", example.text)).split())
    assert "interval" in text
    assert "no claim about a wider population" not in text


def test_each_topic_page_draws_its_essential_graph(example: Written) -> None:
    assert topic_pages_without_a_figure(example.report_file, workflows.PREPARE) == []


def test_preparation_impact_draws_raw_against_clean(example: Written) -> None:
    impact = topic(example, "preparation_impact")
    assert draws_raw_against_clean(section_of(impact, "distribution_shifts"))
    section, = (section for section in prepare_sections(example.inputs)
                if section.key == "distribution_shifts")
    assert draws_raw_against_clean(section.graph)


# --- One card per column, those needing a Decision first --------------------------------------


def test_one_card_per_column_those_needing_a_decision_first(example: Written) -> None:
    headings = [found(r'<h3 class="card-heading"><code>([^<]+)</code>', card, 1)
                for card in cards_of(example.text)]
    assert sorted(headings) == sorted(ORDERS_COLUMNS)
    # billing_date's type Proposal warned, so it needed a Decision of the person's own.
    assert headings[0] == "billing_date"
    assert headings[1:] == [column for column in ORDERS_COLUMNS if column != "billing_date"]
    assert "needed your own Decision: a Proposal on it carried a warning" in (
        cards_of(example.text)[0])


def test_a_column_with_an_open_proposal_comes_first_and_is_flagged(example: Written) -> None:
    run_file = example.inputs.run_file
    decisions = dict(run_file["decisions"])
    del decisions["type:site"]
    inputs = dataclasses.replace(example.inputs, run_file={**run_file, "decisions": decisions})
    text = topic_sections(inputs, "data_preparation")
    first, second = cards_of(text)[:2]
    assert '<code>site</code>' in first
    assert "waits for your Decision" in first
    assert "Open: waiting for its Decision" in first
    assert '<code>billing_date</code>' in second
    assert '<a href="#proposal-type_3a_site">type:site</a>' in text
    assert 'id="proposal-type_3a_site"' in first


def test_a_column_whose_decision_went_stale_waits_again(example: Written) -> None:
    run_file = example.inputs.run_file
    decisions = dict(run_file["decisions"])
    decisions["type:priority"] = {**decisions["type:priority"], "stale": True}
    inputs = dataclasses.replace(example.inputs, run_file={**run_file, "decisions": decisions})
    first = cards_of(topic_sections(inputs, "data_preparation"))[0]
    assert '<code>priority</code>' in first
    assert "waits for your Decision" in first


def test_each_card_shows_its_proposed_and_decided_type(example: Written) -> None:
    card = card_of(example.text, "billing_date")
    assert "Proposed type: date" in card
    assert ('Decided type: date, as its Decision changed it to {"type": "date", '
            '"format": "%d/%m/%Y"}') in html.unescape(card)
    assert html.escape(BILLING_DATE_REASON, quote=False) in card
    rejected = card_of(example.text, "currency")
    assert "Decided type: categorical" in rejected
    assert "Dropped: it isn't in the Clean dataset" in rejected


def test_each_card_shows_its_missing_values_by_marker_and_its_distinct_count(
        example: Written) -> None:
    card = card_of(example.text, "late")
    assert "230 NULL or empty" in card
    assert '802 read as missing through the marker "N/A"' in card
    assert "So 1,032 are missing in all, and 49,151 read as its type." in card
    assert "2 distinct values" in card
    fuel_cost = card_of(example.text, "fuel_cost")
    assert "none is missing, and all 50,183 read as its type" in fuel_cost
    assert "1,000 or more distinct values (counted up to 1,000)" in fuel_cost


def test_the_columns_section_shows_the_patterns_of_columns_missing_together(
        example: Written) -> None:
    section = section_of(example.text, "columns")
    assert 'data-artifact="table:missing-patterns"' in section
    (artifact,) = [item for result in example.inputs.earlier.values()
                   for item in result.artifacts if item.id == "table:missing-patterns"]
    patterns = pd.DataFrame(artifact.data)
    assert len(patterns) == 10
    shown = text_of(section)
    for columns, rows in zip(patterns["columns missing"], patterns["rows"], strict=True):
        assert columns in shown, columns
        assert number_text(int(rows)) in shown, (columns, rows)


def test_each_card_shows_its_parse_failures_with_their_counts(example: Written) -> None:
    card = card_of(example.text, "distance_km")
    assert "192 values didn't read as numeric" in card
    assert 'They are, with their counts: "12..5" (38)' in card


def test_each_proposal_shows_inline_in_its_column_s_card(example: Written) -> None:
    card = card_of(example.text, "late")
    for proposal_id in ("type:late", "missing:late", "was_missing:late"):
        assert f"<code>{proposal_id}</code>" in card
    assert "Accepted in bulk, by run.accept_all()," in card


def test_a_card_links_its_column_s_lineage(example: Written) -> None:
    card = card_of(example.text, "late")
    assert re.search(r'<a class="predictor" href="library[^"]*#lineage-late">late</a>', card)
    assert 'id="lineage-late"' in example.text


def test_a_category_s_card_draws_its_levels_from_its_profile(example: Written) -> None:
    card = card_of(example.text, "site")
    assert '<svg' in card
    assert "level-counts" in card
    bars = re.findall(r'<rect class="bar"[^>]*><title>([^<]+): ([\d,]+) rows', card)
    assert sum(int(rows.replace(",", "")) for _, rows in bars) == 50_183
    assert "profile/columns.json" in card


def test_a_number_s_and_a_date_s_cards_draw_their_histograms_from_their_bins(
        example: Written) -> None:
    for column, x_title, present in (("distance_km", "distance_km", "distance_km"),
                                      ("order_date", "days since ", "order_date")):
        card = card_of(example.text, column)
        assert '<svg class="chart histogram"' in card, column
        assert x_title in card
        assert "table/histograms.csv" in card
        bars = re.findall(r'<rect class="bar"[^>]*><title>[^<]+: ([\d,]+) rows?</title>',
                          card)
        columns = example.inputs.earlier["transform_proposals"].artifacts
        (bins,) = [artifact for artifact in columns if artifact.id == "table:histograms"]
        rows = bins.data[bins.data["column"] == present]["rows"]
        assert sum(int(count.replace(",", "")) for count in bars) == rows.sum()


def test_a_number_s_histogram_links_the_guide_entry_on_its_bins(example: Written) -> None:
    # Ticket 60's hand-on: prepare's histograms take Freedman-Diaconis bins.
    card = card_of(example.text, "distance_km")
    assert re.search(r'href="library[^"]*#guide-freedman-diaconis-bins"', card)
    methods = example.text.split(f'<section id="{report_checks.METHODS_ID}">', 1)[1]
    methods = methods.split("</article>", 1)[0]
    assert '<section id="guide-freedman-diaconis-bins">' in methods


def test_a_category_with_more_levels_than_its_profile_counts_says_what_is_left_out(
        example: Written) -> None:
    card = card_of(example.text, "supplier")
    # Its profile counts its 20 levels with the most rows: the other 130 are in Other too.
    bars = re.findall(r'<rect class="bar"[^>]*><title>([^<]+): ([\d,]+) rows', card)
    assert len(bars) == 11
    assert bars[-1][0] == "Other (140 levels)"
    assert sum(int(rows.replace(",", "")) for _, rows in bars) == 50_183
    assert "then every other value present as Other" in card


def test_an_ordinal_s_levels_keep_their_order(example: Written) -> None:
    card = card_of(example.text, "priority")
    names = re.findall(r'<rect class="bar"[^>]*><title>([^<:]+):', card)
    assert names == ["Low", "Medium", "High"]


def test_every_failure_example_is_escaped(tmp_path: Path) -> None:
    run = small_run(tmp_path, split_by_order_date)
    written = written_to_the_end(run)
    card = card_of(written.text, "revenue")
    assert html.escape(HOSTILE) in card
    assert HOSTILE not in written.text
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


# --- The Types form, the transforms and the Split ---------------------------------------------


def test_the_types_form_is_shown_whole(example: Written) -> None:
    section = section_of(example.text, "types-form")
    assert "<b>table:types-form</b>" in section
    for column in ORDERS_COLUMNS:
        assert f"<td>{column}</td>" in section
    # The example's columns are each checked on every row: no sample to name.
    assert "sample" not in section


def test_the_types_form_shows_the_catalog_for_a_changed_type(tmp_path: Path) -> None:
    run = small_run(tmp_path, split_by_order_date)

    def decide_site(prepared: Run) -> None:
        content = run_file.read_run_file(prepared._folder / "run.json")
        proposals = {proposal["id"] for proposal in content["proposals"]}
        if "type:site" in proposals and "type:site" not in content["decisions"]:
            prepared.decide("type:site", ["north", "south", "east"],
                            reason="Use the order of service.")

    written = written_to_the_end(run, decide_first=decide_site)
    section = section_of(written.text, "types-form")
    assert "will get" in section.lower()
    assert "table:types-form-confirmed" in section
    cells = re.findall(r"<tr[^>]*>(.*?)</tr>", section, re.DOTALL)
    rows = [row for row in cells if "<td>site</td>" in row]
    assert len(rows) == 1
    assert "ordered codes" in rows[0].lower()
    assert "threshold indicators" in rows[0].lower()


def test_the_types_form_names_each_column_checked_on_a_sample(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # A column of more than 1,000 different values is checked on its first rows holding 500
    # values: order_id and revenue are, each of their 2,190 values different.
    monkeypatch.setattr(column_types, "MOST_LEVELS_HELD", 1_000)
    monkeypatch.setattr(column_types, "SAMPLE_VALUES", 500)
    written = written_to_the_end(small_run(tmp_path, split_by_order_date))
    section = section_of(written.text, "types-form")
    assert html.escape(
        "order_id and revenue each have more than 1,000 distinct values, so only the first "
        "rows of each were checked, the rows up to its 500th value present, the top of the "
        "data rather than a random sample, and each one's line in this form describes those "
        "rows.") in section
    card = card_of(written.text, "revenue")
    sample = column_types.sample_sentence("revenue", 500, 2_190)
    assert sample.startswith("revenue has more than 1,000 distinct values")
    assert (f'{html.escape(sample)} Of the rows checked (<span class="n">n = 500</span>)'
            in card)
    assert "sample" not in card_of(written.text, "staff")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


def test_the_transforms_show_each_proposal_with_its_table_and_guide_links(
        example: Written) -> None:
    section = section_of(example.text, "transforms")
    for artifact_id in ("table:power-transforms", "table:date-columns", "table:combinations"):
        assert f"<b>{artifact_id}</b>" in section
    for proposal_id in ("transform:distance_km", "day_of_week:order_date",
                        "combination:fuel_cost_per_km"):
        assert f"<code>{proposal_id}</code>" in section
    for entry in ("box-cox", "skew-and-qq-correlation", "day-of-week",
                  "days-since-first-date", "combination-predictors"):
        assert re.search(rf'href="library[^"]*#guide-{entry}"', section)


def test_the_split_says_what_its_confirmation_score_means(example: Written) -> None:
    section = section_of(example.text, "split")
    sentence = confirmation_sentence_of(example.text)
    assert "21 weeks held out from inside the same years" in sentence
    assert "likely flatters them" in sentence
    assert sentence.count(". ") == 0
    assert sentence.endswith(".")
    assert "8,456 rows keep their part but are left out" in section
    assert "29.2% of the Training part&#x27;s rows" in section
    for artifact_id in ("table:split-coverage", "table:split-checks"):
        assert f"<b>{artifact_id}</b>" in section
    # 150 strata in 3 parts: the coverage's 450 rows are collapsed, not cut.
    collapsed = ("<summary>What each part of the Split holds: 450 table rows, open to "
                 "read</summary>")
    assert collapsed in section
    # No stratum was merged, so the merges are cited, not shown as an empty table.
    assert 'data-artifact="table:split-merges"' in section
    assert "No stratum was merged into the Split's" in html.unescape(section)
    for entry in ("the-split", "standardized-mean-difference", "ks-statistic",
                  "stratum-weights"):
        assert re.search(rf'href="library[^"]*#guide-{entry}"', section)


def test_a_split_with_no_date_says_its_own_shape(tmp_path: Path) -> None:
    run = small_run(tmp_path, left_as_it_is)
    written = written_to_the_end(run, decide_the_split_without_dates)
    sentence = confirmation_sentence_of(written.text)
    assert "held out" not in sentence
    assert "The score on the Confirmation part is measured on" in sentence
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


# --- What the run read, dropped and decided ---------------------------------------------------


def test_rows_dropped_says_prepare_drops_none_and_why(example: Written) -> None:
    section = section_of(example.text, "inputs")
    assert "Export the Clean dataset" in section
    assert "never dropped" in section


def test_every_clean_dataset_column_has_its_lineage(example: Written) -> None:
    lineage = section_of(example.text, "lineage")
    for column in ("site", "late", "distance_km_log", "fuel_cost_per_km", "part",
                   "split_left_out"):
        assert f'id="{report.lineage_anchor_of(column)}"' in lineage
    assert f'id="{report.lineage_anchor_of("currency")}"' not in lineage


def test_the_lineage_section_names_its_columns_clean_dataset_columns(
        example: Written) -> None:
    """`part` and `split_left_out` are no Predictors (build 44's stop)."""
    section = section_of(example.text, "lineage")
    assert "Where each column came from" in section
    assert "Each Predictor" not in section


def test_the_split_s_sentence_is_shown_once(example: Written) -> None:
    section = html.unescape(section_of(example.text, "split"))
    sentence = html.unescape(confirmation_sentence_of(example.text))
    assert section.count(sentence) == 1


def test_the_report_s_lineage_is_the_one_the_clean_dataset_holds(example: Written) -> None:
    clean_folder = example.inputs.study_folder / "clean-orders-1"
    entries, _ = lineage.read_lineage(clean_folder)
    plan = report_prepare.prepare_report(example.inputs)
    assert isinstance(plan, report.ReportPlan)
    assert plan.lineage == entries


# --- One way per recurring choice -------------------------------------------------------------


def test_a_number_s_card_writes_its_skew_as_every_number_a_person_reads(
        example: Written) -> None:
    (transforms,) = [artifact for artifact
                     in example.inputs.earlier["transform_proposals"].artifacts
                     if artifact.id == "table:power-transforms"]
    data = transforms.data
    measured = data[data["predictor"] == "distance_km"].iloc[0]
    card = html.unescape(card_of(example.text, "distance_km"))
    assert f"Its skew is {number_text(measured['skew'])}, and the" in card
    assert f"Q–Q plot is {number_text(measured['qq_correlation'])}, where" in card


# --- Data quality: the example with a planted duplicate and a planted failing rule ------------


# The planted rules: one the planted row fails, and one no row fails.
TRAVEL_RULE = {"rule": "travel_minutes > 0", "if_failing": "leave_out", "notes": ""}
ITEMS_RULE = {"rule": "0 <= items <= 1000", "if_failing": "refuse", "notes": ""}


def planted_rows(study_folder: Path) -> str:
    """Two Raw data rows planted beside the example's, as a CSV file's text: an exact copy of
    its first order, and a new order whose travel_minutes, -3, fails TRAVEL_RULE."""
    with zipfile.ZipFile(study_folder / "raw" / "orders.zip") as orders:
        first = sorted(orders.namelist())[0]
        header, row = list(csv.reader(orders.read(first).decode("utf-8").splitlines()))[:2]
    new = dict(zip(header, row, strict=True)) | {"order_id": "ORD-999999",
                                                 "travel_minutes": "-3"}
    written = io.StringIO()
    writer = csv.writer(written, lineterminator="\n")
    writer.writerows([header, row, [new[name] for name in header]])
    return written.getvalue()


@pytest.fixture(scope="module")
def planted(tmp_path_factory: pytest.TempPathFactory) -> Written:
    folder = tmp_path_factory.mktemp("planted") / "study"
    study = eh.example_study(folder)
    (folder / "raw" / "planted.csv").write_text(planted_rows(folder), encoding="utf-8")
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("prepare", "planted")

    printed_by(start)

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.zip", "planted.csv"]
        content["split"]["date_column"] = "order_date"
        content["quality_rules"] = [TRAVEL_RULE, ITEMS_RULE]

    edit_run_file(run._folder, name_the_data)
    return written_to_the_end(run, decide_billing_date)


def text_of(fragment: str) -> str:
    """A fragment of a Report's HTML as its reader reads it: its tags taken out, its
    entities read."""
    return html.unescape(re.sub(r"<[^>]+>", " ", fragment))


def test_the_planted_report_passes_every_honesty_check(planted: Written) -> None:
    assert report_checks.problems_in_report(planted.report_file, is_effects=False) == []


def test_the_data_quality_section_shows_each_rule_its_failing_rows_and_what_was_done(
        planted: Written) -> None:
    section = section_of(planted.text, "data-quality")
    assert "Data quality" in section
    # What each rule's row says after the rule itself: its failing rows, what was done.
    travel = text_of(found(r"travel_minutes &gt; 0(.*?)(</tr>|</li>|</p>)", section, 1))
    assert re.search(r"\b1\b", travel) and "left out" in travel
    items = text_of(found(r"0 &lt;= items &lt;= 1000(.*?)(</tr>|</li>|</p>)", section, 1))
    assert re.search(r"\b0\b", items)


def test_the_data_quality_section_shows_the_duplicates_found_and_their_proposal(
        planted: Written) -> None:
    section = section_of(planted.text, "data-quality")
    assert "<code>duplicate_rows</code>" in section
    assert re.search(r"\b1\b[^.]*duplicate|duplicate[^.]*\b1\b", text_of(section))


def test_rows_dropped_names_the_rows_the_data_quality_step_left_out(planted: Written) -> None:
    section = section_of(planted.text, "inputs")
    read = 50_183 + 2
    assert number_text(read) in section
    assert number_text(read - 2) in section


def test_the_example_s_data_quality_section_is_there_with_no_rule_written(
        example: Written) -> None:
    section = section_of(example.text, "data-quality")
    assert "Data quality" in section
    assert "quality_rules" in section


# --- Duplicate rows kept: the Split keeps each in one part -----------------------------------


def keep_the_duplicates(run: Run) -> None:
    """Reject leaving the exact duplicate rows out, so every copy stays in the Clean
    dataset."""
    content = run_file.read_run_file(run._folder / "run.json")
    proposed = [proposal["id"] for proposal in content["proposals"]]
    if "duplicate_rows" in proposed and "duplicate_rows" not in content["decisions"]:
        run.decide("duplicate_rows", "reject", reason="Each line is a real order here.")


def sentences_of(fragment: str) -> list[str]:
    """The sentences of a fragment of a Report's HTML, as its reader reads them."""
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", text_of(fragment))]


def test_duplicates_kept_in_the_clean_dataset_are_counted_and_warned_at_the_split(
        tmp_path: Path) -> None:
    raw = small_orders()
    raw = pd.concat([raw, raw.iloc[[5, 6, 7]]], ignore_index=True)
    run = small_run(tmp_path, left_as_it_is, raw)
    written = written_to_the_end(run, decide_the_split_without_dates,
                                 decide_first=keep_the_duplicates)
    warned = [sentence for sentence in sentences_of(section_of(written.text, "split"))
              if "duplicate" in sentence]
    assert warned, "No sentence of the Split section names the duplicate rows."
    assert any(re.search(r"\b3\b", sentence) and "one part" in sentence
               for sentence in warned), warned
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


def test_duplicates_left_out_need_no_warning_at_the_split(planted: Written) -> None:
    assert "duplicate" not in text_of(section_of(planted.text, "split"))


def test_exclusions_and_uneven_split_are_traceable_to_saved_evidence(planted: Written) -> None:
    folder = planted.inputs.study_folder / "clean-orders-1"
    saved = clean_dataset.read_preparation_evidence(folder)
    quality = saved["quality"]
    assert quality["rows"] == 50_185 and quality["rows_left_out"] == 2
    assert saved["clean_rows"] == 50_183
    overview = planted.report_file.read_text(encoding="utf-8")
    assert "travel_minutes &gt; 0" in overview
    assert "1 row failed" in overview
    assert number_text(saved["split_left_out"]) in overview
    assert "table:quality-rules" in overview
    assert "profile:preparation-clean-orders-1" in overview
    assert "profile:preparation-clean-orders-1" in topic(planted, "preparation_impact")
    impact = text_of(topic(planted, "preparation_impact"))
    assert "50,185" in impact and "50,183" in impact
    assert saved["training"]["raw"] is None
    assert saved["training"]["reason"] in impact
    preparation = text_of(topic(planted, "data_preparation"))
    assert "duplicate" in preparation and "travel_minutes > 0" in preparation
    population = text_of(topic(planted, "population_and_sampling"))
    assert SPLIT_REASON in population
    assert saved["split_left_out"] > 0
    assert number_text(saved["split_left_out"]) in population


def test_overview_keeps_warnings_when_quality_and_split_are_excluded(
        planted: Written, tmp_path: Path) -> None:
    settings = run_file.read_run_file(planted.report_file.parent / "run.json")
    settings["report"]["topics"] = ["preparation_impact"]
    plan = report_prepare.prepare_report(planted.inputs)
    entry = report_publish.publish(tmp_path, planted.inputs, plan, workflows.PREPARE.topics,
                                   settings, rebuilt=False)
    overview = entry.read_text(encoding="utf-8")
    assert "1 row failed travel_minutes &gt; 0" in overview
    assert "balance rule" in overview and "table:split-coverage" in overview
    assert "9,161" in overview
    assert not report_checks.topic_path(tmp_path, "data_quality").exists()
    assert not report_checks.topic_path(tmp_path, "population_and_sampling").exists()


def test_older_profile_explains_missing_history_without_raw_files(
        example: Written, tmp_path: Path) -> None:
    folder = tmp_path / "clean-orders-1"
    folder.mkdir()
    source = example.inputs.study_folder / folder.name / "profile.json"
    profile = json.loads(source.read_text(encoding="utf-8"))
    del profile["preparation"]
    (folder / "profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=1),
                                         encoding="utf-8", newline="\n")
    inputs = dataclasses.replace(example.inputs, study_folder=tmp_path)
    impact = text_of(topic_sections(inputs, "preparation_impact")).lower()
    assert "training" in impact
    assert re.search(r"unavailable|not saved|did not save|no saved|not recorded", impact)


def test_impact_explains_partial_raw_training_coverage(
        tmp_path: Path, example: Written) -> None:
    raw = {"rows": 10, "columns": {}, "incomplete": {
        "region": {"covered_rows": 7, "reason": "A source omitted <region>."}}}
    clean = {"rows": 9, "columns": {"region": {"missing": 2, "present": 7}}}
    evidence = {"sources": [{"rows": 12}], "quality": {"rows": 12}, "clean_rows": 11,
                "split_left_out": 0, "training": {"raw": raw, "clean": clean}}
    profile = json.dumps({"preparation": evidence}, ensure_ascii=False, indent=1)
    (tmp_path / "profile.json").write_text(profile, encoding="utf-8", newline="\n")
    links = report.links_of(example.inputs, [])
    key = report_prepare.register_preparation(tmp_path, links)
    impact = report_shared_topics.impact_html(links, key)
    assert "7 of 10" in impact
    assert "A source omitted &lt;region&gt;." in impact
    assert "Clean" in impact and "region" in impact
    assert "Cleaning scripts" in impact and "not saved" in impact


def test_impact_traces_saved_changes_to_the_packet(tmp_path: Path, example: Written) -> None:
    evidence = {
        "sources": [{"rows": 25}], "quality": {"rows": 22}, "clean_rows": 19,
        "split_left_out": 0, "types": {"<city>": {"type": "categorical"}},
        "quality_rules": [{"rule": "amount < 100", "excluded": 3}],
        "decisions": {"drop:<city>": {"answer": "reject", "reason": "Keep <city>"}},
        "scripts": [{"file_name": "fix<city>.py", "raw_source": "orders.csv",
                     "rows_in": 25, "rows_out": 22, "columns_changed": ["<city>"]}],
    }
    profile = json.dumps({"preparation": evidence}, ensure_ascii=False, indent=1)
    (tmp_path / "profile.json").write_text(profile, encoding="utf-8", newline="\n")
    links = report.links_of(example.inputs, [])
    key = report_prepare.register_preparation(tmp_path, links)
    impact = report_shared_topics.impact_html(links, key)
    assert key in impact and "<city>" not in impact
    assert "Column types" in impact and "categorical" in impact
    assert "Quality rules" in impact and "amount &lt; 100" in impact and ">3<" in impact
    assert "Preparation decisions" in impact and "Keep &lt;city&gt;" in impact
    assert "Cleaning scripts" in impact and "fix&lt;city&gt;.py" in impact
    assert "orders.csv" in impact and "columns changed" in impact


def test_a_caption_names_where_its_source_file_is_as_explore_does(example: Written) -> None:
    # 14's build: "linked here after the graph's own" is worded as explore words it now
    # (`report_figures.source_sentence`).
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", example.text)).split())
    assert "linked here after the graph's own" not in text


def test_the_module_names_the_before_and_after_topic_by_its_name() -> None:
    # 15's reader, stop 17 (build ticket 17 of report-readability-build): the module's
    # docstring still named the Topic "Before and after preparation" by its old name.
    name = report_topics.TOPICS["preparation_impact"].name
    assert name in report_prepare.__doc__
    assert "Preparation impact" not in report_prepare.__doc__


def test_the_index_lists_every_topic_filled_or_with_its_reason(example: Written) -> None:
    """D11: prepare's small walk publishes an index listing every Topic, each linking its page
    or saying why this run didn't fill it and what would, naming the Workflow that fills a
    Topic prepare never does."""
    assert published_index_problems(example.report_file, "prepare") == []


def test_the_report_shows_how_this_run_ran(example: Written) -> None:
    """D12: prepare's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(example.report_file.parent, "prepare") == []
