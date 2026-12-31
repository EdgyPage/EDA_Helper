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

Read the evidence in each Topic and copy questions from Research opportunities into an
explore Run file. Findings stay exploratory even on the whole eligible population.
"""

from __future__ import annotations

import csv
import dataclasses
import html
import importlib
import json
import re
from collections.abc import Iterator
from contextlib import contextmanager
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import build_guide
import report_checks
from test_report_overview import published_index_problems, row_of
from test_report_run import how_this_run_ran_problems
import eda_helper as eh
from eda_helper import (
    cache, charts_quality, clean_dataset, replay_describe, report, report_claims,
    report_describe, report_overview, run_file, workflows,
)
from eda_helper.report_decided import how_this_run_decided
from eda_helper.run_log import LogRow
from eda_helper.paths import PACKET_FOLDER
from eda_helper.report_describe_distributions import LEVELS_SHOWN
from eda_helper.report_describe_relationships import CLUSTERS_ID, _cluster_questions
from eda_helper.report_describe_shared import CHARTS_DRAWN
from eda_helper.report_overview import Finding
from eda_helper.report_results import RUN_RECORD, proposals_of
from eda_helper.report_claims import NumberClaim
from eda_helper.report_pages import CITED, Section, page_pattern
from eda_helper.artifacts import artifact_id_of, packet_path_of
from eda_helper.run_log.lineage import read_lineage
from eda_helper.records import ArtifactData, LineageEntry, StepInputs, StepResult
from eda_helper.report_publish import publish
from eda_helper.run import RECORD_FILE
from eda_helper.run_summary import WHOLE_PIECE, RunSummaryRow, run_summary_artifact
from eda_helper.text import number_text
from explore_walks import edit_run_file, fewer_resamples, prepared_example, printed_by
from test_steps_describe import (
    CAPABILITY_COLUMN, CAPABILITY_NAME, EMAIL, NOTES_CAPABILITY, RARE_TERM, TEXT_BY_SITE,
    describe_steps_of, notes_run_file, write_text_and_measure,
)

# The run's confidence level: not the default, so a level of 95% shows.
LEVEL = 0.9
LEVEL_TEXT = "90%"
# The pairs ranked first, shown with intervals on the selected rows.
TOP_PAIRS = 30
# Describe's sections in reading order within each Topic.
PARTS = {
    "data_quality": ["warnings"],
    "eda": ["distributions", "relationships", "overlap", "gaussian-graphical-model",
            "replay-script"],
    "population_structure": ["similar_rows", "unusual_rows"],
    "data_stability": ["drift"],
    "process_performance": ["control_charts"],
    "research_opportunities": ["candidate_targets"],
}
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

    def kept_and_written(inputs: StepInputs) -> report.ReportPlan:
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
        content["analysis"]["describe"] = "whole_population"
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
    return Written(report_file=report_checks.report_path(run_folder),
                   text=report_checks.published_text(run_folder), inputs=kept[-1],
                   study_folder=folder, run_folder=run_folder, clean_folder=clean_folder)


def written_again(example: Written, inputs: StepInputs, name: str) -> Written:
    """Publish altered results separately to leave the example's evidence intact."""
    run = example.study_folder / name
    run.mkdir()
    content = run_file.read_run_file(example.run_folder / "run.json")
    entry = publish(run, inputs, report_describe.describe_report(inputs),
                    workflows.workflow_of(content).topics, content, rebuilt=False)
    return dataclasses.replace(example, report_file=entry, run_folder=run, inputs=inputs,
                               text=report_checks.published_text(run))


def part_of(text: str, anchor: str) -> str:
    """The section at this anchor, without neighbouring sections or the contents rail."""
    start = text.index(f'<section id="{anchor}">')
    return text[start:text.index("</section>", start)]


