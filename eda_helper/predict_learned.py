"""What each step before a model learned from the Training rows, for a script that predicts new
rows without them: a fill's value, where a number is cut, the mean Target of a level. The run
log and the weights hold what was chosen and what the model itself learned, and none of this. So
the steps of the model's Replay script are run once more on the Clean dataset (`TrainingRows`),
and each that learns is put in place of by one that is given what it learned (`_LEARNED`)."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import predict_functions as functions
from . import replay_functions
from .artifacts import json_number_of
from .cache import exact_quantiles, read_column_index
from .features import CLIPPING_QUANTILES, _SPLINE_KNOT_COUNT
from .links import any_holds_only_dates
from .locations import fit_location_clusters
from .missing_data import MISSING_LEVEL, MISSING_LEVEL_FILL, _fill_value_of
from .model_cards import target_signal
from .replay_recipe import _step
from .replay_script import STEPS as REPLAY_STEPS
from .suite_models import CHANCE_TYPES, _cox_category_of, _pooled_predictors_of
from .suite_transforms import (lowest_above_zero_of, numbers_of, ranked_training_levels_of,
                               training_centers_of)
from .text_features import fit_bag_of_words, fit_tfidf

# --- What each step learned from the Training rows --------------------------------------------


@dataclass(frozen=True, kw_only=True)
class TrainingRows:
    """The rows one Target's models were fitted on, from its Clean dataset `folder`: `split`, as
    a Replay script reads it, and each cleaned column (`cleaned`), read once. `learned` holds,
    by each step of a Replay script, the steps of a predicting script in its place, so nothing
    is learned twice for a Target's models. `made` holds what a step gave: its columns, and what
    it noted in `split`. These are as long as the data, so only one model's are held at a time
    (`let_go_of_all_but`). `linked` holds the cleaned columns of each other dataset they read,
    by its folder."""

    folder: Path
    split: dict[str, object]
    cleaned: dict[str, pd.Series] = field(default_factory=dict)
    linked: dict[Path, dict[str, pd.Series]] = field(default_factory=dict)
    learned: dict[str, list[dict[str, object]]] = field(default_factory=dict)
    made: dict[str, tuple[dict[str, pd.Series], dict[str, object]]] = field(
        default_factory=dict)

    def columns_of(self, columns: dict[str, dict[str, object]]) -> dict[str, pd.Series]:
        """The cleaned `columns`, each given with its type."""
        return _read_once(self.cleaned, self.folder, columns, len(self.split["row"]))

    def join(self, folder: Path, linked: dict[str, dict[str, object]],
             prepared: list[dict[str, object]], step: dict[str, object],
             columns: dict[str, pd.Series]) -> list[str]:
        """Add to `columns` what the Replay script's `step` reads from the Clean dataset in
        `folder`: its columns `linked`, each given with its type, with what the steps `prepared`
        make of them. Return which of the times that match the rows, by the parameter that names
        each, hold dates with no hour."""
        given = step["parameters"]
        linked_columns = _read_once(self.linked.setdefault(folder, {}), folder, linked,
                                    read_column_index(folder)["rows"])
        for each in prepared:
            REPLAY_STEPS[each["function"]].function(linked_columns, **each["parameters"])
        key = _key_of(step)
        if key not in self.made:
            before = dict(columns)
            optional = {name: given.get(name) for name in ("outcome_time", "earlier_cutoff")}
            replay_functions.join_linked_columns(
                columns, linked_columns, keys=given["keys"], known_at=given["known_at"],
                **optional, **{name: given.get(name, {})
                               for name in ("last_values", "levels_kept", "summaries")})
            self.made[key] = _changed_in(columns, before), {}
        columns |= self.made[key][0]
        times = {"known_at": linked_columns, "outcome_time": columns, "earlier_cutoff": columns}
        return [name for name, table in times.items() if given.get(name) is not None
                and any_holds_only_dates([table[given[name]]])]

    def let_go_of_all_but(self, steps: list[dict[str, object]]) -> None:
        """Let go of what every step but `steps`, those of the next model, gave."""
        kept = {_key_of(step) for step in steps}
        for key in [key for key in self.made if key not in kept]:
            del self.made[key]

    def run(self, step: dict[str, object], columns: dict[str, pd.Series],
            split: dict[str, object]) -> list[dict[str, object]]:
        """Run the Replay script's `step` on `columns` and `split`, and return the steps a
        predicting script has in its place."""
        key, function, given = _key_of(step), step["function"], step["parameters"]
        if key not in self.learned:
            self.learned[key] = [step]
            if function in _LEARNED:
                self.learned[key] = _LEARNED[function](columns, split, given)
        if key not in self.made:
            before, noted_before = dict(columns), dict(split)
            written = REPLAY_STEPS[function]
            reads = [split] if written.reads == "columns, split" else []
            written.function(columns, *reads, **given)
            self.made[key] = _changed_in(columns, before), _changed_in(split, noted_before)
        made, noted = self.made[key]
        columns |= made
        split |= noted
        return self.learned[key]


def _read_once(already_read: dict[str, pd.Series], folder: Path,
               columns: dict[str, dict[str, object]], rows: int) -> dict[str, pd.Series]:
    """The cleaned `columns` of the `rows` rows of the Clean dataset in `folder`, with those
    not `already_read` read and added to it."""
    unread = {name: column for name, column in columns.items() if name not in already_read}
    already_read.update(replay_functions.clean_dataset_columns(folder, unread, rows))
    return {name: already_read[name] for name in columns}


def _key_of(step: dict[str, object]) -> str:
    """A step as text, the same for two models that share it."""
    return json.dumps(step, ensure_ascii=False)


def _changed_in(now: dict[str, object], before: dict[str, object]) -> dict[str, object]:
    """What `now` holds that `before` didn't, or held another of."""
    return {name: value for name, value in now.items()
            if name not in before or before[name] is not value}


