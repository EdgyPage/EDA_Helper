"""The Report of the `experiment` Workflow, built in the Report's shell (`report.py`) from the
results of experiment's steps and their Artifacts.

The Summary opens with the experiment's checks, before any claim: the sample ratio against the
plan and each Factor's groups' balance before treatment, each a warning where it fails, never a
stop. Its claims follow: each declared hypothesis's primary claim, each other Factor's
exploratory one and each Factor's best level, every claim about a Factor inside "Since <factor>
was assigned at random", which says where it is of being assigned (intent to treat). Its own
sections, between the Summary and the Lineage:

- **The design**: the Clean dataset, every row of it, the design's kind, each Factor's levels,
  the rows in each combination and the terms it can't tell apart.
- **The checks**: each group's rows against its planned share, and each balance column's
  standardized mean difference between each Factor's groups.
- **The declared hypotheses**: each answered once, adjusted by Holm's method; every other term
  exploratory, adjusted by Benjamini-Hochberg.
- **Each Target's effects**: its warnings, what its claims say, each term's effect with its
  interval, the ANOVA of a number Target, and the graphs: the main effects and interaction
  plots and, for a number Target, the residuals'.
- **Each Factor's levels against the best**, for each Target.

The graphs are drawn from the Clean dataset and the design's fit, both read again here, as the
steps read them; the Report computes nothing it doesn't show.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping

import pandas as pd

from . import page, report
from .artifacts import artifact_id_of, id_name_of
from .charts_experiment import (
    CSS,
    interaction_chart,
    main_effects_chart,
    residuals_fitted_chart,
    residuals_qq_chart,
)
from .designs import BALANCE_LIMIT, SRM_P_VALUE, Design, DesignEffects
from .intervals import confidence_of
from .lineage import read_lineage
from .records import Claim, StepInputs
from .steps_experiment import (
    ANOVA_PREFIX,
    BALANCE_ID,
    BEST_PREFIX,
    CELLS_ID,
    CHECKS_ID,
    EFFECTS_PREFIX,
    FIT_PREFIX,
    READ_ID,
    SAMPLE_RATIO_ID,
    TEST_ENTRIES,
    clean_folder_of,
    design_and_columns_of,
    fitted_effects,
    targets_of,
    with_target_read,
)
from .text import number_text, p_value_text
from .wording import joined_as_list

TITLE = "experiment's Report"
DESIGN = ("experiment-design", "The experiment's design")
CHECKS = ("experiment-checks", "The experiment's checks")
HYPOTHESES = ("declared-hypotheses", "The declared hypotheses")
BEST = ("best-levels", "Each Factor's levels against the best")
# The prefixes of each Target's graphs, each followed by the Target's name (and an interaction
# plot's by its two Factors').
MAIN_EFFECTS_PREFIX = "graph:main-effects"
INTERACTION_PREFIX = "graph:interaction"
QQ_PREFIX = "graph:residuals-qq"
FITTED_PREFIX = "graph:residuals-fitted"
# The most lines an interaction plot draws, one for each level of its second Factor.
MOST_LINES = 8
# The main effects plot's caption, as this Report words it; the Target fills its slot.
MAIN_EFFECTS_CAPTION = (
    "Each dot is the mean of {target} at one level of a Factor, its line the interval for that "
    "mean; each Factor has its own panel, on one scale. A steep panel is a Factor whose levels "
    "move the mean; a flat one barely does. Each panel's means pool the other Factors' "
    "levels.")
# The Q-Q plot's caption, as this Report words it.
QQ_CAPTION = ("Each dot is a residual of the fit against where it would fall on the normal "
              "distribution. Dots along the dashed line are what the normal distribution "
              "gives; a bend at either end means a tail reaches further, or stops shorter, and "
              "the intervals rest less firmly on the shape they assume.")


def experiment_report(inputs: StepInputs) -> report.ReportPage:
    """experiment's Report, from the earlier steps' results in `inputs`: its HTML page and the
    graphs it drew, which the runner writes."""
    section = inputs.run_file["experiment"]
    objective = inputs.run_file["objective"]
    targets = targets_of(objective)
    links = report.links_of(inputs, _columns_of(section, targets))
    design, columns = design_and_columns_of(inputs)
    level = confidence_of(inputs.run_file)
    claims = report.claims_of(inputs)
    target_sections = [
        _target_section(fitted_effects(columns, design, section, target, level),
                        with_target_read(columns, target), design, claims, links)
        for target in targets]
    sections = [(*DESIGN, _design_html(section, links)), (*CHECKS, _checks_html(links)),
                (*HYPOTHESES, _hypotheses_html(objective, links)), *target_sections,
                (*BEST, _best_html(targets, design, claims, links))]
    return report.report_page(
        title=TITLE, inputs=inputs, links=links, sections=sections,
        lineage=read_lineage(clean_folder_of(inputs))[0], method_entries=TEST_ENTRIES,
        rows_dropped=_rows_dropped(targets, links), data_names=_data_names(design, links),
        css=CSS, lineage_of_what="column", opening=_opening_html(links))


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


def _data_names(design: Design, links: report.ReportLinks) -> list[str]:
    """The names from the person's data the page shows beyond its columns: the Clean
    dataset's, each Factor's levels and each group of the sample ratio check."""
    names = [str(links.artifacts[READ_ID].data["clean_dataset"])]
    for levels in design.levels.values():
        names += [str(level) for level in levels]
    names += [str(group) for group in links.artifacts[SAMPLE_RATIO_ID].data["group"]]
    return list(dict.fromkeys(names))


# --- The Summary's opening: the checks --------------------------------------------------------


def _opening_html(links: report.ReportLinks) -> str:
    """The checks, before any claim: the sample ratio and the balance, each said to pass or
    warned of where it fails, with the design's own warnings."""
    checks = links.artifacts[CHECKS_ID].data
    read = links.artifacts[READ_ID].data
    n = number_text(checks["n"])
    passed, warnings = [], []
    if checks["sample_ratio_warning"]:
        warnings.append(f"{checks['sample_ratio_warning']} (n = {n})")
    else:
        passed.append("The sample ratio check found the groups' sizes in line with the plan "
                      f"({p_value_text(checks['sample_ratio_p_value'])}, n = {n}).")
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
            f"{shown}")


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
    one = len(read["factors"]) == 1
    replicated = ("each combination run more than once" if read["replicated"]
                  else "each combination run once")
    if one:
        replicated = ("each level run more than once" if read["replicated"]
                      else "each level run once")
    others = ""
    named = [*section["balance_columns"],
             *[section[key] for key in ("randomized_by", "compliance") if section[key]]]
    if named:
        others = (" It also read "
                  f"{joined_as_list([report.column_html(str(name), links) for name in named])}"
                  ", for the checks and the fit.")
    aliases = "".join(f'<p class="notice">Aliased: {page.escaped_text(line)}.</p>'
                      for line in read["alias_lines"])
    guide = report.guide_link("factorial-designs", links)
    if read["alias_lines"]:
        guide += f", {report.guide_link('aliasing', links)}"
    return (f"<p>experiment read every row of the Clean dataset "
            f"<code>{page.escaped_text(str(read['clean_dataset']))}</code>: no Split is cut, "
            "since each Factor was assigned at random and every row answers the hypotheses. "
            "That random assignment is taken as stated in the Run file: the rows can't show "
            "it. "
            f"Its design is {page.escaped_text(_with_article(str(read['kind'])))} design, "
            f"{replicated}, of the {'Factor' if one else 'Factors'} {factors}.{others}</p>"
            f"{aliases}"
            f"{report.artifact_table_html(links.artifacts[CELLS_ID])}"
            f'<p class="method">Method: {guide}.</p>')


