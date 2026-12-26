"""The Evidence library: its sections, written from the run's results, indexed after the
Report's page breaks are known."""

import re
from dataclasses import replace

import pandas as pd

from . import page, report, report_pages
from .report_claims import one_sided_text
from .report_figures import artifact_table_html
from .report_results import (
    OPENINGS_ID, decision_of, ledger_entries_of, results_of, steps_lineage,
)
from .report_statements import value_text
from .artifacts import CHECK_METHOD
from .checkpoints import is_inner
from .effect_sizes import TWO_SIDED, direction_of
from .guide import anchor_of, entries_of, ANCHOR_PREFIX
from .run_log.lineage import lineage_of
from .model_cards import CARD_PREFIX
from .records import LedgerEntry, LineageEntry, StepInputs
from .report_evidence import Evidence
from .report_explore_cards import card_html, software_html
from .report_pages import Section, TopicPage, render_topic
from .report_topics import Topic
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .run_summary import INNER_LINE_WORK, now_and_earlier, operations_text, sizes_named
from .steps_effects import NETWORK_CARD_ID
from .steps_explore import PROFILE
from .text import duration_text, number_text, p_value_text
from .wording import count_of, level_words, sample_size_text, sentence_start

# The keys of the library's sections an export can share piece by piece: the Test ledger's
# pages (each key is this prefix followed by the page's first row number), the lineage and
# Methods.
LEDGER_KEY_PREFIX = "tests-"
LINEAGE_KEY = "lineage"
METHODS_KEY = "methods"
# The Test ledger's methods that record a data Decision, not a test: no guide entry.
DATA_CHECKS = (CHECK_METHOD,)
# Each kind of input a Run file names, and how the Report names it.
INPUT_WORDS = {"clean_datasets": "Clean datasets", "raw_data_sources": "Raw data",
               "batch_folders": "Batch folders", "derived_sets": "Derived sets",
               "causal_graphs": "Causal graphs"}


def _ledger_sections(inputs: StepInputs, links: report.ReportLinks,
                     method_entries: dict[str, str], preferred_page_mib: int) -> list[Section]:
    """Give even anonymous tests anchors. Break long tables only between complete rows."""
    entries = ledger_entries_of(inputs)
    if not entries:
        return [Section(key="ledger", label="Test ledger",
                        finding=_ledger_html([], links, method_entries, {}))]
    sections = []
    start = 0
    # Bound the temporary table and leave room for headings, navigation and links.
    batch_size = 256
    while start < len(entries):
        end = min(start + batch_size, len(entries))
        while True:
            local = replace(links, ledger_row_ids=links.ledger_row_ids[start:end])
            body = _ledger_html(entries[start:end], local, method_entries, {})
            if end == start + 1 or len(body.encode()) <= preferred_page_mib * 2**19:
                break
            batch_size = (end - start) // 2
            end = start + batch_size
        heading = f"Test ledger, rows {number_text(start + 1)} to {number_text(end)}"
        sections.append(Section(key=f"{LEDGER_KEY_PREFIX}{start + 1}", label=heading,
                                finding=body))
        start = end
    return sections


def _card_sections(links: report.ReportLinks) -> list[Section]:
    """Use the fitted design, falling back to the Target profile for older cards."""
    types = {item.data["target"]: item.data["target_type"]
             for item in links.artifacts.values() if item.id.startswith(f"{PROFILE}-")}
    sections = []
    for card in links.artifacts.values():
        if not card.id.startswith(f"{CARD_PREFIX}:"):
            continue
        if card.id.startswith(f"{NETWORK_CARD_ID}-"):
            body = (f"<p>{page.escaped_text(card.caption)} "
                    f"{report.citation_chips([card.id], links)}</p>")
        else:
            target = card.data["target"]
            kind = card.data.get("design", {}).get("target_type", types.get(target))
            body = card_html(card, links, kind)
        sections.append(Section(key=f"card:{card.id}", label=card.title, finding=body))
    return sections


def _dependencies(section: Section, links: report.ReportLinks) -> tuple[str, ...]:
    """Include the linked packet files and shared explanations in selective exports."""
    requires = report_pages.CITED.findall(section.finding)
    if section.key.startswith("card:"):
        requires.append(section.key.removeprefix("card:"))
    if section.key == "run-summary" and RUN_SUMMARY_ID in links.artifacts:
        requires.append(RUN_SUMMARY_ID)
    for anchor in report.RAIL_LINK.findall(section.finding):
        if anchor.startswith(("lineage-", "guide-")):
            requires.append(anchor)
    return tuple(dict.fromkeys(requires))


