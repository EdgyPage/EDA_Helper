"""The recipes explore leaves in its Data packet: for each model a Replay script can make
again, one JSON file of the model's steps in order, with the scores the run published and the
versions it ran on. A recipe holds no row of the data. `replay_script` says what a recipe
holds, and builds the script from it.

A recipe is made from the run log alone (`recipe_from_log`): the rows that made the model hold
every value it needs, the Toolbox's own numbers among them. One the log doesn't hold is a fault
in the log, and is refused by name. So the log can't differ from what a script does.

Every kind of model explore fits can have one (`_FITS`), of any Target type, where it reads
Predictors taken straight from the Raw data or made from them by the features in
`_FEATURE_STEPS`. Where a model reads anything else, `reason_without_script_of` says what, and
it gets no recipe: a script that skipped a step would score another model.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .artifacts import artifact_id_of
from .augmentation import OVERSAMPLING
from .clean_dataset import PARTS
from .model_cards import script_choices_of
from .page import escaped_text
from .paths import CLEANING_FOLDER, PACKET_FOLDER
from .records import LogRow, StepInputs
from .refusals import refuse
from .replay_script import MODELS_READ, RECIPE_VERSION, write_script
from .report import ReportLinks, guide_link
from .run_log import follow_model
from .run_log.actions import about_the_log
from .run_log.log import standing_rows
from .steps_explore import MODELS_PROFILE, PROFILE
from .suite_models import BAYESIAN_NETWORK_ROW, EXPLANATORY_ROWS, KERNEL_SVM, NUMBER_TYPES
from .wording import count_of, joined_as_list

# In the Data packet: the folder of the recipes and their scripts, and the file that says how
# to run one.
REPLAY_FOLDER = "replay"
README_FILE = "README.md"
GUIDE_ENTRY = "replay-script"
# The column types a script can clean. The others, such as free text, no model reads as they
# are.
_CLEANED_TYPES = ("numeric", "integer", "date", "timestamp", "boolean", "categorical",
                  "ordinal", "identifier")
# What each class balance a script can't repeat did to the fit.
_WEIGHTED_CLASSES = {
    "balanced": "its Training rows were weighted so that each class counts alike",
    "rare_class_sample": ("it was fitted on every row of the rare classes and a weighted "
                          "sample of the others")}
# What the Report, its Model cards and the README say of a model with no script, before why.
_NONE_YET = "has no Replay script yet, because"
# The most Replay scripts the Report and the packet's README name one by one.
_MOST_NAMED = 3


def _date_part_parameters_of(feature: dict[str, object]) -> dict[str, object]:
    """The parameters of a part of a date."""
    return {"part": feature["kind"]}


def _no_parameters_of(feature: dict[str, object]) -> dict[str, object]:
    """None: the step works out all it needs from the data."""
    return {}


def _threshold_parameters_of(feature: dict[str, object]) -> dict[str, object]:
    """The level a threshold indicator is cut at, which the run chose."""
    return {"level": feature["settings"]["threshold"]}


def _bins_parameters_of(feature: dict[str, object]) -> dict[str, object]:
    """How many bins, whose edges the script works out again."""
    return {"bins": feature["settings"]["bins"]}


# Each kind of feature a script can make: its step's function, and what gives its parameters.
_FEATURE_STEPS: dict[str, tuple[str, Callable[[dict[str, object]], dict[str, object]]]] = {
    "month": ("add_date_part", _date_part_parameters_of),
    "quarter": ("add_date_part", _date_part_parameters_of),
    "week of year": ("add_date_part", _date_part_parameters_of),
    "weekend": ("add_date_part", _date_part_parameters_of),
    "frequency encoding": ("add_level_counts", _no_parameters_of),
    "ordered codes": ("add_ordered_codes", _no_parameters_of),
    "threshold indicators": ("add_threshold", _threshold_parameters_of),
    "quantile bins": ("add_quantile_bins", _bins_parameters_of),
}


@dataclass(frozen=True, kw_only=True)
class ReplayedModel:
    """What a recipe is made from, each part the `parameters` of its row of the run log: the
    model's `fitted`, its Target's `target_read` and the `constants` its fits used; of its Clean
    dataset, `dataset_used` and, by name, the `columns` the models read; the `features` explore
    made for it, each with its `name`, by name; how many `levels_kept` of a category, by name;
    the software `versions`; and the `scores` published of it."""

    name: str
    target: str
    dataset: str
    fitted: dict[str, object]
    target_read: dict[str, object]
    dataset_used: dict[str, object]
    constants: dict[str, object] = field(default_factory=dict)
    versions: dict[str, str] = field(default_factory=dict)
    columns: dict[str, dict[str, object]] = field(default_factory=dict)
    features: dict[str, dict[str, object]] = field(default_factory=dict)
    levels_kept: dict[str, dict[str, object]] = field(default_factory=dict)
    scores: list[dict[str, object]] = field(default_factory=list)

    @property
    def row(self) -> str:
        """The models table's row that fits it: its own, or, for a Bayesian network, that of its
        regression of the Target on the graph's columns."""
        if self.is_network:
            return EXPLANATORY_ROWS[self.target_read["target_type"]]
        return self.fitted["row"]

    @property
    def is_network(self) -> bool:
        """Whether it is a Bayesian network, which reads the graph's columns as they are."""
        return self.fitted["row"] == BAYESIAN_NETWORK_ROW

    @property
    def follow_up(self) -> dict[str, str]:
        """A time to event's columns, by what each says; none for any other Target."""
        columns = self.target_read["time_to_event"]
        return {} if columns is None else columns

    def predictors(self) -> list[str]:
        """Every Predictor it reads, in order."""
        return self.fitted["predictors"]

    def settings(self) -> dict[str, object]:
        """Each of its settings, by name."""
        return self.fitted["settings"]

    def features_read(self) -> dict[str, dict[str, object]]:
        """Each feature explore made that it reads, by name, in the order it reads them."""
        if self.is_network:
            return {}
        return {name: self.features[name] for name in self.predictors()
                if name in self.features}

    def made_predictors(self) -> list[str]:
        """Its Predictors that explore made."""
        made = self.features_read()
        return [name for name in self.predictors() if name in made]

    def columns_read(self) -> list[str]:
        """Each column of the Clean dataset the script reads: the Target's, the Unit key, and
        the Predictors and what the features are made from."""
        names = dict.fromkeys(self.follow_up.values())
        if not names:
            names[self.target] = None
        if self.target_read["unit_key"] is not None:
            names[self.target_read["unit_key"]] = None
        made = self.features_read()
        names |= dict.fromkeys(name for name in self.predictors() if name not in made)
        for feature in made.values():
            names |= dict.fromkeys(feature["sources"])
        return list(names)

    def column(self, name: str) -> dict[str, object]:
        """What the log says of the column `name`, refused where it says nothing."""
        if name not in self.columns:
            _refuse_short_log(self.name, f"how its column {name} is read or made")
        return self.columns[name]

    def raw_column_of(self, name: str) -> str:
        """The column of the Raw data `name` is read from: itself, or the date it is the day of
        the week of."""
        dates = self.column(name)["sources"]
        return dates[0] if dates else name

    def raw_columns(self) -> list[str]:
        """Each column the script reads from the Raw data."""
        return list(dict.fromkeys(self.raw_column_of(name) for name in self.columns_read()))


