"""The opening of explore's Report: the Summary's claims and its opening paragraph (the
Targets read, the models fitted, the Confirmation part's openings), and the Run plan's
section: its Proposal, any warning, its Decision's reason and its tables.
"""

from __future__ import annotations

from . import page, report
from .artifacts import artifact_id_of
from .records import Claim, StepInputs
from .report_explore_shared import (
    CONFIRMATION, RUN_PLAN_STEP, TESTED, TYPE_WORDS, _openings_count_of, _table_html,
)
from .run_file import out_model_warnings
from .run_plan import models_offered_for
from .segments import SEGMENT_TEST_METHOD
from .steps_explore import MODELS_PROFILE
from .wording import count_of, joined_as_list


# The Run plan's tables.
RUN_PLAN_TABLES = ("table:run-plan", "table:run-plan-groups")


# --- The Summary's opening and the Run plan ---------------------------------------------------


def _summary_claims_of(inputs: StepInputs,
                       links: report.ReportLinks) -> tuple[list[Claim], str]:
    """Link to tested Segment comparisons in each Target's Validation and Confirmation parts."""
    claims = []
    segment_parts = {}
    comparisons = 0
    for claim in report.claims_of(inputs):
        entry = links.ledger.get(claim.ledger_id)
        if entry is not None and entry.method == "Interaction features":
            continue
        if entry is None or entry.method != SEGMENT_TEST_METHOD:
            claims.append(claim)
            continue
        target = str(claim.target)
        part, name = "segments", "Validation"
        if entry.artifact_id and entry.artifact_id.startswith("table:segments-confirmation-"):
            part, name = "confirmation", "Confirmation"
        anchor = f"{report.target_anchor_of(target)}-{part}"
        segment_parts[anchor] = f"{target} on {name}"
        comparisons += 1
    if not comparisons:
        return claims, ""
    destinations = [f'<a href="#{anchor}">{page.escaped_text(label)}</a>'
                    for anchor, label in segment_parts.items()]
    shown = (f"<p>Open “Tests of found Segments” under {joined_as_list(destinations)} "
             f"to see {count_of(comparisons, 'tested Segment comparison')}.</p>")
    return claims, shown


def _opening_html(inputs: StepInputs, links: report.ReportLinks,
                  profiles: list[dict[str, object]]) -> str:
    """What the run read and made, in two sentences, and how its claims divide."""
    datasets = list(dict.fromkeys(str(profile["dataset"]) for profile in profiles))
    targets = ", ".join(
        f'<a href="#{report.target_anchor_of(str(profile["target"]))}">'
        f'{page.escaped_text(str(profile["target"]))}</a> '
        f"({TYPE_WORDS.get(str(profile['target_type']), str(profile['target_type']))})"
        for profile in profiles)
    claims = report.claims_of(inputs)
    declared = len([claim for claim in inputs.earlier[TESTED].claims if claim.primary])
    checked = len([claim for claim in inputs.earlier[CONFIRMATION].claims
                   if claim.checked_on_confirmation])
    last = "to score the models chosen on the Validation part"
    if all(profile["time_to_event"] is not None for profile in profiles):
        last = "to read the follow-up in its Segments"
    return (f"{_models_fit_html(links, profiles)}<p>This explore run read the Clean dataset "
            f"{page.escaped_text(', '.join(datasets))} for "
            f"{count_of(len(profiles), 'Target')}, each with its own section: {targets}. Every "
            "step but the last read only the Training and Validation parts; the last opened "
            f"the Confirmation part {last}. "
            f"{page.escaped_text(_openings_said_of(links, profiles))} Of its "
            f"{count_of(len(claims), 'claim')}: {declared} primary, on a declared hypothesis; "
            f"{checked} checked on the Confirmation part, the chosen models' scores, "
            "exploratory since the run chose those models itself; and "
            f"{len(claims) - declared - checked} exploratory.</p>")