def library_fragments(key: str, body: str) -> dict[str, str]:
    """The smallest independently shareable elements inside a library section."""
    if key.startswith(LEDGER_KEY_PREFIX):
        pattern = r'<tr id="(ledger-[^"]+)"[^>]*>.*?</tr>'
    elif key == LINEAGE_KEY:
        pattern = (r'<details class="collapsed"><summary>Lineage of [^<]*</summary>'
                   r'<div id="(lineage-[^"]+)">.*?</details>')
    elif key == METHODS_KEY:
        pattern = r'<section id="(guide-[^"]+)">.*?</section>'
    else:
        return {}
    pieces = {match[1]: match.group() for match in re.finditer(pattern, body, re.DOTALL)}
    if list(pieces) != _anchors(body):
        raise ValueError(f"Cannot isolate the evidence in {key}")
    return pieces


def _anchors(body: str) -> list[str]:
    return re.findall(r' id="((?:guide-|lineage-|ledger-)[^"]+)"', body)


def selected_body(html: str, key: str, included: dict[str, Evidence]) -> str:
    """Only keep the cited rows and explanations of shared library sections."""
    start = f'<section id="{page.escaped_text(key)}"><h2>'
    body = html.partition(start)[2].partition("</h2>\n")[2]
    # Methods is last and contains nested guide sections.
    if key == METHODS_KEY:
        body, end, _ = body.rpartition("\n</section>\n")
    else:
        body, end, _ = body.partition("\n</section>\n")
    if not end:
        raise ValueError(f"Missing library section {key}")
    fragments = library_fragments(key, body)
    retained = "".join(html for anchor, html in fragments.items() if anchor in included)
    if key.startswith(LEDGER_KEY_PREFIX):
        _, wrapper, table = body.partition('<div class="table-scroll">')
        header, opening, rows = table.partition("<tbody>")
        _, closing, footer = rows.partition("</tbody>")
        if not retained or not wrapper or not opening or not closing:
            raise ValueError(f"Cannot isolate the requested tests in {key}")
        return ("<p>Tests cited by the shared findings.</p>"
                f"{wrapper}{header}{opening}{retained}{closing}{footer}")
    if fragments:
        if not retained:
            raise ValueError(f"Cannot isolate the requested entries in {key}")
        return retained
    return body


def _indexed_pages(topic: Topic, sections: list[Section], links: report.ReportLinks,
                   assets: report_pages.PageAssets,
                   preferred_page_mib: int, warning_page_mib: int
                   ) -> tuple[list[TopicPage], list[Evidence]]:
    """Reflow with resolved links until their destination filenames stop changing."""
    anchors = {}
    for section in sections:
        anchors[section.key] = _anchors(section.finding)
    destinations = {}

    def resolve(match: re.Match[str]) -> str:
        anchor = match.group(1)
        return f'href="{destinations.get(anchor, "")}#{anchor}"'

    # Start with the shortest links. Longer names can only push sections later.
    while True:
        linked = [replace(item, finding=report.RAIL_LINK.sub(resolve, item.finding))
                  for item in sections]
        pages = render_topic(topic, context="", sections=linked, assets=assets,
                             preferred_page_mib=preferred_page_mib,
                             warning_page_mib=warning_page_mib)
        filenames = {}
        for part in pages:
            filenames.update(dict.fromkeys(part.section_keys, part.filename))
        resolved = {}
        for key, ids in anchors.items():
            resolved.update(dict.fromkeys(ids, filenames[key]))
        if resolved == destinations:
            break
        destinations = resolved

    entries = []
    for section in sections:
        key = section.key
        filename = filenames[key]
        fragments = library_fragments(key, section.finding)
        entries.append(Evidence(key=key, label=section.label,
                                requires=(*fragments, *_dependencies(section, links)),
                                destination=f"{filename}#{key}"))
        for anchor in anchors[key]:
            fragment = replace(section, key=anchor, finding=fragments[anchor])
            entries.append(Evidence(key=anchor, destination=f"{filename}#{anchor}",
                                    requires=_dependencies(fragment, links)))

    return pages, entries


