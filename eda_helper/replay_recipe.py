"""The recipes explore leaves in its Data packet: for each model a Replay script can make
again, one JSON file of the model's steps in order, with the scores the run published and the
versions it ran on. A recipe holds no row of the data. `replay_script` says what a recipe
holds, and builds the script from it.

A recipe is made from the run log alone (`recipe_from_log`): the rows that made the model hold
every value it needs, the Toolbox's own numbers among them. One the log doesn't hold is a fault
in the log, and is refused by name (`_Logged`). So the log can't differ from what a script does.

Every kind of model explore fits can have one (`_FITS`), of any Target type. What was made of
the Raw data is made again: each column prepare made (`_PREPARED_STEPS`), each column and
summary read from another dataset (`_linked_steps_of`), each feature of explore's
(`_FEATURE_STEPS`), each fill and each interaction (`_INTERACTION_STEPS`). Where a model needs
anything else, `reason_without_script_of` says so, and it gets no recipe: a script that skipped
a step would score another model.

A refusal, of a recipe the log lacks a value for or of a script `replay_script` can't write,
costs that script alone (`refusals.made_or_reason`). `write_replay_scripts` leaves each reason
in the Report's links, for its Model card, its leaderboard and what the run prints.

A run of effects or of experiment leaves recipes of its estimates instead, from the same log:
`replay_estimates` gives what each is made from, and the steps that read the data are the ones a
model's recipe has. A run of forecast, periods or describe leaves one recipe, the same way, from
`replay_workflows`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from itertools import chain
from pathlib import Path
from typing import NoReturn

from .artifacts import artifact_id_of
from .augmentation import OVERSAMPLING
from .branch import number_of_branch
from .cache import COORDINATE_LIMITS
from .clean_dataset import PARTS
from .features import (BAG_OF_WORDS, DATE_PARTS, DISTANCE_BETWEEN, FLAGS_TOGETHER, GRID_CELL,
                       LOCATION_CLUSTERS, MEDIAN_FLAG, NEAREST_SITE, SITES_WITHIN, TEXT_PARTS,
                       TEXT_TYPE, TFIDF, ZERO_FLAG)
from .missing_data import MISSING_LEVEL_FILL
from .page import escaped_text
from .paths import CLEANING_FOLDER, PACKET_FOLDER
from .raw_statistics import STANDARD
from .records import LogRow, StepInputs
from .refusals import made_or_reason
from .replay_estimates import (WORKFLOWS_ESTIMATING, DatasetNeeded, Estimates,
                               _refuse_short_log, _ROWS_NEEDED, _step, _words_for,
                               estimates_in)
from .replay_forecast import NEWER_FILE
from .replay_script import (BRANCH_BY, MODELS_READ, RECIPE_VERSION, SPLIT_UNIT, listed,
                            write_script)
from .replay_workflows import FORECAST, WORKFLOWS_TABULATING, workflow_estimates_in
from .report import ReportLinks, guide_link
from .report_shared_topics import Part
from .run_file import CENTERED_PRODUCT, COMBINED, FITTED_TREE_RULE
from .run_log import follow_model
from .run_log.log import numbered_name_of
from .run_log.actions import PERSON, TOOLBOX, about_the_log
from .run_log.log import (columns_matched_by, linked_columns_matched_by, names_behind,
                          sources_of_link, standing_rows)
from .steps_explore import MODELS_PROFILE, PROFILE
from .steps_prepare import WAS_MISSING
from .suite_models import BAYESIAN_NETWORK_ROW, EXPLANATORY_ROWS, KERNEL_SVM, NUMBER_TYPES
from .wording import joined_as_list

# In the Data packet: the folder of the recipes and their scripts, and the file that says how
# to run one.
REPLAY_FOLDER = "replay"
README_FILE = "README.md"
GUIDE_ENTRY = "replay-script"
# The column types a script can clean, and those of them that a model reads only through what
# explore makes of them.
_READ_TYPES = ("numeric", "integer", "date", "timestamp", "boolean", "categorical", "ordinal",
               "identifier")
_SOURCE_TYPES = (*_READ_TYPES, TEXT_TYPE, *COORDINATE_LIMITS)
# What the Report, its Model cards and the README say of a model with no script, before why.
_HAS_NONE = "has no Replay script, because"
# Why a model fitted on data prepared by an earlier version has none.
PREPARED_BEFORE_SCRIPTS = ("its data was prepared before EDA Helper 0.6 and doesn't say which "
                           "Raw data rows it came from")
# The most Replay scripts the Report and the packet's README name one by one.
_MOST_NAMED = 3


@dataclass(frozen=True, kw_only=True)
class _MadeStep:
    """How a recipe writes the step that makes a feature or an interaction: its `function`; what
    it calls the names of the Predictors made (`names`: "name" for one, "names" for a list, or
    "" for a step that names them itself); what it calls each source, in order (`sources`), or
    the one parameter that lists them all; the `settings` it is given, each with the log's name
    for it; and what is `fixed` for its kind."""

    function: str
    names: str = "name"
    sources: tuple[str, ...] | str = ("source",)
    settings: dict[str, str] = field(default_factory=dict)
    fixed: dict[str, object] = field(default_factory=dict)

    def step_of(self, made: dict[str, object], names: list[str], **more: object
                ) -> dict[str, object]:
        """The step that makes `names` as the log's `made` says, with the parameters `more`."""
        given = {}
        if self.names:
            given[self.names] = names if self.names == "names" else names[0]
        if isinstance(self.sources, str):
            given[self.sources] = made["sources"]
        else:
            given |= dict(zip(self.sources, made["sources"], strict=True))
        given |= {name: made["settings"][setting] for name, setting in self.settings.items()}
        return _step(self.function, **given, **self.fixed, **more)


# Each way prepare makes a column, by its name in the log, in the order a script makes them.
_PREPARED_STEPS: dict[str, _MadeStep] = {
    WAS_MISSING: _MadeStep(function="add_was_missing"),
    "box_cox": _MadeStep(function="add_box_cox", settings={"power": "lambda"}),
    "yeo_johnson": _MadeStep(function="add_yeo_johnson", settings={"power": "lambda"}),
    "day_of_week": _MadeStep(function="add_day_of_week"),
    "days_since_first_date": _MadeStep(function="add_days_since",
                                       settings={"first_date": "first_date"}),
    "combination": _MadeStep(function="add_combination", sources="numbers",
                             settings={"operation": "operation"}),
}
# Those of them that a power makes, and who chose it, as the step's comment says.
_POWER_KINDS = ("box_cox", "yeo_johnson")
_POWER_FROM = {
    TOOLBOX: ("Prepare's Proposal worked out this power without reading the Target, and a "
              "person accepted it."),
    PERSON: "A person gave this power in prepare, in place of the one its Proposal gave."}
