"""The recipes explore leaves in its Data packet: for each model a Replay script can make
again, one JSON file of the model's steps in order, with the scores the run published and the
versions it ran on. A recipe holds no row of the data. `replay_script` says what a recipe
holds, and builds the script from it.

Every kind of model explore fits can have one (`_FITS`), of any Target type, where it reads
Predictors taken straight from the Raw data or made from them by the features in
`_FEATURE_STEPS`. Where a model reads anything else, `reason_without_script_of` says what, and
it gets no recipe: a script that skipped a step would score another model.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .artifacts import artifact_id_of
from .augmentation import _WORKING_BYTES as BALANCE_BYTES
from .augmentation import OVERSAMPLING
from .cache import read_column_index
from .clean_dataset import LEFT_OUT_COLUMN, CleanOrigin
from .comparing import SCORES_PREFIX
from .intervals import confidence_of, interval_ends_of, resamples_of
from .model_cards import SMOTE_NEIGHBOURS, card_id_of
from .page import escaped_text
from .paths import CLEANING_FOLDER, PACKET_FOLDER
from .read import raw_file_hashes
from .records import StepInputs
from .reduction import _WORKING_BYTES as NEAREST_BYTES
from .replay_script import MODELS_READ, RECIPE_VERSION, write_script
from .report import ReportLinks, guide_link
from .run_file import SAMPLE_ROWS_SETTING
from .steps_explore import MODELS_PROFILE, PROFILE, SEED
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import (
    BAYESIAN_NETWORK_ROW, ELASTIC_NET_FOLDS, EXPLANATORY_ROWS, KERNEL_SVM,
    NUMBER_TYPES, QUANTILE_SAMPLE_ROWS, SVM_C, SVR_C, SVR_EPSILON, TREE_LEAF_ROWS,
    TREE_LEAF_SHARE,
)
from .suite_transforms import DAY_OF_WEEK_ID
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
# The last of a scores table's columns before its measures: the Units scored, or the events seen
# for a time to event.
_LAST_LABELS = ("units", "events")
# The scores a table gives on each class's row that are of the whole Target.
_WHOLE_TARGET_SCORES = ("accuracy", "balanced_accuracy", "log_loss")
# How the id of the models' scores on the Confirmation part starts, before a Target's name.
CONFIRMED_SCORES = "table:confirmation-scores"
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
    return {"level": feature["parameters"]["threshold"]}


def _bins_parameters_of(feature: dict[str, object]) -> dict[str, object]:
    """How many bins, whose edges the script works out again."""
    return {"bins": len(feature["parameters"]["edges"]) - 1}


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
    """What a recipe is made from. Of the model: its Target's explore `profile`, the models
    step's `setup` (empty for a time to event) and its Model `card`. Of the run: its confidence
    `level`, its `versions`, and the `scores` tables it published, by part of the Split. Its
    Clean dataset's `origin`, and whether the packet's rows file `is_shared` with other Clean
    datasets."""

    profile: dict[str, object]
    setup: dict[str, object]
    card: dict[str, object]
    level: float
    versions: dict[str, str]
    scores: dict[str, pd.DataFrame]
    origin: CleanOrigin
    is_shared: bool

    @property
    def row(self) -> str:
        """The models table's row that fits it: its own, or, for a Bayesian network, that of its
        regression of the Target on the graph's columns."""
        if self.is_network:
            return EXPLANATORY_ROWS[self.profile["target_type"]]
        return self.card["model"]

    @property
    def is_network(self) -> bool:
        """Whether it is a Bayesian network, which reads the graph's columns as they are."""
        return self.card["model"] == BAYESIAN_NETWORK_ROW

    @property
    def follow_up(self) -> dict[str, str]:
        """A time to event's columns, by what each says; none for any other Target."""
        columns = self.profile.get("time_to_event")
        if columns is None:
            return {}
        return columns

    def predictors(self) -> list[str]:
        """Every Predictor it reads, in order."""
        return [each["name"] for each in self.card["predictors"]]

    def features(self) -> list[dict[str, object]]:
        """Each feature explore made that it reads."""
        if self.is_network:
            return []
        wanted = set(self.predictors())
        return [feature for feature in self.setup.get("features", [])
                if wanted.intersection(feature["names"])]

    def made_predictors(self) -> list[str]:
        """Its Predictors that explore made."""
        names = set()
        for feature in self.features():
            names.update(feature["names"])
        return [name for name in self.predictors() if name in names]

    def columns(self) -> list[str]:
        """Each column of the Clean dataset the script reads: the Target's, the Unit key, and
        the Predictors and what the features are made from."""
        names = dict.fromkeys(self.follow_up.values())
        if not names:
            names[self.profile["target"]] = None
        if self.profile["unit_key"] is not None:
            names[self.profile["unit_key"]] = None
        made = self.made_predictors()
        names |= dict.fromkeys(name for name in self.predictors() if name not in made)
        for feature in self.features():
            names |= dict.fromkeys(feature["sources"])
        return list(names)

    def settings(self) -> dict[str, object]:
        """Each of its settings, by name."""
        return {entry["setting"]: entry["value"] for entry in self.card["settings"]}

    def class_balance(self) -> str:
        """How the search balanced the classes for it, or "none"."""
        return self.card.get("weights", {}).get("class_balance", "none")

    def saved_columns(self) -> set[str]:
        """Every column of the Clean dataset."""
        index = read_column_index(self.origin.folder)
        return {entry["name"] for entry in index["columns"]}

    def source_of_day(self, column: str) -> str | None:
        """The date `column` is the day of the week of, or None where prepare didn't make it
        so."""
        for entry in self.origin.lineage:
            if entry.column == column and str(entry.decision_id).startswith(DAY_OF_WEEK_ID):
                return str(entry.decision_id).removeprefix(DAY_OF_WEEK_ID)
        return None

    def raw_column_of(self, column: str) -> str:
        """The column of the Raw data `column` is read from: itself, or the date it is the day
        of the week of."""
        date = self.source_of_day(column)
        if date is None:
            return column
        return date

    def raw_columns(self) -> list[str]:
        """Each column the script reads from the Raw data."""
        return list(dict.fromkeys(self.raw_column_of(name) for name in self.columns()))


