"""The Topic "How this run decided", which every Workflow's Report shows from its run log
(`run_log`): the model picked for each Target, each dataset that Predictors were read from and
what was left out, with who decided and why;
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
from itertools import chain

import pandas as pd

from . import page, report
from .artifacts import artifact_id_of
from .charts_findings import CONTROL_CHART_WORDS
from .predict_script import scripts_html
from .records import LogRow, StepInputs
from .replay_recipe import scripts_text_of
from .report_pages import Section, page_pattern
from .report_topics import Contribution
from .run_log import ACTIONS
from .run_log.actions import PERSON, SEARCH_STEPS, TOOLBOX, log_contents_text
from .run_log.log import number_and_name_of, sources_of_link, standing_rows
from .run_file import SETTINGS
from .run_plan import LEADERBOARD_PREFIX, LEAVE_OUT_PREFIX
from .steps_explore_run_log_search import RANKED_BY
from .text import number_text, signed_number_text
from .wording import count_of, joined_as_list

KEY = "how_this_run_decided"
# What the Report of a run that holds no run log says of it.
NO_LOG = ("This run holds no run log, the list of decisions a run writes down. Runs before the "
          "run log was added wrote none.")
# What each of the page's filters is labelled, by the log's column it reads.
FILTERS = {"action": "Action", "target": "Target", "model": "Model", "column": "Column",
           "by": "Who decided"}
# The actions that leave something out, by what they leave out.
_LEFT_OUT = {"Models": ("model_dropped", "model_refused", "model_not_scored", "model_unranked"),
             "Columns": ("column_left_out", "columns_not_offered", "repeated_mark_left_out",
                         "left_out_by_graph", "predictor_removed"),
             "Datasets": ("dataset_left_out",),
             "Rows": ("rows_removed", "rows_left_out")}
# The actions whose `left_out` gives each column a measurement didn't read, with why.
_READS_PART_OF_THE_COLUMNS = ("pairs_ranked", "collinearity_measured")
# Who took an action, as a line names them.
_WHO = {PERSON: "person", TOOLBOX: "Toolbox"}
# What can become of a model, the one that says most first.
_OUTCOMES = ("model_picked", "model_dropped", "model_refused", "model_not_scored",
             "model_unranked", "model_kept")
# The parameters that name the columns a row about several is about.
_SEVERAL_COLUMNS = ("columns", "columns_dropped", "columns_left_out")
# The parameters that tell two rows of one action, Target and column apart, such as an
# exposure's estimates in each Segment, with how the table says each. One that holds several
# names, such as a measure's weekly series, says them all.
_TOLD_APART_BY = {"contrast_text": "{}", "term": "term {}", "series": "for the series {}",
                  "factor": "between the groups of {}", "modifier": "by {}",
                  "node": "at the Node {}", "segment": "for {}", "graph": "under {}",
                  "search": "in the search {}", "grouping_column": "by {}"}
# What each kind of test of Periods tested, as the table says it.
_PERIODS_TESTED = {"timeline": "Periods along the timeline",
                   "recurring": "Periods that recur each year",
                   "day_group": "groups of days of the week"}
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
    # The register holds the fits tried, and the log the steps of each search and the counts
    # behind each score: a thousand or more of each, where this page shows a run's choices.
    log = [row for row in links.log
           if row.action not in ("model_tried", "statistics_kept", *SEARCH_STEPS)]
    standing = standing_rows(log)
    sections = [_picked_section(standing, links), _linked_section(standing, links),
                _left_out_section(standing, links), _scripts_section(links),
                _contents_section(links.workflow), _log_section(log, links),
                *_lives_sections(log, links), _actions_section(log)]
    return [section for section in sections if section is not None]


CONTRIBUTION = Contribution(key=KEY, renderer=how_this_run_decided, required=())


def _picked_section(standing: list[LogRow], links: report.ReportLinks) -> Section | None:
    """The model picked for each Target; None where the log holds no pick."""
    picked = [row for row in standing if row.action == "model_picked"]
    if not picked:
        return None
    return Section(key="picked", label="The model picked for each Target, and why",
                   finding=_listed(picked, links))


def _linked_section(standing: list[LogRow], links: report.ReportLinks) -> Section | None:
    """Each dataset that columns were read from by a link; None where the log holds none."""
    used = [row for row in standing if row.action == "link_used"]
    if not used:
        return None
    note = ("<p>Each of these datasets gave columns to the rows that the run's models read, "
            "matched as its row says.</p>")
    return Section(key="linked", label="What was read from other datasets, and how",
                   finding=f"{note}{_listed(used, links)}")


def _left_out_section(standing: list[LogRow], links: report.ReportLinks) -> Section:
    """What still stands as left out: each model, column, dataset and group of rows."""
    parts = []
    for what, actions in _LEFT_OUT.items():
        rows = []
        for row in standing:
            if (row.action in actions
                    or (what == "Columns" and (_leaves_columns_out(row) or _not_read_by(row)))
                    or (what == "Rows" and _rows_out_of(row) > 0)):
                rows.append(row)
        if rows:
            note = ""
            if what == "Columns" and any(_makes_the_pruned_list(row) for row in rows):
                note = ("<p>Accepting a pruning Proposal only makes the pruned list of "
                        "Predictors, which leaves its column out. A model fitted on another "
                        "list can still read the column, and that can be the model picked."
                        "</p>")
            if any("columns_left_out" in row.parameters for row in rows):
                note += ("<p>What the search chose leaves a column out only for the models "
                         "that read that choice. Another model can still read it.</p>")
            if any(row.action == "rows_removed" for row in rows):
                note = "<p>A row removed for several reasons is counted under each.</p>"
            parts.append(f"<h3>{what}</h3>{note}{_listed(rows, links)}")
    if not parts:
        parts = ["<p>The log holds no row that leaves out a model, a column, a dataset or "
                 "rows.</p>"]
    return Section(key="left_out", label="What was left out, by whom and why",
                   finding="".join(parts))


def _scripts_section(links: report.ReportLinks) -> Section | None:
    """The Replay scripts of a run's estimates; None for a run of another Workflow."""
    paragraphs = scripts_text_of(links)
    if not paragraphs:
        return None
    return Section(key="scripts", label="Make the numbers again",
                   finding="".join(f"<p>{page.escaped_text(each)}</p>" for each in paragraphs))


