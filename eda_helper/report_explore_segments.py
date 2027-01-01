"""The *Segments* and *Leads* parts of each Target's section in explore's Report: for each
view the Validation Leaderboard winner's misses in each Segment (drawn, with intervals),
the best model per Segment, the Segments' comparisons, and the Leads in their fixed wording.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from . import intervals, page, report, segments_survival
from .report_figures import drawn_from, figure_drawn_from, table_or_collapsed_html
from .report_overview import Finding
from .report_statements import claim_html
from .artifacts import artifact_id_of
from .charts_distributions import Chart
from .charts_findings import segment_gaps_chart
from .records import ArtifactData, Claim
from .report_claims import HowSure, did_not_hold, held, measured, not_checked
from .report_explore_shared import (
    VALIDATION_PART, _View, _number_of, _packet_pointer, _row_estimate_of,
)
from .segments import (BEST_MODELS_PREFIX, FIXED_SHARE, FLOOR_ROWS, FLOOR_UNITS,
                       UNUSUAL_SEGMENT, found_note_of, reading_lines_of)
from .steps_explore import MODELS_PROFILE, SEGMENTS_PROFILE
from .steps_explore_segments import (INTERACTION_SEGMENTS, SEGMENT_MODEL_LIMIT,
                                     TIME_TO_EVENT_SEGMENTS)
from .text import number_text
from .wording import count_of, joined_as_list, shown_lead_sentence


# The measures a Segment's or a model's misses are drawn by: a number Target's
# 90th-percentile and median miss, or a yes/no view's AUC and calibration.
NUMBER_MEASURES = ["p90_error", "median_error"]
# An interaction Lead's interval nearly reaches 0 where its low end is under this share of the
# decrease itself.
NEARLY_ZERO_SHARE = 0.1
YES_NO_MEASURES = ["auc", "calibration"]
# Why a Lead isn't checked on the Confirmation part, and the warning beside it, as a finding
# says them.
LEAD_NOT_CHECKED = ("a Lead is found by searching the Validation rows for large misses, and "
                    "the Confirmation part didn't score its Segment again")
LEAD_WARNING = ("A Lead is a place to look. When the run checks many Segments, a Segment's "
                "90th-percentile error on the Validation rows can look unusually large by "
                "chance.")
# The Statistics guide's entries this part links.
SEGMENT_ENTRIES = ("segment-error-measures", "tree-on-errors-and-scan", "segment-clusters",
                   "unit-resampled-interval", "benjamini-hochberg")


def _segments_html(links: report.ReportLinks, profile: dict[str, object], views: list[_View],
                   claims_by_table: dict[str, list[Claim]]) -> str:
    """For each view, the Leaderboard winner's misses in each Segment of the Validation rows,
    drawn as dots with intervals, the best model in each Segment, and the Segments under the
    floors, named as using the overall model; for a time-to-event Target, how long until the
    event in each Segment (`_time_to_event_segments_html`)."""
    target = str(profile["target"])
    if profile["time_to_event"] is not None:
        return _time_to_event_segments_html(links, target, VALIDATION_PART)
    shown = ["<p>Segments are groups of Validation rows: one for each value of a Grouping "
             "column and month (naive), those a tree and a scan find where large misses "
             "gather, and groups of rows with similar Predictor values, "
             "found without the Target, which describe the data but are never ranked. A "
             "Segment is ranked, and gets its own best model, only with at least "
             f"{number_text(FLOOR_ROWS)} Validation rows and {number_text(FLOOR_UNITS)} "
             "Units. "
             f"{report.guide_links(SEGMENT_ENTRIES, links)}</p>"]
    roles = links.artifacts.get(artifact_id_of(SEGMENTS_PROFILE, target))
    if roles is not None and roles.data.get("period_columns"):
        shown.append("<p>Each level of a selected Period column is a separate Segment. "
                     "The level named <code>outside</code> holds rows the saved Period "
                     "set left without an assigned Period.</p>")
    if any(artifact_id_of(INTERACTION_SEGMENTS, target, view.label) in links.artifacts
           for view in views):
        shown.append("<p>The tree and scan read the best kept model with interactions "
                     "to find where its large misses gather.</p>")
    else:
        shown.append("<p>The tree and scan use large misses from the model chosen "
                     "best overall on Validation.</p>")
    for view in views:
        if view.label:
            shown.append(f"<h4>{page.escaped_text(view.whose)}, against the rest</h4>")
        best = links.artifacts.get(artifact_id_of(BEST_MODELS_PREFIX, target, view.label))
        if best is None:
            shown.append("<p>No Segment was formed for this view.</p>")
            continue
        winner, table = _winner_table_of(links, target, view)
        shown.append(f"<p>The graph shows the misses of {page.escaped_text(winner)}, "
                     "first on the Validation Leaderboard. Segment tables give each row "
                     "equal weight, including in the overall row. This unweighted comparison "
                     "can choose a different overall model when the Split uses weights.</p>")
        shown.append(figure_drawn_from(_gaps_chart(table, view, VALIDATION_PART, links), table,
                                       links))
        shown += [f"<p>{page.escaped_text(line)}</p>" for line in reading_lines_of(table.data)]
        shown.append(_best_models_html(best, _overall_best_of(best), links))
        shown.append(_segment_evidence_html(links, target, view, claims_by_table))
    return "\n".join(shown)


def _time_to_event_segments_html(links: report.ReportLinks, target: str, part: str) -> str:
    """A time-to-event Target's Segments of the `part` part's rows ("Validation" or
    "Confirmation"), one for each level of a Grouping column, each read by how long until its
    event happens: the table, then each Segment's sentence
    (`segments_survival.report_lines_of`), which the table's file in the Data packet holds
    beside each row."""
    table = links.artifacts[artifact_id_of(TIME_TO_EVENT_SEGMENTS, target, part.lower())]
    figures = table.data.drop(columns=[segments_survival.EVENT, segments_survival.READING])
    shown = [f"<p>Segments are groups of {part} rows, one for each level of a Grouping "
             "column (naive), and one of every row (overall). A time-to-event Target's "
             "Segments are read by how long until the event happens in each, with its "
             f"censored Units counted until the data's end, not by a model's misses. "
             f"{report.guide_links(('kaplan-meier', 'rmst'), links)}</p>",
             table_or_collapsed_html(replace(table, data=figures))]
    shown += [f"<p>{page.escaped_text(line)}</p>"
              for line in segments_survival.report_lines_of(table.data)]
    return "\n".join(shown)


def _segment_models_of(links: report.ReportLinks, target: str, view: _View) -> list[str]:
    """The saved models with Segment tables for this view, in Validation rank order."""
    profile = links.artifacts[artifact_id_of(SEGMENTS_PROFILE, target)].data
    return profile["compared_models"][view.label]


def _winner_table_of(links: report.ReportLinks, target: str, view: _View
                     ) -> tuple[str, ArtifactData]:
    """The Validation Leaderboard winner and its Segment table, used for a Lead's errors."""
    winner = _segment_models_of(links, target, view)[0]
    return winner, links.artifacts[artifact_id_of("table:segments", target, view.label, winner)]