_PLACE = ("lat", "lon")
# Each kind of feature a script can make, in the order a script makes them.
_FEATURE_STEPS: dict[str, _MadeStep] = {
    **{part: _MadeStep(function="add_date_part", fixed={"part": part}) for part in DATE_PARTS},
    "days between dates": _MadeStep(function="add_days_between", sources=("start", "end")),
    "holidays": _MadeStep(function="add_holiday_mark", settings={"dates": "dates"}),
    "frequency encoding": _MadeStep(function="add_level_counts"),
    "group count": _MadeStep(function="add_group_count"),
    "ordered codes": _MadeStep(function="add_ordered_codes"),
    "threshold indicators": _MadeStep(function="add_threshold",
                                      settings={"level": "threshold"}),
    "missing indicator": _MadeStep(function="add_missing_mark"),
    ZERO_FLAG: _MadeStep(function="add_zero_flag"),
    MEDIAN_FLAG: _MadeStep(function="add_flag_above", settings={"cut": "threshold"}),
    FLAGS_TOGETHER: _MadeStep(function="add_flags_together", sources="sources",
                              settings={"cuts": "cuts"}),
    "clipping": _MadeStep(function="add_clipped"),
    "quantile bins": _MadeStep(function="add_quantile_bins", settings={"bins": "bins"}),
    "splines": _MadeStep(function="add_splines", names="names"),
    "group aggregates": _MadeStep(function="add_group_summaries", names="names",
                                  sources=("source", "group")),
    "target encoding": _MadeStep(function="add_target_means", names="names",
                                 settings={"classes": "classes"}),
    "lags and rolling windows": _MadeStep(function="add_history", names="names",
                                          sources=("source", "unit", "date"),
                                          settings={"cuts": "cuts"}),
    "length": _MadeStep(function="add_text_length"),
    "prefix": _MadeStep(function="add_prefix", settings={"length": "length"}),
    **{part: _MadeStep(function="add_text_part", fixed={"part": part}) for part in TEXT_PARTS},
    BAG_OF_WORDS: _MadeStep(function="add_bag_of_words", names="",
                            settings={"most_terms": "most_terms", "pairs": "pairs",
                                      "stop_words": "stop_words"}),
    TFIDF: _MadeStep(function="add_text_components", names="",
                     settings={"stop_words": "stop_words"}),
    DISTANCE_BETWEEN: _MadeStep(function="add_distance_between",
                                sources=(*_PLACE, "other_lat", "other_lon")),
    NEAREST_SITE: _MadeStep(function="add_nearest_site", names="names", sources=_PLACE,
                            settings={"sites": "sites"}),
    SITES_WITHIN: _MadeStep(function="add_sites_within", sources=_PLACE,
                            settings={"radius_km": "radius_km", "sites": "sites"}),
    GRID_CELL: _MadeStep(function="add_grid_cell", sources=_PLACE),
    LOCATION_CLUSTERS: _MadeStep(function="add_place_cluster", sources=_PLACE,
                                 settings={"clusters": "clusters", "seed": "seed"}),
}
# Each operation of an interaction a script can make.
_INTERACTION_STEPS: dict[str, _MadeStep] = {
    "ratio": _MadeStep(function="add_ratio", sources=("number", "divided_by")),
    CENTERED_PRODUCT: _MadeStep(function="add_centered_product", sources="numbers",
                                settings={"centers": "centers"}),
    "slope by level": _MadeStep(function="add_slopes_by_level",
                                sources=("number", "category")),
    "deviation from group": _MadeStep(function="add_deviation_from_group",
                                      sources=("number", "category")),
    COMBINED: _MadeStep(function="add_combined", sources="categories"),
    FITTED_TREE_RULE: _MadeStep(function="add_rule", sources=(),
                                settings={"conditions": "conditions"}),
}
# Joined categories that hold too many levels for each to be one.
_COMBINED_MEANS = _MadeStep(function="add_combined_means", sources="categories")
# The rule of a tree that read its categories with their rare levels pooled.
_POOLED_RULE = _MadeStep(function="add_rule_on_pooled_levels", sources=(),
                         settings={"conditions": "conditions"})
# Where a rule came from, as its step says: whether the search added it.
_RULE_FROM = {
    True: ("The run's search found this rule on Training rows, so its columns, thresholds and "
           "levels are given here. This script doesn't look for them again."),
    False: ("The Run file gave this rule, so its columns, thresholds and levels are given "
            "here. This script doesn't look for them again.")}


@dataclass(frozen=True, kw_only=True)
class _DatasetRead:
    """What a script reads of one Clean dataset, by its `name`: the columns
    `wanted`, given the parameters of its `dataset_used` row (`used`) and of the row of each of
    its columns, by name (`columns`). `is_linked` where it isn't the Target's."""

    name: str
    used: dict[str, object]
    columns: dict[str, dict[str, object]]
    wanted: list[str]
    is_linked: bool = False

    def column(self, name: str) -> dict[str, object]:
        """What the log says of the column `name`, refused where it says nothing."""
        if name not in self.columns:
            _refuse_short_log(f"how the column {name} of {self.name} is read or made",
                              "column_read")
        return self.columns[name]

    def raw_columns_of(self, name: str) -> list[str]:
        """The columns of the Raw data `name` is read from: itself, or those prepare made it
        from."""
        sources = self.column(name)["sources"]
        if not sources:
            return [name]
        return sources

    def raw_columns(self) -> list[str]:
        """Each column the script reads from the Raw data."""
        return list(dict.fromkeys(chain.from_iterable(
            self.raw_columns_of(name) for name in self.wanted)))


class _Logged(dict[str, object]):
    """The parameters of a row of the run log of the action `action`. One that is read and
    isn't there is refused by its name, so it costs the script that needs it and no more."""

    def __init__(self, action: str, parameters: dict[str, object]) -> None:
        super().__init__(parameters)
        self.action = action

    def __missing__(self, name: str) -> NoReturn:
        _refuse_short_log(_words_for(name, self.action), f"{name}, in {self.action}")

    def __or__(self, other: dict[str, object]) -> _Logged:
        return _Logged(self.action, {**self, **other})


def _logged_rows(rows: list[LogRow]) -> list[LogRow]:
    """The run log's `rows`, each refusing a parameter it lacks by its name."""
    return [replace(row, parameters=_Logged(row.action, row.parameters)) for row in rows]