def library_pages(inputs: StepInputs, links: report.ReportLinks, *,
                  method_entries: dict[str, str], versions: dict[str, str],
                  preferred_page_mib: int,
                  assets: report_pages.PageAssets = report_pages.PageAssets(),
                  warning_page_mib: int = report_pages.REPORT_DEFAULTS["warning_page_mib"],
                  lineage: list[LineageEntry] | None = None,
                  rows_dropped: list[tuple[str, int, int, str]] | None = None,
                  generation_html: str = "",
                  guide_keys: tuple[str, ...] = ()) -> tuple[list[TopicPage], list[Evidence]]:
    """Include the Topics' guide keys (such as guide-hedges-g) before pagination. `versions` are
    the Data packet's (`run_summary.software_versions`, by name), for the Software list."""
    if rows_dropped is None:
        rows_dropped = []
    if lineage is None:
        lineage = steps_lineage(inputs)
    sections = [
        Section(key=LINEAGE_KEY, label="Where each column came from",
                finding=_lineage_html(links, lineage, "column")),
        Section(key="inputs", label="What the run read",
                finding=_what_it_read_html(inputs, links, rows_dropped)),
        Section(key="run-summary", label="Run summary",
                finding=generation_html + _run_summary_html(links, versions)),
        *_card_sections(links),
        *_ledger_sections(inputs, links, method_entries, preferred_page_mib)]
    linked = [key.removeprefix(ANCHOR_PREFIX) for key in guide_keys]
    for section in sections:
        linked.extend(report.GUIDE_LINK.findall(section.finding))
    sections.append(Section(key=METHODS_KEY, label="Methods",
                            finding=_methods_html(linked, links)))
    topic = Topic(key="library", name="Evidence library", question="",
                  sections=tuple(section.key for section in sections))
    return _indexed_pages(topic, sections, links, assets, preferred_page_mib, warning_page_mib)


# --- The library's sections, written from the run's results ----------------------------------


def _read_text(inputs: StepInputs) -> str:
    """The sentence naming each input the run read, from its Run file, escaped."""
    named = inputs.run_file.get("inputs", {})
    parts = []
    for key, words in INPUT_WORDS.items():
        if named.get(key):
            parts.append(f"{words}: {', '.join(named[key])}")
    if not parts:
        return "The Run file names no input."
    return page.escaped_text(f"This run read {'; '.join(parts)}.")


def _lineage_html(links: report.ReportLinks, lineage: list[LineageEntry], lineage_of_what: str
                  ) -> str:
    """Each Predictor's Lineage, collapsed, at the anchor its links open: each step that made
    it from its Raw data columns, with its reason, evidence and Decision. `lineage_of_what`
    is the word for what the Predictors are, such as "Predictor"."""
    shown = [f"<p>Each {page.escaped_text(lineage_of_what)}'s steps from its Raw data "
             "columns, with the reason for each, its evidence and the Decision on it. Open "
             "one to read it.</p>"]
    for predictor in links.predictors:
        items = [_lineage_item(entry, links) for entry in lineage_of(lineage, predictor)]
        steps = "<p>No step is recorded as changing it: it is used as it was read.</p>"
        if items:
            steps = f'<ol class="lineage">{"".join(items)}</ol>'
        # The anchor sits inside the closed section, so a link to it opens the section.
        shown.append(f'<details class="collapsed"><summary>Lineage of '
                     f"{page.escaped_text(predictor)}</summary>"
                     f'<div id="{report.lineage_anchor_of(predictor)}">{steps}</div></details>')
    return "\n".join(shown)


def _lineage_item(entry: LineageEntry, links: report.ReportLinks) -> str:
    """One step of a Lineage: its title, the column it made, its reason, the columns it was
    made from, its Decision and its evidence."""
    title = links.step_titles.get(entry.step, entry.step.replace("_", " "))
    if entry.decision_id is not None and entry.decision_id.startswith("interaction:"):
        title = "Models step"
    left = ""
    if entry.left_as_it_was:
        left = " (left as it was)"
    decision = ""
    if entry.decision_id is not None:
        decision = f" Decision: <code>{page.escaped_text(entry.decision_id)}</code>"
        if entry.accepted_in_bulk:
            decision += ", accepted in bulk"
        decision += "."
    evidence = ""
    if entry.artifact_id in links.artifacts:
        evidence = f" Evidence: {report.citation_chips([entry.artifact_id], links)}"
    elif entry.artifact_id is not None:
        evidence = (f" Evidence: <code>{page.escaped_text(entry.artifact_id)}</code>, in the "
                    "Data packet of the run that made it.")
    return (f"<li><b>{page.escaped_text(sentence_start(title))}</b>{left}, making "
            f"<code>{page.escaped_text(entry.column)}</code>: "
            f"{page.escaped_text(entry.reason.rstrip('.'))}. Made from "
            f"{page.escaped_text(', '.join(entry.raw_columns))}.{decision}{evidence}</li>")