def reason_without_script_of(model: ReplayedModel) -> str | None:
    """Why `model` can't have a Replay script yet, as the end of a sentence, or None where it
    can."""
    reason = _reason_in_the_fit_of(model)
    if reason is not None:
        return reason
    for feature in model.features():
        if feature["kind"] not in _FEATURE_STEPS or "source_fill" in feature["parameters"]:
            return f"it reads the feature {feature['names'][0]}, which a script can't make yet"
    for name in model.columns():
        change = _change_no_script_makes(model, name)
        if change is not None:
            return f"it needs {name}, which a script can't make yet: {change}"
    return None


def reason_in_the_card_of(card: dict[str, object]) -> str | None:
    """`reason_without_script_of`, as far as the Model `card` alone gives one."""
    if card.get("interactions"):
        return "it reads interactions"
    balance = card.get("weights", {}).get("class_balance", "none")
    if balance in ("none", *OVERSAMPLING):
        return None
    how = _WEIGHTED_CLASSES.get(balance, "the search balanced its classes")
    return f"{how} (the class balance {balance!r}), which a script can't do yet"


def _reason_in_the_fit_of(model: ReplayedModel) -> str | None:
    """`reason_without_script_of`, from how the data were cleaned and the model fitted."""
    if model.origin.scripts:
        named = joined_as_list([script.file_name for script in model.origin.scripts])
        return f"its Raw data went through a Cleaning script ({CLEANING_FOLDER}/{named})"
    reason = reason_in_the_card_of(model.card)
    if reason is not None:
        return reason
    if model.row not in _FITS:
        return f"a script can't fit {model.row} yet"
    filled = [each["name"] for each in model.card["predictors"]
              if each["name"] in model.setup.get("fills", {})]
    if filled and not model.is_network:
        return f"missing numbers were filled ({joined_as_list(filled)})"
    if not published_scores_of(model.scores, model.card):
        return "the run gives it no score to check"
    return None


