"""The Topic "How this run decided", which every Workflow's Report shows from its run log
(`run_log`): the model picked for each Target and what was left out, with who decided and why;
what the log doesn't hold; the whole log as a table with a filter for its action, Target, model,
column and who decided; and each model's life, every row of its identifier in order.

It reads the log and adds nothing: a row says the log's own reason, and what an action means is
its entry in `run_log.ACTIONS`. Every Workflow contributes the Topic the same way,
`CONTRIBUTION`.

Another page links to a model's life with `life_link`. Which page holds the life is known only
once the pages are made, and a run with no log, a Report whose Topics leave this one out, or a
shared copy without it holds none: `resolve_life_links` points each link at its page, or leaves
its words as plain text."""

import html
import json
import re
from collections.abc import Mapping

import pandas as pd

from . import page, report
from .artifacts import artifact_id_of
from .records import LogRow, StepInputs
from .report_pages import Section, page_pattern
from .report_topics import Contribution
from .run_log import ACTIONS
from .run_log.actions import PERSON, TOOLBOX, log_contents_text
from .run_log.log import standing_rows
from .run_plan import LEADERBOARD_PREFIX, LEAVE_OUT_PREFIX
from .text import number_text
from .wording import joined_as_list

KEY = "how_this_run_decided"
# What the Report of a run that holds no run log says of it.
NO_LOG = ("This run holds no run log, the list of decisions a run writes down. Runs before "
          "EDA Helper 0.6 wrote none.")
# What each of the page's filters is labelled, by the log's column it reads.
FILTERS = {"action": "Action", "target": "Target", "model": "Model", "column": "Column",
           "by": "Who decided"}
# The actions that leave something out, by what they leave out.
_LEFT_OUT = {"Models": ("model_dropped", "model_refused", "model_unranked"),
             "Columns": ("predictor_removed",),
             "Datasets": ("dataset_left_out",),
             "Rows": ("rows_left_out",)}
# Who took an action, as a line names them.
_WHO = {PERSON: "person", TOOLBOX: "Toolbox"}
# What can become of a model, the one that says most first.
_OUTCOMES = ("model_picked", "model_dropped", "model_refused", "model_unranked", "model_kept")
# How the id of a Proposal to leave columns out starts, and the answers that let it go ahead.
_LEAVES_COLUMNS_OUT = ("drop:", "prune:", LEAVE_OUT_PREFIX)
_WENT_AHEAD = ("proposal_accepted", "proposal_changed")

_LIFE = "life-"
_NO_LIFE = "data-no-life"
# A link to a model's life as `page.link_html` writes it, for `life_link` or once resolved, and
# the plain text a link was left as where there was no life to open.
_LINKED = (page.link_html("HREF", "LABEL")
           .replace("HREF", rf'(?:{page_pattern(KEY)})?#{_LIFE}(?P<linked>[^"]+)')
           .replace("LABEL", "(?P<label>[^<]*)"))
_UNLINKED = rf'<span {_NO_LIFE}="(?P<unlinked>[^"]+)">(?P<text>[^<]*)</span>'
_LIFE_LINK = re.compile(f"{_LINKED}|{_UNLINKED}")
_LIFE_ANCHOR = re.compile(rf' id="{_LIFE}([^"]+)" data-life="')


# --- Links to a model's life ------------------------------------------------------------------


def life_link(model: str, label: str) -> str:
    """A link that reads `label` to the life of the model `model`, by its identifier, for
    `resolve_life_links` to point at its page."""
    return page.link_html(f"#{_LIFE}{model}", label)


def page_of_each_life(pages: Mapping[str, str]) -> dict[str, str]:
    """The page that holds each model's life, by the model's identifier, from the HTML of this
    Topic's `pages`, by file name."""
    page_of = {}
    for name, text in pages.items():
        page_of.update(dict.fromkeys(_LIFE_ANCHOR.findall(text), name))
    return page_of


