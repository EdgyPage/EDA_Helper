"""The Types form, the transforms and the Split in prepare's Report.
"""

from __future__ import annotations

from dataclasses import replace

from . import page, report
from .report_figures import artifact_table_html
from .report_results import decision_of
from .report_statements import proposal_html
from .column_types import sampled_columns_sentence
from .lineage import GOING_AHEAD
from .records import Proposal, StepInputs
from .report_prepare_distributions import SKEW_ENTRY
from .report_prepare_shared import _profiles, _result
from .steps_prepare import (
    COLUMN_SUMMARY_ID, COMBINATIONS_ID, CONFIRMED_TYPES_FORM_ID, CONFIRMATION_SENTENCE_KEY,
    DATA_QUALITY_ID, DATE_COLUMNS_ID, DUPLICATES_ID, LEFT_OUT_COLUMN, POWER_TRANSFORMS_ID,
    SPLIT_CHECKS_ID, SPLIT_COVERAGE_ID, SPLIT_MERGES_ID, SPLIT_PROPOSAL_ID, TYPES_FORM_ID,
)
from .suite_transforms import transform_row
from .wording import count_of


# The Statistics guide's entries on the Split, and on reading a number column's skew.
SPLIT_ENTRIES = ("the-split", "standardized-mean-difference", "ks-statistic",
                 "stratum-weights")


# A table of the Split with more rows than this is shown collapsed.
LONG_TABLE_ROWS = 30


def _types_form_html(links: report.ReportLinks) -> str:
    """The Types form, whole: one row per column, made to be pasted into Copilot in place of
    data rows, with a sentence naming each column of which only the first rows were
    checked."""
    form = links.artifacts.get(CONFIRMED_TYPES_FORM_ID, links.artifacts[TYPES_FORM_ID])
    preview = ""
    if "will get" in form.data:
        type_used = "proposed type"
        if COLUMN_SUMMARY_ID in links.artifacts:
            type_used = "confirmed type"
        preview = (
            f"<p><strong>Will get</strong> previews the features for the {type_used}. "
            "Explore checks which features apply after the Split. Features marked on are "
            "offered by default where eligible. For example, a number's missing indicator "
            "needs enough missing values in Training. A check can propose other features "
            "for your Decision. Request features marked when named in "
            "<code>columns.features</code> in your Explore Run file.</p>"
        )
        if form.id == CONFIRMED_TYPES_FORM_ID:
            preview += ("<p>The parsing figures and examples still describe the proposed "
                        "type. The feature preview follows the confirmed type.</p>")
    return ("<p>The Types form describes each column in one row: its proposed type, how much "
            "of it read as that type, its missing markers, its distinct values and up to five "
            "of its values. It holds no whole row of the data, so you can paste it into "
            f"Copilot to describe the data without pasting the data.{_sampled_sentence(links)}"
            f"</p>{preview}{artifact_table_html(form)}")


def _sampled_sentence(links: report.ReportLinks) -> str:
    """The Types form's sentence naming the columns of which only the first rows were
    checked, after a space; empty where every column's every row was checked."""
    columns = [str(profile["column"]) for profile in _profiles(links)
               if int(profile["rows_checked"]) < int(profile["rows"])]
    if len(columns) == 0:
        return ""
    return f" {page.escaped_text(sampled_columns_sentence(columns))}"