def _numbers_by_level(numbers: pd.Series) -> dict[str, float]:
    """The finite `numbers`, by the level each is indexed by."""
    finite = numbers[np.isfinite(numbers.to_numpy(dtype=np.float64))].astype(np.float64)
    finite.index = finite.index.astype(str)
    return finite.to_dict()


def _fill_learned(columns: dict[str, pd.Series], split: dict[str, object], source: str, how: str
                  ) -> float:
    """The Training mean, median or mode of `source`, as `how` says."""
    values = columns[source].to_numpy(dtype=np.float64)
    known = values[split["is_filled_from"] & ~np.isnan(values)]
    if not len(known):
        raise ValueError(f"{source} has no value on any Training row, so its missing values "
                         "can't be filled.")
    return _fill_value_of(known, how)


def _with_fill(columns: dict[str, pd.Series], split: dict[str, object],
               given: dict[str, object]) -> dict[str, object]:
    """The parameter that fills a feature's source, for a step that reads it filled."""
    if given.get("fill") is None:
        return {}
    return {"fill": _fill_learned(columns, split, given["source"], given["fill"])}


def _clipping_learned(columns: dict[str, pd.Series], split: dict[str, object],
                      given: dict[str, object]) -> list[dict[str, object]]:
    """The limits of a number's clipping."""
    low, high = exact_quantiles(replay_functions.training_numbers_of(
        columns, split, given["source"]), list(CLIPPING_QUANTILES))
    return [_step("add_clipped_at", name=given["name"], source=given["source"], low=float(low),
                  high=float(high), **_with_fill(columns, split, given))]


def _bins_learned(columns: dict[str, pd.Series], split: dict[str, object],
                  given: dict[str, object]) -> list[dict[str, object]]:
    """Where a number's ranges are cut."""
    values = replay_functions.training_numbers_of(columns, split, given["source"])
    edges = exact_quantiles(values, np.linspace(0, 1, given["bins"] + 1).tolist())
    return [_step("add_bins_cut_at", name=given["name"], source=given["source"],
                  cuts=[float(edge) for edge in edges[1:-1]],
                  **_with_fill(columns, split, given))]