@dataclass(frozen=True, kw_only=True)
class ReplayedModel:
    """What a recipe is made from, each part the `parameters` of its row of the run log: the
    model's `fitted`, its Target's `target_read` and the `constants` its fits used; of its Clean
    dataset, `dataset_used` and, by name, the `columns` the models read; by the name of each
    Predictor made, the `features` and the `interactions`; by the column filled, the `fills`,
    each with `how`; the `levels_kept` of a category, by name; the software `versions`; and the
    `scores` published of it. Of each other dataset its Target reads Predictors from, by name,
    `links` has how it is linked, `linked_used` its `dataset_used` and `linked_columns` its
    columns. `branch` is the id of the branch its fit is part of, and `sets` those of the sets
    it is in. `raw_statistics` holds the counts and sums behind its scores, by part."""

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
    fills: dict[str, dict[str, object]] = field(default_factory=dict)
    interactions: dict[str, dict[str, object]] = field(default_factory=dict)
    levels_kept: dict[str, dict[str, object]] = field(default_factory=dict)
    scores: list[dict[str, object]] = field(default_factory=list)
    links: dict[str, dict[str, object]] = field(default_factory=dict)
    linked_used: dict[str, dict[str, object]] = field(default_factory=dict)
    linked_columns: dict[str, dict[str, dict[str, object]]] = field(default_factory=dict)
    branch: str = ""
    sets: list[str] = field(default_factory=list)
    raw_statistics: dict[str, dict[str, object]] = field(default_factory=dict)

    @property
    def file_name(self) -> str:
        """The name of its scripts and recipes: by its fit's number in the run, or by its
        identifier in the log of a run from before fits had numbers."""
        if "fit" in self.fitted:
            return numbered_name_of(self.fitted["fit"])
        return self.name

    def recipe_head(self) -> dict[str, object]:
        """What names the model at the top of its recipe: the name of its files, and, where its
        fit has a number, its identifier, its full name, its branch and its sets."""
        if "fit" not in self.fitted:
            return {"model": self.name}
        return {"model": self.file_name, "identifier": self.name,
                "full_name": self.fitted["full_name"], "branch": self.branch,
                "sets": self.sets}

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
    def is_of_category(self) -> bool:
        """Whether it is of a category's own search, whose rows alone it read."""
        return "branch" in self.fitted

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

    def names_behind(self) -> list[str]:
        """Each of its Predictors, then each column that one of those was made from, in turn. A
        Bayesian network reads the graph's columns as they are, so nothing is behind them."""
        if self.is_network:
            return names_behind(self.predictors(), {})
        sources = {mark: [name] for mark, name in self.marks_of_fills().items()}
        for name, made in self.interactions.items():
            sources[name] = made["sources"]
        for name, feature in self.features.items():
            sources[name] = [*feature["sources"]]
            settings = feature["settings"]
            if settings.get("unit") and not settings.get("groups_copies"):
                sources[name].append(settings["unit"])
        return names_behind(self.predictors(), sources)

    def marks_of_fills(self) -> dict[str, str]:
        """The column filled, by the name of the column a fill makes to mark its rows. One that
        prepare made is a column of the Clean dataset, not the fill's."""
        return {fill["indicator"]: name for name, fill in self.fills.items()
                if fill.get("indicator")
                and not self.columns.get(fill["indicator"], {}).get("sources")}

    def features_read(self) -> dict[str, dict[str, object]]:
        """Each feature explore made that is behind its Predictors, by name."""
        if self.is_network:
            return {}
        return {name: self.features[name] for name in self.names_behind()
                if name in self.features}

    def reads_units_of_copies(self) -> bool:
        """Whether a feature it reads is learned by Units that hold a row's copies too, which
        the Unit key doesn't give."""
        return any(feature["settings"].get("groups_copies")
                   for feature in self.features_read().values())

    def interactions_read(self) -> dict[str, dict[str, object]]:
        """Each interaction behind its Predictors, by its own name, in the order the run made
        them."""
        if self.is_network:
            return {}
        behind = set(self.names_behind())
        return {made["name"]: made for name, made in self.interactions.items()
                if name in behind}

    def fills_read(self) -> dict[str, str]:
        """How each column it reads filled is, by name, in order. A category's missing values
        are a level of their own to every model (`prepare_rows` in a script), so its fill is a
        step only where an interaction reads it."""
        if self.is_network:
            return {}
        paired = set()
        for made in self.interactions_read().values():
            paired.update(made["sources"])
        marks = self.marks_of_fills()
        marked = {marks[name] for name in self.predictors() if name in marks}
        fills = {}
        for name in self.names_behind():
            if name not in self.fills:
                continue
            fill = self.fills[name]
            is_read = name in self.predictors() or name in marked
            if name in paired or (is_read and fill["how"] != MISSING_LEVEL_FILL):
                fills[name] = fill["how"]
        return fills

    def made_predictors(self) -> list[str]:
        """Its Predictors that explore made."""
        if self.is_network:
            return []
        return [name for name in self.predictors()
                if name in self.features or name in self.interactions]

    def columns_read(self) -> list[str]:
        """Each column the script reads, from the Target's dataset or another: the Target's,
        the Unit key, and the Predictors and what others are made from."""
        names = dict.fromkeys(self.follow_up.values())
        if not names:
            names[self.target] = None
        if self.target_read["unit_key"] is not None:
            names[self.target_read["unit_key"]] = None
        made = {*self.features, *self.interactions, *self.marks_of_fills()}
        if self.is_network:
            made = set()
        names |= dict.fromkeys(name for name in self.names_behind() if name not in made)
        return list(names)

    def links_read(self) -> dict[str, dict[str, object]]:
        """How each other dataset it reads a column of is linked, by the dataset's name."""
        read = set(self.columns_read())
        return {dataset: link for dataset, link in self.links.items()
                if read & sources_of_link(link).keys()}

    def home(self) -> _DatasetRead:
        """What the script reads of the Target's own dataset: with its own columns, those that
        match its rows to another's."""
        links = self.links_read().values()
        linked = set().union(*map(sources_of_link, links))
        wanted = [name for name in self.columns_read() if name not in linked]
        return _DatasetRead(
            name=self.dataset, used=self.dataset_used, columns=self.columns,
            wanted=list(dict.fromkeys(chain(wanted, *map(columns_matched_by, links)))))

    def linked_datasets(self) -> list[_DatasetRead]:
        """What the script reads of each other dataset."""
        read = self.columns_read()
        datasets = []
        for dataset, link in self.links_read().items():
            sources = sources_of_link(link)
            wanted = [sources[name] for name in read if sources.get(name) is not None]
            datasets.append(_DatasetRead(
                name=dataset, used=self.linked_used[dataset],
                columns=self.linked_columns.get(dataset, {}), is_linked=True,
                wanted=list(dict.fromkeys([*linked_columns_matched_by(link), *wanted]))))
        return datasets

    def types_read_of(self, names: list[str]) -> dict[str, str]:
        """The type explore read each of the columns `names` as."""
        for name in names:
            if name not in self.columns:
                _refuse_short_log(f"how its column {name} is read or made", "column_read")
        return {name: self.columns[name]["read_as"] for name in names}

    def categories_cut(self) -> list[str]:
        """Each category it reads, or an interaction it reads is made from, that is cut to its
        most common levels. A feature is made from every level, and a Bayesian network reads
        them all."""
        if self.is_network:
            return []
        read = {*self.predictors(), *chain.from_iterable(
            made["sources"] for made in self.interactions_read().values())}
        return [name for name in self.levels_kept if name in read]


def _dataset_used_in(followed: list[LogRow], dataset: str) -> dict[str, object]:
    """What the rows `followed` for a model say of how the run read `dataset`."""
    about = [row for row in followed if row.dataset == dataset]
    return _one_row(about, "dataset_used").parameters


def replayed_model_of(rows: list[LogRow], model: str) -> ReplayedModel:
    """What the run log's `rows` hold of the model `model`, by its identifier."""
    return _replayed_model_in(_logged_rows(rows), model)


def _replayed_model_in(rows: list[LogRow], model: str) -> ReplayedModel:
    """`replayed_model_of`, from `rows` that `_logged_rows` gave."""
    followed = follow_model(rows, model)
    fitted = _one_row(followed, "model_fitted")
    target_read = _one_row(followed, "target_read")
    # A run can read several datasets. The Target's row names the one that gives its rows.
    home = target_read.dataset
    links, linked_columns = {}, {}
    constants = _one_row(followed, "constants_used").parameters
    by_column: dict[str, dict[str, dict[str, object]]] = {
        "column_read": {}, "feature_made": {}, "interaction_made": {}, "levels_kept": {}}
    fills = {}
    for row in followed:
        if row.action == "fill_chosen":
            fills[row.column] = {"how": row.answer,
                                 "indicator": row.parameters.get("indicator")}
        if row.action == "link_used" and row.parameters.get("onto") == home:
            links[row.dataset] = row.parameters
        if row.action == "column_read" and row.dataset != home:
            linked_columns.setdefault(row.dataset, {})[row.column] = row.parameters
        elif row.action in by_column:
            by_column[row.action][row.column] = row.parameters
    # A models step that ran again can log its scores after the Confirmation part's.
    scored = {row.parameters["part"]: row.parameters["scores"]
              for row in followed if row.action == "model_scored"}
    scores = []
    for part in PARTS:
        scores += scored.get(part, [])
    branches = [row.parameters["branch"] for row in followed if row.action == "model_tried"]
    return ReplayedModel(
        name=fitted.model, target=fitted.target, dataset=target_read.dataset,
        fitted=fitted.parameters, target_read=target_read.parameters,
        dataset_used=_dataset_used_in(followed, home),
        constants=constants["constants"], versions=constants["versions"],
        columns=by_column["column_read"], features=by_column["feature_made"], fills=fills,
        interactions=by_column["interaction_made"],
        levels_kept=by_column["levels_kept"], scores=scores, links=links,
        linked_used={dataset: _dataset_used_in(followed, dataset) for dataset in links},
        linked_columns=linked_columns, branch=branches[0] if branches else "",
        sets=[row.parameters["set"] for row in followed if row.action == "set_frozen"],
        raw_statistics=_raw_statistics_in(followed, list(scored)))


