"""Model cards: the written record of each fitted model, so it can be read, checked and fitted
again after the run. `model_card_of` makes one model's card, an Artifact
`model-card:<target>-<model>-<predictors>` whose data is the card as JSON values: the copy the
Data packet holds, and the one a Report's section shows in plain words. It holds no data row.

Every card holds the Predictors in the model's order, each with its Lineage, its transform's
setting (such as a Box–Cox λ), the levels pooled into "Other" for the models and its fill; every
setting the Run file may set for its model, with its default beside it, the seed, the stated
sample of real Training rows, whether the Run file's `suite.only` chose it and the software
versions it was fitted on (`run_summary.software_versions`). A model that fits by iterating
also has `convergence`: how each of its fits ended, its iterations where the library counts
them, and its limit. Beyond that:

- **a closed-form model** (CLOSED_FORMS) holds its formula written out, its link function
  and every coefficient with its interval at the run's confidence level, with each category
  Predictor's first level, the one the constant holds, so it can be rebuilt by hand; log-OLS
  also holds its smearing factor;
- **the shallow tree** holds its rules (`suite_models.tree_rules_of`);
- **the approximate kernel SVM** for classes also gives the number of rows it used after
  class balancing and sampling, its kernel columns and each calibration fold's iterations;
- **a Bayesian network** holds each Node column's formula on its parents (`nodes`).

A time-to-event Target's cox fit has its own card (`cox_card_of`): its log hazard ratio's
formula, each coefficient with its interval and the Training mean its term is centred on, and
the reference Unit's share without the event at each horizon (a Unit at every centre,
`survival.reference_shares_of`), none past the last day followed; `cox_fit_of` rebuilds the
fit from it.

Every other card gives permutation importances on a stated Validation sample
(`understanding.permutation_importances_of`), or an empty table and why they weren't measured
(`importances["not_measured"]`, which a measured card lacks). There,
`importances["measured_earlier"]` says an earlier cycle of the search measured them all the
same. A fit the run refused or ruled out also has `not_saved`, since the run doesn't keep it for
prediction. Where its importances stand, `not_saved_reason` says why, and
`refused_by_neighbour_check` marks one k-nearest neighbours' own check refused.

A card made with what its model was fitted with (`FittedWith`) also holds the Clean dataset
(`dataset`), the weights (`weights`), the rows left out (`left_out`), the components'
loadings (`loadings`), each interaction (`interactions`) and rote feature (`features`: a
feature made by a fixed recipe, such as an encoding or quantile bins) the model reads with its
values fitted on Training, each search stage's choice (`choices`), the decision rule from the
stated costs (`decision`), its calibrated interval or set at each level (`conformal`), and the
design every model of its Target was fitted on (`design`: the recipes, top levels and
Predictor lists its rows are rebuilt from). From these alone, `design_of` rebuilds the model's
rows from the Clean dataset's columns, and `refit_of` fits the model again on them at its
recorded choices, never searching again: the one replay a saved model's prediction and the
paired difference between runs read.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace

import numpy as np
import pandas as pd

from . import (encodings, features, fit_numbers, group_features, interactions, locations,
               text_features)
from .artifacts import artifact_id_of, id_name_of, json_number_of
from .augmentation import Oversampling, training_fit_of
from .bayesian_network import NetworkFit
from .cache import exact_quantiles, stated_sample
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, PARTS, eligible_part_rows
from .missing_data import SearchFill
from .records import ArtifactData, Proposal, Sample
from .refusals import Refused, refuse
from .run_file import SETTINGS
from .run_summary import software_versions
from .reduction import NeighbourSpace
from .moves import CLASS_BALANCE_STAGE, flags_made_by
from .search import reads_reduced
from .split import unit_codes_for
from .suite_models import (BAYESIAN_NETWORK_ROW, KERNEL_COLUMN_FLOOR, KERNEL_SVM,
                           TRAINING, CoxCategory, CoxModel, CoxTerms, FittedModel, ModelRows,
                           _pooled_predictors_of, fit_with_warnings, fitting_rows_of,
                           log_ols_smearing_of, model_name_of, model_row, model_rows_of,
                           placeholder_zeros_of, predictions_of, settings_of,
                           straightened_rows_of, target_numbers_of, tree_rules_of)
from .suite_transforms import numbers_of, power_text_of
from .text import number_text
from .wording import count_of, joined_as_list
from .understanding import Importances, permutation_importances_of

# The prefix of a Model card's id.
CARD_PREFIX = "model-card"
# The most same-class neighbours a SMOTE row is drawn between, fewer where a class is smaller.
SMOTE_NEIGHBOURS = 5
# The most Training rows a straightened column's effect is averaged over.
EFFECT_ROWS = 1_000


@dataclass(frozen=True, kw_only=True)
class ClosedForm:
    """How a closed-form model's card writes its formula: `link`, what the formula's result
    is on the Target's scale ("identity" the value itself, "logit" the log-odds of a yes,
    "log" a log: of the Target's mean, or, for log-OLS, of the Target itself), and `left`, the
    formula's left side, "{target}" standing for the Target and "{yes}" for a yes/no Target's
    yes."""

    link: str
    left: str


# The models whose card holds their formula, by row.
CLOSED_FORMS = {
    "ols": ClosedForm(link="identity", left="{target}"),
    "quantile_median": ClosedForm(link="identity", left="the median of {target}"),
    "quantile_p90": ClosedForm(link="identity", left="the 90th percentile of {target}"),
    "logit": ClosedForm(link="logit", left="the log-odds of {target} being {yes}"),
    "poisson": ClosedForm(link="log", left="the log of the mean of {target}"),
    "negative_binomial_regression": ClosedForm(link="log",
                                               left="the log of the mean of {target}"),
    "gamma_regression": ClosedForm(link="log", left="the log of the mean of {target}"),
    "log_ols": ClosedForm(link="log", left="the log of {target}")}
# The model whose card holds its rules.
TREE_ROW = "shallow_tree"


@dataclass(frozen=True, kw_only=True)
class FittedWith:
    """What a model was fitted with beyond its rows, for its card: `dataset`, the Clean
    dataset's folder name; `design`, the record every model of the Target was fitted on
    (`design_record_of`); `choices`, the model's choice at each search stage, whose key
    `plain_fit` says it is the plain fit's rather than a searched candidate's; `decision`,
    its decision rule from the stated costs, or None; `conformal`, its calibrated interval or
    set at each level of each Grouping column, or None; `list_choice`, how the search's
    predictors stage chose its list, empty where the stage compared none; and
    `preparation_choice`, how it chose whether the model straightens its skewed columns, empty
    where it compared nothing."""

    dataset: str
    design: dict[str, object]
    choices: dict[str, object]
    decision: dict[str, object] | None = None
    conformal: dict[str, object] | None = None
    list_choice: str = ""
    preparation_choice: str = ""


def card_id_of(target: str, model: str = "", branch: str = "") -> str:
    """The id of `target`'s Model card of the fitted model `model`, such as "ols (full)":
    `model-card:<target>-ols-full`; without `model`, the prefix every card of `target` has. A
    model of another branch than the Target's first has that one's label, `branch`, before its
    own name: `model-card:<target>-branch-2-ols-full`."""
    return artifact_id_of(f"{CARD_PREFIX}:{id_name_of(target)}", branch, model)


def model_id_of(target: str, model: str, branch: str = "") -> str:
    """The one identifier of `target`'s fitted model `model`, such as "ols (full)":
    `<target>-ols-full`, its Model card's name in the Data packet, which the run log, the
    leaderboard and its Replay script give it too, with the label of its `branch` as
    `card_id_of` has it. Its card names its weights' files."""
    return card_id_of(target, model, branch).removeprefix(f"{CARD_PREFIX}:")


# Which Predictors a fit reads, or what it is for, by its list's name or its purpose, as its
# full name says it.
_READS_IN_WORDS = {
    "full": "every Predictor offered", "pruned": "the pruned list of Predictors",
    "with interactions": "every Predictor offered and the accepted interactions",
    fit_numbers.SEARCH: "{count} tried by the search",
    fit_numbers.LEARNING_CURVE: "{count} for a learning curve",
    fit_numbers.FEATURE_CHECK: "{count}, as the comparison to check each new feature",
    fit_numbers.INTERACTION_SCREEN: "{count} to look for interactions",
    fit_numbers.LIST_SCREEN: "{count} to choose a list of Predictors",
    fit_numbers.GRAPH_NODE: "{count} of the Causal graph"}