def _splines_learned(columns: dict[str, pd.Series], split: dict[str, object],
                     given: dict[str, object]) -> list[dict[str, object]]:
    """Where a number's curves join."""
    values = replay_functions.training_numbers_of(columns, split, given["source"])
    knots = exact_quantiles(values, np.linspace(0, 1, _SPLINE_KNOT_COUNT).tolist())
    return [_step("add_splines_through", names=given["names"], source=given["source"],
                  knots=[float(knot) for knot in knots], **_with_fill(columns, split, given))]


def training_levels_of(columns: dict[str, pd.Series], name: str, rows: np.ndarray
                        ) -> pd.Series:
    """The level of the category `name` on each of the `rows`, as text."""
    return pd.Series(functions.level_texts_of(columns[name])[rows], dtype=object)


def _level_counts_learned(columns: dict[str, pd.Series], split: dict[str, object],
                          given: dict[str, object]) -> list[dict[str, object]]:
    """How many Training rows hold each level, missing as one of its own."""
    levels = training_levels_of(columns, given["source"],
                                 replay_functions.training_rows_of(split))
    return [_step("add_level_values", name=given["name"], source=given["source"],
                  by_level=_numbers_by_level(levels.value_counts()), otherwise=0.0,
                  missing=float(levels.isna().sum()))]


def _group_count_learned(columns: dict[str, pd.Series], split: dict[str, object],
                         given: dict[str, object]) -> list[dict[str, object]]:
    """How many Training rows each group has. A missing group has none."""
    (step,) = _level_counts_learned(columns, split, given)
    step["parameters"]["missing"] = None
    return [step]


def _target_means_learned(columns: dict[str, pd.Series], split: dict[str, object],
                          given: dict[str, object]) -> list[dict[str, object]]:
    """The mean Target at each level, or each class's share of it. A new row's Unit is in no
    Training row, so nothing is left out of it."""
    training = replay_functions.training_rows_of(split) & ~np.isnan(split["target"])
    levels = training_levels_of(columns, given["source"], training)
    steps = []
    for name, code in zip(given["names"], given["classes"], strict=True):
        signal = pd.Series(np.asarray(target_signal(split["target"], code)[training],
                                      dtype=np.float64))
        overall = json_number_of(signal.mean())
        missing = overall
        if levels.isna().any():
            missing = json_number_of(signal[levels.isna()].mean())
        steps.append(_step("add_level_values", name=name, source=given["source"],
                           by_level=_numbers_by_level(signal.groupby(levels).mean()),
                           otherwise=overall, missing=missing))
    return steps


def _words_learned(columns: dict[str, pd.Series], split: dict[str, object],
                   given: dict[str, object]) -> list[dict[str, object]]:
    """The words a bag of words keeps, by the names of their columns."""
    source = given["source"]
    training = np.flatnonzero(replay_functions.training_rows_of(split))
    bag = fit_bag_of_words(columns[source].astype(object), split["split_units"], training,
                           terms=given["most_terms"], pairs=given["pairs"],
                           stop_words=tuple(given["stop_words"]))
    made = dict(columns)
    replay_functions.add_bag_of_words(made, split, **given)
    words = {f"{source}_term_{word.replace(' ', '_')}": word for word in bag.terms}
    return [_step("add_words_held", source=source,
                  words={name: str(word) for name, word in words.items() if name in made},
                  pairs=given["pairs"], stop_words=given["stop_words"])]


def _word_mixes_learned(columns: dict[str, pd.Series], split: dict[str, object],
                        given: dict[str, object]) -> list[dict[str, object]]:
    """Each word's weight, and its part in each of the text's components."""
    source = given["source"]
    mixes = fit_tfidf(columns[source].astype(object).rename(source), split["split_units"],
                      np.flatnonzero(replay_functions.training_rows_of(split)),
                      stop_words=tuple(given["stop_words"]))
    parts = mixes.loadings["loading"].to_numpy().reshape(len(mixes.components), -1)
    return [_step("add_word_mixes", names=[f"{source}_{name}" for name in mixes.components],
                  source=source, words=[str(word) for word in mixes._terms],
                  word_weights=mixes._weighting.idf_.tolist(), mixes=parts.tolist(),
                  stop_words=given["stop_words"])]


