"""The recipes explore leaves in its Data packet: for each model a Replay script can make
again, one JSON file of the model's steps in order, with the scores the run published and the
versions it ran on. A recipe holds no row of the data. `replay_script` says what a recipe
holds, and builds the script from it.

Only the shallow tree of a number Target has one so far, fitted on Predictors read straight
from the Raw data or made from them by the features in `_FEATURE_STEPS`. Where a model reads
anything else, `reason_without_script_of` says what, and it gets no recipe: a script that
skipped a step would score another model.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .artifacts import artifact_id_of
from .cache import NUMBER_TYPES, read_column_index
from .clean_dataset import LEFT_OUT_COLUMN, CleanOrigin
from .comparing import SCORES_PREFIX
from .intervals import confidence_of, interval_ends_of, resamples_of
from .model_cards import card_id_of
from .page import escaped_text
from .paths import CLEANING_FOLDER, PACKET_FOLDER
from .read import raw_file_hashes
from .records import StepInputs
from .replay_script import RECIPE_VERSION, write_script
from .report import ReportLinks, guide_link
from .run_file import SAMPLE_ROWS_SETTING
from .steps_explore import MODELS_PROFILE, PROFILE, SEED, WITH_INTERACTIONS
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import MOST_LEVELS, RARE_LEVEL_ROWS, TREE_LEAF_ROWS, TREE_LEAF_SHARE
from .suite_transforms import DAY_OF_WEEK_ID
from .wording import joined_as_list

# The one row of the models table that has a Replay script so far.
REPLAYED_ROW = "shallow_tree"
# In the Data packet: the folder of the recipes and their scripts, and the file that says how
# to run one.
REPLAY_FOLDER = "replay"
README_FILE = "README.md"
GUIDE_ENTRY = "replay-script"
# The column types a script can clean. The others, such as free text, no model reads as they
# are.
_CLEANED_TYPES = ("numeric", "integer", "date", "timestamp", "boolean", "categorical",
                  "ordinal", "identifier")
# What a scores table holds before its measures.
_LAST_LABEL = "units"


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
    step's `setup` and its Model `card`. Of the run: its confidence `level`, its `versions`, and
    the `scores` tables it published, by part of the Split. Its Clean dataset's `origin`, and
    whether the packet's rows file `is_shared` with other Clean datasets."""

    profile: dict[str, object]
    setup: dict[str, object]
    card: dict[str, object]
    level: float
    versions: dict[str, str]
    scores: dict[str, pd.DataFrame]
    origin: CleanOrigin
    is_shared: bool

    def predictors(self) -> list[str]:
        """Every Predictor of the Target's plain models, since a row counts only where it holds
        them all."""
        names = {}
        for set_name, listed in self.setup["predictor_sets"].items():
            if set_name != WITH_INTERACTIONS:
                names |= dict.fromkeys(listed)
        return list(names)

    def features(self) -> list[dict[str, object]]:
        """Each feature explore made that a plain model reads."""
        wanted = set(self.predictors())
        return [feature for feature in self.setup.get("features", [])
                if wanted.intersection(feature["names"])]

    def columns(self) -> list[str]:
        """Each column of the Clean dataset the script reads: the Target, the Unit key, and the
        Predictors and what the features are made from."""
        made = set()
        for feature in self.features():
            made.update(feature["names"])
        names = dict.fromkeys([self.profile["target"]])
        if self.profile["unit_key"] is not None:
            names[self.profile["unit_key"]] = None
        names |= dict.fromkeys(name for name in self.predictors() if name not in made)
        for feature in self.features():
            names |= dict.fromkeys(feature["sources"])
        return list(names)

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

    def raw_columns(self) -> list[str]:
        """Each column the script reads from the Raw data."""
        return list(dict.fromkeys(self.source_of_day(name) or name for name in self.columns()))


def reason_without_script_of(model: ReplayedModel) -> str | None:
    """Why `model` can't have a Replay script yet, as the end of a sentence, or None where it
    can."""
    reason = _reason_in_the_fit_of(model)
    if reason is not None:
        return reason
    for feature in model.features():
        if feature["kind"] not in _FEATURE_STEPS or "source_fill" in feature["parameters"]:
            return (f"the Target's models read the feature {feature['names'][0]}, which a "
                    "script can't make yet")
    for name in model.columns():
        if model.profile["top_levels"].get(name) or not _is_made_again(model, name):
            return (f"the Target's models read {name}, which EDA Helper changed after reading "
                    "it, in a way a script can't repeat yet")
    return None


