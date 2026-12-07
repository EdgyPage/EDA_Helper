"""A run's saved models, outside its Data packet, and their Model cards."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NoReturn

from .artifacts import artifact_id_of, citation_file_of
from .model_cards import card_id_of
from .paths import PACKET_FOLDER, RUN_FILE
from .refusals import Refused, refuse
from .steps_explore import MODELS_PROFILE, PROFILE, _model_rows_again_of
from .suite_models import FittedModel as ModelFit
from .suite_models import ModelRows, model_name_of, model_row
from .text import number_text
from .workflows import RUN_FOLDER_PATTERN

MODELS_FOLDER = "models"
MODELS_INDEX = "models.json"
UNREADABLE_MODEL = object()
PREDICTOR_SETS = ("full", "pruned")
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

        Each chunk's columns get the types, transforms, pooled levels and fills the run gave
        its own, and are then predicted. The predictions are written as they are made, never
        all held at once, to a CSV file in the run's `predictions/` folder, named for the model
        and the day, one row for each row read:

        - its row number, and its Unit key where there is one;
        - the prediction, or each class's predicted probability;
        - `interval_low` and `interval_high`, where the model gives an interval;
        - `uncertain_because`, saying why the prediction is less sure, such as
          "level 'X' of site not seen in Training", "price 9,400 above the Training range"
          or "price missing, filled with 12.4"; empty when nothing applies.

        It prints how many rows each reason marks, and returns the CSV file's path.

        It takes a path only. To predict on a DataFrame, write it to a CSV file first, such as
        `frame.to_csv("new_orders.csv", index=False)`, and pass that file's path, so its rows
        go through the same Cleaning scripts and type reading as the run's own.
        """
        refuse("Predicting with a run's model on new data isn't built yet in this version of "
               "the Toolbox. Until it is, the run's Report shows each model's scores, and its "
               "Data packet the tables behind them.")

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
                     predictors: str) -> FittedModel:
    """Open a fit and its Model card, or refit if the installed libraries cannot load it."""
    if predictors not in PREDICTOR_SETS:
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


def read_model_rows(run_folder: Path, card: dict[str, object]) -> ModelRows:
    """Rebuild the original model rows from their saved profile, settings, level and seed."""
    target = card["target"]
    profile = _read_packet_json(run_folder, artifact_id_of(PROFILE, target))
    setup = _read_packet_json(run_folder, artifact_id_of(MODELS_PROFILE, target))
    return _model_rows_again_of(run_folder.parent, profile, setup,
                                seed=card["seed"], level=card["level"])


def _refit_saved_model(run_folder: Path, target: str, model: str, predictors: str,
                       card: dict[str, object]) -> FittedModel:
    """Refit one model on the rows and settings the original run used."""
    rows = read_model_rows(run_folder, card)
    fit = model_row(model).fit(rows, predictors)
    print(f"The installed libraries couldn't read the saved {model} model. "
          f"Fitted it again for {target} from the run's Clean dataset, settings and seed. "
          "The file stayed in place. The Model card's hash is for that saved file.")
    return FittedModel(_fit=fit, _card=card, _run_folder=run_folder)