def full_name_of(model: str, target: str, listed: str, predictors: int,
                 settings: dict[str, object]) -> str:
    """The name in plain words of a fit of `model` for `target`, beside its number wherever a
    person reads: which Predictors it reads, or how many `predictors` and what it is for
    (`listed`, its list's name or a purpose of `fit_numbers`), and each of its `settings` that
    isn't the default."""
    # A fit on the columns of the first few Nodes is named by them: "first 2 Nodes".
    count = count_of(predictors, "Predictor")
    # Only the words here are a pattern: a list or a feature is named after the person's own
    # columns, whose names can hold braces.
    read = f"the {listed}"
    if listed in _READS_IN_WORDS:
        read = _READS_IN_WORDS[listed].format(count=count)
    feature = fit_numbers.checked_feature_of(listed)
    if feature is not None:
        read = f"{count} to check {feature}"
    if listed.startswith("searched "):
        read = f"the search's list {listed.removeprefix('searched ')}, of {count}"
    vetted = SETTINGS.get(model, {})
    changed = [vetted[name].shown_as(value) for name, value in settings.items()
               if name in vetted and value != vetted[name].default]
    name = f"{model_row(model).title} for {target} on {read}"
    if not predictors:
        name = f"{model_row(model).title} for {target}, which reads no Predictor"
        if listed != "full":
            name += f", fitted with the models on {read}"
    return f"{name} ({', '.join(changed)})" if changed else name


def full_name_of_fit(fit: FittedModel, target: str, settings: dict[str, object]) -> str:
    """`full_name_of` a model that has a Model card, `fit` at its `settings`."""
    return full_name_of(fit.row, target, fit.predictor_set, len(fit.predictors), settings)


def script_choices_of(card: dict[str, object]) -> dict[str, object]:
    """What the search chose for the model of `card` that decides whether, and how, a Replay
    script can make it: its class balance, the columns it straightens, and whether it reads
    interactions."""
    return {"class_balance": card.get("weights", {}).get("class_balance", "none"),
            "straightened": [entry["predictor"] for entry in card.get("straightened", [])],
            "reads_interactions": bool(card.get("interactions"))}


def design_record_of(profile: dict[str, object], setup: dict[str, object],
                     weights: str | None) -> dict[str, object]:
    """The record every model of a Target was fitted on, as its cards hold it, from explore's
    profile of the Target and the models step's `setup`: the Target's type, its Unit key and
    the Split's, each category's top levels, the weight column `weights` (or None), the
    Predictor lists, the Run file's settings and fills, each rote feature and interaction
    with its recipe, and the searched candidates' interactions, flags and lists."""
    search = setup.get("search", {})
    searched = bool(search.get("candidates"))
    return {"target_type": profile["target_type"], "unit_key": profile["unit_key"],
            "split_unit": profile.get("split_unit"), "top_levels": profile["top_levels"],
            "weights": weights, "predictor_sets": setup["predictor_sets"],
            "settings": setup["settings"], "fills": setup["fills"],
            "features": setup["features"], "interactions": setup.get("interactions", []),
            "interaction_names": setup.get("interaction_names", []),
            "search_interactions": search["interactions"] if searched else [],
            "flags": flags_made_by(search) if searched else [],
            "lists": search["lists"] if searched else {}}


def decisions_of(table: pd.DataFrame) -> dict[str, dict[str, object]]:
    """Each model's decision rule from the stated costs, by its name, as its card holds it,
    from the cost decision's table: the rule, its threshold or band, and any warning."""
    return {str(row["model"]): {
                "rule": row["rule"], "threshold": json_number_of(row["threshold"]),
                "threshold_low": json_number_of(row["threshold_low"]),
                "threshold_high": json_number_of(row["threshold_high"]),
                "warning": row["warning"]}
            for row in table.to_dict("records")}


def conformal_of(table: pd.DataFrame) -> dict[str, dict[str, object]]:
    """Each model's calibrated intervals or sets, by its name, as its card holds them, from
    the `table:prediction-intervals` table: the coverage asked for, and each level's row."""
    held = {}
    for model, rows in table.groupby("model", sort=False):
        levels = rows.drop(columns=["model", "target_coverage"]).to_dict("records")
        held[str(model)] = {
            "coverage": json_number_of(float(rows["target_coverage"].iloc[0])),
            "levels": [_json_record_of(level) for level in levels]}
    return held


def _json_record_of(record: dict[str, object]) -> dict[str, object]:
    """One row of a table as a card's JSON holds it: each yes/no and whole number as it is, a
    number as `json_number_of` writes it, and anything else as its text."""
    held = {}
    for name, value in record.items():
        if isinstance(value, float):
            held[name] = json_number_of(value)
        elif value is None or isinstance(value, bool | int):
            held[name] = value
        else:
            held[name] = str(value)
    return held

def model_card_of(fit: FittedModel, rows: ModelRows, *, chosen_by_only: bool = False,
                  lineage: dict[str, list[str]] | None = None,
                  transforms: dict[str, dict[str, object]] | None = None,
                  importances: Importances | None = None,
                  fitted_with: FittedWith | None = None,
                  network: NetworkFit | None = None,
                  refusal: str | None = None,
                  not_measured: str | None = None,
                  measured_earlier: bool = False,
                  refused_by_neighbour_check: bool = False) -> ArtifactData:
    """The Model card of `fit`, fitted on `rows`, as an Artifact whose data is its JSON copy.

    `chosen_by_only` says the Run file's `suite.only` chose the model. `lineage` gives each
    Predictor's Lineage, each step in words, back to its Raw data columns, and `transforms`
    the change each transformed Predictor's Decision kept (such as `{"transform": "box_cox",
    "lambda": 0.0}`), by the Predictor's name; a Predictor neither names has an empty Lineage
    and no transform. Pass `importances` when the same evidence also selects model curves,
    `fitted_with` for what `design_of` and `refit_of` read, and a Bayesian network's
    `network` for its Node formulas. A `refusal` says why this fit was refused or ruled out,
    so the run doesn't save it. `not_measured` says why a saved fit's permutation importance
    was left out; where both are given, the card gives the `refusal`. `measured_earlier` says
    an earlier cycle of the search measured it all the same, and `refused_by_neighbour_check`
    that the `refusal` is k-nearest neighbours' own check's. A fit that reads no Predictor has
    its own reason. With no reason and no `importances`, the card measures
    them."""
    if lineage is None:
        lineage = {}
    if transforms is None:
        transforms = {}
    settings = settings_of(rows, fit.row)
    card = _card_head_of(
        fit, target=rows.target, seed=rows.seed, level=rows.level,
        chosen_by_only=chosen_by_only,
        settings=[{"setting": name, "value": value, "default": SETTINGS[fit.row][name].default}
                  for name, value in settings.items()],
        predictors=[_predictor_json(
            name, lineage, transforms,
            pooled=rows.pooled.loc[rows.pooled["predictor"] == name, "level"].tolist(),
            fill=_fill_json(name, rows)) for name in fit.predictors])
    if rows.graph_version is not None:
        card["causal_graph"] = rows.graph_version
    if fitted_with is not None:
        card |= _fitted_with_json(fit, rows, fitted_with)
    card |= _straightened_json(fit, rows)
    if fit.row in CLOSED_FORMS:
        card |= _formula_json(fit, rows)
    elif fit.row == TREE_ROW:
        card["rules"] = tree_rules_of(fit, rows)
    else:
        card |= _fit_details_json(fit, settings)
    if network is not None:
        card["nodes"] = [_node_json(column, node) for column, node in network.fits.items()]
    if refusal is not None:
        card |= _not_saved_json(refusal, by_neighbour_check=refused_by_neighbour_check,
                                has_importances=importances is not None)
    not_measured = _reason_not_measured(fit, refusal, not_measured)
    if importances is None and not_measured is not None:
        card["importances"] = {"table": [], "not_measured": not_measured,
                               "measured_earlier": measured_earlier}
    else:
        card["importances"] = _importances_json(
            importances or permutation_importances_of(fit, rows))
    return ArtifactData(
        id=card_id_of(rows.target, fit.name), kind="test result",
        title=f"The Model card of {fit.name}, for {rows.target}",
        caption=("What the model is and how it was fitted, so it can be read, checked and "
                 "fitted again: its Predictors in order with their transforms, pooled levels "
                 "and fills, its settings beside their defaults, its seed and sample, its "
                 "features and each search stage's choice. The card gives permutation "
                 "importances or the reason they weren't measured. A formula or tree rules "
                 "are included where available. The card holds no data row."),
        n=fit.rows_used, data=card)


def _not_saved_json(refusal: str, *, by_neighbour_check: bool, has_importances: bool
                    ) -> dict[str, object]:
    """What the card of a fit the run didn't save holds: that it isn't saved, whether kNN's own
    check refused it, and its `refusal`, where the card has importances and so no place for the
    reason beside them."""
    held: dict[str, object] = {"not_saved": True}
    if by_neighbour_check:
        held["refused_by_neighbour_check"] = True
    if has_importances:
        held["not_saved_reason"] = refusal
    return held


