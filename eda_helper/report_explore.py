"""explore's Report, built in the Report's shell (`report.py`) from the results of explore's
steps and their Artifacts.

Its own sections, between the shell's Summary and its Lineage:

- **The Run plan**: its Proposals, its own and each leave-out citing the leakage audit's
  findings (`table:run-plan-leakage`), with any warning and the reason its Decision gave,
  and its tables (`table:run-plan`, `table:run-plan-groups`).
- **One section per Target**, after an index of them, each in this order:
  - *What explore read*: the Clean dataset, the Target's type, its Predictors (each linking
    its Lineage), the Unit key, the date and its years of history, the transforms prepare
    made, and the Target in the eligible Training parts (`profile:explore-<t>`,
    `table:target-by-part-<t>`).
  - *Distributions*, shown whole rather than as one average: each measure's
    quantiles, each category's rows at each level (drawn), each measure's distribution fits
    as read and after its transform, the box plots' five numbers per level, and the weekly
    control charts (drawn), with a sentence for each week outside its limits, and each
    `capability:` measure's capability beside its chart (`table:capability-...`).
  - *Predictors ranked by effect size*: the effect sizes (drawn), the ranking tables, and each
    Predictor opening to its claim: its tests, the assumptions checked and its interval; then
    the tests the Run file names.
  - *Associations*: the association matrix, the Target's Validation measurements for its
    Training blanket, and the shared number graph once per Clean dataset.
  - *Collinearity and pruning*, with each pruning Proposal.
  - *Models*: the Predictors each list reads, each model's misses on the Validation part
    against the baseline, full and pruned, drawn as dots by their spread (never one mean
    score), the scores, each model's confusion matrix (a Target of classes) or its error
    distribution (a number Target: the percentiles, and a histogram for each model chosen on
    the Validation part), the checks with their reasons and Proposals, and each fit's
    details.
  - *Model cards*: each fitted model's card in plain words (`model-card:<t>-<model>`), linking
    its JSON copy in the Data packet: its Predictors, each linking its Lineage, with their
    transforms, pooled levels and fills; its settings beside their defaults; its seed and
    sample; and its formula with every coefficient's interval, its rules (the shallow tree),
    or its permutation importances on a stated Validation sample.
  - *The search's path*, where the search ran: a table per stage of each option's Validation
    score for each stand-in model, its choice marked "(frozen)"; how many candidates entered
    each halving round and went on; the best Validation score so far by fits spent (drawn);
    the sentence on choosing the best of the candidates tried; and the past-budget warning.
  - *Segments*: for each view (the Target, or each class against the rest) the best overall
    model's misses in each Segment, drawn as dots with intervals; the best model per Segment;
    the Segments under the floors named as using the overall model.
  - *Leads*, in their fixed wording, each with the share of its gap the columns
    close and its data problems.
  - *The Confirmation part*: how many times it was opened, the chosen models' scores there
    (drawn), their confusion matrices or error distributions, their claims (each marked
    "Checked on Confirmation", never primary), and the found Segments scored again.

The shell adds the rest: the Summary with every claim, each Predictor's (and Target's) Lineage
from its Raw data columns, rows dropped and why, every Decision and sample, run times, the Test
ledger with each Run plan warning's reason, and the Methods appendix. The Report computes
nothing beyond what it shows: each graph is drawn from a step's Artifacts in the Data packet,
and its caption (`report.add_figure`) links the graph's own files, which the runner writes
beside the Report, then those Artifacts' files. What the Artifacts hold as numbers rather than
rows (the box plots' five numbers, the fits' measures, the calibration bands) is shown as
tables. A score on the Confirmation part says how many times the run opened that part, from
the runner's record, which no step can read.

This module assembles the Report: the Target index, each Target's section in order, and what
the shell is given. Each part is written by a module of its own, `report_explore_<group>`:
`opening` (the Summary's opening and the Run plan), `read`, `distributions` (with
`control_charts`), `grid` (the ranking and the associations), `pruning`, `models` (with
`features`), `cards`, `segments` (with the Leads), `confirmation` and `drift`; what several
share is in `report_explore_shared`.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from . import page, report
from .artifacts import artifact_id_of
from .charts_distributions import CSS as DISTRIBUTION_CSS
from .charts_findings import CSS as FINDINGS_CSS
from .charts_models import CSS as MODEL_CSS
from .lineage import add_lineage_entry, read_lineage
from .records import Claim, LineageEntry, StepInputs
from .report_explore_cards import _cards_html
from .report_explore_confirmation import _confirmation_html
from .report_explore_distributions import _distributions_html
from .report_explore_drift import _unusual_and_drift_sections
from .report_explore_features import _locations_html, _text_html
from .report_explore_grid import _associations_html, _ranked_html, _time_to_event_html
from .report_explore_models import _interaction_guide, _models_html, _search_path_html
from .report_explore_opening import _opening_html, _run_plan_html, _summary_claims_of
from .report_explore_pruning import _collinearity_html
from .report_explore_read import _read_html
from .report_explore_segments import _leads_html, _segments_html
from .report_explore_shared import (
    CLASS_TYPES, CONFIRMATION, MODELS, RUN_PLAN_STEP, YES_NO_TYPES, _View,
    _openings_count_of, _openings_sentence, _partners_of,
)
from .run_plan import BLANKET_SOURCE
from .segments import FIXED_SHARE, SEGMENT_TEST_METHOD
from .run_file import target_name
from .steps_explore import MODELS_PROFILE, _target_columns_of
from .steps_explore_grid import MISSINGNESS, MISSINGNESS_ENTRY
from .suite_tests import STANDARD_TESTS, TESTS


TITLE = "explore's Report"
# explore's steps, by their functions' names, whose results the Report reads.
STEP_TWO = "clean_dataset_and_objective"
SEGMENTS = "segments_and_leads"
# The two-way ANOVA has no row of the tests table; its guide entry, for the Test ledger.
TWO_WAY_ANOVA = ("two_way_anova", "two-way-anova")
# Each part of a Target's section, by its anchor's end and its heading, in order.
PARTS = (("read", "What explore read"), ("distributions", "Distributions"),
         ("ranked", "Predictors ranked by effect size"), ("associations", "Associations"),
         ("collinearity", "Collinearity and pruning"), ("models", "Models"),
         ("cards", "Model cards"), ("segments", "Segments"), ("leads", "Leads"),
         ("confirmation", "The Confirmation part"))
# The parts a Target's section shows only where its body holds something, each after the
# part it follows. The search's path follows the model cards, where the search ran, the text
# part's top terms follow the models, where a text column was read, and the time-to-event
# part follows the associations, for a time-to-event Target. Locations, after the models,
# have no body yet, so they aren't drawn. Process capability
# is drawn inside the distributions, beside each control chart.
LATER_PARTS = {"associations": (("time_to_event", "Time to event"),),
               "models": (("text", "Text"), ("locations", "Locations")),
               "cards": (("search", "The search's path"),)}
# What a time-to-event Target's Leads part says: its models give a risk, not a miss.
TIME_TO_EVENT_LEADS = ("<p>A Lead is a Segment where every model misses by more than overall. "
                       "A time-to-event Target's models rank how soon each Unit has the event "
                       "rather than missing by an amount, so the Target has no Leads: "
                       "its Segments say how long until the event happens in each.</p>")
# The Report's own CSS, after the shell's and the graphs'.
EXPLORE_CSS = """\
.part-index{font-size:14px} .part-index li{display:inline;margin-right:12px}
.lead{margin:10px 0;padding:8px 12px;background:var(--surface);\
border-left:4px solid var(--open-edge)}
.lead p{margin:4px 0}"""


def explore_report(inputs: StepInputs) -> report.ReportPage:
    """explore's Report, from the earlier steps' results in `inputs`: its HTML page and the
    graphs it drew, which the runner writes."""
    profiles = _profiles_of(inputs)
    lineage = _lineage_of(inputs, profiles)
    links = report.links_of(inputs, _linked_columns_of(inputs, profiles))
    if MODELS not in inputs.earlier:
        bodies = [
            (str(profile["target"]), _target_html(inputs, links, lineage, profile, {}, {}))
            for profile in profiles]
        return report.report_page(
            title=TITLE, inputs=inputs, links=links, lineage=lineage,
            sections=[("run-plan", "The Run plan", _run_plan_html(inputs, links)),
                      *report.target_sections(bodies)],
            method_entries=_method_entries(links), rows_dropped=[],
            data_names=_data_names(inputs, links, profiles),
            css=[*DISTRIBUTION_CSS, *FINDINGS_CSS, EXPLORE_CSS],
            opening="<p>EDA only. Findings use eligible Training rows.</p>")
    inputs = _with_openings_said(inputs, links)
    segment_claims = _claims_by_table(inputs.earlier[SEGMENTS].claims)
    confirmation_claims = _claims_by_table(inputs.earlier[CONFIRMATION].claims)
    bodies = [(str(profile["target"]), _target_html(inputs, links, lineage, profile,
                                                   segment_claims, confirmation_claims))
              for profile in profiles]
    sections = [("run-plan", "The Run plan", _run_plan_html(inputs, links)),
                *_unusual_and_drift_sections(profiles, links),
                *report.target_sections(bodies)]
    summary_claims, segment_links = _summary_claims_of(inputs, links)
    return report.report_page(
        title=TITLE, inputs=inputs, links=links, sections=sections, lineage=lineage,
        method_entries=_method_entries(links), rows_dropped=_rows_dropped(links, profiles),
        data_names=_data_names(inputs, links, profiles),
        css=[*DISTRIBUTION_CSS, *FINDINGS_CSS, *MODEL_CSS, EXPLORE_CSS],
        opening=_opening_html(inputs, links, profiles) + segment_links,
        summary_claims=summary_claims,
        ledger_context={SEGMENT_TEST_METHOD: ("Segment misses", FIXED_SHARE)})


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
    columns), its Predictors and the column each one's transform pairs it with, in the order
    first named."""
    columns = []
    for profile in profiles:
        target = _target_columns_of(str(profile["target"]), profile["time_to_event"])
        columns += [*target, *profile["predictors"], *_partners_of(profile)]
    for artifact in inputs.earlier[RUN_PLAN_STEP].artifacts:
        if artifact.id.startswith(f"{BLANKET_SOURCE}-"):
            columns.extend(artifact.data["selected_predictors"])
    if MODELS not in inputs.earlier:
        return list(dict.fromkeys(columns))
    for artifact in inputs.earlier[MODELS].artifacts:
        if artifact.id.startswith(f"{MODELS_PROFILE}-"):
            for feature in artifact.data.get("features", []):
                columns.extend(feature["names"])
            columns.extend(artifact.data.get("interaction_names", []))
    return [str(column) for column in dict.fromkeys(columns)]


