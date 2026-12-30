"""Claims and Proposals with their evidence, checks and Decisions as a Report shows them."""

from __future__ import annotations

import json
from collections.abc import Callable

from . import page
from .effect_sizes import TWO_SIDED, direction_of
from .run_log.lineage import is_open
from .records import Claim, Decision, LedgerEntry, Proposal
from .report import (
    ReportLinks, citation_chips, columns_html, guide_link, ledger_link, proposal_anchor_of,
)
from .report_claims import one_sided_text, with_small_loss_text
from .text import number_text, p_value_text, signed_number_text
from .wording import count_of, level_words

# --- Claims -----------------------------------------------------------------------------------


def claim_html(claim: Claim, links: ReportLinks, *, group_label: str | None = None,
               effect_label: str = "Effect", own_digits: bool = False) -> str:
    """One claim, as the Summary and the section of its evidence both show it: its badge
    (Primary, Exploratory, or Checked on Confirmation) and text; its effect in business
    units, then standardized, with its interval at the run's level and n; each assumption
    checked and whether it held; why it is greyed, where no test's assumptions hold; its
    methods' guide links and its Citation chips. A group supplying the common text, method
    and Evidence can give each member a `group_label` and place its numbers in a list.
    `own_digits` writes its numbers as `claim_numbers` says."""
    test_link, p_value = _claim_test_of(claim, links)
    numbers = claim_numbers(claim, links.level, p_value, effect_label, own_digits=own_digits)
    if group_label is not None:
        return (f'<li class="claim numbers"><span class="claim-text">'
                f"{page.escaped_text(group_label)}</span>. {numbers}{test_link}</li>")
    badge = '<span class="badge exploratory">Exploratory</span>'
    kind = "exploratory"
    if claim.checked_on_confirmation:
        badge = '<span class="badge checked">Checked on Confirmation</span>'
    if claim.primary:
        badge = '<span class="badge primary">Primary</span>'
        kind = "primary"
    classes = ["claim", kind, "numbers"]
    greyed = ""
    if claim.greyed_reason is not None:
        classes.insert(1, "greyed")
        greyed = (f'<p class="greyed-reason">Shown greyed: the assumptions of the tests that '
                  f"could back this claim don't hold here, since "
                  f"{page.escaped_text(claim.greyed_reason.rstrip('.'))}. It is kept so you "
                  "can see it was looked at; don't rest a conclusion on it.</p>")
    methods = "not linked to the Statistics guide"
    if claim.guide_entries:
        # An entry the bundled guide doesn't hold yet is named plainly, by its file's name.
        methods = ", ".join(guide_link(entry, links, fallback=entry.replace("-", " "))
                            for entry in claim.guide_entries)
    return (f'<div class="{" ".join(classes)}">'
            f'<p class="claim-text">{badge}{page.escaped_text(claim.text)}</p>'
            f'<p class="claim-numbers">{numbers}</p>'
            f"{assumptions_html(claim.assumptions)}{greyed}"
            f'<p class="claim-links"><span class="method">Method: {methods}</span>. '
            f"Evidence: {citation_chips(claim.citations, links)}{test_link}</p></div>")


def _claim_test_of(claim: Claim, links: ReportLinks) -> tuple[str, str]:
    """A Claim's Test ledger link and p-value sentence where it names a test."""
    ledger_id = claim.ledger_id
    if ledger_id is None or ledger_id not in links.ledger:
        return "", ""
    return (f" {ledger_link(ledger_id, links)}.",
            _claim_p_value(links.ledger[ledger_id], links.adjustment_counts[ledger_id]))


def _claim_p_value(entry: LedgerEntry, adjustment_count: int) -> str:
    """The original p-value, followed by its adjusted value and the tests it allows for."""
    if entry.p_value is None:
        return ""
    original = p_value_text(entry.p_value)
    if entry.adjusted_p_value is None:
        return original
    adjusted = p_value_text(entry.adjusted_p_value, label=False)
    if entry.family == "declared":
        if adjustment_count == 1:
            return f"{original}, {adjusted} after Holm's adjustment over 1 declared hypothesis"
        hypotheses = number_text(adjustment_count)
        return (f"{original}, {adjusted} after Holm's adjustment over "
                f"{hypotheses} declared hypotheses")
    return (f"{original}, {adjusted} after Benjamini-Hochberg "
            f"over {count_of(adjustment_count, 'test')}")


