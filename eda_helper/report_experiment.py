"""Experiment Topics and the assignment checks that travel with each result."""

from __future__ import annotations

import itertools
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import cache

import pandas as pd

from . import page, report, report_claims, report_shared_topics
from .artifacts import artifact_id_of, id_name_of, packet_path_of
from .charts_distributions import level_counts_chart_of_counts
from .charts_experiment import (
    CSS, effects_pareto_chart, interaction_chart, main_effects_chart, residuals_fitted_chart,
    residuals_qq_chart, term_effects_saved,
)
from .designs import (
    BALANCE_LIMIT, SRM_P_VALUE, Design, aliased_terms, factors_of, is_interaction,
)
from .intervals import confidence_of
from .paths import PACKET_FOLDER
from .records import ArtifactData, Claim, LedgerEntry, StepInputs
from .report_claims import MOST_FINDINGS, Pointer
from .report_pages import Section, nothing_to_draw_note
from .report_shared_topics import Part
from .steps_experiment import (
    ANOVA_PREFIX, BALANCE_ID, BEST_PREFIX, CELLS_ID, CHECKS_ID, DECLARED, EFFECTS_PREFIX,
    FIT_PREFIX, READ_ID, SAMPLE_RATIO_ID, TEST_ENTRIES, claimed_term, design_and_columns_of,
    fitted_effects, targets_of, with_target_read,
)
from .suite_tests import ledger_id_of
from .text import number_text, p_value_text
from .wording import INTENT_TO_TREAT_WORDS, joined_as_list

# The prefixes of each Target's graphs, each followed by the Target's name (and an interaction
# plot's by its two Factors').
MAIN_EFFECTS_PREFIX = "graph:main-effects"
INTERACTION_PREFIX = "graph:interaction"
QQ_PREFIX = "graph:residuals-qq"
FITTED_PREFIX = "graph:residuals-fitted"
PARETO_PREFIX = "graph:effects-pareto"
# The most lines an interaction plot draws, one for each level of its second Factor.
MOST_LINES = 8
# The main effects plot's caption, as this Report words it; the Target fills its slot.
MAIN_EFFECTS_CAPTION = (
    "Each dot is the mean of {target} at one level of a Factor, its line the interval for that "
    "mean. Each Factor has its own panel, on one scale. A steep line shows a larger "
    "difference between means. Each panel's means pool the other Factors' levels.")
# The graphs of the design's rows: by combination of the Factors' levels, and by group; each
# named apart from the table it is drawn from, so the Data packet lists each file once.
CELLS_GRAPH_ID = "graph:experiment-cell-rows"
SAMPLE_RATIO_GRAPH_ID = "graph:sample-ratio-rows"
# Why no Principal finding of an experiment was checked on rows set aside.
WHY_NOT_CHECKED = ("an experiment reads every eligible row and sets none aside to check a "
                 "result on")
# A finding's limitation where some rows didn't get their assignment, as a sentence.
INTENT_TO_TREAT_LIMITATION = INTENT_TO_TREAT_WORDS[0].upper() + INTENT_TO_TREAT_WORDS[1:]
# The Q-Q plot's caption, as this Report words it.
QQ_CAPTION = ("Each dot is a residual of the fit against where it would fall on the normal "
              "distribution. Dots along the dashed line are what the normal distribution "
              "gives; a bend at either end means a tail reaches further, or stops shorter, and "
              "the intervals rest less firmly on the shape they assume.")


@dataclass(frozen=True, kw_only=True)
class _ExperimentLinks(report.ReportLinks):
    """Topic copies share the same lazy read for this publication alone."""

    read_design: Callable[[], tuple[Design, dict[str, pd.Series]]]