def _reason_not_measured(fit: FittedModel, refusal: str | None, not_measured: str | None
                         ) -> str | None:
    """The reason a card gives in place of its importances: its `refusal`, that `fit` reads no
    Predictor, or the one given; None where it is to measure them."""
    if refusal is not None:
        return refusal
    if not fit.predictors:
        return ("This model reads no Predictor, so permutation importance has no Predictor to "
                "shuffle.")
    return not_measured


def _neighbour_space_json(space: NeighbourSpace) -> dict[str, object]:
    """What a kNN fit reads its rows through: its design's columns, the principal components
    kept in their place (None where the columns are read as they are), and the measures of the
    rows, None where they can't give one."""
    return {"design_columns": space.design_columns, "kept_components": space.kept_components,
            "intrinsic_dimension": json_number_of(space.intrinsic_dimension),
            "contrast": json_number_of(space.contrast),
            "reduced_contrast": json_number_of(space.reduced_contrast)}


def _fit_details_json(fit: FittedModel, settings: dict[str, int | float | str]
                      ) -> dict[str, object]:
    """What a model without a formula or rules records of its fit: for kNN, the space it reads
    its rows through; for the kernel SVM on classes, the rows and columns used and the
    iterations per fold; for any other, nothing."""
    evidence = {}
    if fit.neighbour_space is not None:
        evidence["neighbour_space"] = _neighbour_space_json(fit.neighbour_space)
    if fit.row != KERNEL_SVM or not fit.estimator.fold_iterations:
        return evidence
    columns = fit.estimator.kernel_columns
    evidence["kernel_rows"] = fit.estimator.kernel_rows
    evidence["kernel_columns"] = columns
    evidence["fold_iterations"] = list(fit.estimator.fold_iterations)
    if columns < settings["components"]:
        if columns < KERNEL_COLUMN_FLOOR:
            note = ("Each kernel column needs a different sampled row. The sample had "
                    f"only {count_of(columns, 'row')}.")
        else:
            note = ("To help the solver converge, the fit limits kernel columns to one per "
                    "four rows used to fit each calibration fold. The limit is at least "
                    f"{number_text(KERNEL_COLUMN_FLOOR)}.")
        evidence["kernel_column_note"] = note
    return evidence


def _fitted_with_json(fit: FittedModel, rows: ModelRows,
                      fitted_with: FittedWith) -> dict[str, object]:
    """The card's record of what `fit` was fitted with: its Clean dataset, weights, rows
    left out, loadings, interactions, rote features, choices, decision rule, calibrated
    intervals, the Target's design and, where the search compared lists, how it chose this
    model's."""
    design = fitted_with.design
    reads = set(fit.predictors)
    made = [item for item in [*design["features"], *design.get("flags", [])]
            if reads.intersection(item["names"])]
    loadings = {item["sources"][0]: item["parameters"]["loadings"] for item in made
                if item["kind"] == features.TFIDF and "loadings" in item["parameters"]}
    record = {
        "dataset": fitted_with.dataset,
        "weights": {"column": design["weights"],
                    "class_balance": fitted_with.choices.get(CLASS_BALANCE_STAGE, "none")},
        "left_out": {"column": rows.left_out_column,
                     "parts": rows.counts[["part", "rows", "left_out", "incomplete",
                                           "marked_left_out"]].to_dict("records")},
        "loadings": loadings or None,
        "interactions": _interactions_read(fit, design),
        "features": made, "choices": fitted_with.choices, "decision": fitted_with.decision,
        "conformal": fitted_with.conformal, "design": design}
    if fitted_with.list_choice:
        record["list_choice"] = fitted_with.list_choice
    if fitted_with.preparation_choice:
        record["preparation_choice"] = fitted_with.preparation_choice
    return record


def _interactions_read(fit: FittedModel, design: dict[str, object]) -> list[dict[str, object]]:
    """Each interaction `fit` reads, as its recipe (a Run file combination), with `made`, the
    Predictors it makes that the fit reads: the interaction itself, or one column per level
    for an interaction by a category's level ("<name>=<level>", and "<name>_other" for the
    levels past the most it names)."""
    read = []
    for item in [*design["interactions"], *design["search_interactions"]]:
        name = str(item["name"])
        made = [predictor for predictor in fit.predictors
                if predictor in (name, f"{name}_other") or predictor.startswith(f"{name}=")]
        if made:
            read.append(item | {"made": made})
    return read


def _straightened_json(fit: FittedModel, rows: ModelRows) -> dict[str, object]:
    """The card's `straightened`, for a `fit` that straightens any column, else nothing. It has
    an entry for each: its `power`, what that was `fitted_on` (the numbers the transform takes,
    the column's units, and how many Training values it read and passed over as no number), and
    how much the prediction changes on average (`effect`;
    by class where it gives each class a chance) between the column's lower and upper Training
    quartiles, `low` and `high`, in the column's own units, over the `sample` of at most
    EFFECT_ROWS Training rows it states, whose other Predictors stay as they are."""
    if not fit.straightened:
        return {}
    training = np.flatnonzero(rows.part == TRAINING)
    sample = stated_sample(len(training), EFFECT_ROWS, rows.seed)
    sampled = training[sample.rows]
    read = {name: rows.predictors[name][sampled] for name in fit.predictors}
    entries = []
    for name, power in fit.straightened.items():
        values = np.asarray(rows.predictors[name][training], dtype=np.float64)
        read_by_power = int(np.isfinite(values).sum())
        ends = exact_quantiles(values, [0.25, 0.75])
        predicted = []
        for end in ends:
            moved = replace(rows, predictors=read | {name: np.full(len(sampled), end)})
            predicted.append(predictions_of(fit, moved, np.arange(len(sampled))))
        change = np.mean(predicted[1] - predicted[0], axis=0)
        effect = (float(change) if change.ndim == 0 else
                  dict(zip(rows.classes, map(float, change), strict=True)))
        takes = "numbers above 0" if power["transform"] == "box_cox" else "any number"
        fitted_on = {"takes": takes, "units": "the column's own", "values": read_by_power,
                     "passed_over": len(values) - read_by_power}
        entries.append({"predictor": name, "power": power, "fitted_on": fitted_on,
                        "low": float(ends[0]), "high": float(ends[1]), "effect": effect,
                        "sample": _sample_json(sample)})
    return {"straightened": entries}


def _node_json(column: str, fit: FittedModel) -> dict[str, object]:
    """One Bayesian network Node column's entry, read from its fit alone: its parents, its
    model, its formula on them, on the scale its `link` names (None for a model without a
    formula), and each coefficient with its interval; one formula per class where the model
    has one for each."""
    node: dict[str, object] = {"column": column, "parents": list(fit.predictors),
                               "model": fit.row}
    table = fit.coefficients
    if table is None or table.empty:
        parents = ", ".join(fit.predictors) or "no parent"
        return node | {"formula": f"{column} from {parents}, by {model_row(fit.row).title}",
                       "link": None, "coefficients": []}
    classes = table.groupby("class", sort=False) if "class" in table else [("", table)]
    formulas = [f"{column} = {_right_side_of(terms)}" if not label
                else f"{column} ({label}) = {_right_side_of(terms)}"
                for label, terms in classes]
    link = CLOSED_FORMS[fit.row].link if fit.row in CLOSED_FORMS else None
    return node | {"formula": "; ".join(formulas), "link": link,
                   "coefficients": [{"term": str(row["term"]),
                                     "coefficient": json_number_of(row["coefficient"]),
                                     "interval_low": json_number_of(row.get("interval_low")),
                                     "interval_high": json_number_of(row.get("interval_high"))}
                                    for row in table.to_dict("records")]}


def _importances_json(importances: Importances) -> dict[str, object]:
    """The measured drops with intervals, and their findings as sentences."""
    table = []
    for row in importances.table.to_dict("records"):
        predictors = row["predictors"]
        table.append({"predictor": predictors[0] if len(predictors) == 1 else None,
                      "predictors": predictors, "importance": json_number_of(row["importance"]),
                      "interval_low": json_number_of(row["interval_low"]),
                      "interval_high": json_number_of(row["interval_high"])})
    return {"sample": _sample_json(importances.sample), "measure": importances.measure,
            "resamples": importances.resamples, "table": table,
            "sentences": importances.sentences}


def _sample_json(sample: Sample | None) -> dict[str, object] | None:
    """A stated sample as a card holds it, without its rows; None for every row."""
    if sample is None:
        return None
    return {"population": sample.population, "size": sample.size, "method": sample.method,
            "seed": sample.seed}