def _rows_cleaned_out_of(row: LogRow) -> int:
    """How many rows the Cleaning script that `row` is about dropped; 0 for any other row."""
    if row.action != "cleaning_script_run":
        return 0
    return int(row.parameters["rows_in"]) - int(row.parameters["rows_out"])


def _rows_out_of(row: LogRow) -> int:
    """How many rows the choice of `row` left out where its action alone doesn't say it did: a
    Cleaning script's, or those a search for unusual rows couldn't score."""
    if row.action == "unusual_rows_marked":
        # A log of an earlier version doesn't say how many.
        return int(row.parameters.get("rows_left_out", 0))
    return _rows_cleaned_out_of(row)


def _not_read_by(row: LogRow) -> dict[str, str]:
    """Each column the measurement of `row` didn't read, with why; none for any other row."""
    if row.action not in _READS_PART_OF_THE_COLUMNS:
        return {}
    return dict(row.parameters["left_out"])


def _leaves_columns_out(row: LogRow) -> bool:
    """Whether `row` is a person's answer that lets a Proposal to leave columns out go ahead, or
    a choice of the search that leaves some out."""
    if row.action in _WENT_AHEAD:
        return str(row.parameters["proposal"]).startswith(_LEAVES_COLUMNS_OUT)
    return bool(row.parameters.get("columns_left_out"))


def _makes_the_pruned_list(row: LogRow) -> bool:
    """Whether `row` is a person's answer that lets a pruning Proposal go ahead."""
    return row.action in _WENT_AHEAD and _proposal_of(row).startswith("prune:")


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


def _columns_of(row: LogRow) -> list[str]:
    """The columns `row` is about, where it is about several: those read from another dataset by
    the names they have on the Target's rows."""
    if row.action == "link_used":
        return list(sources_of_link(row.parameters))
    return list(chain.from_iterable(row.parameters.get(name, []) for name in _SEVERAL_COLUMNS))


