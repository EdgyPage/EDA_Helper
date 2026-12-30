"""The *Predictors ranked by effect size*, *Associations* and *Time to event* parts of each
Target's section in explore's Report: the effect sizes (drawn), the ranking tables, each
Predictor opening to its claim, the tests the Run file names, the association matrix, the
Target's blanket and the shared number graph; and for a time-to-event Target, its censoring
in counts, its Kaplan-Meier curves (drawn) of every Unit and by each category Predictor's
levels, each level's share without the event at each horizon and its median days.
"""

from __future__ import annotations

import re
from dataclasses import replace

import numpy as np
import pandas as pd

from . import intervals, page, report, survival
from .report_figures import add_figure, drawn_from, figure_drawn_from, table_or_collapsed_html
from .report_overview import Finding
from .report_statements import claim_html, claims_html
from .artifacts import artifact_id_of
from .report_pages import nothing_to_draw_note
from .charts_distributions import Chart, association_heatmap_chart
from .charts_findings import effect_sizes_chart, undirected_graph_chart
from .charts_time import kaplan_meier_chart
from .effect_sizes import FEWEST_ROWS_FOR_WOOLF, TWO_SIDED, Effect, direction_of
from .records import ArtifactData, Claim, StepInputs, UndirectedEdge
from .report_claims import Pointer, not_checked, one_sided_text
from .report_topics import TOPICS
from .report_explore_shared import (
    TESTED, YES_NO_TYPES, _escaped_with_code, _is_shared_by_many, _number_of,
    _stated_estimate_of,
)
from .run_plan import BLANKET_SOURCE, BLANKET_TABLE
from .steps_explore import _event_words_of
from .steps_explore_dataset import LINKS_RECORD, NUMBER_GRAPH_FIT
from .steps_explore_grid import CURVES, FOLLOW_UP, LEVELS
from .suite_tests import TESTS
from .text import number_text
from .wording import count_of, joined_as_list, level_words

# A measure's comparison of two levels, written after it in brackets: "(harbour less west)".
COMPARED_LEVELS = re.compile(r"^(.*\S) \(([^()]*)\)$")
# The Statistics guide's entries this part links.
RANKING_ENTRIES = ("benjamini-hochberg", "holm")
# How a yes/no Target's ranking says its odds ratios' intervals are chosen.
ODDS_INTERVAL_SENTENCE = (
    "An odds ratio's interval is exact where a group has under "
    f"{number_text(FEWEST_ROWS_FOR_WOOLF)} yes or under {number_text(FEWEST_ROWS_FOR_WOOLF)} "
    "no, else Woolf's log interval, which is close to the exact one there and quick at any "
    "size; each claim says which. ")
# Why a test of a Predictor isn't checked on the Confirmation part, as a finding says it:
# an exploratory test, and a declared one, which is primary all the same.
TESTS_NOT_CHECKED = ("explore runs each test once, on the eligible Training rows; the "
                     "Confirmation part, set aside for checking, scores the chosen models, "
                     "not the tests")
DECLARED_NOT_CHECKED = ("a declared test is primary on the eligible Training rows, where "
                        "explore runs it once; the Confirmation part, set aside for checking, "
                        "scores the chosen models, not the tests")
# Where a finding about a test points: the Test ledger holds every test's row.
TEST_LEDGER = Pointer(table="Test ledger")


# --- Predictors ranked by effect size, and associations ---------------------------------------


