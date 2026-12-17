"""Each Target in effects' Report: its estimates across graphs and named Segments drawn, the
graph's evaluation with its Markov blankets and Bayesian network, the what-if rows, the
estimates the data contradicts, and Confirmation's consistency.
"""

from __future__ import annotations

import pandas as pd

from . import page
from .artifacts import artifact_id_of
from .charts_findings import effects_chart
from .effects_models import EVERY_UNIT, effects_table_of
from .intervals import level_text
from .records import ArtifactData, Claim
from .report import (
    ReportLinks, citation_chips, claim_html, drawn_from, effect_ledger_id_of, add_figure,
    guide_link, predictor_link, target_anchor_of,
)
from .report_effects_read import _Read, _graph_version_id_of
from .steps_effects import (
    BLANKETS_ID, GRAPH_CHECK_ID, CONSISTENT, NETWORK_CARD_ID, NETWORK_SCORE_ID,
)
from .text import number_text, percent_text
from .units import REACHED_THE_END
from .wording import banned_phrases_in, count_of, graph_conditional_sentence, level_words


BLANKET_ENTRY = "markov-blanket"


NETWORK_ENTRY = "bayesian-network-on-the-drawn-graph"


WHAT_IF_ENTRY = "what-if"


WHAT_IF_ROWS_SHOWN = 20


EFFECT_ENTRY = "total-effect-model"


def _target_html(read: _Read, target: str, links: ReportLinks) -> str:
    """Compare estimates across graphs and named Segments for one Target."""
    rows = read.effects[read.effects["target"] == target]
    every_unit = rows[rows["segment"] == EVERY_UNIT]
    shown = []
    if target == REACHED_THE_END:
        last = read.graphs[0].nodes[-1].name
        shown.append(f"<p>Every effects run also estimates {REACHED_THE_END}: whether a Unit "
                     f"reached {page.escaped_text(last)}, the last Node, as a yes/no Target "
                     "of its own, so the Units that dropped out are studied, not only left "
                     "out.</p>")
    if len(every_unit):
        shown.append(_effects_figure_html(every_unit, target, links))
    for graph in read.graphs:
        shown.append(f"<h3>Under {page.escaped_text(graph.version)}</h3>")
        shown += _contradicted_html(read, graph.version, links)
        shown += _estimates_under(read, every_unit[every_unit["graph"] == graph.version], links)
    segments = rows[rows["segment"] != EVERY_UNIT]
    segment_parts = []
    for graph in read.graphs:
        under = _estimates_under(read, segments[segments["graph"] == graph.version], links)
        if under:
            segment_parts += [f"<h4>Under {page.escaped_text(graph.version)}</h4>",
                              *_contradicted_html(read, graph.version, links), *under]
    if not segment_parts:
        segment_parts = ["<p>The Run plan names no Grouping or Period column a Node holds, so "
                         "there is no named Segment here.</p>"]
    shown.append(page.collapsed("Within each named Segment", "".join(segment_parts)))
    return "\n".join(shown)


def _evaluation_html(read: _Read, target: str, links: ReportLinks) -> str:
    """Compare each graph with the measured relationships on Validation."""
    shown = []
    blanket = {}
    measurement_anchor = f"{target_anchor_of(target)}-blanket-validation"
    record = read.artifacts.get(BLANKETS_ID)
    if record is not None:
        blanket = record.data["targets"].get(target, {})
        if blanket:
            shown.append(_blanket_measurements_html(
                blanket, measurement_anchor, record.data["confidence"], links))
    for graph in read.graphs:
        shown.append(f"<h3>Under {page.escaped_text(graph.version)}</h3>")
        shown += _contradicted_html(read, graph.version, links)
        shown += _blanket_comparison_html(blanket, graph.version, measurement_anchor, links)
        shown += _network_html(graph.version, target, links)
    return "\n".join(shown)


