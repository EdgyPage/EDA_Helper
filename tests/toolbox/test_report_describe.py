"""The describe Workflow's Report, `eda_helper/report_describe.py`, written by the runner at the
end of a describe run, as a person runs one: `go`, which runs every step, then the Report.

The tests read the Report of one describe run of the example Study (`eh.example_study`),
prepared to its Clean dataset and described with no Target, at the confidence level 0.9, with
`order_date` as its period column and a spec stated for `travel_minutes`, as the describe
steps' tests run it, made once for the file. A test that needs another shape of run writes the
Report again from that run's step results, changed as its test says; the top terms are read
from the Report of the describe steps' Clean dataset with a free-text column.

The Statistics guide's page is built afresh from `docs/guide/` for the file, as the export
builds it before it ships: the committed `guide.html` waits on its rebuild for the process
capability and top terms entries. The example's Report is written with it in place, so it is
the same Report wherever it is written: `test_report_prepare.py` holds it, with each
Workflow's example Report, to the honesty and chart-contract checks.

What the Report must do: show each part the steps find, in order (distributions, missingness,
the strongest pairs with their intervals, collinear clusters, groups of rows alike, weekly
charts, with capability beside its measure's), each category's levels drawn as a Pareto,
each finding exploratory and worded as association, the strongest pairs' Confirmation
measures marked "Checked on Confirmation"; then end with "Questions worth asking", each strong
pair or group written as JSON ready to copy into an explore Run file's `objective`; then the
shell's own parts.
"""

from __future__ import annotations

import dataclasses
import html
import importlib
import json
import re
from collections.abc import Iterator
from contextlib import contextmanager
from itertools import combinations
from pathlib import Path

import pandas as pd
import pytest

import build_guide
import report_checks
import eda_helper as eh
from eda_helper import charts_quality, report, report_describe, run_file, workflows
from eda_helper.artifacts import artifact_id_of, packet_path_of
from eda_helper.records import ArtifactData, Claim, StepInputs, StepResult
from eda_helper.run import RECORD_FILE
from eda_helper.text import number_text
from explore_walks import edit_run_file, fewer_resamples, prepared_example, printed_by
from test_steps_describe import (
    CAPABILITY_COLUMN, CAPABILITY_NAME, EMAIL, NOTES_CAPABILITY, RARE_TERM, TEXT_BY_SITE,
    describe_steps_of, notes_run_file, write_text_and_measure,
)

# The run's confidence level: not the default, so a level of 95% shows.
LEVEL = 0.9
LEVEL_TEXT = "90%"
# The pairs ranked first, shown with intervals and measured again on the Confirmation part.
TOP_PAIRS = 30
# describe's own parts, each by what its heading says, in the order the steps find them, then
# the part that ends them.
PART_HEADINGS = [
    ("distributions", re.compile(r"distribution", re.IGNORECASE)),
    ("missingness", re.compile(r"missing", re.IGNORECASE)),
    ("pairs", re.compile(r"pair|associat", re.IGNORECASE)),
    ("clusters", re.compile(r"collinear|cluster", re.IGNORECASE)),
    ("Gaussian graphical model", re.compile(r"Gaussian graphical model", re.IGNORECASE)),
    ("row groups", re.compile(r"rows? alike|row groups|groups of rows", re.IGNORECASE)),
    ("unusual rows", re.compile(r"unusual rows", re.IGNORECASE)),
    ("drift", re.compile(r"drift", re.IGNORECASE)),
    ("weekly charts", re.compile(r"week", re.IGNORECASE)),
]
QUESTIONS_HEADING = "Questions worth asking"
# The shell's parts, by anchor: the Summary first, and after describe's own parts these.
SUMMARY = "summary"
SHELL_AFTER = ["lineage", "what-it-read", "run-times-and-versions", "test-ledger", "methods"]
# A sentence saying one column makes another happen, where a describe finding is only an
# association.
CAUSAL_WORDS = re.compile(r"\b(causes?|caused|because|drives?|driven|leads? to|due to)\b",
                          re.IGNORECASE)