def _change_no_script_makes(model: ReplayedModel, name: str) -> str | None:
    """What was done to the column `name` that a script can't do yet, as the Lineage words it,
    or None where a script can make it: read from the Raw data as its type and no more, or the
    day of the week of one that is."""
    # The network reads each category whole, where the other models read its top levels.
    kept = model.profile["top_levels"].get(name)
    if kept and not model.is_network:
        levels = count_of(len(kept["levels"]), "most common level")
        return f'it was read with its {levels} and the rest as "{kept["other"]}"'
    raw = model.raw_column_of(name)
    changes = [entry.reason.removesuffix(".") for entry in model.origin.lineage
               if entry.column == raw and not entry.left_as_it_was
               and not str(entry.decision_id).startswith(("type:", "missing:"))]
    if changes:
        return "; ".join(changes)
    kind = model.origin.types.get(raw, {}).get("type")
    if kind is not None and kind not in _CLEANED_TYPES:
        return f"its type is {kind}"
    if kind is None or not {name, raw} <= model.saved_columns():
        return (f"{model.origin.folder.name} doesn't hold it, so it was made or read from "
                "another dataset after prepare")
    return None


# --- The steps --------------------------------------------------------------------------------


def _step(function: str, **parameters: object) -> dict[str, object]:
    """One step of a recipe."""
    return {"function": function, "parameters": parameters}


def _sample_of(model: ReplayedModel) -> dict[str, object]:
    """The stated sample a fit that can't stream reads."""
    settings = model.setup["settings"]
    return {"sample_rows": settings.get(SAMPLE_ROWS_SETTING.name, SAMPLE_ROWS_SETTING.default),
            "seed": SEED}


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
        sample["sample_rows"] = min(sample["sample_rows"], QUANTILE_SAMPLE_ROWS)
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
                  l1_ratio=chosen["l1_ratio"], folds=ELASTIC_NET_FOLDS,
                  by_unit=model.profile["unit_key"] is not None, most_rows=chosen["rows"],
                  seed=SEED),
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
    chosen = model.settings()
    is_number = model.profile["target_type"] in NUMBER_TYPES
    return [_step("fit_by_kernel_svm", predictors=model.predictors(),
                  columns=model.card.get("kernel_columns", chosen["components"]),
                  gamma=chosen["gamma"], miss_weight=SVR_C if is_number else SVM_C,
                  epsilon=SVR_EPSILON, most_rows=chosen["rows"], seed=SEED),
            _step("predict_from_kernel")]


def _nearest_rows_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """kNN's steps, on the principal components where the fit read those."""
    chosen = model.settings()
    function, predict = "fit_by_nearest_rows", "predict_from_nearest_rows"
    if model.card["neighbour_space"]["kept_components"] is not None:
        function, predict = "fit_by_nearest_rows_on_components", "predict_from_components"
    return [_step(function, predictors=model.predictors(), neighbours=chosen["neighbours"],
                  most_rows=chosen["rows"], seed=SEED, working_bytes=NEAREST_BYTES),
            _step(predict)]