def questions_of(text: str) -> str:
    return part_of(text, "candidate_targets")


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out, references read and its true minus
    signs written as hyphens."""
    return html.unescape(re.sub(r"<[^>]+>", "", text)).replace("−", "-")


def cited(text: str) -> set[str]:
    """The Artifact ids `text` cites."""
    return set(CITED.findall(text))


def artifacts_of(inputs: StepInputs, prefix: str) -> list[ArtifactData]:
    """Every Artifact some step of the run made whose id starts with `prefix`."""
    return [item for result in inputs.earlier.values() for item in result.artifacts
            if item.id.startswith(prefix)]


def artifact_of(inputs: StepInputs, artifact_id: str) -> ArtifactData:
    """The Artifact `artifact_id` some step of the run made."""
    found = [item for item in artifacts_of(inputs, artifact_id) if item.id == artifact_id]
    assert len(found) == 1, artifact_id
    return found[0]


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


def test_whole_population_routes_questions_and_groups_to_separate_topics(
        example: Written) -> None:
    plan = report_describe.describe_report(example.inputs)
    assert isinstance(plan, report.ReportPlan)
    assert plan.qualifications == (
        "This whole population analysis includes held-out rows. "
        "Use fresh data to check questions it suggested.",)
    assert plan.qualifications[0] in plan.opening
    assert any(scope.dataset == example.clean_folder.name and scope.target is None
               for scope in plan.previews)
    overview = example.report_file.read_text(encoding="utf-8")
    # Every row, and not Training's alone, which would be "Training rows".
    assert re.search(r"Describe read [\d,]+ of the [\d,]+ rows, which this Report calls the "
                     r"selected rows|Describe read all [\d,]+ rows, which", shown(overview))
    assert "includes held-out rows" in shown(overview)
    assert "fresh data" in shown(overview)
    # The strongest association's link names the table it opens (report_overview._link_words).
    assert 'See the table "table:associations".' in shown(overview)
    generation = report_checks.publication_folder(example.run_folder)
    population = (generation / "population_structure.html").read_text(encoding="utf-8")
    research = (generation / "research_opportunities.html").read_text(encoding="utf-8")
    eda = (generation / "eda.html").read_text(encoding="utf-8")
    strongest = example.inputs.earlier["associations"].claims[0]
    assert strongest.text.replace("−", "-") in shown(eda)
    assert "whole population" in shown(eda).lower()
    assert {"table:row-groups", "table:unusual-rows"} <= cited(population)
    assert {"table:associations", "table:collinear-clusters"} <= cited(research)
    assert '<pre class="question">' in research
    assert '<pre class="question">' not in population + eda


def publish_results(folder: Path, name: str, content: dict[str, object],
                    results: dict[str, StepResult]) -> tuple[Path, report.ReportPlan]:
    """Publish saved results with just the Run file sections the Report reads. Results made
    without a run get a Run summary with a line for each step, since every Report shows one."""
    if RUN_RECORD not in results:
        lines = [RunSummaryRow(step=step, piece=WHOLE_PIECE, sitting=1,
                               start="2026-12-05T14:00:00Z", end="2026-12-05T14:00:01Z",
                               seconds=1.0, memory_peak_mib=100.0, rows=500, columns=8,
                               big_o="O(n·p), n = 500, p = 8", operations=4000.0)
                 for step in results]
        titles = {step: step for step in results}
        results = {**results, RUN_RECORD: StepResult(artifacts=[
            run_summary_artifact(lines, titles)])}
    workflow = workflows.workflow_of(content)
    run = folder / name
    run.mkdir()
    sections = workflows.run_file_sections(workflow.report_reads, content)
    sections.update({report.NOTES_SECTION: {}, report.RUN_FOLDER_SECTION: run.name})
    inputs = StepInputs(run_file=sections, earlier=results, study_folder=folder)
    plan = workflow.report(inputs)
    assert isinstance(plan, report.ReportPlan)
    publish(run, inputs, plan, workflow.topics, content, rebuilt=False)
    return run, plan


def test_eda_compares_preparation_only_when_requested(example: Written) -> None:
    key = artifact_id_of("profile:preparation", example.clean_folder.name)
    assert key not in cited(example.text)
    content = run_file.read_run_file(example.run_folder / "run.json")
    content["analysis"]["compare_preparation"] = True
    run, plan = publish_results(example.study_folder, "run-describe-comparison-1", content,
                                example.inputs.earlier)
    eda = report_checks.topic_path(run, "eda").read_text(encoding="utf-8")
    assert key in cited(part_of(eda, "preparation_comparison"))
    path, = packet_path_of(plan.links.artifacts[key], PACKET_FOLDER)
    packet = report_checks.publication_folder(run) / path
    saved = json.loads(packet.read_text(encoding="utf-8"))
    profile = json.loads((example.clean_folder / "profile.json").read_text(encoding="utf-8"))
    for field in ("types", "decisions", "quality_rules", "scripts", "training"):
        assert saved[field] == profile["preparation"][field]


def test_training_without_groups_or_dates_still_publishes_capability(tmp_path: Path) -> None:
    folder = tmp_path / "study"
    write_text_and_measure(folder)
    content = notes_run_file(grouping=[], dates=[], capability=[NOTES_CAPABILITY])
    results = describe_steps_of(folder, content)
    results["row_groups"] = StepResult()
    run, plan = publish_results(folder, "run-describe-training-1", content, results)
    assert not plan.previews
    overview = shown(report_checks.report_path(run).read_text(encoding="utf-8"))
    assert "Training" in overview and "includes held-out rows" not in overview
    generation = report_checks.publication_folder(run)
    eda = (generation / "eda.html").read_text(encoding="utf-8")
    assert "Training" in shown(eda)
    population = (generation / "population_structure.html").read_text(encoding="utf-8")
    assert "table:row-groups" not in cited(population)
    assert "table:unusual-rows" in cited(population)
    performance = (generation / "process_performance.html").read_text(encoding="utf-8")
    assert artifact_id_of("table:capability", "fill_time") in cited(performance)
    text = shown(performance).lower()
    assert "date" in text and "control chart" in text and "stability" in text


def test_example_shows_the_adjusted_graph_or_explains_why_it_could_not_fit(
        example: Written) -> None:
    part = part_of(example.text, "gaussian-graphical-model")
    if "graph:gaussian-graphical-model" in part:
        assert re.search(r"hold(?:ing|s)? the others fixed|adjust", shown(part), re.IGNORECASE)
        assert "partial correlation" in shown(part).lower()
    else:
        assert re.search(r"could not|couldn.t|needs|unavailable", shown(part), re.IGNORECASE)


def test_example_describes_unusual_rows_with_full_row_numbers_in_its_data_packet(
        example: Written) -> None:
    part = part_of(example.text, "unusual_rows")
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
    path, = packet_path_of(read, PACKET_FOLDER)
    folder = report_checks.publication_folder(example.run_folder)
    persisted = json.loads((folder / path).read_text(encoding="utf-8"))
    assert set(persisted["parts"]) == {"training", "validation", "confirmation"}
    assert read.id in cited(example.report_file.read_text(encoding="utf-8"))
    record = json.loads((example.run_folder / RECORD_FILE).read_text(encoding="utf-8"))
    assert record["confirmation_openings"] == []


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
    written = written_again(example, inputs, "dense")
    section = part_of(written.text, "gaussian-graphical-model")
    assert "gaussian-graphical-model.svg" in section
    assert "<figure" not in section
    packet = report_checks.publication_folder(written.run_folder) / PACKET_FOLDER
    with (packet / "graph" / "gaussian-graphical-model.csv").open(encoding="utf-8") as stream:
        assert len(list(csv.DictReader(stream))) == len(dense)


def test_sections_appear_in_order_within_their_topics(example: Written) -> None:
    for key, anchors in PARTS.items():
        text = report_checks.topic_path(example.run_folder, key).read_text(encoding="utf-8")
        assert re.findall(r'<section id="([^"]+)"><h2>', text) == anchors
    assert "Questions worth asking" in shown(questions_of(example.text))


def test_the_shell_s_parts_come_with_the_report(example: Written) -> None:
    sections = re.findall(r'<section id="([^"]+)"><h2>', example.text)
    assert {"lineage", "inputs", "run-summary", "methods"} <= set(sections)
    assert "ledger" in sections or "tests-1" in sections
    summary = part_of(example.text, "run-summary")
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
    part = part_of(example.text, "warnings")
    assert {"table:missing-by-column", "table:missing-patterns"} <= cited(part)


def test_the_strongest_30_pairs_show_in_rank_order_with_intervals_at_the_run_s_level(
        example: Written) -> None:
    part = part_of(example.text, "relationships")
    claims = example.inputs.earlier["associations"].claims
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
    text = shown(part_of(example.text, "relationships"))
    assert re.search(r"effect size", text, re.IGNORECASE)
    assert P_VALUE.findall(text) == []


def test_whole_population_pairs_remain_exploratory_even_with_confirmation_rows(
        example: Written) -> None:
    eda = report_checks.topic_path(example.run_folder, "eda").read_text(encoding="utf-8")
    assert "whole eligible population" in shown(eda)
    assert "table:associations-confirmation" not in cited(example.text)
    assert '<span class="badge checked">Checked on Confirmation</span>' not in example.text
    for claim in example.inputs.earlier["associations"].claims:
        assert not claim.checked_on_confirmation
        assert "whole eligible population" in claim.text


def test_each_collinear_cluster_names_its_columns(example: Written) -> None:
    part = part_of(example.text, "overlap")
    assert {"table:collinear-clusters", "table:collinearity"} <= cited(part)
    clusters = artifact_of(example.inputs, "table:collinear-clusters").data
    text = shown(part)
    for column in clusters["column"]:
        assert str(column) in text, column


def test_each_group_of_rows_says_how_many_rows_it_holds(example: Written) -> None:
    part = part_of(example.text, "similar_rows")
    assert "table:row-groups" in cited(part)
    groups = artifact_of(example.inputs, "table:row-groups").data
    text = shown(part)
    for rows in groups.drop_duplicates("group")["rows"]:
        assert number_text(int(rows)) in text, rows


def test_each_weekly_chart_is_drawn_from_its_table(example: Written) -> None:
    part = part_of(example.text, "control_charts")
    charts = artifacts_of(example.inputs, "table:control-chart-")
    assert charts
    assert {chart.id for chart in charts} <= cited(part)
    assert part.count('<figure class="figure">') >= len(charts)


def test_with_no_date_the_weekly_part_says_so_and_draws_nothing(example: Written) -> None:
    earlier = dict(example.inputs.earlier)
    earlier["weekly_charts"] = dataclasses.replace(earlier["weekly_charts"], artifacts=[])
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "no-date")
    part = part_of(written.text, "control_charts")
    assert '<figure class="figure">' not in part
    assert re.search(r"\bdate\b", shown(part), re.IGNORECASE)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


def test_the_weekly_charts_drawn_stay_bounded_as_the_measures_grow(
        example: Written) -> None:
    charts = artifacts_of(example.inputs, "table:control-chart-")
    many = [dataclasses.replace(chart, id=artifact_id_of(chart.id, str(copy)))
            for copy in range(1, 4) for chart in charts]
    assert len(many) > CHARTS_DRAWN
    earlier = dict(example.inputs.earlier)
    earlier["weekly_charts"] = dataclasses.replace(earlier["weekly_charts"], artifacts=many)
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "many-charts")
    part = part_of(written.text, "control_charts")
    assert part.count('<figure class="figure">') == CHARTS_DRAWN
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
                            "many-levels")
    text = shown(part_of(written.text, "distributions"))
    shown_levels = set(re.findall(r"lv\d+x", text))
    # The table's levels, and the Pareto's bars before its Other.
    drawn = max(LEVELS_SHOWN, charts_quality.PARETO_BARS - 1)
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
    assert '<svg class="chart level-counts"' not in part


def test_capability_shows_beside_its_measure_s_weekly_chart(example: Written) -> None:
    part = part_of(example.text, "control_charts")
    title = f"<title>Capability of {CAPABILITY_COLUMN} against its spec limits</title>"
    assert title in part
    capability_id = artifact_id_of("table:capability", CAPABILITY_COLUMN)
    assert capability_id in cited(part)
    charts = [part.index(chart.id) for chart in artifacts_of(example.inputs,
                                                              "table:control-chart-")]
    own_chart = part.index(artifact_id_of("table:control-chart", CAPABILITY_COLUMN))
    later_charts = [position for position in charts if position > own_chart]
    assert own_chart < part.index(title) < min(later_charts, default=len(part))
    assert '#guide-process-capability"' in part


def test_the_top_terms_show_by_each_grouping_column_and_no_raw_text_does(
        tmp_path: Path) -> None:
    folder = tmp_path / "study"
    write_text_and_measure(folder)
    content = notes_run_file(grouping=["site", "shift"], dates=["order_date"],
                             capability=[NOTES_CAPABILITY])
    results = describe_steps_of(folder, content)
    run, _ = publish_results(folder, "run-describe-terms-1", content, results)
    text = report_checks.published_text(run)
    top_terms = [made for result in results.values() for made in result.artifacts
                 if made.id.startswith("table:top-terms")]
    assert top_terms
    assert {made.id for made in top_terms} <= cited(text)
    assert '#guide-top-terms"' in text
    assert set(" ".join(TEXT_BY_SITE.values()).split()) & set(shown(text).split())
    for private in (EMAIL, RARE_TERM, "for order"):
        assert private not in text, private


def test_every_finding_is_exploratory_and_worded_as_association(example: Written) -> None:
    for anchors in PARTS.values():
        for anchor in anchors:
            assert CAUSAL_WORDS.findall(shown(part_of(example.text, anchor))) == [], anchor
    pairs = shown(part_of(example.text, "relationships"))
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
    assert proposals_of(example.inputs) == []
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
    earlier["associations"] = renamed_column(earlier["associations"], strongest["first"],
                                             hostile)
    written = written_again(example, dataclasses.replace(example.inputs, earlier=earlier),
                            "hostile")
    assert "<script>alert" not in written.text
    claim = written.inputs.earlier["associations"].claims[0]
    assert hostile in claim.text
    assert claim.text.replace("−", "-") in shown(written.text)
    assert any(names_pair(question, hostile, strongest["second"])
               for question in copied_questions(written))


# --- Principal findings, Headlines and graphs -------------------------------------------------

# A number as a page writes it, a thousands comma or a minus sign in it.
SHOWN_NUMBER = re.compile(r"[−-]?\d[\d,]*(?:\.\d+)?")


def sections_of(workflow: workflows.Workflow, inputs: StepInputs,
                links: report.ReportLinks) -> list[Section]:
    """Every section each of `workflow`'s Topics renders from `inputs` and `links`."""
    return [section for item in workflow.topics for section in item.renderer(inputs, links)]


