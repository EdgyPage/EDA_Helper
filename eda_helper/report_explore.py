"""Explore Topics built from saved results and their shared Evidence library."""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import chain

import pandas as pd

from . import page, report, report_prepare, report_shared_topics
from .report_figures import counts_figure, requested_graphs
from .report_overview import Finding
from .report_results import exposure_scopes, folder_lineage, reasons_of, steps_lineage
from .report_statements import claims_html
from .report_pages import Section
from .report_claims import FEWEST_FINDINGS, MOST_FINDINGS, NumberClaim, ranked_text
from .report_shared_topics import Part
from .report_explore_control_charts import _control_charts_html
from .artifacts import artifact_id_of
from .charts_distributions import CSS as DISTRIBUTION_CSS
from .charts_findings import CSS as FINDINGS_CSS
from .charts_models import CSS as MODEL_CSS
from .run_log.lineage import add_lineage_entry
from .records import Claim, LineageEntry, StepInputs
from .report_explore_cards import cards_html
from .report_explore_confirmation import _chosen_score, _confirmation_html
from .report_explore_distributions import _distributions_html
from .report_explore_drift import _unusual_and_drift_parts
from .report_explore_features import _locations_html, _text_html
from .report_explore_grid import (
    _associations_html, _overlap_pointer, _blanket_html, _effects_figure, _ranked_html,
    _test_finding, _time_to_event_html,
)
from .report_explore_leaderboards import (
    _search_path_html, _target_gate_html, _winner_predictions_figure, _winner_warnings_html,
    _winner_warnings_of,
)
from .report_explore_models import _checks_html, _design_html, _evaluation_html, _models_html
from .report_explore_node_gains import _graph_columns_html
from .report_explore_opening import _linked_columns_html, _opening_html, _run_plan_html
from .report_explore_performance import performance_log_html
from .report_explore_pruning import _collinearity_html, _overlap_html, _ruled_out_html
from .report_explore_read import _eligible_html, _read_html
from .report_explore_segments import _lead_findings, _leads_html, _segments_html
from .report_explore_settings import _interaction_guide
from .report_explore_shared import (
    CLASS_TYPES, CONFIRMATION, MODELS, RUN_PLAN_STEP, TESTED, YES_NO_TYPES, _View,
    _measure_words, _openings_count_of, _openings_sentence, _partners_of,
)
from .report_topics import NO_HYPOTHESIS_REASON, setting_reason
from .performance_log import log_of
from .run_plan import BLANKET_SOURCE
from .segments import SEGMENT_TEST_METHOD, ranked_rows_of
from .run_file import fits_models, target_name
from .steps_explore import CATEGORY_PROFILE, MODELS_PROFILE, _target_columns_of
from .steps_explore_dataset import LINKS_RECORD
from .steps_explore_grid import MISSINGNESS, MISSINGNESS_ENTRY
from .steps_explore_model_intervals import PREDICTION_INTERVALS
from .suite_models import NUMBER_TYPES
from .suite_tests import STANDARD_TESTS, TESTS
from .text import percent_text
from .wording import count_of


# explore's steps, by their functions' names, whose results the Report reads.
STEP_TWO = "clean_dataset_and_objective"
SEGMENTS = "segments_and_leads"
# The two-way ANOVA has no row of the tests table; its guide entry, for the Test ledger.
TWO_WAY_ANOVA = ("two_way_anova", "two-way-anova")
# What a time-to-event Target's Leads part says: its models give a risk, not a miss.
TIME_TO_EVENT_LEADS = ("<p>A time-to-event Target's models rank how soon each Unit has the "
                       "event. A Lead needs misses measured as amounts, so this Target has "
                       "no Leads. Its Segments show the time to the event in each group.</p>")
# How many of the Principal findings (`report_claims.FEWEST_FINDINGS` to `MOST_FINDINGS`) may
# be declared tests, leaving room for the chosen models' scores and a Lead.
MOST_DECLARED = 2
# The Report's own CSS, after the shell's and the graphs'.
EXPLORE_CSS = """\
.lead{margin:10px 0;padding:8px 12px;background:var(--surface);\
border-left:4px solid var(--open-edge)}
.lead p{margin:4px 0}"""