def _refuse_short_log(model: str, what: str) -> None:
    """Refuse a recipe of `model` whose run log doesn't say `what`."""
    refuse(f"The run log doesn't say {what}, so the recipe of {model} can't be made from it. "
           "Restore the run's Data packet, or make a new run.")


def replayed_model_of(rows: list[LogRow], model: str) -> ReplayedModel:
    """What the run log's `rows` hold of the model `model`, by its identifier."""
    followed = follow_model(rows, model)
    fitted = _one_row(followed, "model_fitted", model)
    target_read = _one_row(followed, "target_read", model)
    # A run can read several datasets. The Target's row names the one its models read.
    datasets = [row for row in followed if row.dataset == target_read.dataset]
    constants = _one_row(followed, "constants_used", model).parameters
    by_column: dict[str, dict[str, dict[str, object]]] = {
        "column_read": {}, "feature_made": {}, "levels_kept": {}}
    for row in followed:
        if row.action in by_column:
            by_column[row.action][row.column] = row.parameters
    # A models step that ran again can log its scores after the Confirmation part's.
    scored = {row.parameters["part"]: row.parameters["scores"]
              for row in followed if row.action == "model_scored"}
    scores = []
    for part in PARTS:
        scores += scored.get(part, [])
    return ReplayedModel(
        name=model, target=fitted.target, dataset=target_read.dataset,
        fitted=fitted.parameters, target_read=target_read.parameters,
        dataset_used=_one_row(datasets, "dataset_used", model).parameters,
        constants=constants["constants"], versions=constants["versions"],
        columns=by_column["column_read"], features=by_column["feature_made"],
        levels_kept=by_column["levels_kept"], scores=scores)


