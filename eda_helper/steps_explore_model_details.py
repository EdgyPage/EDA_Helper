"""What explore's models show beside their ranks: the scores' table, the confusion matrices
and error distributions, the rows read, the levels pooled, the checks that propose more
models, the warnings, and each plain fit's coefficients or tree.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import bayesian_network, intervals
from .artifacts import artifact_id_of
from .records import ArtifactData, Sample, StepResult
from .refusals import Refused
from .steps_explore import SEED, _table_artifact
from .steps_explore_interactions import combinations_for
from .steps_explore_model_rows import _filled_n_sentence_of, _weights_sentence_of
from .suite_models import (
    ModelFits, ModelRows, ModelScores, complete_rows_sentence, elastic_net_inference_of,
    model_checks_of, model_proposals_of, model_row, placeholder_zeros_of,
    pooling_lineage_of,
)
from .text import number_text
from .wording import joined_as_list


@dataclass(frozen=True, kw_only=True)
class ScoreDetailIds:
    """How the ids of what the scores' table can't show in one number begin, on one part,
    each followed by the Target (and a confusion matrix's model): each model's confusion
    matrix, its errors' percentiles and its histogram's bins, and the histogram explore's
    Report draws from those bins."""

    confusion: str
    error_percentiles: str
    error_bins: str
    error_histogram: str


# Each part the models are scored on, as `ModelScores.part` names it, and its score details'
# ids.
SCORE_DETAIL_IDS = {
    "validation": ScoreDetailIds(
        confusion="table:confusion", error_percentiles="table:error-percentiles",
        error_bins="table:error-bins", error_histogram="graph:error-bins"),
    "confirmation": ScoreDetailIds(
        confusion="table:confirmation-confusion",
        error_percentiles="table:confirmation-error-percentiles",
        error_bins="table:confirmation-error-bins",
        error_histogram="graph:confirmation-error-bins")}


def _model_score_table_of(rows: ModelRows, scores: ModelScores) -> ArtifactData:
    """The Validation scores and the row, weighting and Predictor choices behind them."""
    target = rows.target
    return ArtifactData(
        id=artifact_id_of("table:model-scores", target), kind="table",
        title=f"Each model of {target}, scored on the Validation part",
        caption=" ".join(sentence for sentence in [
            f"Each model scored on the Validation part's complete rows, with "
            f"{intervals.level_text(rows.level)} intervals resampling whole Units "
            f"({number_text(intervals.resamples_of(rows.level))} resamples, seed {SEED}).",
            complete_rows_sentence(rows), _filled_n_sentence_of(rows, scores),
            "Rows the Split left out are left out.",
            _weights_sentence_of(rows), _pruned_sentence_of(rows.predictor_sets)] if sentence),
        n=len(scores.positions), data=scores.table)


def _pruned_sentence_of(sets: dict[str, list[str]]) -> str:
    """What the pruned models are, for the scores' caption."""
    if "pruned" in sets:
        return ("The pruned models leave out what the pruning Decisions drop: "
                f"{', '.join(name for name in sets['full'] if name not in sets['pruned'])}.")
    return ("No pruning Decision drops a Predictor, so the pruned models would be the full "
            "ones, and only the full ones are fitted.")


def _score_details_of(rows: ModelRows, scores: ModelScores) -> list[ArtifactData]:
    """What the scores' table can't show in one number, on the part `scores` were scored on:
    each model's confusion matrix for a Target of classes, and for a number Target each
    model's error distribution, its percentiles and its histogram's bins, each named as
    `SCORE_DETAIL_IDS` names that part's."""
    target = rows.target
    part = scores.part.capitalize()
    ids = SCORE_DETAIL_IDS[scores.part]
    artifacts = []
    for model, matrix in scores.confusion.items():
        artifacts.append(ArtifactData(
            id=artifact_id_of(ids.confusion, target, model), kind="table",
            title=f"{model}'s confusion matrix for {target}, on the {part} part",
            caption=_confusion_caption_of(rows, model, part), n=int(matrix["rows"].sum()),
            data=matrix))
    if scores.error_percentiles.empty:
        return artifacts
    weighted = ""
    if rows.weights is not None:
        weighted = " Weighted by the Split's stratum weights, as the scores are."
    errors = (f"each error {target}'s actual value less its predicted value, above 0 where the "
              f"model predicts too low")
    artifacts.append(ArtifactData(
        id=artifact_id_of(ids.error_percentiles, target), kind="table",
        title=f"The distribution of each model's errors for {target}, on the {part} part",
        caption=(f"Each model's errors on the {part} part's complete rows, {errors}: their "
                 "5th, 25th, 50th, 75th and 95th percentiles, which show the spread and skew "
                 f"a single number hides.{weighted}"),
        n=len(scores.positions), data=scores.error_percentiles))
    artifacts.append(ArtifactData(
        id=artifact_id_of(ids.error_bins, target), kind="table",
        title=f"The bins of each model's histogram of errors for {target}, on the {part} part",
        caption=(f"Each model's errors on the {part} part's complete rows, {errors}, in the "
                 "bins of its histogram, as wide as the Freedman–Diaconis rule says (at most "
                 "100 of them); each bin counts rows as they are, unweighted."),
        n=len(scores.positions), data=scores.error_bins))
    return artifacts


def _confusion_caption_of(rows: ModelRows, model: str, part: str) -> str:
    """A confusion matrix's caption: what its rows and columns count, how a row's class is
    predicted, and that its counts are unweighted where the scores are weighted."""
    predicted = "the most likely class"
    if rows.target_type == "boolean":
        predicted = "the most likely class: yes where the chance of a yes is 0.5 or more"
    caption = (f"{model}'s predictions of {rows.target} on the {part} part's complete rows: "
               "each line of the table is one actual class: how many of the part's rows are "
               "of it, how many of those were predicted as each class, and each as a share of "
               "them, so the share predicted as itself is that class's recall. A row's "
               f"predicted class is {predicted}. Where the Objective states what each kind of "
               "miss costs, the decision chosen from those costs is shown in its own table.")
    if rows.weights is not None:
        caption += (" The counts are rows as they are, not weighted by the Split's stratum "
                    "weights as the scores are, so a recall here may differ a little from "
                    "the scores'.")
    return caption


def _model_details_of(run_file: dict[str, object], rows: ModelRows, fits: ModelFits,
                      scores: ModelScores, plain: ModelFits) -> StepResult:
    """What the models show beside their scores: the rows read, the levels pooled, the checks
    and their Proposals, the warnings, each plain fit's coefficients or tree, the
    combinations its trees suggest, the calibration curves, and the samples fitted on."""
    target = rows.target
    result = StepResult(samples=_samples_of(rows, fits))
    result.artifacts.append(_rows_read_table_of(rows))
    _add_pooling_evidence(result, rows)
    if rows.graph_rows is not None:
        _add_pooling_evidence(result, rows.graph_rows, model=bayesian_network.MODEL)
    checks_id = artifact_id_of("table:model-checks", target)
    result.artifacts.append(_table_artifact(
            checks_id,
            f"The checks that propose more models of {target}",
            _checks_without_named(model_checks_of(rows, fits, scores),
                                 run_file["suite"]["add"]),
            "Each proposed model's check, its measure and why it was "
            "or wasn't proposed."))
    result.proposals.extend(model_proposals_of(result.artifacts[-1].data, checks_id))
    tables, table_warnings = _fit_tables_and_warnings_of(rows, plain)
    warnings = [*fits.warnings, *table_warnings]
    if warnings:
        result.artifacts.append(_model_warnings_table(target, warnings))
    result.artifacts.extend(tables)
    result.artifacts.extend(_combination_artifacts(run_file, target, plain))
    for name, curve in scores.calibration.items():
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:calibration", target, name),
                f"Calibration of {name}", curve,
                calibration_caption_of("Validation")))
    return result