def _raw_statistics_in(followed: list[LogRow], parts: list[str]
                       ) -> dict[str, dict[str, object]]:
    """The counts and sums behind a model's published scores, for each of the `parts` that has
    them, from the rows `followed` to it: those of the standard policy, which the scores are
    of."""
    found = {}
    for row in followed:
        kept = row.parameters
        if row.action == "statistics_kept" and kept["policy"]["name"] == STANDARD.name:
            found[kept["part"]] = {name: kept[name] for name in ("rows", "raw", "weighted")}
    return {part: found[part] for part in PARTS if part in parts and part in found}


def _replayed_models_in(rows: list[LogRow]) -> dict[str, ReplayedModel | str]:
    """`replayed_model_of` each model the run log's `rows` hold, by name, or why the log can't
    give it, as the end of a sentence. Each reads its own rows and those of its Target and the
    run, never those of every other model."""
    held: dict[tuple[str, str], list[LogRow]] = {}
    for row in _logged_rows(standing_rows(rows)):
        held.setdefault((row.target, row.model), []).append(row)
    models = {}
    for (target, name), own in held.items():
        numbers = [row.parameters["fit"] for row in own
                   if row.action == "model_fitted" and "fit" in row.parameters]
        if any(row.action == "model_fitted" for row in own):
            shared = [*held.get(("", ""), []), *held.get((target, ""), [])]
            tried = chain.from_iterable(held.get((target, numbered_name_of(number)), [])
                                        for number in numbers)
            models[name] = made_or_reason(_replayed_model_in, [*shared, *own, *tried], name)
    return models


def _one_row(rows: list[LogRow], action: str) -> LogRow:
    """The row of `action` in `rows`, which made one model, refused where there is none."""
    found = [row for row in rows if row.action == action]
    if not found:
        _refuse_short_log(_ROWS_NEEDED[action], action)
    return found[-1]


def reason_without_script_of(model: ReplayedModel) -> str | None:
    """Why `model` can't have a Replay script, as the end of a sentence, or None where it
    can."""
    reason = _reason_in_the_fit_of(model)
    if reason is not None:
        return reason
    for name, feature in model.features_read().items():
        if feature["kind"] not in _FEATURE_STEPS:
            return f"it reads the feature {name}, which a script can't make yet"
    for name, made in model.interactions_read().items():
        if made["operation"] not in _INTERACTION_STEPS:
            return f"it reads the interaction {name}, which a script can't make yet"
    home = model.home()
    for read in (home, *model.linked_datasets()):
        if not read.used["sources"] and read.is_linked:
            return (f"it reads columns of {read.name}, which was prepared before EDA Helper "
                    "0.6 and doesn't say which Raw data rows it came from. Run prepare again "
                    "on that data, then explore again")
        for name in read.wanted:
            is_predictor = read is home and name in model.predictors()
            change = _change_no_script_makes(read, name, is_predictor=is_predictor)
            if change is not None:
                return f"it needs {name}, which a script can't make yet: {change}"
    return None


def _reason_in_the_balance_of(class_balance: str) -> str | None:
    """`reason_without_script_of`, from the class balance of a fit. The search offers none that
    a script can't do, so this holds for one added to it later."""
    if class_balance in ("none", *OVERSAMPLING):
        return None
    return f"its classes were balanced by {class_balance!r}, which a script can't do yet"


def _reason_in_the_fit_of(model: ReplayedModel) -> str | None:
    """`reason_without_script_of`, from how the model was fitted."""
    reason = _reason_in_the_balance_of(model.fitted["class_balance"])
    if reason is not None:
        return reason
    if model.row not in _FITS:
        return f"a script can't fit {model.row} yet"
    if not model.scores:
        return "the run gives it no score to check"
    return None


def _change_no_script_makes(dataset: _DatasetRead, name: str, *, is_predictor: bool
                            ) -> str | None:
    """What was done to the column `name` of `dataset` that a script can't do yet, as the
    Lineage words it, or None where a script can make it: read from the Raw data as its type
    and no more, or made by prepare, in a way of `_PREPARED_STEPS`, from columns that are.
    `is_predictor` where the model reads it as it is."""
    read = dataset.column(name)
    if read["sources"] and read.get("kind") not in _PREPARED_STEPS:
        return (f"prepare made it from {joined_as_list(read['sources'])}, and the log doesn't "
                "say how. Run prepare again, then explore on the new Clean dataset, and the "
                "log will")
    is_read = not read["sources"] and is_predictor
    for raw_name in dataset.raw_columns_of(name):
        raw = dataset.column(raw_name)
        if raw["changes"]:
            return "; ".join(change.removesuffix(".") for change in raw["changes"])
        kind = raw["type"].get("type")
        if kind is not None and kind not in (_READ_TYPES if is_read else _SOURCE_TYPES):
            return f"its type is {kind}"
        if "derived_set" in raw:
            return (f"it is a column of the Derived set {raw['derived_set']}, made after "
                    f"prepare. For models that can have a script, run explore again on "
                    f"{dataset.name} without {raw['derived_set']} in the Run file's "
                    f"inputs.derived_sets and without {raw_name} among the Predictors")
        if kind is None or not (raw["is_in_dataset"] and read["is_in_dataset"]):
            return f"{dataset.name} doesn't hold it, so it was made after prepare"
    return None