def resolve_life_links(text: str, filename: str, lives: Mapping[str, str]) -> str:
    """The page `text`, named `filename`, with each link to a model's life pointed at the page
    `lives` gives for it. Where `lives` has none, its words stay as plain text, marked so that a
    later Report that does hold the life links them again."""
    def resolved(match: re.Match[str]) -> str:
        if match["linked"] is not None:
            model, label = match["linked"], match["label"]
        else:
            model, label = match["unlinked"], match["text"]
        if model not in lives:
            return f'<span {_NO_LIFE}="{model}">{label}</span>'
        there = "" if lives[model] == filename else lives[model]
        return page.link_html(f"{there}#{_LIFE}{model}", html.unescape(label))

    return _LIFE_LINK.sub(resolved, text)


# --- The Topic --------------------------------------------------------------------------------


def how_this_run_decided(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """The Topic's Sections, from the run's log in `links`."""
    if links.log is None:
        return [Section(key="no_log", label="No run log",
                        finding=f"<p>{page.escaped_text(NO_LOG)}</p>")]
    standing = standing_rows(links.log)
    sections = [_picked_section(standing, links), _left_out_section(standing, links),
                _contents_section(links.workflow), _log_section(links.log, links),
                *_lives_sections(links.log, links), _actions_section(links.log)]
    return [section for section in sections if section is not None]


CONTRIBUTION = Contribution(key=KEY, renderer=how_this_run_decided, required=())


def _picked_section(standing: list[LogRow], links: report.ReportLinks) -> Section | None:
    """The model picked for each Target; None where the log holds no pick."""
    picked = [row for row in standing if row.action == "model_picked"]
    if not picked:
        return None
    return Section(key="picked", label="The model picked for each Target, and why",
                   finding=_listed(picked, links))


def _left_out_section(standing: list[LogRow], links: report.ReportLinks) -> Section:
    """What still stands as left out: each model, column, dataset and group of rows."""
    parts = []
    for what, actions in _LEFT_OUT.items():
        rows = [row for row in standing if row.action in actions
                or what == "Columns" and _leaves_columns_out(row)]
        if rows:
            parts.append(f"<h3>{what}</h3>{_listed(rows, links)}")
    if not parts:
        parts = ["<p>The log holds no row that leaves out a model, a column, a dataset or "
                 "rows.</p>"]
    return Section(key="left_out", label="What was left out, by whom and why",
                   finding="".join(parts))


def _leaves_columns_out(row: LogRow) -> bool:
    """Whether `row` is a person's answer that lets a Proposal to leave columns out go ahead."""
    return (row.action in _WENT_AHEAD
            and str(row.parameters["proposal"]).startswith(_LEAVES_COLUMNS_OUT))


def _contents_section(workflow: str) -> Section:
    """What the log of a run of `workflow` holds and what it doesn't."""
    contents = " ".join(log_contents_text(workflow).split())
    return Section(key="log_contents", label="What this log holds, and what it doesn't",
                   finding=f"<p>{page.escaped_text(contents)}</p>")


def _in_words(action: str) -> str:
    """The name of an action as the page shows it: `model_dropped` is "model dropped"."""
    return action.replace("_", " ")


def _by_and_row(row: LogRow) -> str:
    """Who took the action of `row`, and its number."""
    return f"by the {_WHO[row.by]}, row {number_text(row.number)}"


def _proposal_of(row: LogRow) -> str:
    """The id of the Proposal `row` is about; empty for any other row."""
    return str(row.parameters.get("proposal", ""))


def _evidence_html(row: LogRow, links: report.ReportLinks) -> str:
    """A Citation chip for the result behind `row`, or its id alone where this run's packet
    doesn't hold it; empty where the row names none."""
    if not row.evidence:
        return ""
    if row.evidence in links.artifacts:
        return report.citation_chips([row.evidence], links)
    return f"<code>{page.escaped_text(row.evidence)}</code>"


def _about_html(row: LogRow) -> str:
    """What `row` is about: its model, its column, its dataset, the columns an accepted
    Proposal dropped, or else the Proposal; empty where it is about none of them."""
    if row.model:
        return life_link(row.model, row.model)
    if row.column:
        return page.escaped_text(row.column)
    if row.dataset:
        return page.escaped_text(row.dataset)
    if "columns_dropped" in row.parameters:
        return page.escaped_text(joined_as_list(row.parameters["columns_dropped"]))
    return page.escaped_text(_proposal_of(row))


def _listed(rows: list[LogRow], links: report.ReportLinks) -> str:
    """Each of `rows` as a line: what it is about, what was decided and by whom, then its reason
    and its evidence."""
    items = []
    for row in rows:
        about = _about_html(row)
        parts = [f"<b>{about}</b>"] if about else []
        if row.target:
            parts.append(f"Target {page.escaped_text(row.target)}")
        if "columns_dropped" in row.parameters:
            parts.append(f"Proposal {page.escaped_text(_proposal_of(row))}")
        parts.append(_in_words(row.action))
        if "new_value" in row.parameters:
            new_value = _value_text(row.parameters["new_value"])
            # A pruning Proposal's new value is what stays, here among what was left out.
            kept = ", the columns to keep" if _proposal_of(row).startswith("prune:") else ""
            parts.append(f"new value {page.escaped_text(new_value)}{kept}")
        parts.append(_by_and_row(row))
        items.append(f"<li>{', '.join(parts)}: {page.escaped_text(row.reason)} "
                     f"{_evidence_html(row, links)}</li>")
    return f"<ul>{''.join(items)}</ul>"


# --- The whole log ----------------------------------------------------------------------------


def _log_section(rows: list[LogRow], links: report.ReportLinks) -> Section:
    """Every row of the log in a table, after a filter for each of `FILTERS`."""
    replaced_by = _replaced_by(rows)
    # Object cells, so a row number stays whole beside the rows that have none.
    table = pd.DataFrame([_cells_of(row, replaced_by.get(row.number), links) for row in rows],
                         dtype=object)
    row_data = [_row_data_of(row) for row in rows]
    count = number_text(len(rows))
    finding = (f'<p class="log-filters">{"".join(_filter_html(name, rows) for name in FILTERS)}'
               f'</p><p id="log-shown" aria-live="polite">Showing {count} of {count} rows</p>'
               f'<div class="table-scroll">{page.data_table(table, row_data=row_data)}</div>')
    how = ("<p>A filter leaves the rows that hold the value chosen, and several filters leave "
           "the rows that match them all. A row is never changed: one that a later row "
           "replaced no longer holds, and its last cell gives the later row's number. The "
           "column filter doesn't find a Proposal about several columns: look for its id under "
           "Proposal, among the rows of its action. What an answer such as yes or no means "
           "depends on the action: read it under What each action means. The Data packet's "
           "run-log.csv holds the same rows, with every parameter of each.</p>")
    return Section(key="log", label="The whole log", finding=finding, how_we_know=how)


def _cells_of(row: LogRow, replaced_by: int | None, links: report.ReportLinks
              ) -> dict[str, object]:
    """One row of the log's table, by its column's header."""
    model = page.HtmlCell(html=life_link(row.model, row.model)) if row.model else ""
    return {"row": row.number, "step": row.step, "Target": row.target, "model": model,
            "column": row.column, "dataset": row.dataset, "Proposal": _proposal_of(row),
            "action": _in_words(row.action), "who decided": row.by, "answer": row.answer,
            "reason": row.reason, "evidence": page.HtmlCell(html=_evidence_html(row, links)),
            "replaced by row": replaced_by}


def _row_data_of(row: LogRow) -> dict[str, str]:
    """The `data-` attributes of one row of the log's table: its number and what each filter
    reads."""
    return {"row": str(row.number)} | {name: getattr(row, name) for name in FILTERS}


def _replaced_by(rows: list[LogRow]) -> dict[int, int]:
    """The number of the row that replaced each row a later one did, by its own number."""
    return {row.replaces: row.number for row in rows if row.replaces is not None}


def _filter_html(name: str, rows: list[LogRow]) -> str:
    """The filter on the log's column `name`: every row, or those of one value it holds."""
    values = sorted({getattr(row, name) for row in rows} - {""})
    options = ['<option value="">all</option>']
    for value in values:
        shown = _in_words(value) if name == "action" else value
        options.append(f'<option value="{page.escaped_text(value)}">'
                       f"{page.escaped_text(shown)}</option>")
    return (f'<label>{FILTERS[name]} <select data-filter="{name}">{"".join(options)}</select>'
            "</label> ")


# --- Each model's life ------------------------------------------------------------------------


def _lives_sections(rows: list[LogRow], links: report.ReportLinks) -> list[Section]:
    """A section for each Target with the life of each of its models, in the order the log first
    names them."""
    lives: dict[str, dict[str, list[LogRow]]] = {}
    for row in rows:
        if row.model:
            lives.setdefault(row.target, {}).setdefault(row.model, []).append(row)
    replaced_by = _replaced_by(rows)
    intro = ("<p>Open a model to read every row the log holds of it, in order. A model is "
             "named by its identifier, which its Model card and the Leaderboard's file give "
             "too. After it comes what became of the model, where the log says. A step's "
             "parameters are its details, by their names in the log, and the Data packet's "
             "run-log-actions.csv says what each holds.</p>")
    sections = []
    for target, models in lives.items():
        place = _place_html(target, links)
        shown = [_life_html(model, own, replaced_by, links, place)
                 for model, own in models.items()]
        sections.append(report.section("lives", "each model's life", intro + "".join(shown),
                                       of=target))
    return sections


def _place_html(target: str, links: report.ReportLinks) -> str:
    """Where a life of a model of `target` ends: a link to the Target's Leaderboard, which the
    log doesn't repeat; empty where this run's packet holds none."""
    board = artifact_id_of(LEADERBOARD_PREFIX, target)
    if board not in links.artifacts:
        return ""
    return ("<p>Its place, where it has a rank, is on the Leaderboard "
            f"{report.citation_chips([board], links)}</p>")


def _outcome_of(rows: list[LogRow], replaced_by: dict[int, int]) -> str:
    """What became of the model whose `rows` these are, in words: the first of `_OUTCOMES` that
    still stands; empty where the log holds none."""
    standing = {row.action for row in rows if row.number not in replaced_by}
    for action in _OUTCOMES:
        if action in standing:
            return _in_words(action)
    return ""


def _life_html(model: str, rows: list[LogRow], replaced_by: dict[int, int],
               links: report.ReportLinks, place: str) -> str:
    """The life of `model`: each of its `rows` in order, then its `place`, folded under its
    identifier and what became of it."""
    outcome = _outcome_of(rows, replaced_by)
    title = f"{model}: {outcome}" if outcome else model
    steps = "".join(_life_step_html(row, replaced_by.get(row.number), links) for row in rows)
    named = page.escaped_text(model)
    # The anchor sits inside the closed section, so a link to it opens the section.
    life = f'<div id="{_LIFE}{named}" data-life="{named}"><ol>{steps}</ol>{place}</div>'
    return page.collapsed(title, life)


def _life_step_html(row: LogRow, replaced_by: int | None, links: report.ReportLinks) -> str:
    """One row of a model's life: what was decided and by whom, its reason, its evidence and,
    folded, its parameters."""
    decision = f"<b>{_in_words(row.action)}</b>, {_by_and_row(row)}"
    if replaced_by is not None:
        decision += f", replaced by row {number_text(replaced_by)}"
    given = "".join(f"<li>{page.escaped_text(f'{name}: {_value_text(value)}')}</li>"
                    for name, value in row.parameters.items())
    details = page.collapsed("Its parameters", f"<ul>{given}</ul>") if given else ""
    return (f'<li data-row="{row.number}">{decision}<p>{page.escaped_text(row.reason)} '
            f"{_evidence_html(row, links)}</p>{details}</li>")


def _value_text(value: object) -> str:
    """A parameter's value as the log holds it, with none said as empty."""
    if value is None or value == "":
        return "empty"
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _actions_section(rows: list[LogRow]) -> Section:
    """What each action the log holds means."""
    names = dict.fromkeys(row.action for row in rows)
    table = pd.DataFrame([(_in_words(name), name, ACTIONS[name].meaning) for name in names],
                         columns=["action", "its name in the log", "what it means"])
    return Section(key="actions", label="What each action means",
                   finding=f'<div class="table-scroll">{page.data_table(table)}</div>',
                   how_we_know="<p>The Data packet's run-log-actions.csv also says what each "
                               "parameter holds.</p>")