def _overall_best_of(best: ArtifactData) -> str:
    """The model the unweighted Segment comparison chose overall."""
    table = best.data
    return str(table.loc[table["segment"] == "overall", "best_model"].iloc[0])


def _gaps_chart(table: ArtifactData, view: _View, part: str, links: report.ReportLinks
                ) -> Chart:
    """A Segment table's gaps drawn as dots with intervals, by the view's two measures, its
    rows those of the `part` part ("Validation" or "Confirmation"). Give the reference
    scores inline. The graph's linked CSV contains the scores and details of every Segment."""
    measures = NUMBER_MEASURES
    if view.yes_no:
        measures = YES_NO_MEASURES
    return segment_gaps_chart(table.data, measures, view.whose,
                              table.id.replace("table:", "graph:", 1), part=part,
                              drawn_for=drawn_from(links, table.id),
                              reference_preview=True)


def _best_models_html(best: ArtifactData, overall: str, links: report.ReportLinks) -> str:
    """The best model in each ranked Segment, and the Segments under the floors (or grouped by
    similar Predictor values) named as using the overall model."""
    table = best.data
    segments = table[table["segment"] != "overall"]
    unranked = segments.loc[~segments["ranked"], "segment"].astype(str).tolist()
    shown = (f"<p>Of {count_of(len(segments), 'Segment')}, "
             f"{number_text(int(segments['ranked'].sum()))} are ranked and each has its own "
             f"best model. The other {number_text(len(unranked))}, either too small to rank "
             "or grouped only by "
             f"similar Predictor values, use the overall model, "
             f"{page.escaped_text(overall)}.</p>")
    if unranked:
        items = "".join(f"<li>{page.escaped_text(name)}</li>" for name in unranked)
        shown += page.collapsed(f"The {count_of(len(unranked), 'Segment')} using the overall "
                                f"model {overall}: open to read", f"<ul>{items}</ul>")
    ranked = table.loc[table["ranked"] | table["segment"].eq("overall")]
    kept = ["segment", "best_model"]
    if ranked["note"].fillna("").ne("").any():
        kept.append("note")
    caption = (f"{best.caption} This table shows the overall model and the ranked Segments. "
               "The linked CSV gives the outcome for every Segment.")
    best_shown = replace(best, data=ranked[kept], caption=caption)
    return f"{shown}{table_or_collapsed_html(best_shown)}"