def _lineage_of(inputs: StepInputs, profiles: list[dict[str, object]]) -> list[LineageEntry]:
    """The Lineage the page reads: each Clean dataset's own, as prepare wrote it (casts,
    Cleaning scripts, transforms and combinations), then this run's entries (top levels kept,
    pruning, levels pooled), in step order."""
    lineage: list[LineageEntry] = []
    if inputs.study_folder is not None:
        for dataset in dict.fromkeys(str(profile["dataset"]) for profile in profiles):
            for entry in read_lineage(inputs.study_folder / dataset)[0]:
                add_lineage_entry(lineage, entry)
    for step, result in inputs.earlier.items():
        if step != report.RUN_RECORD:
            for entry in result.lineage_entries:
                add_lineage_entry(lineage, entry)
    return lineage


def _part_heading(target: str, key: str, heading: str) -> str:
    """The heading of one part of a Target's section, at its own anchor."""
    return f'<h3 id="{report.target_anchor_of(target)}-{key}">{page.escaped_text(heading)}</h3>'


# --- A Target's section -----------------------------------------------------------------------


def _target_html(inputs: StepInputs, links: report.ReportLinks, lineage: list[LineageEntry],
                 profile: dict[str, object], segment_claims: dict[str, list[Claim]],
                 confirmation_claims: dict[str, list[Claim]]) -> str:
    """One Target's section: an index of its parts, then each part in PARTS' order."""
    target = str(profile["target"])
    bodies = {"read": _read_html(links, profile),
              "distributions": _distributions_html(inputs, links, profile),
              "ranked": _ranked_html(inputs, links, profile),
              "associations": _associations_html(links, target, profile["dataset"]),
              "time_to_event": _time_to_event_html(links, profile),
              "collinearity": _collinearity_html(inputs, links, target)}
    if MODELS in inputs.earlier:
        views = _views_of(links, profile)
        bodies.update({"models": _models_html(inputs, links, lineage, profile, views),
              "cards": _cards_html(inputs, links, profile),
              "search": _search_path_html(links, target),
              "text": _text_html(links, target),
              "locations": _locations_html(links, target),
              "segments": _segments_html(links, profile, views, segment_claims),
              "leads": _leads_html(links, profile, views),
              "confirmation": _confirmation_html(inputs, links, profile, views,
                                                   confirmation_claims)})
        if profile["time_to_event"] is not None:
            bodies["leads"] = TIME_TO_EVENT_LEADS
    parts = []
    for key, heading in PARTS:
        if key not in bodies:
            continue
        if key == "collinearity" and MODELS not in inputs.earlier:
            heading = "Collinearity"
        parts.append((key, heading))
        for later_key, later_heading in LATER_PARTS.get(key, ()):
            if bodies.get(later_key):
                parts.append((later_key, later_heading))
    index = "".join(f'<li><a href="#{report.target_anchor_of(target)}-{key}">'
                    f"{page.escaped_text(heading)}</a></li>" for key, heading in parts)
    shown = [f'<ul class="part-index">{index}</ul>']
    for key, heading in parts:
        shown += [_part_heading(target, key, heading), bodies[key]]
    return "\n".join(shown)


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
    for decision in inputs.run_file["decisions"].values():
        names.append(str(decision["reason"]))
    return [name for name in dict.fromkeys(names) if name]
