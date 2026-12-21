"""Each column's card in prepare's Report, those needing a Decision first: its proposed
against its decided type, its missing values, the values that didn't read as its type, its
distribution, and its open Proposals; and the graph of each column's missing share, drawn from
the same column summary.
"""

from __future__ import annotations

import json

import pandas as pd

from . import page, report
from .report_figures import add_figure, artifact_table_html, drawn_from
from .report_results import decision_of
from .report_statements import proposal_html
from .charts_distributions import Chart
from .charts_quality import missing_shares_chart
from .column_types import sample_sentence
from .lineage import stands
from .records import ArtifactData, Proposal, StepInputs
from .report_prepare_distributions import _distribution_html
from .report_prepare_shared import _is_dropped, _profiles, _result, _summary_rows
from .steps_prepare import COLUMN_SUMMARY_ID, MISSING_PATTERNS_ID, PROFILE_ID
from .text import number_text
from .wording import count_of


# The id of Data quality's essential graph, each column's missing share, as describe's too.
MISSING_GRAPH_ID = "graph:missing-shares"


# The steps whose Proposals are about one column, shown in its card.
COLUMN_STEPS = ("type_proposals", "column_proposals")


# The flag on a card of a column that needed the person's own Decision.
OPEN_FLAG = "This column waits for your Decision: a Proposal on it is still open."


WARNED_FLAG = ("This column needed your own Decision: a Proposal on it carried a warning, "
               "which run.accept_all() doesn't answer.")


def missing_shares_of(table: ArtifactData, part: str, rows: pd.Series | int,
                      links: report.ReportLinks) -> Chart:
    """Data quality's essential graph, as describe's too: each column's missing share of
    `table`, a table with a row per column and its `column` and `missing`, of its `rows` (a
    count, or each column's), the set of rows named `part`."""
    counts = pd.DataFrame({"part": part, "column": table.data["column"],
                           "missing": table.data["missing"], "rows": rows})
    return missing_shares_chart(counts, MISSING_GRAPH_ID,
                                drawn_for=drawn_from(links, table.id))


def missing_shares_figure(links: report.ReportLinks) -> str:
    """Each column's missing share of the rows checked, once its type is decided."""
    summary = links.artifacts[COLUMN_SUMMARY_ID]
    chart = missing_shares_of(summary, "Rows checked", summary.data["rows_checked"], links)
    return add_figure(chart, links, sources=[summary])


def _columns_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """One card per column, those needing a Decision first: a Proposal still open, then a
    Proposal with a warning or a refusal, which `run.accept_all()` doesn't answer; the rest
    in the data's order."""
    open_cards = []
    open_links = []
    warned_cards = []
    decided_cards = []
    for position, profile in enumerate(_profiles(links)):
        proposals = _column_proposals(inputs, str(profile["column"]))
        pending = _open_proposal_links(proposals, inputs)
        if pending:
            open_links.extend(pending)
            open_cards.append(_card_html(inputs, links, profile, proposals, position,
                                         OPEN_FLAG))
        elif _has_warning(proposals):
            warned_cards.append(_card_html(inputs, links, profile, proposals, position,
                                           WARNED_FLAG))
        else:
            decided_cards.append(_card_html(inputs, links, profile, proposals, position, ""))
    opening = ("<p>One card per column, as read. Cards of columns that needed your own "
               "Decision come first: a Proposal still open, then one with a warning, which "
               "<code>run.accept_all()</code> doesn't answer. Each card shows the type "
               "proposed and the type decided; the rows missing and why; the values that "
               "didn't read as the type; its distinct values and the first of them; a "
               "category's rows at each level; a number's or a date's histogram, with a "
               "number's skew or a date's first and last day; and each Proposal on the "
               "column, with its evidence and Decision.</p>")
    if open_links:
        opening += f'<p class="notice">Waiting for a Decision on {", ".join(open_links)}.</p>'
    return "\n".join([opening, _patterns_html(links), *open_cards, *warned_cards,
                      *decided_cards])


def _patterns_html(links: report.ReportLinks) -> str:
    """The most common sets of columns missing together on the Clean dataset's rows, beside
    each card's own count, or a sentence where no row misses a value."""
    patterns = links.artifacts[MISSING_PATTERNS_ID]
    chips = report.citation_chips([MISSING_PATTERNS_ID], links)
    if len(patterns.data) == 0:
        return (f"<p>No row of the Clean dataset misses a value in any column read. Evidence: "
                f"{chips}</p>")
    return ("<p>Each card counts its own column's missing values; the table below shows which "
            "columns go missing on the same rows. Each row is counted once, under the set of "
            "every column it misses. Where rows missing one column miss another too, filling "
            f"or dropping one touches the other. Evidence: {chips}</p>"
            f"{artifact_table_html(patterns)}")


def _column_proposals(inputs: StepInputs, column: str) -> list[Proposal]:
    """The Proposals on `column` alone: its type, missing markers, drop, "was missing" column
    and role."""
    proposals = []
    for step in COLUMN_STEPS:
        proposals += [proposal for proposal in _result(inputs, step).proposals
                      if proposal.columns == [column]]
    return proposals