def _transforms_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each transform's table and each transform Proposal, with the Statistics guide's entry
    for each kind of transform proposed."""
    proposals = _result(inputs, "transform_proposals").proposals
    if not proposals:
        return ("<p>No transform was proposed: no number column was skewed, and no date or "
                "combination was offered.</p>")
    entries = [SKEW_ENTRY]
    for proposal in proposals:
        entries.append(transform_row(str(proposal.change["transform"])).guide_entry)
    guide = ", ".join(report.guide_link(entry, links) for entry in dict.fromkeys(entries))
    shown = ["<p>Each transform makes a new column and keeps the column it was made from. It "
             "reads only the columns it is made from, never a Target. "
             f'<span class="method">The Statistics guide explains each: {guide}</span>.</p>']
    for artifact_id in (POWER_TRANSFORMS_ID, DATE_COLUMNS_ID, COMBINATIONS_ID):
        if artifact_id in links.artifacts:
            shown.append(artifact_table_html(links.artifacts[artifact_id]))
    for proposal in proposals:
        shown.append(proposal_html(
            proposal, decision_of(proposal.id, inputs), links))
    return "\n".join(shown)


def _split_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The Split: what its Confirmation score will mean, its Proposal (each part's rows, the
    rows its buffers and held-out Units cost, and its Decision), the warning on the duplicate
    rows the Clean dataset kept, each part's rows and Units by stratum, how alike the parts
    are, and the strata merged."""
    (proposal,) = [proposal for proposal in _result(inputs, "split_proposal").proposals
                   if proposal.id == SPLIT_PROPOSAL_ID]
    guide = ", ".join(report.guide_link(entry, links) for entry in SPLIT_ENTRIES)
    shown = ["<p>What a score on the Confirmation part will mean, once an Analysis run fits "
             "models:</p>"
             f'<p class="confirmation-sentence">'
             f"{page.escaped_text(str(proposal.change[CONFIRMATION_SENTENCE_KEY]))}</p>",
             "<p>The Split divides the Clean dataset into the Training part models are fitted "
             "on, the Validation part they are judged on, and the Confirmation part, opened "
             "once at the end of an Analysis run to check what the other two found. It is "
             "drawn once, before any Target is read, so every Analysis run reads the same "
             f"parts. Rows marked in {LEFT_OUT_COLUMN} keep their part, but no model is fitted "
             "or scored on them: a buffer row sits right beside a held-out span, so a model "
             "isn't scored on days next to the ones it learned from, and a held-out Unit's "
             "rows are kept out of the parts its Unit isn't in. "
             f'<span class="method">The Statistics guide explains it: {guide}</span>.</p>',
             proposal_html(_without_the_sentence(proposal),
                           decision_of(proposal.id, inputs), links),
             _kept_duplicates_html(inputs, links)]
    for artifact_id in (SPLIT_COVERAGE_ID, SPLIT_CHECKS_ID, SPLIT_MERGES_ID):
        shown.append(_split_table_html(links, artifact_id))
    return "\n".join(shown)


def _kept_duplicates_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The warning on the exact duplicate rows the data quality step found, where its
    Proposal to leave them out wasn't accepted, so the Clean dataset kept them: the Split
    keeps each with the row it repeats, in one part. Empty where none was kept."""
    duplicates = links.artifacts[DATA_QUALITY_ID].data["duplicate_rows"]
    decision = decision_of(DUPLICATES_ID, inputs)
    if duplicates == 0 or (decision is not None and decision.answer in GOING_AHEAD):
        return ""
    kept = count_of(duplicates, "duplicate row")
    return (f"<p><b>Warning:</b> The Clean dataset kept {kept}: the Proposal "
            f"<code>{DUPLICATES_ID}</code> to leave them out wasn't accepted. The Split keeps "
            f"each of the {kept} in one part with the row it repeats, so no model is scored on "
            "a copy of a row it was fitted on. Within that part, each copy still counts as "
            "one more row in the fits and scores. Evidence: "
            f"{report.citation_chips([DATA_QUALITY_ID], links)}</p>")


def _without_the_sentence(proposal: Proposal) -> Proposal:
    """The Split's Proposal as its section shows it: its change without the sentence on the
    Confirmation score, which the section shows whole just above it."""
    change = {key: value for key, value in proposal.change.items()
              if key != CONFIRMATION_SENTENCE_KEY}
    return replace(proposal, change=change)


def _split_table_html(links: report.ReportLinks, artifact_id: str) -> str:
    """One of the Split's tables: cited where it is empty, collapsed where it is long (never
    cut), else shown."""
    artifact = links.artifacts[artifact_id]
    table_rows = len(artifact.data)
    if table_rows == 0 and artifact_id == SPLIT_MERGES_ID:
        return ("<p>No stratum was merged into the Split's \"other\" stratum, which is apart "
                "from any \"other\" level a top_levels Proposal makes for models. Evidence: "
                f"{report.citation_chips([artifact_id], links)}</p>")
    if table_rows == 0:
        return (f"<p>{page.escaped_text(artifact.title)}: none. Evidence: "
                f"{report.citation_chips([artifact_id], links)}</p>")
    if table_rows > LONG_TABLE_ROWS:
        return page.collapsed(f"{artifact.title}: {count_of(table_rows, 'table row')}, open "
                              "to read", artifact_table_html(artifact))
    return artifact_table_html(artifact)