def _segment_evidence_html(links: report.ReportLinks, target: str, view: _View,
                           claims_by_table: dict[str, list[Claim]]) -> str:
    """Each compared model's Segment table and the claims about its tested found Segments:
    the models the Segments step wrote a table for, as its profile lists them."""
    models = _segment_models_of(links, target, view)
    ids = [artifact_id_of("table:segments", target, view.label, model) for model in models]
    shown = (f"<p>Segment tables for {page.escaped_text(view.whose)} cover the first "
             f"{number_text(SEGMENT_MODEL_LIMIT)} models on the Validation Leaderboard, "
             "or all ranked models if fewer. In rank order they are "
             f"{page.escaped_text(joined_as_list(models))}. "
             f"{report.citation_chips(ids, links)}</p>")
    tables = list(zip(models, ids, strict=True))
    shown += _unusual_segment_comparison(links, ids)
    return shown + _segment_comparisons_html(tables, claims_by_table, VALIDATION_PART, links)


def _unusual_segment_comparison(links: report.ReportLinks, ids: list[str]) -> str:
    """Say whether each model's observed large misses gather in the marked Segment."""
    gaps = []
    for artifact_id in ids:
        artifact = links.artifacts[artifact_id]
        selected = artifact.data.loc[artifact.data["segment"].eq(UNUSUAL_SEGMENT)]
        if selected.empty:
            continue
        overall = artifact.data.loc[artifact.data["segment"].eq("overall"), "large_miss_share"]
        gaps.append(100 * (selected["large_miss_share"].iloc[0] - overall.iloc[0]))
    if not gaps:
        return ""
    more = sum(gap > 0 for gap in gaps)
    gap = f"{number_text(min(gaps))} to {number_text(max(gaps))}"
    if min(gaps) == max(gaps):
        gap = number_text(gaps[0])
    return (f"<p>The share of large misses was higher in unusual rows than on Validation "
            f"overall for {number_text(more)} of {count_of(len(gaps), 'model')} with "
            "Segment tables. "
            f"Subtracting the overall share gave {gap} percentage points. A large miss "
            "exceeds the model’s 90th-percentile Validation miss. These are observed "
            "differences, which can be noisy when few unusual rows are scored.</p>")


def _segment_comparisons_html(tables: list[tuple[str, str]],
                              claims_by_table: dict[str, list[Claim]], part: str,
                              links: report.ReportLinks) -> str:
    """Put the common test context above each model's list of ledger-linked Claims."""
    groups = []
    seen = set()
    for model, table_id in tables:
        claims = [claim for claim in claims_by_table.get(table_id, ()) if id(claim) not in seen]
        if claims:
            groups.append(_segment_group_html(model, table_id, claims, links))
            seen.update(map(id, claims))
    if not groups:
        return ""
    guides = report.guide_links(("segment-error-measures", "benjamini-hochberg"), links)
    context = ("<p>For each model, the overall share of large misses uses all rows on this "
               "part, including the Segment. The test asks whether the Segment's share "
               "is higher. The estimate and interval show the Segment share minus the "
               "overall share. For a yes/no Target, the share that the model's own chances "
               "expect is first taken off each of those two shares. "
               f"{FIXED_SHARE} {found_note_of(part)} {guides}</p>")
    return page.collapsed(f"Tests of found Segments on the {part} part",
                          context + "".join(groups))


def _segment_group_html(model: str, table_id: str, claims: list[Claim],
                        links: report.ReportLinks) -> str:
    """One model's Segment comparisons, with a single Citation to their shared table."""
    items = []
    for claim in claims:
        entry = links.ledger[claim.ledger_id]
        segment = entry.note.removesuffix(f". {FIXED_SHARE}")
        items.append(claim_html(claim, links, group_label=segment))
    citation = report.citation_chips([table_id], links)
    return f"<h5>{page.escaped_text(model)}</h5><p>{citation}</p><ul>{''.join(items)}</ul>"