def _ranked_html(inputs: StepInputs, links: report.ReportLinks,
                 profile: dict[str, object]) -> str:
    """The Predictors ranked by the size of their effect, in the Target's units first: their
    effect sizes drawn, the ranking tables (the declared hypotheses' first, with
    Holm's adjustment, then the rest, with Benjamini-Hochberg's), each Predictor opening to
    its claim, the tests the Run file names, and the Target's difference where each
    Predictor is missing, adjusted with the rest."""
    target = str(profile["target"])
    ids = [artifact_id_of("table:tests-ranked", target, "declared"),
           artifact_id_of("table:tests-ranked", target)]
    rankings = [links.artifacts[ranking] for ranking in ids if ranking in links.artifacts]
    entries, odds_interval = RANKING_ENTRIES, ""
    if profile["target_type"] in YES_NO_TYPES:
        entries, odds_interval = (*RANKING_ENTRIES, "odds-ratio"), ODDS_INTERVAL_SENTENCE
    shown = ["<p>Each Predictor, ranked by how large a difference in "
             f"{page.escaped_text(target)} goes with it: in the Target's own units where the "
             "test gives one, else by its standardized measure, never by its p-value. A "
             "Predictor a declared "
             "hypothesis names is ranked apart, with Holm's adjustment across the declared "
             "hypotheses; the rest take Benjamini-Hochberg's across them, together with any "
             "difference where a Predictor is missing, shown last. Each Predictor below "
             "opens to its claim: its tests, the assumptions checked and its "
             f"{level_words(links.level, 'interval')}. "
             f"{odds_interval}{report.guide_links(entries, links)}</p>"]
    shown += _shared_rows_html(links, profile)
    effects = _effects_figure(inputs, links, rankings, profile)
    if effects:
        shown.append(effects)
    claims = [claim for claim in inputs.earlier[TESTED].claims if claim.target == target]
    for ranking in rankings:
        shown.append(table_or_collapsed_html(_ranking_as_shown(ranking)))
        shown += _ranked_claims_html(inputs, profile, ranking, claims, links)
    named = [claim for claim in claims if _cites_named_test(claim, target)]
    if named:
        shown.append("<p>The tests the Run file's suite names, each exploratory and not "
                     "adjusted with the grid's:</p>")
        shown.append(claims_html(named, links))
    missing = [claim for claim in claims if _cites_missingness(claim, target)]
    if missing:
        shown.append(f"<p>How {page.escaped_text(target)} differs on the rows missing a "
                     "Predictor, against the rows that hold it, for each Predictor missing on "
                     "1% of its rows or more: rows that go missing in a way that goes with "
                     "the Target aren't a fair sample, so dropping or filling them changes "
                     "what the rest of the run sees. Each is exploratory, adjusted with the "
                     "ranking's tests.</p>")
        shown.append(claims_html(missing, links))
    return "\n".join(shown)


def _shared_rows_html(links: report.ReportLinks, profile: dict[str, object]) -> list[str]:
    """A warning that names each Predictor read from another dataset where many rows share one
    of its rows: the intervals and p-values count them as separate."""
    record = links.artifacts.get(artifact_id_of(LINKS_RECORD, str(profile["dataset"])))
    if record is None:
        return []
    columns = []
    for link in record.data["links"]:
        if _is_shared_by_many(link):
            columns += [f"`{name}`" for name in link["columns"].values()
                        if name in profile["predictors"]]
    if not columns:
        return []
    its = "its" if len(columns) == 1 else "their"
    named = _escaped_with_code(joined_as_list(columns))
    return [f'<p class="warning">{named}: many rows share one row of another dataset, so '
            f"{its} intervals may be too narrow, and for the "
            f"same reason {its} p-values can be too small.</p>"]


def _ranking_as_shown(ranking: ArtifactData) -> ArtifactData:
    """Show effects and tested methods. Each Claim and the Test ledger show the p-values."""
    columns = ranking.data.columns.difference(page.P_VALUE_COLUMNS, sort=False)
    shown = ranking.data[columns].replace([np.inf, -np.inf], np.nan)
    caption = f"{ranking.caption} The table in the Data packet includes the p-values."
    return replace(ranking, data=shown, caption=caption)


def _cites_named_test(claim: Claim, target: str) -> bool:
    """Whether `claim` rests on a test the Run file's suite names for `target`."""
    prefix = artifact_id_of("test:named", target)
    return any(citation.startswith(f"{prefix}-") for citation in claim.citations)


def _cites_missingness(claim: Claim, target: str) -> bool:
    """Whether `claim` is `target`'s difference where a Predictor is missing."""
    prefix = artifact_id_of("test:missingness", target)
    return any(citation.startswith(f"{prefix}-") for citation in claim.citations)


