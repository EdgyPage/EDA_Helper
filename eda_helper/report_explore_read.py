"""The *What explore read* part of each Target's section in explore's Report: the Clean
dataset, the Target's type, its Predictors, the Unit key, the date and its years of history,
the transforms prepare made and the top levels its Decisions kept.
"""

from __future__ import annotations

from . import page, report
from .report_figures import artifact_table_html
from .artifacts import artifact_id_of
from .report_explore_shared import TYPE_WORDS
from .text import duration_text, number_text
from .wording import count_of, joined_as_list


def _read_html(links: report.ReportLinks, profile: dict[str, object]) -> str:
    """What explore read for the Target: its Clean dataset and parts, its Predictors, its
    Unit key and date, the transforms prepare made, and the Target on eligible Training
    rows."""
    target = str(profile["target"])
    parts = profile["rows_by_part"]
    eligible = profile.get("eligible_training")
    eligibility = "This run did not record how many of these rows were eligible for EDA."
    if eligible is not None:
        eligibility = f"Of these, {number_text(eligible)} are eligible for EDA."
    unit = "It has no Unit key, so each row is its own Unit in every interval."
    if profile["unit_key"] is not None:
        unit = (f"Its Unit key is <code>{page.escaped_text(str(profile['unit_key']))}</code>: "
                "every interval resamples whole Units.")
        if "linked_columns" in profile:
            unit = (f"Its Unit key is "
                    f"<code>{page.escaped_text(str(profile['unit_key']))}</code>: an interval "
                    "made by resampling draws whole Units. Units that read the same row of "
                    "another dataset are still drawn apart. Any other interval names its "
                    "method.")
    dated = "It has no date, so no control chart is drawn."
    if profile["date_column"] is not None:
        dated = (f"Its date is <code>{page.escaped_text(str(profile['date_column']))}</code>, "
                 f"over {duration_text(float(profile['years_of_history']), 'year')} of "
                 "history.")
    predictors = ", ".join(report.predictor_link(str(name)) for name in profile["predictors"])
    event = profile["time_to_event"]
    if event is None:
        linked = report.predictor_link(target)
    else:
        linked = joined_as_list([f"{role} {report.predictor_link(column)}"
                                 for role, column in event.items()])
    shown = [f"<p>{linked}, "
             f"{TYPE_WORDS.get(str(profile['target_type']), str(profile['target_type']))} "
             f"Target, read from the Clean dataset "
             f"{page.escaped_text(str(profile['dataset']))}: its Training part "
             f"({number_text(parts['training'])} rows). "
             f"{eligibility} {unit} {dated}</p>",
             f"<p>Its Predictors, each linking its Lineage: {predictors}.</p>",
             _transforms_html(profile)]
    selected = list(profile.get("derived_sets", []))
    if "linked_columns" in profile:
        # The read step names the one it made last.
        shown.append(f"<p>This run made the Derived set {page.escaped_text(selected.pop())}, "
                     "which holds the columns it read from other datasets.</p>")
    if selected:
        names = joined_as_list(selected)
        shown.append(f"<p>Selected Derived sets include {page.escaped_text(names)}.</p>")
    shown += _top_levels_html(profile)
    by_part = links.artifacts.get(artifact_id_of("table:target-by-part", target))
    if by_part is not None:
        shown.append(artifact_table_html(by_part))
    return "\n".join(shown)


def _eligible_html(profile: dict[str, object]) -> str:
    """How many eligible Training rows EDA read for the profile's Target, or that the run
    did not record it: the *What explore read* part's How we know."""
    target = page.escaped_text(str(profile["target"]))
    eligible = profile.get("eligible_training")
    if eligible is None:
        return ("<p>This run did not record how many Training rows were eligible for "
                f"{target}.</p>")
    return (f"<p>EDA for {target} used {count_of(eligible, 'eligible Training row')}: "
            "the Training rows Prepare's check didn't leave out.</p>")


def _transforms_html(profile: dict[str, object]) -> str:
    """The Target and each Predictor with a transform partner, the column prepare's
    transform made from it or the one it was made from, each pair once."""
    pairs = []
    for column in [profile["target"], *profile["predictors"]]:
        partner = profile["transforms"].get(column)
        if partner is not None and (partner, column) not in pairs:
            pairs.append((column, partner))
    if not pairs:
        return "<p>prepare made no transform of these columns.</p>"
    shown = "; ".join(f"{report.predictor_link(str(column))} and "
                      f"{report.predictor_link(str(partner))}" for column, partner in pairs)
    return ("<p>prepare transformed some columns, and explore reads both the column as read "
            "and its transformed partner; Distributions shows each pair side by side. explore "
            f"proposes no transform of its own. The pairs: {shown}.</p>")


def _top_levels_html(profile: dict[str, object]) -> list[str]:
    """The Predictors read with only the top levels a Decision kept, the rest as one."""
    shown = []
    for column, levels in profile["top_levels"].items():
        shown.append(f"<p>{report.predictor_link(str(column))} is read with its top levels "
                     f"({page.escaped_text(', '.join(str(level) for level in levels))}) and "
                     "every other level as one, as prepare's top_levels Decision kept.</p>")
    return shown