def _open_proposal_links(proposals: list[Proposal], inputs: StepInputs) -> list[str]:
    """Link to the inline Proposals with missing or stale Decisions."""
    pending = []
    for proposal in proposals:
        decision = decision_of(proposal.id, inputs)
        if decision is None or decision.stale:
            pending.append(f'<a href="#{report.proposal_anchor_of(proposal.id)}">'
                           f'{page.escaped_text(proposal.id)}</a>')
    return pending


def _has_warning(proposals: list[Proposal]) -> bool:
    """Whether any of `proposals` warns or refuses, so the person answered it themselves."""
    return any(len(proposal.warn) > 0 or len(proposal.refuse) > 0 for proposal in proposals)


def _card_html(inputs: StepInputs, links: report.ReportLinks, profile: dict[str, object],
               proposals: list[Proposal], position: int, flag: str) -> str:
    """One column's card, under `flag` where it needed a Decision."""
    column = str(profile["column"])
    flagged = ""
    if flag:
        flagged = f'<p class="card-flag">{flag}</p>'
    shown_proposals = "".join(
        proposal_html(proposal, decision_of(proposal.id, inputs), links)
        for proposal in proposals)
    return (f'<div class="column-card" id="column-{position}">'
            f'<h3 class="card-heading"><code>{page.escaped_text(column)}</code></h3>{flagged}'
            f"{_types_line(inputs, links, profile)}{_counts_html(profile, links)}"
            f"{_failures_html(profile)}{_distribution_html(inputs, links, profile, position)}"
            f"{shown_proposals}</div><!-- end of card -->")


def _types_line(inputs: StepInputs, links: report.ReportLinks,
                profile: dict[str, object]) -> str:
    """The type proposed and the type decided (with the value its Decision changed it to),
    a link to the currency entry where the type removes characters, and the column's
    Lineage (or that it was dropped)."""
    column = str(profile["column"])
    decided = page.escaped_text(str(_summary_rows(links)[column]["decided_type"]))
    decision = decision_of(f"type:{column}", inputs)
    if stands(decision, ("change",)):
        decided += (", as its Decision changed it to "
                    f"{page.escaped_text(json.dumps(decision.new_value, ensure_ascii=False))}")
    guide = ""
    if "strip" in profile["change"]:
        link = report.guide_link("currency-and-percentages", links)
        guide = (' <span class="method">It reads as numbers once characters such as "$" are '
                 f"removed: see {link}</span>.")
    where = f"How it was made: its Lineage, {report.predictor_link(column)}."
    if _is_dropped(column, inputs):
        where = (f"Dropped: it isn't in the Clean dataset, since drop:"
                 f"{page.escaped_text(column)} was accepted.")
    return (f"<p>Proposed type: {page.escaped_text(str(profile['proposed_type']))}. Decided "
            f"type: {decided}.{guide} {where}</p>")


def _counts_html(profile: dict[str, object], links: report.ReportLinks) -> str:
    """The column's rows checked, saying so where only its first rows were: those NULL or
    empty, those read as missing through each marker, those present that didn't read as its
    type, how many are missing in all and how many read; and its distinct values, counted up
    to the profile's cap."""
    parts = [f"{number_text(profile['missing'])} NULL or empty"]
    missing = int(profile["missing"])
    for marker, count in profile["missing_markers"].items():
        parts.append(f'{number_text(count)} read as missing through the marker '
                     f'"{page.escaped_text(marker)}"')
        missing += int(count)
    if profile["failed"] > 0:
        parts.append(f"{number_text(profile['failed'])} present that didn't read as "
                     f"{page.escaped_text(str(profile['proposed_type']))}, so made missing")
        missing += int(profile["failed"])
    distinct = count_of(int(profile["distinct"]), "distinct value")
    if not profile["distinct_is_exact"]:
        counted = number_text(int(profile["distinct"]))
        distinct = f"{counted} or more distinct values (counted up to {counted})"
    parsed = number_text(profile["parsed"])
    read = f"{'; '.join(parts)}. So {number_text(missing)} are missing in all, and {parsed}"
    if missing == 0:
        read = f"none is missing, and all {parsed}"
    rows = number_text(profile["rows_checked"])
    of_rows = "Of its rows"
    sample = sample_sentence(str(profile["column"]), int(profile["rows_checked"]),
                             int(profile["rows"]))
    if sample != "":
        of_rows = f"{page.escaped_text(sample)} Of the rows checked"
    return (f'<p class="numbers">{of_rows} (<span class="n">n = {rows}</span>): '
            f"{read} read as its type. It has {distinct}. Evidence: "
            f"{report.citation_chips([PROFILE_ID, COLUMN_SUMMARY_ID], links)}</p>")


def _failures_html(profile: dict[str, object]) -> str:
    """The values present that didn't read as the proposed type, with their counts: every
    one, or the ten most common; nothing where every value read."""
    failed = int(profile["failed"])
    if failed == 0:
        return ""
    examples = ", ".join(f'"{page.escaped_text(value)}" ({number_text(count)})'
                         for value, count in profile["failures"].items())
    which = "They are, with their counts:"
    if sum(profile["failures"].values()) < failed:
        which = "The most common, with their counts:"
    return (f"<p>{count_of(failed, 'value')} didn't read as "
            f"{page.escaped_text(str(profile['proposed_type']))} and became missing values. "
            f"{which} {examples}.</p>")