# --- The steps --------------------------------------------------------------------------------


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
    return [_step("fit_hazards", predictors=model.predictors(),
                  types=model.types_read_of(model.predictors())),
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
    """The recipe of the model `model`, by its identifier, from the run log's `rows` alone; or,
    for a run of effects or experiment, that of the script `model` of its estimates."""
    recipes, _ = estimates_recipes_in(rows)
    if model in recipes:
        return recipes[model]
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
    counted = [_step("compare_raw_statistics")] if model.raw_statistics else []
    return {"version": RECIPE_VERSION, **model.recipe_head(),
            "steps": [*_data_steps_of(model), *_fit_steps_of(model), *counted, scored],
            "published": model.scores, "raw_statistics": model.raw_statistics,
            "versions": model.versions}


def _recipe_or_reason_of(model: ReplayedModel) -> dict[str, object] | str:
    """The recipe of `model`, or why it can't have one."""
    reason = reason_without_script_of(model)
    return recipe_of(model) if reason is None else reason


def _data_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps of `model` from the Raw data to the rows it is fitted on."""
    home, target = model.home(), model.target
    units = {}
    if model.reads_units_of_copies():
        units["split_unit"] = f"{SPLIT_UNIT}{target}"
    file = {"sources": list(home.used["sources"]),
            "clean_dataset": home.name if home.used["is_one_of_several"] else None}
    read_by = rows_mark_of(target, model.fitted["row"])
    baseline_read_by = rows_mark_of(target)
    of_category = []
    if model.is_of_category:
        # Its baseline is its own search's, so it read the same rows.
        read_by = baseline_read_by = category_rows_mark_of(target)
        of_category = [_step("keep_branch_rows", **file, branch_by=f"{BRANCH_BY}{target}",
                             branch=number_of_branch(model.branch))
                       | {"note": f"These are the rows where {model.fitted['segment_rule']}."}]
    split = _step("read_split", **file, left_out=home.used["has_left_out"],
                  weighted=home.used["has_weights"], read_by=read_by,
                  baseline_read_by=baseline_read_by, **units)
    if units:
        split["note"] = ("Prepare kept rows that are exact copies of each other as one Unit, "
                         "so `split_unit` names the file's column that numbers the Units.")
    return [split, *of_category, *_column_steps_of(home), *_linked_steps_of(model),
            *_made_steps_of(model), *_row_steps_of(model)]


def _column_steps_of(dataset: _DatasetRead) -> list[dict[str, object]]:
    """The steps that read what a model needs of `dataset` from its Raw data, and make what
    prepare made of it."""
    read = _step("read_columns", sources=dataset.used["sources"], clean_dataset=dataset.name,
                 columns={name: dataset.column(name)["type"]
                          for name in dataset.raw_columns()})
    return [*_cleaning_steps_of(dataset), read, *_prepared_steps_of(dataset)]


def _linked_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps that read each other dataset `model` reads, as those of its own dataset were,
    each marked `of_linked`, and then its values onto the Target's rows."""
    read = set(model.columns_read())
    steps = []
    for dataset in model.linked_datasets():
        link = model.links[dataset.name]
        rows = _step("read_linked_rows", sources=list(dataset.used["sources"]),
                     clean_dataset=dataset.name)
        steps += [rows, *(step | {"of_linked": True} for step in _column_steps_of(dataset))]
        last_values = {source: name for source, name in link["columns"].items()
                       if name in read}
        # The step names each of these only where the link has it.
        optional_parameters = {
            "rows_on_a_date": link["rows_on_a_date"],
            "outcome_time": link["outcome_time"], "earlier_cutoff": link["earlier_cutoff"],
            "last_values": last_values,
            "levels_kept": {source: kept for source, kept in link["levels_kept"].items()
                            if source in last_values},
            "summaries": {name: made for name, made in link["summaries"].items()
                          if name in read}}
        steps.append(_step("add_linked_columns", dataset=dataset.name, keys=link["keys"],
                           known_at=link["known_at"], rows_that_read=link["rows_that_read"],
                           **{name: value for name, value in optional_parameters.items()
                              if value}))
    return steps


def _cleaning_steps_of(dataset: _DatasetRead) -> list[dict[str, object]]:
    """The step that loads the packet's copy of each Cleaning script prepare ran on the Raw data
    of `dataset`; none where it ran none."""
    used = dataset.used
    if not used["cleaning_scripts"]:
        return []
    folder = CLEANING_FOLDER
    if used["is_one_of_several"]:
        folder = f"{CLEANING_FOLDER}/{dataset.name}"
    scripts = {source: {"file": f"{folder}/{ran['script']}", "sha256": ran["sha256"]}
               for source, ran in used["cleaning_scripts"].items()}
    return [_step("load_cleaning_scripts", scripts=scripts)]


def _prepared_steps_of(dataset: _DatasetRead) -> list[dict[str, object]]:
    """The step of each column prepare made that a model reads of `dataset`, those of one kind
    together, and of those, each power a person gave after those they accepted."""
    kinds = list(_PREPARED_STEPS)
    made = {name: dataset.column(name) for name in dataset.wanted
            if dataset.column(name)["sources"]}
    steps = []
    for name, each in sorted(made.items(), key=lambda item: (
            kinds.index(item[1]["kind"]), item[1]["settings_from"] == PERSON)):
        step = _PREPARED_STEPS[each["kind"]].step_of(each, [name])
        if each["kind"] in _POWER_KINDS:
            step["note"] = _POWER_FROM[each["settings_from"]]
        steps.append(step)
    return steps


def _made_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps that make what explore made for `model`: its features, from the columns as they
    were read, then its categories cut to their top levels, its fills, and its interactions of
    the columns filled."""
    features, fills = _feature_steps_of(model), model.fills_read()
    interactions = model.interactions_read()
    interaction_columns = {name for name, each in model.interactions.items()
                           if each["name"] in interactions}
    first_fills = [_fill_step_of(model, name, how) for name, how in fills.items()
                   if name not in interaction_columns]
    if features:
        for step in first_fills:
            step["note"] = ("The steps above come first, so that they read each column as it "
                            "was, with its missing values missing.")
    cuts = [_step("keep_top_levels", name=name, levels=model.levels_kept[name]["levels"],
                  other=model.levels_kept[name]["other"]) for name in model.categories_cut()]
    steps = [*features, *cuts, *first_fills,
             *(_interaction_step_of(model, each) for each in interactions.values()),
             *(_fill_step_of(model, name, how) for name, how in fills.items()
               if name in interaction_columns)]
    units = {feature["settings"]["unit"] for feature in model.features_read().values()
             if "unit" in feature["settings"]}
    if fills or interactions or units or any("fill" in step["parameters"] for step in features):
        unit_columns = {"unit": model.target_read["unit_key"]}
        if units and not model.reads_units_of_copies():
            (unit_columns["split_unit"],) = units
        steps.insert(0, _step("note_targets_and_units", target=model.target, **unit_columns))
    return steps


def _fill_step_of(model: ReplayedModel, name: str, how: str) -> dict[str, object]:
    """The step that fills `name`. It marks the rows filled unless a feature of `model`, or a
    column prepare made, is that mark already, so a script makes the column once."""
    if model.fills[name].get("indicator") in {*model.features_read(), *model.columns_read()}:
        return _step("fill_missing", name=name, how=how, mark=False)
    return _step("fill_missing", name=name, how=how)


def _feature_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The step of each feature behind the Predictors of `model`, once each. No feature is made
    from another, so those of one function follow each other."""
    kinds = list(_FEATURE_STEPS)
    feature_by_names = {tuple(feature["names"]): feature
                        for feature in model.features_read().values()}
    steps = []
    for names, feature in sorted(feature_by_names.items(),
                                 key=lambda each: kinds.index(each[1]["kind"])):
        fill = {}
        source = feature["sources"][0]
        if feature["fills_its_source"] and source in model.fills:
            fill["fill"] = model.fills[source]["how"]
        steps.append(_FEATURE_STEPS[feature["kind"]].step_of(feature, list(names), **fill))
    functions = list(dict.fromkeys(step["function"] for step in steps))
    return sorted(steps, key=lambda step: functions.index(step["function"]))


def _interaction_step_of(model: ReplayedModel, made: dict[str, object]) -> dict[str, object]:
    """The step that makes the interaction the log's `made` describes."""
    made_step = _INTERACTION_STEPS[made["operation"]]
    if made["operation"] == COMBINED and made["settings"]["is_target_mean"]:
        made_step = _COMBINED_MEANS
    if made["operation"] != FITTED_TREE_RULE:
        powers = {}
        if made["settings"].get("straightened"):
            powers = {"straightened": made["settings"]["straightened"],
                      **_power_seed_of(model)}
        return made_step.step_of(made, [made["name"]], **powers)
    # A rule's conditions name its sources.
    made = made | {"sources": []}
    if made["settings"].get("use_prepared_inputs", True):
        step = _POOLED_RULE.step_of(made, [made["name"]],
                                    unpooled=_bins_among(model, model.names_behind()),
                                    features=made["run_made_features"])
    else:
        step = made_step.step_of(made, [made["name"]])
    return step | {"note": _RULE_FROM[made["tried_by_the_search"]]}


def _bins_among(model: ReplayedModel, names: list[str]) -> list[str]:
    """Which of `names` are ranges the run cut from a number."""
    return [name for name in names if name in model.features_read()
            and model.features[name]["kind"] == "quantile bins"]


def _power_seed_of(model: ReplayedModel) -> dict[str, object]:
    """The `seed` of the sample that `model`'s powers were fitted on; none where its run log
    says they read every Training row, as it does from version 0.7."""
    if "power_rows" in model.constants:
        return {}
    return {"seed": model.constants["seed"]}


def _row_steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps that make the rows `model` is fitted on from its columns. The ranges the run
    cut, and the interactions and sets of flags its search tried, keep every level."""
    unit, predictors = model.target_read["unit_key"], model.predictors()
    if model.follow_up:
        return [_step("follow_units", time_to_event=model.follow_up, unit=unit,
                      predictors=predictors, types=model.types_read_of(predictors))]
    # The models pool a category's levels another way once explore has made any Predictor.
    has_made = not model.is_network and model.fitted["run_made_predictors"]
    tested = []
    if not model.is_network:
        made = model.features_read()
        tested = [name for name in predictors
                  if (name in model.interactions
                      and model.interactions[name]["tried_by_the_search"])
                  or (name in made and made[name]["kind"] == FLAGS_TOGETHER)]
    steps = [_step("prepare_rows", target=model.target,
                   target_type=model.target_read["target_type"], unit=unit,
                   predictors=predictors, unpooled=_bins_among(model, predictors),
                   features=has_made, **({"tested": tested} if tested else {}))]
    if tested:
        steps[0]["note"] = ("`tested` are the interactions and sets of flags the search tried "
                            "and this model reads, which keep every level.")
    # A run log of an earlier version names no column straightened, as none was.
    straightened = model.fitted.get("straightened")
    if straightened:
        steps.append(_step("straighten_columns", predictors=straightened,
                           **_power_seed_of(model)))
    if model.fitted["class_balance"] != "none":
        constants = model.constants
        steps.append(_step("balance_classes", predictors=predictors,
                           method=model.fitted["class_balance"],
                           neighbours=constants["smote_neighbours"], seed=constants["seed"],
                           working_bytes=constants["balance_bytes"]))
    return steps


# --- The numbers of every Workflow but explore ------------------------------------------------


def estimates_recipes_in(rows: list[LogRow]) -> tuple[dict[str, dict[str, object]],
                                                      dict[str, str]]:
    """The recipe of each script of the estimates in the run log's `rows`, by the script's name,
    and why each of the others can't be made, as the end of a sentence. Both are empty for a run
    of prepare or explore."""
    recipes, reasons = {}, {}
    for name, estimates in (estimates_in(rows) | workflow_estimates_in(rows)).items():
        made = estimates
        if isinstance(estimates, Estimates):
            made = made_or_reason(_estimates_recipe_or_reason_of, estimates)
        if isinstance(made, str):
            reasons[name] = made
        else:
            recipes[name] = made
    return recipes, reasons


def _read_of(estimates: Estimates, dataset: DatasetNeeded) -> _DatasetRead:
    """What the script of `estimates` reads of `dataset`."""
    return _DatasetRead(name=dataset.name, used=dataset.used,
                        columns=dataset.columns, wanted=dataset.wanted)


def _reason_against(estimates: Estimates) -> str | None:
    """Why `estimates` can't have a script, as the end of a sentence, or None where they can."""
    if not estimates.published:
        return "the run gives it no number to check"
    for dataset in estimates.datasets:
        if not dataset.used["sources"]:
            # With no Raw data to start from, the Clean dataset holds each column as it is.
            continue
        for name in dataset.wanted:
            change = _change_no_script_makes(_read_of(estimates, dataset), name,
                                             is_predictor=False)
            if change is not None:
                return f"it needs {name}, which a script can't make yet: {change}"
    return None


def _estimates_recipe_or_reason_of(estimates: Estimates) -> dict[str, object] | str:
    """The recipe of `estimates`, or why they can't have one."""
    reason = _reason_against(estimates)
    return _estimates_recipe_of(estimates) if reason is None else reason


def _where_it_starts(steps: Sequence[dict[str, object]]) -> str:
    """Where a script of these `steps` starts, in words: from the Raw data, or from each Clean
    dataset whose Raw data rows the run doesn't name, and why."""
    unknown = sorted({step["parameters"]["clean_dataset"] for step in steps
                      if step["function"] == "read_clean_rows"})
    if not unknown:
        return "It starts from the Raw data, and cleans it again."
    named, datasets, they, them = joined_as_list(unknown), "Clean dataset", "it", "it"
    if len(unknown) > 1:
        datasets, they, them = "Clean datasets", "they", "them"
    why = f"the run doesn't say which Raw data rows {they} came from"
    if any(step["function"] == "read_dataset_rows" for step in steps):
        return (f"It starts from the Raw data, except for {named}: {why}, so the script reads "
                f"{them} as prepare left {them} and doesn't check that cleaning.")
    return (f"It starts from the {datasets} {named}, since {why}. So it doesn't check how "
            "prepare cleaned the data.")


def _estimates_recipe_of(estimates: Estimates) -> dict[str, object]:
    """The recipe of `estimates`, one `_reason_against` finds nothing against."""
    steps = [*estimates.before]
    for dataset in estimates.datasets:
        steps += [*_reading_steps_of(_read_of(estimates, dataset), dataset), *dataset.steps]
    about = estimates.about | {"starts": _where_it_starts(steps)}
    return {"version": RECIPE_VERSION, "model": estimates.name, "about": about,
            "steps": [*steps, *estimates.after], "published": estimates.published,
            "versions": estimates.versions}


def _reading_steps_of(read: _DatasetRead, dataset: DatasetNeeded) -> list[dict[str, object]]:
    """The steps that read the rows and columns a script needs of `dataset`, as `read` says it:
    from its Raw data, or from the Clean dataset where the run doesn't say which rows it came
    from."""
    used = dataset.used
    rows_read: dict[str, object] = {"left_out": used["has_left_out"]}
    if dataset.has_split_units:
        rows_read["split_units"] = True
    if used["sources"]:
        types = {name: read.column(name)["type"] for name in read.raw_columns()}
        steps = [_step("read_dataset_rows", sources=list(used["sources"]),
                       clean_dataset=dataset.name if used["is_one_of_several"] else None,
                       **rows_read), *_column_steps_of(read)]
    else:
        # Such a Clean dataset can say only how the run read a column.
        types = {name: read.column(name)["type"] or {"type": read.column(name)["read_as"]}
                 for name in dataset.wanted}
        steps = [_step("read_clean_rows", clean_dataset=dataset.name, **rows_read),
                 _step("read_clean_columns", clean_dataset=dataset.name,
                       columns=dataset.wanted)]
    if dataset.takes_newer_rows:
        # Before the steps that make prepare's columns, so that they make the newer rows' too.
        functions = [step["function"] for step in steps]
        place = 1 + max(functions.index(name) for name in ("read_columns", "read_clean_columns")
                        if name in functions)
        steps.insert(place, _step("add_newer_rows", types=types))
    return steps


# --- The files and what is said of them -------------------------------------------------------


def _write_recipes(packet: Path, recipes: dict[str, dict[str, object]]
                   ) -> tuple[list[str], dict[str, str]]:
    """Write to `packet` each of `recipes`, by its script's name, and the two files built from
    it. Return the scripts' file names, and why each that was refused has none, by name: its
    recipe stays, for a Toolbox that can build it."""
    folder = packet / REPLAY_FOLDER
    scripts, reasons = [], {}
    for name, content in recipes.items():
        folder.mkdir(exist_ok=True)
        recipe = folder / f"{content['model']}.json"
        recipe.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8",
                          newline="\n")
        written = made_or_reason(write_script, recipe)
        if isinstance(written, str):
            reasons[name] = written
        else:
            scripts.append(written[0].name)
    return scripts, reasons