def _with_article(kind: str) -> str:
    return f"{'an' if kind[:1] in 'AEIOU' else 'a'} {kind}"


def _checks_html(links: report.ReportLinks) -> str:
    """Each group's rows against its planned share, and each balance column's standardized
    mean difference, with the lines they are judged by."""
    parts = [f"<p>The sample ratio check compares each group's rows with its planned share by "
             f"a chi-square test; a p-value below {number_text(SRM_P_VALUE)} warns that the "
             "rows weren't assigned as planned.</p>",
             report.artifact_table_html(links.artifacts[SAMPLE_RATIO_ID])]
    if BALANCE_ID in links.artifacts:
        parts += [f"<p>The balance check compares each column measured before treatment "
                  "between each Factor's groups by its standardized mean difference; past "
                  f"{number_text(BALANCE_LIMIT)} warns that the groups weren't alike to begin "
                  "with.</p>", report.artifact_table_html(links.artifacts[BALANCE_ID])]
    entries = ["sample-ratio-mismatch"]
    if BALANCE_ID in links.artifacts:
        entries.append("standardized-mean-difference")
    guide = ", ".join(report.guide_link(entry, links) for entry in entries)
    parts.append(f'<p class="method">Method: {guide}.</p>')
    return "".join(parts)


def _hypotheses_html(objective: Mapping[str, object], links: report.ReportLinks) -> str:
    """Each declared hypothesis, answered once on every row and adjusted by Holm's method,
    and what was found besides, marked exploratory."""
    hypotheses = objective["hypotheses"]
    holm = report.guide_link("holm", links)
    bh = report.guide_link("benjamini-hochberg", links)
    if not hypotheses:
        return (f"<p>The Objective declares no hypothesis, so every claim is exploratory, its "
                f"p-value adjusted with the rest of its Target's tests ({bh}).</p>")
    items = "".join(_hypothesis_html(hypothesis, links) for hypothesis in hypotheses)
    declared = ("1 hypothesis, answered once on every row; its p-value is left as it is, "
                f"since an adjustment over one hypothesis changes nothing ({holm})")
    if len(hypotheses) > 1:
        declared = (f"{number_text(len(hypotheses))} hypotheses, each answered once on every "
                    f"row, their p-values adjusted together ({holm})")
    return (f"<p>The Objective declares {declared}:</p><ul>{items}</ul><p>Every other term "
            "the design tests is exploratory, its p-value adjusted with the rest of its "
            f"Target's tests ({bh}): something to test in a later experiment, not an answer "
            "of this one. The Test ledger holds each.</p>")


