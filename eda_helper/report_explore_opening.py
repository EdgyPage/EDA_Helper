"""The opening of explore's Report: the Summary's claims and its opening paragraph (the
Targets read, the models fitted, the Confirmation part's openings), and the Run plan's
section: its Proposal, any warning, its Decision's reason and its tables. Beside them, the
account of the columns read from linked datasets.
"""

from __future__ import annotations

from . import page, report
from .report_figures import table_or_collapsed_html
from .report_results import claims_of, decision_of
from .report_statements import proposal_html
from .artifacts import artifact_id_of
from .records import StepInputs
from .report_explore_shared import (
    CONFIRMATION, RUN_PLAN_STEP, TESTED, TYPE_WORDS, _escaped_with_code, _is_shared_by_many,
    _openings_count_of,
)
from .run_file import out_model_warnings
from .run_plan import KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID, models_offered_for
from .steps_explore import MODELS_PROFILE
from .steps_explore_dataset import LINKS_RECORD
from .text import number_text
from .wording import count_of, joined_as_list


# The Run plan's tables.
RUN_PLAN_TABLES = ("table:run-plan", "table:run-plan-groups", KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID)
# The Statistics guide's entry on columns read from linked datasets.
LINKED_ENTRY = "columns-from-linked-datasets"


# --- The Summary's opening and the Run plan ---------------------------------------------------


def _opening_html(inputs: StepInputs, links: report.ReportLinks,
                  profiles: list[dict[str, object]]) -> str:
    """What the run read and made, in two sentences, and how its claims divide."""
    datasets = list(dict.fromkeys(str(profile["dataset"]) for profile in profiles))
    targets = ", ".join(
        f'{page.escaped_text(str(profile["target"]))} '
        f"({TYPE_WORDS.get(str(profile['target_type']), str(profile['target_type']))})"
        for profile in profiles)
    claims = claims_of(inputs)
    declared = len([claim for claim in inputs.earlier[TESTED].claims if claim.primary])
    checked = len([claim for claim in inputs.earlier[CONFIRMATION].claims
                   if claim.checked_on_confirmation])
    last = "to score the models chosen on the Validation part"
    if all(profile["time_to_event"] is not None for profile in profiles):
        last = "to read the follow-up in its Segments"
    return (f"{_models_fit_html(links, profiles)}<p>This explore run read the Clean dataset "
            f"{page.escaped_text(', '.join(datasets))} for "
            f"{count_of(len(profiles), 'Target')}, each with its own section: {targets}. EDA "
            "used eligible Training rows. The last step opened "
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
        shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                   links))
    for artifact_id in RUN_PLAN_TABLES:
        if artifact_id in links.artifacts:
            shown.append(table_or_collapsed_html(links.artifacts[artifact_id]))
    return "\n".join(shown)


# --- The columns read from linked datasets ----------------------------------------------------


def _linked_columns_html(links: report.ReportLinks, dataset: str) -> str:
    """The account of the columns read onto the rows of `dataset` from other datasets: what
    each row's cutoff was, each link with what it read and what was checked about it, each
    dataset left out, and what no check covers. Empty where the run read none."""
    record = links.artifacts.get(artifact_id_of(LINKS_RECORD, dataset))
    if record is None:
        return ""
    left_out = [f'<p class="warning">{_escaped_with_code(warning)}</p>'
                for warning in record.data["left_out"]]
    cited = (f"<p>{report.citation_chips([record.id], links)} "
             f"{report.guide_links([LINKED_ENTRY], links)}</p>")
    if not record.data["links"]:
        return "\n".join([_code_paragraph(
            f"No one Clean dataset holds every Predictor offered with its Target, and explore "
            f"read none of the ones that {dataset} lacks from other datasets."),
            *left_out, cited])
    shown = [_code_paragraph(
        f"No one Clean dataset holds every Predictor offered with its Target, so explore read "
        f"the ones that {dataset} lacks from other datasets onto its rows, as the Derived set "
        f"{record.data['derived_set']}. The rows, their order and their Split parts didn't "
        "change."), *left_out]
    if record.data["cutoff"]:
        same_day = ""
        if any(link["on_a_date"] for link in record.data["links"]):
            same_day = (" Where only a date says that a value is of the cutoff's own day, it "
                        "is read too, with a warning below.")
        shown.append(_code_paragraph(
            "Each row has a cutoff, and reads only what was known before it. The cutoff is "
            f"{record.data['cutoff']}.{same_day}"))
    if record.data["reads_split_date"]:
        shown.append('<p class="warning">Check that this date is never later than the outcome. '
                     "Where it is, such as the day a record was closed, values recorded after "
                     "the outcome were read. If so, name the outcome's own date in the Run "
                     "file's <code>effects.outcome_time_column</code>.</p>")
    for link in record.data["links"]:
        shown.append(_link_html(link, dataset))
    shown.append(_code_paragraph(
        f"No link checks the time of the columns of {dataset} itself. The Run plan's table "
        f"{KNOWN_TIMES_ID} lists each one as not known, unless the Run file's "
        "`columns.known_times` names it or its own dates are later than the outcome's. The run "
        "uses a column whose time isn't known all the same, so take out of the Predictors any "
        "that is recorded only after the outcome."))
    shown.append(_code_paragraph(
        f"The Run plan's table {LEAKAGE_CHECKS_ID} says for which Targets it checked whether "
        "the columns read from other datasets give the Target away. A column with no warning "
        "isn't shown to be safe, so check yourself that nothing recorded after the outcome is "
        "in them."))
    shown.append(cited)
    return "\n".join(shown)