def _card_head_of(fit: FittedModel, *, target: str, seed: int, level: float,
                  chosen_by_only: bool, settings: list[dict[str, object]],
                  predictors: list[dict[str, object]]) -> dict[str, object]:
    """What every card holds first: its fit's number in the run and its full name
    (`full_name_of`), its older identifier (`model_id_of`), Target, model, list, seed,
    confidence level, sample, whether `suite.only` chose it, its `settings` beside their
    defaults, its Predictors in order (`_predictor_json`), the software versions it was fitted
    on, and for a model that fits by iterating how each of its fits ended
    (`suite_models.SolverStop`)."""
    head = {"number": fit.number,
            "full_name": full_name_of_fit(fit, target, {
                each["setting"]: each["value"] for each in settings}),
            "model_id": model_id_of(target, fit.name), "target": target, "model": fit.row,
            "predictor_set": fit.predictor_set,
            "seed": seed, "level": level, "sample": _sample_json(fit.sample),
            "chosen_by_only": chosen_by_only, "settings": settings, "predictors": predictors,
            "versions": dict(software_versions())}
    if fit.convergence:
        head["convergence"] = [asdict(stop) for stop in fit.convergence]
    return head


def _predictor_json(name: str, lineage: dict[str, list[str]],
                    transforms: dict[str, dict[str, object]], *, pooled: list[object],
                    fill: dict[str, object] | None) -> dict[str, object]:
    """One Predictor's entry: its name, Lineage, transform, levels `pooled` and `fill`."""
    return {"name": name, "lineage": list(lineage.get(name, [])),
            "transform": transforms.get(name), "pooled": [str(level) for level in pooled],
            "fill": fill}


def _fill_json(name: str, rows: ModelRows) -> dict[str, object] | None:
    """How `rows` fill the Predictor `name`'s missing values, or None for no fill."""
    for each in rows.fills:
        if each.column == name:
            value = each.value if isinstance(each.value, str) else json_number_of(each.value)
            return {"how": each.how, "value": value, "indicator": each.indicator}
    return None


def _formula_json(fit: FittedModel, rows: ModelRows) -> dict[str, object]:
    """A closed-form model's formula written out, its link, each coefficient with its
    interval and each category Predictor's first level, which has no term of its own; for
    log-OLS, its smearing factor too. `unestimated` lists the terms whose 0 stands for a
    coefficient the fit couldn't estimate, where there are any."""
    table = fit.coefficients
    unestimated = placeholder_zeros_of(table, fit.aliased_terms)
    # A straightened column's term is its power's result, so the formula still gives the
    # prediction by hand.
    if fit.straightened:
        table = table.assign(term=table["term"].replace(
            {name: f"({name} {power_text_of(power)})"
             for name, power in fit.straightened.items()}))
    coefficients = [{"term": str(row["term"]),
                     "coefficient": json_number_of(row["coefficient"]),
                     "interval_low": json_number_of(row["interval_low"]),
                     "interval_high": json_number_of(row["interval_high"])}
                    for row in table.to_dict("records")]
    yes = rows.classes[1] if len(rows.classes) > 1 else ""
    closed_form = CLOSED_FORMS[fit.row]
    left = closed_form.left.format(target=rows.target, yes=yes)
    formula: dict[str, object] = {
        "formula": f"{left} = {_right_side_of(table)}", "link": closed_form.link,
        "coefficients": coefficients,
        "first_levels": {name: str(rows.levels[name][0]) for name in fit.predictors
                         if name in rows.levels}}
    if fit.row == "log_ols":
        formula["smearing"] = log_ols_smearing_of(fit)
    if unestimated.any():
        formula["unestimated"] = list(dict.fromkeys(table.loc[unestimated, "term"].astype(str)))
    return formula


def _right_side_of(table: pd.DataFrame) -> str:
    """A coefficients table as the right side of its formula: the constant, then each term's
    coefficient times its term, "+" or "-" between them; a category's level as "[site =
    south]", which is 1 on its rows and 0 on the rest."""
    right_side = ""
    for row in table.assign(text=terms_text_of(table["term"])).to_dict("records"):
        coefficient = float(row["coefficient"])
        size = number_text(abs(coefficient), pastable=True)
        if row["term"] != "constant":
            size = f"{size} × {row['text']}"
        if not right_side:
            right_side = size if coefficient >= 0 else f"-{size}"
        else:
            right_side += f" + {size}" if coefficient >= 0 else f" - {size}"
    return right_side


def terms_text_of(terms: pd.Series) -> pd.Series:
    """A coefficients table's terms as the formula writes them: a category's level,
    "site=south", as "[site = south]", which is 1 on its rows and 0 on the rest; any other
    term as it is."""
    parts = terms.astype(str).str.partition("=")
    return parts[0].where(parts[1] == "", "[" + parts[0] + " = " + parts[2] + "]")

# --- cox's card, and its fit rebuilt from it --------------------------------------------------


def cox_card_of(fit: FittedModel, *, target: str, dataset: str, seed: int, level: float,
                chosen_by_only: bool, lineage: dict[str, list[str]],
                transforms: dict[str, dict[str, object]]) -> ArtifactData:
    """The Model card of a time-to-event Target's cox fit `fit` (its estimator a
    `suite_models.CoxModel`), fitted on the Training Units of the Clean dataset `dataset`, as
    an Artifact whose data is its JSON copy: what every card holds, then the log hazard
    ratio's formula, each term's coefficient (by its `predictor` and `level`, "" for a
    number) with its interval at confidence `level` and its centre (the Training mean it is
    centred on), each category's first level and the levels it keeps (`levels`, any other
    read as its `other`), and the reference Unit's share without the event at each horizon
    (`baseline`, a Unit at every centre, None past the last day a Training Unit was
    followed; not the Kaplan-Meier baseline model's), so a Unit's
    share is worked by hand as the reference Unit's share raised to e to the power of its
    log hazard ratio. `cox_fit_of` rebuilds the fit from it."""
    model = fit.estimator
    categories = model.terms.categories
    table = fit.coefficients
    card = _card_head_of(
        fit, target=target, seed=seed, level=level, chosen_by_only=chosen_by_only,
        settings=[],
        predictors=[_predictor_json(
            name, lineage, transforms,
            pooled=categories[name].pooled if name in categories else [], fill=None)
            for name in fit.predictors])
    card |= {
        "dataset": dataset, "training_units": fit.rows_used,
        "formula": f"the log hazard ratio of {target} = {_centred_right_side_of(table)}",
        "link": "log",
        "coefficients": [{"term": str(row["term"]), "predictor": str(row["predictor"]),
                          "level": str(row["level"]),
                          "coefficient": json_number_of(row["coefficient"]),
                          "interval_low": json_number_of(row["interval_low"]),
                          "interval_high": json_number_of(row["interval_high"]),
                          "centre": json_number_of(row["centre"])}
                         for row in table.to_dict("records")],
        "first_levels": {name: category.first for name, category in categories.items()},
        "levels": {name: {"kept": list(category.kept), "other": category.other}
                   for name, category in categories.items()},
        "baseline": [{"horizon": day, "share": json_number_of(share)}
                     for day, share in model.baseline.items()]}
    return ArtifactData(
        id=card_id_of(target, fit.name), kind="test result",
        title=f"The Model card of {fit.name}, for {target}",
        caption=("What the model is and how it was fitted, so it can be read, checked and "
                 "used again: its Predictors in order with their transforms and pooled "
                 "levels, its seed, its formula with each coefficient, its interval and the "
                 "Training mean its term is centred on, and the reference Unit's share "
                 "without the event at each horizon. The card holds no data row."),
        n=fit.rows_used, data=card)


def cox_terms_text_of(table: pd.DataFrame) -> pd.Series:
    """Each of cox's terms in `table` (its "predictor" and "level" columns) as its formula
    writes it: a number Predictor by its name, a category's level as "[region = south]",
    which is 1 on its rows and 0 on the rest."""
    predictors = table["predictor"].astype(str)
    levels = table["level"].astype(str)
    return predictors.where(levels == "", "[" + predictors + " = " + levels + "]")


def _centred_right_side_of(table: pd.DataFrame) -> str:
    """cox's coefficients as its formula's right side: each coefficient times its term less
    the term's centre, "+" or "-" between them (`cox_terms_text_of`)."""
    right_side = ""
    for row in table.assign(term=cox_terms_text_of(table)).to_dict("records"):
        coefficient = float(row["coefficient"])
        size = (f"{number_text(abs(coefficient), pastable=True)} × "
                f"({row['term']} - "
                f"{number_text(float(row['centre']), pastable=True)})")
        if not right_side:
            right_side = size if coefficient >= 0 else f"-{size}"
        else:
            right_side += f" + {size}" if coefficient >= 0 else f" - {size}"
    return right_side or "0"


