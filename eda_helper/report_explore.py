"""explore's Report, built in the Report's shell (`report.py`) from the results of explore's
steps and their Artifacts.

Its own sections, between the shell's Summary and its Lineage:

- **The Run plan**: its Proposal, with any warning and the reason its Decision gave, and its
  tables (`table:run-plan`, `table:run-plan-groups`).
- **One section per Target**, after an index of them, each in this order:
  - *What explore read*: the Clean dataset, the Target's type, its Predictors (each linking
    its Lineage), the Unit key, the date and its years of history, the transforms prepare
    made, and the Target in the Training and Validation parts (`profile:explore-<t>`,
    `table:target-by-part-<t>`).
  - *Distributions*, shown whole rather than as one average: each measure's
    quantiles, each category's rows at each level (drawn), each measure's distribution fits
    as read and after its transform, the box plots' five numbers per level, and the weekly
    control charts (drawn), with a sentence for each week outside its limits.
  - *Predictors ranked by effect size*: the effect sizes (drawn), the ranking tables, and each
    Predictor opening to its claim: its tests, the assumptions checked and its interval; then
    the tests the Run file names.
  - *Associations*: the association matrix, the Target's Validation measurements for its
    Training blanket, and the shared number graph once per Clean dataset.
  - *Collinearity and pruning*, with each pruning Proposal.
  - *Models*: the Predictors each list reads, each model's misses on the Validation part
    against the baseline, full and pruned, drawn as dots by their spread (never one mean
    score), the scores, each model's confusion matrix (a Target of classes) or its error
    distribution (a number Target: the percentiles, and a histogram for each model chosen on
    the Validation part), the checks with their reasons and Proposals, and each fit's
    details.
  - *Model cards*: each fitted model's card in plain words (`model-card:<t>-<model>`), linking
    its JSON copy in the Data packet: its Predictors, each linking its Lineage, with their
    transforms, pooled levels and fills; its settings beside their defaults; its seed and
    sample; and its formula with every coefficient's interval, its rules (the shallow tree),
    or its permutation importances on a stated Validation sample.
  - *Segments*: for each view (the Target, or each class against the rest) the best overall
    model's misses in each Segment, drawn as dots with intervals; the best model per Segment;
    the Segments under the floors named as using the overall model.
  - *Leads*, in their fixed wording, each with the share of its gap the columns
    close and its data problems.
  - *The Confirmation part*: how many times it was opened, the chosen models' scores there
    (drawn), their confusion matrices or error distributions, their claims (each marked
    "Checked on Confirmation", never primary), and the found Segments scored again.

The shell adds the rest: the Summary with every claim, each Predictor's (and Target's) Lineage
from its Raw data columns, rows dropped and why, every Decision and sample, run times, the Test
ledger with each Run plan warning's reason, and the Methods appendix. The Report computes
nothing beyond what it shows: each graph is drawn from a step's Artifacts in the Data packet,
and its caption (`report.add_figure`) links the graph's own files, which the runner writes
beside the Report, then those Artifacts' files. What the Artifacts hold as numbers rather than
rows (the box plots' five numbers, the fits' measures, the calibration bands) is shown as
tables. A score on the Confirmation part says how many times the run opened that part, from
the runner's record, which no step can read.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import interactions, intervals, page, report
from .artifacts import artifact_id_of, packet_path_of
from .cache import Histogram
from .charts_distributions import CSS as DISTRIBUTION_CSS
from .charts_distributions import (Chart, association_heatmap_chart, histogram_chart_of,
                                   in_units_of, level_counts_chart)
from .charts_findings import CSS as FINDINGS_CSS
from .charts_findings import (
    CONTROL_CHART_WORDS,
    control_chart,
    effect_sizes_chart,
    model_errors_chart,
    segment_gaps_chart,
    undirected_graph_chart,
)
from .charts_models import CSS as MODEL_CSS
from .charts_models import learning_curve_chart, model_curve_chart
from .charts_winner import charts_from_tables
from .costs import reads_setting
from .effect_sizes import FEWEST_ROWS_FOR_WOOLF, TWO_SIDED, Effect, direction_of
from .features import FEATURE_CATALOG
from .lineage import add_lineage_entry, read_lineage
from .model_cards import card_id_of, terms_text_of
from .paths import PACKET_FOLDER
from .records import ArtifactData, Claim, LineageEntry, Proposal, Sample, StepInputs
from .records import LearningCurve, ModelCurve, UndirectedEdge
from .run_file import SAMPLE_ROWS_SETTING, SETTINGS, ModelSetting, out_model_warnings
from .run_plan import BASELINE_ROW, BLANKET_SOURCE, BLANKET_TABLE, FITTED_MODEL_NAME
from .run_plan import models_offered_for
from .drift import ADVERSARIAL_AUC, ADVERSARIAL_PREDICTORS, STABILITY_INDEX_BOUNDS
from .segments import (FIXED_SHARE, FLOOR_ROWS, FLOOR_UNITS, SEGMENT_TEST_METHOD,
                       UNUSUAL_SEGMENT, found_note_of,
                       leaderboard_slots_of, ranking_measures_of, ranking_rule_of)
from .steps_explore import (ACCEPTED_INTERACTIONS, ADVERSARIAL_ID, FEATURE_PROPOSAL_PREFIX,
                            FEATURE_TABLE, PSI_PARTS_ID, PSI_YEARS_ID,
                            UNUSUAL_DIFFERENCES_ID, UNUSUAL_ROWS_ID,
                            INTERACTION_SCREEN,
                            INTERACTION_SEGMENTS,
                            INTERACTION_TESTS, LEARNING_CURVE_DATA,
                            MISSINGNESS, MISSINGNESS_ENTRY, MODELS_PROFILE, MODEL_CURVE_DATA,
                            NUMBER_GRAPH_FIT,
                            SCORE_DETAIL_IDS, SEGMENTS_PROFILE, WEIGHTS_SENTENCE,
                            WITH_INTERACTIONS,
                            _pooled_levels_id)
from .suite_control_charts import CHARTS, RUN_RULES, ChartPanel, ControlChart
from .suite_models import BAYESIAN_NETWORK_ROW, NUMBER_TYPES, model_row
from .suite_tests import STANDARD_TESTS, TESTS
from .suite_transforms import transform_row
from .text import duration_text, number_text
from .winner_checks import WarningFacts, warnings_of
from .wording import (count_of, joined_as_list, level_words, sample_size_text,
                      unusual_point_sentence)

TITLE = "explore's Report"
# explore's steps, by their functions' names, whose results the Report reads.
STEP_TWO = "clean_dataset_and_objective"
DISTRIBUTIONS = "distributions"
TESTED = "predictors_against_targets"
PRUNING = "collinearity_and_pruning"
MODELS = "models"
SEGMENTS = "segments_and_leads"
CONFIRMATION = "confirmation"
RUN_PLAN_STEP = "run_plan_proposal"
# The Run plan's Proposal and its tables.
RUN_PLAN_ID = "run-plan"
RUN_PLAN_TABLES = ("table:run-plan", "table:run-plan-groups")
# The Target types (as prepare names them) whose models are chosen for each class against
# the rest, and those read as a yes/no.
CLASS_TYPES = ("categorical", "ordinal")
YES_NO_TYPES = ("boolean",)
# Each column type as a sentence names it.
TYPE_WORDS = {"numeric": "a number", "integer": "a whole number", "boolean": "a yes/no",
              "categorical": "a category", "ordinal": "an ordered category",
              "date": "a date", "timestamp": "a date and time"}
# The model no view compares: the 90th-percentile quantile regression aims above the middle
# on purpose (`steps_explore`).
NOT_COMPARED_ROWS = ("quantile_p90",)
# The measures a Segment's or a model's misses are drawn by: a number Target's
# 90th-percentile and median miss, or a yes/no view's AUC and calibration.
NUMBER_MEASURES = ["p90_error", "median_error"]
YES_NO_MEASURES = ["auc", "calibration"]
# The two-way ANOVA has no row of the tests table; its guide entry, for the Test ledger.
TWO_WAY_ANOVA = ("two_way_anova", "two-way-anova")
# The run rule that flags a point beyond its control chart's limits, always read.
BEYOND_THE_LIMITS = "western_electric_1"
# A table with more rows than this is shown collapsed, never cut.
LONG_TABLE_ROWS = 30
# A measure's comparison of two levels, written after it in brackets: "(harbour less west)".
COMPARED_LEVELS = re.compile(r"^(.*\S) \(([^()]*)\)$")
# The Statistics guide's entries each part links.
DISTRIBUTION_ENTRIES = ("why-no-mean-for-skewed-data", "skew-and-qq-correlation", "aic",
                        "anderson-darling", "qq-plot")
CONTROL_CHART_ENTRIES = ("i-mr-chart", "western-electric-rules")
RANKING_ENTRIES = ("benjamini-hochberg", "holm")
# How a yes/no Target's ranking says its odds ratios' intervals are chosen.
ODDS_INTERVAL_SENTENCE = (
    "An odds ratio's interval is exact where a group has under "
    f"{number_text(FEWEST_ROWS_FOR_WOOLF)} yes or under {number_text(FEWEST_ROWS_FOR_WOOLF)} "
    "no, else Woolf's log interval, which is close to the exact one there and quick at any "
    "size; each claim says which. ")
COLLINEARITY_ENTRIES = ("vif", "gvif", "condition-indices", "vif-pruning")
# The Statistics guide entry on the fills a model reads, which the fills link once the guide
# page holds it.
FILL_ENTRY = "filling-missing-values"
MODEL_ENTRIES = ("baseline-model", "skill-against-baseline", "unit-resampled-interval",
                 "why-no-stepwise")
# The entries of the measures beside the misses' spread: a number Target's, with its error
# distribution's, and a Target of classes'.
NUMBER_SCORE_ENTRIES = ("mae-and-rmse", "r-squared", "why-no-mean-for-skewed-data",
                        "error-distribution", "freedman-diaconis-bins")
CLASS_SCORE_ENTRIES = ("confusion-matrix", "accuracy-and-balanced-accuracy",
                       "precision-recall-f1", "log-loss")
# The start of the id of the Confirmation part's scores table.
CONFIRMATION_SCORES = "table:confirmation-scores-"
# The parts of the Split a graph's rows were scored on, as `charts_findings`' graphs name them.
VALIDATION_PART, CONFIRMATION_PART = "Validation", "Confirmation"
SEGMENT_ENTRIES = ("segment-error-measures", "tree-on-errors-and-scan", "segment-clusters",
                   "unit-resampled-interval", "benjamini-hochberg")
# Each part of a Target's section, by its anchor's end and its heading, in order.
PARTS = (("read", "What explore read"), ("distributions", "Distributions"),
         ("ranked", "Predictors ranked by effect size"), ("associations", "Associations"),
         ("collinearity", "Collinearity and pruning"), ("models", "Models"),
         ("cards", "Model cards"), ("segments", "Segments"), ("leads", "Leads"),
         ("confirmation", "The Confirmation part"))

# The Report's own CSS, after the shell's and the graphs'.
EXPLORE_CSS = """\
.part-index{font-size:14px} .part-index li{display:inline;margin-right:12px}
.lead{margin:10px 0;padding:8px 12px;background:var(--surface);\
border-left:4px solid var(--open-edge)}
.lead p{margin:4px 0}"""


@dataclass(frozen=True, kw_only=True)
class _View:
    """What one best model is chosen for: the whole Target (`label` empty) or one class of it
    against the rest (`label` the class); `whose` names it in a sentence ("priority = High");
    `yes_no` says its models give chances of a yes."""

    label: str
    whose: str
    yes_no: bool


def explore_report(inputs: StepInputs) -> report.ReportPage:
    """explore's Report, from the earlier steps' results in `inputs`: its HTML page and the
    graphs it drew, which the runner writes."""
    profiles = _profiles_of(inputs)
    lineage = _lineage_of(inputs, profiles)
    links = report.links_of(inputs, _linked_columns_of(inputs, profiles))
    inputs = _with_openings_said(inputs, links)
    segment_claims = _claims_by_table(inputs.earlier[SEGMENTS].claims)
    confirmation_claims = _claims_by_table(inputs.earlier[CONFIRMATION].claims)
    bodies = [(str(profile["target"]), _target_html(inputs, links, lineage, profile,
                                                   segment_claims, confirmation_claims))
              for profile in profiles]
    sections = [("run-plan", "The Run plan", _run_plan_html(inputs, links)),
                *_unusual_and_drift_sections(profiles, links),
                *report.target_sections(bodies)]
    summary_claims, segment_links = _summary_claims_of(inputs, links)
    return report.report_page(
        title=TITLE, inputs=inputs, links=links, sections=sections, lineage=lineage,
        method_entries=_method_entries(links), rows_dropped=_rows_dropped(links, profiles),
        data_names=_data_names(inputs, links, profiles),
        css=[*DISTRIBUTION_CSS, *FINDINGS_CSS, *MODEL_CSS, EXPLORE_CSS],
        opening=_opening_html(inputs, links, profiles) + segment_links,
        summary_claims=summary_claims,
        ledger_context={SEGMENT_TEST_METHOD: ("Segment misses", FIXED_SHARE)})


def _evidence(artifact_ids: list[str], links: report.ReportLinks) -> str:
    """A paragraph of the Citation chips of `artifact_ids`, each opening its Data packet
    file."""
    return f"<p>Evidence: {report.citation_chips(artifact_ids, links)}</p>"


def _available_guide_links(entries: tuple[str, ...], links: report.ReportLinks) -> str:
    """Link just the entries present in this version of the Statistics guide."""
    available = tuple(entry for entry in entries if entry in links.guide_titles)
    return _guide_links(available, links) if available else ""


FINDINGS_ROWS_SHOWN = 10


def unusual_rows_html(links: report.ReportLinks, dataset: str = "") -> str:
    """Show how the unusual rows differ and link the original row numbers."""
    rows = links.artifacts.get(artifact_id_of(UNUSUAL_ROWS_ID, dataset))
    if rows is None:
        return "<p>No unusual-row results were recorded for this run.</p>"
    guide = _available_guide_links(("isolation-forest", "robust-mahalanobis-distance"), links)
    shown = (f"<p>Exploratory. {page.escaped_text(rows.caption)} {guide}</p>"
             f"{_evidence([rows.id], links)}")
    if "part" in rows.data and rows.n:
        counts = rows.data["part"].value_counts()
        marks = ", ".join(f"{number_text(counts.get(part, 0))} in {part.title()}"
                          for part in ("training", "validation", "confirmation"))
        shown += (f"<p>Rows marked unusual: {marks}. "
                  "The Data packet lists their row numbers.</p>")
    differences = links.artifacts.get(artifact_id_of(UNUSUAL_DIFFERENCES_ID, dataset))
    if differences is None:
        return shown
    data = differences.data.rename(columns={
        "group median": "Unusual rows median", "rest median": "Other scored rows median",
    })
    preview = replace(differences, data=data)
    return f"{shown}{_bounded_findings_table(preview, links, column_names='column')}"


def _bounded_findings_table(artifact: ArtifactData, links: report.ReportLinks, *,
                            column_names: str = "") -> str:
    """Show the first rows of a finding and link its full Data packet table."""
    data = artifact.data
    caption = artifact.caption
    if len(data) > FINDINGS_ROWS_SHOWN:
        caption += (f" Showing {number_text(FINDINGS_ROWS_SHOWN)} of "
                    f"{count_of(len(data), 'table row')}. The Data packet has the full table.")
        data = data.head(FINDINGS_ROWS_SHOWN)
    if column_names:
        data = data.assign(**{column_names: [
            page.HtmlCell(html=report.column_html(name, links)) for name in data[column_names]
        ]})
    preview = replace(artifact, caption=caption, data=data)
    return f"{_evidence([artifact.id], links)}{report.artifact_table_html(preview)}"


def drift_html(links: report.ReportLinks, dataset: str = "") -> str:
    """Show what the Predictor comparisons measure, with bounded previews and full evidence."""
    parts = links.artifacts.get(artifact_id_of(PSI_PARTS_ID, dataset))
    if parts is None:
        return "<p>No drift results were recorded for this run.</p>"
    guide = _available_guide_links(("population-stability-index", "adversarial-validation"),
                                   links)
    moderate, large = STABILITY_INDEX_BOUNDS
    shown = [f"<p>Exploratory. The population stability index (PSI) compares the distribution "
             "of each measured column used as a Predictor in these checks. Larger values show "
             "more difference. Values below "
             f"{number_text(moderate)} are read as stable, {number_text(moderate)} to "
             f"{number_text(large)} as moderate, and above {number_text(large)} as large. "
             f"{guide}</p>",
             _stability_preview(parts, links)]
    years = links.artifacts.get(artifact_id_of(PSI_YEARS_ID, dataset))
    if years is None or years.data.empty:
        shown.append("<p>Comparing years needs a date with rows in at least two years.</p>")
    else:
        dates = years.data.astype({"reference": str, "comparison": str})
        shown.append(_stability_preview(replace(years, data=dates), links))
    compared = links.artifacts.get(artifact_id_of(ADVERSARIAL_ID, dataset))
    if compared is not None:
        shown.append(_adversarial_html(compared, links))
    return "\n".join(shown)


def _stability_preview(artifact: ArtifactData, links: report.ReportLinks) -> str:
    """Give the largest measured or unbounded differences priority in the Report."""
    data = artifact.data
    shown = data["psi"].mask(data["psi"].isna() & data["reading"].eq("large"), np.inf)
    positions = shown.sort_values(ascending=False, kind="stable").index
    preview = replace(artifact, data=data.loc[positions],
                      caption=f"{artifact.caption} The largest differences appear first.")
    return _bounded_findings_table(preview, links, column_names="predictor")


def _adversarial_html(compared: ArtifactData, links: report.ReportLinks) -> str:
    """Explain the held-out score and present the comparisons with readable headings."""
    data = compared.data.rename(columns={
        "reference": "Reference part", "comparison": "Compared part", "auc": "AUC",
        "predictors": "Leading Predictors", "fit_rows": "Rows used to fit",
        "score_rows": "Rows used to score", "reason": "Reason",
    })
    leading = []
    for names in data["Leading Predictors"]:
        cell = ", ".join(report.column_html(name, links) for name in names)
        leading.append(page.HtmlCell(html=cell))
    data["Leading Predictors"] = leading
    preview = replace(compared, data=data)
    return ("<p>Adversarial validation uses Predictor values to tell Training from each later "
            "part. The area under the curve (AUC) measures how well the model ranked pairs of "
            "rows, one from each part, on rows held aside for scoring. An AUC near 0.5 means "
            "it did about as well as chance. Above "
            f"{number_text(ADVERSARIAL_AUC)}, the table lists up to "
            f"{number_text(ADVERSARIAL_PREDICTORS)} Predictors whose shuffled values lowered "
            "held-out AUC most. The table's n adds the scoring rows from the "
            "two comparisons. A Training row can count in both.</p>"
            f"{_bounded_findings_table(preview, links)}")


def _unusual_and_drift_sections(profiles: list[dict[str, object]], links: report.ReportLinks
                                ) -> list[tuple[str, str, str]]:
    """Show the shared drift and unusual-row evidence once per Clean dataset."""
    shown = []
    for dataset in dict.fromkeys(profile["dataset"] for profile in profiles):
        if artifact_id_of(PSI_PARTS_ID, dataset) not in links.artifacts:
            continue
        shown.extend([f"<h3>{page.escaped_text(dataset)}</h3>",
                      unusual_rows_html(links, dataset), drift_html(links, dataset)])
    if not shown:
        return []
    shown.append("<p>Use a periods run to look for shifts inside a year and see when "
                 "they happened.</p>")
    return [("unusual-rows-and-drift", "Unusual rows and drift", "\n".join(shown))]


def _method_entries(links: report.ReportLinks) -> dict[str, str]:
    """The Statistics guide entry of each method the Test ledger names, by its name there:
    every row of the tests tables, the two-way ANOVA, and a Target's difference where a
    Predictor is missing."""
    entries = {row.name: row.guide_entry for row in [*TESTS, *STANDARD_TESTS]}
    entries[TWO_WAY_ANOVA[0]] = TWO_WAY_ANOVA[1]
    entries[MISSINGNESS] = MISSINGNESS_ENTRY
    entries[SEGMENT_TEST_METHOD] = "segment-error-measures"
    entries["Interaction features"] = _interaction_guide(links)
    return entries


def _with_openings_said(inputs: StepInputs, links: report.ReportLinks) -> StepInputs:
    """`inputs`, each claim of a score on the Confirmation part saying how many times the run
    opened that part for its Target, from the runner's record: a step can't count it. Without
    the record, the claims are as the step wrote them."""
    claims = []
    for claim in inputs.earlier[CONFIRMATION].claims:
        count = _openings_count_of(links, str(claim.target))
        if claim.checked_on_confirmation and count is not None:
            claim = replace(
                claim, text=f"{claim.text} {_openings_sentence(count, str(claim.target))}")
        claims.append(claim)
    earlier = dict(inputs.earlier)
    earlier[CONFIRMATION] = replace(inputs.earlier[CONFIRMATION], claims=claims)
    return replace(inputs, earlier=earlier)


def _openings_count_of(links: report.ReportLinks, target: str) -> int | None:
    """How many times the run opened the Confirmation part for `target`, from the runner's
    record; None where the record isn't given."""
    openings = links.artifacts.get(report.OPENINGS_ID)
    if openings is None:
        return None
    return int((openings.data["piece"].astype(str) == target).sum())