def _clusters_learned(columns: dict[str, pd.Series], split: dict[str, object],
                      given: dict[str, object]) -> list[dict[str, object]]:
    """The centre of each group of near places."""
    places, present = replay_functions.places_of(columns, [given["lat"], given["lon"]])
    training = replay_functions.training_rows_of(split)[present]
    found = fit_location_clusters(*(values[training] for values in places), given["clusters"],
                                  seed=given["seed"])
    return [_step("add_nearest_cluster", name=given["name"], lat=given["lat"], lon=given["lon"],
                  centres=found.centres.tolist())]


def _nearest_site_given(columns: dict[str, pd.Series], split: dict[str, object],
                        given: dict[str, object]) -> list[dict[str, object]]:
    """The nearest site, which learns nothing but can't be read where no new row has a place."""
    return [_step("add_nearest_site_if_placed", **given)]


def _sites_within_given(columns: dict[str, pd.Series], split: dict[str, object],
                        given: dict[str, object]) -> list[dict[str, object]]:
    """The count of near sites, as `_nearest_site_given`."""
    return [_step("add_sites_within_if_placed", **given)]


def _history_given(columns: dict[str, pd.Series], split: dict[str, object],
                   given: dict[str, object]) -> list[dict[str, object]]:
    """A Unit's earlier rows, which the script reads from the Study."""
    return [_step("add_history_with_earlier", **given)]


def _group_summaries_learned(columns: dict[str, pd.Series], split: dict[str, object],
                             given: dict[str, object]) -> list[dict[str, object]]:
    """A group's Training rows, which the script reads from the Study."""
    return [_step("add_group_summaries_with_earlier",
                  **given | _with_fill(columns, split, given))]


def _fill_step_learned(columns: dict[str, pd.Series], split: dict[str, object],
                       given: dict[str, object]) -> list[dict[str, object]]:
    """The value a column's gaps are filled with. A category with none on Training rows has no
    level for them."""
    name, how = given["name"], given["how"]
    if how != MISSING_LEVEL_FILL:
        mark = {} if given.get("mark", True) else {"mark": False}
        return [_step("fill_with", name=name, value=_fill_learned(columns, split, name, how),
                      how=how, **mark)]
    if columns[name].notna().to_numpy()[split["is_filled_from"]].all():
        return []
    return [_step("fill_with_level", name=name, level=MISSING_LEVEL)]


def _powers_learned(columns: dict[str, pd.Series], split: dict[str, object],
                    given: dict[str, object]) -> dict[str, dict[str, object]]:
    """The power of each number that a pair reads through one, with the smallest Training value
    a Box-Cox raises any lower one to; none where it reads its numbers as they are."""
    if given.get("straightened") is None:
        return {}
    training = replay_functions.interaction_rows_of(split)
    powers = {}
    for number, power in replay_functions.pair_powers_of(
            columns, training, given["straightened"], given.get("seed")).items():
        powers[number] = {"transform": power["transform"], "lambda": float(power["lambda"])}
        if power["transform"] == "box_cox":
            lowest = lowest_above_zero_of(numbers_of(columns[number])[training])
            if np.isnan(lowest):
                raise ValueError(f"{number} has no value above 0 on any Training row, which "
                                 "its Box-Cox transform needs.")
            powers[number]["lowest"] = lowest
    return powers


def _through_powers(columns: dict[str, pd.Series], powers: dict[str, dict[str, object]]
                    ) -> dict[str, pd.Series]:
    """`columns` with each number of `powers` read through its power, as the script reads it."""
    return columns | {number: pd.Series(functions.numbers_through(columns, number, powers))
                      for number in powers}