def cox_fit_of(card: dict[str, object]) -> FittedModel:
    """The cox fit `card` (`cox_card_of`) records, rebuilt from its numbers alone: its terms,
    levels, centres, coefficients and reference Unit's shares, so it predicts as the saved
    fit."""
    names = [str(entry["name"]) for entry in card["predictors"]]
    levels = card["levels"]
    categories = {
        str(entry["name"]): CoxCategory(
            kept=list(levels[entry["name"]]["kept"]), pooled=list(entry["pooled"]),
            other=str(levels[entry["name"]]["other"]),
            first=str(card["first_levels"][entry["name"]]))
        for entry in card["predictors"] if entry["name"] in levels}
    table = pd.DataFrame(card["coefficients"]).astype(
        {"coefficient": float, "interval_low": float, "interval_high": float,
         "centre": float})
    terms = CoxTerms(names=names, categories=categories,
                     terms=[(str(entry["predictor"]), str(entry["level"]))
                            for entry in card["coefficients"]],
                     centres=table["centre"].to_numpy(dtype=float))
    model = CoxModel(terms=terms, coefficients=table["coefficient"].to_numpy(dtype=float),
                     baseline={int(entry["horizon"]): (
                         np.nan if entry["share"] is None else float(entry["share"]))
                               for entry in card["baseline"]})
    set_name = str(card["predictor_set"])
    return FittedModel(name=model_name_of(str(card["model"]), set_name), row=str(card["model"]),
                       predictor_set=set_name, predictors=names, sample=None,
                       rows_used=int(card["training_units"]),
                       estimator=model, coefficients=table)


# --- The design a card rebuilds, and its exact refit -----------------------------------------


def design_of(card: dict[str, object], columns: dict[str, pd.Series]) -> ModelRows:
    """The rows `card`'s model read, rebuilt from the Clean dataset's `columns`
    (`clean_dataset.open_clean_dataset`) by the card alone: its rote features made again from
    their recipes, each category read at its top levels, the rows of every Predictor list
    with their fills, the interactions fitted on Training again, and the searched lists.
    Each row's Unit, which the rote features fitted on Training by Unit (target encoding,
    TF-IDF) read, comes from the Split's Unit key."""
    if card["model"] == BAYESIAN_NETWORK_ROW:
        refuse("A Bayesian network's rows come from its Causal graph's Nodes, not one list of "
               "Predictors, so its card can't rebuild them. Open it with run.model, which "
               "fits it again from the run's Causal graph.")
    design = card["design"]
    columns, generated = _with_rote_features(card, dict(columns))
    for name, top in design["top_levels"].items():
        if name in columns:
            columns[name] = with_top_levels(columns[name], top["levels"], top["other"])
    columns, generated = _with_named_interactions(card, columns, generated)
    rows = _design_rows_of(card, columns, design["predictor_sets"], generated)
    searched = design["search_interactions"]
    added = with_interaction_columns(rows, columns, searched)
    if added.refusals:
        refuse(f"{len(added.refusals)} of the {len(searched)} interactions the search fitted "
               f"could not be fitted again. {' '.join(added.refusals)} Check that the Clean "
               f"dataset the Model card names, {card['dataset']}, is as the run left it.")
    # A card from before 0.7 has no flags.
    flagged = with_flags(added.rows, columns, design.get("flags", []))
    return replace(flagged, predictor_sets={**rows.predictor_sets, **design["lists"]})


def refit_of(card: dict[str, object], rows: ModelRows) -> FittedModel:
    """`card`'s model fitted again on `rows` (`design_of`) at the choices its card records,
    never searching again: a plain fit as the run fitted it, and a searched candidate on its
    list, at its settings and with its class balance, on every Training row, each column it
    straightened read through the power the card holds, and kNN's through its principal
    components where the search chose them."""
    model, set_name = str(card["model"]), str(card["predictor_set"])
    choices = card["choices"]
    if choices["plain_fit"]:
        return model_row(model).fit(rows, set_name)
    settings = {each["setting"]: each["value"] for each in card["settings"]}
    rows = replace(rows, reduce_neighbours=reads_reduced(choices))
    fit, warnings = fitted_on_list(
        rows, model, set_name, rows.predictor_sets[set_name],
        str(choices.get(CLASS_BALANCE_STAGE, "none")), settings,
        np.flatnonzero(rows.part == TRAINING),
        straightened={entry["predictor"]: entry["power"]
                      for entry in card.get("straightened", [])})
    if fit is None:
        refuse(" ".join([f"{model_row(model).title} could not be fitted again from its "
                         "Model card.", *warnings]))
    return fit


def _with_rote_features(card: dict[str, object], columns: dict[str, pd.Series]
                        ) -> tuple[dict[str, pd.Series], frozenset[str]]:
    """`columns` with each rote feature of `card`'s design made again from its recipe, and
    the names of the columns made."""
    recipes = feature_recipes_of(card["design"])
    if recipes:
        context = _design_context(card, columns)
        for feature in recipes:
            columns.update(replay_rote_feature(context, feature))
    return columns, frozenset().union(*(feature.names for feature in recipes))


def _with_named_interactions(card: dict[str, object], columns: dict[str, pd.Series],
                             generated: frozenset[str]
                             ) -> tuple[dict[str, pd.Series], frozenset[str]]:
    """`columns` with each interaction the Run file names fitted again on the Training rows
    of the Predictor lists that don't read one, and `generated` with their names; refused
    where one can't be rebuilt."""
    design = card["design"]
    named = design["interactions"]
    if not named:
        return columns, generated
    names = set(design["interaction_names"])
    without = {name: listed for name, listed in design["predictor_sets"].items()
               if names.isdisjoint(listed)}
    rows = _design_rows_of(card, columns, without, generated)
    replayed, warnings = interaction_columns_of(columns, rows, named)
    rebuilt = {}
    for _, made in replayed:
        rebuilt.update(made)
    if not names <= set(rebuilt):
        refuse(" ".join(["The fitted interactions could not be rebuilt.", *warnings]))
    return columns | rebuilt, generated | names

def _design_rows_of(card: dict[str, object], columns: dict[str, pd.Series],
                    sets: dict[str, list[str]], generated: frozenset[str]) -> ModelRows:
    """The rows of the Predictor lists `sets` from `columns`, at the card's seed, level,
    settings and fills, with the Split's rows left out and its weights where they are."""
    design = card["design"]
    unpooled = frozenset().union(*(feature["names"] for feature in design["features"]
                                   if feature["kind"] == "quantile bins"))
    missing = sorted({card["target"]}.union(*sets.values()).difference(columns))
    if missing:
        refuse(f"The Clean dataset holds no column {missing[0]!r}, which the model reads. "
               f"Check that the Clean dataset the Model card names, {card['dataset']}, is as "
               "the run left it, with the columns its Derived sets added.")
    return model_rows_of(
        columns, str(card["target"]), str(design["target_type"]), sets,
        unit_key=design["unit_key"], seed=int(card["seed"]), level=float(card["level"]),
        left_out=LEFT_OUT_COLUMN if LEFT_OUT_COLUMN in columns else None,
        weights=design["weights"], settings=design["settings"], fills=design["fills"],
        generated=generated, unpooled=unpooled)


def _design_context(card: dict[str, object], columns: dict[str, pd.Series]) -> RoteInputs:
    """What the rote features are made again from: the columns, the Training and eligible
    rows (the Split's, less those it left out) and each row's Unit."""
    design = card["design"]
    part = columns[PART_COLUMN]
    eligible = part.notna().to_numpy()
    if LEFT_OUT_COLUMN in columns:
        eligible = eligible & ~columns[LEFT_OUT_COLUMN].isin([True]).to_numpy()
    training = eligible & (part == PARTS[TRAINING]).to_numpy()
    units = unit_codes_for(columns, design["split_unit"], len(training))
    return RoteInputs(columns=columns,
                      profile={"target": card["target"], "target_type": design["target_type"]},
                      training=training, eligible=eligible, units=units)


def interaction_columns_of(columns: dict[str, pd.Series], rows: ModelRows,
                           named: list[dict[str, object]]
                           ) -> tuple[list[tuple[dict[str, object], dict[str, pd.Series]]],
                                      list[str]]:
    """Each saved interaction of `named` (Run file combinations) fitted again on the Training
    rows `rows` read, as the models step fitted it, with its columns by name, in order; and a
    warning for each skipped, which can no longer be fitted. A missing value the models read
    filled is read filled here too."""
    added: dict[str, pd.Series] = {}
    made = []
    warnings = []
    for item in named:
        try:
            series = _interaction_series_of(columns | added, rows, item)
        except Refused as failure:
            warnings.append(f"The interaction {item['name']!r} was skipped. {failure}")
            continue
        added |= series
        made.append((item, series))
    return made, warnings