def _what_it_read_html(inputs: StepInputs, links: report.ReportLinks,
                       rows_dropped: list[tuple[str, int, int, str]]) -> str:
    """What every Report shows: what the run read, the rows dropped at each step
    and why, every Decision, every sample with its size and seed, and how many times the
    Confirmation part was opened."""
    return (f"<p>{_read_text(inputs)}</p>"
            f"<h3>Rows dropped</h3>{_rows_dropped_html(inputs, rows_dropped)}"
            f"<h3>Every Decision</h3>{_decisions_html(inputs)}"
            f"<h3>Samples</h3>{_samples_html(inputs, links)}"
            f"<h3>The Confirmation part</h3>{_openings_html(links)}")


def _rows_dropped_html(inputs: StepInputs, rows_dropped: list[tuple[str, int, int, str]]
                       ) -> str:
    """A table of each drop of rows: each Cleaning script's, then `rows_dropped`."""
    drops = []
    for result in results_of(inputs).values():
        for script in result.cleaning_scripts:
            drops.append((f"Cleaning script {script.file_name}", script.rows_in,
                          script.rows_out, f"dropped by the Cleaning script for "
                          f"{script.raw_source}; its code says why"))
    drops += rows_dropped
    if not drops:
        return "<p>No step of this run reported dropping a row.</p>"
    table = pd.DataFrame(drops, columns=["step", "rows in", "rows out", "why"])
    table.insert(3, "rows dropped", table["rows in"] - table["rows out"])
    return f'<div class="table-scroll">{page.data_table(table)}</div>'


def _decisions_html(inputs: StepInputs) -> str:
    """A table of every Decision the Run file holds, and how many were accepted in bulk."""
    decisions = [decision_of(proposal_id, inputs)
                 for proposal_id in inputs.run_file.get("decisions", {})]
    if not decisions:
        return "<p>No Decision has been made in this run.</p>"
    rows = []
    for decision in decisions:
        new_value = ""
        if decision.answer == "change":
            new_value = value_text(decision.new_value)
        how = "one by one"
        if decision.made_in_bulk:
            how = "in bulk, by run.accept_all()"
        if decision.stale:
            how += "; stale, asked again"
        rows.append((decision.proposal_id, decision.answer, new_value, decision.reason,
                     decision.date, how))
    table = pd.DataFrame(rows, columns=["Proposal", "answer", "new value", "reason", "date",
                                        "how"])
    bulk = len([decision for decision in decisions if decision.made_in_bulk])
    verb = "were"
    if bulk == 1:
        verb = "was"
    return (f'<div class="table-scroll">{page.data_table(table)}</div>'
            f"<p>{count_of(bulk, 'Decision')} {verb} accepted in bulk, by "
            "<code>run.accept_all()</code>.</p>")