def _details_of(row: LogRow) -> str:
    """Which estimate, test or check `row` is about, in words, where its Target and column don't
    say: "site north rather than site south, at the Node orders, for every Unit, under
    causal-graph-1". Empty for any other row."""
    said = []
    for first, second in (("first_node", "second_node"), ("first", "second")):
        if first in row.parameters:
            said.append(f"{row.parameters[first]} and {row.parameters[second]}")
    if row.action == "periods_tested":
        said.append(_PERIODS_TESTED[row.parameters["kind"]])
    if row.action == "column_charted":
        said.append(f"on the {CONTROL_CHART_WORDS[row.parameters['chart']]} along "
                    f"{row.parameters['date_column']}")
    if "earlier" in row.parameters:
        said.append(f"{row.parameters['measure']}, Period {row.parameters['earlier']} to "
                    f"Period {row.parameters['later']}")
    # A Segment's name says its Grouping column too.
    said += [words.format(_names_text(row.parameters[name]))
             for name, words in _TOLD_APART_BY.items() if row.parameters.get(name)
             and not (name == "grouping_column" and row.parameters.get("segment"))]
    if "groups" in row.parameters:
        said.append(f"comparing {' with '.join(row.parameters['groups'])}")
    return ", ".join(said)


def _names_text(value: object) -> str:
    """The text of one name, or of a list of them as a sentence lists them."""
    return joined_as_list(value) if isinstance(value, list) else str(value)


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
    """What `row` is about: its model, its column, the dataset it reads columns from, the
    columns it leaves out, its dataset, or else the Proposal; empty where it is about none of
    them."""
    if row.model:
        return life_link(row.model, row.model)
    if row.column:
        return page.escaped_text(row.column)
    if _columns_of(row) and row.action != "link_used":
        return page.escaped_text(joined_as_list(_columns_of(row)))
    if row.dataset:
        return page.escaped_text(row.dataset)
    return page.escaped_text(_proposal_of(row) or row.parameters.get("script", ""))


def _listed(rows: list[LogRow], links: report.ReportLinks) -> str:
    """Each of `rows` as a line: what it is about, what was decided and by whom, then its reason
    and its evidence. What the rows say of one model is one line, and so is what they say of one
    Proposal: the column it left out, and the person's answer."""
    names = _full_names_in(links.log)
    lines: dict[object, list[LogRow]] = {}
    for row in rows:
        # A model picked for several classes is a pick for each.
        about = row.number
        if row.action in _OUTCOMES and row.action != "model_picked":
            about = (row.target, row.model)
        elif _proposal_of(row):
            about = _proposal_of(row)
        lines.setdefault(about, []).append(row)
    return f"<ul>{''.join(_line_html(line, names, links) for line in lines.values())}</ul>"


def _full_names_in(log: list[LogRow]) -> dict[str, str]:
    """The number and full name of each model that a fit of `log` gives them, by the model's
    identifier."""
    return {row.model: number_and_name_of(row.parameters["fit"], row.parameters["full_name"])
            for row in log if row.action == "model_fitted" and "fit" in row.parameters}


def _line_html(rows: list[LogRow], names: dict[str, str], links: report.ReportLinks) -> str:
    """The line of `_listed` for `rows`, which are about one thing. A model with a full name in
    `names` has it after its identifier."""
    if len(rows) > 1:
        # What says most comes first.
        rows = sorted(rows, key=lambda row: (*_OUTCOMES, "column_left_out", *_WENT_AHEAD
                                             ).index(row.action))
    said = _parts_html(rows[0])
    if rows[0].model in names:
        said[0] = f"{said[0]} ({page.escaped_text(names[rows[0].model])})"
    for other in rows[1:]:
        said.append(f"and {_in_words(other.action)}, {_by_and_row(other)}")
    why = []
    for each in rows:
        why.append(each.reason)
        why += [f"{column} wasn't read: {reason}"
                for column, reason in _not_read_by(each).items()]
    reasons = page.escaped_text(" ".join(why))
    evidence = " ".join(dict.fromkeys(_evidence_html(each, links) for each in rows))
    return f"<li>{', '.join(said)}: {reasons} {evidence}</li>"


def _rows_gone_html(row: LogRow) -> list[str]:
    """How many rows the choice of `row` took out of the data, and why or from where; empty
    where it took none."""
    if row.action == "rows_removed":
        count = count_of(row.parameters["rows"], "row")
        return [f"{count}, reason: {page.escaped_text(row.parameters['cause'])}"]
    if _rows_cleaned_out_of(row) > 0:
        return [f"{count_of(_rows_cleaned_out_of(row), 'row')} dropped from "
                f"{page.escaped_text(row.parameters['source'])}"]
    if row.action == "unusual_rows_marked":
        return [f"{count_of(_rows_out_of(row), 'row')} not scored in the search for "
                "unusual rows, for a value missing"]
    return []