def _ranked_claims_html(inputs: StepInputs, profile: dict[str, object], ranking: ArtifactData,
                        claims: list[Claim], links: report.ReportLinks) -> list[str]:
    """Each ranked Predictor's claim, in rank order, behind a line giving its rank and effect,
    which opens it: the claim whose Citations hold the ranked test's Artifact."""
    target = str(profile["target"])
    points = profile["target_type"] in YES_NO_TYPES
    shown = []
    for row in ranking.data.to_dict("records"):
        test = _test_of(inputs, target, row)
        matched = [claim for claim in claims if test is not None and test.id in claim.citations]
        if matched:
            claim = claim_html(matched[0], links)
            shown.append(page.collapsed(_ranked_line(row, points, links.level), claim))
    return shown


def _test_of(inputs: StepInputs, target: str, row: dict[str, object]) -> ArtifactData | None:
    """The Artifact of the test a ranking's `row` ranks for `target`: the one whose id ends in
    the test's name and whose data names `target` and the row's Predictor. Its id writes the
    columns as file names (`suite_tests._artifact_id`), so it isn't rebuilt here."""
    names = {"target": target, "predictor": row["predictor"]}
    for artifact in inputs.earlier[TESTED].artifacts:
        if (artifact.id.endswith(f"-{row['test']}") and isinstance(artifact.data, dict)
                and all(artifact.data.get(key) == name for key, name in names.items())):
            return artifact
    return None


def _ranked_line(row: dict[str, object], points: bool, level: float) -> str:
    """A ranked Predictor's line, as text: its rank, its name and its effect, in the Target's
    units first, then standardized, each with its interval at confidence `level`. `points` says
    the Target is a yes/no, whose effect in its units is a share, written in percentage
    points."""
    scale, unit = 1.0, ""
    if points:
        scale, unit = 100.0, " percentage points"
    effects = []
    for measure, estimate, low, high, times, after in (
            ("measure", "estimate", "low", "high", scale, unit),
            ("standardized measure", "standardized", "standardized low", "standardized high",
             1.0, "")):
        if _is_number(row[estimate]):
            value, lowest, highest = (_number_of(row[key] * times)
                                      for key in (estimate, low, high))
            ends = (row[low] * times, row[high] * times)
            interval = f"{level_words(level, 'interval')} {lowest} to {highest}"
            if direction_of(ends) != TWO_SIDED:
                interval = one_sided_text(ends, level)
            effects.append(f"{row[measure]} {value}{after} ({interval})")
    if _tests_disagree(row):
        titles = {test.name: test.title for test in TESTS}
        effects.append(f"{titles[str(row['test'])]} and {titles[str(row['rank test'])]} "
                       "have original p-values on opposite sides of the "
                       f"{_test_level(level)} cutoff")
    return f"{row['rank']}. {row['predictor']}: {'; '.join(effects)}"


def _tests_disagree(row: dict[str, object]) -> bool:
    """Whether both tests ran and the ranking found that they disagree."""
    agree = row["tests agree"]
    return isinstance(agree, (bool, np.bool_)) and not bool(agree)


def _test_level(level: float) -> str:
    """The test cutoff corresponding to the run's confidence level."""
    return intervals.level_text(intervals.significance_level_of(level))


def _disagreements_sentence(rankings: list[ArtifactData], level: float) -> str:
    """Name the Predictors with disagreeing tests in the effect sizes' caption."""
    named = []
    for ranking in rankings:
        named += [str(row["predictor"]) for row in ranking.data.to_dict("records")
                  if _tests_disagree(row)]
    if not named:
        return ""
    return (f"For {joined_as_list(named)}, the main test and its rank check have one "
            f"original p-value below the {_test_level(level)} cutoff and one at or above it. "
            "The Test ledger lists the main test and its rank check in separate rows.")


def _is_number(value: object) -> bool:
    """Whether `value`, from a table, is a number and not missing."""
    return isinstance(value, (int, float, np.integer, np.floating)) and not pd.isna(value)