def _samples_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each sample a step drew, with its step, size, population, method and seed."""
    items = []
    for name, result in results_of(inputs).items():
        title = links.step_titles.get(name, name.replace("_", " "))
        for sample in result.samples:
            items.append(f"<li>{page.escaped_text(sentence_start(title))} step: "
                         f"{page.escaped_text(sample_size_text(sample))}</li>")
    if not items:
        return "<p>No step drew a sample: each read every row it names.</p>"
    return f"<ul>{''.join(items)}</ul>"


def _openings_html(links: report.ReportLinks) -> str:
    """How many times the Confirmation part was opened for each Target or Batch folder, with
    a notice where it was opened more than the once it is meant for."""
    if OPENINGS_ID not in links.artifacts:
        return "<p>The runner's record of the Confirmation part wasn't given.</p>"
    openings = links.artifacts[OPENINGS_ID].data
    if len(openings) == 0:
        return "<p>The Confirmation part was not opened in this run.</p>"
    shown = []
    for piece, count in openings["piece"].value_counts(sort=False).items():
        times = count_of(int(count), "time")
        if count > 1:
            shown.append(f'<p class="notice">For {page.escaped_text(str(piece))}, the '
                         f"Confirmation part was opened {times}. It is meant to be opened "
                         "once, to confirm: a score from a later opening may follow choices "
                         "made after seeing the first, so it can't be read as a fair "
                         "check.</p>")
        else:
            shown.append(f"<p>For {page.escaped_text(str(piece))}, the Confirmation part was "
                         f"opened {times}.</p>")
    return f"{''.join(shown)}{report.citation_chips([OPENINGS_ID], links)}"


def _run_summary_html(links: report.ReportLinks, versions: dict[str, str]) -> str:
    """The Run summary, from the runner's record: the run as it is now, then earlier lines,
    collapsed, in words (`_run_summary_table`); each size its costs name; the
    software's `versions`, with what the less usual names mean."""
    lines_html = "<p>The runner's Run summary wasn't given.</p>"
    if RUN_SUMMARY_ID in links.artifacts:
        artifact = links.artifacts[RUN_SUMMARY_ID]
        lines = artifact.data
        now, earlier = now_and_earlier(lines)
        now_count, held = count_of(len(now), "line"), ""
        shown = replace(artifact, data=_run_summary_table(now))
        opened = page.collapsed(f"Open the {now_count} of the Run summary",
                                artifact_table_html(shown))
        if len(earlier):
            earlier_count = count_of(len(earlier), "earlier line")
            held = f": {now_count} for the run as it is now and {earlier_count}"
            opened += page.collapsed(f"Open the {earlier_count}, from sittings before the one "
                                     "that last ran each piece", '<div class="table-scroll">'
                                     f"{page.data_table(_run_summary_table(earlier))}</div>")
        sizes = "".join(f"<li><code>{page.escaped_text(name)}</code>: "
                        f"{page.escaped_text(meaning)}</li>"
                        for name, meaning in sizes_named(lines["big_o"].tolist()))
        lines_html = (
            "<p>When each step of this run started and ended, how long it took and Python's "
            "memory peak while it ran: one line for each piece of each step and for each "
            f"part a long piece counts inside it, {count_of(len(lines), 'line')} in "
            f"{count_of(lines['sitting'].nunique(), 'sitting')}{held}. Each piece's line shows "
            "the step's stated cost, the Toolbox's own big O formula for its work, filled in "
            "with this run's sizes, and the operations that formula estimates. The lines "
            "inside the piece point to that total. The seconds show what happened in this "
            "run. For a larger run, use the sizes in each formula "
            "to see how its work changes. A step whose formula needs a size the Toolbox "
            "couldn't read names that size as not known, and its operations aren't counted."
            f"</p>{opened}")
        if sizes:
            lines_html += f"<p>The sizes the stated costs name:</p><ul>{sizes}</ul>"
    return (f"{lines_html}<h3>Software</h3>{software_html(versions)}"
            "<p>The matrix library does the arithmetic on tables of numbers; numpy and scipy "
            "can each load their own. The processor code is the part of that library written "
            "for the type of processor the run used. The threads are how many calculations "
            "the library can run at the same time.</p>")


def _run_summary_table(lines: pd.DataFrame) -> pd.DataFrame:
    """The Run summary's lines as the page shows them: each step by its title, each sitting
    and count of work in words, and its rows by columns together, or "no Clean dataset read"
    where a piece read none (prepare reads Raw data). A loop over pieces, one line each."""
    return pd.DataFrame([_run_summary_cells(line) for line in lines.to_dict("records")])


def _run_summary_cells(line: dict[str, object]) -> dict[str, object]:
    """One line of the Run summary, `line`, as the page shows it."""
    size = "no Clean dataset read"
    if line["rows"] != 0:
        size = f"{number_text(line['rows'])} × {number_text(line['columns'])}"
    return {"Step": line["title"], "Piece": line["piece"],
            "Sitting": f"sitting {line['sitting']}", "Start (UTC)": line["start"],
            "End (UTC)": line["end"],
            "Seconds": page.HtmlCell(html=duration_text(line["seconds"], None),
                                     css_class="num"),
            "Memory peak (MiB)": line["memory_peak_mib"], "Rows × columns": size,
            "Stated cost": line["big_o"],
            "Operations": (INNER_LINE_WORK if is_inner(line["piece"])
                           else operations_text(line["operations"]))}