def _product_learned(columns: dict[str, pd.Series], split: dict[str, object],
                     given: dict[str, object]) -> list[dict[str, object]]:
    """The middle value taken from each number: the Run file's, or its Training median over the
    rows that weren't filled."""
    centers, powers = given["centers"], _powers_learned(columns, split, given)
    if centers is None:
        read = _through_powers(columns, powers)
        known = {number: replay_functions.known_numbers_of(read, number)
                 for number in given["numbers"]}
        centers = training_centers_of(known, tuple(given["numbers"]),
                                      replay_functions.interaction_rows_of(split))
    return [_step("add_product_about", name=given["name"], numbers=given["numbers"],
                  centers=[float(center) for center in centers],
                  **({"powers": powers} if powers else {}))]


def _slopes_learned(columns: dict[str, pd.Series], split: dict[str, object],
                    given: dict[str, object]) -> list[dict[str, object]]:
    """The levels that have a slope of their own, by the names of their columns."""
    made = dict(columns)
    replay_functions.add_slopes_by_level(made, split, **given)
    name, category = given["name"], columns[given["category"]]
    levels = {column: column.removeprefix(f"{name}=") for column in made
              if column.startswith(f"{name}=") and column not in columns}
    codes, count = pd.factorize(category)[0], len(category.cat.categories)
    ranked = ranked_training_levels_of(codes, count,
                                       replay_functions.interaction_rows_of(split))
    powers = _powers_learned(columns, split, given)
    return [_step("add_slopes_at_levels", name=name, number=given["number"],
                  category=given["category"], levels=levels, others=len(ranked) > len(levels),
                  **({"powers": powers} if powers else {}))]


def _deviation_learned(columns: dict[str, pd.Series], split: dict[str, object],
                       given: dict[str, object]) -> list[dict[str, object]]:
    """The mean of a number at each level."""
    rows, powers = replay_functions.interaction_rows_of(split), _powers_learned(columns, split,
                                                                               given)
    numbers = pd.Series(functions.numbers_through(columns, given["number"], powers)[rows])
    levels = training_levels_of(columns, given["category"], rows)
    return [_step("add_deviation_from_mean", name=given["name"], number=given["number"],
                  category=given["category"],
                  means=_numbers_by_level(numbers.groupby(levels).mean()),
                  **({"powers": powers} if powers else {}))]


def _joined_texts_of(columns: dict[str, pd.Series], categories: list[str]) -> pd.DataFrame:
    """Each row's level of each of `categories`, as text."""
    return pd.DataFrame({str(place): functions.level_texts_of(columns[category])
                         for place, category in enumerate(categories)}, dtype=object)


def _joined_levels_learned(columns: dict[str, pd.Series], split: dict[str, object],
                           given: dict[str, object]) -> list[dict[str, object]]:
    """The levels of the categories that make a level of their own together, and its name."""
    made = dict(columns)
    replay_functions.add_combined(made, split, **given)
    joined = made[given["name"]]
    other = str(joined.cat.categories[-1])
    texts = _joined_texts_of(columns, given["categories"])
    texts["value"] = functions.level_texts_of(joined)
    named = texts[texts["value"].notna() & (texts["value"] != other)].drop_duplicates()
    levels = joined.cat.categories[:-1].rename("value")
    in_order = named.set_index("value").reindex(levels).reset_index()
    return [_step("add_joined_levels", name=given["name"], categories=given["categories"],
                  joined=in_order[list(texts)].to_numpy(dtype=object).tolist(), other=other)]


def _joined_means_learned(columns: dict[str, pd.Series], split: dict[str, object],
                          given: dict[str, object]) -> list[dict[str, object]]:
    """The mean Target at the levels Training rows hold together, a row that lacks one of them
    counted as levels of their own."""
    rows = replay_functions.interaction_rows_of(split)
    texts = _joined_texts_of(columns, given["categories"])[rows].reset_index(drop=True)
    target = pd.Series(split["target"][rows])
    overall = missing = float(target.mean())
    lacks_one = texts.isna().any(axis=1)
    if lacks_one.any():
        missing = float(target[lacks_one].mean())
    means = target.groupby([texts[name] for name in texts]).mean().reset_index()
    return [_step("add_joined_means", name=given["name"], categories=given["categories"],
                  joined=means.to_numpy(dtype=object).tolist(), otherwise=overall,
                  missing=missing)]