def _one_row(rows: list[LogRow], action: str, model: str) -> LogRow:
    """The row of `action` in `rows`, which made `model`, refused where there is none."""
    found = [row for row in rows if row.action == action]
    if not found:
        _refuse_short_log(model, f'anything of the action "{action}"')
    return found[-1]


def reason_without_script_of(model: ReplayedModel) -> str | None:
    """Why `model` can't have a Replay script yet, as the end of a sentence, or None where it
    can."""
    reason = _reason_in_the_fit_of(model)
    if reason is not None:
        return reason
    for name, feature in model.features_read().items():
        if feature["kind"] not in _FEATURE_STEPS or feature["fills_its_source"]:
            return f"it reads the feature {name}, which a script can't make yet"
    for name in model.columns_read():
        change = _change_no_script_makes(model, name)
        if change is not None:
            return f"it needs {name}, which a script can't make yet: {change}"
    return None


def reason_in_the_card_of(card: dict[str, object]) -> str | None:
    """`reason_without_script_of`, as far as the Model `card` alone gives one."""
    return _reason_in_the_choices_of(**script_choices_of(card))


def _reason_in_the_choices_of(*, reads_interactions: bool, class_balance: str) -> str | None:
    """`reason_without_script_of`, from what the search chose."""
    if reads_interactions:
        return "it reads interactions"
    if class_balance in ("none", *OVERSAMPLING):
        return None
    how = _WEIGHTED_CLASSES.get(class_balance, "the search balanced its classes")
    return f"{how} (the class balance {class_balance!r}), which a script can't do yet"


def _reason_in_the_fit_of(model: ReplayedModel) -> str | None:
    """`reason_without_script_of`, from how the data were cleaned and the model fitted."""
    scripts = model.dataset_used["cleaning_scripts"]
    if scripts:
        return ("its Raw data went through a Cleaning script "
                f"({CLEANING_FOLDER}/{joined_as_list(scripts)})")
    reason = _reason_in_the_choices_of(
        reads_interactions=model.fitted["reads_interactions"],
        class_balance=model.fitted["class_balance"])
    if reason is not None:
        return reason
    if model.row not in _FITS:
        return f"a script can't fit {model.row} yet"
    if model.fitted["filled"] and not model.is_network:
        return f"missing numbers were filled ({joined_as_list(model.fitted['filled'])})"
    if not model.scores:
        return "the run gives it no score to check"
    return None


def _change_no_script_makes(model: ReplayedModel, name: str) -> str | None:
    """What was done to the column `name` that a script can't do yet, as the Lineage words it,
    or None where a script can make it: read from the Raw data as its type and no more, or the
    day of the week of one that is."""
    # The network reads each category whole, where the other models read its top levels.
    kept = model.levels_kept.get(name)
    if kept and not model.is_network:
        levels = count_of(kept["levels"], "most common level")
        return f'it was read with its {levels} and the rest as "{kept["other"]}"'
    raw = model.column(model.raw_column_of(name))
    if raw["changes"]:
        return "; ".join(change.removesuffix(".") for change in raw["changes"])
    kind = raw["type"].get("type")
    if kind is not None and kind not in _CLEANED_TYPES:
        return f"its type is {kind}"
    if kind is None or not (raw["is_in_dataset"] and model.column(name)["is_in_dataset"]):
        return (f"{model.dataset} doesn't hold it, so it was made or read from another dataset "
                "after prepare")
    return None


# --- The steps --------------------------------------------------------------------------------


