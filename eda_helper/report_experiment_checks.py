"""Experiment's checks and design, as its Report shows them: the sample ratio and balance
checks, the design's Factors and aliases, and the declared hypotheses."""


from __future__ import annotations

from collections.abc import Mapping

from . import page, report, wording
from .report_figures import add_figure, artifact_table_html, drawn_from
from .charts_distributions import level_counts_chart_of_counts
from .designs import BALANCE_LIMIT, SRM_P_VALUE
from .records import ArtifactData
from .steps_experiment import BALANCE_ID, CELLS_ID, CHECKS_ID, READ_ID, SAMPLE_RATIO_ID
from .text import number_text, p_value_text
from .wording import joined_as_list

# --- The Summary's opening: the checks --------------------------------------------------------


def folded_checks(checks: str, warned: int, aliased: bool) -> str:
    """The checks as every Topic page repeats them, folded under one line naming the `warned`
    warnings and whether terms are `aliased`, so the first Headline comes within about 60
    words; the overview shows them unfolded."""
    line = (f"{wording.count_of(warned, 'experiment warning')}: read them before any effect "
            "below." if warned else "The experiment's checks: no warnings (open to see them).")
    line += " Some terms of the design can't be told apart." if aliased else ""
    shown = ' class="notice"' if warned or aliased else ""
    return f"<details><summary{shown}>{line}</summary>{checks}</details>"


def checks_opening_html(links: report.ReportLinks) -> tuple[str, list[str]]:
    """The checks, before any claim: the sample ratio and the balance, each said to pass or
    warned of where it fails, with the design's own warnings."""
    checks = links.artifacts[CHECKS_ID].data
    read = links.artifacts[READ_ID].data
    p_and_n = (f"({p_value_text(checks['sample_ratio_p_value'])}, "
               f"n = {number_text(checks['n'])})")
    passed, warnings = [], []
    if checks["sample_ratio_warning"]:
        warnings.append(f"{checks['sample_ratio_warning']} {p_and_n}")
    else:
        passed.append("The sample ratio check found the groups' sizes in line with the plan "
                      f"{p_and_n}.")
    if checks["balance_warnings"]:
        warnings += checks["balance_warnings"]
    elif checks["balance_columns"]:
        named = joined_as_list([str(column) for column in checks["balance_columns"]])
        passed.append(f"Each Factor's groups were alike before treatment on {named}, each "
                      f"standardized mean difference within {number_text(BALANCE_LIMIT)}.")
    warnings += read["warnings"]
    shown = "".join(f'<p class="notice">Warning: {page.escaped_text(warning)}.</p>'
                    for warning in warnings)
    return ("<p>The experiment's checks come first, each a warning and never a stop: read "
            f"each effect below in their light. {page.escaped_text(' '.join(passed))}</p>"
            f"{shown}"), warnings


# --- The design and the checks ----------------------------------------------------------------


def design_html(section: Mapping[str, object], links: report.ReportLinks) -> str:
    """What the experiment read: the Clean dataset, every row, its design's kind, each
    Factor with its levels, each column measured before treatment, and the terms the design
    can't tell apart."""
    read = links.artifacts[READ_ID].data
    factors = joined_as_list([
        f"{report.column_html(factor, links)} "
        f"({page.escaped_text(joined_as_list(read['levels'][factor]))})"
        for factor in read["factors"]])
    each, factor_word = ("level", "Factor") if len(read["factors"]) == 1 else (
        "combination", "Factors")
    runs = "more than once" if read["replicated"] else "once"
    kind = str(read["kind"])
    article = "an" if kind.startswith(tuple("AEIOU")) else "a"
    others = ""
    named = [*section["balance_columns"],
             *[section[key] for key in ("randomized_by", "compliance") if section[key]]]
    if named:
        others = (" It also read "
                  f"{joined_as_list([report.column_html(str(name), links) for name in named])}"
                  ", for the checks and the fit.")
    guide = report.guide_link("factorial-designs", links)
    if read["alias_lines"]:
        guide += f", {report.guide_link('aliasing', links)}"
    return (f"<p>experiment read every row of the Clean dataset "
            f"<code>{page.escaped_text(str(read['clean_dataset']))}</code>: no Split is cut, "
            "since the fit uses all eligible rows for each Target. That random assignment is "
            "taken as stated in the Run file: the rows can't show it. "
            f"Its design is {article} {page.escaped_text(kind)} design, "
            f"each {each} run {runs}, of the {factor_word} {factors}.{others}</p>"
            f"{artifact_table_html(links.artifacts[CELLS_ID])}{_rows_in_none_html(links)}"
            f'<p class="method">Method: {guide}.</p>')