def _models_fit_html(links: report.ReportLinks, profiles: list[dict[str, object]]) -> str:
    """In a run the Run file's suite.only narrowed, its opening: how many of the models the
    Toolbox has for its Targets' types it fit, and which, by their Run file names, how they
    were chosen, and each model the list names that wasn't fitted. Empty in a run of every
    default."""
    setups = [links.artifacts.get(artifact_id_of(MODELS_PROFILE, str(profile["target"])))
              for profile in profiles]
    setups = [setup.data for setup in setups if setup is not None]
    if all(setup["only"] is None for setup in setups):
        return ""
    fitted_rows = set()
    for profile in profiles:
        scores = links.artifacts.get(artifact_id_of("table:model-scores",
                                                    str(profile["target"])))
        if scores is not None:
            fitted_rows |= set(scores.data["row"].astype(str))
    offered = models_offered_for({str(profile["target_type"]) for profile in profiles})
    fitted = [name for name in offered if name in fitted_rows]
    fitted_words = "none, only the baseline"
    if fitted:
        fitted_words = joined_as_list(fitted)
    how_chosen = "The Run file's suite.only narrowed the model choices."
    best_from = [str(setup["best_from"]) for setup in setups if setup["best_from"]]
    if best_from:
        how_chosen = ("The Run file's suite.only (\"best\") selected the best of each "
                      "family (the kind of model it is) in the top suite.leaderboard slots "
                      "of the leaderboards of the latest finished explore run, "
                      f"{best_from[0]}.")
    named = []
    for setup in setups:
        named += [str(name) for name in setup["only"] or []]
    not_fitted = [name for name in dict.fromkeys(named) if name not in fitted_rows]
    sentences = (f"This run fit {len(fitted)} of {len(offered)} models: {fitted_words}. The "
                 f"{len(offered)} are every model the Toolbox has for its Targets' types, "
                 f"counted over all its Targets. {how_chosen} Fits may also come from "
                 "suite.add or accepted model Proposals. "
                 "Every model is measured against the baseline, which every run fits.")
    if not_fitted:
        were = "wasn't" if len(not_fitted) == 1 else "weren't"
        sentences += (f" The list also names {joined_as_list(not_fitted)}, which {were} "
                      "fitted: each Target's Models part says why.")
    return f"<p>{page.escaped_text(sentences)}</p>"


def _openings_said_of(links: report.ReportLinks, profiles: list[dict[str, object]]) -> str:
    """How many times the run opened the Confirmation part for each Target, from the
    runner's record, in a sentence: once for each, or each Target's count where any differs,
    since that part is meant to be opened once."""
    targets = [str(profile["target"]) for profile in profiles]
    counts = [_openings_count_of(links, target) for target in targets]
    if None in counts:
        return "The runner's record of the Confirmation part's openings wasn't given."
    if all(count == 1 for count in counts):
        return "It was opened once for each Target, the once it is meant for."
    each = [f"{count_of(count, 'time')} for {target}"
            for target, count in zip(targets, counts, strict=True)]
    return (f"It is meant to be opened once for each Target, and was opened "
            f"{joined_as_list(each)}: a later opening's score may follow choices made after "
            "seeing the first, so it may not be a fair check.")


def _run_plan_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The Run plan: its Proposal, with any warning and its Decision's reason, and its two
    tables."""
    shown = ["<p>The Run plan lists what the run would make for each Target and Grouping "
             "column before any of it ran, with a check of each column's use. No step of the "
             "suite ran before its Decision. A warning's reason is also in the Test "
             "ledger.</p>"]
    warnings = out_model_warnings(inputs.run_file.get("suite", {}))
    if warnings:
        items = "".join(f"<li>{page.escaped_text(warning)}</li>" for warning in warnings)
        shown.append(f"<h3>Run file warnings</h3><ul>{items}</ul>")
    for proposal in inputs.earlier[RUN_PLAN_STEP].proposals:
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    for artifact_id in RUN_PLAN_TABLES:
        if artifact_id in links.artifacts:
            shown.append(_table_html(links.artifacts[artifact_id]))
    return "\n".join(shown)