def _step(function: str, **parameters: object) -> dict[str, object]:
    """One step of a recipe."""
    return {"function": function, "parameters": parameters}


def _sample_of(model: ReplayedModel) -> dict[str, object]:
    """The stated sample a fit that can't stream reads."""
    return {"sample_rows": model.constants["sample_rows"], "seed": model.constants["seed"]}


def _line_steps_builder(function: str, **parameters: object
                        ) -> Callable[[ReplayedModel], list[dict[str, object]]]:
    """What gives the steps of a line fitted on every Training row by `function`."""
    def steps_of(model: ReplayedModel) -> list[dict[str, object]]:
        return [_step(function, **parameters, predictors=model.predictors(),
                      made_predictors=model.made_predictors()),
                _step("predict_on_line")]

    return steps_of


def _huber_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """Robust regression's steps."""
    return [_step("fit_huber_line", predictors=model.predictors(),
                  made_predictors=model.made_predictors(), **_sample_of(model)),
            _step("predict_on_line")]


def _quantile_steps_builder(quantile: float
                            ) -> Callable[[ReplayedModel], list[dict[str, object]]]:
    """What gives the steps of quantile regression at `quantile`."""
    def steps_of(model: ReplayedModel) -> list[dict[str, object]]:
        sample = _sample_of(model)
        sample["sample_rows"] = min(sample["sample_rows"],
                                    model.constants["quantile_sample_rows"])
        return [_step("fit_quantile_line", quantile=quantile, predictors=model.predictors(),
                      made_predictors=model.made_predictors(), **sample),
                _step("predict_on_line")]

    return steps_of


def _class_line_steps_builder(name: str
                              ) -> Callable[[ReplayedModel], list[dict[str, object]]]:
    """What gives the steps of a Logit of several classes, `fit_<name>` and `predict_<name>`."""
    def steps_of(model: ReplayedModel) -> list[dict[str, object]]:
        return [_step(f"fit_{name}", predictors=model.predictors(),
                      made_predictors=model.made_predictors(), **_sample_of(model)),
                _step(f"predict_{name}")]

    return steps_of


def _baseline_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The baseline's steps, which read no Predictor."""
    if model.follow_up:
        return [_step("predict_same_risk")]
    return [_step("fit_constant"), _step("predict_constant")]


def _elastic_net_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """Elastic net's steps."""
    chosen = model.settings()
    return [_step("fit_by_elastic_net", predictors=model.predictors(),
                  l1_ratio=chosen["l1_ratio"], folds=model.constants["elastic_net_folds"],
                  by_unit=model.target_read["unit_key"] is not None, most_rows=chosen["rows"],
                  seed=model.constants["seed"]),
            _step("predict_from_design")]


def _linear_svr_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The linear SVR's steps."""
    chosen = model.settings()
    return [_step("fit_by_linear_svr", predictors=model.predictors(), miss_weight=chosen["C"],
                  epsilon=chosen["epsilon"], **_sample_of(model)),
            _step("predict_from_design")]


def _linear_svm_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The linear SVM's steps."""
    return [_step("fit_by_linear_svm", predictors=model.predictors(),
                  miss_weight=model.settings()["C"], **_sample_of(model)),
            _step("predict_from_design")]


def _naive_bayes_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """Naive Bayes's steps, which read every Training row."""
    return [_step("fit_by_naive_bayes", predictors=model.predictors()),
            _step("predict_from_design")]


def _bell_curve_steps_builder(function: str
                              ) -> Callable[[ReplayedModel], list[dict[str, object]]]:
    """What gives the steps of LDA or QDA, fitted by `function`."""
    def steps_of(model: ReplayedModel) -> list[dict[str, object]]:
        return [_step(function, predictors=model.predictors(), **_sample_of(model)),
                _step("predict_from_design")]

    return steps_of