def _rows_read_table_of(rows: ModelRows) -> ArtifactData:
    """How many rows of each part the models read, and how many were left out and why."""
    return _table_artifact(artifact_id_of("table:model-rows", rows.target),
                           f"The rows {rows.target}'s models read", rows.counts,
                           complete_rows_sentence(rows))


def calibration_caption_of(part: str) -> str:
    """The caption of a calibration curve's table on the part `part`."""
    return ("Each bin of predicted chances against the share of yes in it, on the "
            f"{part} part. Rows with the same chance are in one bin, so a model that gives "
            "few different chances has fewer than ten bins.")


def _model_warnings_table(target: str, warnings: list[str]) -> ArtifactData:
    """The `warnings` from fitting a Target's models, as a table."""
    return _table_artifact(
        artifact_id_of("table:model-warnings", target),
        f"Warnings from fitting {target}'s models", pd.DataFrame({"warning": warnings}),
        "Each fit refused or warned about, with what to do instead.")


def _pooled_levels_id(target: str, model: str = "") -> str:
    """The Artifact id of the common or graph-specific pooled levels."""
    return artifact_id_of("table:pooled-levels", target, model)


def _add_pooling_evidence(result: StepResult, rows: ModelRows, *, model: str = "") -> None:
    """Record the levels pooled for a design and where that change came from."""
    if rows.pooled.empty:
        return
    pooled_id = _pooled_levels_id(rows.target, model)
    scope = "the models" if not model else f"the {model_row(model).title}"
    title = f"Levels pooled for {rows.target}'s models"
    if model:
        title = f"Levels pooled for {rows.target}'s Bayesian network"
    result.artifacts.append(_table_artifact(
        pooled_id, title, rows.pooled,
        f"{scope.capitalize()} read rare levels as one. The Clean dataset keeps every level."))
    result.lineage_entries.extend(pooling_lineage_of(rows, pooled_id, model_scope=scope))