def _hypothesis_html(hypothesis: Mapping[str, object], links: report.ReportLinks) -> str:
    """A declared hypothesis as a list item: its claim, its Target and its Factors."""
    factors = [report.column_html(str(name), links) for name in hypothesis["predictors"]]
    return (f"<li>{page.escaped_text(str(hypothesis['claim']))} "
            f"({report.column_html(str(hypothesis['target']), links)} by "
            f"{joined_as_list(factors)})</li>")


# --- Each Target's effects --------------------------------------------------------------------


def _target_section(result: DesignEffects, columns: Mapping[str, pd.Series], design: Design,
                    claims: list[Claim], links: report.ReportLinks) -> tuple[str, str, str]:
    """One Target's section, its anchor, heading and body: its warnings, what its claims say,
    its effects, its ANOVA and its graphs."""
    target = result.target
    effects = links.artifacts[artifact_id_of(EFFECTS_PREFIX, target)]
    parts = [f"<p>What the design found for {report.column_html(target, links)}, read on "
             "every row.</p>"]
    parts += [f'<p class="notice">Warning: {page.escaped_text(warning)}.</p>'
              for warning in result.warnings]
    in_points = (" A yes/no Target's effects are in percentage points: the chance at one "
                 "setting less the chance at the other." if result.yes_no else "")
    parts += _sentences_html(claims, effects.id)
    parts.append(f"<p>Each term's effect with its interval.{in_points}</p>"
                 f"{report.artifact_table_html(effects)}")
    anova_id = artifact_id_of(ANOVA_PREFIX, target)
    if anova_id in links.artifacts:
        parts.append(report.artifact_table_html(links.artifacts[anova_id]))
    parts += _graphs_html(result, columns, design, links)
    entries = ["factorial-designs", "logit" if result.yes_no else "two-way-anova"]
    if result.lenth is not None:
        entries.append("lenth-pse")
    guide = ", ".join(report.guide_link(entry, links) for entry in entries)
    parts.append(f'<p class="method">Method: {guide}.</p>')
    return (f"experiment-{id_name_of(target)}", f"{target}: each term's effect", "".join(parts))


def _graphs_html(result: DesignEffects, columns: Mapping[str, pd.Series], design: Design,
                 links: report.ReportLinks) -> list[str]:
    """A Target's graphs, each as a figure: the main effects plot, an interaction plot for
    each pair of Factors (its second of at most `MOST_LINES` levels) and, for a number Target,
    the residuals' Q-Q plot and the residuals against fitted values."""
    target = result.target
    drawn_for = report.drawn_from(links, artifact_id_of(EFFECTS_PREFIX, target))
    figures = [report.add_figure(main_effects_chart(
        columns, design, target, artifact_id_of(MAIN_EFFECTS_PREFIX, target),
        drawn_for=drawn_for), links, caption=MAIN_EFFECTS_CAPTION.format(target=target))]
    for first, second in itertools.combinations(design.factors, 2):
        if len(design.levels[second]) <= MOST_LINES:
            figures.append(report.add_figure(interaction_chart(
                columns, design, target, first, second,
                artifact_id_of(INTERACTION_PREFIX, target, first, second),
                drawn_for=drawn_for), links))
    if not result.yes_no:
        figures.append(report.add_figure(residuals_qq_chart(
            result, artifact_id_of(QQ_PREFIX, target), drawn_for=drawn_for), links,
            caption=QQ_CAPTION))
        figures.append(report.add_figure(residuals_fitted_chart(
            result, artifact_id_of(FITTED_PREFIX, target), drawn_for=drawn_for), links))
    return figures


# --- The best levels --------------------------------------------------------------------------


def _best_html(targets: list[str], design: Design, claims: list[Claim],
               links: report.ReportLinks) -> str:
    """Each Factor's levels against the best level, for each Target, each with what its claim
    says."""
    tables = [links.artifacts[artifact_id_of(BEST_PREFIX, target, factor)]
              for target, factor in itertools.product(targets, design.factors)]
    found, shown = "", ""
    for table in tables:
        found += "".join(_sentences_html(claims, table.id))
        shown += report.artifact_table_html(table)
    return ("<p>Each Factor's levels compared with its best level by Hsu's multiple "
            "comparisons with the best: a level whose interval reaches zero is tied for best. "
            "Each level's spread is read raw and with the other Factors held fixed (each row "
            "less its combination's mean, plus its level's), so another Factor's pull doesn't "
            f"widen it.</p>{found}{shown}"
            f'<p class="method">Method: {report.guide_link("comparison-with-the-best", links)}'
            ".</p>")


def _sentences_html(claims: list[Claim], artifact_id: str) -> list[str]:
    """What each claim resting on the Artifact `artifact_id` says, a paragraph each, beside its
    evidence; its numbers and badge are in the Summary."""
    return [f"<p>{page.escaped_text(claim.text)}</p>" for claim in claims
            if artifact_id in claim.citations]