def _write_replay_files(packet: Path, models: dict[str, ReplayedModel | str],
                        about_log: str = "") -> dict[str, str]:
    """Write to `packet` the recipe and the two files of the Replay script of each of
    `models`, by name, that can have one, and a README that says what the run log is
    (`about_log`), how to run the scripts and why each of the other models has none. Return
    those reasons. A model the log couldn't give is its reason."""
    reasons = {}
    recipes = {}
    for name, model in models.items():
        made = model
        if isinstance(model, ReplayedModel):
            made = made_or_reason(_recipe_or_reason_of, model)
        if isinstance(made, str):
            reasons[name] = made
        else:
            recipes[name] = made
    scripts, refused = _write_recipes(packet, recipes)
    reasons |= refused
    (packet / README_FILE).write_text(_readme_of(scripts, reasons, about_log),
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

It doesn't need EDA Helper. The Toolbox hasn't run it, so running it is a check of its own.
Where prepare ran a Cleaning script, it
runs the copy in this packet's `cleaning` folder. A script's name gives the model's number in
the run, which its Model card and the Leaderboard give beside its full name. A script opens with
that full name, and `model-register.csv` lists every model the run tried by its number.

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
   needs. "Not reproduced" means that the script couldn't go on, and the line says what is
   missing. Otherwise the line says what differs. The table above it gives each score
   both ways. In the functions file, the function that works a score out says what it is:
   `number_scores_of`, `follow_up_scores_of` for the time until an event, or for classes
   `class_scores_of` and `every_class_scores_of`. A model of the time until an
   event has no Confirmation score, and its script says so.

The script writes the same result to a `-result.json` file beside itself. It never changes your
data. If a Raw data file or a Cleaning script isn't found or can't be used, it starts from the
Clean dataset that prepare made with it and says so.
Python also makes a `__pycache__` folder there. Delete it before you share this folder, since it
can hold the name of the folder you ran the script in.

The `.json` file of the script's name is its recipe: the list of steps both files were built
from.
"""
_README_WAITING = """
## Models with no Replay script

A Replay script makes a model and its scores again without EDA Helper. These models have none:

"""
# The same for a run of any other Workflow: how to run a script, but for the commands, what each
# script makes (`_WHAT_EACH_MAKES`), what those numbers are called (`_noun_of`) and what else
# the script can do (`_ALSO`), and what comes before those that have none.
_README_ESTIMATES = """
## Check the {noun} with a Replay script

{what_each_makes}

It doesn't need EDA Helper. The Toolbox hasn't run it, so running it is a check of its own.

1. Open a terminal in this folder, with Python 3.12 or newer, numpy, pandas, SciPy, scikit-learn
   and statsmodels installed. `requirements.txt` lists the versions the run used. The script
   also runs on others, and names each one it needs that differs.
2. Run the script. It is two files: the script, which has every step in order, and the file it
   takes its functions from, whose name ends in `_functions.py`. Keep the two together.

{commands}
{others}
   If you copied this folder out of its Study, add the Study's folder at the end, in quotes,
   such as `python {folder}/{first} "C:/work/my study"`.
3. Read the last line. "matches" alone means that every number is within 1 part in 1,000,000 of
   the published one, on the same Raw data and the same versions of Python and the packages it
   needs. "Not reproduced" means that the script couldn't go on, and the line says what is
   missing. Otherwise the line says what differs, or what the run didn't record, such as which
   Raw data rows a Clean dataset came from. The table above it gives each number both ways,
   under its name in the run log: `run-log-actions.csv` says what each name means.

{also}The script opens by naming what it doesn't make again. It writes the same result to a
`-result.json` file beside itself, and never changes your data. If a Raw data file or a Cleaning
script isn't found or can't be used, it starts from the Clean dataset that prepare made with it
and says so. Python also makes a `__pycache__` folder there. Delete it before you share this
folder, since it can hold the name of the folder you ran the script in.

The `.json` file of the script's name is its recipe: the list of steps both files were built
from.
"""
_WHAT_EACH_MAKES = {
    "effects": """\
Each Target has a Replay script, `effects-` and the Target's name.
{starts}

It builds the row for each Unit again, holds fixed what each graph says to, makes each estimate
listed below again, and compares it with the one the Report gives:

{covered}

It doesn't make these again:

{not_covered}

It lists the columns held fixed for each exposure, with the run log's reason for each. A test of
whether an effect depends on another column names the columns it holds fixed, which are its own
estimate's, and the log gives no reasons there. An estimate is an effect only if the graph is
right, and a script can't check that.""",
    "experiment": """\
The run has one Replay script.
{starts}

It checks the groups, fits each Target's model, makes each estimate listed below again, and
compares it with the one the Report gives:

{covered}

It doesn't make these again:

{not_covered}"""} | {workflow: f"""\
The run has one Replay script.
{{starts}}

It makes the numbers and tables listed below again, and compares each with the Report's. It
doesn't make every number of the Report: what it leaves out is listed after them.

{{covered}}

It doesn't make these again:

{{not_covered}}

The tables it makes again are in `{REPLAY_FOLDER}/{workflow}-tables`, each under the name of the
one in this packet's `table` folder. "matches" is said of each of their cells too."""
                    for workflow in WORKFLOWS_TABULATING}