def _openings_sentence(count: int, target: str) -> str:
    """How many times the Confirmation part was opened for `target`, and, past once, why a
    later opening's score may not be a fair check."""
    if count == 0:
        return f"The Confirmation part wasn't opened for {target}."
    if count == 1:
        return (f"The Confirmation part was opened once for {target}, after every choice was "
                "made on the Validation part.")
    return (f"The Confirmation part was opened {count_of(count, 'time')} for {target}, not "
            "the once it is meant for: a later opening's score may follow choices made after "
            "seeing the first, so it may not be a fair check.")


# --- What the results hold --------------------------------------------------------------------


def _profiles_of(inputs: StepInputs) -> list[dict[str, object]]:
    """Each Target's profile, as step 2 wrote it for the later steps, in the Objective's
    order: its Clean dataset, its type and Predictors, each column's type, the Unit key, the
    date and its years of history, the transforms, the top levels kept and the rows by part
    (the Artifact's data, as its file holds it)."""
    profiles = {artifact.id: artifact.data for artifact in inputs.earlier[STEP_TWO].artifacts}
    return [profiles[artifact_id_of("profile:explore", target["target"])]
            for target in inputs.run_file["objective"]["targets"]]


def _artifacts_from(inputs: StepInputs, step: str, prefix: str) -> list[ArtifactData]:
    """The Artifacts of `step` whose id is `prefix`, or `prefix` then "-" and more, in the
    order the step made them."""
    return [artifact for artifact in inputs.earlier[step].artifacts
            if artifact.id == prefix or artifact.id.startswith(f"{prefix}-")]


def _views_of(links: report.ReportLinks, profile: dict[str, object]) -> list[_View]:
    """The views a Target's models are chosen for: the Target, or each of its classes against
    the rest, in the scores' order."""
    target = str(profile["target"])
    target_type = str(profile["target_type"])
    if target_type not in CLASS_TYPES:
        return [_View(label="", whose=target, yes_no=target_type in YES_NO_TYPES)]
    scores = links.artifacts[artifact_id_of("table:model-scores", target)].data
    labels = [str(label) for label in dict.fromkeys(scores["class"]) if str(label)]
    return [_View(label=label, whose=f"{target} = {label}", yes_no=True) for label in labels]


def _linked_columns_of(inputs: StepInputs, profiles: list[dict[str, object]]) -> list[str]:
    """The columns the page gives a Lineage: each Target, its Predictors and the column each
    one's transform pairs it with, in the order first named."""
    columns = []
    for profile in profiles:
        columns += [profile["target"], *profile["predictors"], *_partners_of(profile)]
    for artifact in inputs.earlier[RUN_PLAN_STEP].artifacts:
        if artifact.id.startswith(f"{BLANKET_SOURCE}-"):
            columns.extend(artifact.data["selected_predictors"])
    for artifact in inputs.earlier[MODELS].artifacts:
        if artifact.id.startswith(f"{MODELS_PROFILE}-"):
            for feature in artifact.data.get("features", []):
                columns.extend(feature["names"])
            columns.extend(artifact.data.get("interaction_names", []))
    return [str(column) for column in dict.fromkeys(columns)]


def _partners_of(profile: dict[str, object]) -> list[str]:
    """The column each offered column's transform pairs it with, the one before or after."""
    offered = [profile["target"], *profile["predictors"]]
    return [profile["transforms"][name] for name in offered if name in profile["transforms"]]


def _lineage_of(inputs: StepInputs, profiles: list[dict[str, object]]) -> list[LineageEntry]:
    """The Lineage the page reads: each Clean dataset's own, as prepare wrote it (casts,
    Cleaning scripts, transforms and combinations), then this run's entries (top levels kept,
    pruning, levels pooled), in step order."""
    lineage: list[LineageEntry] = []
    if inputs.study_folder is not None:
        for dataset in dict.fromkeys(str(profile["dataset"]) for profile in profiles):
            for entry in read_lineage(inputs.study_folder / dataset)[0]:
                add_lineage_entry(lineage, entry)
    for step, result in inputs.earlier.items():
        if step != report.RUN_RECORD:
            for entry in result.lineage_entries:
                add_lineage_entry(lineage, entry)
    return lineage


# --- Shared parts -----------------------------------------------------------------------------


def _guide_links(entries: tuple[str, ...], links: report.ReportLinks) -> str:
    """A sentence's closing links to the Statistics guide's `entries`, as a method."""
    named = ", ".join(report.guide_link(entry, links) for entry in entries)
    return f'<span class="method">The Statistics guide explains: {named}</span>.'


def _table_html(artifact: ArtifactData) -> str:
    """A table Artifact as the page shows it: whole, or collapsed where it is long (never
    cut)."""
    rows = len(artifact.data)
    if rows > LONG_TABLE_ROWS:
        return page.collapsed(f"{artifact.title}: {count_of(rows, 'table row')}, open to read",
                              report.artifact_table_html(artifact))
    return report.artifact_table_html(artifact)


def _collapsed_table(artifact: ArtifactData) -> str:
    """A table Artifact behind a line that opens it: one a claim doesn't need."""
    return page.collapsed(f"{artifact.title}: open to read",
                          report.artifact_table_html(artifact))


def _figure_drawn_from(chart: Chart, source: ArtifactData, links: report.ReportLinks) -> str:
    """A graph the Report drew from the step's table Artifact `source`, as a figure
    (`report.add_figure`) whose caption says so, linking the graph's own files and then
    that table's file in the Data packet."""
    caption = (f"{chart.artifact.caption} Drawn from {source.id}, whose file is linked here "
               "after the graph's own.")
    return report.add_figure(chart, links, sources=[source], caption=caption)