def experiment_report(inputs: StepInputs) -> report.ReportPlan:
    """Keep assignment and fit limitations with every reading of the experiment."""
    section = inputs.run_file["experiment"]
    targets = targets_of(inputs.run_file["objective"])

    @cache
    def read_design() -> tuple[Design, dict[str, pd.Series]]:
        return design_and_columns_of(inputs)

    shared = report.links_of(inputs, _columns_of(section, targets))
    links = _ExperimentLinks(**vars(shared), read_design=read_design)
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    read = links.artifacts[READ_ID].data
    inapplicable = {}
    if len(read["factors"]) == 1:
        inapplicable["interactions"] = "The design has only one Factor."
    if not inputs.run_file["objective"]["hypotheses"]:
        inapplicable["hypothesis_testing"] = "The Objective declares no hypothesis."
    scope = ("Experiment used all eligible rows. Random assignment is taken as stated "
             "in the Run file. The rows cannot establish it.")
    opening, warnings = _opening_html(links)
    aliased = "".join(f'<p class="notice">Aliased: {page.escaped_text(line)}.</p>'
                      for line in read["alias_lines"])
    context = f"<p>{scope}</p>{opening}{aliased}"
    qualifications = [scope, *warnings, *read["alias_lines"]]
    for target in targets:
        fit = links.artifacts[artifact_id_of(FIT_PREFIX, target)].data
        for warning in fit["warnings"]:
            qualifications.append(warning)
            context += (f'<p class="notice">Warning for {page.escaped_text(target)}: '
                        f'{page.escaped_text(warning)}.</p>')
    return report.ReportPlan(
        context=context, opening=f"{context}{_declared_results(inputs, links)}{notices}",
        links=links, graphs=graphs, graph_seconds=seconds,
        qualifications=tuple(dict.fromkeys(qualifications)),
        lineage=report.folder_lineage([report.clean_folder_of(inputs)]),
        method_entries=TEST_ENTRIES,
        rows_dropped=_rows_dropped(targets, links), data_names=_data_names(read, links),
        inapplicable=inapplicable, css=CSS,
        findings=tuple(_principal_findings(inputs, links)))