def _rows_in_none_html(links: report.ReportLinks) -> str:
    """How many of the rows read are in no group of the design, since they lack a Factor's
    value; "" where every row is in one."""
    read = links.artifacts[READ_ID].data
    outside = int(read["rows"]) - int(links.artifacts[CELLS_ID].data["rows"].sum())
    if not outside:
        return ""
    each = "level" if len(read["factors"]) == 1 else "combination"
    is_or_are, they_have = ("is", "it has") if outside == 1 else ("are", "they have")
    text = (f"{number_text(outside)} of the {number_text(int(read['rows']))} rows {is_or_are} "
            f"in no {each}, since {they_have} no value of "
            f"{' or '.join(map(str, read['factors']))}. The checks and the fits leave them "
            "out.")
    return f"<p>{page.escaped_text(text)}</p>"


def checks_html(links: report.ReportLinks) -> str:
    """Each group's rows against its planned share, and each balance column's standardized
    mean difference, with the lines they are judged by."""
    parts = [f"<p>The sample ratio check compares each group's rows with its planned share by "
             f"a chi-square test; a p-value below {number_text(SRM_P_VALUE)} warns that the "
             "group sizes need investigation.</p>",
             artifact_table_html(links.artifacts[SAMPLE_RATIO_ID]), _rows_in_none_html(links)]
    entries = ["sample-ratio-mismatch"]
    if BALANCE_ID in links.artifacts:
        parts += [f"<p>The balance check compares each column measured before treatment "
                  "between each Factor's groups by its standardized mean difference; past "
                  f"{number_text(BALANCE_LIMIT)} warns that the groups weren't alike to begin "
                  "with.</p>", artifact_table_html(links.artifacts[BALANCE_ID])]
        entries.append("standardized-mean-difference")
    guide = ", ".join(report.guide_link(entry, links) for entry in entries)
    parts.append(f'<p class="method">Method: {guide}.</p>')
    return "".join(parts)


def rows_figure(links: report.ReportLinks, table: ArtifactData, names: list[str],
                 graph_id: str, added_caption: str) -> str:
    """A bar of rows for each row of the count `table`, named by `names`; none left out."""
    chart = level_counts_chart_of_counts(
        [int(rows) for rows in table.data["rows"]], names, rows_with_no_value=0,
        column=joined_as_list(run_factors(links)), artifact_id=graph_id,
        drawn_for=drawn_from(links, table.id), added_caption=added_caption)
    return add_figure(chart, links, sources=[table])


def run_factors(links: report.ReportLinks) -> list[str]:
    """The names of the run's Factors, as the experiment read them."""
    return [str(factor) for factor in links.artifacts[READ_ID].data["factors"]]


def hypotheses_html(objective: Mapping[str, object], links: report.ReportLinks) -> str:
    """Each declared hypothesis, answered once and adjusted by Holm's method,
    and what was found besides, marked exploratory."""
    hypotheses = objective["hypotheses"]
    holm = report.guide_link("holm", links)
    bh = report.guide_link("benjamini-hochberg", links)
    items = "".join(_hypothesis_html(hypothesis, links) for hypothesis in hypotheses)
    declared = ("1 hypothesis, answered once. Its p-value is left as it is, "
                f"since an adjustment over one hypothesis changes nothing ({holm})")
    if len(hypotheses) > 1:
        declared = (f"{number_text(len(hypotheses))} hypotheses, each answered once "
                    f"with their p-values adjusted together ({holm})")
    return (f"<p>The Objective declares {declared}:</p><ul>{items}</ul><p>Every other term "
            "the design tests is exploratory. Its p-value is adjusted with the other "
            f"exploratory tests for this Target ({bh}). The Test ledger holds each.</p>")


def _hypothesis_html(hypothesis: Mapping[str, object], links: report.ReportLinks) -> str:
    """A declared hypothesis as a list item: its claim, its Target and its Factors."""
    factors = [report.column_html(str(name), links) for name in hypothesis["predictors"]]
    return (f"<li>{page.escaped_text(str(hypothesis['claim']))} "
            f"({report.column_html(str(hypothesis['target']), links)} by "
            f"{joined_as_list(factors)})</li>")