def _kernel_svm_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The approximate kernel SVM's steps. The card gives how many kernel columns the fit made
    where the rows allowed fewer than the setting asks for."""
    chosen, constants = model.settings(), model.constants
    is_number = model.target_read["target_type"] in NUMBER_TYPES
    columns = model.fitted["kernel_columns"]
    if columns is None:
        columns = chosen["components"]
    return [_step("fit_by_kernel_svm", predictors=model.predictors(), columns=columns,
                  gamma=chosen["gamma"],
                  miss_weight=constants["svr_c"] if is_number else constants["svm_c"],
                  epsilon=constants["svr_epsilon"], most_rows=chosen["rows"],
                  seed=constants["seed"]),
            _step("predict_from_kernel")]


def _nearest_rows_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """kNN's steps, on the principal components where the fit read those."""
    chosen = model.settings()
    function, predict = "fit_by_nearest_rows", "predict_from_nearest_rows"
    if model.fitted["reads_components"]:
        function, predict = "fit_by_nearest_rows_on_components", "predict_from_components"
    return [_step(function, predictors=model.predictors(), neighbours=chosen["neighbours"],
                  most_rows=chosen["rows"], seed=model.constants["seed"],
                  working_bytes=model.constants["nearest_bytes"]),
            _step(predict)]


def _tree_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The shallow tree's steps."""
    return [_step("fit_by_one_tree", predictors=model.predictors(),
                  depth=model.settings()["depth"],
                  leaf_rows=model.constants["tree_leaf_rows"],
                  leaf_share=model.constants["tree_leaf_share"], **_sample_of(model)),
            _step("predict_from_trees")]


def _boosting_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """Gradient boosting's steps."""
    chosen = model.settings()
    return [_step("fit_by_boosting", predictors=model.predictors(), trees=chosen["iterations"],
                  leaves=chosen["leaves"], learning_rate=chosen["learning_rate"],
                  leaf_rows=chosen["min_leaf_rows"], **_sample_of(model)),
            _step("predict_from_trees")]


def _forest_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The random forest's steps."""
    chosen = model.settings()
    return [_step("fit_by_forest", predictors=model.predictors(), trees=chosen["trees"],
                  leaves=chosen["leaves"], rows_per_tree=chosen["rows_per_tree"],
                  **_sample_of(model)),
            _step("predict_from_trees")]


def _cox_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """Cox's steps."""
    types = {name: model.column(name)["read_as"] for name in model.predictors()}
    return [_step("fit_hazards", predictors=model.predictors(), types=types),
            _step("predict_risk")]


# Each row of the models table a script can fit: what gives its steps, from the fit to the
# predictions. A Bayesian network takes those of its Target's own regression.
_FITS: dict[str, Callable[[ReplayedModel], list[dict[str, object]]]] = {
    "baseline": _baseline_steps_of,
    "ols": _line_steps_builder("fit_least_squares"),
    "log_ols": _line_steps_builder("fit_least_squares_of_log"),
    "logit": _line_steps_builder("fit_generalized_line", family="Logit"),
    "poisson": _line_steps_builder("fit_generalized_line", family="Poisson"),
    "gamma_regression": _line_steps_builder("fit_generalized_line", family="Gamma"),
    "negative_binomial_regression": _line_steps_builder("fit_generalized_line",
                                                        family="negative binomial"),
    "robust_regression": _huber_steps_of,
    "quantile_median": _quantile_steps_builder(0.5),
    "quantile_p90": _quantile_steps_builder(0.9),
    "multinomial_logit": _class_line_steps_builder("line_per_class"),
    "ordered_logit": _class_line_steps_builder("ordered_line"),
    "elastic_net": _elastic_net_steps_of,
    "linear_svr": _linear_svr_steps_of,
    "linear_svm": _linear_svm_steps_of,
    "naive_bayes": _naive_bayes_steps_of,
    "lda": _bell_curve_steps_builder("fit_by_lda"),
    "qda": _bell_curve_steps_builder("fit_by_qda"),
    KERNEL_SVM: _kernel_svm_steps_of,
    "knn": _nearest_rows_steps_of,
    "shallow_tree": _tree_steps_of,
    "gradient_boosting": _boosting_steps_of,
    "random_forest": _forest_steps_of,
    "cox": _cox_steps_of,
}