def _effects_figure(inputs: StepInputs, links: report.ReportLinks,
                    rankings: list[ArtifactData], profile: dict[str, object], *,
                    graph: str = "graph:effect-sizes") -> str:
    """Each ranked Predictor's effect sizes with their intervals, in the Target's units (as the
    Run file names them, days for a time-to-event Target, or "<Target>'s units" where it
    names none) and standardized, drawn with
    `charts_findings`' effect sizes from each ranked test's Artifact, under the id `graph`
    and the Target; empty where no test gave one. A measure comparing two levels names them
    beside its Predictor, so Predictors of one measure share an axis."""
    target = str(profile["target"])
    unit, scale = f"{target}'s units", 1.0
    if profile["units"] != "":
        unit = str(profile["units"])
    if profile["time_to_event"] is not None:
        unit = "days"
    if profile["target_type"] in YES_NO_TYPES:
        unit, scale = "percentage points", 100.0
    labels = []
    effects = []
    tests = []
    for ranking in rankings:
        for row in ranking.data.to_dict("records"):
            test = _test_of(inputs, target, row)
            if test is None:
                continue
            for key, standardized in (("in units", False), ("standardized", True)):
                if isinstance(test.data.get(key), dict):
                    label, effect = _effect_of(str(row["predictor"]), test.data[key],
                                               standardized, scale)
                    labels.append(label)
                    effects.append(effect)
                    tests.append(test)
    if not effects:
        return ""
    sources = list({test.id: test for test in tests}.values())
    drawn_for = drawn_from(links, tests[0].id, ledger_ids=[test.id for test in sources])
    chart = effect_sizes_chart(labels, effects, unit, artifact_id_of(graph, target),
                               drawn_for=drawn_for)
    caption = (f"{chart.artifact.caption} Drawn from each ranked test's Artifact, their files "
               f"listed after the graph's own under Data packet. "
               f"{_disagreements_sentence(rankings, links.level)}")
    return add_figure(chart, links, sources=sources, caption=caption)


def _effect_of(predictor: str, shown: dict[str, object], standardized: bool,
               scale: float) -> tuple[str, Effect]:
    """A test Artifact's effect, as its JSON holds it, with the label its row takes: the
    Predictor, and the two levels a comparison names, moved from the measure. An effect in
    the Target's units is multiplied by `scale`: 100 makes a share percentage points."""
    if standardized:
        scale = 1.0
    measure = str(shown["measure"])
    label = predictor
    compared = COMPARED_LEVELS.match(measure)
    if compared is not None:
        measure = compared.group(1)
        label = f"{predictor} ({compared.group(2)})"
    low, high = shown["95% interval"]
    effect = Effect(measure=measure, estimate=_float_of(shown["estimate"]) * scale,
                    interval=(_float_of(low) * scale, _float_of(high) * scale),
                    interval_method=str(shown["interval method"]), standardized=standardized,
                    n=int(shown["n"]))
    return label, effect


def _float_of(value: object) -> float:
    """A JSON number as a float, a missing one (None) as NaN."""
    if value is None:
        return float("nan")
    return float(value)


def _associations_html(links: report.ReportLinks, target: str, dataset: str) -> str:
    """Show the association matrix and any shared Training number graph."""
    matrix = links.artifacts.get(artifact_id_of("table:associations", target))
    shown = []
    if matrix is None:
        shown.append("<p>No association matrix was made for this Target.</p>")
    else:
        entries = ("pearson-r", "spearman-rho", "correlation-ratio", "cramers-v")
        guide = report.guide_links(entries, links)
        shown.append(f"<p>{page.escaped_text(matrix.caption)} {guide}</p>")
        shown.append(_associations_figure(links, target))
    graph = links.artifacts.get(artifact_id_of(NUMBER_GRAPH_FIT, dataset))
    if graph is not None and graph.data["first_target"] == target:
        shown.append(_number_graph_html(graph, links))
    return "\n".join(shown)


# The id prefix of the grid of how strongly each pair of a Target's Predictors goes together.
ASSOCIATIONS_GRAPH = "graph:associations"


def _associations_figure(links: report.ReportLinks, target: str) -> str:
    """How strongly each pair of `target`'s Predictors goes together, drawn as a heatmap from
    the association matrix; empty where the run made none. The Associations part draws it,
    and Feature engineering points at it (`_overlap_pointer`): a graph is drawn once."""
    matrix = links.artifacts.get(artifact_id_of("table:associations", target))
    if matrix is None:
        return ""
    chart = association_heatmap_chart(matrix.data, artifact_id_of(ASSOCIATIONS_GRAPH, target),
                                      drawn_for=drawn_from(links, matrix.id))
    return figure_drawn_from(chart, matrix, links)


