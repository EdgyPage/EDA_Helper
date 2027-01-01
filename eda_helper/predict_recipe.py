"""The recipe of a script that predicts new rows with one saved model: its steps in order, those
of the model's Replay script (`replay_recipe`), each that learned something from the Training
rows put in place of by one that is given it (`predict_learned`). A recipe holds no row of the
data. It can hold a category's levels, and the mean Target at each."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from . import replay_functions
from .cache import COORDINATE_LIMITS
from .clean_dataset import CleanOrigin
from .model_weights import FORM_CODE
from .predict_learned import (TrainingRows, categories_read, followed_categories_read,
                              ranges_of, training_levels_of)
from .paths import RUN_FILE
from .predict_script_text import READS_EARLIER, RECIPE_VERSION, written_as
from .replay_recipe import ReplayedModel, _data_steps_of, _step
from .run_file import read_run_file
from .run_log.log import columns_matched_by, sources_of_link
from .steps_prepare import DUPLICATES_ID, REPEATED_KEY_PREFIX, _is_going_ahead
from .suite_models import NUMBER_TYPES
from .suite_transforms import is_yes_no_column

# The steps of a Replay script that a predicting one has nothing in place of, and those that
# change a category's levels, before which its new levels are noted.
_TARGET_STEP = "note_targets_and_units"
_LEVELS_READ_FROM = ("keep_top_levels", "fill_missing", "add_ratio", "add_centered_product",
                     "add_slopes_by_level", "add_deviation_from_group", "add_combined",
                     "add_combined_means", "add_rule", "add_rule_on_pooled_levels",
                     "prepare_rows", "follow_units")
# The kind of a feature made from a Unit's earlier rows. Its sources are the number, the Unit
# and the date, in that order.
_HISTORY = "lags and rolling windows"


# --- A model's recipe -------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class SavedModel:
    """What a predicting script's recipe is made from: the `model` as the run log has it, with
    the Predictors its interval reads too; its Model `card`; the straight lines its interval is
    measured from (`ends`), or None; and what prepare saved of its Clean dataset (`origin`) and,
    by name, of every Clean dataset in the Study (`origins`), any other it reads among them."""

    model: ReplayedModel
    card: dict[str, object]
    ends: dict[str, object] | None
    origin: CleanOrigin
    origins: dict[str, CleanOrigin]

    def matched_by(self) -> dict[str, list[str]]:
        """Each column read from another dataset, with the columns of the model's own by which
        its rows are matched to that one's."""
        matched = {}
        for link in self.model.links_read().values():
            matched |= dict.fromkeys(sources_of_link(link), columns_matched_by(link))
        return matched

    def cutoff_times(self) -> list[str]:
        """The columns that give each row's cutoff where it reads another dataset. A new row
        most often has none yet, and reads the dataset all the same."""
        times = {}
        for link in self.model.links_read().values():
            times |= dict.fromkeys(name for name in columns_matched_by(link)
                                   if name not in link["keys"])
        return list(times)

    def interval(self) -> dict[str, object]:
        """The width of its interval, pooled and by each category of its own, as `add_intervals`
        takes it; empty for a model with none."""
        if self.why_no_interval() is not None or not _interval_levels_of(self.card):
            return {}
        width: dict[str, object] = {"level": float(self.card["conformal"]["coverage"]),
                                    "half_width": None}
        for level in _interval_levels_of(self.card):
            name = level["grouping_column"]
            if not name:
                width["half_width"] = level["half_width"]
                continue
            if name not in self.origin.types:
                continue
            by_group = width.setdefault("by_group", {})
            group = by_group.setdefault(name, {"levels": {}, "few": []})
            if level["uses_pooled"]:
                group["few"].append(level["level"])
            else:
                group["levels"][level["level"]] = level["half_width"]
        if self.ends is not None:
            width["ends"] = self.ends
        return width

    def why_no_interval(self) -> str | None:
        """Why its predictions of a number have no interval, as the end of a sentence; None
        where they have one, and for classes and a time until an event, which never do."""
        if self.model.follow_up or self.model.target_read["target_type"] not in NUMBER_TYPES:
            return None
        if not _interval_levels_of(self.card):
            return "the run calibrated none for this model"
        if is_measured_from_lines(self.card) and self.ends is None:
            return ("its skewed Target's interval is measured from two fitted lines, which the "
                    "run doesn't have")
        return None

    def behind(self, names: list[str], history: slice = slice(None)) -> list[str]:
        """The columns `names` and each column one of them is made from, in turn. A feature's
        Unit key only says whose rows it was learned from. `history` says which of its sources
        count for a feature of a Unit's earlier rows."""
        if self.model.is_network:
            return names
        features = {}
        for name, feature in self.model.features.items():
            settings = {key: value for key, value in feature["settings"].items()
                        if key != "unit"}
            sources = feature["sources"]
            if feature["kind"] == _HISTORY:
                sources = sources[history]
            features[name] = feature | {"settings": settings, "sources": sources}
        return replace(self.model, features=features,
                       fitted=self.model.fitted | {"predictors": names}).names_behind()

    def made_from(self, names: list[str]) -> dict[str, list[str]]:
        """Each of `names` that a step makes, with the columns behind its value on one row, down
        to those of the Raw data. A Unit's earlier rows are found by the row's Unit and date,
        and don't read its own number, and another dataset's by its keys. A time it lacks for
        those is told where they are read. A mark of what was filled is of no use here."""
        made, matched = {}, {}
        for link in self.model.links_read().values():
            matched |= dict.fromkeys(sources_of_link(link), link["keys"])
        for name in dict.fromkeys(names):
            behind = [name] if self.model.is_network else self.behind([name], slice(1, None))
            for each in list(behind):
                behind += matched.get(each, [])
            for each in list(behind):
                if each in self.model.columns and each not in matched:
                    behind += self.model.home().raw_columns_of(each)
            sources = [each for each in dict.fromkeys(behind) if each != name]
            if sources and name not in self.model.marks_of_fills():
                made[name] = sources
        return made

    def columns_behind(self, names: list[str]) -> list[str]:
        """Those of `behind` that the Clean dataset holds, not made by explore. In place of one
        read from another dataset, those by which its rows are matched."""
        made = {*self.model.features, *self.model.interactions, *self.model.marks_of_fills()}
        if self.model.is_network:
            made = set()
        matched, cleaned = self.matched_by(), []
        for name in self.behind(names):
            if name not in made:
                cleaned += matched.get(name, [name])
        return list(dict.fromkeys(cleaned))