ASSOCIATION_WORDS = re.compile(r"associat|go together|goes with|move together", re.IGNORECASE)
P_VALUE = re.compile(r"\bp[- ]values?\b|\bp = ", re.IGNORECASE)
# What a planning record's name looks like, which nothing that ships names.
PLANNING_RECORD = re.compile(r"\b(?:D\d{2}|v1b-\d+)\b|\bticket\b|work computer", re.IGNORECASE)
# The keys of a Run file's `objective` a question worth asking is copied into.
OBJECTIVE_PARTS = {"targets", "hypotheses"}
CONTENTS = re.compile(r'<nav class="contents"[^>]*>(.*?)</nav>', re.DOTALL)
CONTENTS_LINK = re.compile(r'<a href="#([^"]+)">(.*?)</a>', re.DOTALL)
PRE = re.compile(r"<pre[^>]*>(.*?)</pre>", re.DOTALL)
GUIDE_MODULE = importlib.import_module("eda_helper.guide")


@dataclasses.dataclass
class Written:
    """A describe run's Report as the runner wrote it, its text, the inputs it was written
    from, and the Study's, the run's and the Clean dataset's folders."""

    report_file: Path
    text: str
    inputs: StepInputs
    study_folder: Path
    run_folder: Path
    clean_folder: Path


@contextmanager
def inputs_kept(kept: list[StepInputs]) -> Iterator[None]:
    """The describe Workflow with its real Report, each StepInputs it is given kept in `kept`,
    for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPage:
        kept.append(inputs)
        return report_describe.describe_report(inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "describe",
                      dataclasses.replace(workflows.DESCRIBE, report=kept_and_written))
        yield


@contextmanager
def guide_built_afresh_in(folder: Path) -> Iterator[None]:
    """The Statistics guide's page built from `docs/guide/` into `folder`, read by every Report
    written while the block runs."""
    guide_page = folder / "guide.html"
    guide_page.write_text(build_guide.guide_page(build_guide.ROOT), encoding="utf-8")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(GUIDE_MODULE, "PAGE", guide_page)
        patch.setattr(report, "PAGE", guide_page)
        yield


@pytest.fixture(scope="module", autouse=True)
def guide_built_afresh(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """The Statistics guide's page built afresh, read by every Report of the file."""
    with guide_built_afresh_in(tmp_path_factory.mktemp("guide")):
        yield


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Written:
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    started = []
    printed_by(lambda: started.append(eh.open_study(folder).new_run("describe", "first-look")))
    run_folder = folder / "run-describe-first-look-1"
    (clean_folder,) = folder.glob("clean-*")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["columns"]["grouping_columns"] = ["site"]
        content["columns"]["period_columns"] = ["order_date"]
        content["objective"]["confidence"] = LEVEL
        content["suite"]["add"] = [CAPABILITY_NAME]

    edit_run_file(run_folder, name_the_data)
    kept: list[StepInputs] = []
    with guide_built_afresh_in(tmp_path_factory.mktemp("example-guide")), inputs_kept(kept), \
            fewer_resamples():
        printed = printed_by(started[0].go)
    assert "The run is done" in printed, printed
    report_file = run_folder / "report.html"
    return Written(report_file=report_file, text=report_file.read_text(encoding="utf-8"),
                   inputs=kept[-1], study_folder=folder, run_folder=run_folder,
                   clean_folder=clean_folder)


def written_again(example: Written, inputs: StepInputs, name: str) -> Written:
    """The Report written again from `inputs`, beside the example's, so its Citations open
    the same Data packet."""
    report_file = example.report_file.with_name(name)
    text = report_describe.describe_report(inputs).text
    report_file.write_text(text, encoding="utf-8")
    return dataclasses.replace(example, report_file=report_file, text=text, inputs=inputs)


def contents_of(text: str) -> list[tuple[str, str]]:
    """The page's sections, each its anchor and heading, in order, as its contents rail
    lists them."""
    rail = CONTENTS.search(text)
    assert rail is not None
    return [(anchor, html.unescape(heading)) for anchor, heading
            in CONTENTS_LINK.findall(rail.group(1))]