def _checks_without_named(checks: pd.DataFrame, named: list[str]) -> pd.DataFrame:
    """The model checks' table (`model_checks_of`), with no model proposed that the Run file's
    `suite.add` names, `named`: that model is fitted already, so its Proposal would wait for
    a Decision that changes nothing. Its row says so before what its check found."""
    checks = checks.copy()
    already = checks["proposed"].astype(bool) & checks["model"].isin(named)
    checks.loc[already, "reason"] = [
        f"Named in the Run file's suite.add, so it is fitted already and isn't proposed. "
        f"What its check found: {reason}"
        for reason in checks.loc[already, "reason"]]
    checks.loc[already, "proposed"] = False
    return checks


def _samples_of(rows: ModelRows, fits: ModelFits) -> list[Sample]:
    """The samples the models were fitted on, each stated once: the Training rows' sample and
    each fit's own."""
    samples = {}
    for sample in [rows.sample, *[fit.sample for fit in fits.fits]]:
        if sample is not None:
            samples.setdefault((sample.population, sample.size, sample.method, sample.seed),
                               sample)
    return list(samples.values())


def _fit_tables_and_warnings_of(rows: ModelRows, fits: ModelFits
                                ) -> tuple[list[ArtifactData], list[str]]:
    """Each explanatory model's coefficients, each shallow tree's nodes, and the elastic
    net's intervals from the Validation part, with a warning for each intervals table that
    part can't give: a term kept on the Training part can be a combination of the others, or
    never vary, on the Validation part."""
    target = rows.target
    artifacts = []
    warnings = []
    for fit in fits.fits:
        if fit.coefficients is not None:
            table, blanks = _with_blanks(fit.coefficients, fit.aliased_terms, "Training")
            artifacts.append(_table_artifact(
                    artifact_id_of("table:coefficients", target, fit.name),
                    f"{fit.name}'s coefficients for {target}", table,
                    "Each term's coefficient with its standard error, p-value and "
                    f"{intervals.level_text(rows.level)} interval, fitted on the Training "
                    f"part.{blanks}"))
        if fit.tree is not None:
            artifacts.append(_table_artifact(
                    artifact_id_of("table:tree", target, fit.name),
                    f"{fit.name}'s splits for {target}", fit.tree,
                    "Each node of the shallow tree, fitted on the Training "
                    "part."))
        if fit.row == "elastic_net":
            try:
                inference = elastic_net_inference_of(fit, rows)
            except Refused:
                warnings.append(
                    f"{fit.name}'s intervals table for {target} was left out. The "
                    "least-squares fit on the Validation part couldn't give intervals. This "
                    "can happen if elastic net kept no terms or a term never varies there. "
                    "The model, its scores and its place on the Leaderboard are unaffected, "
                    "so nothing needs to change.")
                continue
            unestimated = inference.loc[inference["standard_error"].isna(), "term"]
            table, blanks = _with_blanks(inference, tuple(unestimated), "Validation")
            artifacts.append(_table_artifact(
                    artifact_id_of("table:elastic-net-intervals", target, fit.name),
                    f"Intervals for the terms {fit.name} kept", table,
                    "The terms elastic net kept, refitted by least squares on "
                    "the Validation part, which played no part in picking "
                    f"them, with HC3 standard errors.{blanks}"))
    return artifacts, warnings


def _with_blanks(coefficients: pd.DataFrame, unestimated: tuple[str, ...], part: str
                 ) -> tuple[pd.DataFrame, str]:
    """The table `coefficients` with the 0 that stands for each of the `unestimated` terms a
    fit on the `part` part couldn't estimate left blank, and the sentence that says why, to
    follow its caption; the table as it is and "" where it holds none."""
    blank = placeholder_zeros_of(coefficients, unestimated)
    if not blank.any():
        return coefficients, ""
    terms = list(dict.fromkeys(coefficients.loc[blank, "term"]))
    table = coefficients.assign(coefficient=coefficients["coefficient"].mask(blank))
    return table, (" A blank coefficient marks a term that couldn't be estimated: on the "
                   f"{part} rows the fit read, it either never varies, or repeats what other "
                   "terms say. Read it as no estimate, not as 0. Blank here: "
                   f"{joined_as_list(terms)}.")


def _combination_artifacts(run_file: dict[str, object], target: str,
                           fits: ModelFits) -> list[ArtifactData]:
    """The pairs of columns a shallow tree splits on one below the other, as candidates for a
    combination, each marked where the Run file already combines them for `target`."""
    combined = [set(entry["columns"]) for entry in combinations_for(run_file, target)]
    rows = []
    for fit in fits.fits:
        for first, second in fit.split_pairs:
            rows.append({"model": fit.name, "first": first, "second": second,
                         "already_combined": {first, second} in combined})
    if not rows:
        return []
    return [_table_artifact(
            artifact_id_of("table:combination-candidates", target),
            f"Pairs of {target}'s Predictors a tree splits on together",
            pd.DataFrame(rows),
            "Each pair a shallow tree splits on one below the other: a candidate for a "
            "combination in the Run file's combinations. already_combined is True where the "
            f"Run file combines the pair for {target}.")]