def claim_numbers(claim: Claim, level: float, p_value: str,
                  effect_label: str = "Effect", *, own_digits: bool = False) -> str:
    """A claim's numbers: its effect in business units first, then standardized, its
    estimate only where it is neither, its interval at confidence `level` beside whichever
    shows the estimate, then its n. A tested Claim ends with the interval, n and the ledger's
    p-values. A small loss is written with its own digits, and with `own_digits` a small gain
    too, for a Claim whose text writes both so."""
    write = signed_number_text if own_digits else with_small_loss_text
    parts, estimate_part = _claim_effects(claim, write)
    sample = f'<span class="n">n = {number_text(claim.n)}</span>'
    if claim.interval is not None and estimate_part is not None:
        low, high = claim.interval
        interval = (f"{level_words(level, 'interval')} {write(low)} to "
                    f"{write(high)}")
        if direction_of(claim.interval) != TWO_SIDED:
            interval = one_sided_text(claim.interval, level)
        if p_value:
            if estimate_part == 0 and claim.units and direction_of(claim.interval) == TWO_SIDED:
                interval += f" {claim.units}"
            shown = page.escaped_text("; ".join(parts))
            return (f"{page.escaped_text(effect_label)}: {shown} "
                    f"({page.escaped_text(interval)}, {sample}; "
                    f"{page.escaped_text(p_value)}).")
        parts[estimate_part] += f" ({interval})"
    shown = page.escaped_text("; ".join(parts))
    if p_value:
        tested = f"({sample}; {page.escaped_text(p_value)})."
        if shown:
            return f"{page.escaped_text(effect_label)}: {shown} {tested}"
        return tested
    if not shown:
        return f"{sample}."
    return f"{page.escaped_text(effect_label)}: {shown}; {sample}."


def _claim_effects(claim: Claim, write: Callable[[float], str]
                   ) -> tuple[list[str], int | None]:
    """The effects, each number as `write` writes it, and the position of the one with the
    Claim's interval."""
    parts = []
    estimate_part = None
    if claim.effect_in_units is not None:
        parts.append(f"{write(claim.effect_in_units)} {claim.units}".strip())
        if claim.estimate == claim.effect_in_units:
            estimate_part = 0
    if claim.effect_standardized is not None:
        parts.append(f"{claim.standardized_measure} "
                     f"{write(claim.effect_standardized)}".strip())
        if estimate_part is None and claim.estimate == claim.effect_standardized:
            estimate_part = len(parts) - 1
    if claim.estimate is not None and estimate_part is None:
        parts.append(f"estimate {write(claim.estimate)}")
        estimate_part = len(parts) - 1
    return parts, estimate_part


def assumptions_html(assumptions: dict[str, bool]) -> str:
    """Each assumption checked, and whether it held; nothing where none was checked."""
    if not assumptions:
        return ""
    checked = []
    for assumption, held in assumptions.items():
        result = "did not hold"
        if held:
            result = "held"
        checked.append(f"{page.escaped_text(assumption)} ({result})")
    return f'<p class="assumptions">Assumptions checked: {"; ".join(checked)}.</p>'


def claims_html(claims: list[Claim], links: ReportLinks) -> str:
    """Each of `claims`, in order; a sentence saying so where there is none."""
    if not claims:
        return "<p>This run makes no claim.</p>"
    return "\n".join(claim_html(claim, links) for claim in claims)


# --- Proposals --------------------------------------------------------------------------------


# What a Proposal a later pass of its step no longer made says beside its evidence.
NO_LONGER_MADE = ("The step that made this Proposal ran again with the Proposals you "
                  "accepted, and no longer made it: the evidence above is from when it was "
                  "made.")