def _parts_html(row: LogRow) -> list[str]:
    """What the line of `row` says before its reason, part by part."""
    about = _about_html(row)
    parts = [f"<b>{about}</b>"] if about else []
    if row.target:
        parts.append(f"Target {page.escaped_text(row.target)}")
    if row.parameters.get("class"):
        parts.append(f"class {page.escaped_text(row.parameters['class'])}")
    if "columns_dropped" in row.parameters:
        parts.append(f"Proposal {page.escaped_text(_proposal_of(row))}")
    if row.parameters.get("family"):
        parts.append(f"for the {page.escaped_text(row.parameters['family'])} Family")
    elif row.parameters.get("stand_in"):
        parts.append(f"for {page.escaped_text(row.parameters['stand_in'])}")
        if row.action == "search_option_chosen":
            parts[-1] = f"{parts[-1]} and the models that take its choice"
    parts.append(_in_words(row.action))
    parts += _rows_gone_html(row)
    if "columns_left_out" in row.parameters:
        parts.append(f"chosen: {page.escaped_text(row.answer)}")
    if "new_value" in row.parameters:
        new_value = _value_text(row.parameters["new_value"])
        # A pruning Proposal's new value is what stays, here among what was left out.
        kept = ", the columns to keep" if _proposal_of(row).startswith("prune:") else ""
        parts.append(f"new value {page.escaped_text(new_value)}{kept}")
    return [*parts, _by_and_row(row)]


# --- The whole log ----------------------------------------------------------------------------


def _log_section(rows: list[LogRow], links: report.ReportLinks) -> Section:
    """Every row of the log in a table, after a filter for each of `FILTERS`."""
    replaced_by = _replaced_by(rows)
    # Object cells, so a row number stays whole beside the rows that have none.
    table = pd.DataFrame([_cells_of(row, replaced_by.get(row.number), links) for row in rows],
                         dtype=object)
    details = ""
    if not table["details"].any():
        table = table.drop(columns="details")
    else:
        details = (" The details say which estimate, test or check a row is about, where the "
                   "Target and the column don't.")
    row_data = [_row_data_of(row) for row in rows]
    count = number_text(len(rows))
    finding = (f'<p class="log-filters">{"".join(_filter_html(name, rows) for name in FILTERS)}'
               f'</p><p id="log-shown" aria-live="polite">Showing {count} of {count} rows</p>'
               f'<div class="table-scroll">{page.data_table(table, row_data=row_data)}</div>')
    how = ("<p>A filter leaves the rows that hold the value chosen, and several filters leave "
           "the rows that match them all. A row is never changed: one that a later row "
           "replaced no longer holds, and its last cell gives the later row's number. The "
           "column filter also finds the rows about several columns, such as a choice that "
           f"left some out.{details} What an answer such as yes or no means "
           "depends on the action: read it under What each action means. The Data packet's "
           "run-log.csv holds the same rows, with every parameter of each, a row for each "
           "model an explore run tried, which its model-register.csv lists by number, and a "
           "row for each step of its search.</p>")
    return Section(key="log", label="The whole log", finding=finding, how_we_know=how)


def _cells_of(row: LogRow, replaced_by: int | None, links: report.ReportLinks
              ) -> dict[str, object]:
    """One row of the log's table, by its column's header."""
    model = page.HtmlCell(html=life_link(row.model, row.model)) if row.model else ""
    columns = row.column
    if not columns and _columns_of(row):
        columns = joined_as_list(_columns_of(row))
    return {"row": row.number, "step": row.step, "Target": row.target, "model": model,
            "column": columns, "details": _details_of(row), "dataset": row.dataset,
            "Proposal": _proposal_of(row),
            "action": _in_words(row.action), "who decided": row.by, "answer": row.answer,
            "reason": row.reason, "evidence": page.HtmlCell(html=_evidence_html(row, links)),
            "replaced by row": replaced_by}


def _row_data_of(row: LogRow) -> dict[str, str]:
    """The `data-` attributes of one row of the log's table: its number and what each filter
    reads."""
    data = {"row": str(row.number)} | {name: getattr(row, name) for name in FILTERS}
    if _columns_of(row):
        data["columns"] = json.dumps(_columns_of(row), ensure_ascii=False)
    return data