def _overlap_pointer(links: report.ReportLinks, target: str) -> str:
    """Feature engineering's line in its graph's place, pointing at the association grid of
    `target`'s Predictors that the Associations part of Patterns and relationships draws,
    the overlap pruning reads, so it isn't drawn twice; empty where the run made no
    association matrix."""
    if artifact_id_of("table:associations", target) not in links.artifacts:
        return ""
    return nothing_to_draw_note(
        f"This section's graph is the association grid "
        f"{artifact_id_of(ASSOCIATIONS_GRAPH, target)}, in {TOPICS['eda'].name}, part "
        f"{target} — Associations: how strongly each pair of Predictors goes together, "
        "the overlap pruning reads. It is drawn there once, not again here.")


def _blanket_html(links: report.ReportLinks, target: str) -> str:
    """Show the Training-selected blanket with its measurements on Validation."""
    blanket = links.artifacts.get(artifact_id_of(BLANKET_TABLE, target))
    if blanket is None:
        return ""
    guide = report.guide_link("markov-blanket", links, fallback="Markov blanket")
    selected = ("The blanket uses Predictors offered before the Run plan Decisions. "
                "Explore searches on Training and measures the selected columns on Validation. "
                "One Unit can be an order with several rows.")
    source_id = artifact_id_of(BLANKET_SOURCE, target)
    source = ""
    if source_id in links.artifacts:
        source = report.citation_chips([source_id], links)
    table = blanket.data.copy()
    table["Column"] = [
        page.HtmlCell(html=report.column_html(name, links)) for name in table["Column"]]
    return (f"<p>{guide}. {selected} {source}</p>"
            f"{table_or_collapsed_html(replace(blanket, data=table))}")


def _number_graph_html(fit: ArtifactData, links: report.ReportLinks) -> str:
    """Draw the Clean dataset's shared number graph from its saved Training fit."""
    data = fit.data
    guide = report.guide_link("gaussian-graphical-model", links,
                              fallback="Gaussian graphical model")
    dataset = page.escaped_text(data["dataset"])
    title = f"{guide} for {dataset}"
    source = report.citation_chips([fit.id], links)
    sample = _number_graph_sample_html(data, fit.n)
    if data["why_not_fitted"] is not None:
        why = page.escaped_text(data["why_not_fitted"])
        return f"<p>{title}. {why} {sample}{_fitted_once_html(data, links)} {source}</p>"
    columns = data["columns"]
    sources = data["column_sources"]
    datasets = list(dict.fromkeys([data["dataset"], *(sources[name] for name in columns)]))
    drawn_for = replace(drawn_from(links, fit.id), datasets=datasets)
    edges = [UndirectedEdge(**edge) for edge in data["edges"]]
    chart = undirected_graph_chart(
        columns, edges, artifact_id_of("graph:number-columns", data["dataset"]),
        drawn_for=drawn_for, rows_drawn=fit.n,
        rows_left_out=data["marked_left_out"] + data["unsampled"] + data["incomplete"])
    fitted = ", ".join(_number_graph_columns(data, links))
    method = ("The fit uses number columns put on a common scale by rank. It chooses how "
              "strongly to shrink the relationships by fitting and scoring on five groups "
              f"in turn, keeping each Unit's rows together. {sample}")
    return (f"<p>{title}. It uses the number Targets and kept number Predictors across all "
            "Targets that use this Clean dataset. Each arc joins two columns estimated to "
            "be related once every other "
            f"number column is adjusted for. Columns fitted: {fitted}."
            f"{_fitted_once_html(data, links)}</p>"
            f"{add_figure(chart, links, sources=[fit], method=method)}")


def _number_graph_columns(data: dict[str, object], links: report.ReportLinks) -> list[str]:
    """The fitted columns, naming any Derived set that supplies one."""
    named = []
    for name in data["columns"]:
        source = data["column_sources"][name]
        shown = report.column_html(name, links)
        if source != data["dataset"]:
            shown += f" from {page.escaped_text(source)}"
        named.append(shown)
    return named


def _fitted_once_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """Which columns the fit left out beside the column each was transformed from or into, and
    why, to follow a sentence; empty where it left none out or an earlier version ran it."""
    pairs = [f"{report.column_html(name, links)} ({report.column_html(kept, links)} was fitted "
             "instead)"
             for name, kept in data.get("fitted_once", {}).items()]
    if not pairs:
        return ""
    return (f" Left out: {joined_as_list(pairs)}. One of each pair is a transform of the "
            "other, such as its log, so their ranks say the same thing, and fitting both "
            "would split each relationship between them. Read the fitted one's arcs as the "
            "pair's.")