_ALSO = {FORECAST: f"""\
**To forecast on from newer weeks,** name a CSV file of the newer rows after the script, with
the columns that `types` lists in the script, written as the Raw data has them:

       python {REPLAY_FOLDER}/{FORECAST}.py newer.csv

The script adds each week after the run's last one to the series, says how many came in and
names any with no row, fits each method the run kept to every week, and writes the weeks ahead
to `{REPLAY_FOLDER}/{NEWER_FILE}`. If the run's last week wasn't over, the
script makes it again from the Study's rows and the newer ones, and a row that is in both counts
once. A week whose rows don't make it whole, such as the file's newest one before it is over, is
left out, and the script says so first. The newer weeks aren't used to choose the method again
or to check it, so make a new run once much has come in. After the verdict, the last line says
whether the newer weeks were used, and if not, why.

"""}
_README_NO_ESTIMATES = """
## {title} with no Replay script

A Replay script makes {noun} again without EDA Helper. These have none:

"""


def _noun_of(workflow: str) -> str:
    """What the numbers a script of `workflow` makes again are called."""
    return "numbers" if workflow in WORKFLOWS_TABULATING else "estimates"


def _what_each_makes(recipes: dict[str, dict[str, object]], workflow: str) -> str:
    """What the scripts of `recipes` start from, make again and leave out, for a README."""
    covered, not_covered, steps = {}, {}, []
    for recipe in recipes.values():
        covered |= dict.fromkeys(recipe["about"]["covered"])
        not_covered |= dict.fromkeys(recipe["about"]["not_covered"])
        steps += recipe["steps"]
    return _WHAT_EACH_MAKES[workflow].format(
        starts=_where_it_starts(steps), covered=listed(covered),
        not_covered=listed(not_covered))


def _readme_of_estimates(scripts: list[str], recipes: dict[str, dict[str, object]],
                         reasons: dict[str, str], workflow: str) -> str:
    """The packet's README for a run of `workflow`, any but prepare or explore: what the run log
    is, what each of `scripts` makes, by its recipe in `recipes`, how to run it, and why each
    name in `reasons` has none."""
    text = _README_OPENING + about_the_log(workflow)
    if scripts:
        commands, others = _commands_of(scripts, "each Target")
        text += _README_ESTIMATES.format(
            what_each_makes=_what_each_makes(recipes, workflow),
            commands=commands, others=others, folder=REPLAY_FOLDER, first=scripts[0],
            noun=_noun_of(workflow), also=_ALSO.get(workflow, ""))
    if reasons:
        noun = _noun_of(workflow)
        text += (_README_NO_ESTIMATES.format(noun=noun, title=noun.capitalize())
                 + _reason_lines_of(reasons))
    return text


def _reason_lines_of(reasons: dict[str, str]) -> str:
    """Why each name in `reasons` has no script, a line of a list each."""
    return "".join(f"- `{name}` {_HAS_NONE} {reason}.\n" for name, reason in reasons.items())


def _commands_of(scripts: list[str], what_each_is: str) -> tuple[str, str]:
    """The commands that run the first of `scripts`, and what is said of the rest, one for
    `what_each_is`."""
    commands = "\n".join(f"       python {REPLAY_FOLDER}/{script}"
                         for script in scripts[:_MOST_NAMED])
    if len(scripts) <= _MOST_NAMED:
        return commands, ""
    return commands, (f"\n   The `{REPLAY_FOLDER}` folder holds {len(scripts)} scripts, one "
                      f"for {what_each_is}. Run any of them the same way.\n")


def _readme_of(scripts: list[str], reasons: dict[str, str], about_log: str) -> str:
    """The packet's README: what the run log is (`about_log`), what each of `scripts` does and
    how to run it, and why each model in `reasons` has none."""
    text = _README_OPENING + about_log
    if scripts:
        text += _readme_scripts_of(scripts)
    if reasons:
        text += _README_WAITING + _reason_lines_of(reasons)
    return text