def _network_html(version: str, target: str, links: ReportLinks) -> list[str]:
    """Show the held-out score for this graph and Target."""
    score_id = artifact_id_of(NETWORK_SCORE_ID, version, target)
    score = links.artifacts.get(score_id)
    if score is None:
        return []
    card_id = artifact_id_of(NETWORK_CARD_ID, version, target)
    cited = [score_id]
    if card_id in links.artifacts:
        cited.append(card_id)
    row = score.data.iloc[0]
    summary = row["reason"]
    if isinstance(summary, str) and summary:
        summary = f"Bayesian network on Validation. {summary}"
    else:
        score_text = number_text(row["score"])
        unit = links.units.get(target)
        if row["measure"] == "mean absolute error" and unit:
            score_text += f" {unit}"
        summary = (f"On Validation, the Bayesian network's {row['measure']} was "
                   f"{score_text} over {count_of(score.n, 'Unit')}.")
        if row["measure"] == "log loss":
            summary += " Log loss penalizes low predicted probabilities for the observed class."
        summary += (" Lower is better at predicting the Target from its observed parents."
                    " The graph's checks against the data are shown separately.")
    guide = _network_guide(NETWORK_ENTRY, links)
    return [f"<p>{page.escaped_text(summary)} {citation_chips(cited, links)}{guide}</p>"]


def _network_guide(entry: str, links: ReportLinks) -> str:
    """Link an entry only when it is present in the Statistics guide."""
    if entry not in links.guide_titles:
        return ""
    return f" {guide_link(entry, links)}."


def _what_if_html(questions: ArtifactData, target: str, links: ReportLinks) -> list[str]:
    """Bound the inline answers and cite the Data packet with all requested settings."""
    citation = citation_chips([questions.id], links)
    guide = _network_guide(WHAT_IF_ENTRY, links)
    intro = ("Each interval shows how the result varies when we resample the simulated Units."
             " It holds the drawn graph and fitted regressions fixed.")
    if len(questions.data) > WHAT_IF_ROWS_SHOWN:
        intro += (f" The Report shows the first {WHAT_IF_ROWS_SHOWN} rows. "
                  "Open the Data packet for the full table.")
    shown = [f"<h4>What if</h4><p>{intro} {citation}{guide}</p>"]
    for row in questions.data.head(WHAT_IF_ROWS_SHOWN).to_dict("records"):
        shown.append(_what_if_row_html(row, target, links))
    return shown


def _what_if_row_html(row: dict[str, object], target: str, links: ReportLinks) -> str:
    """Give the conditional scenario and its interval, or give its warning alone."""
    value = row["value"]
    label = number_text(value) if isinstance(value, (float, int)) else str(value)
    warning = row["warning"]
    if isinstance(warning, str) and warning:
        text = f"What if {row['node']} were set to {label}? {warning}"
        return f'<p class="muted unavailable">{page.escaped_text(text)}</p>'
    result = _what_if_result_text(row, target, links)
    estimate = f"if {row['node']} were set to {label} for every Unit, {result}"
    return f"<p>{page.escaped_text(graph_conditional_sentence(estimate))}</p>"


def _what_if_result_text(row: dict[str, object], target: str, links: ReportLinks) -> str:
    """Render the simulated mean or rate in the Target's own units."""
    quantity = f"the mean of {target}"
    units = links.units.get(target, "")
    formatter = number_text
    if row["target_type"] == "boolean":
        quantity = f"the yes rate for {target}"
        units = ""
        formatter = percent_text
    if row["target_type"] in ("categorical", "ordinal"):
        quantity = f"the rate of {row['class']} for {target}"
        units = ""
        formatter = percent_text
    value = formatter(row["mean"])
    if units:
        value += f" {units}"
    if pd.notna(row["low"]) and pd.notna(row["high"]):
        bounds = f"{formatter(row['low'])} to {formatter(row['high'])}"
        value += f" ({level_words(row['confidence'], 'interval')} {bounds})"
    return f"{quantity} would be {value}, from {count_of(row['units'], 'simulated Unit')}"