def _link_html(link: dict[str, object], dataset: str) -> str:
    """One linked dataset: the columns read, by which rule, how many rows read nothing and why,
    how many rows share one of its rows, its evidence and its marks."""
    name = str(link["dataset"])
    columns = "; ".join(f"{report.predictor_link(new_name)}, its {page.escaped_text(column)}"
                        for column, new_name in link["columns"].items())
    keys = joined_as_list([f"`{key}`" for key in link["keys"]])
    rule = "The value is read with no time to check, since the Run file says it never changes."
    if link["known_at"] is not None:
        rule = ("The value is the last one known before the row's cutoff, by "
                f"{link['known_at_text']}.")
    shown = [f"<h4>From {page.escaped_text(name)}</h4>",
             f"<p>The columns read: {columns}.</p>",
             _code_paragraph(f"The two are linked by {keys}. {rule} "
                             f"{_unread_text(link, dataset)}"),
             *(f'<p class="warning">{_escaped_with_code(text)}</p>'
               for text in [*link["later_dates"], link["on_a_date"]] if text),
             _summaries_html(link, dataset),
             _code_paragraph(_sharing_text(link)),
             _code_paragraph(f"What was checked about this link: {link['evidence']}")]
    if link["marks"]:
        marks = "".join(f"<li>{_escaped_with_code(mark)}</li>" for mark in link["marks"])
        shown.append(f'<p class="warning">Check this link before you use its columns.</p>'
                     f"<ul>{marks}</ul>")
    return "\n".join(shown)


def _summaries_html(link: dict[str, object], dataset: str) -> str:
    """The summaries of the linked dataset's rows that the rows of `dataset` read, and what
    reads them; "" where it has none."""
    if not link["summaries"]:
        return ""
    names = "; ".join(report.predictor_link(name) for name in link["summaries"])
    known = " known before the cutoff" if link["known_at"] is not None else ""
    made = (f"For some rows of {dataset}, {link['dataset']} has several matching rows{known}, "
            "so explore also made columns that summarize those:")
    read_by = ("Only the search of the models reads these columns, each kind of summary as a "
               "Predictor list beside the last values. The tests, the screens and the "
               "interactions don't read them.")
    return f"<p>{page.escaped_text(made)} {names}. {page.escaped_text(read_by)}</p>"


def _unread_text(link: dict[str, object], dataset: str) -> str:
    """How many rows read nothing by the link, by why."""
    reasons = [f"{number_text(link['no_key'])} had no key",
               f"{number_text(link['no_match'])} had no match"]
    if link["known_at"] is not None:
        reasons.append(f"{number_text(link['only_after_cutoff'])} had a match only after the "
                       "cutoff")
    if link["no_known_time"]:
        reasons.append(f"{number_text(link['no_known_time'])} had only matches with no time")
    if link["no_cutoff"]:
        reasons.append(f"{number_text(link['no_cutoff'])} had a match but no cutoff")
    text = (f"Of the {count_of(link['target_rows'], 'row')} of {dataset}, "
            f"{joined_as_list(reasons)}.")
    if link["rows_that_read"] < link["target_rows"]:
        text += " Those rows keep their place, with the value missing."
    return text


def _sharing_text(link: dict[str, object]) -> str:
    """How many different rows of the linked dataset the Target's rows read, with a warning
    where many share one."""
    reading, distinct = link["rows_that_read"], link["distinct_rows_read"]
    text = (f"{count_of(reading, 'row')} could read a value, from "
            f"{count_of(distinct, 'different row')} of {link['dataset']}.")
    if _is_shared_by_many(link):
        text += (" Many rows share one, so the data holds fewer separate values of these "
                 "columns than it has rows. The intervals on them may be too narrow, and for "
                 "the same reason their p-values can be too small.")
    return text


def _code_paragraph(text: str) -> str:
    """`text` as a paragraph, each name it holds in backticks set as code."""
    return f"<p>{_escaped_with_code(text)}</p>"