def _interaction_series_of(columns: dict[str, pd.Series], rows: ModelRows,
                           item: dict[str, object]) -> dict[str, pd.Series]:
    """The saved interaction `item`'s columns by name, fitted on the Training rows `rows`
    read; refused, with the reason alone, where it can't be fitted."""
    columns = _filled_columns_of(rows, columns, item)
    training = eligible_part_rows(columns, PARTS[TRAINING]) & np.isfinite(rows.values)
    target = np.where(training, rows.values, np.nan)
    parameters = item.get("parameters", {})
    change = {"name": item["name"], "operation": item["operation"], **parameters}
    proposal = Proposal(id=parameters.get("decision_id") or f"combination:{item['name']}",
                        step="models", columns=item["columns"], change=change,
                        evidence=item["notes"])
    values = interactions.replay_interaction_of(
        columns, proposal, change, training_rows=training, target=target,
        units=interactions.interaction_units_of(len(target), rows.units), model_rows=rows)
    if not values:
        refuse("It no longer meets its Training conditions.")
    return {output: pd.Series(column, index=columns[rows.target].index, name=output)
            for output, column in values.items()}


@dataclass(frozen=True, kw_only=True)
class RowsWithInteractions:
    """`rows` with each interaction of `items` added as a generated Predictor, `made` naming
    each one's columns, in order; and `refusals`, a sentence for each that can't join the rows
    the plain fit was fitted on, with why."""

    rows: ModelRows
    items: list[dict[str, object]]
    made: list[list[str]]
    refusals: list[str]


def with_interaction_columns(rows: ModelRows, columns: dict[str, pd.Series],
                             items: list[dict[str, object]]) -> RowsWithInteractions:
    """`rows` with each interaction of `items` (Run file combinations that Validation kept)
    fitted on Training and added (a term repeating others is left out of a fit, not refused).
    A category keeps each level its test read."""
    predictors, levels = dict(rows.predictors), dict(rows.levels)
    made = []
    kept = []
    refusals = []
    for item in items:
        try:
            values, item_levels = _interaction_predictors_of(rows, columns, item)
        except Refused as failure:
            refusals.append(f"The {item['operation']} interaction between "
                            f"{joined_as_list(item['columns'])} could not be added to the "
                            f"models. {failure}")
            continue
        predictors |= values
        levels |= item_levels
        made.append(list(values))
        kept.append(item)
    return RowsWithInteractions(
        rows=replace(rows, predictors=predictors, levels=levels,
                     generated=rows.generated.union(*made)),
        items=kept, made=made, refusals=refusals)


def with_flags(rows: ModelRows, columns: dict[str, pd.Series],
               flags: list[dict[str, object]]) -> ModelRows:
    """`rows` with each of the search's `flags` (`moves.flags_made_by`) added as a generated
    Predictor, made from `columns`, where a missing value is still missing: so a row whose value
    was filled is never said to be zero or above a cut. A set of flags is a category that keeps
    every level a Training row holds."""
    made, levels = {}, {}
    for item in flags:
        (name,), sources, fitted = item["names"], item["sources"], item["parameters"]
        values = {source: numbers_of(columns[source]) for source in sources}
        if item["kind"] != features.FLAGS_TOGETHER:
            made[name] = features.flag_read_of(values[sources[0]], fitted.get("threshold"))
            continue
        cells = pd.Series(features.flag_cells_of(sources, values, fitted["cuts"]))
        codes, its_levels, _ = _pooled_predictors_of(
            {name: cells}, [name], rows.part == TRAINING, frozenset({name}), keep_missing=True)
        made |= codes
        levels |= its_levels
    return replace(rows, predictors=rows.predictors | made, levels=rows.levels | levels,
                   generated=rows.generated.union(made))


def _filled_columns_of(rows: ModelRows, columns: dict[str, pd.Series],
                       item: dict[str, object]) -> dict[str, pd.Series]:
    """`columns` with each column the interaction `item` is made from filled as `rows`'
    models read it."""
    fills = [fill for fill in rows.fills if fill.column in item["columns"]]
    training = int((rows.part == TRAINING).sum())
    return SearchFill(fills=fills, training_rows=training,
                      training_population=training).apply(columns).columns


def _interaction_predictors_of(rows: ModelRows, columns: dict[str, pd.Series],
                               item: dict[str, object]
                               ) -> tuple[dict[str, np.ndarray], dict[str, list[str]]]:
    """The interaction `item`'s Predictors as the models of `rows` read them, and the levels
    of those that are categories: each level it was fitted with that a Training row holds.
    Refused where it can't be fitted, or misses a value on a row the models read."""
    made_columns = _interaction_series_of(columns, rows, item)
    values, levels, _ = _pooled_predictors_of(
        made_columns, list(made_columns), rows.part == TRAINING, frozenset(made_columns),
        keep_missing=True)
    read_rows = rows.part >= 0
    absent = np.zeros(int(read_rows.sum()), dtype=bool)
    for name, column in values.items():
        absent |= (column[read_rows] < 0 if name in levels
                   else ~np.isfinite(column[read_rows]))
    if absent.any():
        refuse(f"It has no value on {number_text(int(absent.sum()))} of the "
               f"{count_of(len(absent), 'row')} the models read.")
    return values, levels


def fitted_on_list(rows: ModelRows, model: str, set_name: str, listed: list[str], method: str,
                   settings: dict[str, object], training: np.ndarray, *,
                   straightened: dict[str, dict[str, object]] | None = None,
                   purpose: str | None = None) -> tuple[FittedModel | None, list[str]]:
    """`model` fitted on the Predictors `listed`, named `set_name`, at `settings`, with class
    balance `method`, on the Training rows at `training`; None, with the reason, where it
    can't be. Its n counts the real Training rows alone. Each number Predictor `straightened`
    names is read through its power first, before any row is added to balance the classes.
    `purpose` is `suite_models.fit_with_warnings`'s."""
    if straightened:
        rows = straightened_rows_of(rows, straightened)
    rows = replace(rows, predictor_sets={**rows.predictor_sets, set_name: listed},
                   settings={**rows.settings, model: dict(settings)})
    fitting, warning = _class_balanced_rows(rows, listed, method, training)
    if fitting is None:
        return None, [f"{model_row(model).title} with {method.replace('_', ' ')} wasn't "
                      f"fitted: {warning}"]
    fit, warnings = fit_with_warnings(model_row(model), fitting, set_name, purpose=purpose)
    if fit is not None and method != "none":
        # The rows added to the fit are never counted: its n is the real Training rows'.
        real = fitting_rows_of(rows, training)
        fit = replace(fit, rows_used=min(fit.rows_used, len(training)),
                      sample=None if fit.sample is None else real.sample)
        fit_numbers.record_rows(fit.number, fit.rows_used, fit.sample)
    if fit is not None and straightened:
        fit = replace(fit, straightened=straightened)
    return fit, warnings


def _class_balanced_rows(rows: ModelRows, listed: list[str], method: str,
                         training: np.ndarray) -> tuple[ModelRows | None, str]:
    """The rows a fit with class balance `method` reads: the Training rows at `training`, and
    for oversampling the rows it adds (`augmentation.training_fit_of`), SMOTE's categories, on
    a list that holds any, each voted by the neighbours (SMOTE-NC); None, with the reason,
    where the method can't run on these rows."""
    if method == "none":
        return fitting_rows_of(rows, training), ""
    target = rows.values[training]
    categorical = [place for place, name in enumerate(listed) if name in rows.levels]
    if method == "smote" and categorical:
        method = "smote_nc"
    neighbours = None
    if method != "random_oversampling":
        smallest = int(np.unique(target, return_counts=True)[1].min())
        neighbours = min(SMOTE_NEIGHBOURS, smallest - 1)
    matrix = np.column_stack([rows.predictors[name][training].astype(float) for name in listed])
    made = training_fit_of(matrix, target, seed=rows.seed, method=method,
                           categorical=categorical,
                           oversampling=Oversampling(ratio=1.0, neighbours=neighbours,
                                                     category_ties="random"))
    if made.warning:
        return None, made.warning
    added = made.synthetic
    synthetic = {name: made.predictors[added, place] for place, name in enumerate(listed)}
    return fitting_rows_of(rows, training, synthetic=synthetic,
                           target=made.target[added]), ""


# --- Rote features made again from their recipes ----------------------------------------------


@dataclass(frozen=True, kw_only=True)
class RoteFeature:
    """A fitted catalog feature, with the original columns and the names models read."""

    kind: str
    sources: tuple[str, ...]
    names: tuple[str, ...]
    parameters: dict[str, object]

    def saved(self) -> dict[str, object]:
        """The stored recipe, sharing the parameter payload until it is written."""
        return {"kind": self.kind, "sources": self.sources, "names": self.names,
                "parameters": self.parameters}