def experimental_design(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    cells = links.artifacts[CELLS_ID]
    factors = _factors_of(links)
    labelled = cells.data[factors].astype(str).radd([f"{factor} " for factor in factors])
    names = labelled[factors[0]].str.cat(labelled[factors[1:]], sep=", ").tolist()
    combination = ("Each level here is one combination of the Factors' levels."
                   if len(factors) > 1 else "")
    graph = _rows_figure(links, cells, names, CELLS_GRAPH_ID, combination)
    return [Section(key="experiment-design", label="The experiment's design",
                    finding=_design_html(inputs.run_file["experiment"], links), graph=graph)]


def design_integrity(inputs: StepInputs, links: _ExperimentLinks) -> list[Section]:
    compliance = inputs.run_file["experiment"]["compliance"]
    body = _checks_html(links)
    if compliance:
        _, columns = links.read_design()
        missing = number_text(int(columns[compliance].isna().sum()))
        body += (f"<p>{report.column_html(compliance, links)} records whether each row "
                 f"received its assignment. Missing records across the Clean dataset "
                 f"(n = {missing}) count as compliance.</p>")
    else:
        body += "<p>The Run file names no column to check compliance.</p>"
    ratio = links.artifacts[SAMPLE_RATIO_ID]
    graph = _rows_figure(links, ratio, [str(group) for group in ratio.data["group"]],
                         SAMPLE_RATIO_GRAPH_ID,
                         "Each group's planned share is in the table above, beside its rows.")
    return [Section(key="experiment-checks", label="Assignment and compliance", finding=body,
                    graph=graph)]


def hypothesis_testing(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """The declared hypotheses, each answered once, and a Pareto of the saved effects of each
    Target they name, so a declared term's size is read against every other term's."""
    objective = inputs.run_file["objective"]
    body = _hypotheses_html(objective, links) + _declared_results(inputs, links)
    targets = dict.fromkeys(str(hypothesis["target"]) for hypothesis in objective["hypotheses"])
    return [Section(key="declared-hypotheses", label="The declared hypotheses", finding=body,
                    graph="".join(_pareto_figure(target, links) for target in targets))]


def _pareto_figure(target: str, links: report.ReportLinks) -> str:
    """The Pareto of `target`'s effects, drawn from the tables the run saved, with no refit."""
    effects = links.artifacts[artifact_id_of(EFFECTS_PREFIX, target)]
    fit_table = links.artifacts[artifact_id_of(FIT_PREFIX, target)].data
    return report.add_figure(effects_pareto_chart(
        term_effects_saved(target, effects.data, fit_table),
        artifact_id_of(PARETO_PREFIX, target),
        drawn_for=report.drawn_from(links, effects.id)), links)


def _declared_results(inputs: StepInputs, links: report.ReportLinks) -> str:
    effects = inputs.earlier["experiment_effects"]
    return ("".join(_result_html(claim, links) for claim in effects.claims if claim.primary)
            + _interaction_tests(inputs, links, declared_only=True))


def effect_estimation(inputs: StepInputs, links: _ExperimentLinks) -> list[Section]:
    design, columns = links.read_design()
    targets = targets_of(inputs.run_file["objective"])
    claims = report.claims_of(inputs)
    headlines = {finding.targets[0]: finding  # reversed, so each Target keeps its first
                 for finding in reversed(_effect_findings(inputs, links))}
    parts = [_target_part(target, columns, design, claims, links, headlines.get(target))
             for target in targets]
    if "best_levels" in inputs.earlier:
        parts.append(Part(key="best-levels",
                          heading="Exploratory: each level against a reference",
                          body=_best_html(targets, design, claims, links)))
    return report_shared_topics.effect_estimation(parts)


def _interaction_tests(inputs: StepInputs, links: report.ReportLinks, *,
                       declared_only: bool) -> str:
    parts = []
    for entry, anchor in zip(report.ledger_entries_of(inputs), links.ledger_row_ids,
                             strict=True):
        if (links.made_by.get(entry.artifact_id) != "experiment_effects"
                or len(entry.columns) < 2 or (declared_only and entry.family != DECLARED)):
            continue
        method = "holm" if entry.family == DECLARED else "benjamini-hochberg"
        adjusted = ("unavailable" if entry.adjusted_p_value is None
                    else p_value_text(entry.adjusted_p_value))
        parts.append(f"<p>{page.escaped_text(str(entry.target))}, "
                     f"{page.escaped_text(entry.note)} "
                     f"({entry.family}). Adjusted {page.escaped_text(adjusted)} "
                     f"({report.guide_link(method, links)}, n = {number_text(entry.n)}). "
                     f"{page.link_html(f'#{anchor}', 'Test ledger row')}.</p>")
    return "".join(parts)


def interactions(inputs: StepInputs, links: _ExperimentLinks) -> list[Section]:
    design, columns = links.read_design()
    parts = [_interaction_tests(inputs, links, declared_only=False)]
    drawn = False
    for target in targets_of(inputs.run_file["objective"]):
        drawn_for = report.drawn_from(links, artifact_id_of(EFFECTS_PREFIX, target))
        values = with_target_read(columns, target)
        for first, second in itertools.combinations(design.factors, 2):
            if len(design.levels[second]) <= MOST_LINES:
                parts.append(report.add_figure(interaction_chart(
                    values, design, target, first, second,
                    artifact_id_of(INTERACTION_PREFIX, target, first, second),
                    drawn_for=drawn_for), links))
                drawn = True
    body = "".join(parts)
    if not body:
        body = "<p>No interaction test or plot is available for these Factors.</p>"
    graph = "" if drawn else nothing_to_draw_note(
        f"No interaction plot is drawn: in every pair of Factors, the second has more than "
        f"{number_text(MOST_LINES)} levels, too many lines to read apart.")
    return [Section(key="factor-pairs", label="Factors considered together", finding=body,
                    graph=graph)]


def diagnostics(inputs: StepInputs, links: _ExperimentLinks) -> list[Section]:
    section = inputs.run_file["experiment"]
    sections = []
    for target in targets_of(inputs.run_file["objective"]):
        fit = links.artifacts[artifact_id_of(FIT_PREFIX, target)].data
        body = nothing_to_draw_note("This yes/no Target uses Logit. Normal residual plots do "
                                    "not apply, so there is nothing to draw.")
        if not fit["yes_no"]:
            design, columns = links.read_design()
            level = confidence_of(inputs.run_file)
            result = fitted_effects(columns, design, section, target, level)
            drawn_for = report.drawn_from(links, artifact_id_of(EFFECTS_PREFIX, target))
            body = report.add_figure(residuals_qq_chart(
                result, artifact_id_of(QQ_PREFIX, target), drawn_for=drawn_for), links,
                caption=QQ_CAPTION)
            body += report.add_figure(residuals_fitted_chart(
                result, artifact_id_of(FITTED_PREFIX, target), drawn_for=drawn_for), links)
        sections.append(Section(key=f"fit-{id_name_of(target)}", label=f"Fit for {target}",
                                finding=body))
    return sections


# --- What the results hold --------------------------------------------------------------------


def _columns_of(section: Mapping[str, object], targets: list[str]) -> list[str]:
    """Every column the experiment read, each given its Lineage on the page: the Factors, the
    Targets, the balance columns, the unit that was assigned and the compliance column."""
    named = [*section["factors"], *targets, *section["balance_columns"]]
    named += [section[key] for key in ("randomized_by", "compliance") if section[key]]
    return list(dict.fromkeys(named))


def _rows_dropped(targets: list[str], links: report.ReportLinks
                  ) -> list[tuple[str, int, int, str]]:
    """The rows each Target's fit left out, for missing the Target or a Factor."""
    rows = int(links.artifacts[READ_ID].data["rows"])
    return [("experiment_effects", rows, int(links.artifacts[artifact_id_of(FIT_PREFIX,
                                                                            target)].data["n"]),
             f"a row missing {target} or a Factor is left out of its fit; nothing is filled in")
            for target in targets]


def _data_names(read: Mapping[str, object], links: report.ReportLinks) -> list[str]:
    """The names from the person's data the page shows beyond its columns: the Clean
    dataset's, each Factor's levels and each group of the sample ratio check."""
    names = [str(links.artifacts[READ_ID].data["clean_dataset"])]
    for levels in read["levels"].values():
        names += [str(level) for level in levels]
    names += [str(group) for group in links.artifacts[SAMPLE_RATIO_ID].data["group"]]
    return list(dict.fromkeys(names))


# --- The Summary's opening: the checks --------------------------------------------------------


def _opening_html(links: report.ReportLinks) -> tuple[str, list[str]]:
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


def _design_html(section: Mapping[str, object], links: report.ReportLinks) -> str:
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
            f"{report.artifact_table_html(links.artifacts[CELLS_ID])}"
            f'<p class="method">Method: {guide}.</p>')


def _checks_html(links: report.ReportLinks) -> str:
    """Each group's rows against its planned share, and each balance column's standardized
    mean difference, with the lines they are judged by."""
    parts = [f"<p>The sample ratio check compares each group's rows with its planned share by "
             f"a chi-square test; a p-value below {number_text(SRM_P_VALUE)} warns that the "
             "group sizes need investigation.</p>",
             report.artifact_table_html(links.artifacts[SAMPLE_RATIO_ID])]
    entries = ["sample-ratio-mismatch"]
    if BALANCE_ID in links.artifacts:
        parts += [f"<p>The balance check compares each column measured before treatment "
                  "between each Factor's groups by its standardized mean difference; past "
                  f"{number_text(BALANCE_LIMIT)} warns that the groups weren't alike to begin "
                  "with.</p>", report.artifact_table_html(links.artifacts[BALANCE_ID])]
        entries.append("standardized-mean-difference")
    guide = ", ".join(report.guide_link(entry, links) for entry in entries)
    parts.append(f'<p class="method">Method: {guide}.</p>')
    return "".join(parts)


def _rows_figure(links: report.ReportLinks, table: ArtifactData, names: list[str],
                 graph_id: str, added_caption: str) -> str:
    """A bar of rows for each row of the count `table`, named by `names`; none left out."""
    chart = level_counts_chart_of_counts(
        [int(rows) for rows in table.data["rows"]], names, rows_with_no_value=0,
        column=joined_as_list(_factors_of(links)), artifact_id=graph_id,
        drawn_for=report.drawn_from(links, table.id), added_caption=added_caption)
    return report.add_figure(chart, links, sources=[table])


def _factors_of(links: report.ReportLinks) -> list[str]:
    """The names of the run's Factors, as the experiment read them."""
    return [str(factor) for factor in links.artifacts[READ_ID].data["factors"]]


def _hypotheses_html(objective: Mapping[str, object], links: report.ReportLinks) -> str:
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


# --- Each Target's effects --------------------------------------------------------------------


def _target_part(target: str, columns: Mapping[str, pd.Series], design: Design,
                 claims: list[Claim], links: report.ReportLinks,
                 headline: report.Finding | None) -> Part:
    """A Target's effects: the fit's rows, each claim, the effects and ANOVA tables and the
    method, its Headline its first finding (`headline`), drawn in its main effects plot."""
    fit = links.artifacts[artifact_id_of(FIT_PREFIX, target)].data
    effects = links.artifacts[artifact_id_of(EFFECTS_PREFIX, target)]
    parts = [f"<p>The fit for {report.column_html(target, links)} used "
             f"{number_text(fit['n'])} rows with this Target and all Factors recorded.</p>"]
    in_points = (" A yes/no Target's effects are in percentage points: the chance at one "
                 "setting less the chance at the other." if fit["yes_no"] else "")
    parts.append(_claims_html(claims, effects.id, links))
    parts.append(f"<p>Each term's effect with its interval.{in_points}</p>"
                 f"{report.artifact_table_html(effects)}")
    anova_id = artifact_id_of(ANOVA_PREFIX, target)
    if anova_id in links.artifacts:
        parts.append(report.artifact_table_html(links.artifacts[anova_id]))
    caption = report_claims.caption_stating(MAIN_EFFECTS_CAPTION.format(target=target),
                                            headline)
    graph = report.add_figure(main_effects_chart(
        with_target_read(columns, target), design, target,
        artifact_id_of(MAIN_EFFECTS_PREFIX, target),
        drawn_for=report.drawn_from(links, effects.id)), links, caption=caption)
    entries = ["factorial-designs", "logit" if fit["yes_no"] else "two-way-anova"]
    if fit["lenth_pse"] is not None:
        entries.append("lenth-pse")
    guide = ", ".join(report.guide_link(entry, links) for entry in entries)
    parts.append(f'<p class="method">Method: {guide}.</p>')
    return Part(key=f"experiment-{id_name_of(target)}", heading=f"Effects for {target}",
                body="".join(parts), headline=headline, graph=graph)


# --- The Principal findings -------------------------------------------------------------------


def _principal_findings(inputs: StepInputs, links: report.ReportLinks) -> list[report.Finding]:
    """The overview's Principal findings: the first `MOST_FINDINGS` of `_effect_findings`,
    however few, the overview saying so under 1 or 2 (D44): experiment's side of the seam
    where what leads a Report is chosen (D45)."""
    return _effect_findings(inputs, links)[:MOST_FINDINGS]


def _effect_findings(inputs: StepInputs, links: report.ReportLinks) -> list[report.Finding]:
    """Each effect on a Target the run tested with a stateable interval, as a finding read
    from its effects table: each Factor's the run claimed, at the term its claim reads, and
    each interaction's that is one term; the declared first, an interaction's among them,
    then the rest, in the run's order."""
    claimed = {str(claim.ledger_id) for claim in inputs.earlier["experiment_effects"].claims}
    warnings = _assignment_warnings(links)
    design_factors = _factors_of(links)
    found = []
    for entry in sorted(report.ledger_entries_of(inputs), key=lambda entry:
                        entry.family != DECLARED):
        if links.made_by.get(str(entry.artifact_id)) != "experiment_effects":
            continue
        table = links.artifacts[str(entry.artifact_id)].data.set_index("term")
        if ledger_id_of(str(entry.artifact_id), entry.note) in claimed:
            term = claimed_term(table, entry.note)
        elif is_interaction(entry.note, design_factors) and entry.note in table.index:
            term = entry.note
        else:
            continue
        found.append(_effect_finding(entry, table.loc[term], links, warnings))
    return [finding for finding in found if finding is not None]


def _effect_finding(entry: LedgerEntry, row: pd.Series, links: report.ReportLinks,
                    warnings: tuple[str, ...]) -> report.Finding | None:
    """The effect in `row` of the effects table a Test ledger `entry` tests, as a finding,
    None where its interval can't be stated: a Factor's level less its first, or an
    interaction's one contrast. It carries the assignment's `warnings`, each alias line that
    names its term (the rest are said once, in the run's opening) and whether it is of being
    assigned; it is never checked on rows set aside."""
    term, effects = str(row.name), links.artifacts[str(entry.artifact_id)]
    number, interval = float(row["effect"]), (float(row["lower"]), float(row["upper"]))
    if not report_claims.is_stateable(number, interval):
        return None
    target, read = str(entry.target), links.artifacts[READ_ID].data
    fit_table = links.artifacts[artifact_id_of(FIT_PREFIX, target)].data
    design_factors = _factors_of(links)
    if is_interaction(entry.note, design_factors):
        factors = factors_of(entry.note, design_factors)
        what = f"{target}, the {term} interaction"
        if len(factors) == 2:
            what += (f" (half of how much {factors[0]}'s effect changes between "
                     f"{factors[1]}'s two levels)")
    else:
        (factor,) = factors_of(entry.note, design_factors)
        levels = [str(level) for level in read["levels"][factor]]
        # A Factor of more levels names its term "<factor>: <level> less <first level>";
        # a 2-level Factor's term is the Factor alone, its second level less its first.
        _, separator, compared = term.partition(": ")
        if not separator:
            compared = f"{levels[1]} less {levels[0]}"
        what = f"{target}, {factor} {compared}"
    limitations = [line for line in read["alias_lines"]
                   if term in aliased_terms(str(line))]
    if fit_table["intent_to_treat"]:
        limitations.append(INTENT_TO_TREAT_LIMITATION)
    return report.Finding(
        topic="hypothesis_testing" if entry.family == DECLARED else "effect_estimation",
        evidence=effects.id, targets=(target,), measure=entry.note, difference=True,
        what=what, number=number, interval=interval,
        unit="percentage points" if fit_table["yes_no"] else str(fit_table["units"]),
        level=links.level,
        pointer=Pointer(file=packet_path_of(effects, PACKET_FOLDER)[-1], row=term),
        how_sure=report_claims.not_checked(WHY_NOT_CHECKED), warnings=warnings,
        limitations=tuple(limitations))


def _assignment_warnings(links: report.ReportLinks) -> tuple[str, ...]:
    """The assignment checks' warnings, which travel with every effect: the sample ratio
    check's, worded without the p-value no finding states, and each balance's."""
    checks = links.artifacts[CHECKS_ID].data
    return tuple(warning for warning in [checks["sample_ratio_warning"],
                                         *checks["balance_warnings"]] if warning)


# --- Each level against a reference level -----------------------------------------------------


def _best_html(targets: list[str], design: Design, claims: list[Claim],
               links: report.ReportLinks) -> str:
    """Each Factor's levels against its reference level, for each Target, each with what its
    claim says."""
    tables = [links.artifacts[artifact_id_of(BEST_PREFIX, target, factor)]
              for target, factor in itertools.product(targets, design.factors)]
    found = "".join(_claims_html(claims, table.id, links) for table in tables)
    shown = "".join(report.artifact_table_html(table) for table in tables)
    return ("<p>Each Factor's levels compared, by Hsu's multiple comparisons with the best, "
            "with one reference level, which each table's caption names: where the Objective "
            "says which way is better, the level with the highest observed mean, or the lowest "
            "where lower is better; else the level with the most rows. A tie means the "
            "interval of a level's difference from the reference reaches zero, so the rows "
            "can't tell the two apart. Each level's spread is read raw and with the other "
            "Factors held fixed (each row less its combination's mean, plus its level's), so "
            f"another Factor's pull doesn't widen it.</p>{found}{shown}"
            f'<p class="method">Method: {report.guide_link("comparison-with-the-best", links)}'
            ".</p>")


def _claims_html(claims: list[Claim], artifact_id: str, links: report.ReportLinks) -> str:
    """Keep each estimate's status, test and evidence beside its table."""
    return "".join(_result_html(claim, links) for claim in claims
                   if artifact_id in claim.citations)


def _result_html(claim: Claim, links: report.ReportLinks) -> str:
    """Separate the badge and Target from the sentence conditional on assignment."""
    labeled = replace(claim, text=f" result for {claim.target}. {claim.text}")
    return report.claim_html(labeled, links)