def _interval_levels_of(card: dict[str, object]) -> list[dict[str, object]]:
    """The half widths of the interval a Model `card` calibrated, pooled and by level; none for
    a card with no interval of a number."""
    conformal = card.get("conformal")
    if not conformal or "half_width" not in conformal["levels"][0]:
        return []
    return conformal["levels"]


def is_measured_from_lines(card: dict[str, object]) -> bool:
    """Whether the interval of a Model `card` widens a skewed Target's two straight lines."""
    levels = _interval_levels_of(card)
    return bool(levels) and bool(levels[0].get("quantile_ends"))


def _raw_types_of(saved: SavedModel, names: list[str]) -> dict[str, dict[str, object]]:
    """The type of each Raw data column that the columns `names` are read or made from."""
    types = {}
    for name in names:
        if name not in saved.model.columns and name in saved.origin.types:
            types[name] = saved.origin.types[name]
            continue
        for raw_name in saved.model.home().raw_columns_of(name):
            types[raw_name] = saved.model.home().column(raw_name)["type"]
    return types


def predict_recipe_of(saved: SavedModel, training: TrainingRows, run_folder: Path
               ) -> dict[str, object]:
    """The recipe of the script that predicts with `saved`, a model of the run in
    `run_folder`."""
    model, interval = saved.model, saved.interval()
    replayed = _data_steps_of(model)
    given = _own_parameters_of(replayed)
    scripts = given.get("load_cleaning_scripts", {"scripts": {}})["scripts"]
    groups = list(interval.get("by_group", {}))
    weights = [Path(path) for path in model.fitted["weight_files"]]
    (facts,) = [path for path in weights if path.suffix == ".json"]
    form = json.loads((run_folder / facts).read_text(encoding="utf-8"))["form"]
    made = _made_steps_of(saved, training, replayed, scripts)
    units = [step["parameters"]["unit"] for step in made
             if step["function"] == "leave_own_unit_out"]
    names = [*saved.columns_behind(model.predictors()), *units, *groups]
    steps = [
        _step("load_weights", folder=facts.parent.as_posix(), files=saved.card["weight_files"]),
        _step("read_new_rows", columns=_raw_types_of(saved, names),
              known=_known_columns_of(saved.origin),
              sources=list(given["read_split"]["sources"]),
              scripts=scripts,
              **({"told_later": saved.cutoff_times()} if saved.cutoff_times() else {}))]
    if groups:
        steps.append(_step("group_labels_of", names=groups))
    steps += [*made, _step("predict_rows", by=FORM_CODE[form][-1].__name__)]
    unseen = [entry["horizon"] for entry in saved.card.get("baseline", [])
              if entry["share"] is None]
    if unseen:
        steps.append(_step("note_no_share", days=unseen))
    if interval:
        steps.append(_step("add_intervals", **interval))
        if not groups:
            steps[-1]["reads"] = "predictions, rows, {}, unusual"
    elif saved.why_no_interval() is not None:
        steps.append(_step("tell_no_interval", why=saved.why_no_interval()))
    return {"version": RECIPE_VERSION, **model.recipe_head(), "steps": steps,
            "versions": model.versions}