def _blanket_comparison_html(blanket: dict[str, object], version: str,
                             measurement_anchor: str, links: ReportLinks) -> list[str]:
    """Show the saved membership under this graph, with a link to the shared measurements."""
    if version not in blanket.get("comparisons", {}):
        return []
    guide = guide_link(BLANKET_ENTRY, links, fallback="Markov blanket")
    citation = citation_chips([BLANKETS_ID], links)
    compared = blanket["comparisons"][version]
    categories = [("In both", compared["both"]),
                  ("Only in the graph", compared["only_in_graph"]),
                  ("Only in the data", compared["only_in_data"])]
    members = "".join(f"<li><b>{label}</b> – {_blanket_columns(columns, links)}.</li>"
                      for label, columns in categories)
    sentence = page.escaped_text(compared["sentence"])
    return [f"<p>{guide}. The drawn blanket includes columns from the Target Node's "
            "parents, children and the children's other parents. See this Target's shared "
            f"{page.link_html(f'#{measurement_anchor}', 'Validation measurements')}. "
            f"{citation}</p><ul>{members}</ul><p>{sentence}</p>"]


def _blanket_measurements_html(blanket: dict[str, object], anchor: str, level: float,
                               links: ReportLinks) -> str:
    """Show the Target's shared Validation measurements at the link from each graph."""
    if "why_not_searched" in blanket:
        why = page.escaped_text(blanket["why_not_searched"])
        return f"<p>Markov blanket. {why} {citation_chips([BLANKETS_ID], links)}</p>"
    parts = ["<p>The Markov blanket search looks for a small set of Predictors that together "
             "tell us as much about the Target as all the Predictors do. On Training, it "
             "used the Target's named Predictors in the Unit table. A link found by this "
             "search is an association. "
             "Each drawn graph for this Target links to the same Validation measurements.</p>"]
    missing = blanket["missing_predictors"]
    if missing:
        parts.append(f"<p>The Unit table doesn't hold {_blanket_columns(missing, links)}.</p>")
    parts.append(_blanket_table_html(blanket["validation"], level, links))
    return f'<div id="{anchor}">{"".join(parts)}</div>'


def _blanket_columns(columns: list[str], links: ReportLinks) -> str:
    """Names of blanket columns, linking any Predictor's Lineage."""
    if not columns:
        return "None"
    return ", ".join(_blanket_column(name, links) for name in columns)


def _blanket_column(name: str, links: ReportLinks) -> str:
    """A blanket column name with its Lineage link where one is available."""
    if name in links.predictors:
        return predictor_link(name)
    return page.escaped_text(name)


def _blanket_table_html(measurements: list[dict[str, object]], level: float,
                        links: ReportLinks) -> str:
    """The saved Validation strengths, intervals and sample sizes of Training members."""
    if not measurements:
        return "<p>The Training search selected no Predictors for the blanket.</p>"
    rows = []
    for measurement in measurements:
        name = measurement["column"]
        rows.append({"Column": page.HtmlCell(html=_blanket_column(name, links)),
                     "Strength": measurement["strength"], "Interval low": measurement["low"],
                     "Interval high": measurement["high"],
                     "Rows measured": measurement["measured_on"], "Note": measurement["note"]})
    table = page.data_table(
        pd.DataFrame(rows),
        note=(f"Validation strengths and {level_text(level)} confidence intervals, "
              "adjusting for the other columns selected on Training. "
              "Strength ranges from 0 to 1 and has no sign or units. "
              "The sample size is a count of days or Units, as shown under Rows measured."))
    return f'<div class="table-scroll">{table}</div>'


