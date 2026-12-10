"""A run's saved models, outside its Data packet, and their Model cards."""

from __future__ import annotations

import copy
import datetime
import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NoReturn

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of, citation_file_of
from .cache import read_column_index, typed_column
from .clean_dataset import open_clean_dataset
from .cleaning import _name_without_ending, cleaned_raw_chunks
from .column_types import ColumnProfile
from .lineage import decision_in, read_lineage, script_hash_of, stands
from .missing_data import Fill
from .model_cards import (
    RoteFeature, card_id_of, design_of, feature_recipes_of, pointwise_feature_columns,
    refit_of,
)
from .paths import CLEANING_FOLDER, PACKET_FOLDER, RUN_FILE
from .period_search import OUTSIDE, period_column_from_labels
from .read import free_memory_bytes, rows_per_chunk
from .records import CleaningScriptRecord, LineageEntry, Proposal
from .refusals import Refused, refuse
from .run_file import MODEL_PREDICTOR_SETS, read_run_file
from .segments import SegmentCondition, rows_meeting
from .steps_explore import MODELS_PROFILE, PROFILE
from .steps_explore_models import _curve_rows_again_of, _model_rows_again_of
from .steps_prepare import _decided_types, _kept_change
from .suite_models import FittedModel as ModelFit
from .suite_models import (
    BAYESIAN_NETWORK_ROW, NUMBER_TYPES, TRAINING, ModelRows, _terms_of, model_name_of,
    model_row, predictions_of,
)
from .suite_transforms import transform_row
from .text import number_text
from .wording import count_of
from .workflows import RUN_FOLDER_PATTERN

MODELS_FOLDER = "models"
MODELS_INDEX = "models.json"
PREDICTIONS_FOLDER = "predictions"
UNREADABLE_MODEL = object()
PORTABLE_NAME = re.compile(r"[a-z0-9_][a-z0-9_.-]*")
DEVICE_NAMES = {"con", "prn", "aux", "nul", *(f"com{n}" for n in range(10)),
                *(f"lpt{n}" for n in range(10))}


@dataclass(frozen=True, kw_only=True)
class FittedModel:
    """One of the models a run fitted, as `run.model(target, model, predictors)` loads it.

    Print the fitted model for a summary, or read its `card` for the full Model card.
    """

    _fit: ModelFit
    _card: dict[str, object]
    _run_folder: Path

    def __str__(self) -> str:
        """The model's formula or its fitted settings, with its ordered Predictors."""
        card = self._card
        title = f"Model card: {card['model']} ({card['predictor_set']}) for {card['target']}"
        predictors = ", ".join(self._fit.predictors)
        lines = [title, f"Predictors: {predictors}" if predictors else "No Predictors."]
        if "formula" in card:
            lines.extend([str(card["formula"]), f"Link function: {card['link']}"])
        if card["settings"]:
            settings = ", ".join(f"{row['setting']} = {row['value']}"
                                 for row in card["settings"])
            lines.append(f"Settings: {settings}")
        lines.append(f"Seed: {number_text(card['seed'])}")
        lines.append("The Data packet's Model card holds the full details.")
        return "\n".join(lines)

    def __repr__(self) -> str:
        """Show the same Model card summary when a notebook displays this model."""
        return str(self)

    def predict(self, path: str | Path) -> Path:
        """Predict on new data: the Raw data file, or the Batch folder, at `path`, read the way
        the run read its own, through the Study's Cleaning scripts, a chunk at a time.
        With several original sources, use the original source name for one file or give a
        Batch folder containing files named for their sources.

        Saved target-encoding means apply to Units absent from Training. Choose a model
        without group ranks or lag and rolling features for a new Raw file. Those features
        need reference rows. When the Toolbox rebuilds a saved fit, it uses the original
        Clean dataset.

        Each chunk's columns get the types, transforms, pooled levels and fills the run gave
        its own, and are then predicted. The predictions are written as they are made, never
        all held at once, to a CSV file in the run's `predictions/` folder named for the model
        and the day. Fits of the same model on different Targets or Predictor sets use that
        same file. Copy it before predicting again if you want to compare the tables.

        - `row`, its original row number starting at 1, and `unit_key` when the run has one;
        - `prediction` for a number Target, or `chance_<class>` for each class's probability;
        - `uncertain_because`, explaining a blank prediction or flagging an input, such as
          "level 'X' of site not seen in Training", "price 9,400 above the Training range"
          or "price missing, filled with 12.4"; empty when nothing applies.

        A row whose Predictor cannot be read or filled has a blank prediction and a reason.
        It prints how many rows each kind of reason marks. A row can count under several
        reasons. It returns the CSV file's path.

        It takes a path only. To predict on a DataFrame, write it to a CSV file first, such as
        `frame.to_csv("new_orders.csv", index=False)`, and pass that file's path, so its rows
        go through the same Cleaning scripts and type reading as the run's own.
        """
        if not isinstance(path, str | Path):
            refuse("Give predict the path of a Raw data file or Batch folder. For a DataFrame, "
                   "write it out first with frame.to_csv('new_orders.csv', index=False), "
                   "then pass 'new_orders.csv'.")
        return _write_predictions(self, Path(path))

    @property
    def card(self) -> dict[str, object]:
        """This model's Model card, as a dict: the same as its JSON copy in the run's Data
        packet (`packet/model-card/<target>-<model>-<predictors>.json`), and holding no data
        rows.

        It holds the Predictors in order, with each transform's setting (such as a Box–Cox
        λ, which the Statistics guide explains) and each pooled level. For a model with a
        formula (such as OLS or Logit), it holds the formula written out, its link function
        (how the formula's result is turned into the Target's scale) and every coefficient with
        its interval, so the model can be rebuilt by hand. For the shallow tree, it holds its
        rules; for any other model, its settings, seed, sample, the libraries' versions and how
        much each Predictor matters to it. Under `sha256` it holds the recorded hash of the
        model's saved file.
        """
        return copy.deepcopy(self._card)