def _own_parameters_of(replayed: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    """The parameters of each of the Replay script's steps `replayed`, by its function, but for
    those that read or make columns of another dataset."""
    return {step["function"]: step["parameters"] for step in replayed
            if not step.get("of_linked")}


def _known_columns_of(origin: CleanOrigin) -> list[str]:
    """Each column of its Raw data that the run saw, a Cleaning script's own among them."""
    known = [*origin.types]
    for source in origin.sources:
        known += source.get("columns", [])
    return list(dict.fromkeys(known))


def _left_out_by_prepare(origin: CleanOrigin) -> dict[str, object]:
    """Which rows prepare left out of a Clean dataset, as `left_out_rows_of` takes it: the
    `copies` of a row, those that repeat a Unit key (`repeated`), and those that fail a rule
    (`failing`); empty where it was asked to leave out none."""
    asked = read_run_file(origin.folder / RUN_FILE)
    decisions = asked["decisions"]
    repeated = [each.removeprefix(REPEATED_KEY_PREFIX) for each in decisions
                if each.startswith(REPEATED_KEY_PREFIX) and _is_going_ahead(each, decisions)]
    failing = [str(entry["rule"]) for entry in asked.get("quality_rules", [])
               if entry["if_failing"] == "leave_out"]
    copies = _is_going_ahead(DUPLICATES_ID, decisions)
    if not (copies or repeated or failing):
        return {}
    return {"copies": copies, "repeated": repeated, "failing": failing}


def _joining_steps_of(saved: SavedModel, training: TrainingRows,
                      replayed: list[dict[str, object]], columns: dict[str, pd.Series],
                      number: int) -> list[dict[str, object]]:
    """The steps that read one other dataset, the script's `linked_<number>`, and join it to the
    rows, in place of the Replay script's `replayed`, the last of which joins it. What they give
    each Training row is added to `columns`."""
    name = f"linked_{number}"
    read, join = {step["function"]: step["parameters"] for step in replayed}, replayed[-1]
    given, dataset = join["parameters"], join["parameters"]["dataset"]
    origin = saved.origins[dataset]
    prepared = [step for step in replayed[:-1] if step["function"] not in (
        "read_linked_rows", "load_cleaning_scripts", "read_columns")]
    column_types = read["read_columns"]["columns"]
    only_dates = training.join(origin.folder, column_types, prepared, join, columns)
    more, left_out = {}, _left_out_by_prepare(origin)
    if left_out:
        others = {each: kind for each, kind in origin.types.items()
                  if each not in column_types}
        more = {"left_out": left_out, **({"others": others} if others else {})}
    if given["known_at"] is None:
        (dataset_read,) = [each for each in saved.model.linked_datasets()
                           if each.name == dataset]
        more["fixed_by"] = list(dict.fromkeys(chain.from_iterable(
            dataset_read.raw_columns_of(key) for key in given["keys"])))
    steps = [_step("read_linked_dataset", dataset=dataset, columns=column_types,
                   known=_known_columns_of(origin), sources=read["read_columns"]["sources"],
                   scripts=read.get("load_cleaning_scripts", {"scripts": {}})["scripts"],
                   **more) | {"gives": name}]
    for step in prepared:
        steps.append(_step(step["function"], **step["parameters"]) | {
            "reads": name, "note": step.get("note", "")})
    joined = {each: value for each, value in given.items()
              if each not in ("rows_that_read", "rows_on_a_date")}
    if only_dates:
        joined["only_dates"] = only_dates
    return [*steps, _step("add_linked_rows", **joined) | {
        "reads": f"columns, {name}, unusual, linked_files"}]


def _made_steps_of(saved: SavedModel, training: TrainingRows,
                   replayed: list[dict[str, object]], scripts: dict[str, dict[str, str]]
                   ) -> list[dict[str, object]]:
    """The steps that make the Predictors of `saved` and read them as the model does, each in
    place of one of the Replay script's (`replayed`), which are run on the `training` rows."""
    training.let_go_of_all_but(replayed)
    given = _own_parameters_of(replayed)
    columns = training.columns_of(given["read_columns"]["columns"])
    split = dict(training.split)
    behind = {*saved.columns_behind(saved.model.predictors()), *saved.matched_by()}
    earlier = _step("read_earlier_rows", sources=given["read_columns"]["sources"],
                    clean_dataset=saved.model.dataset, columns={}, scripts=scripts,
                    split=given["read_split"])
    steps, every_step, copied, of_linked = [], [], [], []
    is_noted, joined = False, 0
    functions_of = [step["function"] for step in replayed]
    for step in replayed[functions_of.index("read_columns") + 1:]:
        function, own = step["function"], step["parameters"]
        if function in ("read_linked_rows", "add_linked_columns") or step.get("of_linked"):
            of_linked.append(step)
            if function == "add_linked_columns":
                joined += 1
                steps += _joining_steps_of(saved, training, of_linked, columns, joined)
                every_step.append(steps[-1])
                of_linked = []
            continue
        if function in _LEVELS_READ_FROM and not is_noted:
            is_noted = True
            steps += _new_levels_step_of(saved.model, columns, split, replayed)
        if function in ("prepare_rows", "follow_units"):
            steps.append(_rows_step_of(saved, step, columns, split))
            break
        its_steps = [*training.run(step, columns, split),
                     *_own_unit_step_of(saved.model, step, split)]
        reads = _earlier_columns_of(its_steps)
        if reads:
            if earlier not in steps:
                steps.append(earlier)
            read_there = earlier["parameters"]["columns"]
            read_there |= _raw_types_of(saved, saved.columns_behind(reads))
            steps += _repeat_on_earlier(
                every_step, [*saved.behind(reads), *saved.columns_behind(reads)], copied)
        every_step += its_steps
        # A column prepare made can be one that no new row needs, such as the Target.
        is_needed = own.get("name", "") in behind or own.get("name") not in saved.model.columns
        if is_needed and function != _TARGET_STEP:
            steps += its_steps
    return steps


def _rows_step_of(saved: SavedModel, step: dict[str, object], columns: dict[str, pd.Series],
                  split: dict[str, object]) -> dict[str, object]:
    """The step that reads the Predictors of `saved` as the model does, in place of the Replay
    script's `step` that makes the rows it is fitted on. The ranges it is given are of the
    numbers it reads and of each number they are made from, and of each date the script reads,
    by which it says how many new rows are later than Training's."""
    given = step["parameters"]
    if step["function"] == "prepare_rows":
        categories, fitted = categories_read(columns, split, given)
    else:
        categories, fitted = followed_categories_read(columns, split, given)
    predictors = given["predictors"]
    made_from = saved.made_from(predictors)
    behind = predictors
    if not saved.model.is_network:
        behind = saved.behind(predictors, slice(0, 0))
    ranged = [name for name in dict.fromkeys(behind)
              if name in columns and name not in categories
              and pd.api.types.is_numeric_dtype(columns[name])]
    ranged += [name for name in saved.columns_behind(predictors)
               if pd.api.types.is_datetime64_any_dtype(columns[name])]
    coordinates = {name for name in ranged
                   if saved.origin.types.get(name, {}).get("type") in COORDINATE_LIMITS}
    ranges = ranges_of(columns, ranged, fitted, made=set(made_from), coordinates=coordinates)
    return _step("rows_as_read", predictors=predictors, categories=categories, ranges=ranges,
                 made_from=made_from | saved.made_from(list(ranges)))


def _own_unit_step_of(model: ReplayedModel, step: dict[str, object], split: dict[str, object]
                      ) -> list[dict[str, object]]:
    """The step that takes a row's own Unit out of the mean Target the Replay script's `step`
    makes, where the run held back rows of a Unit that Training rows hold too; else none, since
    a new row's Unit is then as new as theirs were."""
    given = step["parameters"]
    if step["function"] == "add_target_means":
        names, categories, classes = given["names"], [given["source"]], given["classes"]
        unit, units = model.features[names[0]]["settings"].get("unit"), "split_units"
    elif step["function"] == "add_combined_means":
        names, categories, classes = [given["name"]], given["categories"], [None]
        unit, units = model.target_read["unit_key"], "units"
    else:
        return []
    training = replay_functions.training_rows_of(split)
    held_back = split["is_read"] & (split["part"] > 0)
    if (unit is None or model.home().column(unit)["sources"]
            or not np.isin(split[units][held_back], split[units][training]).any()):
        return []
    return [_step("leave_own_unit_out", names=names, categories=categories, unit=unit,
                  target=model.target, classes=classes)]


def _earlier_columns_of(steps: list[dict[str, object]]) -> list[str]:
    """The columns of the Study's own rows that `steps` read."""
    names: dict[str, None] = {}
    for step in steps:
        if step["function"] in READS_EARLIER:
            for parameter in READS_EARLIER[step["function"]]:
                value = step["parameters"][parameter]
                names |= dict.fromkeys(value if isinstance(value, list) else [value])
    return list(names)


def _repeat_on_earlier(steps: list[dict[str, object]], names: list[str],
                       copied: list[dict[str, object]]) -> list[dict[str, object]]:
    """Repeat each of `steps` that makes or changes one of the columns `names` on the Study's
    own rows in place of the new ones, and return the steps that do. Those repeated already are
    in `copied`, which gains the new ones."""
    copies = []
    for step in steps:
        given = step["parameters"]
        made = {given.get("name"), *given.get("names", []),
                *given.get("last_values", {}).values(), *given.get("summaries", {})}
        if step in copied or not made & set(names):
            continue
        copied.append(step)
        reads = step.get("reads", written_as(step["function"]).reads)
        reads = reads.replace("columns", 'earlier["columns"]').replace("unusual", "[]")
        if step["function"] == "add_linked_rows":
            given = given | {"are_new": False}
        copies.append(step | {"reads": reads, "parameters": given,
                              "note": "Do the same for the Study's own rows."})
    return copies


def _new_levels_step_of(model: ReplayedModel, columns: dict[str, pd.Series],
                        split: dict[str, object], replayed: list[dict[str, object]]
                        ) -> list[dict[str, object]]:
    """The step that notes a level no Training row held, of each category that `model` reads, or
    that a number learned by level or an interaction of its is made from; none where it reads no
    such category. The ranges of a number, and yes and no, are the same whatever the rows."""
    names = dict.fromkeys(model.predictors())
    for made in model.interactions_read().values():
        names |= dict.fromkeys(made["sources"])
    for step in replayed:
        if step["function"] in ("add_level_counts", "add_group_count", "add_target_means"):
            names[step["parameters"]["source"]] = None
    training = replay_functions.training_rows_of(split)
    seen = {}
    for name in names:
        if (name not in columns or not isinstance(columns[name].dtype, pd.CategoricalDtype)
                or is_yes_no_column(columns[name])
                or model.features.get(name, {}).get("kind") == "quantile bins"):
            continue
        levels = training_levels_of(columns, name, training)
        seen[name] = sorted(levels.dropna().unique().tolist())
    return [_step("note_new_levels", seen=seen)] if seen else []