def _with_columns_as_code(text: str, columns: list[str]) -> str:
    """`text` escaped, each of `columns` named in it set as code, the longest name first."""
    shown = page.escaped_text(text)
    for column in sorted(columns, key=len, reverse=True):
        name = page.escaped_text(column)
        shown = re.sub(rf"(?<![\w>]){re.escape(name)}(?![\w<])", f"<code>{name}</code>",
                       shown)
    return shown


def _part_heading(target: str, key: str, heading: str) -> str:
    """The heading of one part of a Target's section, at its own anchor."""
    return f'<h3 id="{report.target_anchor_of(target)}-{key}">{page.escaped_text(heading)}</h3>'


def _number_of(value: object) -> str:
    """A number from a table as the page writes it (`text.number_text`)."""
    return number_text(float(value))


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
    return (f"{_models_fit_html(links, profiles)}<p>This explore run read the Clean dataset "
            f"{page.escaped_text(', '.join(datasets))} for "
            f"{count_of(len(profiles), 'Target')}, each with its own section: {targets}. Every "
            "step but the last read only the Training and Validation parts; the last opened "
            "the Confirmation part to score the models chosen on the Validation part. "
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


# --- A Target's section -----------------------------------------------------------------------


def _target_html(inputs: StepInputs, links: report.ReportLinks, lineage: list[LineageEntry],
                 profile: dict[str, object], segment_claims: dict[str, list[Claim]],
                 confirmation_claims: dict[str, list[Claim]]) -> str:
    """One Target's section: an index of its parts, then each part in PARTS' order."""
    target = str(profile["target"])
    views = _views_of(links, profile)
    bodies = {"read": _read_html(links, profile),
              "distributions": _distributions_html(inputs, links, profile),
              "ranked": _ranked_html(inputs, links, profile),
              "associations": _associations_html(links, target, profile["dataset"]),
              "collinearity": _collinearity_html(inputs, links, target),
              "models": _models_html(inputs, links, lineage, profile, views),
              "cards": _cards_html(inputs, links, profile),
              "segments": _segments_html(links, profile, views, segment_claims),
              "leads": _leads_html(links, profile, views),
              "confirmation": _confirmation_html(inputs, links, profile, views,
                                                   confirmation_claims)}
    index = "".join(f'<li><a href="#{report.target_anchor_of(target)}-{key}">'
                    f"{page.escaped_text(heading)}</a></li>" for key, heading in PARTS)
    shown = [f'<ul class="part-index">{index}</ul>']
    for key, heading in PARTS:
        shown += [_part_heading(target, key, heading), bodies[key]]
    return "\n".join(shown)


def _read_html(links: report.ReportLinks, profile: dict[str, object]) -> str:
    """What explore read for the Target: its Clean dataset and parts, its Predictors, its
    Unit key and date, the transforms prepare made, and the Target in the Training and
    Validation parts."""
    target = str(profile["target"])
    parts = profile["rows_by_part"]
    unit = "It has no Unit key, so each row is its own Unit in every interval."
    if profile["unit_key"] is not None:
        unit = (f"Its Unit key is <code>{page.escaped_text(str(profile['unit_key']))}</code>: "
                "every interval resamples whole Units.")
    dated = "It has no date, so no control chart is drawn."
    if profile["date_column"] is not None:
        dated = (f"Its date is <code>{page.escaped_text(str(profile['date_column']))}</code>, "
                 f"over {duration_text(float(profile['years_of_history']), 'year')} of "
                 "history.")
    predictors = ", ".join(report.predictor_link(str(name)) for name in profile["predictors"])
    shown = [f"<p>{report.predictor_link(target)}, "
             f"{TYPE_WORDS.get(str(profile['target_type']), str(profile['target_type']))} "
             f"Target, read from the Clean dataset "
             f"{page.escaped_text(str(profile['dataset']))}: its Training part "
             f"({number_text(parts['training'])} rows) and Validation part "
             f"({number_text(parts['validation'])} rows) in every step but the last, and its "
             f"Confirmation part ({number_text(parts['confirmation'])} rows) in the last "
             f"alone. {unit} {dated}</p>",
             f"<p>Its Predictors, each linking its Lineage: {predictors}.</p>",
             _transforms_html(profile)]
    shown += _top_levels_html(profile)
    by_part = links.artifacts.get(artifact_id_of("table:target-by-part", target))
    if by_part is not None:
        shown.append(report.artifact_table_html(by_part))
    return "\n".join(shown)


def _transforms_html(profile: dict[str, object]) -> str:
    """The Target and each Predictor with a transform partner, the column prepare's
    transform made from it or the one it was made from, each pair once."""
    pairs = []
    for column in [profile["target"], *profile["predictors"]]:
        partner = profile["transforms"].get(column)
        if partner is not None and (partner, column) not in pairs:
            pairs.append((column, partner))
    if not pairs:
        return "<p>prepare made no transform of these columns.</p>"
    shown = "; ".join(f"{report.predictor_link(str(column))} and "
                      f"{report.predictor_link(str(partner))}" for column, partner in pairs)
    return ("<p>prepare transformed some columns, and explore reads both the column as read "
            "and its transformed partner; Distributions shows each pair side by side. explore "
            f"proposes no transform of its own. The pairs: {shown}.</p>")


def _top_levels_html(profile: dict[str, object]) -> list[str]:
    """The Predictors read with only the top levels a Decision kept, the rest as one."""
    shown = []
    for column, levels in profile["top_levels"].items():
        shown.append(f"<p>{report.predictor_link(str(column))} is read with its top levels "
                     f"({page.escaped_text(', '.join(str(level) for level in levels))}) and "
                     "every other level as one, as prepare's top_levels Decision kept.</p>")
    return shown


# --- Distributions ----------------------------------------------------------------------------


def _distributions_html(inputs: StepInputs, links: report.ReportLinks,
                        profile: dict[str, object]) -> str:
    """Each column's whole distribution: the measures' quantiles, each category's rows at
    each level, each measure's fits as read and after its transform, the box plots' five
    numbers, and the weekly control charts."""
    target = str(profile["target"])
    shown = ["<p>Each column's whole distribution, from the Training and Validation rows. A "
             "measure is read by its median and quantiles, never its mean alone, since most "
             "business measures are skewed; a category by its rows at each level. "
             f"{_guide_links(DISTRIBUTION_ENTRIES, links)}</p>"]
    quantiles = links.artifacts.get(artifact_id_of("table:quantiles", target))
    if quantiles is not None:
        shown.append(report.artifact_table_html(quantiles))
    levels = links.artifacts.get(artifact_id_of("table:levels", target))
    if levels is not None:
        shown += _level_figures(levels, profile, links)
    shown += _fits_html(links, profile)
    shown += _boxes_html(inputs, links, target)
    shown += _control_charts_html(inputs, links, target)
    return "\n".join(shown)


def _level_figures(levels: ArtifactData, profile: dict[str, object],
                   links: report.ReportLinks) -> list[str]:
    """Each category's rows at each level, drawn with `charts_distributions`' level counts from
    the levels table: the rows of the Training and Validation parts with no value are those the
    table doesn't count."""
    figures = []
    table = levels.data
    for column in dict.fromkeys(table["column"]):
        rows = table[table["column"] == column]
        counts = rows["rows"].astype(np.int64).to_numpy()
        no_value = max(levels.n - int(counts.sum()), 0)
        codes = np.concatenate([np.repeat(np.arange(len(counts), dtype=np.int32), counts),
                                np.full(no_value, -1, dtype=np.int32)])
        chart = level_counts_chart(
            codes, [str(level) for level in rows["level"]], str(column),
            artifact_id_of("graph:levels", str(profile["target"]), str(column)),
            drawn_for=report.drawn_from(links, levels.id),
            ordered=profile["types"].get(column) == "ordinal")
        figures.append(_figure_drawn_from(chart, levels, links))
    return figures


def _fits_html(links: report.ReportLinks, profile: dict[str, object]) -> list[str]:
    """Each measure's distribution fits, a column and its transform partner side by side:
    the one as read, then the one transformed, each fitted on the same rows."""
    target = str(profile["target"])
    shown = []
    done = set()
    for column in [target, *profile["predictors"], *_partners_of(profile)]:
        if column in done:
            continue
        pair = [column]
        if column in profile["transforms"]:
            pair.append(profile["transforms"][column])
        done.update(pair)
        tables = [links.artifacts.get(artifact_id_of("table:fits", target, str(name)))
                  for name in pair]
        shown += [_table_html(artifact) for artifact in tables if artifact is not None]
    if shown:
        shown.insert(0, "<p>The distributions fitted to each measure, by maximum likelihood: "
                        "the lower a fit's AIC among its kind, the better it fits, and the "
                        "nearer its Q–Q correlation is to 1, the straighter its Q–Q plot. A "
                        "measure and its transform's column come one after the other, fitted "
                        "on the same rows, so the fit before and after the transform can be "
                        "compared. None of this is a test of normality.</p>")
    return shown


def _boxes_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """The box plots' five numbers at each level, as tables: the Data packet holds those
    numbers, not the rows, so no box is drawn."""
    boxes = _artifacts_from(inputs, DISTRIBUTIONS, artifact_id_of("table:box", target))
    if not boxes:
        return []
    shown = ["<p>A box plot's five numbers (minimum, quartiles, median and maximum) of the "
             "measure at each level of a category. The steps keep these numbers rather than "
             "the rows, so they are shown as tables rather than drawn as boxes. "
             f"{_guide_links(('brown-forsythe',), links)}</p>"]
    return shown + [_table_html(artifact) for artifact in boxes]


def _control_charts_html(inputs: StepInputs, links: report.ReportLinks,
                         target: str) -> list[str]:
    """Each weekly control chart, drawn from its table, and a sentence for each week beyond
    its limits."""
    shown = []
    for table in _artifacts_from(inputs, DISTRIBUTIONS, artifact_id_of("table:control-chart",
                                                                       target)):
        name = table.title.removesuffix(" week by week")
        chart = _control_chart_of(table)
        drawn = control_chart(chart, name, table.id.replace("table:", "graph:", 1),
                              drawn_for=report.drawn_from(links, table.id),
                              reference_preview=True)
        shown.append(f"<p>{page.escaped_text(table.caption)} "
                     f"{_guide_links(CONTROL_CHART_ENTRIES, links)}</p>")
        shown.append(_figure_drawn_from(drawn, table, links))
        shown.append(_unusual_weeks_html(chart, name))
    return shown


def _control_chart_of(table: ArtifactData) -> ControlChart:
    """The weekly control chart a step's table holds (one row a week: its rows, each panel's
    point, centre line and limits, and each run rule's flags; on every row, the rows with no
    value and the chart's notes), to be drawn. Its chart is the one its caption names; its n
    the rows behind its weeks."""
    data = table.data
    chart_names = [row.name for row in CHARTS if f"on the {row.name} chart" in table.caption]
    if len(chart_names) != 1:
        raise ValueError(f"The caption of {table.id} no longer names its chart as \"on the "
                         "<chart> chart\", so the Report can't draw it.")
    rules = [rule.name for rule in RUN_RULES if rule.name in data.columns]
    signals = {rule: np.flatnonzero(data[rule].to_numpy(dtype=bool)).tolist()
               for rule in rules}
    statistics = [column for column in data.columns if f"{column} centre" in data.columns]
    panels = []
    for position, statistic in enumerate(statistics):
        panel_signals = {}
        if position == 0:
            panel_signals = signals
        panels.append(ChartPanel(
            statistic=statistic, points=data[statistic].to_numpy(dtype=np.float64),
            center=data[f"{statistic} centre"].to_numpy(dtype=np.float64),
            lower=data[f"{statistic} lower limit"].to_numpy(dtype=np.float64),
            upper=data[f"{statistic} upper limit"].to_numpy(dtype=np.float64),
            signals=panel_signals))
    sizes = data["rows"].to_numpy(dtype=np.int64)
    rows_missing, notes = report.chart_notes_of(data)
    return ControlChart(chart=chart_names[0], subgroups=data["week"].astype(str).to_numpy(),
                        sizes=sizes, panels=panels, n=int(sizes.sum()),
                        rows_missing=rows_missing, notes=notes)


def _unusual_weeks_html(chart: ControlChart, name: str) -> str:
    """A sentence for each week whose point lies beyond its limits (wording's), collapsed
    behind a count of them; a sentence saying so where none does."""
    panel = chart.panels[0]
    beyond = panel.signals.get(BEYOND_THE_LIMITS, [])
    weeks = count_of(len(chart.subgroups), "week")
    if not beyond:
        return f"<p>No week of {page.escaped_text(name)}'s {weeks} lies outside its limits.</p>"
    words = CONTROL_CHART_WORDS.get(chart.chart, chart.chart)
    items = []
    for week in beyond:
        limits = (_number_of(panel.lower[week]), _number_of(panel.upper[week]))
        sentence = unusual_point_sentence(f"the week of {chart.subgroups[week]}",
                                          _number_of(panel.points[week]), words, limits)
        items.append(f"<li>{page.escaped_text(sentence)}</li>")
    return page.collapsed(f"{len(beyond)} of {name}'s {weeks} lie outside their limits: "
                          "open for each", f"<ul>{''.join(items)}</ul>")


# --- Predictors ranked by effect size, associations and collinearity -------------------------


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
             f"{odds_interval}{_guide_links(entries, links)}</p>"]
    effects = _effects_figure(inputs, links, rankings, profile)
    if effects:
        shown.append(effects)
    claims = [claim for claim in inputs.earlier[TESTED].claims if claim.target == target]
    for ranking in rankings:
        shown.append(_table_html(_ranking_as_shown(ranking)))
        shown += _ranked_claims_html(inputs, profile, ranking, claims, links)
    named = [claim for claim in claims if _cites_named_test(claim, target)]
    if named:
        shown.append("<p>The tests the Run file's suite names, each exploratory and not "
                     "adjusted with the grid's:</p>")
        shown.append(report.claims_html(named, links))
    missing = [claim for claim in claims if _cites_missingness(claim, target)]
    if missing:
        shown.append(f"<p>How {page.escaped_text(target)} differs on the rows missing a "
                     "Predictor, against the rows that hold it, for each Predictor missing on "
                     "1% of its rows or more: rows that go missing in a way that goes with "
                     "the Target aren't a fair sample, so dropping or filling them changes "
                     "what the rest of the run sees. Each is exploratory, adjusted with the "
                     "ranking's tests.</p>")
        shown.append(report.claims_html(missing, links))
    return "\n".join(shown)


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
            claim = report.claim_html(matched[0], links)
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
    units first, then standardized, each with its CI at confidence `level`. `points` says the
    Target is a yes/no, whose effect in its units is a share, written in percentage points."""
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
            interval = f"{level_words(level, 'CI')} {lowest} to {highest}"
            if direction_of(ends) != TWO_SIDED:
                interval = report.one_sided_text(ends, level)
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
                    rankings: list[ArtifactData], profile: dict[str, object]) -> str:
    """Each ranked Predictor's effect sizes with their intervals, in the Target's units (as the
    Run file names them, or "<Target>'s units" where it names none) and standardized, drawn with
    `charts_findings`' effect sizes from each ranked test's Artifact; empty where no test gave
    one. A measure comparing two levels names them beside its Predictor, so Predictors of one
    measure share an axis."""
    target = str(profile["target"])
    unit, scale = f"{target}'s units", 1.0
    if profile["units"] != "":
        unit = str(profile["units"])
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
    drawn_for = report.drawn_from(links, tests[0].id, ledger_ids=[test.id for test in sources])
    chart = effect_sizes_chart(labels, effects, unit, artifact_id_of("graph:effect-sizes",
                                                                    target),
                               drawn_for=drawn_for)
    caption = (f"{chart.artifact.caption} Drawn from each ranked test's Artifact, whose files "
               f"are linked here after the graph's own. "
               f"{_disagreements_sentence(rankings, links.level)}")
    return report.add_figure(chart, links, sources=sources, caption=caption)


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
    """Show the association matrix, the Target's blanket and any shared number graph."""
    matrix = links.artifacts.get(artifact_id_of("table:associations", target))
    shown = []
    if matrix is None:
        shown.append("<p>No association matrix was made for this Target.</p>")
    else:
        chart = association_heatmap_chart(
            matrix.data, artifact_id_of("graph:associations", target),
            drawn_for=report.drawn_from(links, matrix.id))
        entries = ("pearson-r", "spearman-rho", "correlation-ratio", "cramers-v")
        guide = _guide_links(entries, links)
        shown.append(f"<p>{page.escaped_text(matrix.caption)} {guide}</p>")
        shown.append(_figure_drawn_from(chart, matrix, links))
    blanket = links.artifacts.get(artifact_id_of(BLANKET_TABLE, target))
    if blanket is not None:
        shown.append(_blanket_html(blanket, links, target))
    graph = links.artifacts.get(artifact_id_of(NUMBER_GRAPH_FIT, dataset))
    if graph is not None and graph.data["first_target"] == target:
        shown.append(_number_graph_html(graph, links))
    return "\n".join(shown)