def _readme_scripts_of(scripts: list[str]) -> str:
    """The README's section on running each of `scripts`."""
    commands, others = _commands_of(scripts, "each model")
    return _README_SCRIPTS.format(commands=commands, others=others, folder=REPLAY_FOLDER,
                                  first=scripts[0])


def _replay_html(models: dict[str, ReplayedModel | str], reasons: dict[str, str],
                older_datasets: list[str], links: ReportLinks) -> str:
    """The Report's paragraph on Replay scripts: which of `models` have one, why each in
    `reasons` has none, with the models of one reason named together, and what to do about
    `older_datasets`, prepared before a script could be written."""
    if not (models or older_datasets):
        return ""
    sentences = ["A Replay script makes a model and its scores again without EDA Helper, and "
                 "compares them with this Report's."]
    ready = [name for name in models if name not in reasons]
    if ready:
        files = [model.file_name if isinstance(model, ReplayedModel) else name
                 for name, model in models.items() if name not in reasons]
        named = [f"{PACKET_FOLDER}/{REPLAY_FOLDER}/{file}.py" for file in files]
        if len(ready) <= _MOST_NAMED:
            held = f"{joined_as_list(ready)}: {joined_as_list(named)}"
        else:
            held = (f"each of {len(ready)} models, named by its model's number, such as "
                    f"{named[0]}")
        sentences.append(f"The Data packet has one for {held}. The packet's {README_FILE} says "
                         "how to run one. Each is two files: the script, which is the one to "
                         "read, and the functions it calls. The Toolbox hasn't run any, so "
                         "running one is a check of its own. Where "
                         "one says that its scores match, they follow from the data and the "
                         "run's choices. That doesn't show that the choices were good ones.")
    names_lacking: dict[str, list[str]] = {}
    for name, reason in reasons.items():
        names_lacking.setdefault(reason, []).append(name)
    for reason, names in names_lacking.items():
        has_none = _HAS_NONE if len(names) == 1 else _HAS_NONE.replace("has", "have", 1)
        sentences.append(f"{joined_as_list(names)} {has_none} {reason}.")
    if older_datasets:
        named = joined_as_list(older_datasets)
        sentences.append(
            f"No model fitted on {named} has a Replay script, because that data was "
            "prepared before EDA Helper 0.6 and doesn't say which Raw data rows it came from. "
            "To get a Replay script for it, run prepare again and then explore again.")
    return (f"<p>{escaped_text(' '.join(sentences))} "
            f"{guide_link(GUIDE_ENTRY, links, fallback='')}</p>")


def script_text_of(links: ReportLinks, name: str) -> str:
    """What the Report says of the script `name` where it shows the estimates it makes: how to
    run it, or why there is none. No text for a run with no log, whose opening says so."""
    if links.log is None:
        return ""
    recipes, reasons = _estimates_scripts_of(links)
    if name in recipes:
        return ("To check the numbers it covers, run "
                f"{PACKET_FOLDER}/{REPLAY_FOLDER}/{name}.py, a Replay script that makes them "
                "again without EDA Helper. It doesn't make "
                "every number of this Report: it opens by listing those it makes and those it "
                f"doesn't. {recipes[name]['about']['starts']} The packet's {README_FILE} says "
                "how to run it. The Toolbox hasn't run it, so running it is a check of its "
                "own.")
    if name in reasons:
        return f"{name} {_HAS_NONE} {reasons[name]}."
    return ""


def script_parts(links: ReportLinks, name: str) -> list[Part]:
    """The section on how to check a run's numbers by its Replay script `name`, or why it has
    none; no section for a run with no log."""
    script = script_text_of(links, name)
    if not script:
        return []
    return [Part(key="replay-script", heading="Check these numbers",
                 body=f"<p>{escaped_text(script)}</p>")]


def _estimates_scripts_of(links: ReportLinks) -> tuple[dict[str, dict[str, object]],
                                                       dict[str, str]]:
    """The recipe of each script of estimates the run in `links` wrote, by the script's name,
    and why each of the others has none."""
    recipes, _ = estimates_recipes_in(links.log)
    reasons = links.no_script.get(REPLAY_FOLDER, {})
    return {name: recipe for name, recipe in recipes.items() if name not in reasons}, reasons


def scripts_text_of(links: ReportLinks) -> list[str]:
    """What the Report says of the scripts of a run's estimates: which there are and how to run
    one, then why each of the others can't be made. None for a run of a Workflow that estimates
    nothing."""
    if links.workflow not in (*WORKFLOWS_ESTIMATING, *WORKFLOWS_TABULATING):
        return []
    return _paragraphs_on_scripts(*_estimates_scripts_of(links))


def _paragraphs_on_scripts(recipes: dict[str, dict[str, object]], reasons: dict[str, str]
                           ) -> list[str]:
    """`scripts_text_of`, from the `recipes` of the scripts there are and the `reasons` of the
    others."""
    paragraphs = []
    if recipes:
        noun = _noun_of(next(iter(recipes)))
        named = [f"{PACKET_FOLDER}/{REPLAY_FOLDER}/{name}.py" for name in recipes]
        one, each, unrun = "one", "Each", "any, so running one"
        if len(named) == 1:
            one, each, unrun = "it", "It", "it, so running it"
        paragraphs.append(
            f"A Replay script makes {noun} again without EDA Helper, and compares them with "
            "this Report's. It opens by listing which it makes again, and what it doesn't. The "
            "Data packet has "
            f"{joined_as_list(named)}. The packet's {README_FILE} says how to run {one}. "
            f"{each} is two files: the script, which is the one to read, and the functions it "
            f"calls. The Toolbox hasn't run {unrun} is a check of its own.")
    return paragraphs + [f"{name} {_HAS_NONE} {reason}." for name, reason in reasons.items()]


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


def category_rows_mark_of(target: str) -> str:
    """The column of `rows.csv` that marks the rows that the models of their own category's
    search read, for a `target` whose rows were split by a category."""
    return f"{MODELS_READ}{target}:own category"


def write_replay_scripts(packet: Path, rows: list[LogRow], links: ReportLinks, *,
                         workflow: str) -> str:
    """Write to `packet` its README, for a run of `workflow`, and the Replay script of each
    model the run log's `rows` hold that can have one, with its recipe. Return the Report's
    paragraph on the scripts, or no text where the run fitted no model, and leave in `links` why
    each model that has none hasn't. A run of any Workflow but prepare and explore gets a script
    for its other numbers instead."""
    if workflow in (*WORKFLOWS_ESTIMATING, *WORKFLOWS_TABULATING):
        recipes, reasons = estimates_recipes_in(rows)
        scripts, refused = _write_recipes(packet, recipes)
        reasons |= refused
        links.no_script[REPLAY_FOLDER] = reasons
        made = {name: recipe for name, recipe in recipes.items() if name not in refused}
        (packet / README_FILE).write_text(
            _readme_of_estimates(scripts, made, reasons, workflow),
            encoding="utf-8", newline="\n")
        text = " ".join(_paragraphs_on_scripts(made, reasons))
        if not text:
            return ""
        return (f"<p>{escaped_text(text)} {guide_link(GUIDE_ENTRY, links, fallback='')}</p>")
    models = {}
    older = {}
    # By name, since a models step that ran again logs only the fits that changed.
    for name, model in sorted(_replayed_models_in(rows).items()):
        if isinstance(model, ReplayedModel) and not model.dataset_used["sources"]:
            older[name] = model.dataset
        else:
            models[name] = model
    reasons = _write_replay_files(packet, models, about_the_log(workflow))
    links.no_script[REPLAY_FOLDER] = reasons | dict.fromkeys(older, PREPARED_BEFORE_SCRIPTS)
    return _replay_html(models, reasons, list(dict.fromkeys(older.values())), links)