def _replaced_by(rows: list[LogRow]) -> dict[int, int]:
    """The number of the row that replaced each row a later one did, by its own number."""
    return {row.replaces: row.number for row in rows if row.replaces is not None}


def _filter_html(name: str, rows: list[LogRow]) -> str:
    """The filter on the log's column `name`: every row, or those of one value it holds."""
    values = {getattr(row, name) for row in rows} - {""}
    if name == "column":
        values.update(chain.from_iterable(map(_columns_of, rows)))
    options = ['<option value="">all</option>']
    for value in sorted(values):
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
             "too. After it comes what became of the model, where the log says. A life opens "
             "on the model's number and full name, its settings and its score. A step's "
             "parameters are the same details by their names in the log, and the Data packet's "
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
    life = (f'<div id="{_LIFE}{named}" data-life="{named}">{_in_short_html(rows, replaced_by)}'
            f"{scripts_html(model, links)}<ol>{steps}</ol>{place}</div>")
    return page.collapsed(title, life)


def _in_short_html(rows: list[LogRow], replaced_by: dict[int, int]) -> str:
    """What a life of the model whose `rows` these are opens on, from the rows that still stand:
    its number and full name, what it reads, its settings and its scores."""
    said = []
    for row in rows:
        if row.number in replaced_by:
            continue
        if row.action == "model_fitted":
            if "fit" in row.parameters:
                said.append(number_and_name_of(row.parameters["fit"],
                                               row.parameters["full_name"]))
            read = row.parameters["predictors"]
            said.append(f"Reads: {joined_as_list(read) if read else 'no Predictor'}")
            said.append(f"Settings: {_settings_text(row)}")
        elif row.action == "model_scored" and row.parameters["part"] == "validation":
            score = _ranking_score_text(row.parameters["scores"])
            if score:
                said.append(f"Score that ranks it, on Validation: {score}")
        elif row.parameters.get("gain") is not None:
            held = [signed_number_text(row.parameters[name])
                    for name in ("gain", "gain_low", "gain_high")
                    if row.parameters[name] is not None]
            interval = f" (interval {held[1]} to {held[2]})" if len(held) == 3 else ""
            said.append("Gain over the baseline on Validation, which decided whether the "
                        f"search kept it: {held[0]}{interval}")
    items = "".join(f"<li>{page.escaped_text(line)}</li>" for line in said)
    return f"<ul>{items}</ul>" if items else ""


def _settings_text(fitted: LogRow) -> str:
    """The settings of the model whose fit `fitted` is, as a Report names them: those that
    differ from their defaults first."""
    vetted = SETTINGS.get(fitted.parameters["row"], {})
    changed, at_default = [], []
    for name, value in fitted.parameters["settings"].items():
        if name not in vetted:
            changed.append(f"{name} {_value_text(value)}")
        elif value == vetted[name].default:
            at_default.append(vetted[name].shown_as(value))
        else:
            changed.append(f"{vetted[name].shown_as(value)} (the default is "
                           f"{vetted[name].default_text})")
    balance = fitted.parameters.get("class_balance")
    unknown = "" if balance is not None else (
        "the run log doesn't say how its classes were balanced, but its other settings are "
        "known")
    if balance not in (None, "none"):
        changed.append(f"classes balanced by {balance}")
    if fitted.parameters["reads_interactions"]:
        changed.append("with interactions")
    if not changed and not at_default:
        return f"{unknown}: it has none to choose" if unknown else "it has none to choose"
    kept = f"at the default, {joined_as_list(at_default)}" if at_default else ""
    return "; ".join(filter(None, [joined_as_list(changed) if changed else "", kept,
                                   unknown]))


def _ranking_score_text(scores: list[dict[str, object]]) -> str:
    """The score that ranks a model among its `scores`, with its interval, for each class where
    a Target has several; empty where it has none."""
    by_class: dict[str, dict[str, float]] = {}
    for score in scores:
        by_class.setdefault(score.get("class", ""), {})[score["measure"]] = score["value"]
    texts = []
    for label, held in by_class.items():
        for column, words, _ in RANKED_BY:
            if column not in held:
                continue
            text = f"{words} {number_text(held[column])}"
            if {f"{column}_low", f"{column}_high"} <= held.keys():
                text = (f"{text} (interval {number_text(held[f'{column}_low'])} to "
                        f"{number_text(held[f'{column}_high'])})")
            texts.append(f"{text} for {label}" if label else text)
            break
    return "; ".join(texts)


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