def _blanket_html(blanket: ArtifactData, links: report.ReportLinks, target: str) -> str:
    """Show the Training-selected blanket with its measurements on Validation."""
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
    return f"<p>{guide}. {selected} {source}</p>{_table_html(replace(blanket, data=table))}"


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
        return f"<p>{title}. {why} {sample} {source}</p>"
    columns = data["columns"]
    sources = data["column_sources"]
    datasets = list(dict.fromkeys([data["dataset"], *(sources[name] for name in columns)]))
    drawn_for = replace(report.drawn_from(links, fit.id), datasets=datasets)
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
            f"number column is adjusted for. Columns fitted: {fitted}.</p>"
            f"{report.add_figure(chart, links, sources=[fit], method=method)}")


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


def _collinearity_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> str:
    """How much the Predictors overlap, and each pruning Proposal with its Decision: the
    pruned models leave out what an accepted one drops, and the full models keep it."""
    shown = ["<p>How much the Predictors overlap, for the models: each one's variance "
             "inflation factor, and the combinations that nearly cancel out. A Proposal "
             "prunes a group that overlaps, dropping the highest in turn; the models are "
             "fitted on every Predictor (full) and on those the Decision keeps (pruned), and "
             f"both are shown. {_guide_links(COLLINEARITY_ENTRIES, links)}</p>"]
    for prefix in ("table:collinearity", "table:condition-indices"):
        artifact = links.artifacts.get(artifact_id_of(prefix, target))
        if artifact is not None:
            shown.append(_table_html(artifact))
    pruning = [proposal for proposal in inputs.earlier[PRUNING].proposals
               if proposal.id.startswith(f"prune:{target}:")]
    if not pruning:
        shown.append("<p>No group of Predictors overlaps enough to propose pruning.</p>")
    for proposal in pruning:
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    return "\n".join(shown)


# --- Models -----------------------------------------------------------------------------------


def _models_html(inputs: StepInputs, links: report.ReportLinks, lineage: list[LineageEntry],
                 profile: dict[str, object], views: list[_View]) -> str:
    """The models: the Predictors each list reads, the rows read, each model's misses on the
    Validation part against the baseline (drawn, full and pruned), the scores, each model's
    confusion matrix or error distribution, the levels pooled, the fills with their
    Proposal, the checks with their Proposals, the warnings, and each fit's details."""
    target = str(profile["target"])
    scores = links.artifacts.get(artifact_id_of("table:model-scores", target))
    fitted = [] if scores is None else [str(row) for row in scores.data["row"].unique()]
    changed = _changed_settings_of(inputs.run_file, fitted)
    shown = _settings_lines(changed, target)
    shown.append(_models_opening_html(profile, links))
    shown += _model_lists_html(links, lineage, target)
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    if setup is not None and setup.data["weights"] is not None:
        shown.append(f"<p>{page.escaped_text(WEIGHTS_SENTENCE)}</p>")
    rows = links.artifacts.get(artifact_id_of("table:model-rows", target))
    if rows is not None:
        shown.append(report.artifact_table_html(rows))
    if scores is not None:
        marks = _setting_marks_of(changed, fitted, target)
        shown += [_errors_figure(scores, view, links) for view in views]
        shown.append(_not_compared_sentence(scores))
        linked = _with_setting_links(scores.data, marks)
        shown.append(_table_html(replace(scores, data=linked)))
        shown += _leaderboards_html(inputs, links, target, views, marks)
        models = [str(model) for model in scores.data["model"].unique()]
        shown += _score_details_html(links, target, VALIDATION_PART, models,
                                     _chosen_models_of(links, target, views))
    for model in ("", BAYESIAN_NETWORK_ROW):
        pooled = links.artifacts.get(_pooled_levels_id(target, model))
        if pooled is not None:
            shown.append(_table_html(pooled))
    shown += _fills_html(inputs, links, target)
    shown += _features_html(inputs, links, target)
    shown += _interactions_html(inputs, links, target)
    shown += _checks_html(inputs, links, profile)
    shown += _winner_warnings_of(profile, links, inputs.run_file.get("suite", {}))
    shown += _fit_details_html(inputs, target)
    shown += _model_curves_html(inputs, links, target,
                                yes_no=profile["target_type"] == "boolean")
    shown += _learning_curves_html(inputs, links, target)
    return "\n".join(shown)


def _interactions_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Read the interaction comparison, its full packet evidence and Decisions."""
    tested = artifact_id_of(INTERACTION_TESTS, target)
    screen = artifact_id_of(INTERACTION_SCREEN, target)
    saved = artifact_id_of(ACCEPTED_INTERACTIONS, target)
    history = []
    if saved in links.artifacts:
        citation = report.citation_chips([saved], links)
        history = [f"<p>Original evidence for accepted interactions. {citation}</p>"]
    if tested not in links.artifacts:
        return history
    sample = page.escaped_text(links.artifacts[screen].caption)
    citations = report.citation_chips([screen, tested], links)
    opening = (f"<p>{sample} Each tested interaction is fitted beside its original "
               "Predictors on Training and compared on Validation. A positive gain means "
               f"a lower miss or log loss. {citations}</p>")
    models = inputs.earlier[MODELS]
    claims = [claim for claim in models.claims if tested in claim.citations]
    shown = [opening, *history]
    table = links.artifacts[tested].data
    skipped = table.loc[table["gain"].isna()]
    if not skipped.empty:
        notes = []
        for row in skipped.to_dict("records"):
            recipe = interactions.interaction_operation_of(row["operation"]) or "Candidate"
            columns = (row["first"], row["second"])
            pair = joined_as_list([column for column in columns if column])
            note = page.escaped_text(f"{recipe} for {pair}. {row['note']}")
            notes.append(f"<li>{note}</li>")
        title = f"{count_of(len(skipped), 'comparison')} with no measured Validation gain"
        shown.append(page.collapsed(title, f"<ul>{''.join(notes)}</ul>"))
    if claims:
        shown.extend(report.claim_html(
            replace(claim, guide_entries=[_interaction_guide(links)]), links,
            effect_label="Validation prediction gain") for claim in claims)
    proposals = [item for item in models.proposals
                 if item.id.startswith("interaction:") and tested in item.artifact_ids]
    if proposals:
        shown.append("<p>Accept or reject each fitted recipe. Accepting saves the recipe "
                     "under <code>combinations</code> in the Run file. Call "
                     "<code>run.go()</code> to rebuild its Predictors in Models using the "
                     "saved recipe. Write a separate combination to try a different one.</p>")
        for proposal in proposals:
            decision = report.decision_of(proposal.id, inputs)
            recipe = interactions.interaction_operation_of(proposal.change["operation"])
            displayed = replace(proposal, change={**proposal.change, "operation": recipe})
            shown.append(report.proposal_html(displayed, decision, links))
    return [page.collapsed("Interaction screen, tests and Decisions", "".join(shown))]


def _interaction_guide(links: report.ReportLinks) -> str:
    """Link the Guide's comparison method when the bundled Guide includes it."""
    if "interaction-features" in links.guide_titles:
        return "interaction-features"
    return "unit-resampled-interval"


def _model_curves_html(inputs: StepInputs, links: report.ReportLinks, target: str, *,
                       yes_no: bool) -> list[str]:
    """Draw the best model's saved prediction curves in their importance order."""
    figures = []
    for source in _artifacts_from(inputs, MODELS, artifact_id_of(MODEL_CURVE_DATA, target)):
        if source.data.get("target", target) != target:
            continue
        curve = ModelCurve(**source.data["curve"])
        graph_id = source.id.replace("test:", "graph:", 1)
        chart = model_curve_chart(
            curve, target, graph_id, drawn_for=report.drawn_from(links, source.id),
            rows_drawn=source.n, rows_left_out=source.data["population"] - source.n,
            yes_no=yes_no)
        caption = f"{chart.artifact.caption} Validation sample seed {source.data['seed']}."
        figures.append(report.add_figure(chart, links, sources=[source], caption=caption))
    if figures and "partial-dependence-and-ice" in links.guide_titles:
        figures.insert(0, f"<p>{_guide_links(('partial-dependence-and-ice',), links)}</p>")
    if figures:
        figures.insert(0, "<p>The points follow an evenly spaced grid. Some Predictor values "
                       "on that grid may be absent from the Validation rows.</p>")
    return figures


def _learning_curves_html(inputs: StepInputs, links: report.ReportLinks,
                          target: str) -> list[str]:
    """Draw saved Validation scores and read the last change in words."""
    figures = []
    for source in _artifacts_from(inputs, MODELS, artifact_id_of(LEARNING_CURVE_DATA, target)):
        if source.data.get("target", target) != target:
            continue
        if "unavailable_reason" in source.data:
            reason = source.data["unavailable_reason"]
            figures.append(f"<p>{page.escaped_text(reason)}</p>")
            continue
        curve = _learning_curve_from_json(source.data["curve"])
        drawn_for = report.drawn_from(links, source.id)
        measure = source.data["measure"]
        units = drawn_for.units.get(target, "") if measure == "median_error" else ""
        graph_id = source.id.replace("test:", "graph:", 1)
        chart = learning_curve_chart(curve, graph_id, drawn_for=drawn_for,
                                     score_title=_SCORE_TITLES[measure], score_units=units,
                                     validation_rows=source.data.get("validation_rows"))
        reading = f"{curve.model}. {_learning_reading(curve, source.data)}"
        figures.append(f"<p>{page.escaped_text(reading)}</p>")
        figures.extend(f"<p>{page.escaped_text(warning)}</p>"
                       for warning in source.data["warnings"])
        caption = _learning_caption(chart, source.data)
        figures.append(report.add_figure(chart, links, sources=[source], caption=caption))
    if figures and "learning-curves" in links.guide_titles:
        figures.insert(0, f"<p>{_guide_links(('learning-curves',), links)}</p>")
    if figures:
        figures.insert(0, _learning_request_html())
    return figures


def _learning_request_html() -> str:
    """Give the defaults and an exact Run file example for an added curve."""
    example = page.escaped_text('{"suite": {"add": ["learning_curve:shallow_tree"]}}')
    return ("<p>The default learning curves are for gradient boosting and the explanatory "
            "model, such as OLS for a Target typed numeric or Logit for a yes/no Target. "
            "For a shallow tree's learning curve, add "
            "<code>learning_curve:shallow_tree</code> to the Run file's <code>suite.add</code> "
            f"list. <code>{example}</code></p>")