def _contradicted_html(read: _Read, version: str, links: ReportLinks) -> list[str]:
    """Where the data contradict the graph `version`, that its estimates rest on it."""
    check_id = _graph_version_id_of(GRAPH_CHECK_ID, version)
    if not read.artifacts[check_id].data["contradicted"]:
        return []
    return [f'<p class="muted">The data contradict {page.escaped_text(version)} '
            f"{citation_chips([check_id], links)}, so each estimate under it rests "
            "on a graph the data disagree with: read it as a check of the graph.</p>"]


def _effects_figure_html(every_unit: pd.DataFrame, target: str, links: ReportLinks) -> str:
    """Each Node's every-Unit estimate on `target` under each graph, side by side on one axis,
    with the Citation of the table it is read from."""
    unit = f"the units of {target}"
    # A table read back from its file holds NaN where the units were "".
    units_written = every_unit["units"].dropna().astype(str)
    units_written = units_written[units_written != ""].tolist()
    if units_written:
        # Percentage points for a yes/no Target, or the units the Run file names.
        unit = units_written[0]
    columns = [name for name in effects_table_of([]).columns
               if name not in page.P_VALUE_COLUMNS]
    drawn = every_unit[columns].reset_index(drop=True)
    rows = every_unit.to_dict("records")
    drawn["note"] = [_dot_note(row) for row in rows]
    ledger_ids = _drawn_ledger_ids(every_unit, links)
    cited = list(dict.fromkeys(every_unit["artifact_id"]))
    chart = effects_chart(drawn, target, unit, artifact_id_of("graph:effects", target),
                          drawn_for=drawn_from(links, str(cited[0]), ledger_ids=ledger_ids))
    return (f"{add_figure(chart, links)}"
            f"<p>Read from {citation_chips(cited, links)}, which holds every estimate with "
            "its model, its p-values and what it held fixed.</p>")


def _drawn_ledger_ids(rows: pd.DataFrame, links: ReportLinks) -> list[str]:
    """The Test ledger IDs of tested effects among the rows a graph draws."""
    ledger_ids = [effect_ledger_id_of(row, row["artifact_id"], links)
                  for row in rows.to_dict("records")]
    return [ledger_id for ledger_id in ledger_ids if ledger_id is not None]


def _dot_note(row: dict[str, object]) -> str:
    """What an estimate's dot in the effects graph says after its contrast: why it wasn't
    estimated, as `_reason_text` shows it; that it is a check of its graph, where the graph
    draws no path from its Node to the Target; or nothing."""
    if row["note"]:
        return _reason_text(row["note"], row["artifact_id"])
    if not row["reaches_target"]:
        return (f"A check of {row['graph']}, which draws no path from {row['node']} to the "
                f"Target: if {row['graph']} is right, this estimate should stay near 0.")
    return ""


def _estimates_under(read: _Read, rows: pd.DataFrame, links: ReportLinks) -> list[str]:
    """Each estimate of `rows`, node_effects' rows: its claim with the sentences after it, or
    that it wasn't estimated, and why."""
    shown = []
    for row in rows.to_dict("records"):
        if row["note"]:
            shown.append(f"<p>{_no_estimate_text(row)}</p>")
            continue
        claim = _effect_claim_of(read, row, row["claim"], links)
        shown.append(claim_html(claim, links))
        if row["sentences"]:
            shown.append(f'<p class="muted">{page.escaped_text(row["sentences"])}</p>')
    return shown


def _no_estimate_text(row: dict[str, object]) -> str:
    """The sentence, escaped, for an estimate of a node_effects or confirmation row that
    wasn't made, with its reason."""
    return (f"No estimate for {page.escaped_text(row['exposure'])} at "
            f"{page.escaped_text(row['node'])} ({page.escaped_text(row['segment'])}): "
            f"{page.escaped_text(_reason_text(row['note'], row['artifact_id']))}")