def stated_numbers(claim: NumberClaim) -> list[str]:
    """`claim`'s number and its interval's two ends, as its Headline writes them."""
    text = report_claims.estimate_text(claim.number, claim.interval, "", level=claim.level)
    return SHOWN_NUMBER.findall(text.replace(report_claims.interval_words(claim.level), ""))


def drawn(stated: str, graph_html: str) -> bool:
    """Whether the graph `graph_html` shows the number `stated`, to the places it is
    stated to."""
    places = len(stated.partition(".")[2])
    value = float(stated.replace(",", "").replace("−", "-"))
    shown_text = report_checks.text_of(report_checks.tree_of(graph_html))
    return any(round(float(found.replace(",", "").replace("−", "-")), places) == value
               for found in SHOWN_NUMBER.findall(shown_text))


def headlines_not_drawn_in(sections: list[Section]) -> list[str]:
    """Each section of `sections` whose Headline's number or interval its own essential
    graph doesn't show."""
    problems = []
    for section in sections:
        if section.headline is None:
            continue
        if '<figure' not in section.graph:
            problems.append(f"{section.key}: a Headline and no graph")
            continue
        problems += [f"{section.key}: {stated} is not in its graph"
                     for stated in stated_numbers(section.headline)
                     if not drawn(stated, section.graph)]
    return problems