def _tree_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The shallow tree's steps."""
    return [_step("fit_by_one_tree", predictors=model.predictors(),
                  depth=model.settings()["depth"], leaf_rows=TREE_LEAF_ROWS,
                  leaf_share=TREE_LEAF_SHARE, **_sample_of(model)),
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
    types = {name: model.profile["types"][name] for name in model.predictors()}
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
        graph = model.setup["causal_graph"]
        steps[0]["note"] = (
            f"This is the Bayesian network of the graph you drew or accepted ({graph}). It "
            "fits each column of the graph by a regression of its own, on the columns of the "
            "Nodes with an arrow into that column's Node. Predicting the Target takes only the "
            "Target's own regression, so this script fits that one alone, and its Predictors "
            "come from that graph, not from the lists the run's other models read.")
    return steps


def recipe_of(name: str, model: ReplayedModel) -> dict[str, object]:
    """The recipe of `model`, called `name`, one `reason_without_script_of` finds nothing
    against."""
    published = published_scores_of(model.scores, model.card)
    scoring = {"seed": SEED, "resamples": resamples_of(model.level),
               "interval_ends": list(interval_ends_of(model.level))}
    if model.follow_up:
        scored = _step("score_follow_up", **scoring)
    else:
        function = "score_classes"
        if model.profile["target_type"] in NUMBER_TYPES:
            function = "score_number_target"
        parts = list(dict.fromkeys(score["part"] for score in published))
        scored = _step(function, parts=parts, **scoring)
    return {"version": RECIPE_VERSION, "model": name,
            "steps": [*_data_steps_of(model), *_fit_steps_of(model), scored],
            "published": published, "versions": model.versions}


def _data_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps of `model` from the Raw data to the rows it is fitted on."""
    sources = {}
    for source in model.origin.sources:
        files = raw_file_hashes(str(source["path"]), source["files"])
        sources[str(source["path"])] = {path: file["sha256"] for path, file in files.items()}
    saved = model.saved_columns()
    target = model.profile["target"]
    steps = [
        _step("read_split", sources=list(sources),
              clean_dataset=model.origin.folder.name if model.is_shared else None,
              left_out=LEFT_OUT_COLUMN in saved, weighted=WEIGHT_COLUMN in saved,
              read_by=rows_mark_of(target, model.card["model"]),
              baseline_read_by=rows_mark_of(target)),
        _step("read_columns", sources=sources, clean_dataset=model.origin.folder.name,
              columns={name: model.origin.types[name] for name in model.raw_columns()})]
    for name in model.columns():
        day_source = model.source_of_day(name)
        if day_source is not None:
            steps.append(_step("add_day_of_week", name=name, source=day_source))
    # No feature is made from another, so those of one function can follow each other.
    functions = list(dict.fromkeys(function for function, _ in _FEATURE_STEPS.values()))
    features = sorted(model.features(),
                      key=lambda feature: functions.index(_FEATURE_STEPS[feature["kind"]][0]))
    unpooled = []
    for feature in features:
        function, parameters_of = _FEATURE_STEPS[feature["kind"]]
        steps.append(_step(function, name=feature["names"][0], source=feature["sources"][0],
                           **parameters_of(feature)))
        if feature["kind"] == "quantile bins":
            unpooled += feature["names"]
    unit = model.profile["unit_key"]
    if model.follow_up:
        predictors = model.predictors()
        types = {name: model.profile["types"][name] for name in predictors}
        return [*steps, _step("follow_units", time_to_event=model.follow_up, unit=unit,
                              predictors=predictors, types=types)]
    # The models pool a category's levels another way once explore has made any Predictor.
    has_made = not model.is_network and bool(
        model.setup.get("features") or model.setup.get("interaction_names"))
    steps.append(_step("prepare_rows", target=target,
                       target_type=model.profile["target_type"], unit=unit,
                       predictors=model.predictors(), unpooled=unpooled, features=has_made))
    if model.class_balance() != "none":
        steps.append(_step("balance_classes", predictors=model.predictors(),
                           method=model.class_balance(), neighbours=SMOTE_NEIGHBOURS,
                           seed=SEED, working_bytes=BALANCE_BYTES))
    return steps


def published_scores_of(scores: dict[str, pd.DataFrame], card: dict[str, object]
                        ) -> list[dict[str, object]]:
    """Each score the run published of the model of `card`, from its `scores` tables by part,
    interval ends included. One class's has its `class`; a score of the whole Target, which a
    table repeats on each class's row, is given once. One with no finite value is left out,
    such as R squared where every row of a part holds the same Target value: there is no number
    to compare."""
    published = []
    for part, table in scores.items():
        rows = table[(table["row"] == card["model"])
                     & (table["predictor_set"] == card["predictor_set"])]
        names = list(table.columns)
        (last_label,) = [names.index(label) for label in _LAST_LABELS if label in names]
        for position, row in enumerate(rows.to_dict("records")):
            label = row.get("class", "")
            if pd.isna(label):
                label = ""
            for measure in names[last_label + 1:]:
                score = {"part": part, "measure": measure, "value": float(row[measure])}
                stem = measure.removesuffix("_low").removesuffix("_high")
                if label and stem not in _WHOLE_TARGET_SCORES:
                    score["class"] = label
                elif position > 0:
                    continue
                if math.isfinite(score["value"]):
                    published.append(score)
    return published


def _write_replay_files(packet: Path, models: dict[str, ReplayedModel]) -> dict[str, str]:
    """Write to `packet` the recipe and the two files of the Replay script of each of
    `models`, by name, that can have one, and a README that says how to run them and why each
    of the others has none. Return those reasons."""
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
        recipe.write_text(json.dumps(recipe_of(name, model), ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")
        script, _ = write_script(recipe)
        scripts.append(script)
    if models:
        (packet / README_FILE).write_text(
            _readme_of([script.name for script in scripts], reasons),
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


def _readme_of(scripts: list[str], reasons: dict[str, str]) -> str:
    """The packet's README: what each of `scripts` does and how to run it, and why each model
    in `reasons` has none."""
    text = _README_OPENING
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


def _cards_of(target: str, data_by_id: dict[str, object], validation: pd.DataFrame | None,
              *, is_followed: bool) -> dict[str, dict[str, object]]:
    """Each Model card of `target`, by the name its script takes. The baseline of a time to
    event (`is_followed`) has none, so its row of the `validation` scores stands in."""
    start = f"{card_id_of(target)}-"
    cards = {artifact_id.partition(":")[2]: card for artifact_id, card in data_by_id.items()
             if artifact_id.startswith(start) and card["target"] == target}
    if is_followed and validation is not None:
        for scored in validation.to_dict("records"):
            name = card_id_of(target, scored["model"]).partition(":")[2]
            cards.setdefault(name, {
                "target": target, "model": scored["row"],
                "predictor_set": scored["predictor_set"], "predictors": [], "settings": []})
    return cards


def write_replay_scripts(packet: Path, inputs: StepInputs, origins: list[CleanOrigin],
                         versions: dict[str, str], links: ReportLinks) -> str:
    """Write to `packet` the Replay script of each model that can have one, with its recipe,
    and return the Report's paragraph on them, or no text where the run fitted no model on a
    Clean dataset in the Study."""
    by_name = {origin.folder.name: origin for origin in origins}
    data_by_id = _artifact_data_of(inputs)
    models = {}
    older = []
    for profile, setup in modelled_targets(inputs, list(by_name)):
        origin = by_name[profile["dataset"]]
        if not origin.is_replayable():
            older.append(origin.folder.name)
            continue
        target = profile["target"]
        tables = {"validation": artifact_id_of(SCORES_PREFIX, target),
                  "confirmation": artifact_id_of(CONFIRMED_SCORES, target)}
        scores = {part: data_by_id[table_id] for part, table_id in tables.items()
                  if table_id in data_by_id}
        cards = _cards_of(target, data_by_id, scores.get("validation"),
                          is_followed=bool(profile.get("time_to_event")))
        for name, card in cards.items():
            models[name] = ReplayedModel(
                profile=profile, setup=setup, card=card, scores=scores, versions=versions,
                level=confidence_of(inputs.run_file), origin=origin,
                is_shared=len(origins) > 1)
    reasons = _write_replay_files(packet, models)
    return _replay_html(models, reasons, list(dict.fromkeys(older)), links)