def feature_recipes_of(record: dict[str, object]) -> list[RoteFeature]:
    """The rote features `record` saves under "features": the models step's setup, a
    card's design (`design_record_of`), or an older run's models profile, which may save
    none."""
    return [RoteFeature(kind=item["kind"], sources=tuple(item["sources"]),
                        names=tuple(item["names"]), parameters=item["parameters"])
            for item in record.get("features", [])]


@dataclass(frozen=True, kw_only=True)
class RoteInputs:
    """Row-aligned source columns and masks shared by catalog feature fits."""

    columns: dict[str, pd.Series]
    profile: dict[str, object]
    training: np.ndarray
    eligible: np.ndarray
    units: np.ndarray | None
    bin_units: np.ndarray | pd.arrays.IntegerArray | None = None


def replay_rote_feature(context: RoteInputs, feature: RoteFeature) -> dict[str, pd.Series]:
    """Make one saved feature on these rows."""
    if feature.kind == "group aggregates":
        return _replay_group_aggregates(context, feature)
    if feature.kind == "lags and rolling windows":
        return _replay_history(context, feature)
    if feature.kind == "target encoding":
        return _replay_target_encoding(context, feature)
    if feature.kind == features.TFIDF:
        return _tfidf_columns(context, feature)
    return pointwise_feature_columns(context.columns, feature)


def pointwise_feature_columns(columns: dict[str, pd.Series], feature: RoteFeature,
                              fit: text_features.TfidfFit | None = None
                              ) -> dict[str, pd.Series]:
    """Use saved Training parameters to make a feature on independent new rows: a TF-IDF
    feature's scores are read from `fit`, its components fitted again (`replay_fits_of`)."""
    source = columns[feature.sources[0]]
    kind = feature.kind
    if kind in ("frequency encoding", "group count"):
        counts = feature.parameters["training_counts"]
        values = _replay_level_counts(source, counts, missing=kind == "frequency encoding")
    elif kind == "ordered codes":
        values = encodings.ordered_codes_of(source)
    elif kind == "threshold indicators":
        values = encodings.threshold_indicator_of(source, feature.parameters["threshold"])
    elif kind == "length":
        values = encodings.identifier_length_of(source)
    elif kind == "prefix":
        prefix = encodings.identifier_prefix_of(source, feature.parameters["length"])
        values = pd.Categorical(prefix)
    elif kind == "target encoding":
        return _target_mapping_columns(source, feature)
    elif kind in features.TEXT_PARTS:
        parts = text_features.basic_features_of(source.astype(object))
        values = parts[kind.replace(" ", "_")].to_numpy()
    elif kind in (features.BAG_OF_WORDS, features.TFIDF):
        return _word_columns(columns, feature, fit)
    elif kind in _LOCATION_REPLAYS:
        return _location_columns(columns, feature)
    else:
        return _replay_catalog_feature(columns, feature)
    return _single_feature_series(feature.names[0], values)


# Each location feature's replay: from its placed rows' coordinates, in its sources' order,
# and its saved settings, its columns' values and, for a category, its levels.
_Replayed = tuple[list[np.ndarray], list[str] | None]


def _replay_distance_between(places: list[np.ndarray], settings: dict[str, object]
                             ) -> _Replayed:
    """The distance in km between the row's two locations."""
    return [locations.haversine_km(*places)], None


def _replay_grid_cell(places: list[np.ndarray], settings: dict[str, object]) -> _Replayed:
    """The row's grid cell, a category of the cells these rows fall in."""
    cells = locations.grid_cells(*places)
    return [cells], sorted(set(cells))


def _replay_location_clusters(places: list[np.ndarray], settings: dict[str, object]
                              ) -> _Replayed:
    """The row's nearest saved cluster centre, a category of every centre."""
    clusters = locations.LocationClusters(centres=np.asarray(settings["centres"]))
    return ([clusters.assign(*places).astype(str)],
            [str(number) for number in range(len(clusters.centres))])


def _replay_nearest_site(places: list[np.ndarray], settings: dict[str, object]) -> _Replayed:
    """The row's nearest saved site, a category of every site, and its distance in km."""
    nearest = _nearest_saved_sites(places, settings, radius_km=None)
    return [nearest.site, nearest.distance_km], _sites_of(settings)["name"].tolist()


def _replay_sites_within(places: list[np.ndarray], settings: dict[str, object]) -> _Replayed:
    """How many saved sites lie within the saved radius of the row."""
    return [_nearest_saved_sites(places, settings, settings["radius_km"]).within_radius], None


def _nearest_saved_sites(places: list[np.ndarray], settings: dict[str, object],
                         radius_km: float | None) -> locations.NearestSites:
    """The rows' nearest sites among those the settings saved; none where no row is placed."""
    if len(places[0]) == 0:
        return locations.NearestSites(site=np.array([], dtype=object),
                                      distance_km=np.array([]), within_radius=np.array([]))
    return locations.nearest_sites(*places, _sites_of(settings), radius_km)


_LOCATION_REPLAYS = {
    features.DISTANCE_BETWEEN: _replay_distance_between,
    features.NEAREST_SITE: _replay_nearest_site,
    features.SITES_WITHIN: _replay_sites_within,
    features.GRID_CELL: _replay_grid_cell,
    features.LOCATION_CLUSTERS: _replay_location_clusters,
}


def _location_columns(columns: dict[str, pd.Series], feature: RoteFeature
                      ) -> dict[str, pd.Series]:
    """Replay a saved location feature on these rows from each row's own place and the
    feature's saved settings; a row missing a coordinate gets a missing value."""
    coordinates = [columns[name].to_numpy(dtype=np.float64) for name in feature.sources]
    present = np.logical_and.reduce([np.isfinite(values) for values in coordinates])
    replay = _LOCATION_REPLAYS[feature.kind]
    values_by_column, levels = replay([values[present] for values in coordinates],
                                      feature.parameters)
    return {name: _placed_values_filled_in(name, values, present, levels)
            for name, values in zip(feature.names, values_by_column, strict=True)}


def _placed_values_filled_in(name: str, values: np.ndarray, present: np.ndarray,
                             levels: list[str] | None) -> pd.Series:
    """A replayed column on every row: the placed rows' `values`, missing on the rest."""
    if values.dtype.kind in "fiu":
        filled = np.full(len(present), np.nan)
        filled[present] = values
        return pd.Series(filled, name=name, copy=False)
    codes = np.full(len(present), -1, dtype=np.int64)
    codes[present] = pd.Index(levels).get_indexer(values)
    return pd.Series(pd.Categorical.from_codes(codes, levels), name=name)


def _sites_of(settings: dict[str, object]) -> pd.DataFrame:
    """The sites a feature's settings saved, as `locations.read_sites` reads them."""
    return pd.DataFrame(settings["sites"], columns=locations.SITE_COLUMNS)


def _replay_catalog_feature(columns: dict[str, pd.Series], feature: RoteFeature
                            ) -> dict[str, pd.Series]:
    """Replay one fitted date or numeric feature as its model columns."""
    fitted = features.FittedFeature(name=feature.kind, columns=feature.sources,
                                    parameters=feature.parameters)
    arrays = {name: columns[name].to_numpy() for name in feature.sources}
    if "source_fill" in feature.parameters:
        source = feature.sources[0]
        values = arrays[source]
        missing = np.isnan(values)
        if missing.any():
            arrays[source] = np.where(missing, feature.parameters["source_fill"], values)
    values = features.apply_feature(fitted, arrays)
    if feature.kind == "quantile bins":
        levels = [str(index) for index in range(len(feature.parameters["edges"]) - 1)]
        codes = np.where(np.isfinite(values), values, -1).astype(np.int64)
        values = pd.Categorical.from_codes(codes, levels, ordered=True)
    if feature.kind == "splines":
        return {name: pd.Series(values[:, index].copy(), name=name)
                for index, name in enumerate(feature.names)}
    return _single_feature_series(feature.names[0], values)


def _single_feature_series(name: str, values: pd.Series | pd.Categorical | np.ndarray
                           ) -> dict[str, pd.Series]:
    """A model-ready column, with numeric features represented as float arrays."""
    if not isinstance(values, pd.Categorical):
        values = np.asarray(values, dtype=float)
    return {name: pd.Series(values, name=name, copy=False)}


def _replay_level_counts(
        values: pd.Series, counts: dict[str, object] | list[dict[str, object]], *,
        missing: bool) -> np.ndarray:
    """Map saved Training counts to rows, with zero for a level Training never saw."""
    fitted, missing_count = _decode_level_payload(counts, "rows")
    if not missing:
        missing_count = np.nan
    return _level_values_from(values, fitted, fallback=0, missing=missing_count)