def topic_pages_without_a_figure(report_file: Path, workflow: workflows.Workflow
                                 ) -> list[str]:
    """Each of `workflow`'s Topic pages published beside `report_file` that draws no figure
    and doesn't say it has nothing to draw."""
    folder = report_checks.publication_folder(report_file.parent)
    pages = [path for item in workflow.topics for path in sorted(folder.glob("*.html"))
             if re.fullmatch(page_pattern(item.key), path.name)]
    assert pages
    return [f"{path.name}: {problem}" for path in pages
            for problem in report_checks.topic_page_without_figure_in(
                path.read_text(encoding="utf-8"))]


def test_the_overview_leads_with_its_principal_findings(example: Written) -> None:
    plan = report_describe.describe_report(example.inputs)
    assert plan.findings and all(isinstance(finding, report_overview.Finding)
                                 for finding in plan.findings)
    overview = example.report_file.read_text(encoding="utf-8")
    assert report_checks.principal_findings_problems_in(overview) == []


def test_each_section_with_a_headline_draws_its_number_and_interval(example: Written) -> None:
    plan = report_describe.describe_report(example.inputs)
    sections = sections_of(workflows.DESCRIBE, example.inputs, plan.links)
    assert any(section.headline is not None for section in sections)
    assert headlines_not_drawn_in(sections) == []