def _learning_reading(curve: LearningCurve, saved: dict[str, object]) -> str:
    """Explain why only one score is shown when the saved rung counts tell us."""
    planned = saved.get("planned_training_rows", [])
    scored = [size for size, score in zip(curve.training_rows, curve.validation_scores,
                                          strict=True) if math.isfinite(score)]
    if len(scored) == 1 and planned:
        size = number_text(scored[0])
        if len(planned) == 1:
            return (f"Only one Training size was available, {size} rows. The curve shows its "
                    "Validation score. Comparing scores needs two sizes.")
        return (f"Only the fit on {size} Training rows produced a Validation score. "
                "Comparing scores needs two sizes.")
    if not scored and planned and saved.get("validation_rows", 0):
        return "None of the eligible Training sizes produced a Validation score."
    return saved["sentence"]


def _learning_curve_from_json(saved: dict[str, object]) -> LearningCurve:
    """Read saved scores and bounds using the float and tuple values the chart expects."""
    scores = [math.nan if score is None else float(score)
              for score in saved["validation_scores"]]
    bounds = []
    for low, high in saved["validation_intervals"]:
        limits = (math.nan if low is None else float(low),
                  math.nan if high is None else float(high))
        bounds.append(limits)
    return LearningCurve(model=saved["model"], training_rows=saved["training_rows"],
                          validation_scores=scores, validation_intervals=bounds)


def _learning_caption(chart: Chart, saved: dict[str, object]) -> str:
    """State the Validation n and how eligible Training rows supplied the nested samples."""
    if "validation_rows" not in saved:
        return chart.artifact.caption
    validation = number_text(saved["validation_rows"])
    training = number_text(saved["training_population"])
    planned = [number_text(size) for size in saved["planned_training_rows"]]
    caption = (f"{chart.artifact.caption} Scores use the same complete Validation rows "
               f"(n = {validation}). The Training part had {training} complete rows.")
    if planned:
        caption += (f"Eligible Training sizes were {joined_as_list(planned)} rows. "
                    "Each larger sample offered to the fitter contains the smaller one "
                    f"(seed {saved['training_seed']}).")
    return caption


def _winner_warnings_of(profile: dict[str, object], links: report.ReportLinks,
                        suite: dict[str, object]) -> list[str]:
    """Put the winner's graphs in the packet and its warning sentences in the Report."""
    target = str(profile["target"])
    lead = links.artifacts.get(artifact_id_of("table:winner-lead", target))
    if lead is None:
        return []
    stability = links.artifacts[artifact_id_of("table:winner-stability", target)]
    prediction = links.artifacts[artifact_id_of("table:winner-predictions", target)]
    for chart in charts_from_tables(lead.data, stability.data, prediction.data, target,
                                    target_type=profile["target_type"], rows=lead.n,
                                    drawn_for=report.drawn_from(links, lead.id)):
        report.add_packet_figure(chart, links)
    observed = links.artifacts.get(artifact_id_of("test:winner-check-facts", target))
    if observed is None:
        return []
    facts = WarningFacts(**observed.data)
    sentences = [page.escaped_text(sentence)
                 for sentence in warnings_of(facts, lead.data, suite)]
    guide = "checking-the-winner"
    if sentences and guide in links.guide_titles:
        sentences[-1] += f" {report.guide_link(guide, links)}"
    return [f'<p class="warning">{sentence}</p>' for sentence in sentences]


# The lead-in to the lines of the settings a Run file changes, atop a Target's models part.
SETTINGS_LEAD_IN = ("Settings the Run file changes from their defaults, one a line; a † beside "
                    "a model's name in the tables below links to its line.")


@dataclass(frozen=True, kw_only=True)
class _ChangedSetting:
    """One setting the Run file's `suite.settings` changes from its default: the `model` it
    is of, or "sample_rows" for the setting every sampled model shares, the `setting` and the
    `value` it is set to."""

    model: str
    setting: ModelSetting
    value: object

    @property
    def sentence(self) -> str:
        """Its line: "Gradient boosting: 300 iterations (default 100), set in the Run file."."""
        whose = "Every sampled model"
        if self.model != SAMPLE_ROWS_SETTING.name:
            whose = model_row(self.model).title
        return (f"{whose}: {self.setting.shown_as(self.value)} (default "
                f"{self.setting.default_text}), set in the Run file.")


def _changed_settings_of(run_file: dict[str, object],
                         fitted: list[str]) -> list[_ChangedSetting]:
    """Each setting the Run file's `suite.settings` changes from its default, of the models
    `fitted` for a Target (by their rows' names), in the order written; `sample_rows` where a
    fitted model reads the stated sample."""
    changed = []
    for model, values in run_file["suite"]["settings"].items():
        if model == SAMPLE_ROWS_SETTING.name:
            if values != SAMPLE_ROWS_SETTING.default and any(
                    reads_setting(row, model) for row in fitted):
                changed.append(_ChangedSetting(model=model, setting=SAMPLE_ROWS_SETTING,
                                               value=values))
        elif model in fitted:
            changed += [_ChangedSetting(model=model, setting=SETTINGS[model][name], value=value)
                        for name, value in values.items()
                        if value != SETTINGS[model][name].default]
    return changed


def _setting_anchor(target: str, changed: _ChangedSetting) -> str:
    """The anchor of a changed setting's line in the Target's models part."""
    return f"{report.target_anchor_of(target)}-setting-{changed.model}-{changed.setting.name}"


def _settings_lines(changed: list[_ChangedSetting], target: str) -> list[str]:
    """A lead-in saying what the lines are and what † marks, then one line for each setting
    `changed`, each at its own anchor; nothing where none is changed."""
    if not changed:
        return []
    return [f"<p>{page.escaped_text(SETTINGS_LEAD_IN)}</p>",
            *[f'<p id="{_setting_anchor(target, each)}">{page.escaped_text(each.sentence)}</p>'
              for each in changed]]


def _setting_marks_of(changed: list[_ChangedSetting], fitted: list[str],
                      target: str) -> dict[str, str]:
    """The anchor each fitted model's mark links to, by its row's name: its first own setting
    changed, or the stated sample's where it reads it and only that is changed."""
    marks: dict[str, str] = {}
    for each in changed:
        if each.model != SAMPLE_ROWS_SETTING.name:
            marks.setdefault(each.model, _setting_anchor(target, each))
    for each in changed:
        if each.model == SAMPLE_ROWS_SETTING.name:
            for row in fitted:
                if reads_setting(row, each.model):
                    marks.setdefault(row, _setting_anchor(target, each))
    return marks


def _with_setting_links(table: pd.DataFrame, marks: dict[str, str]) -> pd.DataFrame:
    """`table` with each model whose settings changed marked in its `model` column by a link
    to its line (`marks`, by row name)."""
    if not marks:
        return table
    marked = table.copy()
    cells = {model: _name_linked_to_setting(str(model), marks)
             for model in table["model"].unique()}
    marked["model"] = table["model"].map(cells)
    return marked


def _name_linked_to_setting(model: str, marks: dict[str, str]) -> page.HtmlCell:
    """A fitted model's name as a table cell, with a mark linking to its settings' line where
    `marks` holds its row."""
    name = page.escaped_text(model)
    matched = FITTED_MODEL_NAME.match(model)
    anchor = marks.get(matched["row"]) if matched is not None else None
    if anchor is not None:
        name += (f' <a href="#{anchor}" title="A setting changed in the Run file, said at the '
                 'top of this part">†</a>')
    return page.HtmlCell(html=name)


def _leaderboards_html(inputs: StepInputs, links: report.ReportLinks, target: str,
                       views: list[_View], marks: dict[str, str]) -> list[str]:
    """Each view's leaderboard, showing as many slots as the Run file's `suite.leaderboard`
    names, each model whose settings changed marked (`marks`); none where the run wrote
    none."""
    size = leaderboard_slots_of(inputs.run_file)
    boards = [(links.artifacts.get(artifact_id_of("table:leaderboard", target, view.label)),
               view) for view in views]
    return [_leaderboard_html(board, view, size, links, marks) for board, view in boards
            if board is not None]


def _leaderboard_html(board: ArtifactData, view: _View, size: int,
                      links: report.ReportLinks, marks: dict[str, str]) -> str:
    """One view's leaderboard: its top `size` models with their intervals, families and marks,
    each family's best wherever it ranks, and what the ranking can't tell: the models tied
    with the winner, and a winner alone of its family among slots another family holds. A
    model whose settings changed carries a mark linking to its line (`marks`)."""
    table = board.data
    top = table[table["slot"] <= size]
    leading = ranking_measures_of(view.yes_no)[0]
    cited = (f"The leaderboard of {view.whose}: the top {number_text(len(top))} of "
             f"{count_of(len(table), 'compared model')}, best first by "
             f"{ranking_rule_of(view.yes_no)}, each with its "
             f"{level_words(links.level, 'interval')} and its family (the kind of model it "
             "is); every model is in the Data packet")
    after_citation = [
        f"A model whose interval overlaps the winner's is marked as tied. The winner and the "
        f"best of each other family in the top {number_text(len(top))} are scored on the "
        'Confirmation part, on one set of resamples, and marked "Checked on Confirmation"; '
        "the winner stays the one chosen on the Validation part.", _ties_sentence(table),
        _lone_winner_sentence(top)]
    opening = " ".join([
        f"{page.escaped_text(cited)} {report.citation_chips([board.id], links)} "
        f'(<span class="n">n = {number_text(board.n)}</span> Validation rows).',
        *(page.escaped_text(sentence) for sentence in after_citation if sentence)])
    family_bests = table[table["family_best"]]
    top_shown = _with_setting_links(_board_as_shown(top, leading), marks)
    bests_shown = _with_setting_links(_board_as_shown(family_bests, leading), marks)
    return (f'<div class="numbers"><p>{opening} {_guide_links(("leaderboard",), links)}</p>'
            f'<div class="table-scroll">{page.data_table(top_shown)}</div>'
            f"<p>Each family's best, wherever it ranks, so no family hides behind the winner:"
            f'</p><div class="table-scroll">{page.data_table(bests_shown)}</div></div>')