def section_of(text: str, anchor: str) -> str:
    """The HTML of the page's top-level section at `anchor`, up to the next one's."""
    anchors = [found for found, _ in contents_of(text)]
    start = text.index(f'<section id="{anchor}">')
    position = anchors.index(anchor)
    if position + 1 == len(anchors):
        return text[start:]
    return text[start:text.index(f'<section id="{anchors[position + 1]}">', start)]


def describe_parts_of(text: str) -> list[tuple[str, str]]:
    """describe's own sections, from the one after the Summary up to the shell's Lineage,
    each its anchor and heading."""
    contents = contents_of(text)
    anchors = [anchor for anchor, _ in contents]
    return contents[anchors.index(SUMMARY) + 1:anchors.index(SHELL_AFTER[0])]


def part_of(text: str, name: str) -> str:
    """The HTML of describe's part `name` (one of PART_HEADINGS'), found by its heading."""
    pattern = dict(PART_HEADINGS)[name]
    found = [anchor for anchor, heading in describe_parts_of(text) if pattern.search(heading)]
    assert found, (name, describe_parts_of(text))
    return section_of(text, found[0])


def questions_of(text: str) -> str:
    """The HTML of the "Questions worth asking" section."""
    found = [anchor for anchor, heading in contents_of(text) if heading == QUESTIONS_HEADING]
    assert len(found) == 1, contents_of(text)
    return section_of(text, found[0])


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out, references read and its true minus
    signs written as hyphens."""
    return html.unescape(re.sub(r"<[^>]+>", "", text)).replace("−", "-")


def cited(text: str) -> set[str]:
    """The Artifact ids `text` cites."""
    return set(report.CITED.findall(text))


def artifacts_of(inputs: StepInputs, prefix: str) -> list[ArtifactData]:
    """Every Artifact some step of the run made whose id starts with `prefix`."""
    return [item for result in inputs.earlier.values() for item in result.artifacts
            if item.id.startswith(prefix)]


def artifact_of(inputs: StepInputs, artifact_id: str) -> ArtifactData:
    """The Artifact `artifact_id` some step of the run made."""
    found = [item for item in artifacts_of(inputs, artifact_id) if item.id == artifact_id]
    assert len(found) == 1, artifact_id
    return found[0]


def pair_claims_of(inputs: StepInputs, *, checked: bool) -> list[Claim]:
    """The strongest pairs' claims, in rank order: found on Training, or, `checked`,
    measured on the Confirmation part."""
    step = "confirmation" if checked else "associations"
    return [claim for claim in inputs.earlier[step].claims
            if claim.checked_on_confirmation == checked]


def copied_questions(example: Written) -> list[dict[str, object]]:
    """Each question worth asking, as the JSON a person copies from its block."""
    blocks = PRE.findall(questions_of(example.text))
    return [json.loads(shown(block)) for block in blocks]


def explore_run_file_with(example: Written, question: dict[str, object]) -> dict[str, object]:
    """A new explore run's Run file, reading the example's Clean dataset, with `question`
    copied into its `objective`."""
    content = run_file.starting_run_file("explore")
    content["inputs"]["clean_datasets"] = [example.clean_folder.name]
    for key, value in question.items():
        content["objective"][key] = value
    return content


def names_pair(question: dict[str, object], first: str, second: str) -> bool:
    """Whether `question` asks about `first` and `second` together: one the Target of a
    hypothesis or a suggested Target, the other among its Predictors."""
    entries = [*question.get("hypotheses", []), *question.get("targets", [])]
    return any({entry["target"], *entry["predictors"]} >= {first, second} for entry in entries)


# --- The whole page -------------------------------------------------------------------------


def test_example_shows_the_adjusted_graph_or_explains_why_it_could_not_fit(
        example: Written) -> None:
    part = part_of(example.text, "Gaussian graphical model")
    if "graph:gaussian-graphical-model" in part:
        assert re.search(r"hold(?:ing|s)? the others fixed|adjust", shown(part), re.IGNORECASE)
        assert "partial correlation" in shown(part).lower()
    else:
        assert re.search(r"could not|couldn.t|needs|unavailable", shown(part), re.IGNORECASE)


def test_example_describes_unusual_rows_with_full_row_numbers_in_its_data_packet(
        example: Written) -> None:
    part = part_of(example.text, "unusual rows")
    assert {"table:unusual-rows", "table:unusual-row-differences"} <= cited(part)
    assert "1%" in shown(part)
    assert re.search(r"\bkeep|left in|remain|not removed|not deleted", shown(part).lower())
    unusual = artifact_of(example.inputs, "table:unusual-rows")
    assert len(unusual.data) > 30
    assert part.count("<tr") < len(unusual.data)


def test_example_drift_shows_both_psi_views_and_adversarial_validation(
        example: Written) -> None:
    part = part_of(example.text, "drift")
    assert {"table:psi-between-parts", "table:psi-between-years",
            "table:adversarial-validation"} <= cited(part)
    text = shown(part).lower()
    for wording in ("training", "validation", "confirmation", "2024", "2025",
                    "adversarial validation", "auc", "predictor", "periods"):
        assert wording in text


def test_example_records_confirmation_predictor_reads_as_separate_evidence(
        example: Written) -> None:
    read = artifact_of(example.inputs, "profile:drift-parts-read")
    path, = packet_path_of(read, report.PACKET_FOLDER)
    persisted = json.loads((example.run_folder / path).read_text(encoding="utf-8"))
    assert set(persisted["parts"]) == {"training", "validation", "confirmation"}
    assert read.id in cited(section_of(example.text, SUMMARY))
    record = json.loads((example.run_folder / RECORD_FILE).read_text(encoding="utf-8"))
    assert [opening["step"] for opening in record["confirmation_openings"]] == ["confirmation"]


def test_a_dense_gaussian_graph_keeps_the_complete_drawing_in_the_packet(
        example: Written) -> None:
    values = [f"measure_{index}" for index in range(41)]
    edges = artifact_of(example.inputs, "table:gaussian-graphical-model")
    status = artifact_of(example.inputs, "profile:gaussian-graphical-model")
    dense = pd.DataFrame(
        [(first, second, 0.5) for first, second in combinations(values, 2)],
        columns=edges.data.columns,
    )
    replacements = {
        edges.id: dataclasses.replace(edges, data=dense),
        status.id: dataclasses.replace(status, data={**status.data, "columns": values,
                                                    "penalty": 0.1, "reason": None}),
    }
    earlier = dict(example.inputs.earlier)
    step = earlier["unusual_rows_and_drift"]
    earlier["unusual_rows_and_drift"] = dataclasses.replace(
        step, artifacts=[replacements.get(item.id, item) for item in step.artifacts],
    )
    inputs = dataclasses.replace(example.inputs, earlier=earlier)
    rendered = report_describe.describe_report(inputs)
    section = part_of(rendered.text, "Gaussian graphical model")

    assert "gaussian-graphical-model.svg" in section
    assert "<figure" not in section
    graph, = [chart for chart in rendered.charts
              if chart.artifact.id == "graph:gaussian-graphical-model"]
    assert len(graph.artifact.data) == len(dense)


def test_its_parts_come_in_order_and_end_with_the_questions_worth_asking(
        example: Written) -> None:
    contents = contents_of(example.text)
    anchors = [anchor for anchor, _ in contents]
    assert anchors[0] == SUMMARY
    assert anchors[-len(SHELL_AFTER):] == SHELL_AFTER
    headings = [heading for _, heading in describe_parts_of(example.text)]
    assert headings[-1] == QUESTIONS_HEADING
    parts = headings[:-1]
    assert len(parts) == len(PART_HEADINGS), parts
    for heading, (name, pattern) in zip(parts, PART_HEADINGS, strict=True):
        assert pattern.search(heading), (name, heading)


def test_the_shell_s_parts_come_with_the_report(example: Written) -> None:
    summary = section_of(example.text, "run-times-and-versions")
    assert "table:run-summary" in cited(summary) or "Python" in shown(summary)
    assert "<details" in summary


def test_the_report_names_no_planning_record(example: Written) -> None:
    assert PLANNING_RECORD.findall(shown(example.text)) == []


# --- Each part the steps find ---------------------------------------------------------------


def test_each_measure_s_distribution_shows_its_fitted_family(example: Written) -> None:
    part = part_of(example.text, "distributions")
    fits = artifacts_of(example.inputs, "table:fits-")
    assert fits
    assert {fit.id for fit in fits} <= cited(part)
    assert "table:levels" in cited(part)
    text = shown(part)
    for fit in fits:
        best = fit.data[fit.data["aic_rank"] == 1]["distribution"].iloc[0]
        assert str(best) in text, (fit.id, best)


def test_the_missingness_part_shows_each_column_s_count_and_the_patterns(
        example: Written) -> None:
    part = part_of(example.text, "missingness")
    assert {"table:missing-by-column", "table:missing-patterns"} <= cited(part)


def test_the_strongest_30_pairs_show_in_rank_order_with_intervals_at_the_run_s_level(
        example: Written) -> None:
    part = part_of(example.text, "pairs")
    claims = pair_claims_of(example.inputs, checked=False)
    assert len(claims) == TOP_PAIRS
    assert "table:associations" in cited(part)
    text = shown(part)
    places = []
    for claim in claims:
        sentence = claim.text.replace("−", "-")
        assert sentence in text, sentence
        places.append(text.index(sentence))
    assert places == sorted(places)
    assert LEVEL_TEXT in text


def test_the_pairs_are_ranked_by_effect_size_and_never_by_a_p_value(example: Written) -> None:
    text = shown(part_of(example.text, "pairs"))
    assert re.search(r"effect size", text, re.IGNORECASE)
    assert P_VALUE.findall(text) == []


def test_the_strongest_pairs_confirmation_measures_are_marked_checked_on_confirmation(
        example: Written) -> None:
    checked = pair_claims_of(example.inputs, checked=True)
    assert len(checked) == TOP_PAIRS
    assert "table:associations-confirmation" in cited(example.text)
    text = shown(example.text)
    for claim in checked:
        assert claim.text.replace("−", "-") in text
    assert example.text.count('<span class="badge checked">Checked on Confirmation</span>') \
        >= TOP_PAIRS


def test_each_collinear_cluster_names_its_columns(example: Written) -> None:
    part = part_of(example.text, "clusters")
    assert {"table:collinear-clusters", "table:collinearity"} <= cited(part)
    clusters = artifact_of(example.inputs, "table:collinear-clusters").data
    text = shown(part)
    for column in clusters["column"]:
        assert str(column) in text, column


def test_each_group_of_rows_says_how_many_rows_it_holds(example: Written) -> None:
    part = part_of(example.text, "row groups")
    assert "table:row-groups" in cited(part)
    groups = artifact_of(example.inputs, "table:row-groups").data
    text = shown(part)
    for rows in groups.drop_duplicates("group")["rows"]:
        assert number_text(int(rows)) in text, rows


def test_each_weekly_chart_is_drawn_from_its_table(example: Written) -> None:
    part = part_of(example.text, "weekly charts")
    charts = artifacts_of(example.inputs, "table:control-chart-")
    assert charts
    assert {chart.id for chart in charts} <= cited(part)
    assert part.count('<figure class="figure">') >= len(charts)


def test_with_no_date_the_weekly_part_says_so_and_draws_nothing(example: Written) -> None:
    earlier = dict(example.inputs.earlier)
    earlier["weekly_charts"] = dataclasses.replace(earlier["weekly_charts"], artifacts=[])
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "report-no-date.html")
    part = part_of(written.text, "weekly charts")
    assert '<figure class="figure">' not in part
    assert re.search(r"\bdate\b", shown(part), re.IGNORECASE)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


def test_the_weekly_charts_drawn_stay_bounded_as_the_measures_grow(
        example: Written) -> None:
    charts = artifacts_of(example.inputs, "table:control-chart-")
    many = [dataclasses.replace(chart, id=artifact_id_of(chart.id, str(copy)))
            for copy in range(1, 4) for chart in charts]
    assert len(many) > report_describe.CHARTS_DRAWN
    earlier = dict(example.inputs.earlier)
    earlier["weekly_charts"] = dataclasses.replace(earlier["weekly_charts"], artifacts=many)
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "report-many-charts.html")
    part = part_of(written.text, "weekly charts")
    assert part.count('<figure class="figure">') == report_describe.CHARTS_DRAWN
    assert {chart.id for chart in many} <= cited(part)
    assert f"Of the {number_text(len(many))} weekly charts" in shown(part)


def test_the_levels_shown_stay_bounded_as_a_category_s_levels_grow(example: Written) -> None:
    levels = artifact_of(example.inputs, "table:levels")
    count = 10_000
    wide = pd.DataFrame({"column": "many_levels", "level": [f"lv{i}x" for i in range(count)],
                         "rows": range(count, 0, -1), "share": 1 / count})
    earlier = dict(example.inputs.earlier)
    earlier["distributions"] = dataclasses.replace(earlier["distributions"], artifacts=[
        dataclasses.replace(item, data=pd.concat([levels.data, wide], ignore_index=True))
        if item.id == levels.id else item for item in earlier["distributions"].artifacts])
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "report-many-levels.html")
    text = shown(part_of(written.text, "distributions"))
    shown_levels = set(re.findall(r"lv\d+x", text))
    # The table's levels, and the Pareto's bars before its Other.
    drawn = max(report_describe.LEVELS_SHOWN, charts_quality.PARETO_BARS - 1)
    assert shown_levels == {f"lv{i}x" for i in range(drawn)}
    assert f"all {number_text(len(levels.data) + count)} levels" in text


# --- Paretos, capability and top terms -----------------------------------------------------


def test_each_category_s_levels_are_drawn_as_a_pareto_not_a_plain_bar_chart(
        example: Written) -> None:
    part = part_of(example.text, "distributions")
    categories = artifact_of(example.inputs, "table:levels").data["column"].unique()
    assert part.count('<svg class="chart pareto"') == len(categories)
    for name in categories:
        assert f"<title>Rows by {name}</title>" in part, name
    assert '<svg class="chart level-counts"' not in example.text


def test_capability_shows_beside_its_measure_s_weekly_chart(example: Written) -> None:
    part = part_of(example.text, "weekly charts")
    title = f"<title>Capability of {CAPABILITY_COLUMN} against its spec limits</title>"
    assert title in part
    capability_id = artifact_id_of("table:capability", CAPABILITY_COLUMN)
    assert capability_id in cited(part)
    charts = [part.index(chart.id) for chart in artifacts_of(example.inputs,
                                                              "table:control-chart-")]
    own_chart = part.index(artifact_id_of("table:control-chart", CAPABILITY_COLUMN))
    later_charts = [position for position in charts if position > own_chart]
    assert own_chart < part.index(title) < min(later_charts, default=len(part))
    assert 'href="#guide-process-capability"' in part


def test_the_top_terms_show_by_each_grouping_column_and_no_raw_text_does(
        tmp_path: Path) -> None:
    folder = tmp_path / "study"
    write_text_and_measure(folder)
    content = notes_run_file(grouping=["site", "shift"], dates=["order_date"],
                             capability=[NOTES_CAPABILITY])
    results = describe_steps_of(folder, content)
    text = report_describe.describe_report(StepInputs(
        run_file=workflows.run_file_sections(workflows.DESCRIBE.report_reads, content),
        earlier=results, study_folder=folder)).text
    top_terms = [made for result in results.values() for made in result.artifacts
                 if made.id.startswith("table:top-terms")]
    assert top_terms
    assert {made.id for made in top_terms} <= cited(text)
    assert 'href="#guide-top-terms"' in text
    assert set(" ".join(TEXT_BY_SITE.values()).split()) & set(shown(text).split())
    for private in (EMAIL, RARE_TERM, "for order"):
        assert private not in text, private


def test_every_finding_is_exploratory_and_worded_as_association(example: Written) -> None:
    for anchor, heading in describe_parts_of(example.text):
        text = shown(section_of(example.text, anchor))
        assert CAUSAL_WORDS.findall(text) == [], heading
    pairs = shown(part_of(example.text, "pairs"))
    assert re.search(r"exploratory", pairs, re.IGNORECASE)
    assert ASSOCIATION_WORDS.search(pairs)


# --- Questions worth asking -----------------------------------------------------------------


def test_each_question_worth_asking_copies_into_an_explore_run_file_the_check_accepts(
        example: Written) -> None:
    questions = copied_questions(example)
    assert questions
    for question in questions:
        assert isinstance(question, dict) and question, question
        assert set(question) <= OBJECTIVE_PARTS, question
        content = explore_run_file_with(example, question)
        assert run_file.problems_in_run_file(content) == [], question


def test_the_questions_hold_a_declared_hypothesis_and_name_only_the_data_s_columns(
        example: Written) -> None:
    questions = copied_questions(example)
    assert any(question.get("hypotheses") for question in questions)
    columns = set(artifact_of(example.inputs, "table:missing-by-column").data["column"])
    for question in questions:
        for entry in [*question.get("hypotheses", []), *question.get("targets", [])]:
            assert {entry["target"], *entry["predictors"]} <= columns, entry


def test_the_strongest_pair_is_a_question_worth_asking(example: Written) -> None:
    pairs = artifact_of(example.inputs, "table:associations").data
    strongest = pairs[pairs["estimate"].notna()].iloc[0]
    assert any(names_pair(question, strongest["first"], strongest["second"])
               for question in copied_questions(example))


def test_the_questions_say_to_copy_them_into_an_explore_run_file(example: Written) -> None:
    text = shown(questions_of(example.text))
    assert re.search(r"\bcop(y|ied)\b", text, re.IGNORECASE)
    assert "explore" in text


def test_nothing_runs_from_the_questions_on_its_own(example: Written) -> None:
    objective = run_file.read_run_file(example.run_folder / "run.json")["objective"]
    assert objective["targets"] == [] and objective["hypotheses"] == []
    assert list(example.study_folder.glob("run-explore-*")) == []
    assert report.proposals_of(example.inputs) == []
    assert "<button" not in questions_of(example.text)


def renamed_column(result: StepResult, old: str, new: str) -> StepResult:
    """`result` with the column `old` named `new` in its pair tables and its claims."""
    artifacts = [dataclasses.replace(item, data=item.data.replace(
                     {"first": {old: new}, "second": {old: new}}))
                 if item.kind == "table" and {"first", "second"} <= set(item.data.columns)
                 else item for item in result.artifacts]
    claims = [dataclasses.replace(claim, text=re.sub(
                  rf"(?<![\w]){re.escape(old)}(?![\w])", lambda _: new, claim.text))
              for claim in result.claims]
    return dataclasses.replace(result, artifacts=artifacts, claims=claims)


def test_a_question_s_json_survives_a_column_name_built_to_break_a_page(
        example: Written) -> None:
    hostile = '</pre><script>alert("x")</script>"q"'
    pairs = artifact_of(example.inputs, "table:associations").data
    strongest = pairs[pairs["estimate"].notna()].iloc[0]
    earlier = dict(example.inputs.earlier)
    for step in ("associations", "confirmation"):
        earlier[step] = renamed_column(earlier[step], strongest["first"], hostile)
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "report-hostile.html")
    assert "<script>alert" not in written.text
    claim = pair_claims_of(written.inputs, checked=False)[0]
    assert hostile in claim.text
    assert claim.text.replace("−", "-") in shown(written.text)
    assert any(names_pair(question, hostile, strongest["second"])
               for question in copied_questions(written))