def _number_graph_sample_html(data: dict[str, object], fitted_rows: int) -> str:
    """Distinguish exclusions by the Split, the draw and incomplete sampled rows."""
    skipped = count_of(data["marked_left_out"], "Training row")
    marked = f"The Split marked {skipped} to leave out."
    if data["sample"] is None:
        return marked
    incomplete = data["incomplete"]
    fitted = count_of(fitted_rows, "row")
    if data["unsampled"]:
        sample = page.escaped_text(data["sample"])
        scope = f"The Training sample from the eligible rows was {sample}."
        missing_rows = count_of(incomplete, "sampled Training row")
    else:
        eligible = count_of(fitted_rows + incomplete, "eligible Training row")
        scope = f"The fit considered all {eligible}."
        missing_rows = count_of(incomplete, "eligible Training row")
    return (f"{marked} {scope} It used {fitted} with complete values. "
            f"{missing_rows} had a missing or non-finite value.")


# --- Time to event ----------------------------------------------------------------------------


def _time_to_event_html(links: report.ReportLinks, profile: dict[str, object]) -> str:
    """A time-to-event Target's part: how many Units were censored, in counts, with any
    warning on the follow-up; then the Kaplan-Meier curves of every Unit and of each category
    Predictor's levels (drawn), each with its levels' table, and, by a Predictor, each
    level's share without the event at each horizon, against the others, and its median
    days. Empty for any other Target."""
    if profile["time_to_event"] is None:
        return ""
    target = str(profile["target"])
    follow_up = links.artifacts[artifact_id_of(FOLLOW_UP, target)].data
    event = page.escaped_text(_event_words_of(profile["time_to_event"]))
    censoring = survival.censoring_sentence(int(follow_up["censored"]),
                                            int(follow_up["followed"]), noun="Units",
                                            event=event)
    said = [censoring, *(page.escaped_text(warning) for warning in follow_up["warnings"]),
            "Each curve steps down at each day an event was seen; a censored Unit leaves it "
            "without a step.", report.guide_links(("kaplan-meier", "log-rank", "rmst"), links)]
    shown = [f"<p>{' '.join(said)}</p>"]
    for name in ["", *follow_up["by"]]:
        curves = links.artifacts[artifact_id_of(CURVES, target, name)]
        levels = links.artifacts[artifact_id_of(LEVELS, target, name)]
        if name:
            shown.append(f"<h4>By {page.escaped_text(name)}</h4>")
        shown.append(figure_drawn_from(
            _kaplan_meier_chart_of(links, target, name, curves, levels, follow_up), curves,
            links))
        if name:
            rows = levels.data.to_dict("records")
            sentences = [_horizon_sentence(day, rows, event) for day in follow_up["horizons"]]
            shown.append(f"<p>{' '.join(sentences)}</p>")
            shown.append(f"<p>{_medians_sentence(rows, event)}</p>")
        shown.append(table_or_collapsed_html(levels))
    return "\n".join(shown)


def _kaplan_meier_chart_of(links: report.ReportLinks, target: str, name: str,
                           curves: ArtifactData, levels: ArtifactData,
                           follow_up: dict[str, object]) -> Chart:
    """The Kaplan-Meier chart of one view, drawn from its curves' table and its levels'
    medians, its caption's counts the follow-up's."""
    drawn = []
    for row in levels.data.to_dict("records"):
        group, steps = None, curves.data[curves.data["group"] == ""]
        if name:
            group = str(row["level"])
            steps = curves.data[curves.data["group"] == group]
        drawn.append(survival.Curve(
            group=group, time=steps["day"].to_numpy(float),
            share=steps["share"].to_numpy(float), lower=steps["lower"].to_numpy(float),
            upper=steps["upper"].to_numpy(float), median=float(row["median days"]),
            median_interval=(float(row["median low"]), float(row["median high"]))))
    followed = int(follow_up["followed"])
    counted = survival.Durations(
        rows=np.arange(followed), time=np.zeros(followed), event=np.zeros(followed, bool),
        entry=np.zeros(followed), censored=int(follow_up["censored"]),
        delayed=int(follow_up["delayed"]), left_out=int(follow_up["left_out"]), warnings=[])
    return kaplan_meier_chart(counted, drawn, target,
                              artifact_id_of("graph:kaplan-meier", target, name),
                              group_column=name or None,
                              drawn_for=drawn_from(links, curves.id))