def explore_report(inputs: StepInputs) -> report.ReportPlan:
    """Plan the overview and evidence shared across Explore Topics."""
    profiles = _profiles_of(inputs)
    links = report.links_of(inputs, _linked_columns_of(inputs, profiles))
    full = fits_models(inputs.run_file)
    datasets = {}
    for profile in profiles:
        datasets.setdefault(profile["dataset"], []).append(profile["target"])
    inapplicable = {}
    if not full:
        for key in ("data_stability", "feature_engineering", "model_selection",
                    "model_evaluation", "diagnostics", "segments_and_leads", "confirmation"):
            inapplicable[key] = setting_reason(
                "EDA only uses Training rows and stops before fitting models.",
                "analysis.explore", 'Choose "full"')
    if not inputs.run_file["objective"]["hypotheses"]:
        inapplicable["hypothesis_testing"] = NO_HYPOTHESIS_REASON
    if not any(key.startswith(("table:control-chart-", "table:capability-"))
               for key in links.artifacts):
        inapplicable["process_performance"] = setting_reason(
            "This run made no weekly control chart and no capability study.", "suite.add",
            "Name one, such as control_chart:<column> or capability:<column>:<lower>:<upper>,")
    if full and not any(key.startswith("table:model-checks-") for key in links.artifacts):
        inapplicable["diagnostics"] = "No model checks were recorded for these Target types."
    artifact_topics = _preparation_topics(inputs, links, list(datasets))
    graphs, notices, seconds = requested_graphs(inputs, links)
    opening = context = "<p>EDA only. Findings use eligible Training rows.</p>"
    qualifications = []
    if full:
        context = ("<p>EDA uses eligible Training rows. Validation compares models. "
                   "Confirmation checks selected results and cannot make them primary.</p>")
        opening = _opening_html(inputs, links, profiles)
        for profile in profiles:
            target = str(profile["target"])
            warnings = _winner_warnings_of(target, links, inputs.run_file["suite"])
            qualifications.extend(warnings)
            opening += "".join(_winner_warnings_html(warnings, links))
    opening += report.topic_notices(
        inputs, links, other_intervals=_coverage_text(inputs, links, profiles)) + notices
    principal = _principal_findings(inputs, profiles, links, full)
    return report.ReportPlan(
        graph_seconds=seconds,
        qualifications=tuple(qualifications), artifact_topics=artifact_topics,
        context=context,
        findings=tuple(principal.findings),
        declared_tests_left_out=principal.declared_tests_left_out,
        opening=opening, links=links, graphs=graphs,
        previews=exposure_scopes(inputs, datasets) if full else (),
        inapplicable=inapplicable, lineage=_read_and_steps_lineage(inputs, profiles),
        rows_dropped=_rows_dropped(links, profiles), method_entries=_method_entries(links),
        data_names=_data_names(inputs, links, profiles),
        css=[*DISTRIBUTION_CSS, *FINDINGS_CSS, *MODEL_CSS, EXPLORE_CSS])


def _preparation_topics(inputs: StepInputs, links: report.ReportLinks,
                        datasets: list[str]) -> dict[str, tuple[str, ...]]:
    """Keep just quality evidence unless EDA also compares preparation."""
    artifact_topics = {}
    for dataset in datasets:
        folder = inputs.study_folder / dataset if inputs.study_folder else None
        key = report_prepare.register_preparation(folder, links)
        if not key:
            continue
        if inputs.run_file["analysis"].get("compare_preparation"):
            artifact_topics[key] = ("data_quality", "eda")
        else:
            saved = links.artifacts[key]
            links.artifacts[key] = replace(
                saved, data={"quality": saved.data["quality"]},
                caption="Data quality findings saved by Prepare before the Split.")
    return artifact_topics