def _levels_record_of(name: str, levels: list[str], pooled: pd.DataFrame, *, keep_missing: bool
                      ) -> dict[str, object]:
    """How a model reads the levels of `name`, as `levels_as_read` takes it: `levels`, those it
    reads; the one every other is pooled into, where it has one; and those that only held-back
    rows hold, where the run read them as the first."""
    own = pooled[pooled["predictor"] == name]
    record = {"levels": [str(level) for level in levels], "other": None, "as_first": []}
    if own.empty:
        return record
    if keep_missing and levels and not own["training_rows"].any():
        return record | {"as_first": [str(level) for level in own["level"]]}
    return record | {"other": str(levels[-1])}


def _with_missing_as(record: dict[str, object], has_missing: bool) -> dict[str, object]:
    """`record` with what the model reads a missing value as: its level for them, where Training
    rows had any (`has_missing`), or None."""
    missing = None
    if has_missing:
        missing = MISSING_LEVEL if MISSING_LEVEL in record["levels"] else record["other"]
    return record | {"missing": missing}


def _rule_learned(columns: dict[str, pd.Series], split: dict[str, object],
                  given: dict[str, object]) -> list[dict[str, object]]:
    """A rule's categories, whose levels its conditions number in the Clean dataset's order."""
    categories = {}
    for condition in given["conditions"]:
        column = columns[condition["column"]]
        if isinstance(column.dtype, pd.CategoricalDtype):
            record = {"levels": column.cat.categories.astype(str).tolist(), "other": None,
                      "as_first": []}
            categories[condition["column"]] = _with_missing_as(record, has_missing=False)
    if not categories:
        return [_step("add_rule", **given)]
    return [_step("add_rule_by_levels", **given, categories=categories)]


def _pooled_rule_learned(columns: dict[str, pd.Series], split: dict[str, object],
                         given: dict[str, object]) -> list[dict[str, object]]:
    """A rule's categories, as the tree read them once their rare levels were pooled."""
    named = list(dict.fromkeys(condition["column"] for condition in given["conditions"]))
    _, levels, pooled = _pooled_predictors_of(
        columns, named, split["is_read"] & replay_functions.training_rows_of(split),
        frozenset(given["unpooled"]), keep_missing=given["features"])
    categories = {name: _with_missing_as(
                      _levels_record_of(name, levels[name], pooled,
                                        keep_missing=given["features"]), has_missing=False)
                  for name in levels}
    if not categories:
        return [_step("add_rule", name=given["name"], conditions=given["conditions"])]
    return [_step("add_rule_by_levels", name=given["name"], conditions=given["conditions"],
                  categories=categories)]


# What each step of a Replay script that learns from the Training rows learned, as the steps a
# predicting script has in its place. Every other step is the same in both.
_LEARNED: dict[str, Callable[[dict[str, pd.Series], dict[str, object], dict[str, object]],
                             list[dict[str, object]]]] = {
    "add_clipped": _clipping_learned,
    "add_quantile_bins": _bins_learned,
    "add_splines": _splines_learned,
    "add_level_counts": _level_counts_learned,
    "add_group_count": _group_count_learned,
    "add_group_summaries": _group_summaries_learned,
    "add_target_means": _target_means_learned,
    "add_history": _history_given,
    "add_bag_of_words": _words_learned,
    "add_text_components": _word_mixes_learned,
    "add_place_cluster": _clusters_learned,
    "add_nearest_site": _nearest_site_given,
    "add_sites_within": _sites_within_given,
    "fill_missing": _fill_step_learned,
    "add_centered_product": _product_learned,
    "add_slopes_by_level": _slopes_learned,
    "add_deviation_from_group": _deviation_learned,
    "add_combined": _joined_levels_learned,
    "add_combined_means": _joined_means_learned,
    "add_rule": _rule_learned,
    "add_rule_on_pooled_levels": _pooled_rule_learned,
}


