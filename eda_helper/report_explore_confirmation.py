"""The *Confirmation part* of each Target's section in explore's Report: how many times it
was opened, the chosen models' scores there (drawn), their confusion matrices or error
distributions, the search's gain over the plain fit, their claims, the decision from the
stated costs checked there, and the found Segments scored again.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import intervals, page, report
from .report_figures import LONG_TABLE_ROWS, figure_drawn_from, table_or_collapsed_html
from .report_overview import Finding
from .report_results import OPENINGS_ID
from .report_statements import claims_html
from .artifacts import artifact_id_of
from .records import ArtifactData, Claim, StepInputs
from .report_claims import NumberClaim, measured
from .report_explore_curves import _cost_decision_html
from .report_explore_models import _chosen_models_of, _errors_figure, _score_details_html
from .report_explore_segments import (
    _gaps_chart, _segment_comparisons_html, _time_to_event_segments_html,
)
from .steps_explore_confirmation import SEARCH_GAIN
from .text import number_text
from .wording import count_of, joined_as_list, level_words
from .report_explore_shared import (
    CONFIRMATION, CONFIRMATION_PART, _View, _artifacts_from, _measure_words,
    _openings_count_of, _openings_sentence, _packet_pointer, _row_estimate_of, how_computed,
)
from .steps_explore_model_intervals import NETWORK, PREDICTION_INTERVALS, _interval_kind
from .text import percent_text
from .steps_explore_model_costs import CONFIRMATION_COST_CONFUSION, CONFIRMATION_COST_DECISION

# What a finding on the chosen model's Validation score says beside it.
# What a coverage row's Warning says where no confidence interval was measured.
# How many Segments that warn a folded coverage table's line names.
MOST_SEGMENTS_NAMED = 3
UNDECIDED = "Undecided: no confidence interval, for the reason the coverage column gives."
SELECTION_LIMITATION = ("Choosing the best of several models on the Validation part can make "
                        "its score there optimistic.")


# --- The Confirmation part --------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _ChosenScore:
    """The score of the model a Target's first view chose, by its leading measure with its
    interval: as a Principal finding (`finding`), its score on the Validation part, where it
    was chosen, with what the Confirmation part measured; and as the Headline of the
    Target's Confirmation part (`headline`), its score there."""

    finding: Finding
    headline: NumberClaim


def _chosen_score(links: report.ReportLinks, profile: dict[str, object],
                  views: list[_View]) -> _ChosenScore | None:
    """The score of the model the first view's leaderboard puts first (`_ChosenScore`);
    None where either part gives no such score."""
    target = str(profile["target"])
    view = views[0] if views else _View(label="", whose=target, yes_no=False)
    board = links.artifacts.get(artifact_id_of("table:leaderboard", target, view.label))
    scores = links.artifacts.get(artifact_id_of("table:confirmation-scores", target))
    if board is None or scores is None or board.data.empty:
        return None
    measure = view.leading_measure
    winner = str(board.data["model"].iloc[0])
    confirmation_rows = scores.data[(scores.data["model"].astype(str) == winner)
                                    & (scores.data["class"].astype(str) == view.label)]
    if confirmation_rows.empty:
        return None
    validation_estimate = _row_estimate_of(board.data.iloc[0].to_dict(), measure)
    confirmation_estimate = _row_estimate_of(confirmation_rows.iloc[0].to_dict(), measure)
    if validation_estimate is None or confirmation_estimate is None:
        return None
    unit = "" if view.yes_no else links.units.get(target, "")
    words = f"{_measure_words(measure)} of {winner} for {view.whose}"
    confirmation_check = measured(confirmation_estimate.number, confirmation_estimate.interval)
    finding = Finding(
        topic="model_selection", evidence=board.id, targets=(target,),
        what=f"{words} on the Validation part", number=validation_estimate.number,
        interval=validation_estimate.interval, unit=unit, level=links.level,
        pointer=_packet_pointer(board, winner), how_sure=confirmation_check,
        limitations=(SELECTION_LIMITATION,))
    headline = NumberClaim(
        what=f"{words} on the Confirmation part", number=confirmation_estimate.number,
        interval=confirmation_estimate.interval,
        unit=unit, level=links.level, pointer=_packet_pointer(scores, winner),
        how_sure=confirmation_check)
    return _ChosenScore(finding=finding, headline=headline)