def test_each_topic_page_draws_its_essential_graph(example: Written) -> None:
    assert topic_pages_without_a_figure(example.report_file, workflows.DESCRIBE) == []


def draws_raw_against_clean(section_html: str) -> bool:
    """Whether the section `section_html` draws a figure comparing the Raw and the Clean
    data, each named in it."""
    figures = [element for element in report_checks.elements_of(
                   report_checks.tree_of(section_html)) if element.tag == "figure"]
    return any({"Raw", "Clean"} <= set(re.findall(r"\b(?:Raw|Clean)\b",
                                                  report_checks.text_of(figure)))
               for figure in figures)


def test_the_preparation_comparison_draws_raw_against_clean(example: Written) -> None:
    content = run_file.read_run_file(example.run_folder / "run.json")
    content["analysis"]["compare_preparation"] = True
    run, _ = publish_results(example.study_folder, "run-describe-drawn-comparison-1", content,
                             example.inputs.earlier)
    eda = report_checks.topic_path(run, "eda").read_text(encoding="utf-8")
    assert draws_raw_against_clean(part_of(eda, "preparation_comparison"))
    # 03's reader: the heading is the Topic's name, "Before and after preparation".
    heading = shown(part_of(eda, "preparation_comparison"))
    assert "Before and after preparation" in heading
    assert "Preparation impact" not in heading


# --- Which pairs lead, one precision, and the reader's words (report-readability build 14) ----

# What ends the name of a column prepare made by counting the days since its date's first:
# two such columns of one order's dates go together by construction (07's reader, stop 2).
DAYS_SINCE_FIRST = "_days_since_first"


def made_from(clean_folder: Path) -> dict[str, set[str]]:
    """Each column the Clean dataset's Lineage records as made from others, with the Raw
    columns it was made from."""
    entries, _ = read_lineage(clean_folder)
    made: dict[str, set[str]] = {}
    for entry in entries:
        if not entry.left_as_it_was and entry.column not in entry.raw_columns:
            made.setdefault(entry.column, set()).update(entry.raw_columns)
    return made


def tied(first: str, second: str, made: dict[str, set[str]]) -> bool:
    """Whether the Lineage `made` ties `first` and `second`: one made from the other, or both
    made from one Raw column."""
    first_raw = made.get(first, {first})
    second_raw = made.get(second, {second})
    return bool(first_raw & second_raw)


def led_pairs(findings: tuple[Finding, ...], pairs: pd.DataFrame
              ) -> list[tuple[str, str]]:
    """The two columns of each pair `findings` state, read from the associations table
    `pairs`."""
    named = {f"{row['measure']} of {row['first']} and {row['second']}":
             (str(row["first"]), str(row["second"])) for row in pairs.to_dict("records")}
    return [named[finding.what] for finding in findings]


def with_pairs(inputs: StepInputs, pairs: pd.DataFrame) -> StepInputs:
    """`inputs` whose associations table holds `pairs`."""
    earlier = dict(inputs.earlier)
    result = earlier["associations"]
    earlier["associations"] = dataclasses.replace(result, artifacts=[
        dataclasses.replace(item, data=pairs) if item.id == "table:associations" else item
        for item in result.artifacts])
    return dataclasses.replace(inputs, earlier=earlier)


def test_the_example_leads_with_no_pair_made_from_its_partner(example: Written) -> None:
    plan = report_describe.describe_report(example.inputs)
    pairs = artifact_of(example.inputs, "table:associations").data
    made = made_from(example.clean_folder)
    assert made
    led = led_pairs(plan.findings, pairs)
    assert led
    for first, second in led:
        assert not tied(first, second, made), (first, second)
        assert not (first.endswith(DAYS_SINCE_FIRST) and second.endswith(DAYS_SINCE_FIRST)), (
            first, second)


def test_the_page_names_each_stronger_pair_its_headline_and_graph_leave_out(
        example: Written) -> None:
    # 89's readers: a list opening with a pair at 0.999 under a Headline of 0.9913, and a graph
    # without that pair, read as the wrong pair named strongest.
    plan = report_describe.describe_report(example.inputs)
    [pairs_part] = [section for section in sections_of(workflows.DESCRIBE, example.inputs,
                                                       plan.links)
                    if section.key == PARTS["eda"][1]]
    pairs = artifact_of(example.inputs, "table:associations").data
    measured = pairs[pairs["low"].notna()].drop_duplicates(["first", "second"])
    led = led_pairs(plan.findings, pairs)
    stronger = [(first, second) for first, second
                in zip(measured["first"], measured["second"], strict=True)][:len(led)]
    left_out = [pair for pair in stronger if pair not in led]
    assert left_out, "the example's two dates go together by how they were made"
    paragraphs = re.findall(r"<p>(.*?)</p>", pairs_part.finding, re.DOTALL)
    [said] = [paragraph for paragraph in paragraphs if "leave out" in paragraph]
    for first, second in left_out:
        assert first in said and second in said
    for first, second in led:
        assert not (first in said and second in said)