def _ledger_html(entries: list[LedgerEntry], links: report.ReportLinks,
                 method_entries: dict[str, str], context: dict[str, tuple[str, str]]) -> str:
    """The Test ledger: every test the run made, whether the Report shows its result or not,
    each with its method's guide link, its numbers and n, and each Run plan warning with the
    reason its Decision gave."""
    if not entries:
        return "<p>The run made no test.</p>"
    rows = [_ledger_row(entry, links, method_entries, context.get(entry.method))
            for entry in entries]
    methods = {entry.method for entry in entries}
    shared = "".join(f"<p>{page.escaped_text(short)} means {page.escaped_text(method)}. "
                     f"{page.escaped_text(note)}</p>"
                     for method, (short, note) in context.items() if method in methods)
    row_classes = [_ledger_row_class(entry) for entry in entries]
    table = page.data_table(pd.DataFrame(rows), row_classes=row_classes,
                            row_ids=links.ledger_row_ids, table_class="ledger")
    return ("<p>Every test the run made, whether the Report shows its result or not, and each "
            "Run plan warning with the reason its Decision gave. A test not shown is one no "
            "claim rests on; it was not left out for its p-value. Where an adjustment was "
            f"made, the adjusted p-value allows for the tests in its family: "
            f"{report.guide_link('holm', links)} for declared hypotheses and "
            f"{report.guide_link('benjamini-hochberg', links)} for exploratory tests.</p>"
            f"{shared}"
            f'<div class="table-scroll">{table}</div>')


def _ledger_row_class(entry: LedgerEntry) -> str:
    """A Test ledger row's class: a row with an estimate or a p-value shows numbers."""
    if entry.estimate is not None or entry.p_value is not None:
        return "ledger-row numbers"
    return "ledger-row"


def _ledger_row(entry: LedgerEntry, links: report.ReportLinks, method_entries: dict[str, str],
                context: tuple[str, str] | None,
                ) -> dict[str, page.HtmlCell]:
    """One row of the Test ledger, each cell its HTML, by its column; a row with an estimate
    or a p-value says its n."""
    n_cell = page.HtmlCell(html="")
    if entry.n is not None:
        n_cell = page.HtmlCell(html=f"n = {number_text(entry.n)}", css_class="n")
    estimate = ""
    if entry.estimate is not None:
        estimate = number_text(entry.estimate)
    if entry.interval is not None:
        low, high = entry.interval
        interval = f"{number_text(low)} to {number_text(high)}"
        if direction_of(entry.interval) != TWO_SIDED:
            interval = one_sided_text(entry.interval, links.level)
        estimate += f" ({interval})"
    target = ""
    if entry.target is not None:
        target = page.escaped_text(entry.target)
    shown = "Not shown"
    if entry.shown:
        shown = "Shown"
    short, note = entry.method, entry.note
    if context is not None:
        label, common = context
        if not entry.shown:
            short = label
        note = note.removesuffix(f". {common}")
    return {"Target": page.HtmlCell(html=target),
            "Method": _ledger_method_cell(entry.method, links, method_entries, short),
            "Columns": page.HtmlCell(html=report.columns_html(entry.columns, links)),
            "n": n_cell,
            f"Estimate ({level_words(links.level, 'interval')})": page.HtmlCell(
                html=page.escaped_text(estimate)),
            "p": page.HtmlCell(html=_p_text(entry.p_value)),
            "p, adjusted": page.HtmlCell(html=_p_text(entry.adjusted_p_value)),
            "In the Report": page.HtmlCell(html=shown),
            "Note": page.HtmlCell(html=page.escaped_text(note))}


def _ledger_method_cell(method: str, links: report.ReportLinks, method_entries: dict[str, str],
                        label: str,
                        ) -> page.HtmlCell:
    """The ledger's method cell: the method linking its guide entry; a data check, which
    records a Decision rather than a test, saying so; a method with no entry, unlinked."""
    if method in DATA_CHECKS:
        return page.HtmlCell(html=f"{page.escaped_text(method)}: a check on a column's role, "
                                  "not a test")
    entry = method_entries.get(method, method)
    if entry not in links.guide_titles:
        return page.HtmlCell(html=page.escaped_text(label), css_class="method")
    return page.HtmlCell(html=page.link_html(f"#{anchor_of(entry)}", label), css_class="method")


def _p_text(p_value: float | None) -> str:
    """An escaped p-value in a ledger cell, empty where there is none."""
    if p_value is None:
        return ""
    return page.escaped_text(p_value_text(p_value, label=False))


def _methods_html(linked: list[str], links: report.ReportLinks) -> str:
    """Copy the linked Statistics guide entries in first-use order from the version that ran."""
    names = [name for name in dict.fromkeys(linked) if name in links.guide_titles]
    if not names:
        return "<p>This Report links no Statistics guide entry.</p>"
    entries = "\n".join(entries_of(names))
    opened = page.collapsed(f"Open the {count_of(len(names), 'explanation')}", entries)
    return ("<p>Each method and idea this Report links, copied from the Statistics guide when "
            "the Report was written, so it matches the version of the Toolbox that ran.</p>"
            f"{opened}")