def _confirmation_html(inputs: StepInputs, links: report.ReportLinks,
                       profile: dict[str, object], views: list[_View],
                       claims_by_table: dict[str, list[Claim]]) -> str:
    """How many times the Confirmation part was opened for the Target, the chosen models'
    scores there (drawn, with their confusion matrices or error distributions, and their
    claims), the decision from the stated costs checked there, and the found Segments scored
    again there; for a time-to-event Target, its Segments read again there."""
    target = str(profile["target"])
    shown = [_openings_html(links, target)]
    if profile["time_to_event"] is not None:
        shown.append(_time_to_event_segments_html(links, target, CONFIRMATION_PART))
        return "\n".join(shown)
    scores = links.artifacts.get(artifact_id_of("table:confirmation-scores", target))
    if scores is not None:
        shown += [_errors_figure(scores, view, links) for view in views]
        shown.append(table_or_collapsed_html(scores))
        chosen = _chosen_models_of(links, target, views)
        shown += _score_details_html(links, target, CONFIRMATION_PART, chosen, chosen)
    coverage = links.artifacts.get(artifact_id_of("table:confirmation-coverage", target))
    if coverage is not None:
        shown.append(_coverage_html(coverage, profile, links))
    gain = links.artifacts.get(artifact_id_of(SEARCH_GAIN, target))
    if gain is not None:
        shown.append(_search_gain_html(gain, links))
    claims = claims_by_table.get(scores.id, ()) if scores is not None else ()
    if claims:
        shown.append("<p>Each chosen model's score on the Confirmation part is exploratory "
                     "because the "
                     "run chose these models itself on the Validation part and only a "
                     "hypothesis the Objective declared before the run can be primary.</p>")
        shown.append(claims_html(claims, links))
    shown += _cost_decision_html(inputs, links, CONFIRMATION,
                                 artifact_id_of(CONFIRMATION_COST_DECISION, target))
    redrawn = links.artifacts.get(artifact_id_of(CONFIRMATION_COST_CONFUSION, target))
    if redrawn is not None:
        shown.append(table_or_collapsed_html(redrawn))
    for view in views:
        again = links.artifacts.get(artifact_id_of("table:segments-confirmation", target,
                                               view.label))
        if again is not None:
            shown.append(f"<p>{page.escaped_text(again.caption)}</p>")
            shown.append(figure_drawn_from(_gaps_chart(again, view, CONFIRMATION_PART, links),
                                           again, links))
            shown.append(_segment_comparisons_html([("Chosen model", again.id)],
                                                   claims_by_table, CONFIRMATION_PART, links))
    calibration = _artifacts_from(inputs, CONFIRMATION,
                                  artifact_id_of("table:confirmation-calibration", target))
    if calibration:
        shown.append(how_computed(calibration))
    return "\n".join(shown)


def _search_gain_html(gain: ArtifactData, links: report.ReportLinks) -> str:
    """How much better each view's winner, a search's candidate, scored than the best plain
    fit on the Confirmation part, with its paired interval, each end saying its own way as the
    gain does ("from 1.32 higher to 0.45 lower"); where that holds 0, that no
    difference was shown, never that the two do as well; where it lies wholly below 0, that
    the plain fit did better."""
    sentences = []
    for row in gain.data.to_dict("records"):
        measure = "median error" if row["measure"] == "median_error" else "AUC"
        better, worse = ("lower", "higher") if row["measure"] == "median_error" else (
            "higher", "lower")
        gain_said, low_said, high_said = (
            f"{number_text(abs(row[name]))} {better if row[name] >= 0 else worse}"
            for name in ("gain", "gain_low", "gain_high"))
        sentence = (f"On the Confirmation part, the winner, {row['winner']}, a candidate of "
                    f"the guided search, scored {gain_said} in "
                    f"{measure} than the best plain fit, {row['plain_fit']} "
                    f"({level_words(links.level, 'interval')} "
                    f"from {low_said} to {high_said}, by "
                    "the paired difference on the same Unit resamples).")
        if row["gain_low"] <= 0 <= row["gain_high"]:
            sentence += (" Its interval includes 0, so the search's gain wasn't confirmed: "
                         "no difference was shown between the two on the Confirmation part.")
        elif row["gain_high"] < 0:
            sentence += (" The whole interval is on the plain fit's side: the plain fit did "
                         "better on the Confirmation part than the search's winner.")
        sentences.append(page.escaped_text(sentence))
    return (f"<p>{' '.join(sentences)} {report.citation_chips([gain.id], links)} "
            f'(<span class="n">n = {number_text(gain.n)}</span> Confirmation rows).</p>')


def _openings_html(links: report.ReportLinks, target: str) -> str:
    """How many times the run opened the Confirmation part for `target`, from the runner's
    record."""
    count = _openings_count_of(links, target)
    if count is None:
        return "<p>The runner's record of the Confirmation part wasn't given.</p>"
    return (f"<p>{page.escaped_text(_openings_sentence(count, target))} Evidence: "
            f"{report.citation_chips([OPENINGS_ID], links)}</p>")