def test_a_planted_pair_made_from_its_partner_gives_its_place_to_the_next_pair(
        example: Written) -> None:
    pairs = artifact_of(example.inputs, "table:associations").data
    column, raw_columns = sorted(made_from(example.clean_folder).items())[0]
    strongest = pairs[pairs["estimate"].notna()].iloc[0].to_dict()
    planted_row = {**strongest, "first": sorted(raw_columns)[0], "second": column,
                   "estimate": 0.95, "low": 0.94, "high": 0.96}
    planted = pd.concat([pd.DataFrame([planted_row]), pairs], ignore_index=True)
    inputs = with_pairs(example.inputs, planted)

    before = report_describe.describe_report(example.inputs)
    after = report_describe.describe_report(inputs)

    assert before.findings
    assert [finding.what for finding in after.findings] == [
        finding.what for finding in before.findings]
    relationships = [section for section in sections_of(workflows.DESCRIBE, inputs, after.links)
                     if section.key == PARTS["eda"][1]]
    assert [section.headline.what for section in relationships] == [before.findings[0].what]


def data_rows_of(graph_html: str) -> list[list[str]]:
    """Each row of the data a figure's fold shows, its cells as a reader sees them."""
    fold = graph_html.split("The data behind this graph</summary>", 1)[1].split("</details>")[0]
    return [[shown(cell).strip() for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row,
                                                         re.DOTALL)]
            for row in re.findall(r"<tr[^>]*>(.*?)</tr>", fold, re.DOTALL)]


def test_the_headline_s_number_reads_the_same_in_its_finding_and_its_graph(
        example: Written) -> None:
    # 07's reader, stop 5: "0.99904 (95% interval 0.99902 to 0.99907)" in the Headline beside
    # "0.999 0.999 0.9991" in its graph's data.
    plan = report_describe.describe_report(example.inputs)
    [pairs_part] = [section for section in sections_of(workflows.DESCRIBE, example.inputs,
                                                       plan.links)
                    if section.key == PARTS["eda"][1]]
    headline = pairs_part.headline
    assert headline is not None
    stated = report_claims.estimate_text(headline.number, headline.interval, headline.unit,
                                         level=headline.level)
    [finding] = [finding for finding in plan.findings if finding.what == headline.what]
    assert stated in report_claims.finding_text(finding)
    pairs = artifact_of(example.inputs, "table:associations").data
    named = {f"{row['measure']} of {row['first']} and {row['second']}": row
             for row in pairs.to_dict("records")}
    pair = named[headline.what]
    rows = [cells for cells in data_rows_of(pairs_part.graph)
            if {str(pair["first"]), str(pair["second"]), str(pair["measure"])} <= set(cells)]
    assert rows, headline.what
    for number in stated_numbers(headline):
        assert all(number.replace("−", "-") in [cell.replace("−", "-") for cell in cells]
                   for cells in rows), (number, rows)


def test_the_graphs_say_what_their_rows_and_cells_are(example: Written) -> None:
    # 07's readers: "No row was left out" beside rows in no group, "one level of group", a
    # tooltip's "interval no value to no value", and the "Drawn from" sentence naming an id.
    plan = report_describe.describe_report(example.inputs)
    graphs = {section.key: section.graph
              for section in sections_of(workflows.DESCRIBE, example.inputs, plan.links)}
    groups = shown(graphs["similar_rows"])
    assert "one level of group" not in groups
    assert not ("No row was left out" in groups and "in no group" in groups)
    assert "no value to no value" not in shown(graphs[PARTS["eda"][1]])
    for key, graph in graphs.items():
        assert "whose file is linked here after the graph's own" not in shown(graph), key


def test_a_cluster_of_one_column_suggests_no_question() -> None:
    # A column can overlap on its own, with no other column flagged beside it; with no
    # Predictors there is no question to ask of it (the every-model profile met one).
    clusters = pd.DataFrame({"cluster": [1, 1, 2], "column": ["a", "b", "c"]})
    links = dataclasses.make_dataclass("Links", ["artifacts", "run"])(
        {CLUSTERS_ID: ArtifactData(id=CLUSTERS_ID,
                                   kind="table", title="", caption="", n=3,
                                   data=clusters)}, "describe-1")
    questions = _cluster_questions(links)
    assert [heading for heading, _ in questions] == ["how far does b go with a?"]


def test_the_index_lists_every_topic_filled_or_with_its_reason(example: Written) -> None:
    """D11: describe's small walk publishes an index listing every Topic, each linking its page
    or saying why this run didn't fill it and what would, naming the Workflow that fills a
    Topic describe never does."""
    assert published_index_problems(example.report_file, "describe") == []