def model_path_of(target: str, model: str, predictors: str) -> Path:
    """The file under `models/`, with a portable folder name for any Target."""
    return model_target_folder_of(target) / f"{model}-{predictors}.pkl"


def model_target_folder_of(target: str) -> Path:
    """The folder under `models/` for one Target, safe for use as a path component."""
    folder = target
    if (not PORTABLE_NAME.fullmatch(target) or target.endswith(".")
            or target.split(".", 1)[0] in DEVICE_NAMES or len(target) > 80):
        folder = "~" + hashlib.sha256(target.encode("utf-8")).hexdigest()
    return Path(folder)


def write_model_file(path: Path, fit: ModelFit) -> str:
    """Save one fit outside the packet and return the SHA-256 of the exact saved file."""
    import pickle

    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        pending = Path(folder) / path.name
        with pending.open("wb") as handle:
            pickle.dump(fit, handle, protocol=5)
        with pending.open("rb") as handle:
            sha256 = hashlib.file_digest(handle, "sha256").hexdigest()
        pending.replace(path)
    return sha256


def load_model_file(study_folder: Path, path: Path, sha256: str) -> object:
    """Load the verified bytes from this Study, or return `UNREADABLE_MODEL` if incompatible."""
    import pickle

    study_folder = study_folder.resolve()
    resolved = path.resolve()
    if not resolved.is_relative_to(study_folder):
        refuse("Open a saved model from a run in this Study.")
    parts = resolved.relative_to(study_folder).parts
    if (len(parts) != 4 or not RUN_FOLDER_PATTERN.fullmatch(parts[0])
            or parts[1] != MODELS_FOLDER or resolved.suffix != ".pkl"
            or not (study_folder / parts[0] / RUN_FILE).is_file()):
        refuse("Open a saved model from the models folder of a run in this Study.")
    if not resolved.is_file():
        refuse(f"The saved model file {resolved.name} is missing. Restore it from a backup "
               "of this run or start a new explore run to fit a new model.")
    data = resolved.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        refuse(f"{resolved.name} changed since the run. Restore the saved file or run the "
               "Workflow again to fit a new model.")
    try:
        return pickle.loads(data)
    except Exception:
        return UNREADABLE_MODEL


def read_model_hashes(run_folder: Path) -> dict[str, str]:
    """Each model file's hash, keyed by its path under the run's `models/` folder."""
    path = _models_folder_of(run_folder) / MODELS_INDEX
    if not path.is_file():
        return {}
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        refuse("Cannot read models/models.json. Restore it from a backup of this run or "
               "start a new explore run to save its models.")
    if not isinstance(saved, dict) or not all(isinstance(key, str) and isinstance(value, str)
                                              for key, value in saved.items()):
        refuse("models/models.json no longer lists the files and their hashes. Restore it "
               "from a backup of this run or start a new explore run to save its models.")
    return saved