def _leads_html(links: report.ReportLinks, profile: dict[str, object],
                views: list[_View]) -> str:
    """Each view's Leads in their fixed wording (`wording`'s sentences), each with
    its Segment's rows and Units, the share of its gap the columns close, and its data
    problems; a sentence saying so where a view has none."""
    target = str(profile["target"])
    shown = ["<p>A Lead is a place for qualitative research, not a finding. "
             "A shared gap gives a Lead when every model with a Segment table misses by "
             "measurably more in the Segment than overall. For a yes/no Target, it must also "
             "be more than the model's own chances would give. "
             "Its sentence names each check it "
             "didn't pass. Beside it: the share of its gap that boosted trees on the "
             "Predictors close (a share of 0.5 or more means a column checked may explain it; "
             "1 is the whole gap; below 0, their predictions miss by more than the Segment's "
             "median miss alone, read as none of it closed) and any data problem found "
             "there. "
             f"{report.guide_links(('leads',), links)}</p>"]
    for view in views:
        leads = links.artifacts.get(artifact_id_of("table:leads", target, view.label))
        interaction = _interaction_leads_html(links, target, view.label)
        if interaction and view.label:
            shown.append(f"<h4>{page.escaped_text(view.whose)}, against the rest</h4>")
        shown += interaction
        models = _segment_models_of(links, target, view)
        whose = page.escaped_text(view.whose)
        names = page.escaped_text(joined_as_list(models))
        if len(models) < 2:
            shown.append(f"<p>For {whose}, only {names} has a Segment table. "
                         "A shared gap needs at least two models.</p>")
            continue
        shown.append(f"<p>For {whose}, the models selected to check for a shared gap are "
                     f"{names}, in Validation Leaderboard order.</p>")
        if leads is None:
            shown.append("<p>At least one selected model lacks Confirmation predictions. "
                         "The run could not check whether a shared gap persisted, so there "
                         "is no Leads table.</p>")
            continue
        if len(leads.data) == 0:
            opening = "" if interaction else f"No Lead for {whose}. "
            shown.append(f"<p>{opening}No Segment checked showed a measurable shared gap. "
                         f"{report.citation_chips([leads.id], links)}</p>")
            continue
        shown.append("<p>The errors below are for the first model on that Leaderboard.</p>")
        _, table = _winner_table_of(links, target, view)
        shown += [_lead_html(row, table.data, leads, links)
                  for row in leads.data.to_dict("records")]
    return "\n".join(shown)


def _lead_findings(links: report.ReportLinks, profile: dict[str, object],
                   views: list[_View]) -> list[Finding]:
    """Each view's first Lead, the first row of its Leads table, as a Principal finding: the
    90th-percentile miss of the Validation Leaderboard winner in its Segment, with its
    interval, from that model's Segment table, and what Confirmation gave where it scored the
    Segment again (`_lead_how_sure`). A view with no Lead, or no such miss (a yes/no view's
    models give chances), gives none."""
    target = str(profile["target"])
    found = []
    for view in views:
        leads = links.artifacts.get(artifact_id_of("table:leads", target, view.label))
        if leads is None or len(leads.data) == 0:
            continue
        model, table = _winner_table_of(links, target, view)
        segment = str(leads.data["segment"].iloc[0])
        rows = table.data[table.data["segment"] == segment].to_dict("records")
        stated = _row_estimate_of(rows[0], "p90_error") if rows else None
        if stated is None:
            continue
        found.append(Finding(
            topic="segments_and_leads", evidence=leads.id, targets=(target,),
            what=(f"90th-percentile miss of {model} for {view.whose} at {segment} "
                  f"({_which_lead(len(leads.data))}), where each model with a Segment "
                  "table misses by more than it does on all the Validation rows"),
            number=stated.number, interval=stated.interval, unit=links.units.get(target, ""),
            level=links.level, pointer=_packet_pointer(table, segment),
            how_sure=_lead_how_sure(links, target, view, segment), warnings=(LEAD_WARNING,)))
    return found


def _which_lead(count: int) -> str:
    """Which of a view's `count` Leads a finding states."""
    if count == 1:
        return "the one Lead the Leads part lists for it"
    return f"the first of the {count_of(count, 'Lead')} the Leads part lists for it"