def _board_as_shown(rows: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Rows of a leaderboard as the page shows them: each slot, model and family, its leading
    `measure` with its interval, and its marks."""
    marks = np.where(rows["slot"] == 1, "winner",
                     np.where(rows["tied_with_winner"], "tied with the winner", ""))
    return pd.DataFrame({
        "slot": rows["slot"].to_numpy(), "model": rows["model"].to_numpy(),
        "family": rows["family"].to_numpy(), measure: rows[measure].to_numpy(),
        "interval low": rows[f"{measure}_low"].to_numpy(),
        "interval high": rows[f"{measure}_high"].to_numpy(), "against the winner": marks,
        "Confirmation": np.where(rows["checked_on_confirmation"], "Checked on Confirmation",
                                 "")})


def _ties_sentence(table: pd.DataFrame) -> str:
    """What a leaderboard's ties mean: the slots the Validation part can't rank; empty where no
    model is tied with the winner."""
    tied = table.loc[table["tied_with_winner"], "slot"].tolist()
    if not tied:
        return ""
    if tied == list(range(2, len(tied) + 2)):
        return (f"The top {number_text(len(tied) + 1)} are within each other's intervals; the "
                "Validation part can't rank them.")
    return (f"The winner and the {count_of(len(tied), 'model')} marked tied with the winner "
            "are within its interval; the Validation part can't rank them.")


def _lone_winner_sentence(top: pd.DataFrame) -> str:
    """Where the winner is the only one of its family in the leaderboard's `top` slots and
    another family holds most of them, that said plainly; empty otherwise."""
    winner, others = top.iloc[0], top.iloc[1:]
    if others.empty or (others["family"] == winner["family"]).any():
        return ""
    family = others["family"].value_counts().index[0]
    slots = others.loc[others["family"] == family, "slot"].astype(int).tolist()
    if len(slots) <= len(top) / 2:
        return ""
    held = f"slots {joined_as_list([number_text(slot) for slot in slots])}"
    if slots == list(range(slots[0], slots[-1] + 1)):
        held = f"slots {number_text(slots[0])} to {number_text(slots[-1])}"
    return (f"The {family} family holds {held}; the winner, {winner['model']}, of the "
            f"{winner['family']} family, is the only one of its family in the top "
            f"{number_text(len(top))}, and may be tuned to these rows.")


def _models_opening_html(profile: dict[str, object], links: report.ReportLinks) -> str:
    """What the models are scored by, the misses' spread leading, and why; the measures
    beside it for the Target's type; and the guide entries of each."""
    entries = MODEL_ENTRIES + CLASS_SCORE_ENTRIES
    measures = ("The scores lead with each model's AUC and calibration, for each class "
                "against the rest where there are several, never one mean score alone. Beside "
                "them sit accuracy, balanced accuracy and each class's precision, recall and "
                "F1, read from each row's predicted class, its most likely class (yes where "
                "the chance of a yes is 0.5 or more), which each model's confusion matrix "
                "shows; and log loss, read from the chances themselves.")
    if str(profile["target_type"]) not in (*CLASS_TYPES, *YES_NO_TYPES):
        entries = MODEL_ENTRIES + NUMBER_SCORE_ENTRIES
        measures = ("The scores lead with the spread of each model's misses, its median and "
                    "90th-percentile miss, never one mean score alone. Beside them sit the "
                    "mean absolute error, the root mean squared error and R², the share of the "
                    "Target's spread the model explains. A few large misses, which a skewed "
                    "Target has, pull those three, so the medians lead. Each model's errors, "
                    "actual less predicted, are shown whole too: their percentiles, and a "
                    "histogram for each model chosen on the Validation part.")
    return ("<p>Every model is fitted on the Training part and scored on the Validation part, "
            f"each measure with a {level_words(links.level, 'interval')} resampling whole "
            "Units, all of a model's "
            f"measures read from the same resamples. {measures} Skill is measured against the "
            "baseline model. Full and pruned models are both shown, never picked between by a "
            f"p-value. {_guide_links(entries, links)}</p>")


def _chosen_models_of(links: report.ReportLinks, target: str, views: list[_View]) -> list[str]:
    """The models chosen on the Validation part, the best overall and in each Segment, for
    every view, each once, as the best-models tables name them; none where they aren't
    written."""
    chosen = []
    for view in views:
        best = links.artifacts.get(artifact_id_of("table:best-models", target, view.label))
        if best is not None:
            chosen += [str(model) for model in best.data["best_model"]]
    return list(dict.fromkeys(chosen))


def _score_details_html(links: report.ReportLinks, target: str, part_name: str,
                        matrix_models: list[str], chosen: list[str]) -> list[str]:
    """What the scores' table can't show in one number, on the part `part_name`: the
    confusion matrix of each of `matrix_models`, collapsed on the Validation part, where
    every model's is shown, or the error distribution, its percentiles and a histogram of
    each of the `chosen` models."""
    ids = SCORE_DETAIL_IDS[part_name.lower()]
    matrices = [links.artifacts.get(artifact_id_of(ids.confusion, target, model))
                for model in matrix_models]
    tables = "".join(report.artifact_table_html(matrix) for matrix in matrices
                     if matrix is not None)
    shown = []
    if tables and part_name == VALIDATION_PART:
        shown.append(page.collapsed(f"Each model's confusion matrix on the {part_name} part: "
                                    "open to read", tables))
    elif tables:
        shown.append(tables)
    percentiles = links.artifacts.get(artifact_id_of(ids.error_percentiles, target))
    if percentiles is None:
        return shown
    shown.append(_table_html(percentiles))
    bins = links.artifacts[artifact_id_of(ids.error_bins, target)]
    shown += [_error_histogram(bins, target, model, links, part_name) for model in chosen]
    return shown


def _error_histogram(bins: ArtifactData, target: str, model: str, links: report.ReportLinks,
                     part_name: str) -> str:
    """The histogram of `model`'s errors for `target` on the part `part_name`, drawn with
    the histogram chart from the bins the step counted, whose file its caption links; nothing
    where the bins hold none for the model."""
    rows = bins.data[bins.data["model"].astype(str) == model]
    if len(rows) == 0:
        return ""
    edges = np.append(rows["bin start"].to_numpy(dtype=float), float(rows["bin end"].iloc[-1]))
    counts = rows["rows"].to_numpy(dtype=np.int64)
    histogram = Histogram(edges=edges, counts=counts, n=int(counts.sum()),
                          rule=str(rows["bins"].iloc[0]))
    drawn = report.drawn_from(links, bins.id)
    chart = histogram_chart_of(
        histogram, histogram.n, f"{model}'s errors",
        artifact_id_of(SCORE_DETAIL_IDS[part_name.lower()].error_histogram, target, model),
        drawn_for=drawn,
        x_title=in_units_of(f"{target}'s actual less predicted value", target, drawn),
        added_caption=(f"Each error is {target}'s actual value less {model}'s prediction, on "
                       f"the {part_name} part: above 0 where the model predicts too low. "
                       f"Bins from {bins.id}, linked here after the graph's own files."))
    return report.add_figure(chart, links, sources=[bins])


def _model_lists_html(links: report.ReportLinks, lineage: list[LineageEntry],
                      target: str) -> list[str]:
    """Each list of Predictors the models read, full and pruned, saying which Predictors were
    transformed and why; and the models added beyond those always run."""
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    if setup is None:
        return []
    shown = []
    for name, predictors in setup.data["predictor_sets"].items():
        shown.append(f"<p>The {page.escaped_text(name)} models read "
                     f"{count_of(len(predictors), 'Predictor')}:</p>")
        shown.append(report.model_predictors_html([str(column) for column in predictors],
                                                  lineage, links))
    if "pruned" not in setup.data["predictor_sets"]:
        sentence = "No pruning Decision drops a Predictor"
        if len(setup.data["predictor_sets"]) == 1:
            sentence += ", so only the full models are fitted"
        shown.append(f"<p>{sentence}.</p>")
    added = setup.data["added"]
    if added:
        shown.append("<p>Models added beyond those always run, by name in the Run file's "
                     "suite or by an accepted model Proposal: "
                     f"{page.escaped_text(', '.join(str(name) for name in added))}.</p>")
    return shown


def _errors_figure(scores: ArtifactData, view: _View, links: report.ReportLinks) -> str:
    """Each compared model's misses for one view, drawn with `charts_findings`' model errors
    from the scores table `scores` (the Validation part's, or the Confirmation part's): each
    model's spread beside the baseline's, never one mean score; empty where the table holds no
    baseline."""
    table = scores.data
    shown = table[(table["class"].astype(str) == view.label)
                  & ~table["row"].isin(NOT_COMPARED_ROWS)]
    # Each model's row as the one row of a table, as a Segment table's overall row reads.
    tables = {str(row["model"]): pd.DataFrame([row]).drop(columns="model")
              for row in shown.to_dict("records")}
    baselines = [str(row["model"]) for row in shown.to_dict("records")
                 if row["row"] == BASELINE_ROW]
    if not tables or not baselines:
        return ""
    graph_id = artifact_id_of(scores.id.replace("table:", "graph:", 1), view.label)
    part = VALIDATION_PART
    if scores.id.startswith(CONFIRMATION_SCORES):
        part = CONFIRMATION_PART
    chart = model_errors_chart(tables, baselines[0], view.whose, graph_id, yes_no=view.yes_no,
                               drawn_for=report.drawn_from(links, scores.id),
                               part=part)
    return _figure_drawn_from(chart, scores, links)


def _not_compared_sentence(scores: ArtifactData) -> str:
    """Which scored models no view compares, and why; empty where none was scored."""
    names = [str(name) for name in scores.data.loc[scores.data["row"].isin(NOT_COMPARED_ROWS),
                                                   "model"].drop_duplicates()]
    if not names:
        return ""
    return (f"<p>{page.escaped_text(', '.join(names))} aim at the 90th percentile of the "
            "Target, above its middle on purpose, so they aren't drawn or compared with the "
            "rest; their scores are in the table.</p>")


def _checks_html(inputs: StepInputs, links: report.ReportLinks,
                 profile: dict[str, object]) -> list[str]:
    """The checks that propose more models: each one not proposed with its reason, the
    column names in it set as code, then each model Proposal with its evidence and Decision,
    and the checks' table."""
    target = str(profile["target"])
    checks = links.artifacts.get(artifact_id_of("table:model-checks", target))
    if checks is None:
        return []
    columns = [target, *profile["predictors"]]
    shown = ["<p>Each check that can propose a model beyond those a default run fits: a model "
             "is added only once a Decision accepts its Proposal, never switched "
             "silently.</p>"]
    items = [f"<li><b>{page.escaped_text(str(row['model']))}</b>, not proposed: "
             f"{_with_columns_as_code(str(row['reason']), columns)}</li>"
             for row in checks.data.to_dict("records") if not row["proposed"]]
    if items:
        shown.append(f"<ul>{''.join(items)}</ul>")
    for proposal in _model_proposals_of(inputs, target):
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    shown.append(_collapsed_table(checks))
    warnings = links.artifacts.get(artifact_id_of("table:model-warnings", target))
    if warnings is not None:
        items = "".join(f"<li>{_with_columns_as_code(str(warning), columns)}</li>"
                        for warning in warnings.data["warning"])
        shown.append(f"<p>Warnings from fitting the models:</p><ul>{items}</ul>"
                     f"<p>Evidence: {report.citation_chips([warnings.id], links)}</p>")
    return shown


def _fills_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """The fills the models read, as a table, and the fill Proposal with its evidence and
    Decision, then the table of the rows each Predictor costs, which it cites, where the step
    made one; nothing where it did neither. Either links the Statistics guide's entry on
    fills where the guide page holds it, since a link to an entry it lacks would open
    nothing."""
    shown = []
    fills = links.artifacts.get(artifact_id_of("table:model-fills", target))
    if fills is not None:
        shown.append(_table_html(fills))
    for proposal in inputs.earlier[MODELS].proposals:
        if proposal.id == f"fill:{target}":
            shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                              links))
            shown += [_collapsed_table(links.artifacts[cited])
                      for cited in proposal.artifact_ids]
    if shown and FILL_ENTRY in links.guide_titles:
        shown.append(f"<p>{_guide_links((FILL_ENTRY,), links)}</p>")
    return shown


def _model_proposals_of(inputs: StepInputs, target: str) -> list[Proposal]:
    """The model Proposals of `target`, `model:<target>:<row>`."""
    return [proposal for proposal in inputs.earlier[MODELS].proposals
            if proposal.id.startswith(f"model:{target}:")]


def _features_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Show the feature settings and each matching Proposal and Decision."""
    made = links.artifacts.get(artifact_id_of(FEATURE_TABLE, target))
    shown = []
    used = set()
    if made is not None:
        saved = artifact_id_of(MODELS_PROFILE, target)
        shown.append("<p>The Model cards name the features each fit reads. The feature table "
                     "summarizes the settings and the rules that limit which rows they use. "
                     "The models profile gives the exact fitted values. "
                     f"{report.citation_chips([made.id, saved], links)}</p>")
        used.update(made.data["feature"])
    for proposal in inputs.earlier[MODELS].proposals:
        if proposal.id.startswith(f"{FEATURE_PROPOSAL_PREFIX}{target}:"):
            shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                              links))
            used.add(proposal.change["feature"])
    warning_prefix = f"{artifact_id_of('test:feature-warning', target)}-"
    for key, artifact in links.artifacts.items():
        if key.startswith(warning_prefix):
            warning = page.escaped_text(artifact.data["warning"])
            shown.append(f'<p class="warning">{warning}</p>')
    possible = [entry.guide_entry for entry in FEATURE_CATALOG if entry.name in used]
    guides = tuple(dict.fromkeys(entry for entry in possible if entry in links.guide_titles))
    if guides:
        shown.append(f"<p>{_guide_links(guides, links)}</p>")
    return shown


def _fit_details_html(inputs: StepInputs, target: str) -> list[str]:
    """Each fit's details, collapsed: the coefficients, the trees' splits, the elastic net's
    intervals, the calibration bands; and the pairs a tree splits on together, as candidates
    for a combination."""
    shown = []
    candidates = _artifacts_from(inputs, MODELS, artifact_id_of("table:combination-candidates",
                                                               target))
    for artifact in candidates:
        shown.append("<p>Pairs of Predictors a shallow tree splits on one below the other: "
                     "candidates for a combination you may write in the Run file's "
                     "combinations, which prepare would make.</p>")
        shown.append(report.artifact_table_html(artifact))
    details = []
    for prefix in ("table:coefficients", "table:tree", "table:elastic-net-intervals",
                   "table:calibration"):
        details += _artifacts_from(inputs, MODELS, artifact_id_of(prefix, target))
    if details:
        shown.append(report.how_computed("".join(report.artifact_table_html(artifact)
                                                 for artifact in details)))
    return shown


# --- Model cards ------------------------------------------------------------------------------


IMPORTANCE_ENTRY = "permutation-importance"
_SCORE_TITLES = {"median_error": "Median miss", "auc": "AUC", "log_loss": "Log loss"}
# What each closed-form model's formula gives, by its link function, and how its prediction
# comes from it.
LINK_SENTENCES = {
    "identity": "The formula gives the prediction itself.",
    "logit": ("The formula gives the log-odds of a yes; the chance of a yes is 1 / (1 + e to "
              "the power of minus the log-odds)."),
    "log": "The formula gives a log; the prediction is e to the power of it."}


def _cards_html(inputs: StepInputs, links: report.ReportLinks,
                profile: dict[str, object]) -> str:
    """Each fitted model's Model card, in plain words, then a link to the Statistics guide's
    entry on permutation importance where a card shows it and the guide page holds it."""
    cards = _artifacts_from(inputs, MODELS, card_id_of(str(profile["target"])))
    if not cards:
        return "<p>No model was fitted, so there is no Model card.</p>"
    parts = ["<p>Each fitted model's Model card: what it read and how it was fitted, so it can "
             "be checked and rebuilt. Each card's JSON copy in the Data packet holds the same, "
             "and no data row. After each model's name, (full) says it was fitted on every "
             "Predictor, and (pruned) on those the collinearity Decision keeps.</p>"]
    if any(card.data.get("importances", {}).get("table") for card in cards):
        parts.append("<p>A negative permutation importance means shuffling gave a better "
                     "score. When the interval includes zero, the evidence leaves it unclear "
                     "whether shuffling helps or hurts the score. The table shows tiny "
                     "changes as above −0.001 or below 0.001.</p>")
    parts += [_card_html(card, links, str(profile["target_type"])) for card in cards]
    shows_importances = any("importances" in card.data for card in cards)
    if shows_importances and IMPORTANCE_ENTRY in links.guide_titles:
        parts.append(f"<p>{_guide_links((IMPORTANCE_ENTRY,), links)}</p>")
    return "\n".join(parts)


def _card_html(card: ArtifactData, links: report.ReportLinks, target_type: str) -> str:
    """One Model card: its model, its JSON copy's link, whether `suite.only` chose it (or, for
    the baseline, what it predicts), its Predictors, settings, seed and sample, then its
    formula or rules and its permutation importances."""
    data = card.data
    data_file = packet_path_of(card, PACKET_FOLDER)[0]
    name = f"{model_row(str(data['model'])).title} ({data['predictor_set']})"
    parts = [f"<p><b>{page.escaped_text(name)}</b>. "
             f'Data packet: <a href="{page.packet_link(data_file)}">'
             f"{page.escaped_text(data_file.rsplit('/', 1)[-1])}</a></p>"]
    if data["chosen_by_only"]:
        parts.append("<p>This model was chosen by suite.only in the Run file, which narrowed "
                     "the models fitted.</p>")
    if "causal_graph" in data:
        version = page.escaped_text(data["causal_graph"])
        parts.append(f"<p>This model used the Study's Causal graph {version}.json. "
                     'For this model, "full" means the columns of the Nodes with arrows '
                     "into the Target's Node.</p>")
    if data["model"] == BASELINE_ROW:
        predicts = "each class's share of the Training rows, the same for every row"
        if target_type in NUMBER_TYPES:
            predicts = "the Training part's median, the same for every row"
        parts.append(f"<p>It predicts {predicts}, and is fitted in every run as the yardstick "
                     f"the other models are scored against. "
                     f"{_guide_links(('baseline-model',), links)}</p>")
    compact = data["predictor_set"] == WITH_INTERACTIONS
    parts.append(_card_predictors_html(data["predictors"], links, compact=compact))
    settings = [f"{SETTINGS[data['model']][each['setting']].shown_as(each['value'])} (default "
                f"{SETTINGS[data['model']][each['setting']].default_text})"
                for each in data["settings"]]
    if settings:
        parts.append(f"<p>Its settings: {page.escaped_text('; '.join(settings))}.</p>")
    else:
        parts.append("<p>It has no settings to choose.</p>")
    rows_text = "every complete Training row"
    if data["sample"] is not None:
        sample = _sample_of(data["sample"])
        rows_text = f"a stated sample of the complete Training rows, {sample_size_text(sample)}"
        if sample.size >= sample.population:
            rows_text = f"every complete Training row, n = {number_text(sample.size)}"
    parts.append(f"<p>Fitted on {page.escaped_text(rows_text)}; the run's seed is "
                 f"{data['seed']}.</p>")
    parts.append(_card_fit_html(data, links, compact=compact))
    return f'<div class="model-card">{"".join(parts)}</div>'


def _card_fit_html(data: dict[str, object], links: report.ReportLinks, *,
                   compact: bool = False) -> str:
    """Read the saved importance, then the formula, rules or library versions."""
    parts = []
    if "importances" in data:
        parts.append(_card_importances_html(data, links))
    if "formula" in data and compact:
        parts.append("<p>The linked Model card gives the formula, each coefficient and "
                     "its available interval.</p>")
    elif "formula" in data:
        parts.append(_card_formula_html(data, links))
    elif "rules" in data:
        items = "".join(f"<li>{page.escaped_text(rule['rule'])}</li>" for rule in data["rules"])
        parts.append(f"<p>Its rules, one for each leaf; each row meets exactly one:</p>"
                     f"<ul>{items}</ul>")
    if "versions" in data:
        versions = ", ".join(f"{name} {version}" for name, version in data["versions"].items())
        parts.append(f"<p>Fitted with {page.escaped_text(versions)}.</p>")
    return "".join(parts)


def _sample_of(sample: dict[str, object]) -> Sample:
    """A card's stated sample as a Sample, its rows left out, as a card holds it."""
    return Sample(rows=np.arange(0), **sample)