def _coverage_html(coverage: ArtifactData, profile: dict[str, object],
                   links: report.ReportLinks) -> str:
    """How often each model's prediction interval or set held the outcome on the
    Confirmation part. First what such an interval is and the coverage target it was
    calibrated to; then each model's coverage over all rows, and in each Segment, with each
    warning, each table under an id of its own beside the Target's anchor. A long Segment
    table is collapsed behind a line that opens it."""
    data = coverage.data
    kind = _interval_kind(str(profile["target_type"]))
    entry = ("conformal-prediction-intervals" if kind == "interval" else "prediction-sets",)
    note = (" A baseline gives every row the same chances, so where its calibrated "
            "threshold is reached by every class, its set holds every class and covers "
            "every outcome (100.0%)." if kind == "set" else " An interval whose calibrated "
            "lower end lies above its upper end is empty and holds no outcome.")
    holds = "range of outcomes" if kind == "interval" else "set of classes"
    target = percent_text(float(data["promised"].iloc[0]))
    unit = profile["unit_key"]
    resampled = ("each row its own Unit" if unit is None
                 else f"all rows of each sampled {unit} resampled together")
    intro = (f"<h4>Prediction {kind} coverage on the Confirmation part</h4>"
             f"<p>Each model's prediction {kind} is the {holds} a new row's outcome is "
             f"expected to fall in: a prediction {kind}, not a coefficient's confidence "
             f"interval. Its coverage target, which the coverage column calls the share "
             f"promised, is {target}: each {kind} was calibrated on the "
             f"Validation part to hold {target} of outcomes, which assumes outcomes on the "
             f"Validation part and on new rows are comparable.{note} Here each is checked "
             "on the Confirmation part: the share it held, with the "
             f"{intervals.level_text(links.level)} confidence interval around that share in "
             f"brackets ({resampled}). A warning marks a share whose whole confidence "
             "interval falls below the coverage target. Where there are too few distinct "
             "Units, or the Unit resamples give no spread, a share has no confidence "
             "interval: its coverage says which, and its warning is left undecided. Evidence: "
             f"{report.citation_chips([coverage.id], links)} "
             f"{report.available_guide_links(entry, links)}</p>"
             f"{_shared_ends_html(str(profile['target']), links)}")
    table = pd.DataFrame({
        "Model": data["model"], "Segment": data["segment"], "Rows": data["rows"],
        f"Prediction {kind} coverage": data["sentence"],
        "Warning": _coverage_warnings(data)})
    overall = data["segment"] == "All rows"
    anchor = f"{report.target_anchor_of(str(profile['target']))}-coverage"
    shown = [intro, f'<div class="table-scroll" id="{anchor}">'
                    f"{page.data_table(table[overall])}</div>"]
    by_segment = table[~overall]
    if not by_segment.empty:
        segments = (f'<div class="table-scroll" id="{anchor}-by-segment">'
                    f"{page.data_table(by_segment)}</div>")
        summary = f"Prediction {kind} coverage in each Segment"
        if len(by_segment) > LONG_TABLE_ROWS:
            segments = page.collapsed(
                f"{summary}: {_warned_text(by_segment['Warning'], by_segment['Segment'])}, "
                "open to read", segments)
        shown.append(segments)
    return "\n".join(shown)


def _shared_ends_html(target: str, links: report.ReportLinks) -> str:
    """For a skewed `target`, whose intervals are measured from two quantile regressions that
    its models share, that the coverage is therefore the same for each model; "" for any other,
    and where fewer than two models share them."""
    table = links.artifacts.get(artifact_id_of(PREDICTION_INTERVALS, target))
    if table is None or "quantile_ends" not in table.data:
        return ""
    models = table.data.loc[table.data["quantile_ends"].astype(bool), "model"].unique()
    sharing = [model for model in models if model != NETWORK]
    if len(sharing) < 2:
        return ""
    but = f", {NETWORK} aside," if NETWORK in models else ""
    text = (f"{target} is skewed, so an interval's two ends come from two quantile "
            "regressions, one for its low values and one for its high ones. Every model "
            f"here{but} shares those two, so its interval doesn't depend on its own "
            "predictions, and its coverage is the same as the others'. The shares below don't "
            "say which model is better.")
    return f"<p>{page.escaped_text(text)}</p>"


def _warned_text(warnings: pd.Series, segments: pd.Series) -> str:
    """How many coverage rows carry a warning in `warnings`, with which of the `segments`, one a
    row, where they are few, and apart from them how many are undecided, where nothing was
    measured."""
    undecided = int(warnings.eq(UNDECIDED).sum())
    is_warned = warnings.ne("") & warnings.ne(UNDECIDED)
    warned = int(is_warned.sum())
    text = (f"{number_text(warned)} of {count_of(len(warnings), 'row')} "
            f"{'carries' if warned == 1 else 'carry'} a warning")
    named = list(segments[is_warned].unique())
    if 0 < len(named) <= MOST_SEGMENTS_NAMED:
        text += f" ({joined_as_list(named)})"
    if undecided:
        text += f" and {number_text(undecided)} {'is' if undecided == 1 else 'are'} undecided"
    return text


def _coverage_warnings(data: pd.DataFrame) -> pd.Series:
    """Each coverage row's warning, or undecided where no confidence interval was
    measured."""
    warned = data["warning"].fillna("").astype(str)
    undecided = (warned == "") & (data["rows"] > 0) & ~np.isfinite(data["lower"].astype(float))
    return warned.mask(undecided, UNDECIDED)