def _fit_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps of `model` from the fit to the predictions. A Bayesian network's say why they
    are those of one regression."""
    steps = _FITS[model.row](model)
    if model.is_network:
        graph = model.fitted["causal_graph"]
        steps[0]["note"] = (
            f"This is the Bayesian network of the graph you drew or accepted ({graph}). It "
            "fits each column of the graph by a regression of its own, on the columns of the "
            "Nodes with an arrow into that column's Node. Predicting the Target takes only the "
            "Target's own regression, so this script fits that one alone, and its Predictors "
            "come from that graph, not from the lists the run's other models read.")
    return steps


def recipe_from_log(rows: list[LogRow], model: str) -> dict[str, object]:
    """The recipe of the model `model`, by its identifier, from the run log's `rows` alone."""
    return recipe_of(replayed_model_of(rows, model))


def recipe_of(model: ReplayedModel) -> dict[str, object]:
    """The recipe of `model`, one `reason_without_script_of` finds nothing against."""
    constants = model.constants
    scoring = {"seed": constants["seed"], "resamples": constants["resamples"],
               "interval_ends": constants["interval_ends"]}
    if model.follow_up:
        scored = _step("score_follow_up", **scoring)
    else:
        function = "score_classes"
        if model.target_read["target_type"] in NUMBER_TYPES:
            function = "score_number_target"
        parts = list(dict.fromkeys(score["part"] for score in model.scores))
        scored = _step(function, parts=parts, **scoring)
    return {"version": RECIPE_VERSION, "model": model.name,
            "steps": [*_data_steps_of(model), *_fit_steps_of(model), scored],
            "published": model.scores, "versions": model.versions}


def _data_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps of `model` from the Raw data to the rows it is fitted on."""
    used, target = model.dataset_used, model.target
    steps = [
        _step("read_split", sources=list(used["sources"]),
              clean_dataset=model.dataset if used["is_one_of_several"] else None,
              left_out=used["has_left_out"], weighted=used["has_weights"],
              read_by=rows_mark_of(target, model.fitted["row"]),
              baseline_read_by=rows_mark_of(target)),
        _step("read_columns", sources=used["sources"], clean_dataset=model.dataset,
              columns={name: model.column(name)["type"] for name in model.raw_columns()})]
    for name in model.columns_read():
        for date in model.column(name)["sources"]:
            steps.append(_step("add_day_of_week", name=name, source=date))
    # No feature is made from another, so those of one function can follow each other.
    functions = list(dict.fromkeys(function for function, _ in _FEATURE_STEPS.values()))
    features = model.features_read()
    unpooled = []
    for name in sorted(features, key=lambda name: functions.index(
            _FEATURE_STEPS[features[name]["kind"]][0])):
        function, parameters_of = _FEATURE_STEPS[features[name]["kind"]]
        steps.append(_step(function, name=name, source=features[name]["sources"][0],
                           **parameters_of(features[name])))
        if features[name]["kind"] == "quantile bins":
            unpooled.append(name)
    return [*steps, *_row_steps_of(model, unpooled)]


def _row_steps_of(model: ReplayedModel, unpooled: list[str]) -> list[dict[str, object]]:
    """The steps that make the rows `model` is fitted on from its columns, those in `unpooled`
    keeping every level."""
    unit, predictors = model.target_read["unit_key"], model.predictors()
    if model.follow_up:
        types = {name: model.column(name)["read_as"] for name in predictors}
        return [_step("follow_units", time_to_event=model.follow_up, unit=unit,
                      predictors=predictors, types=types)]
    # The models pool a category's levels another way once explore has made any Predictor.
    has_made = not model.is_network and model.fitted["run_made_predictors"]
    steps = [_step("prepare_rows", target=model.target,
                   target_type=model.target_read["target_type"], unit=unit,
                   predictors=predictors, unpooled=unpooled, features=has_made)]
    if model.fitted["class_balance"] != "none":
        constants = model.constants
        steps.append(_step("balance_classes", predictors=predictors,
                           method=model.fitted["class_balance"],
                           neighbours=constants["smote_neighbours"], seed=constants["seed"],
                           working_bytes=constants["balance_bytes"]))
    return steps


def _write_replay_files(packet: Path, models: dict[str, ReplayedModel], about_log: str = ""
                        ) -> dict[str, str]:
    """Write to `packet` the recipe and the two files of the Replay script of each of
    `models`, by name, that can have one, and a README that says what the run log is
    (`about_log`), how to run the scripts and why each of the other models has none. Return
    those reasons."""
    folder = packet / REPLAY_FOLDER
    reasons = {}
    scripts = []
    for name, model in models.items():
        reason = reason_without_script_of(model)
        if reason is not None:
            reasons[name] = reason
            continue
        folder.mkdir(exist_ok=True)
        recipe = folder / f"{name}.json"
        recipe.write_text(json.dumps(recipe_of(model), ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")
        script, _ = write_script(recipe)
        scripts.append(script)
    (packet / README_FILE).write_text(
        _readme_of([script.name for script in scripts], reasons, about_log),
        encoding="utf-8", newline="\n")
    return reasons


# The packet's README: how it opens; how to run a script, but for the commands, which
# `_readme_of` fills in; and what comes before the models that have none.
_README_OPENING = """# This Data packet