def categories_read(columns: dict[str, pd.Series], split: dict[str, object],
                     given: dict[str, object]
                     ) -> tuple[dict[str, dict[str, object]], np.ndarray]:
    """How the model reads each category among its Predictors, by the parameters of the step
    `prepare_rows`, and which rows it was fitted on."""
    _, _, present = replay_functions.targets_and_units_of(columns, given["target"],
                                                          given["unit"])
    training = present & replay_functions.training_rows_of(split)
    fitted = training & split["is_read"]
    tested = given.get("tested", [])
    read, categories = {}, {}
    for name in given["predictors"]:
        read[name] = columns[name]
        if isinstance(columns[name].dtype, pd.CategoricalDtype):
            read[name] = replay_functions.with_missing_level(columns[name], training)
        fitted = fitted & read[name].notna().to_numpy()
    others = [name for name in given["predictors"] if name not in tested]
    for names, unpooled, keep_missing in ((others, given["unpooled"], given["features"]),
                                          (tested, tested, True)):
        _, levels, pooled = _pooled_predictors_of(read, names, fitted, frozenset(unpooled),
                                                  keep_missing=keep_missing)
        for name in levels:
            record = _levels_record_of(name, levels[name], pooled, keep_missing=keep_missing)
            categories[name] = _with_missing_as(
                record, len(read[name].cat.categories) > len(columns[name].cat.categories))
    return categories, fitted


def followed_categories_read(columns: dict[str, pd.Series], split: dict[str, object],
                              given: dict[str, object]
                              ) -> tuple[dict[str, dict[str, object]], np.ndarray]:
    """`categories_read` for a model of the time until an event, by the parameters of the step
    `follow_units`."""
    followed = replay_functions.follow_units(columns, split, **given)
    at = np.flatnonzero(np.isin(split["part"], [0, 1]) & ~split["left_out"])
    fitted = np.zeros(len(split["part"]), dtype=bool)
    fitted[at[followed["part"] == 0]] = True
    categories = {}
    for name in given["predictors"]:
        if given["types"][name] in CHANCE_TYPES:
            read = _cox_category_of(followed["columns"][name], followed["part"] == 0)
            record = {"levels": list(read.kept), "other": None, "as_first": []}
            if read.pooled:
                record |= {"levels": [*read.kept, read.other], "other": read.other}
            categories[name] = _with_missing_as(record,
                                                MISSING_LEVEL in {*read.kept, *read.pooled})
    return categories, fitted


def ranges_of(columns: dict[str, pd.Series], names: list[str], fitted: np.ndarray, *,
              made: set[str], coordinates: set[str]) -> dict[str, list[object]]:
    """The lowest and highest value of each of `names`, all numbers or dates, on the `fitted`
    rows, a date as text. A column of only 0 and 1 among those a step `made` can't be outside
    them, and one with no value there has none. The packet gives no row's own place, so the ends
    of the `coordinates` are taken outwards to a tenth of a degree."""
    ranges: dict[str, list[object]] = {}
    for name in names:
        values = columns[name][fitted].dropna()
        if pd.api.types.is_datetime64_any_dtype(values):
            if len(values):
                ranges[name] = [values.min().isoformat(), values.max().isoformat()]
            continue
        numbers = numbers_of(values)
        numbers = numbers[np.isfinite(numbers)]
        if len(numbers) and not (name in made and np.isin(numbers, (0.0, 1.0)).all()):
            low, high = float(numbers.min()), float(numbers.max())
            if name in coordinates:
                low, high = math.floor(low * 10) / 10, math.ceil(high * 10) / 10
            ranges[name] = [low, high]
    return ranges