def _coverage_text(inputs: StepInputs, links: report.ReportLinks,
                   profiles: list[dict[str, object]]) -> str:
    """What share of actual values a number Target's prediction intervals were set to hold,
    which isn't the level of the Report's other intervals; "" where the run made none."""
    made = [profile["target_type"] for profile in profiles
            if artifact_id_of(PREDICTION_INTERVALS, str(profile["target"])) in links.artifacts]
    if set(NUMBER_TYPES).isdisjoint(made):
        return ""
    share = percent_text(float(inputs.run_file["suite"]["coverage"]))
    return (f"A prediction interval is of another kind: it was set to hold {share} of the "
            "actual values.")


@dataclass(frozen=True, kw_only=True)
class _Principal:
    """Explore's Principal findings, and how many of its declared tests they leave out."""

    findings: list[Finding]
    declared_tests_left_out: int


def _principal_findings(inputs: StepInputs, profiles: list[dict[str, object]],
                        links: report.ReportLinks, full: bool) -> _Principal:
    """The Principal findings, at most MOST_FINDINGS, each a number with its interval: the
    declared tests' effects (MOST_DECLARED at most), each Target's chosen model's score on the
    Validation part with what the Confirmation part measured, and the first Lead, found on
    the Validation rows; where those are fewer than FEWEST_FINDINGS, each Target's first
    exploratory effect makes up the rest. Then how many declared tests they leave out. How
    many rows EDA read, and which model ranked first, are said under How we know."""
    claims = inputs.earlier[TESTED].claims
    primary = [claim for claim in claims if claim.primary]
    declared = _stated([_test_finding(inputs, claim, links.level) for claim in primary])
    scores, first_lead = [], []
    if full:
        for profile in profiles:
            views = _views_of(links, profile)
            chosen = _chosen_score(links, profile, views)
            if chosen is not None:
                scores.append(chosen.finding)
            if not first_lead:
                first_lead = _lead_findings(links, profile, views)[:1]
    findings = declared[:MOST_DECLARED]
    room_for_scores = MOST_FINDINGS - len(findings) - len(first_lead)
    findings += scores[:room_for_scores] + first_lead
    filled = set()
    for claim in claims:
        if len(findings) >= FEWEST_FINDINGS:
            break
        if claim.primary or claim.target in filled:
            continue
        finding = _test_finding(inputs, claim, links.level)
        if finding is not None:
            filled.add(claim.target)
            findings.append(finding)
    return _Principal(findings=findings,
                      declared_tests_left_out=len(primary) - len(declared[:MOST_DECLARED]))


def _stated(findings: list[Finding | None]) -> list[Finding]:
    """`findings` but those None, which have no number with its interval to state."""
    return [finding for finding in findings if finding is not None]


def _part(name: str, key: str, heading: str, body: str, *,
          headline: NumberClaim | None = None, how_we_know: str = "") -> Part:
    """A shared Topic's part about one Target or dataset, keyed and headed by its name, with
    its Headline and its How we know where it has them."""
    section = report.section(key, heading, body, of=name, headline=headline)
    return Part.of(replace(section, how_we_know=how_we_know))