It holds the data behind each result of the Report. `trace.json` lists each file and the step
that made it.
"""
_README_SCRIPTS = """
## Check a model with its Replay script

A Replay script makes one model and its scores again from the Raw data, and compares the scores
with the ones the Report gives. It takes as given what the run chose (the Split, how to read
each column, the list of Predictors and every setting), and works out again the cleaned values,
the Predictors made from them, the fit, the predictions and the scores.

It doesn't need EDA Helper. The Toolbox hasn't run it. A script's name gives the Target, the
model and its set of Predictors: "full" is every Predictor explore offered the models, and
"searched" a list and settings the search chose. The number after "searched" tells a model's
searched lists apart.

1. Open a terminal in this folder, with Python 3.12 or newer, numpy, pandas, SciPy, scikit-learn
   and statsmodels installed. `requirements.txt` lists the versions the run used. The script
   also runs on others, and names each one it needs that differs.
2. Run the script. It is two files: the script, which has every step in order, and the file it
   takes its functions from, whose name ends in `_functions.py`. Keep the two together. If
   Python says "No module named" and a name that ends in `_functions`, that file isn't beside
   the script: copy it there from the run's own packet.

{commands}
{others}
   If you copied this folder out of its Study, add the Study's folder at the end, in quotes,
   such as `python {folder}/{first} "C:/work/my study"`.
3. Read the last line. "matches" alone means that every score is within 1 part in 1,000,000 of
   the published one, on the same Raw data and the same versions of Python and the packages it
   needs. "Not reproduced" means that the script had nothing to work from, and the line says
   what is missing. Otherwise the line says what differs. The table above it gives each score
   both ways. In the functions file, the function that works a score out says what it is:
   `number_scores_of`, `follow_up_scores_of` for the time until an event, or for classes
   `class_scores_of` and `every_class_scores_of`. A model of the time until an
   event has no Confirmation score, and its script says so.

The script writes the same result to a `-result.json` file beside itself. It never changes your
data. If a Raw data file isn't found, it starts from the Study's Clean dataset and says so.
Python also makes a `__pycache__` folder there. Delete it before you share this folder, since it
can hold the name of the folder you ran the script in.

The `.json` file of the script's name is its recipe: the list of steps both files were built
from.
"""
_README_WAITING = """
## Models with no Replay script yet

A Replay script makes a model and its scores again without EDA Helper. These models have none:

"""


def _readme_of(scripts: list[str], reasons: dict[str, str], about_log: str) -> str:
    """The packet's README: what the run log is (`about_log`), what each of `scripts` does and
    how to run it, and why each model in `reasons` has none."""
    text = _README_OPENING + about_log
    if scripts:
        text += _readme_scripts_of(scripts)
    if reasons:
        lines = [f"- `{name}` {_NONE_YET} {reason}.\n" for name, reason in reasons.items()]
        text += _README_WAITING + "".join(lines)
    return text


def _readme_scripts_of(scripts: list[str]) -> str:
    """The README's section on running each of `scripts`."""
    commands = "\n".join(f"       python {REPLAY_FOLDER}/{script}"
                         for script in scripts[:_MOST_NAMED])
    others = ""
    if len(scripts) > _MOST_NAMED:
        others = (f"\n   The `{REPLAY_FOLDER}` folder holds {len(scripts)} scripts, one for "
                  "each model. Run any of them the same way.\n")
    return _README_SCRIPTS.format(commands=commands, others=others, folder=REPLAY_FOLDER,
                                  first=scripts[0])