def _effect_claim_of(read: _Read, row: dict[str, object], text: str,
                     links: ReportLinks) -> Claim:
    """Find a tested effect by its ledger row, or an untested effect by its sentence."""
    artifact_id = row["artifact_id"]
    ledger_id = effect_ledger_id_of(row, artifact_id, links)
    if ledger_id is not None:
        return read.claims[ledger_id]
    return read.claims[(artifact_id, text)]


def _reason_text(reason: str, artifact_id: str) -> str:
    """A step's reason why an effect wasn't estimated, as the page shows it: as written, or,
    where it holds wording banned outside "If the drawn graph is right" (graph.py's
    refusals may describe the drawn graph in causal words), where to read it instead."""
    if banned_phrases_in(reason, is_effects=True, inside_conditional=False):
        return f"its reason is in {artifact_id}, in the Data packet."
    return reason


def _confirmation_html(read: _Read, target: str, links: ReportLinks) -> list[str]:
    """How many of the estimates made again on the Confirmation part are consistent with the
    earlier estimate, then each, under
    its graph, beside its estimate on the Training and Validation parts."""
    rows = read.confirmation[read.confirmation["target"] == target]
    if not len(rows):
        return ["<p>No estimate on this Target was made on the Confirmation part.</p>"]
    shown = ["<h3>On the Confirmation part</h3>", _consistency_html(rows, target, links)]
    for graph in read.graphs:
        under = rows[rows["graph"] == graph.version].to_dict("records")
        if under:
            shown.append(f"<p>Under {page.escaped_text(graph.version)}:</p>")
        for row in under:
            if row["note"]:
                shown.append(f"<p>{_no_estimate_text(row)}</p>")
                continue
            claim = _effect_claim_of(read, row, f"{row['claim']} {row['sentence']}", links)
            shown.append(claim_html(claim, links))
    cited = list(dict.fromkeys(rows["artifact_id"]))
    shown.append(f"<p>Every estimate made again: {citation_chips(cited, links)}</p>")
    return shown


def _consistency_html(rows: pd.DataFrame, target: str, links: ReportLinks) -> str:
    """How many of the effects on `target` made again on the Confirmation part, with an
    earlier estimate to compare, are consistent with it there (by the confirmation step's
    verdicts), and what consistent means. Checks of a graph are counted apart, since their
    estimates aren't effects: how many of them show no measurable change."""
    with_verdict = rows[rows["verdict"] != ""]
    is_effect = with_verdict["reaches_target"].astype(bool)
    effects = with_verdict[is_effect]
    checks = with_verdict[~is_effect]
    if not len(with_verdict):
        return (f"<p>No estimate on {page.escaped_text(target)} made again on the Confirmation "
                "part has an earlier estimate to compare, so none has a verdict.</p>")
    consistent = int((effects["verdict"] == CONSISTENT).sum())
    sentence = (f"Of the {count_of(len(effects), 'estimate')} on {page.escaped_text(target)} "
                "made again on Confirmation with an earlier estimate from Training and "
                f"Validation to compare, {number_text(consistent)} are consistent with it "
                f"and {number_text(len(effects) - consistent)} are not. An "
                "estimate is consistent with the earlier estimate where the "
                f"{level_words(links.level, 'interval')} of the difference (the "
                "Confirmation estimate less the earlier one) holds 0: over the same step of "
                "the exposure, the two differ by no more than chance alone gives with this "
                "many Units in each part. Consistent says the two don't differ measurably, "
                "not that the Confirmation part shows the estimate on its own "
                f"({guide_link(EFFECT_ENTRY, links)}).")
    if len(checks):
        unchanged = int((checks["verdict"] == CONSISTENT).sum())
        sentence += (f" Of the {count_of(len(checks), 'check')} of a graph made again, "
                     f"{number_text(unchanged)} show no measurable change from their "
                     "estimates on the Training and Validation parts, by the same "
                     f"{level_words(links.level, 'interval')} of the difference.")
    return f"<p>{sentence}</p>"