def test_the_report_shows_how_this_run_ran(example: Written) -> None:
    """D12: describe's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(example.run_folder, "describe") == []


def test_a_training_only_describe_names_the_setting_that_brings_data_stability(
        example: Written) -> None:
    """D11: describe compares Split parts for drift only over the whole population, so a run
    left at Training rows lists Data stability unfilled, naming the setting as the Run file
    spells it."""
    earlier = dict(example.inputs.earlier)
    step = earlier["unusual_rows_and_drift"]
    earlier["unusual_rows_and_drift"] = dataclasses.replace(step, artifacts=[
        item for item in step.artifacts if not item.id.startswith("profile:drift-parts-read")])
    analysis = {**example.inputs.run_file["analysis"], "describe": "training"}
    inputs = dataclasses.replace(example.inputs, earlier=earlier,
                                 run_file={**example.inputs.run_file, "analysis": analysis})
    written = written_again(example, inputs, "training-only")
    row = row_of(written.report_file.read_text(encoding="utf-8"), "data_stability")
    assert "analysis.describe" in report_checks.text_of(row)


# --- Weeks the Split held out ----------------------------------------------------------------

# A Clean dataset of 40 weeks of which the Split held out ten, whole: of every eight weeks the
# fourth is Validation and the fifth Confirmation. Of each week's 70 rows, 14 are left out of
# their part.
HELD_OUT_DATASET = "clean-loads-1"
HELD_OUT_WEEKS = 40
ROWS_A_WEEK = 70
DAY_COUNT = "order_date_days_since_first"
WEIGHT_LOG = "weight_log"
# The weekly level of `weight`: a half either side of 20, but that it leaps by 4 into the week
# numbered LEAP from the week before, past the moving range's limit, with no week past its own.
LEAP = 15
LEAPING_LEVELS = {13: -1.0, 14: -2.0, 15: 2.0, 16: 1.0}
LEAP_MONDAY = "2024-04-15"


def write_loads(folder: Path) -> None:
    """Write HELD_OUT_DATASET in the Study folder `folder`: `weight`, whose weekly level is
    LEAPING_LEVELS'; `minutes`, with 1 row in 20 missing; `site`; and two columns prepare made,
    `weight_log` and the count of days since the first date."""
    folder.mkdir(parents=True, exist_ok=True)
    generator = np.random.default_rng(5)
    rows = HELD_OUT_WEEKS * ROWS_A_WEEK
    week = np.repeat(np.arange(HELD_OUT_WEEKS), ROWS_A_WEEK)
    within = np.tile(np.arange(ROWS_A_WEEK), HELD_OUT_WEEKS)
    day = 7 * week + within % 7
    levels = np.where(np.arange(HELD_OUT_WEEKS) % 2, 0.5, -0.5)
    levels[list(LEAPING_LEVELS)] = list(LEAPING_LEVELS.values())
    weight = 20 + levels[week] + generator.normal(0, 0.1, rows)
    minutes = generator.normal(30, 3, rows)
    minutes[within % 20 == 7] = np.nan
    cached = pd.DataFrame({
        "order_date": (pd.Timestamp("2024-01-01") + pd.to_timedelta(day, unit="D")).strftime(
            "%Y-%m-%d"),
        "site": generator.choice(["north", "south"], rows)})
    types = {"order_date": {"type": "date", "format": "%Y-%m-%d"},
             "site": {"type": "categorical"}}
    cache_folder = folder / "typed-columns-loads"
    cache.write_column_cache([cached], types, cache_folder)
    prepare = run_file.starting_run_file("prepare")
    prepare["split"]["date_column"] = "order_date"
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare, prepare_path)
    entries = [LineageEntry(column=column, step="column_changes", reason="A Proposal made it.",
                            raw_columns=[source], decision_id=decision)
               for column, source, decision in (
                   (DAY_COUNT, "order_date", "days_since_first_date:order_date"),
                   (WEIGHT_LOG, "weight", "transform:weight"))]
    clean_dataset.write_clean_dataset(
        folder / HELD_OUT_DATASET, cache_folder=cache_folder, cached_columns=list(cached),
        new_columns={"weight": pd.Series(weight), "minutes": pd.Series(minutes),
                     DAY_COUNT: pd.Series(day), WEIGHT_LOG: pd.Series(np.log(weight)),
                     clean_dataset.LEFT_OUT_COLUMN: pd.Series(within % 5 == 3)},
        part=pd.Series(np.select([week % 8 == 3, week % 8 == 4], ["validation", "confirmation"],
                                 "training")),
        lineage={"entries": [dataclasses.asdict(entry) for entry in entries],
                 "cleaning_scripts": []}, profile={}, run_file=prepare_path)


@dataclasses.dataclass
class HeldOut:
    """The loads' describe run: its Study folder, step results and Report's text."""

    folder: Path
    content: dict[str, object]
    results: dict[str, StepResult]
    text: str

    @property
    def weekly(self) -> str:
        """The section of the weekly charts, as its HTML."""
        return part_of(self.text, "control_charts")

    def made(self, artifact_id: str) -> ArtifactData:
        (found,) = [artifact for result in self.results.values()
                    for artifact in result.artifacts if artifact.id == artifact_id]
        return found


@pytest.fixture(scope="module")
def loads(tmp_path_factory: pytest.TempPathFactory) -> HeldOut:
    folder = tmp_path_factory.mktemp("loads") / "study"
    write_loads(folder)
    content = notes_run_file(grouping=[], dates=["order_date"], capability=[])
    content["inputs"]["clean_datasets"] = [HELD_OUT_DATASET]
    results = describe_steps_of(folder, content)
    run, _ = publish_results(folder, "run-describe-loads-1", content, results)
    return HeldOut(folder=folder, content=content, results=results,
                   text=report_checks.published_text(run))


def test_the_weekly_page_says_which_weeks_it_holds_and_why_the_others_are_missing(
        loads: HeldOut) -> None:
    text = shown(loads.weekly)
    assert "30 of the 40 weeks" in text
    assert "Validation" in text and "Confirmation" in text


def test_a_leaping_week_is_flagged_in_the_table_on_the_graph_and_in_words(
        loads: HeldOut) -> None:
    table = loads.made(artifact_id_of("table:control-chart", "weight")).data
    flagged = table.loc[table["moving range western_electric_1"], "week"]
    assert flagged.tolist() == [LEAP_MONDAY]
    assert not table["western_electric_1"].any()
    diamonds = re.findall(r'<path class="point flagged"[^>]*><title>([^<]*)</title>',
                          loads.weekly)
    assert any(LEAP_MONDAY in title and "moving range" in title for title in diamonds)
    text = shown(loads.weekly)
    assert f"the week of {LEAP_MONDAY}" in text
    assert "No week of weight's 30 weeks lies outside its limits." not in text


def test_a_count_of_days_has_no_weekly_chart_and_the_page_says_why(loads: HeldOut) -> None:
    charts = {artifact.id for artifact in loads.results["weekly_charts"].artifacts}
    assert artifact_id_of("table:control-chart", "weight") in charts
    assert artifact_id_of("table:control-chart", DAY_COUNT) not in charts
    said = [line for line in re.split(r"(?<=[.])\s|\n", shown(loads.weekly))
            if DAY_COUNT in line]
    assert any("counts" in line and "days" in line for line in said), said


def test_with_no_specification_the_page_says_capability_was_not_measured(
        loads: HeldOut, example: Written) -> None:
    assert "no specification" in shown(loads.weekly).lower()
    assert "no specification" not in shown(part_of(example.text, "control_charts")).lower()


def test_describe_says_how_many_training_rows_it_read_and_why_not_the_rest(
        loads: HeldOut) -> None:
    text = shown(loads.text)
    assert "1,680 of the 2,100 Training rows" in text
    assert re.search(r"the Split left[^.]*\bout\b", text)


def test_a_fit_that_left_missing_rows_out_isn_t_said_to_be_on_every_row(loads: HeldOut) -> None:
    missing = loads.made(artifact_id_of("table:fits", "minutes"))
    whole = loads.made(artifact_id_of("table:fits", "weight"))
    # Of each of the 30 weeks' 56 rows read, 4 have no value.
    assert "1,560" in missing.caption and "every row" not in missing.caption
    assert "1,680" in whole.caption and "every row" in whole.caption


def test_the_weekly_charts_are_named_in_words(loads: HeldOut) -> None:
    assert "i_mr" not in shown(loads.weekly)
    assert "individuals and moving range chart" in shown(loads.weekly).lower()


def _what_was_left_out(rows: list[LogRow], folder: Path) -> str:
    """The section of a describe Report that says what the log's `rows` left out, as text."""
    inputs = StepInputs(run_file=run_file.starting_run_file("describe"), earlier={},
                        study_folder=folder)
    links = dataclasses.replace(report.links_of(inputs, []), workflow="describe", log=rows)
    (section,) = [section for section in how_this_run_decided(inputs, links)
                  if section.key == "left_out"]
    return shown(section.finding)