def no_script_text_of(card: dict[str, object]) -> str:
    """What the Report says beside the Model `card` of a model that has no Replay script for a
    reason the card gives, or no text."""
    reason = reason_in_the_card_of(card)
    return "" if reason is None else f"This model {_NONE_YET} {reason}."


def _replay_html(models: dict[str, ReplayedModel], reasons: dict[str, str],
                older_datasets: list[str], links: ReportLinks) -> str:
    """The Report's paragraph on Replay scripts: which of `models` have one, why each in
    `reasons` has none, and what to do about `older_datasets`, prepared before a script could
    be written."""
    if not (models or older_datasets):
        return ""
    sentences = ["A Replay script makes a model and its scores again without EDA Helper, and "
                 "compares them with this Report's."]
    ready = [name for name in models if name not in reasons]
    if ready:
        named = [f"{PACKET_FOLDER}/{REPLAY_FOLDER}/{name}.py" for name in ready]
        if len(ready) <= _MOST_NAMED:
            held = f"{joined_as_list(ready)}: {joined_as_list(named)}"
        else:
            held = f"each of {len(ready)} models, named after its model, such as {named[0]}"
        sentences.append(f"The Data packet has one for {held}. The packet's {README_FILE} says "
                         "how to run one. Each is two files: the script, which is the one to "
                         "read, and the functions it calls. The Toolbox hasn't run any.")
    sentences += [f"{name} {_NONE_YET} {reason}."
                  for name, reason in reasons.items()]
    if older_datasets:
        named = joined_as_list(older_datasets)
        sentences.append(
            f"No model fitted on {named} has a Replay script, because that data was "
            "prepared before EDA Helper 0.6 and doesn't say which Raw data rows it came from. "
            "To get a Replay script for it, run prepare again and then explore again.")
    return (f"<p>{escaped_text(' '.join(sentences))} "
            f"{guide_link(GUIDE_ENTRY, links, fallback='')}</p>")


def _artifact_data_of(inputs: StepInputs) -> dict[str, object]:
    """Each Artifact's data from every step so far, by its id."""
    data_by_id = {}
    for result in inputs.earlier.values():
        data_by_id.update({artifact.id: artifact.data for artifact in result.artifacts})
    return data_by_id


def modelled_targets(inputs: StepInputs, datasets: list[str]
                     ) -> list[tuple[dict[str, object], dict[str, object]]]:
    """The explore profile and the models step's record of each Target explore modelled on one
    of `datasets`. The record of a time to event, whose models keep none, is empty."""
    if "models" not in inputs.earlier:
        return []
    data_by_id = _artifact_data_of(inputs)
    modelled = []
    for artifact_id, profile in data_by_id.items():
        if artifact_id.startswith(f"{PROFILE}-") and profile["dataset"] in datasets:
            setup = data_by_id.get(artifact_id_of(MODELS_PROFILE, profile["target"]))
            if setup is None and profile.get("time_to_event"):
                setup = {}
            if setup is not None:
                modelled.append((profile, setup))
    return modelled


def rows_mark_of(target: str, row: str = "") -> str:
    """The column of `rows.csv` that marks the rows the models of `target` read, or those its
    model `row` did, where that one can read others: a Bayesian network."""
    if row == BAYESIAN_NETWORK_ROW:
        return f"{MODELS_READ}{target}:{row}"
    return f"{MODELS_READ}{target}"


def write_replay_scripts(packet: Path, rows: list[LogRow], links: ReportLinks, *,
                         workflow: str) -> str:
    """Write to `packet` its README, for a run of `workflow`, and the Replay script of each
    model the run log's `rows` hold that can have one, with its recipe. Return the Report's
    paragraph on the scripts, or no text where the run fitted no model."""
    standing = standing_rows(rows)
    models = {}
    older = []
    # By name, since a models step that ran again logs only the fits that changed.
    for name in sorted(row.model for row in standing if row.action == "model_fitted"):
        model = replayed_model_of(standing, name)
        if model.dataset_used["sources"]:
            models[name] = model
        else:
            older.append(model.dataset)
    reasons = _write_replay_files(packet, models, about_the_log(workflow))
    return _replay_html(models, reasons, list(dict.fromkeys(older)), links)