def _reason_in_the_fit_of(model: ReplayedModel) -> str | None:
    """`reason_without_script_of`, from how the data were cleaned and the model fitted."""
    if model.origin.scripts:
        named = joined_as_list([script.file_name for script in model.origin.scripts])
        return f"its Raw data went through a Cleaning script ({CLEANING_FOLDER}/{named})"
    if model.profile["target_type"] not in NUMBER_TYPES:
        return "its Target isn't a number"
    if not model.card["choices"]["plain_fit"]:
        return "the search chose its settings"
    if model.card["interactions"]:
        return "it reads interactions"
    if model.setup["fills"]:
        filled = joined_as_list(list(model.setup["fills"]))
        return f"missing numbers were filled ({filled})"
    return None


def _is_made_again(model: ReplayedModel, name: str) -> bool:
    """Whether a script can make the column `name`: read from the Raw data as its type and no
    more, or the day of the week of one that is."""
    raw = model.source_of_day(name) or name
    if model.origin.types.get(raw, {}).get("type") not in _CLEANED_TYPES:
        return False
    return {name, raw} <= model.saved_columns() and all(
        entry.left_as_it_was or str(entry.decision_id).startswith(("type:", "missing:"))
        for entry in model.origin.lineage if entry.column == raw)


def recipe_of(name: str, model: ReplayedModel) -> dict[str, object]:
    """The recipe of `model`, called `name`, one `reason_without_script_of` finds nothing
    against."""
    return {"version": RECIPE_VERSION, "model": name, "steps": _steps_of(model),
            "published": published_scores_of(model.scores, model.card),
            "versions": model.versions}


def _step(function: str, **parameters: object) -> dict[str, object]:
    """One step of a recipe."""
    return {"function": function, "parameters": parameters}