def proposal_html(proposal: Proposal, decision: Decision | None, links: ReportLinks) -> str:
    """One Proposal, read-only, where its evidence shows: its id, its columns and the change
    it offers, its evidence with its Citation chips, its checks, whether a later pass of its
    step no longer made it (NO_LONGER_MADE), and its Decision; an open one, with no Decision
    or a stale one, flagged with how to answer it."""
    classes = "proposal"
    if is_open(decision):
        classes = "proposal open"
    checks = ""
    for sentence in proposal.refuse:
        checks += (f"<p><b>Refused as it stands:</b> {page.escaped_text(sentence)} It can be "
                   "changed or rejected, not accepted.</p>")
    for sentence in proposal.warn:
        checks += f"<p><b>Warning:</b> {page.escaped_text(sentence)}</p>"
    if proposal.no_longer_made:
        change = f'run.decide("{proposal.id}", "reject", reason="...")'
        checks += (f"<p>{NO_LONGER_MADE} Its Decision stands until you change it, such as "
                   f"with <code>{page.escaped_text(change)}</code>.</p>")
    return (f'<div class="{classes}" id="{proposal_anchor_of(proposal.id)}">'
            f"<p><b>Proposal</b> <code>{page.escaped_text(proposal.id)}</code>"
            f"{_for_columns_html(proposal.columns, links)} (change: "
            f"{page.escaped_text(_change_text(proposal.change))}).</p>"
            f"<p>{page.escaped_text(proposal.evidence)} Evidence: "
            f"{citation_chips(proposal.artifact_ids, links)}</p>{checks}"
            f"{_decision_html(proposal, decision)}</div>")


def _for_columns_html(columns: list[str], links: ReportLinks) -> str:
    """", for" and the columns a Proposal changes, linked; nothing where it names none, such
    as a Causal graph's Proposal."""
    if not columns:
        return ""
    return f", for {columns_html(columns, links)}"


def _change_text(change: dict[str, object]) -> str:
    """A Proposal's change as plain text: "transform = log; base = 10"."""
    return "; ".join(f"{key} = {value_text(value)}" for key, value in change.items())


def value_text(value: object) -> str:
    """A Run file value as text: text as it is, anything else as JSON."""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _decision_html(proposal: Proposal, decision: Decision | None) -> str:
    """The line saying a Proposal's Decision, or that it is open and how to answer it."""
    how = _how_to_answer(proposal)
    if decision is None:
        return f'<p class="decision open-flag">Open: waiting for its Decision. {how}</p>'
    date = page.escaped_text(decision.date)
    if decision.stale:
        return (f'<p class="decision open-flag">Open again: its evidence changed after the '
                f"Decision of {date}, so it waits for a new one. {how}</p>")
    answer = {"accept": "Accepted", "reject": "Rejected"}.get(decision.answer, "Changed")
    if decision.answer == "change":
        answer = f"Changed to {page.escaped_text(value_text(decision.new_value))}"
    if decision.made_in_bulk:
        answer += " in bulk, by run.accept_all(),"
    reason = ", with no reason given"
    if decision.reason:
        reason = f". The reason given: {page.escaped_text(decision.reason.rstrip('.'))}"
    return f'<p class="decision"><b>{answer}</b> on {date}{reason}.</p>'


def _how_to_answer(proposal: Proposal) -> str:
    """How to answer an open Proposal: the call to write in the notebook, with a reason
    where its warning needs one, and the answers it can take."""
    if proposal.refuse:
        call = f'run.decide("{proposal.id}", "reject")'
        answers = 'The answer can also be the value to use instead of the one proposed.'
    elif proposal.warn:
        call = f'run.decide("{proposal.id}", <answer>, reason="...")'
        answers = ('Its warning needs your reason. The answer is "accept", "reject", or the '
                   "value to use instead, such as a change its warning gives.")
    else:
        call = f'run.decide("{proposal.id}", "accept")'
        answers = 'The answer can also be "reject", or the value to use instead.'
    return (f"Answer it in the Dashboard, or in the notebook with "
            f"<code>{page.escaped_text(call)}</code>. {answers}")