def write_model_hashes(run_folder: Path, hashes: dict[str, str]) -> None:
    """Replace the run's model index after all files it lists have been saved."""
    folder = _models_folder_of(run_folder)
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as pending_folder:
        pending = Path(pending_folder) / MODELS_INDEX
        pending.write_text(json.dumps(hashes, ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8", newline="\n")
        pending.replace(folder / MODELS_INDEX)


def _models_folder_of(run_folder: Path) -> Path:
    """The run's own models folder, separate from its packet or any linked folder."""
    folder = run_folder.resolve() / MODELS_FOLDER
    if folder.is_symlink():
        refuse("Keep the models folder inside this run, separate from its Data packet.")
    return folder


def open_saved_model(run_folder: Path, target: str, model: str,
                     predictors: str, *, allow_refit: bool = True) -> FittedModel:
    """Open a fit and its Model card, refitting an unreadable fit only where allowed."""
    if predictors not in MODEL_PREDICTOR_SETS:
        refuse("Choose predictors='full' or predictors='pruned', as named in the Leaderboard.")
    hashes = read_model_hashes(run_folder)
    if not isinstance(target, str) or not isinstance(model, str):
        refuse("Give the Target and model names as strings, as named in the Leaderboard.")
    path = model_path_of(target, model, predictors)
    if not PORTABLE_NAME.fullmatch(model) or path.as_posix() not in hashes:
        _refuse_model_not_saved(run_folder, hashes, target, model)
    card_id = card_id_of(target, model_name_of(model, predictors))
    card = _read_packet_json(run_folder, card_id)
    sha256 = hashes[path.as_posix()]
    if card.get("sha256") != sha256:
        refuse(f"The Model card and models/models.json disagree on the saved {model}'s hash. "
               "Restore both from the same backup of this run or start a new explore run.")
    fit = load_model_file(run_folder.parent, run_folder / MODELS_FOLDER / path, sha256)
    if fit is UNREADABLE_MODEL:
        if not allow_refit:
            refuse(f"The installed libraries could not open the fit of {model} for {target}. "
                   "Use the library versions in the original Run summary, or start a new "
                   "Explore run.")
        return _refit_saved_model(run_folder, target, model, predictors, card)
    if not isinstance(fit, ModelFit) or fit.row != model or fit.predictor_set != predictors:
        refuse(f"The saved file for {model} ({predictors}) does not hold that model.")
    print(f"Loaded {model} ({predictors}) for {target} from this run's saved models.")
    return FittedModel(_fit=fit, _card=card, _run_folder=run_folder)


def _refuse_model_not_saved(run_folder: Path, hashes: dict[str, str], target: str,
                            model: str) -> NoReturn:
    """Say which fits and Targets can be opened instead."""
    if not hashes:
        workflow = run_folder.name.split("-", 2)[1]
        if workflow != "explore":
            refuse(f"{workflow} fits no models for {target}. Use an explore run that saved "
                   "models.")
        refuse(f"This run has no saved models for {target}. Start a new explore run to "
               "fit and save its models.")
    target_folder = model_target_folder_of(target)
    names = sorted(_fit_name_of_path(Path(path))
                   for path in hashes if Path(path).parent == target_folder)
    if not names:
        folders = {Path(path).parent for path in hashes}
        targets = sorted(_saved_target_names(run_folder, folders))
        refuse(f"This run saved no models for {target}. Choose a Target it did fit: "
               f"{', '.join(targets)}.")
    refuse(f"This run saved no matching fit of {model} for {target}. The saved fits are "
           f"{', '.join(names)}.")


def _fit_name_of_path(path: Path) -> str:
    """The Leaderboard name corresponding to a saved model's file."""
    model, _, predictors = path.stem.rpartition("-")
    return model_name_of(model, predictors)


def _saved_target_names(run_folder: Path, folders: set[Path]) -> set[str]:
    """The names on Model cards for Targets in the current model index."""
    names = set()
    files = (run_folder / PACKET_FOLDER / "model-card").glob("*.json")
    for path in files:
        card = json.loads(path.read_text(encoding="utf-8"))
        name = card["target"]
        if model_target_folder_of(name) in folders:
            names.add(name)
    return names


def _read_packet_json(run_folder: Path, artifact_id: str) -> dict[str, object]:
    """Read one JSON Artifact the run saved."""
    try:
        path = citation_file_of(artifact_id, run_folder / PACKET_FOLDER)
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("a model Artifact holds a JSON object")
        return data
    except (OSError, ValueError, Refused):
        refuse(f"Cannot read {artifact_id} in this run's Data packet. Restore the packet from "
               "a backup of this run or start a new explore run.")


def read_model_rows(run_folder: Path, card: dict[str, object], *,
                     for_curve: bool = False) -> ModelRows:
    """Rebuild the original rows, or replay the curve's Validation design without fitting."""
    target = card["target"]
    profile = _read_packet_json(run_folder, artifact_id_of(PROFILE, target))
    setup = _read_packet_json(run_folder, artifact_id_of(MODELS_PROFILE, target))
    read_rows = _curve_rows_again_of if for_curve else _model_rows_again_of
    return read_rows(run_folder.parent, profile, setup, seed=card["seed"],
                     level=card["level"], model=card["model"])


def _refit_saved_model(run_folder: Path, target: str, model: str, predictors: str,
                       card: dict[str, object]) -> FittedModel:
    """Refit one model on the rows and at the choices the original run used: from its Model
    card and the Clean dataset alone (`model_cards.refit_of`), never searching again. A
    Bayesian network, and a model whose card holds no design (written before cards did),
    is fitted again from the models step's record in the Data packet."""
    if card["model"] == BAYESIAN_NETWORK_ROW or "design" not in card:
        fit = model_row(model).fit(read_model_rows(run_folder, card), predictors)
        source = "the run's settings, Clean dataset and seed"
    else:
        columns = open_clean_dataset(run_folder.parent / str(card["dataset"]))
        fit = refit_of(card, design_of(card, columns))
        source = "its Model card and the run's Clean dataset, at the choices the run made"
    print(f"The installed libraries couldn't read the saved {model} model. "
          f"Fitted it again for {target} from {source}. "
          "The file stayed in place. The Model card's hash is for that saved file.")
    return FittedModel(_fit=fit, _card=card, _run_folder=run_folder)


# --- Replaying a run's Predictors on new Raw data ---------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Transform:
    """One column made by an accepted prepare Decision, with its original inputs."""

    name: str
    proposal: Proposal
    change: dict[str, object]


@dataclass(frozen=True, kw_only=True)
class _Replay:
    """The small saved settings and Training summaries each new chunk reads."""

    rows: ModelRows
    raw_types: dict[str, dict[str, object]]
    transforms: list[_Transform]
    features: list[RoteFeature]
    top_levels: dict[str, dict[str, object]]
    seen_levels: dict[str, np.ndarray]
    pooled_levels: dict[str, str]
    held_only_levels: dict[str, np.ndarray]
    bounds: dict[str, tuple[float, float]]
    unit_key: str | None
    sources: list[str]
    scripts: list[CleaningScriptRecord]


@dataclass(frozen=True, kw_only=True)
class _Reasons:
    """The reasons present in one chunk and the table's bounded counts by reason."""

    counts: Counter[str]
    pieces: list[pd.Series]


def _replay_of(model: FittedModel) -> _Replay:
    """Recover the exact preparation recipe and original Training encoding once."""
    target = model._card["target"]
    folder = model._run_folder
    if _read_packet_json(folder, card_id_of(target, model._fit.name)) != model._card:
        refuse("This model's card changed after it was opened. Call run.model again to "
               "open the current model and its preparation settings.")
    profile = _read_packet_json(folder, artifact_id_of(PROFILE, target))
    if model._fit.row == BAYESIAN_NETWORK_ROW:
        profile = profile | {"top_levels": {}}
    clean_folder = folder.parent / profile["dataset"]
    prepare = read_run_file(clean_folder / RUN_FILE)
    lineage, scripts = read_lineage(clean_folder)
    trained = read_model_rows(folder, model._card)
    indicators = {fill.indicator for fill in trained.fills if fill.indicator is not None}
    needed = [name for name in model._fit.predictors if name not in indicators]
    if model._fit.row == BAYESIAN_NETWORK_ROW:
        fitted_features, sources = [], needed
    else:
        fitted_features, sources = _pointwise_recipes(folder, target, needed)
    raw_types, transforms = _recipes_of(clean_folder, prepare, profile, lineage, sources)
    bounds = _training_bounds_of(model._fit, trained, needed)
    seen, pooled, held_only = _training_levels_of(clean_folder, profile, trained, needed)
    empty = np.empty(0)
    rows = replace(trained, predictors={}, values=empty, part=empty, filled=empty,
                   units=None, weights=None, counts=pd.DataFrame(), pooled=pd.DataFrame(),
                   sample=replace(trained.sample, rows=empty))
    return _Replay(rows=rows, raw_types=raw_types, transforms=transforms,
                   features=fitted_features, held_only_levels=held_only,
                   top_levels=profile["top_levels"], seen_levels=seen, pooled_levels=pooled,
                   bounds=bounds, unit_key=profile["unit_key"],
                   sources=prepare["inputs"]["raw_data_sources"], scripts=scripts)


def _pointwise_recipes(folder: Path, target: str, needed: list[str]
                        ) -> tuple[list[RoteFeature], list[str]]:
    """Recover saved feature recipes for new rows and the original columns they read."""
    setup = _read_packet_json(folder, artifact_id_of(MODELS_PROFILE, target))
    fitted = []
    sources = set(needed)
    for feature in reversed(feature_recipes_of(setup)):
        if not sources.intersection(feature.names):
            continue
        if feature.kind in ("group aggregates", "lags and rolling windows"):
            refuse(f"This model reads {feature.kind}. Predicting from a new Raw data file "
                   "requires its reference rows. Use a model without that feature.")
        fitted.append(feature)
        sources.difference_update(feature.names)
        sources.update(feature.sources)
    return list(reversed(fitted)), sorted(sources)


def _recipes_of(clean_folder: Path, prepare: dict[str, object], profile: dict[str, object],
                 lineage: list[LineageEntry], names: list[str]
                 ) -> tuple[dict[str, dict[str, object]], list[_Transform]]:
    """The necessary source columns' types and their accepted prepare transforms."""
    by_name = _transform_recipes_of(prepare, lineage)
    by_name.update(_period_recipes_of(clean_folder, profile["derived_sets"]))
    needed = set(names)
    for transform in reversed(list(by_name.values())):
        if transform.name in needed:
            needed.update(transform.proposal.columns)
    try:
        data = json.loads((clean_folder / "profile.json").read_text(encoding="utf-8"))
        profiles = [ColumnProfile(**fields) for fields in data["profiles"]]
    except (OSError, ValueError, KeyError, TypeError):
        refuse(f"Cannot read the preparation profile for {clean_folder.name}. Re-export that "
               "Clean dataset to make its fitted types available.")
    types = _decided_types(profiles, prepare["decisions"])
    raw_types = {}
    for name in sorted(needed - by_name.keys()):
        if name in types:
            raw_types[name] = types[name]
        elif name in profile["types"]:
            raw_types[name] = {"type": profile["types"][name]}
        else:
            refuse(f"Cannot recover how {name!r} was prepared. Restore the model's original "
                   "Clean dataset and any Derived sets before predicting.")
    return raw_types, [value for name, value in by_name.items() if name in needed]


def _transform_recipes_of(prepare: dict[str, object], lineage: list[LineageEntry]
                          ) -> dict[str, _Transform]:
    """The changes prepare actually made, in dependency order."""
    proposals = {entry["id"]: entry for entry in prepare["proposals"]}
    transforms = {}
    for entry in lineage:
        data = proposals.get(entry.decision_id)
        if data is None or entry.left_as_it_was:
            continue
        proposal = Proposal(**data)
        decision = decision_in(prepare["decisions"], proposal.id)
        if decision is None:
            continue
        if "transform" in proposal.change:
            change = _kept_change(proposal, decision)
        elif proposal.id.startswith("was_missing:"):
            change = {"transform": "was_missing"}
        else:
            continue
        transforms[entry.column] = _Transform(name=entry.column, proposal=proposal,
                                               change=change)
    return transforms


def _period_recipes_of(clean_folder: Path, derived_sets: list[str]) -> dict[str, _Transform]:
    """The accepted Period proposals kept alongside their derived columns."""
    recipes = {}
    for derived in derived_sets:
        folder = clean_folder.parent / derived
        if not (folder / RUN_FILE).is_file():
            continue
        held = {column["name"] for column in read_column_index(folder)["columns"]}
        run = read_run_file(folder / RUN_FILE)
        for data in run["proposals"]:
            name = data["change"].get("column")
            decision = decision_in(run["decisions"], data["id"])
            if (name in held and data["id"].startswith("period_column:")
                    and stands(decision, ("accept",))):
                recipes[name] = _Transform(name=name, proposal=Proposal(**data),
                                           change=data["change"] | {"transform": "period"})
    return recipes


def _training_bounds_of(fit: ModelFit, rows: ModelRows,
                         names: list[str]) -> dict[str, tuple[float, float]]:
    """The numeric ranges the fit saw, including any sample limit it used."""
    sampled = np.flatnonzero(rows.part == TRAINING)
    if fit.sample is not None:
        sampled = sampled[fit.sample.rows]
    bounds = {}
    for name in names:
        if name in rows.levels:
            continue
        values = rows.predictors[name][sampled]
        bounds[name] = (float(values.min()), float(values.max()))
    return bounds


def _training_levels_of(clean_folder: Path, profile: dict[str, object], rows: ModelRows,
                        names: list[str]) -> tuple[dict[str, np.ndarray], dict[str, str],
                                                   dict[str, np.ndarray]]:
    """Sorted observed levels, without a Python set entry for every raw level."""
    seen = {}
    pooled = {}
    held_only = {}
    training = rows.part == TRAINING
    for name in names:
        if name not in rows.levels:
            continue
        mapping = rows.pooled.loc[rows.pooled["predictor"] == name]
        originals = mapping.loc[mapping["training_rows"] > 0, "level"].to_numpy(dtype=object)
        kept = rows.levels[name]
        if not mapping.empty:
            if rows.generated and not originals.size and len(kept):
                held_only[name] = mapping["level"].to_numpy(dtype=object)
            else:
                pooled[name] = rows.levels[name][-1]
                kept = kept[:-1]
        seen[name] = np.unique(np.concatenate((np.asarray(kept, dtype=object), originals)))
        if name in profile["top_levels"]:
            original = open_clean_dataset(clean_folder, [name])[name]
            codes = np.unique(original.array.codes[training])
            labels = original.cat.categories.take(codes[codes >= 0])
            seen[name] = np.sort(labels.astype("string").to_numpy(dtype=object))
    return seen, pooled, held_only


def _replay_chunks(source: Path, study_folder: Path,
                   replay: _Replay) -> Iterator[tuple[str, pd.DataFrame]]:
    """Read the new input through the applicable original Cleaning script, if any."""
    paths, matching = _inputs_of(source, replay)
    cleaning_folder = study_folder / CLEANING_FOLDER
    scripts = {}
    for record in replay.scripts:
        if record.raw_source not in matching:
            continue
        path = cleaning_folder / record.file_name
        if not path.is_file() or script_hash_of(path) != record.script_hash:
            refuse(f"Restore the original Cleaning script {record.file_name} before "
                   "predicting. The run saved the hash of the script it used.")
        scripts[record.file_name] = None
    original = None
    if scripts and len(paths) == 1:
        original = matching[0]
    yield from cleaned_raw_chunks(paths, cleaning_folder, list(scripts), as_source=original,
                                  continuous_rows=True)


def _inputs_of(source: Path, replay: _Replay) -> tuple[list[Path], list[str]]:
    """The input files and which original sources' Cleaning scripts they use."""
    if source.is_dir() and len(replay.sources) > 1:
        paths = [source / name for name in replay.sources]
        if all(path.exists() for path in paths):
            return paths, replay.sources
    stem = _name_without_ending(source.name)
    matching = [name for name in replay.sources if _name_without_ending(name) == stem]
    if not matching and len(replay.sources) == 1:
        matching = replay.sources
    if replay.scripts and len(matching) != 1:
        refuse(f"Cannot choose the Cleaning script for {source.name}. Use an original Raw "
               f"data source's name, or give a Batch folder with the original source names: "
               f"{', '.join(replay.sources)}.")
    return [source], matching


def _prepared_chunk(raw: pd.DataFrame, replay: _Replay,
                    reasons: _Reasons) -> dict[str, pd.Series]:
    """Cast the needed Raw data columns and apply the transforms that made the Predictors."""
    columns = {}
    for name, kind in replay.raw_types.items():
        if name not in raw:
            refuse(f"The new Raw data has no {name!r} column. Supply the columns the "
                   "Model card's Predictors were made from, and any named Derived columns.")
        columns[name] = typed_column(raw[name], kind)
    for transform in replay.transforms:
        name = transform.name
        method = transform.change["transform"]
        proposal = transform.proposal
        if method == "was_missing":
            columns[name] = columns[proposal.columns[0]].isna()
            continue
        if method == "period":
            columns[name] = _period_of(columns, transform)
            continue
        transform_inputs = columns
        if method == "box_cox":
            source = proposal.columns[0]
            good = columns[source].isna() | (columns[source] > 0)
            _note_reason(reasons, (~good).to_numpy(), f"{source} outside Box–Cox's "
                         "positive range")
            transform_inputs = columns | {source: columns[source].where(good)}
        row = transform_row(method)
        columns[name] = row.function(transform_inputs, proposal, transform.change,
                                     proposal.artifact_ids[0]).values
    for feature in replay.features:
        columns.update(pointwise_feature_columns(columns, feature))
    return columns


def _period_of(columns: dict[str, pd.Series], transform: _Transform) -> pd.Series:
    """Use the original Periods, and the original Segment where the search had one."""
    change = transform.change
    dates = columns[change["date_column"]]
    period = period_column_from_labels(dates, change["kind"], change["periods"])
    if change["segment"] is not None:
        _, group = transform.proposal.columns
        _, divider, label = change["segment"].partition(f"{group} = ")
        if not divider:
            refuse("Cannot recover the Period column's original Segment. Restore the Derived "
                   "set's original Run file before predicting.")
        condition = SegmentCondition(column=group, levels=[label])
        positions = rows_meeting(pd.DataFrame({group: columns[group]}), [condition])
        included = np.zeros(len(period), dtype=bool)
        included[positions] = True
        period = period.where(included, OUTSIDE)
    return period.rename(transform.name)


def _note_reason(reasons: _Reasons, mask: np.ndarray, label: str,
                 detail: str | pd.Series | None = None) -> None:
    """Keep this reason only on affected rows and increment its bounded count."""
    positions = np.flatnonzero(mask)
    if not len(positions):
        return
    reasons.counts[label] += len(positions)
    if detail is None:
        detail = label
    if isinstance(detail, pd.Series):
        reasons.pieces.append(detail.loc[positions])
    else:
        reasons.pieces.append(pd.Series(detail, index=positions, dtype="string"))


def _reasons_text(reasons: _Reasons, index: pd.Index) -> pd.Series:
    """Join reason columns in balanced passes so earlier text isn't copied for every reason."""
    pieces = reasons.pieces
    if not pieces:
        return pd.Series("", index=index, dtype="string")
    while len(pieces) > 1:
        pairs = []
        for first in range(0, len(pieces) - 1, 2):
            left, right = pieces[first].align(pieces[first + 1], fill_value="")
            left = left.mask((left != "") & (right != ""), left + " | ")
            pairs.append(left + right)
        if len(pieces) % 2:
            pairs.append(pieces[-1])
        pieces = pairs
    return pieces[0].reindex(index, fill_value="")


def _seen_in_training(text: pd.Series, seen: np.ndarray) -> np.ndarray:
    """Check the sorted level labels without rebuilding a lookup per chunk."""
    if not len(seen):
        return np.zeros(len(text), dtype=bool)
    values = text.fillna("").to_numpy(dtype=object)
    found = np.searchsorted(seen, values)
    return (found < len(seen)) & (seen[np.minimum(found, len(seen) - 1)] == values)


def _category_of(name: str, series: pd.Series, raw: pd.DataFrame, replay: _Replay,
                 fill: Fill | None, reasons: _Reasons) -> np.ndarray:
    """Apply the model's original level order and pooling to one category."""
    text = series.astype("string")
    shown = text
    if name in raw:
        uncast = raw[name].astype("string")
        markers = replay.raw_types.get(name, {}).get("missing", [])
        shown = text.fillna(uncast.mask(uncast.isin(markers)))
    unseen = shown.notna() & (text.isna() | ~_seen_in_training(text, replay.seen_levels[name]))
    missing = text.isna()
    if name in replay.top_levels:
        kept = replay.top_levels[name]
        text = text.where(text.isna() | text.isin(kept["levels"]), kept["other"])
    if fill is not None:
        text = text.mask(missing, fill.value)
        _note_reason(reasons, missing.to_numpy(), f"{name} missing, filled with "
                     f"{fill.value}")
    else:
        _note_reason(reasons, missing.to_numpy(), f"{name} missing")
    levels = replay.rows.levels[name]
    if name in replay.pooled_levels:
        text = text.where(text.isna() | text.isin(levels), replay.pooled_levels[name])
    if name in replay.held_only_levels:
        text = text.mask(text.isin(replay.held_only_levels[name]), levels[0])
    text = text.where(text.isin(levels))
    if unseen.any():
        detail = "level '" + shown[unseen] + f"' of {name} not seen in Training"
        assigned = text[unseen]
        detail = detail + (", read as '" + assigned + "'").fillna("")
        _note_reason(reasons, unseen.to_numpy(),
                     f"level of {name} not seen in Training", detail)
    return pd.Categorical(text, categories=levels).codes


def _number_of(name: str, series: pd.Series, bounds: tuple[float, float],
               fill: Fill | None, reasons: _Reasons
               ) -> tuple[np.ndarray, np.ndarray]:
    """Read the number, mark values outside Training, and replay its fitted fill."""
    values = series.to_numpy(dtype=float)
    missing = ~np.isfinite(values)
    low, high = bounds
    below = (values < low) & ~missing
    above = (values > high) & ~missing
    if below.any():
        _note_reason(reasons, below, f"{name} below the Training range",
                     name + " " + series[below].astype("string")
                     + f" below the Training range (from {number_text(low)})")
    if above.any():
        _note_reason(reasons, above, f"{name} above the Training range",
                     name + " " + series[above].astype("string")
                     + f" above the Training range (to {number_text(high)})")
    if fill is None:
        _note_reason(reasons, missing, f"{name} missing")
    elif missing.any():
        _note_reason(reasons, missing, f"{name} missing, filled with "
                     f"{number_text(float(fill.value))}")
        values = np.where(missing, float(fill.value), values)
    return values, missing


def _new_model_rows(fit: ModelFit, columns: dict[str, pd.Series], raw: pd.DataFrame,
                    replay: _Replay, reasons: _Reasons
                    ) -> tuple[ModelRows, np.ndarray]:
    """Model inputs for one chunk and the positions with a usable value for each Predictor."""
    encoded = {}
    present = np.ones(len(raw), dtype=bool)
    fills = {fill.column: fill for fill in replay.rows.fills}
    for name in fit.predictors:
        if name in encoded:
            continue
        fill = fills.get(name)
        if name in replay.rows.levels:
            values = _category_of(name, columns[name], raw, replay, fill, reasons)
            present &= values >= 0
        else:
            values, missing = _number_of(name, columns[name], replay.bounds[name], fill,
                                         reasons)
            present &= np.isfinite(values)
            if fill is not None and fill.indicator is not None:
                encoded[fill.indicator] = missing.astype(np.float64)
        encoded[name] = values
    return replace(replay.rows, predictors=encoded), np.flatnonzero(present)


def _prediction_columns(rows: ModelRows) -> list[str]:
    """The stable CSV names, one prediction for a number or one chance per class."""
    if rows.target_type in NUMBER_TYPES:
        return ["prediction"]
    return [f"chance_{name}" for name in rows.classes]


def _predicted_chunk(fit: ModelFit, raw: pd.DataFrame, replay: _Replay,
                     counts: Counter[str]) -> pd.DataFrame:
    """A chunk's predictions and row-by-row uncertainty, in the output table's order."""
    original_rows = raw.index.to_numpy() + 1
    raw = raw.reset_index(drop=True)
    reasons = _Reasons(counts=counts, pieces=[])
    columns = _prepared_chunk(raw, replay, reasons)
    rows, valid = _new_model_rows(fit, columns, raw, replay, reasons)
    names = _prediction_columns(rows)
    predicted = np.full((len(raw), len(names)), np.nan)
    if len(valid):
        values = predictions_of(fit, rows, valid)
        if rows.target_type == "boolean":
            values = np.column_stack((1 - values, values))
        predicted[valid] = values.reshape(len(valid), len(names))
    index = {"row": original_rows}
    if replay.unit_key is not None:
        if replay.unit_key not in raw:
            refuse(f"Include the original Unit key column {replay.unit_key!r} in the new "
                   "Raw data, using its original column name.")
        index["unit_key"] = raw[replay.unit_key]
    return pd.DataFrame(index | dict(zip(names, predicted.T, strict=True))
                        | {"uncertain_because": _reasons_text(reasons, raw.index)})


def _write_predictions(model: FittedModel, source: Path) -> Path:
    """Stream a prediction table into the run and publish it only when complete."""
    folder = model._run_folder.resolve() / PREDICTIONS_FOLDER
    if folder.resolve() != folder:
        refuse("Keep the predictions folder inside this run.")
    replay = _replay_of(model)
    date = datetime.date.today().isoformat()
    output = folder / f"{model._fit.row}-{date}.csv"
    if output.resolve() == source.resolve():
        refuse("Give a Raw data file other than the prediction output.")
    folder.mkdir(parents=True, exist_ok=True)
    counts: Counter[str] = Counter()
    written = 0
    with TemporaryDirectory(dir=folder) as staging:
        pending = Path(staging) / output.name
        with (closing(_prediction_chunks(model, source, replay)) as chunks,
              pending.open("w", encoding="utf-8", newline="") as handle):
            for raw in chunks:
                if raw.empty:
                    continue
                table = _predicted_chunk(model._fit, raw, replay, counts)
                table.to_csv(handle, index=False, header=written == 0, lineterminator="\n")
                written += len(table)
                del table, raw
        if written == 0:
            refuse("There are no rows to predict after the Raw data is read and cleaned.")
        pending.replace(output)
    print(f"Wrote {count_of(written, 'row')} to {output}.")
    for reason, count in counts.items():
        print(f"  {count_of(count, 'row')} with {reason}.")
    return output


def _prediction_chunks(model: FittedModel, source: Path,
                        replay: _Replay) -> Iterator[pd.DataFrame]:
    """Limit work after cleaning by the fit's expanded design and output widths."""
    predictors = model._fit.predictors
    terms = len(_terms_of(replay.rows, predictors))
    output_width = len(_prediction_columns(replay.rows))
    # These columns are allocated beside the Raw data chunk. The estimator's own inner
    # batches still bound its working arrays, such as a kNN distance matrix.
    bytes_per_row = 8 * (terms + 2 * output_width + len(predictors))
    budget = rows_per_chunk(float(bytes_per_row), free_memory_bytes())
    with closing(_replay_chunks(source, model._run_folder.parent, replay)) as chunks:
        for _, raw in chunks:
            for start in range(0, len(raw), budget):
                yield raw.iloc[start:start + budget]