def _horizon_sentence(day: int, rows: list[dict[str, object]], event: str) -> str:
    """Each level's share of Units without the `event` (HTML) at `day`, as HTML, the level
    the most without it first and the rest against it, then any not followed that long."""
    shares = [(page.escaped_text(str(row["level"])), float(row[f"share at {day} days"]),
               (float(row[f"share at {day} days low"]),
                float(row[f"share at {day} days high"]))) for row in rows]
    shares.sort(key=lambda share: (np.isnan(share[1]), -share[1]))
    return survival.share_at_horizon_sentence(day, shares, noun="Units", event=event)


def _medians_sentence(rows: list[dict[str, object]], event: str) -> str:
    """Each level's median days to the `event`, estimated from its Kaplan-Meier curve, with
    its interval, or that the curve stays above half to the last day followed, as HTML."""
    medians = []
    for row in rows:
        median = float(row["median days"])
        name = page.escaped_text(str(row["level"]))
        if np.isnan(median):
            medians.append(f"{name} not reached")
            continue
        low, high = float(row["median low"]), float(row["median high"])
        interval = ""
        if np.isfinite(low) and np.isfinite(high):
            interval = f" ({number_text(low)} to {number_text(high)})"
        medians.append(f"{name} {number_text(median)} days{interval}")
    return (f"The median days to {event}, estimated from each level's Kaplan-Meier curve: "
            f"{joined_as_list(medians)}. Not reached means the curve stays above half to the "
            "last day followed.")


# --- A test as a Principal finding ------------------------------------------------------------


def _test_finding(inputs: StepInputs, claim: Claim, level: float) -> Finding | None:
    """`claim`, a test of one Predictor against its Target, as a Principal finding: its effect
    in the Target's units, or standardized where it has none, with its interval, under
    Hypothesis testing where a declared hypothesis names it, else under EDA, at the run's
    confidence `level`; None where it gives no number with an interval on both sides."""
    test = _predictor_test_of(inputs, claim)
    if test is None or claim.interval is None:
        return None
    stated = _stated_estimate_of(claim.estimate, *claim.interval)
    if stated is None:
        return None
    return Finding(
        topic="hypothesis_testing" if claim.primary else "eda", evidence=test.id,
        targets=(str(claim.target),), what=_test_what(claim, test.data),
        number=stated.number, interval=stated.interval, unit=claim.units, level=level,
        pointer=TEST_LEDGER,
        how_sure=not_checked(DECLARED_NOT_CHECKED if claim.primary else TESTS_NOT_CHECKED))


def _predictor_test_of(inputs: StepInputs, claim: Claim) -> ArtifactData | None:
    """The test `claim` cites first, where it is a test of one Predictor against the Target;
    None where it cites none, or one of anything else."""
    tests = {artifact.id: artifact for artifact in inputs.earlier[TESTED].artifacts}
    test = tests.get(claim.citations[0]) if claim.citations else None
    if test is None or not isinstance(test.data, dict) or "predictor" not in test.data:
        return None
    return test


def _test_what(claim: Claim, test: dict[str, object]) -> str:
    """What `claim`'s number measures, of its Target by the test's Predictor: the effect in
    the Target's units, which a test's claim states wherever it has one, else standardized;
    a difference between two levels names them. A yes/no Target's shares are "of yes for"
    it, not "of yes of" it."""
    stated_effect = test.get("in units" if claim.effect_in_units is not None
                             else "standardized")
    measure = claim.standardized_measure
    if isinstance(stated_effect, dict):
        measure = stated_effect["measure"]
    target, predictor = str(claim.target), test["predictor"]
    compared = COMPARED_LEVELS.match(measure)
    measured = measure if compared is None else compared[1]
    of = "for" if measured.endswith(" of yes") else "of"
    if compared is None:
        return f"{measure} {of} {target} by {predictor}"
    return f"{compared[1]} {of} {target} by {predictor} ({compared[2]})"