def data_quality(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Cite Prepare once per dataset alongside the Run plan's leakage audit."""
    parts = []
    for dataset in dict.fromkeys(str(p["dataset"]) for p in _profiles_of(inputs)):
        key = report_prepare.preparation_id(dataset)
        body = "<p>This Clean dataset has no saved Data quality findings from Prepare.</p>"
        if key in links.artifacts:
            quality = links.artifacts[key].data["quality"]
            body = (f"<p>Before the Split, Prepare checked {count_of(quality['rows'], 'row')}, "
                    f"found {count_of(quality['duplicate_rows'], 'duplicate row')} and "
                    f"left out {count_of(quality['rows_left_out'], 'row')}. "
                    f"{report.citation_chips([key], links)}</p>"
                    f"{_quality_figure(links, key, dataset)}")
        parts.append(_part(dataset, "quality", "Data quality at preparation", body))
    parts.append(Part(key="run-plan", heading="The Run plan",
                      body=_run_plan_html(inputs, links)))
    return report_shared_topics.data_quality(parts)


def _quality_figure(links: report.ReportLinks, key: str, dataset: str) -> str:
    """The rows Prepare's check kept and left out of `dataset`, from its saved preparation
    history `key`, drawn as bars."""
    quality = links.artifacts[key].data["quality"]
    left_out = int(quality["rows_left_out"])
    return counts_figure(links, [int(quality["rows"]) - left_out, left_out],
                         ["kept", "left out"], "Prepare's check",
                         artifact_id_of("graph:prepare-check", dataset), links.artifacts[key],
                         title="Rows Prepare's check kept and left out",
                         counted="Each bar counts the rows Prepare's check kept or left out; "
                                 "a bar with no rows isn't drawn.")


def eda(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Share Training summaries only for the same dataset, source and coding."""
    parts = []
    seen = set()
    compared = set()
    accounted = set()
    for profile in _profiles_of(inputs):
        target = str(profile["target"])
        dataset = profile["dataset"]
        if (dataset not in accounted
                and artifact_id_of(LINKS_RECORD, dataset) in links.artifacts):
            accounted.add(dataset)
            parts.append(_part(dataset, "links", "Columns read from other datasets",
                               _linked_columns_html(links, dataset)))
        if (inputs.run_file["analysis"].get("compare_preparation")
                and dataset not in compared):
            compared.add(dataset)
            evidence = report_prepare.preparation_id(dataset)
            if evidence not in links.artifacts:
                evidence = None
            parts.append(_part(dataset, "impact", "Raw and Clean comparison",
                               report_shared_topics.impact_html(links, evidence)))
        if "graph_columns" in profile:
            parts.append(_part(target, "graph_columns", "What the Causal graph lets it use",
                               _graph_columns_html(links, target)))
        parts.append(_part(target, "read", "What explore read", _read_html(links, profile),
                           how_we_know=_eligible_html(profile)))
        parts.append(_part(target, "distributions", "Distributions",
                           _distributions_html(inputs, links, profile, seen)))
        parts.append(_part(target, "ranked", "Predictors ranked by effect size",
                           _ranked_html(inputs, links, profile)))
        parts.append(_part(target, "associations", "Associations",
                           _associations_html(links, target, dataset)))
        parts.append(_part(target, "collinearity", "Collinearity",
                           _overlap_html(links, target)))
        if profile["time_to_event"] is not None:
            parts.append(_part(target, "time_to_event", "Time to event",
                               _time_to_event_html(links, profile)))
    return report_shared_topics.eda(parts)


def hypothesis_testing(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Identify declared tests separately from exploratory rankings."""
    claims = [claim for claim in inputs.earlier[TESTED].claims if claim.primary]
    body = (f"<p>These tests use eligible Training rows. {report.guide_link('holm', links)} "
            "limits false alarms across the declared tests for each Target separately.</p>")
    if claims:
        body += claims_html(claims, links)
    else:
        body += ("<p>The run recorded no result for the declared hypotheses. "
                 "Check the Test ledger for skipped tests.</p>")
    stated = _stated([_test_finding(inputs, claim, links.level) for claim in claims])
    headline = stated[0] if stated else None
    graph = "".join(_declared_figure(inputs, links, profile)
                    for profile in _profiles_of(inputs))
    return [Section(key="declared", label="Declared hypotheses", finding=body,
                    headline=headline, graph=graph)]


def _declared_figure(inputs: StepInputs, links: report.ReportLinks,
                     profile: dict[str, object]) -> str:
    """The effect sizes of the declared hypotheses about the profile's Target, with their
    intervals (`_effects_figure`); empty where none names it."""
    ranking = links.artifacts.get(artifact_id_of("table:tests-ranked", str(profile["target"]),
                                                 "declared"))
    if ranking is None:
        return ""
    return _effects_figure(inputs, links, [ranking], profile,
                           graph="graph:declared-effect-sizes")


def data_stability(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return report_shared_topics.data_stability(
        _unusual_and_drift_parts(_profiles_of(inputs), links))


def process_performance(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    parts = []
    for profile in _profiles_of(inputs):
        charts = _control_charts_html(inputs, links, profile)
        if charts:
            parts.append(_part(str(profile["target"]), "control",
                               "Training control charts and capability",
                               "\n".join(charts)))
    return report_shared_topics.process_performance(parts)


def feature_engineering(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = []
    for profile in _profiles_of(inputs):
        target = str(profile["target"])
        shown = [_collinearity_html(inputs, links, target)]
        if MODELS in inputs.earlier and profile["time_to_event"] is None:
            shown += _design_html(inputs, links, target)
            shown += [_text_html(links, target), _locations_html(links, target)]
        sections.append(report.section("features", "Features and pruning", "\n".join(shown),
                                       of=target, graph=_overlap_pointer(links, target)))
    return sections


def model_selection(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    profiles = _profiles_of(inputs)
    lineage = _read_and_steps_lineage(inputs, profiles)
    parts = []
    ruled_out = []
    for profile in profiles:
        target = str(profile["target"])
        views = _views_of(links, profile)
        body = _models_html(inputs, links, lineage, profile, views)
        parts.append(_part(target, "models", "Candidate comparison",
                           body + cards_html(inputs, links, profile),
                           how_we_know=_firsts_on_validation_html(links, target, views)))
        path = _search_path_html(links, target)
        search = _target_gate_html(links, target) + path
        if search:
            heading = "The search's path" if path else "The check before the search"
            parts.append(_part(target, "search", heading, search))
        ruled_out.append(_ruled_out_html(links, target, views[0]))
    if any(ruled_out):
        parts.append(Part(key="ruled-out", heading="What explore left out",
                          body="\n".join(filter(None, ruled_out))))
    return report_shared_topics.model_selection(parts)


def _firsts_on_validation_html(links: report.ReportLinks, target: str,
                               views: list[_View]) -> str:
    """A paragraph for each view, saying which model its leaderboard puts first on the
    Validation part, with its score and the next one's (`report_claims.ranked_text`); none for
    a view whose run wrote no leaderboard, or none scored by the view's leading measure. A
    number Target's scores are in its units."""
    firsts = []
    for view in views:
        board = links.artifacts.get(artifact_id_of("table:leaderboard", target, view.label))
        measure = view.leading_measure
        if board is None or board.data.empty or measure not in board.data:
            continue
        ranked = ranked_rows_of(board.data)
        ranking = list(zip(ranked["model"].astype(str), ranked[measure].astype(float),
                           strict=True))
        unit = "" if view.yes_no else links.units.get(target, "")
        words = _measure_words(measure) + (f" in {unit}" if unit else "")
        first = (f"For {view.whose}, on the Validation part, "
                 f"{ranked_text(ranking[0][0], ranking, words)}")
        firsts.append(f"<p>{page.escaped_text(first)}</p>")
    return "".join(firsts)


def model_evaluation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return [report.section("evaluation", "Validation performance",
                           _evaluation_html(inputs, links, p, _views_of(links, p))
                           + _blanket_html(links, str(p["target"]))
                           + cards_html(inputs, links, p), of=str(p["target"]))
            for p in _profiles_of(inputs)]


def diagnostics(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = []
    for profile in _profiles_of(inputs):
        checks = _checks_html(inputs, links, profile)
        if checks:
            target = str(profile["target"])
            sections.append(report.section("checks", "Model checks", "\n".join(checks),
                                           of=target,
                                           graph=_winner_predictions_figure(profile, links)))
    return sections


def segments_and_leads(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    claims = _claims_by_table(inputs.earlier[SEGMENTS].claims)
    parts = []
    for profile in _profiles_of(inputs):
        target = str(profile["target"])
        views = _views_of(links, profile)
        parts.append(_part(target, "segments", "Segments",
                           _segments_html(links, profile, views, claims)))
        leads = (TIME_TO_EVENT_LEADS if profile["time_to_event"] is not None
                 else _leads_html(links, profile, views))
        parts.append(_part(target, "leads", "Leads", leads))
    return report_shared_topics.segments_and_leads(parts)


def confirmation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    inputs = _with_openings_said(inputs, links)
    claims = _claims_by_table(inputs.earlier[CONFIRMATION].claims)
    log = None if links.log is None else log_of(links.log)
    parts = []
    for profile in _profiles_of(inputs):
        views = _views_of(links, profile)
        chosen = _chosen_score(links, profile, views)
        parts.append(_part(str(profile["target"]), "confirmation", "The Confirmation part",
                           _confirmation_html(inputs, links, profile, views, claims),
                           headline=None if chosen is None else chosen.headline))
        performance = performance_log_html(links, log, str(profile["target"]))
        if performance:
            parts.append(_part(str(profile["target"]), "performance-log",
                               "Every model side by side", performance))
    return report_shared_topics.confirmation(parts)


def _method_entries(links: report.ReportLinks) -> dict[str, str]:
    """The Statistics guide entry of each method the Test ledger names, by its name there:
    every row of the tests tables, the two-way ANOVA, and a Target's difference where a
    Predictor is missing."""
    entries = {row.name: row.guide_entry for row in [*TESTS, *STANDARD_TESTS]}
    entries[TWO_WAY_ANOVA[0]] = TWO_WAY_ANOVA[1]
    entries[MISSINGNESS] = MISSINGNESS_ENTRY
    entries[SEGMENT_TEST_METHOD] = "segment-error-measures"
    entries["Interaction features"] = _interaction_guide(links)
    return entries


def _with_openings_said(inputs: StepInputs, links: report.ReportLinks) -> StepInputs:
    """`inputs`, each claim of a score on the Confirmation part saying how many times the run
    opened that part for its Target, from the runner's record: a step can't count it. Without
    the record, the claims are as the step wrote them."""
    claims = []
    for claim in inputs.earlier[CONFIRMATION].claims:
        count = _openings_count_of(links, str(claim.target))
        if claim.checked_on_confirmation and count is not None:
            claim = replace(
                claim, text=f"{claim.text} {_openings_sentence(count, str(claim.target))}")
        claims.append(claim)
    earlier = dict(inputs.earlier)
    earlier[CONFIRMATION] = replace(inputs.earlier[CONFIRMATION], claims=claims)
    return replace(inputs, earlier=earlier)


# --- What the results hold --------------------------------------------------------------------


def _profiles_of(inputs: StepInputs) -> list[dict[str, object]]:
    """Each Target's profile, as step 2 wrote it for the later steps, in the Objective's
    order: its Clean dataset, its type and Predictors, each column's type, the Unit key, the
    date and its years of history, the transforms, the top levels kept and the rows by part
    (the Artifact's data, as its file holds it)."""
    profiles = {artifact.id: artifact.data for artifact in inputs.earlier[STEP_TWO].artifacts}
    return [profiles[artifact_id_of("profile:explore", target_name(target["target"]))]
            for target in inputs.run_file["objective"]["targets"]]


def _views_of(links: report.ReportLinks, profile: dict[str, object]) -> list[_View]:
    """The views a Target's models are chosen for: the Target, or each of its classes against
    the rest, in the scores' order."""
    target = str(profile["target"])
    target_type = str(profile["target_type"])
    if target_type not in CLASS_TYPES:
        return [_View(label="", whose=target, yes_no=target_type in YES_NO_TYPES)]
    scores = links.artifacts[artifact_id_of("table:model-scores", target)].data
    labels = [str(label) for label in dict.fromkeys(scores["class"]) if str(label)]
    return [_View(label=label, whose=f"{target} = {label}", yes_no=True) for label in labels]


def _linked_columns_of(inputs: StepInputs, profiles: list[dict[str, object]]) -> list[str]:
    """The columns the page gives a Lineage: each Target (a time-to-event Target's two
    columns), its Predictors, the column each one's transform pairs it with and the summaries of
    linked datasets' rows, in the order first named."""
    columns = []
    for profile in profiles:
        target = _target_columns_of(str(profile["target"]), profile["time_to_event"])
        columns += [*target, *profile["predictors"], *_partners_of(profile),
                    *chain.from_iterable(profile.get("summary_lists", {}).values())]
    for artifact in inputs.earlier[RUN_PLAN_STEP].artifacts:
        if artifact.id.startswith(f"{BLANKET_SOURCE}-"):
            columns.extend(artifact.data["selected_predictors"])
    if MODELS not in inputs.earlier:
        return list(dict.fromkeys(columns))
    for artifact in inputs.earlier[MODELS].artifacts:
        if artifact.id.startswith((f"{MODELS_PROFILE}-", f"{CATEGORY_PROFILE}-")):
            if "named_column" in artifact.data:
                columns.append(artifact.data["named_column"]["name"])
            for feature in artifact.data.get("features", []):
                columns.extend(feature["names"])
            columns.extend(artifact.data.get("interaction_names", []))
    return [str(column) for column in dict.fromkeys(columns)]


def _read_and_steps_lineage(inputs: StepInputs, profiles: list[dict[str, object]]
                            ) -> list[LineageEntry]:
    """The Lineage the page reads: each Clean dataset's own, as prepare wrote it (casts,
    Cleaning scripts, transforms and combinations), then this run's entries (top levels kept,
    pruning, levels pooled), in step order, each entry once."""
    folders = []
    if inputs.study_folder is not None:
        datasets = dict.fromkeys(str(profile["dataset"]) for profile in profiles)
        folders = [inputs.study_folder / dataset for dataset in datasets]
    lineage: list[LineageEntry] = []
    for entry in [*folder_lineage(folders), *steps_lineage(inputs)]:
        add_lineage_entry(lineage, entry)
    return lineage


def _claims_by_table(claims: list[Claim]) -> dict[str, list[Claim]]:
    """Index Claims by their cited tables in a single pass."""
    by_table: dict[str, list[Claim]] = {}
    for claim in claims:
        for citation in dict.fromkeys(claim.citations):
            by_table.setdefault(citation, []).append(claim)
    return by_table


# --- Rows dropped, and the data's names -------------------------------------------------------


def _rows_dropped(links: report.ReportLinks, profiles: list[dict[str, object]]
                  ) -> list[tuple[str, int, int, str]]:
    """The rows each Target's models leave out, part by part, and why; the distributions and
    tests read every eligible Training row, each test those with both its values."""
    drops = []
    for profile in profiles:
        target = str(profile["target"])
        rows = links.artifacts.get(artifact_id_of("table:model-rows", target))
        if rows is None:
            continue
        for part in rows.data.to_dict("records"):
            drops.append((f"models of {target}, {part['part']} part", int(part["rows"]),
                          int(part["complete"]),
                          f"a row missing {target}, a Predictor of a list or the Unit key, or "
                          "left out by the Split, isn't read by the models, unless a fill "
                          "gave the Predictor a value for the models alone"))
    return drops


def _data_names(inputs: StepInputs, links: report.ReportLinks,
                profiles: list[dict[str, object]]) -> list[str]:
    """The names from the person's data and Run file the page shows beyond its columns, for
    the honesty checks: each level (of a column, a class or a group), each Clean dataset, the
    Objective's question and hypotheses, and each Decision's reason. A Segment, model term or
    tree split is written from columns and levels, so it isn't listed whole. An empty one is
    left out, as it names nothing."""
    names = [str(profile["dataset"]) for profile in profiles]
    objective = inputs.run_file["objective"]
    names += [str(objective.get("question", "")),
              *[str(hypothesis["claim"]) for hypothesis in objective["hypotheses"]]]
    for artifact in links.artifacts.values():
        if isinstance(artifact.data, pd.DataFrame):
            for column in ("level", "class", "group"):
                if column in artifact.data.columns:
                    names += artifact.data[column].dropna().astype(str).tolist()
    names += reasons_of(inputs)
    return [name for name in dict.fromkeys(names) if name]