def test_the_log_is_said_to_leave_nothing_out_only_where_that_is_so(loads: HeldOut) -> None:
    rows = [row for result in loads.results.values() for row in result.log_rows]
    (pairs,) = [row for row in rows if row.action == "pairs_ranked"]
    (scored,) = [row for row in rows if row.action == "unusual_rows_marked"]
    (used,) = [row for row in rows if row.action == "dataset_used"]
    assert WEIGHT_LOG in pairs.parameters["left_out"]
    assert scored.parameters["rows_scored"] < 1_680
    nothing = "holds no row that leaves out"
    assert nothing not in _what_was_left_out([used, pairs], loads.folder)
    assert WEIGHT_LOG in _what_was_left_out([used, pairs], loads.folder)
    assert nothing not in _what_was_left_out([used, scored], loads.folder)
    assert nothing in _what_was_left_out([used], loads.folder)


def test_the_replay_script_draws_the_same_limits_and_flags_the_same_weeks(
        loads: HeldOut) -> None:
    columns = clean_dataset.open_clean_dataset(
        loads.folder / HELD_OUT_DATASET,
        ["weight", "order_date", clean_dataset.PART_COLUMN, clean_dataset.LEFT_OUT_COLUMN])
    read = clean_dataset.eligible_part_rows(columns, clean_dataset.TRAINING)
    replayed: dict[str, pd.DataFrame] = {}
    replay_describe.chart_by_week(
        {name: columns[name][read].reset_index(drop=True) for name in ("weight", "order_date")},
        {}, replayed, date="order_date", charts={"weight": "weight.csv"})
    table = replayed["weight.csv"]
    assert table.loc[table["moving range western_electric_1"], "week"].tolist() == [LEAP_MONDAY]
    published = loads.made(artifact_id_of("table:control-chart", "weight")).data
    pd.testing.assert_frame_equal(table, published[list(table)])