def _lead_how_sure(links: report.ReportLinks, target: str, view: _View, segment: str
                   ) -> HowSure:
    """What the Confirmation part gave for the Lead's `segment`, scored again there with the
    Validation Leaderboard winner, against that part's overall 90th-percentile miss, so it says
    what the check gave rather than "Not checked" where there was a check. It is
    consistent where the Segment's interval lies wholly above the overall miss, different where
    it lies wholly below, and measured where it holds the overall miss, which shows no
    direction. Not checked where the Confirmation part didn't score the Segment, or its miss
    there has no interval."""
    again = links.artifacts.get(artifact_id_of("table:segments-confirmation", target,
                                               view.label))
    if again is None:
        return not_checked(LEAD_NOT_CHECKED)
    rows = again.data[again.data["segment"] == segment].to_dict("records")
    overall = again.data.loc[again.data["segment"] == "overall", "p90_error"]
    stated = _row_estimate_of(rows[0], "p90_error") if rows else None
    if stated is None or overall.empty:
        return not_checked(LEAD_NOT_CHECKED)
    low, high = stated.interval
    every_row = float(overall.iloc[0])
    if low > every_row:
        return held(stated.number, stated.interval, overall=every_row)
    if high < every_row:
        return did_not_hold(stated.number, stated.interval, overall=every_row)
    return measured(stated.number, stated.interval)


def _interaction_leads_html(links: report.ReportLinks, target: str, label: str) -> list[str]:
    """Read the Segment comparison and flag the interaction as a Lead when supported."""
    artifact_id = artifact_id_of(INTERACTION_SEGMENTS, target, label)
    compared = links.artifacts.get(artifact_id)
    if compared is None:
        return []
    certificate = report.citation_chips([artifact_id], links)
    found = compared.data.loc[compared.data["interaction_lead"]]
    searched = int((compared.data["segment"] != "overall").sum())
    units = links.units.get(target, "")
    unit = f" {page.escaped_text(units)}" if units else ""
    shown = [f"<p>Interaction Leads use a separate check. "
             f"{page.escaped_text(compared.caption)} "
             f"{certificate}</p>"]
    if not found.empty:
        profile = links.artifacts[artifact_id_of(MODELS_PROFILE, target)]
        names = profile.data["interaction_names"]
        anchor = artifact_id_of("interaction-lineage", target)
        linked = joined_as_list([report.predictor_link(name) for name in names])
        shown.append(f'<p id="{page.escaped_text(anchor)}">The interaction Predictors in this '
                     f"comparison were {linked}. Follow a name to its Lineage.</p>")
    for row in found.to_dict("records"):
        segment = page.escaped_text(row["segment"])
        names = page.escaped_text(row["interaction_predictors"])
        features = f"the interaction features for {names}"
        if row.get("interaction_groups", 1) > 1:
            features = f"the interaction features for {names} together"
        nearly = ""
        if row["interaction_gain_low"] < NEARLY_ZERO_SHARE * row["interaction_gain"]:
            nearly = " That interval nearly reaches 0, so there may be almost no decrease."
        shown.append(f"<p>Lead for {segment}. This Segment's misses were smaller when the "
                     f"model included {features}. "
                     f"The median miss went from "
                     f"{number_text(row['median_error_without_interactions'])}{unit} to "
                     f"{number_text(row['median_error_with_interactions'])}{unit} on the same "
                     "Validation rows, a decrease of "
                     f"{number_text(row['interaction_gain'])}{unit} "
                     f"({intervals.level_text(links.level)} paired Unit interval "
                     f"{number_text(row['interaction_gain_low'])} to "
                     f"{number_text(row['interaction_gain_high'])}{unit}).{nearly} "
                     f"It was picked from {count_of(searched, 'Segment')}, so expect less of a "
                     "decrease on new rows. "
                     f"Check how {page.link_html(f'#{anchor}', 'those Predictors')} vary "
                     "together in this Segment. "
                     f"{certificate}</p>")
    return shown


def _lead_html(row: dict[str, object], segments: pd.DataFrame, leads: ArtifactData,
               links: report.ReportLinks) -> str:
    """One Lead: its sentence (`wording.shown_lead_sentence`), its Segment's rows and Units,
    the share of its gap the columns close, and its data problems."""
    matched = segments[segments["segment"] == row["segment"]]
    size = ""
    if len(matched) > 0:
        size = (f'<span class="n">n = {number_text(int(matched["rows"].iloc[0]))}</span> '
                "Validation rows, "
                f"from {count_of(int(matched['units'].iloc[0]), 'Unit')}. ")
    problems = "The data checks found no problem here."
    if isinstance(row["data_problems"], str) and row["data_problems"].strip():
        problems = f"Data problems: {page.escaped_text(str(row['data_problems']))}"
    closed = _number_of(row["gap_closed_by_columns"])
    if float(row["gap_closed_by_columns"]) < 0:
        closed += ", below 0, so none of it"
    sentence = page.escaped_text(shown_lead_sentence(str(row["sentence"])))
    return (f'<div class="lead numbers"><p>{sentence}</p>'
            f"<p>{size}Share of the gap the columns close: {closed}. {problems} Evidence: "
            f"{report.citation_chips([leads.id], links)}</p></div>")