def _card_predictors_html(predictors: list[dict[str, object]],
                          links: report.ReportLinks, *, compact: bool = False) -> str:
    """A card's Predictors in the model's order, each linking its Lineage where the page
    gives it one (a fill's missing indicator has none of its own: its Predictor's fill is in
    that Predictor's), with its transform and λ, linking the transform's Statistics guide
    entry, the levels pooled for the models and its fill."""
    if not predictors:
        return "<p>It reads no Predictor.</p>"
    items = []
    for entry in predictors:
        notes = []
        transform = None if compact else entry["transform"]
        if transform is not None and "lambda" in transform:
            entry_name = transform_row(str(transform["transform"])).guide_entry
            notes.append(f"made by the {report.guide_link(entry_name, links)} with λ "
                         f"{number_text(float(transform['lambda']), pastable=True)}")
        elif transform is not None:
            notes.append("made by a transform prepare's Decision accepted")
        if entry["pooled"] and not compact:
            notes.append(page.escaped_text(
                f"levels pooled into one for the models: {', '.join(entry['pooled'])}"))
        fill = None if compact else entry["fill"]
        if fill is not None:
            notes.append(page.escaped_text(_card_fill_text(fill)))
        notes_text = ""
        if notes:
            notes_text = f": {'; '.join(notes)}"
        name = f"<code>{page.escaped_text(str(entry['name']))}</code>"
        if entry["name"] in links.predictors:
            name = report.predictor_link(str(entry["name"]))
        items.append(f"<li>{name}{notes_text}</li>")
    return f"<p>Its Predictors, in the model's order:</p><ul>{''.join(items)}</ul>"


def _card_fill_text(fill: dict[str, object]) -> str:
    """A card's fill in words: what the missing values were filled with, and the column
    marking them."""
    if isinstance(fill["value"], str):
        return f"missing values read as their own level, {fill['value']}"
    value = number_text(fill["value"])
    text = f"missing values filled with the Training {fill['how']}, {value}"
    if fill["indicator"] is not None:
        text += f", which {fill['indicator']} marks"
    return text


def _card_formula_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """A closed-form model's formula, what it gives, each category's first level, and every
    coefficient with its interval at the run's confidence level, its terms written as the
    formula writes them."""
    level = intervals.level_text(float(data["level"]))
    sentences = [page.escaped_text(LINK_SENTENCES[str(data["link"])])]
    if "smearing" in data:
        sentences.append(f"The prediction is then multiplied by its smearing factor, "
                         f"{number_text(float(data['smearing']))}, so it estimates the mean. "
                         f"{_guide_links(('smearing',), links)}")
    bracket = ("A term in brackets, such as [site = south], is 1 on that level's rows and 0 "
               "on the rest; each category's first level has no term, as the constant holds "
               "it")
    first_levels = [f"{column} = {level_name}"
                    for column, level_name in data["first_levels"].items()]
    if first_levels:
        bracket += f": {joined_as_list(first_levels)}"
    sentences.append(page.escaped_text(f"{bracket}."))
    table = pd.DataFrame(data["coefficients"]).rename(columns={
        "interval_low": f"{level} interval low", "interval_high": f"{level} interval high"})
    if table[f"{level} interval low"].isna().any():
        sentences.append("An empty interval means it was unavailable for that coefficient.")
        sentences.append("If the fit warning names a generated term that repeats information "
                         "or never varies, its zero is a placeholder for an unavailable "
                         "coefficient estimate.")
    table["term"] = terms_text_of(table["term"])
    shown = page.data_table(table, p_value_columns=page.P_VALUE_COLUMNS)
    return (f"<p>Its formula, which rebuilds each prediction by hand: "
            f"<code>{page.escaped_text(str(data['formula']))}</code>. "
            f"{' '.join(sentences)}</p>"
            f'<div class="table-scroll">{shown}</div>')


def _card_importances_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """Read the Validation score drops, their paired intervals and the saved findings."""
    importances = data["importances"]
    if not data["predictors"]:
        return "<p>Permutation importance has no Predictors to shuffle in this model.</p>"
    sentences = "".join(f"<p>{page.escaped_text(sentence)}</p>"
                        for sentence in importances.get("sentences", []))
    if not importances["table"]:
        return f"<p>Permutation importance on Validation.</p>{sentences}"
    sample = sample_size_text(_sample_of(importances["sample"]))
    measure = importances.get("measure")
    measure_name = {"median_error": "median miss", "auc": "AUC",
                    "log_loss": "log loss"}.get(measure, "loss")
    if measure == "median_error":
        unit = links.units.get(data["target"], "")
        if unit:
            measure_name = f"{measure_name} in {unit}"
    level = intervals.level_text(float(data["level"]))
    header = ("<p>Permutation importance on complete Validation rows, "
              f"{page.escaped_text(sample)}. ")
    if measure is None:
        header += "Each Predictor was shuffled once. "
    else:
        header += ("Each Predictor or group was shuffled five times. "
                   f"The {level} interval compares scores on the same resampled "
                   "Units before and after shuffling. ")
    header += "A positive value means shuffling made the score worse.</p>"
    table = _importance_table(importances["table"], links, f"Importance ({measure_name})")
    return f"{header}{sentences}{page.data_table(table)}"


def _importance_table(entries: list[dict[str, object]], links: report.ReportLinks,
                      change: str) -> pd.DataFrame:
    """Name all members of a shuffled group and link their Lineage."""
    rows = []
    for entry in entries:
        names = entry.get("predictors", [entry["predictor"]])
        linked = [report.predictor_link(name) if name in links.predictors
                  else page.escaped_text(name) for name in names]
        rows.append({"Predictor or group": page.HtmlCell(html=", ".join(linked)),
                     change: entry["importance"], "Interval low": entry.get("interval_low"),
                     "Interval high": entry.get("interval_high")})
    return pd.DataFrame(rows)


# --- Segments and Leads -----------------------------------------------------------------------


def _claims_by_table(claims: list[Claim]) -> dict[str, list[Claim]]:
    """Index Claims by their cited tables in a single pass."""
    by_table: dict[str, list[Claim]] = {}
    for claim in claims:
        for citation in dict.fromkeys(claim.citations):
            by_table.setdefault(citation, []).append(claim)
    return by_table


def _segments_html(links: report.ReportLinks, profile: dict[str, object], views: list[_View],
                   claims_by_table: dict[str, list[Claim]]) -> str:
    """For each view, the best overall model's misses in each Segment of the Validation rows,
    drawn as dots with intervals, the best model in each Segment, and the Segments under the
    floors, named as using the overall model."""
    target = str(profile["target"])
    shown = ["<p>Segments are groups of Validation rows: one for each value of a Grouping "
             "column and month (naive), those a tree and a scan find where large misses "
             "gather, and groups of rows with similar Predictor values, "
             "found without the Target, which describe the data but are never ranked. A "
             "Segment is ranked, and gets its own best model, only with at least "
             f"{number_text(FLOOR_ROWS)} Validation rows and {number_text(FLOOR_UNITS)} "
             "Units. "
             f"{_guide_links(SEGMENT_ENTRIES, links)}</p>"]
    roles = links.artifacts.get(artifact_id_of(SEGMENTS_PROFILE, target))
    if roles is not None and roles.data.get("period_columns"):
        shown.append("<p>Each level of a selected Period column is a separate Segment. "
                     "The level named <code>outside</code> holds rows the saved Period "
                     "set left without an assigned Period.</p>")
    if any(artifact_id_of(INTERACTION_SEGMENTS, target, view.label) in links.artifacts
           for view in views):
        shown.append("<p>The tree and scan read the best kept model with interactions "
                     "to find where its large misses gather.</p>")
    else:
        shown.append("<p>The tree and scan use large misses from the model chosen "
                     "best overall on Validation.</p>")
    for view in views:
        if view.label:
            shown.append(f"<h4>{page.escaped_text(view.whose)}, against the rest</h4>")
        best = links.artifacts.get(artifact_id_of("table:best-models", target, view.label))
        if best is None:
            shown.append("<p>No Segment was formed for this view.</p>")
            continue
        overall = _overall_best_of(best)
        table = links.artifacts[artifact_id_of("table:segments", target, view.label, overall)]
        shown.append(f"<p>The model chosen best overall on the Validation part is "
                     f"{page.escaped_text(overall)}; its misses in each Segment are drawn "
                     "here.</p>")
        shown.append(_figure_drawn_from(_gaps_chart(table, view, VALIDATION_PART, links), table,
                                        links))
        shown.append(_best_models_html(best, overall, links))
        shown.append(_segment_evidence_html(links, target, view, claims_by_table))
    return "\n".join(shown)


def _overall_best_of(best: ArtifactData) -> str:
    """The model a best-models table chose best overall."""
    table = best.data
    return str(table.loc[table["segment"] == "overall", "best_model"].iloc[0])


def _gaps_chart(table: ArtifactData, view: _View, part: str, links: report.ReportLinks
                ) -> Chart:
    """A Segment table's gaps drawn as dots with intervals, by the view's two measures, its
    rows those of the `part` part ("Validation" or "Confirmation"). Give the reference
    scores inline. The graph's linked CSV contains the scores and details of every Segment."""
    measures = NUMBER_MEASURES
    if view.yes_no:
        measures = YES_NO_MEASURES
    return segment_gaps_chart(table.data, measures, view.whose,
                              table.id.replace("table:", "graph:", 1), part=part,
                              drawn_for=report.drawn_from(links, table.id),
                              reference_preview=True)


def _best_models_html(best: ArtifactData, overall: str, links: report.ReportLinks) -> str:
    """The best model in each ranked Segment, and the Segments under the floors (or grouped by
    similar Predictor values) named as using the overall model."""
    table = best.data
    segments = table[table["segment"] != "overall"]
    unranked = segments.loc[~segments["ranked"], "segment"].astype(str).tolist()
    shown = (f"<p>Of {count_of(len(segments), 'Segment')}, "
             f"{number_text(int(segments['ranked'].sum()))} are ranked and each has its own "
             f"best model. The other {number_text(len(unranked))}, either too small to rank "
             "or grouped only by "
             f"similar Predictor values, use the overall model, "
             f"{page.escaped_text(overall)}.</p>")
    if unranked:
        items = "".join(f"<li>{page.escaped_text(name)}</li>" for name in unranked)
        shown += page.collapsed(f"The {count_of(len(unranked), 'Segment')} using the overall "
                                f"model {overall}: open to read", f"<ul>{items}</ul>")
    ranked = table.loc[table["ranked"] | table["segment"].eq("overall")]
    kept = ["segment", "best_model"]
    if ranked["note"].fillna("").ne("").any():
        kept.append("note")
    caption = (f"{best.caption} This table shows the overall model and the ranked Segments. "
               "The linked CSV gives the outcome for every Segment.")
    return f"{shown}{_table_html(replace(best, data=ranked[kept], caption=caption))}"