def _steps_of(model: ReplayedModel) -> list[dict[str, object]]:
    """The steps of `model`, from the Raw data to its scores."""
    sources = {}
    for source in model.origin.sources:
        files = raw_file_hashes(str(source["path"]), source["files"])
        sources[str(source["path"])] = {path: file["sha256"] for path, file in files.items()}
    saved = model.saved_columns()
    steps = [
        _step("read_split", sources=list(sources),
              clean_dataset=model.origin.folder.name if model.is_shared else None,
              left_out=LEFT_OUT_COLUMN in saved, weighted=WEIGHT_COLUMN in saved),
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
    # The models pool a category's levels another way once explore has made any Predictor.
    has_made = bool(model.setup.get("features") or model.setup.get("interaction_names"))
    settings = {entry["setting"]: entry["value"] for entry in model.card["settings"]}
    return [
        *steps,
        _step("prepare_rows", target=model.profile["target"], unit=model.profile["unit_key"],
              predictors=model.predictors(), unpooled=unpooled, features=has_made,
              fewest_rows=RARE_LEVEL_ROWS, most_levels=MOST_LEVELS),
        _step("fit_shallow_tree",
              predictors=model.setup["predictor_sets"][model.card["predictor_set"]],
              depth=settings["depth"], leaf_rows=TREE_LEAF_ROWS, leaf_share=TREE_LEAF_SHARE,
              sample_rows=model.setup["settings"].get(SAMPLE_ROWS_SETTING.name,
                                                      SAMPLE_ROWS_SETTING.default),
              seed=SEED),
        _step("predict_shallow_tree"),
        _step("score_number_target", seed=SEED, resamples=resamples_of(model.level),
              interval_ends=list(interval_ends_of(model.level)))]


def published_scores_of(scores: dict[str, pd.DataFrame], card: dict[str, object]
                        ) -> list[dict[str, object]]:
    """Each score the run published of the model of `card`, from its `scores` tables by part,
    interval ends included. One with no finite value is left out, such as R squared where every
    row of a part holds the same Target value: there is no number to compare."""
    published = []
    for part, table in scores.items():
        rows = table[(table["row"] == card["model"])
                     & (table["predictor_set"] == card["predictor_set"])]
        measures = list(table.columns)[list(table.columns).index(_LAST_LABEL) + 1:]
        for measure in measures:
            published += [{"part": part, "measure": measure, "value": float(value)}
                          for value in rows[measure] if math.isfinite(value)]
    return published


def _write_replay_files(packet: Path, models: dict[str, ReplayedModel]) -> dict[str, str]:
    """Write to `packet` the recipe and Replay script of each of `models`, by name, that can
    have one, and a README that says how to run them. Return why each of the others has none."""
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
        scripts.append(write_script(recipe))
    if scripts:
        (packet / README_FILE).write_text(_readme_of([script.name for script in scripts]),
                                          encoding="utf-8", newline="\n")
    return reasons


def _readme_of(scripts: list[str]) -> str:
    """The packet's README: what each of `scripts` does and how to run it."""
    commands = "\n".join(f"       python {REPLAY_FOLDER}/{script}" for script in scripts)
    return f"""# This Data packet

It holds the data behind each result of the Report. `trace.json` lists each file and the step
that made it.

## Check a model with its Replay script

A Replay script makes one model and its scores again from the Raw data, and compares the scores
with the ones the Report gives. It takes as given what the run chose (the Split, how to read
each column, the list of Predictors and every setting), and works out again the cleaned values,
the Predictors made from them, the fit, the predictions and the scores.

It doesn't need EDA Helper. The Toolbox hasn't run it. A script's name gives the Target, the
model and its set of Predictors: "full" is every Predictor explore offered the models.

1. Open a terminal in this folder, with Python 3.12 or newer, numpy, pandas and scikit-learn
   installed. `requirements.txt` lists the versions the run used. The script also runs on
   others, and names each one that differs.
2. Run the script:

{commands}

   If you copied this folder out of its Study, add the Study's folder at the end, in quotes,
   such as `python {REPLAY_FOLDER}/{scripts[0]} "C:/work/my study"`.
3. Read the last line. "matches" alone means that every score is within 1 part in 1,000,000 of
   the published one, on the same Raw data and the same versions of Python and the packages it
   needs. "Not reproduced" means that the script had nothing to work from, and the line says
   what is missing. Otherwise the line says what differs. The table above it gives each score
   both ways, and `number_scores_of` in the script says what each score is.

The script writes the same result to a `-result.json` file beside itself. It never changes your
data. If a Raw data file isn't found, it starts from the Study's Clean dataset and says so.

The `.json` file of the same name is the script's recipe: the list of steps it was built from.
"""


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
        files = joined_as_list([f"{PACKET_FOLDER}/{REPLAY_FOLDER}/{name}.py" for name in ready])
        sentences.append(
            "The Data packet has one for "
            f"{joined_as_list(ready)}: {files}. The packet's {README_FILE} says how to run it. "
            "The Toolbox hasn't run it. So far only a shallow tree can have one.")
    sentences += [f"{name} has no Replay script yet, because {reason}."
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
    of `datasets`. A time to event, whose models keep no such record, is left out."""
    if "models" not in inputs.earlier:
        return []
    data_by_id = _artifact_data_of(inputs)
    modelled = []
    for artifact_id, profile in data_by_id.items():
        if artifact_id.startswith(f"{PROFILE}-") and profile["dataset"] in datasets:
            setup = data_by_id.get(artifact_id_of(MODELS_PROFILE, profile["target"]))
            if setup is not None:
                modelled.append((profile, setup))
    return modelled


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
                  "confirmation": artifact_id_of("table:confirmation-scores", target)}
        scores = {part: data_by_id[table_id] for part, table_id in tables.items()
                  if table_id in data_by_id}
        for artifact_id, card in data_by_id.items():
            if artifact_id.startswith(f"{card_id_of(target)}-") and (
                    card["target"], card["model"]) == (target, REPLAYED_ROW):
                models[artifact_id.partition(":")[2]] = ReplayedModel(
                    profile=profile, setup=setup, card=card, scores=scores, versions=versions,
                    level=confidence_of(inputs.run_file), origin=origin,
                    is_shared=len(origins) > 1)
    reasons = _write_replay_files(packet, models)
    return _replay_html(models, reasons, list(dict.fromkeys(older)), links)