def _decode_level_payload(payload: dict[str, object] | list[dict[str, object]], value_key: str
                          ) -> tuple[pd.Series, float | None]:
    """Read parallel vectors or the older list of level records."""
    if isinstance(payload, list):
        table = pd.DataFrame(payload, columns=["level", value_key])
        missing = table["level"].isna()
        missing_value = None if not missing.any() else table.loc[missing, value_key].iloc[0]
        return table.loc[~missing].set_index("level")[value_key], missing_value
    levels = pd.Index(payload["levels"])
    missing_value = payload["missing"]
    if missing_value is None and payload.get("has_missing"):
        missing_value = np.nan
    return pd.Series(payload["values"], index=levels, dtype=float), missing_value


def _level_values_from(values: pd.Series, fitted: pd.Series, *,
                       fallback: float | None, missing: float | None) -> np.ndarray:
    """Read a saved numeric value per level, including values for missing and unseen levels."""
    if isinstance(values.dtype, pd.CategoricalDtype):
        codes, levels = values.cat.codes.to_numpy(), values.cat.categories
    else:
        codes, levels = pd.factorize(values)
    mapped = fitted.reindex(levels, fill_value=fallback)
    if missing is None:
        missing = fallback if fallback is not None else np.nan
    mapped = mapped.to_numpy(dtype=float)
    return np.append(mapped, missing)[codes]


def _replay_history(context: RoteInputs, feature: RoteFeature) -> dict[str, pd.Series]:
    """Replay a saved history calculation on the row-aligned Clean dataset."""
    value, unit, date = feature.sources
    frame = pd.DataFrame({name: context.columns[name] for name in feature.sources}, copy=False)
    cuts = [pd.Timestamp(day) for day in feature.parameters["cuts"]]
    observed = group_features.lagged_features(frame, unit=unit, date=date, values=[value],
                                              eligible_rows=context.eligible, cuts=cuts)
    return {name: observed[name] for name in feature.names}


def _replay_group_aggregates(context: RoteInputs, feature: RoteFeature
                             ) -> dict[str, pd.Series]:
    """Replay numeric summaries against this Clean dataset's observed Training values."""
    value, group = feature.sources
    frame = pd.DataFrame({name: context.columns[name] for name in feature.sources}, copy=False)
    fills = {}
    if "source_fill" in feature.parameters:
        fills[value] = feature.parameters["source_fill"]
    observed = group_features.group_aggregates(
        frame, group=group, values=[value], training_rows=context.training,
        include_proposed=True, application_fills=fills)
    return {name: observed[name] for name in feature.names}


def target_signal(numbers: np.ndarray, code: int | None) -> np.ndarray:
    """Use the numeric Target, or a separate yes/no signal for one Target class."""
    if code is None:
        return numbers
    return np.where(np.isfinite(numbers), numbers == code, np.nan)


def _replay_target_encoding(context: RoteInputs, feature: RoteFeature
                            ) -> dict[str, pd.Series]:
    """Recreate each row's Unit-excluded encoding on its original Clean dataset."""
    if context.units is None:
        refuse("Replaying target encoding needs the original Split Units. Export the "
               "Clean dataset again in Prepare to save them.")
    target = context.profile["target"]
    kind = context.profile["target_type"]
    numbers, _ = target_numbers_of(context.columns[target], kind)
    eligible = context.training & np.isfinite(numbers)
    source = context.columns[feature.sources[0]]
    seen_unit = np.isin(context.units, np.unique(context.units[eligible]))
    positions = np.flatnonzero(seen_unit)
    values = _target_mapping_columns(source, feature)
    for name, mapping in zip(feature.names, feature.parameters["mapping"], strict=True):
        signal = target_signal(numbers, mapping["class_code"])
        if positions.size:
            values[name].iloc[positions] = encodings.target_encoding_of(
                source.iloc[positions], signal[positions], eligible[positions],
                units=context.units[positions])
    return values


def _target_mapping_columns(source: pd.Series, feature: RoteFeature) -> dict[str, pd.Series]:
    """Each Target signal's saved mean by level and fallback on new Units."""
    values = {}
    for name, mapping in zip(feature.names, feature.parameters["mapping"], strict=True):
        payload = mapping["level_values"] if "level_values" in mapping else mapping["levels"]
        levels, missing = _decode_level_payload(payload, "value")
        fallback = mapping["unseen level fallback"]
        encoded = _level_values_from(source, levels, fallback=fallback, missing=missing)
        values[name] = pd.Series(encoded, name=name, copy=False)
    return values


def text_units(context: RoteInputs) -> np.ndarray:
    """Each row's Split Unit, or each row a Unit of its own where the Split saved none."""
    if context.units is None:
        return np.arange(len(context.training))
    return context.units


def _bag_of_words_columns(source: pd.Series, feature: RoteFeature) -> dict[str, pd.Series]:
    """Replay a saved bag of words: a 0 or 1 column for each of its terms."""
    settings = feature.parameters
    bag = text_features.BagOfWords(terms=tuple(settings["terms"]), pairs=settings["pairs"],
                                   stop_words=tuple(settings["stop_words"]),
                                   sample_rows=settings["sample_rows"])
    made = bag.transform(source.astype(object))
    return {name: pd.Series(made[term].to_numpy(dtype=float), name=name, copy=False)
            for name, term in zip(feature.names, bag.terms, strict=True)}


def tfidf_fit_of(context: RoteInputs, feature: RoteFeature) -> text_features.TfidfFit:
    """The TF-IDF fit of the feature's text on its Training sample. The sample and the
    reduction are seeded, so fitting again replays the same components."""
    name = feature.sources[0]
    return text_features.fit_tfidf(
        context.columns[name].astype(object), text_units(context),
        np.flatnonzero(context.training), stop_words=tuple(feature.parameters["stop_words"]))


def tfidf_scores_of(columns: dict[str, pd.Series], feature: RoteFeature,
                    fit: text_features.TfidfFit) -> dict[str, pd.Series]:
    """Each row of `columns`' score on each TF-IDF component, as the feature's columns."""
    name = feature.sources[0]
    text = columns[name]
    scores = fit.transform({name: text.astype(object)}, np.arange(len(text)))
    return {column: pd.Series(scores[component].to_numpy(), name=column, copy=False)
            for column, component in zip(feature.names, fit.components, strict=True)}


def _word_columns(columns: dict[str, pd.Series], feature: RoteFeature,
                  fit: text_features.TfidfFit | None) -> dict[str, pd.Series]:
    """A bag of words from its saved vocabulary, or TF-IDF scores from its refitted `fit`."""
    if feature.kind == features.TFIDF:
        return tfidf_scores_of(columns, feature, fit)
    return _bag_of_words_columns(columns[feature.sources[0]], feature)


def _tfidf_columns(context: RoteInputs, feature: RoteFeature) -> dict[str, pd.Series]:
    """Replay saved TF-IDF components by fitting them again on the same Training sample."""
    return tfidf_scores_of(context.columns, feature, tfidf_fit_of(context, feature))


def replay_fits_of(card: dict[str, object], open_columns: Callable[[], dict[str, pd.Series]],
                   recipes: list[RoteFeature]
                   ) -> list[tuple[RoteFeature, text_features.TfidfFit | None]]:
    """Each feature of `recipes` with what its columns on new rows are read from besides its
    saved parameters: a TF-IDF feature's components fitted again, as the run fitted them, on
    the Training rows of the columns `open_columns` opens, those `card`'s model was offered,
    since the components are fitted on Training and the sample and reduction are seeded;
    `None` for every other kind. They are opened only for a TF-IDF feature."""
    if not any(feature.kind == features.TFIDF for feature in recipes):
        return [(feature, None) for feature in recipes]
    context = _design_context(card, open_columns())
    return [(feature, tfidf_fit_of(context, feature) if feature.kind == features.TFIDF
             else None) for feature in recipes]


# --- A category read at its top levels --------------------------------------------------------


def with_top_levels(series: pd.Series, levels: list[str], other: str) -> pd.Series:
    """`series`, a category, with every level but `levels` read as one level, `other`."""
    old_levels = [str(level) for level in series.dtype.categories]
    new_levels = [level for level in old_levels if level in levels] + [other]
    position = {level: number for number, level in enumerate(new_levels)}
    mapping = np.array([position.get(level, len(new_levels) - 1) for level in old_levels],
                       dtype=np.int64)
    codes = np.asarray(series.array.codes)
    new_codes = np.full(len(codes), -1, dtype=np.int64)
    present = codes >= 0
    new_codes[present] = mapping[codes[present]]
    return pd.Series(pd.Categorical.from_codes(new_codes, new_levels), name=series.name)