def _segment_evidence_html(links: report.ReportLinks, target: str, view: _View,
                           claims_by_table: dict[str, list[Claim]]) -> str:
    """Each compared model's Segment table and the claims about its tested found Segments."""
    scores = links.artifacts[artifact_id_of("table:model-scores", target)].data
    compared = scores[(scores["class"].astype(str) == view.label)
                      & ~scores["row"].isin(NOT_COMPARED_ROWS)]
    models = compared["model"].astype(str).tolist()
    ids = [artifact_id_of("table:segments", target, view.label, model) for model in models]
    shown = (f"<p>Each compared model's misses in every Segment of "
             f"{page.escaped_text(view.whose)}: {report.citation_chips(ids, links)}</p>")
    tables = list(zip(models, ids, strict=True))
    shown += _unusual_segment_comparison(links, ids)
    return shown + _segment_comparisons_html(tables, claims_by_table, VALIDATION_PART, links)


def _unusual_segment_comparison(links: report.ReportLinks, ids: list[str]) -> str:
    """Say whether each model's observed large misses gather in the marked Segment."""
    gaps = []
    for artifact_id in ids:
        artifact = links.artifacts.get(artifact_id)
        if artifact is None:
            continue
        selected = artifact.data.loc[artifact.data["segment"].eq(UNUSUAL_SEGMENT)]
        if selected.empty:
            continue
        overall = artifact.data.loc[artifact.data["segment"].eq("overall"), "large_miss_share"]
        gaps.append(100 * (selected["large_miss_share"].iloc[0] - overall.iloc[0]))
    if not gaps:
        return ""
    more = sum(gap > 0 for gap in gaps)
    gap = f"{number_text(min(gaps))} to {number_text(max(gaps))}"
    if min(gaps) == max(gaps):
        gap = number_text(gaps[0])
    return (f"<p>The share of large misses was higher in unusual rows than on Validation "
            f"overall for {number_text(more)} of {count_of(len(gaps), 'compared model')}. "
            f"Subtracting the overall share gave {gap} percentage points. A large miss "
            "exceeds the model’s 90th-percentile Validation miss. These are observed "
            "differences, which can be noisy when few unusual rows are scored.</p>")


def _segment_comparisons_html(tables: list[tuple[str, str]],
                              claims_by_table: dict[str, list[Claim]], part: str,
                              links: report.ReportLinks) -> str:
    """Put the common test context above each model's list of ledger-linked Claims."""
    groups = []
    seen = set()
    for model, table_id in tables:
        claims = [claim for claim in claims_by_table.get(table_id, ()) if id(claim) not in seen]
        if claims:
            groups.append(_segment_group_html(model, table_id, claims, links))
            seen.update(map(id, claims))
    if not groups:
        return ""
    guides = _guide_links(("segment-error-measures", "benjamini-hochberg"), links)
    context = ("<p>For each model, the overall share of large misses uses all rows on this "
               "part, including the Segment. The test asks whether the Segment's share "
               "is higher. The estimate and interval show the Segment share minus the "
               "overall share. "
               f"{FIXED_SHARE} {found_note_of(part)} {guides}</p>")
    return page.collapsed(f"Tests of found Segments on the {part} part",
                          context + "".join(groups))


def _segment_group_html(model: str, table_id: str, claims: list[Claim],
                        links: report.ReportLinks) -> str:
    """One model's Segment comparisons, with a single Citation to their shared table."""
    items = []
    for claim in claims:
        entry = links.ledger[claim.ledger_id]
        segment = entry.note.removesuffix(f". {FIXED_SHARE}")
        items.append(report.claim_html(claim, links, group_label=segment))
    citation = report.citation_chips([table_id], links)
    return f"<h5>{page.escaped_text(model)}</h5><p>{citation}</p><ul>{''.join(items)}</ul>"


def _leads_html(links: report.ReportLinks, profile: dict[str, object],
                views: list[_View]) -> str:
    """Each view's Leads in their fixed wording (`wording`'s sentences), each with
    its Segment's rows and Units, the share of its gap the columns close, and its data
    problems; a sentence saying so where a view has none."""
    target = str(profile["target"])
    shown = ["<p>A Lead is a Segment where every model misses by more than overall: a place "
             "for qualitative research, not a finding. Its sentence names each check it "
             "didn't pass. Beside it: the share of its gap that boosted trees on the "
             "Predictors close (a share of 0.5 or more means a column checked may explain it; "
             "1 is the whole gap; below 0, their predictions miss by more than the Segment's "
             "median miss alone, read as none of it closed) and any data problem found "
             "there. "
             f"{_guide_links(('leads',), links)}</p>"]
    for view in views:
        leads = links.artifacts.get(artifact_id_of("table:leads", target, view.label))
        shown += _interaction_leads_html(links, target, view.label)
        if leads is None:
            continue
        if len(leads.data) == 0:
            shown.append(f"<p>No Lead for {page.escaped_text(view.whose)}: no Segment is "
                         "missed by more than overall by every model. Evidence: "
                         f"{report.citation_chips([leads.id], links)}</p>")
            continue
        best = links.artifacts[artifact_id_of("table:best-models", target, view.label)]
        segments = links.artifacts[artifact_id_of("table:segments", target, view.label,
                                                 _overall_best_of(best))].data
        shown += [_lead_html(row, segments, leads, links)
                  for row in leads.data.to_dict("records")]
    return "\n".join(shown)


def _interaction_leads_html(links: report.ReportLinks, target: str, label: str) -> list[str]:
    """Read the Segment comparison and flag the interaction as a Lead when supported."""
    artifact_id = artifact_id_of(INTERACTION_SEGMENTS, target, label)
    compared = links.artifacts.get(artifact_id)
    if compared is None:
        return []
    certificate = report.citation_chips([artifact_id], links)
    found = compared.data.loc[compared.data["interaction_lead"]]
    units = links.units.get(target, "")
    unit = f" {page.escaped_text(units)}" if units else ""
    shown = [f"<p>{page.escaped_text(compared.caption)} These Leads concern the paired "
             f"Validation comparison. The all-model Leads below use a separate check. "
             f"{certificate}</p>"]
    if not found.empty:
        profile = links.artifacts[artifact_id_of(MODELS_PROFILE, target)]
        names = profile.data["interaction_names"]
        anchor = page.escaped_text(artifact_id_of("interaction-lineage", target))
        linked = joined_as_list([report.predictor_link(name) for name in names])
        shown.append(f'<p id="{anchor}">The interaction Predictors in this comparison '
                     f"were {linked}. Follow a name to its Lineage.</p>")
    for row in found.to_dict("records"):
        segment = page.escaped_text(row["segment"])
        names = page.escaped_text(row["interaction_predictors"])
        features = f"the interaction features for {names}"
        if row.get("interaction_groups", 1) > 1:
            features = f"the interaction features for {names} together"
        shown.append(f"<p>Lead for {segment}. This Segment's larger misses mostly go away "
                     f"when the model includes {features}. "
                     f"The median miss went from "
                     f"{number_text(row['median_error_without_interactions'])}{unit} to "
                     f"{number_text(row['median_error_with_interactions'])}{unit} on the same "
                     "Validation rows, a decrease of "
                     f"{number_text(row['interaction_gain'])}{unit} "
                     f"({intervals.level_text(links.level)} paired Unit interval "
                     f"{number_text(row['interaction_gain_low'])} to "
                     f"{number_text(row['interaction_gain_high'])}{unit}). "
                     f'Check how <a href="#{anchor}">those Predictors</a> vary together '
                     "in this Segment. "
                     f"{certificate}</p>")
    return shown


def _lead_html(row: dict[str, object], segments: pd.DataFrame, leads: ArtifactData,
               links: report.ReportLinks) -> str:
    """One Lead: its sentence as written, its Segment's rows and Units, the share of its gap
    the columns close, and its data problems."""
    matched = segments[segments["segment"] == row["segment"]]
    size = ""
    if len(matched) > 0:
        size = (f'<span class="n">n = {number_text(int(matched["rows"].iloc[0]))}</span> '
                "Validation rows, "
                f"from {count_of(int(matched['units'].iloc[0]), 'Unit')}. ")
    problems = "The data checks found no problem here."
    if isinstance(row["data_problems"], str) and row["data_problems"].strip():
        problems = f"Data problems: {page.escaped_text(str(row['data_problems']))}"
    closed = _number_of(row["gap_closed_by_columns"])
    if float(row["gap_closed_by_columns"]) < 0:
        closed += ", below 0, so none of it"
    return (f'<div class="lead numbers"><p>{page.escaped_text(str(row["sentence"]))}</p>'
            f"<p>{size}Share of the gap the columns close: {closed}. {problems} Evidence: "
            f"{report.citation_chips([leads.id], links)}</p></div>")


# --- The Confirmation part --------------------------------------------------------------------


def _confirmation_html(inputs: StepInputs, links: report.ReportLinks,
                       profile: dict[str, object], views: list[_View],
                       claims_by_table: dict[str, list[Claim]]) -> str:
    """How many times the Confirmation part was opened for the Target, the chosen models'
    scores there (drawn, with their confusion matrices or error distributions, and their
    claims), and the found Segments scored again there."""
    target = str(profile["target"])
    shown = [_openings_html(links, target)]
    scores = links.artifacts.get(artifact_id_of("table:confirmation-scores", target))
    if scores is not None:
        shown += [_errors_figure(scores, view, links) for view in views]
        shown.append(_table_html(scores))
        chosen = _chosen_models_of(links, target, views)
        shown += _score_details_html(links, target, CONFIRMATION_PART, chosen, chosen)
    claims = claims_by_table.get(scores.id, ()) if scores is not None else ()
    if claims:
        shown.append("<p>Each chosen model's score on the Confirmation part: a fair score, "
                     "since no choosing saw these rows, but an exploratory claim, because the "
                     "run chose these models itself on the Validation part and only a "
                     "hypothesis the Objective declared before the run can be primary.</p>")
        shown.append(report.claims_html(claims, links))
    for view in views:
        again = links.artifacts.get(artifact_id_of("table:segments-confirmation", target,
                                               view.label))
        if again is not None:
            shown.append(f"<p>{page.escaped_text(again.caption)}</p>")
            shown.append(_figure_drawn_from(_gaps_chart(again, view, CONFIRMATION_PART, links),
                                            again, links))
            shown.append(_segment_comparisons_html([("Chosen model", again.id)],
                                                   claims_by_table, CONFIRMATION_PART, links))
    calibration = _artifacts_from(inputs, CONFIRMATION,
                                  artifact_id_of("table:confirmation-calibration", target))
    if calibration:
        shown.append(report.how_computed("".join(report.artifact_table_html(artifact)
                                                 for artifact in calibration)))
    return "\n".join(shown)


def _openings_html(links: report.ReportLinks, target: str) -> str:
    """How many times the run opened the Confirmation part for `target`, from the runner's
    record."""
    count = _openings_count_of(links, target)
    if count is None:
        return "<p>The runner's record of the Confirmation part wasn't given.</p>"
    return (f"<p>{page.escaped_text(_openings_sentence(count, target))} Evidence: "
            f"{report.citation_chips([report.OPENINGS_ID], links)}</p>")


# --- Rows dropped, and the data's names -------------------------------------------------------


def _rows_dropped(links: report.ReportLinks, profiles: list[dict[str, object]]
                  ) -> list[tuple[str, int, int, str]]:
    """The rows each Target's models leave out, part by part, and why; the distributions and
    tests read every Training and Validation row, each test those with both its values."""
    drops = []
    for profile in profiles:
        target = str(profile["target"])
        rows = links.artifacts.get(artifact_id_of("table:model-rows", target))
        if rows is None:
            continue
        for part in rows.data.to_dict("records"):
            drops.append((f"models of {target}, {part['part']} part", int(part["rows"]),
                          int(part["complete"]),
                          f"a row missing {target}, a Predictor of a list or the Unit key, or "
                          "left out by the Split, isn't read by the models, unless a fill "
                          "gave the Predictor a value for the models alone"))
    return drops


def _data_names(inputs: StepInputs, links: report.ReportLinks,
                profiles: list[dict[str, object]]) -> list[str]:
    """The names from the person's data and Run file the page shows beyond its columns, for
    the honesty checks: each level (of a column, a class or a group), each Clean dataset, the
    Objective's question and hypotheses, and each Decision's reason. A Segment, model term or
    tree split is written from columns and levels, so it isn't listed whole. An empty one is
    left out, as it names nothing."""
    names = [str(profile["dataset"]) for profile in profiles]
    objective = inputs.run_file["objective"]
    names += [str(objective.get("question", "")),
              *[str(hypothesis["claim"]) for hypothesis in objective["hypotheses"]]]
    for artifact in links.artifacts.values():
        if isinstance(artifact.data, pd.DataFrame):
            for column in ("level", "class", "group"):
                if column in artifact.data.columns:
                    names += artifact.data[column].dropna().astype(str).tolist()
    for decision in inputs.run_file["decisions"].values():
        names.append(str(decision["reason"]))
    return [name for name in dict.fromkeys(names) if name]
