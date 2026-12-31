"""A run's saved models, outside its Data packet, and their Model cards: opening them,
predicting with them, and the paired difference between two runs, whose saved models predict
the same Validation rows (`paired_targets_of`)."""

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
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NoReturn

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of, citation_file_of
from .cache import read_column_index, typed_column
from .clean_dataset import open_clean_dataset, read_profile
from .cleaning import _name_without_ending, cleaned_raw_chunks
from .column_types import ColumnProfile
from .comparing import (
    RERUN_NOTE, PairedModel, PairedTarget, Unpaired, best_model_of, models_compared,
    paired_rows_of,
)
from .conformal import (
    ConformalIntervals, ConformalSets, QuantileEnds, _Calibration, quantile_ends_of,
)
from .error_costs import _cost_weighted_classes_of, _Costs, _costs_of, _Part
from .run_log.lineage import decision_in, read_lineage, script_hash_of, stands
from .missing_data import MISSING_LEVEL, Fill
from .model_cards import (
    RoteFeature, card_id_of, cox_fit_of, design_of, feature_recipes_of,
    pointwise_feature_columns, refit_of, replay_fits_of, with_top_levels,
)
from .paths import CLEANING_FOLDER, PACKET_FOLDER, RUN_FILE
from .predict_notes import CHECK_COLUMN, LEVEL_COLUMN, OUTSIDE_COLUMN, no_share_words_of
from .period_search import OUTSIDE, period_column_from_labels
from .read import free_memory_bytes, rows_per_chunk
from .records import CleaningScriptRecord, LineageEntry, Proposal
from .refusals import Refused, refuse
from .run_log.log import number_and_name_of, numbered_name_of
from .run_file import MODEL_PREDICTOR_SETS, RUN_FOLDER_PATTERN, hash_of_file, read_run_file
from .run_summary import REQUIREMENTS_FILE
from .segments import SegmentCondition, rows_meeting
from .steps_explore import MODELS_PROFILE, NOT_COMPARED_ROWS, PROFILE
from .steps_explore_model_intervals import _level_labels_of
from .steps_explore_model_replay import _curve_rows_again_of, _model_rows_again_of
from .steps_prepare import WAS_MISSING, _decided_types, _changes_made_of
from .suite_models import FittedModel as ModelFit
from .suite_models import (
    BAYESIAN_NETWORK_ROW, CLASS_TYPES, NUMBER_TYPES, TRAINING, VALIDATION, CoxModel, CoxTerms,
    ModelRows, _terms_of, model_name_of, model_row, predictions_of,
)
from .suite_transforms import transform_row
from .text import number_text
from .text_features import TfidfFit
from .wording import count_of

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
        lines = [title]
        # A run from before 0.7 gave its fits no number.
        if card.get("number") is not None:
            lines.append(number_and_name_of(card["number"], card["full_name"]))
        lines.append(f"Predictors: {predictors}" if predictors else "No Predictors.")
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
        need reference rows. A Predictor that explore read from another dataset must be a
        column of the new data, under the name the Report gives it, holding the last value
        known before each new row's cutoff. A summary column (a mean, lowest, highest, count or
        time since the last) holds that summary of the rows known before it. The model's
        predicting script, where the Data packet's `predict` folder has one, reads the other
        dataset itself. When the Toolbox rebuilds a saved fit, it uses the original Clean
        dataset.

        Each chunk's columns get the types, transforms, pooled levels and fills the run gave
        its own, and are then predicted. The predictions are written as they are made, never
        all held at once, to a CSV file in the run's `predictions/` folder named for the model
        and the day. Fits of the same model on different Targets or Predictor sets use that
        same file. Copy it before predicting again if you want to compare the tables.

        - `row`, its original row number starting at 1, and `unit_key` when the run has one;
        - `prediction` for a number Target, or `chance_<class>` for each class's probability;
        - for a time-to-event Target, `share_without_event_<days>_days` at each fixed
          horizon (30, 90 and 365 days): the predicted share, from 0 to 1, of Units like
          the one on this row still without the event that many days after their start
          (not after today), which never rises as the horizon grows. The table has no
          interval for these shares: the run calibrates no interval for a time-to-event
          Target, and checks its shares only on average, against the Validation Units at
          each horizon (the Report's calibration table). A horizon past the last day a
          Training Unit was followed has no share, and `check_this_row` says so;
        - for a number Target, `prediction_interval_low` and `prediction_interval_high`: the
          prediction interval, calibrated on the Validation part so that, across many rows,
          it aims to include the share of outcomes the run asked for (its coverage, on the
          Model card in `card["conformal"]`), and `prediction_interval_level`, that share;
        - for a Target of classes, `prediction_set`: the classes, joined by "; ", that across
          many rows aim to include that share of outcomes; one row's set may still miss its
          actual class. The cell is empty when no class made the set, and also on a row
          with a blank prediction, which then has a reason in `check_this_row`;
        - `decision`, where the run stated the costs of each kind of miss and the Model card
          holds a rule from them (`card["decision"]`; a threshold rule whose calibration
          check failed has no threshold, so there is no `decision` column): for a yes/no
          Target, its yes class (named as in the `chance_` columns) where the chance of a
          yes reaches the card's threshold, else its no class. The threshold comes from the
          costs, not from the larger chance, so a decision can differ from the more likely
          class and from the prediction set. For a Target of classes, the class with the
          least expected cost: each possible miss's cost weighted by the row's chances;
        - `outside_training`: "yes" where a number the model reads is below or above every
          Training row's, or a level is one no Training row held, else "no". The run checked
          the model only on rows like Training's, so don't trust an interval there. A value
          left empty in a column read from another dataset doesn't make it "yes" here, though
          a predicting script says "yes" for a row that got nothing from one. A time-to-event
          Target's table has no such column;
        - `check_this_row`, explaining a blank prediction or flagging an input, such as
          "level 'X' of site not seen in Training", "price 9,400 above the Training range"
          or "price missing, filled with 12.4"; empty when nothing applies. A level of a
          Grouping column (one of its values) that has fewer than 500 Validation rows, or
          none, gets the interval or set pooled over all levels' Validation rows, and this
          says so. Its coverage there holds only as far as the new level behaves like the
          Validation rows.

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
        rules. For every model, it holds the settings, seed, sample and software versions it was
        fitted with and, except for cox, how much each Predictor matters to it or why that
        wasn't measured. Under `sha256` it holds the recorded hash of the
        model's saved file.
        """
        return copy.deepcopy(self._card)


def model_path_of(target: str, model: str, predictors: str, number: int | None,
                  branch: str = "") -> Path:
    """The file under `models/` of a fit, named by its `number` in the run, or by its model and
    list of Predictors for one saved before fits had numbers, with a portable folder name for
    any Target. Each `branch` but the Target's first has a folder of its own inside that one,
    named by its label."""
    name = f"{model}-{predictors}" if number is None else numbered_name_of(number)
    return model_target_folder_of(target) / branch / f"{name}.pkl"


def model_target_folder_of(target: str) -> Path:
    """The folder under `models/` for one Target, safe for use as a path component."""
    folder = target
    if (not PORTABLE_NAME.fullmatch(target) or target.endswith(".")
            or target.split(".", 1)[0] in DEVICE_NAMES or len(target) > 80):
        folder = "~" + hashlib.sha256(target.encode("utf-8")).hexdigest()
    return Path(folder)


def write_model_file(path: Path, fit: ModelFit) -> str:
    """Save one fit outside the packet and return the SHA-256 of the exact saved file. Its
    number is in its file's name and on its card, so the file holds none: two runs that made the
    same fit leave the same file."""
    import pickle

    if isinstance(fit, ModelFit):
        fit = replace(fit, number=None)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        pending = Path(folder) / path.name
        with pending.open("wb") as handle:
            pickle.dump(fit, handle, protocol=5)
        sha256 = hash_of_file(pending)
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
    card, fit = _card_and_fit_of(run_folder, target, model, predictors)
    if fit is None:
        if not allow_refit:
            refuse(f"The installed libraries could not open the fit of {model} for {target}. "
                   f"Install the library versions {_versions_place(run_folder)} lists, or "
                   "start a new Explore run.")
        return _refit_saved_model(run_folder, target, model, predictors, card)
    print(f"Loaded {model} ({predictors}) for {target} from this run's saved models.")
    return FittedModel(_fit=fit, _card=card, _run_folder=run_folder)


def _versions_place(run_folder: Path) -> str:
    """Where a user finds the library versions the run used: its Data packet's requirements
    file, or the Run summary of a run saved before the packet held one."""
    if (run_folder / PACKET_FOLDER / REQUIREMENTS_FILE).is_file():
        return f"{run_folder.name}/{PACKET_FOLDER}/{REQUIREMENTS_FILE}"
    return f"{run_folder.name}'s Run summary"


def _card_and_fit_of(run_folder: Path, target: str, model: str,
                     predictors: str) -> tuple[dict[str, object], ModelFit | None]:
    """The Model card and the saved fit of `model` on the Predictor list `predictors` for
    `target`, each checked against the run's model index; the fit None where the installed
    libraries can't open it."""
    hashes = read_model_hashes(run_folder)
    if not isinstance(target, str) or not isinstance(model, str):
        refuse("Give the Target and model names as strings, as named in the Leaderboard.")
    name = model_name_of(model, predictors)
    saved = _saved_files_of(run_folder, hashes, target)
    if not PORTABLE_NAME.fullmatch(model) or name not in saved:
        _refuse_model_not_saved(run_folder, hashes, target, model)
    path = saved[name]
    card = _read_packet_json(run_folder, card_id_of(target, name))
    sha256 = hashes[path.as_posix()]
    if card.get("sha256") != sha256:
        refuse(f"The Model card and models/models.json disagree on the saved {model}'s hash. "
               "Restore both from the same backup of this run or start a new explore run.")
    fit = load_model_file(run_folder.parent, run_folder / MODELS_FOLDER / path, sha256)
    if fit is UNREADABLE_MODEL:
        return card, None
    if not isinstance(fit, ModelFit) or fit.row != model or fit.predictor_set != predictors:
        refuse(f"The saved file for {model} ({predictors}) does not hold that model.")
    return card, fit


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
    names = sorted(_saved_files_of(run_folder, hashes, target))
    if not names:
        folders = {Path(path).parent for path in hashes}
        targets = sorted(_saved_target_names(run_folder, folders))
        refuse(f"This run saved no models for {target}. Choose a Target it did fit: "
               f"{', '.join(targets)}.")
    refuse(f"This run saved no matching fit of {model} for {target}. The saved fits are "
           f"{', '.join(names)}.")


def _saved_files_of(run_folder: Path, hashes: dict[str, str], target: str) -> dict[str, Path]:
    """The file under `models/` of each fit of `target` that the index `hashes` lists, by its
    Leaderboard name. A file is named by its fit's number, which its Model card gives, or by its
    model and list of Predictors in a run from before fits had numbers."""
    folder = model_target_folder_of(target)
    files = [path for path in map(Path, hashes) if path.parent == folder]
    names = _names_by_number(run_folder, target) if files else {}
    saved = {}
    for path in files:
        name = names.get(path.stem)
        if name is None:
            model, _, predictors = path.stem.rpartition("-")
            name = model_name_of(model, predictors)
        saved[name] = path
    return saved


def _names_by_number(run_folder: Path, target: str) -> dict[str, str]:
    """The Leaderboard name of each numbered fit of `target` that has a Model card, by the name
    of its files."""
    return {numbered_name_of(card["number"]): model_name_of(card["model"],
                                                           card["predictor_set"])
            for card in _cards_in(run_folder)
            if card["target"] == target and card.get("number") is not None}


def _cards_in(run_folder: Path) -> Iterator[dict[str, object]]:
    """Each Model card in the run's Data packet."""
    for path in sorted((run_folder / PACKET_FOLDER / "model-card").glob("*.json")):
        yield json.loads(path.read_text(encoding="utf-8"))


def _saved_target_names(run_folder: Path, folders: set[Path]) -> set[str]:
    """The names on Model cards for Targets in the current model index."""
    names = set()
    for card in _cards_in(run_folder):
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
    is fitted again from the models step's record in the Data packet. A cox fit is built
    again from the numbers its card holds (`model_cards.cox_fit_of`), which are its whole
    fit."""
    if card["model"] == "cox":
        fit = cox_fit_of(card)
        made = (f"Built it again for {target} from its Model card's coefficients, centres, "
                "levels and reference Unit's shares, so it predicts as the saved fit")
    elif _is_without_design(card):
        fit = model_row(model).fit(_trained_rows_of(run_folder, card), predictors)
        made = f"Fitted it again for {target} from the run's settings, Clean dataset and seed"
    else:
        fit = refit_of(card, _trained_rows_of(run_folder, card))
        made = (f"Fitted it again for {target} from its Model card and the run's Clean "
                "dataset, at the choices the run made")
    print(f"The installed libraries couldn't read the saved {model} model. {made}. "
          "The saved file stayed in place, unchanged. Nothing needs doing: it is made "
          "again each time it is loaded with these libraries.")
    return FittedModel(_fit=fit, _card=card, _run_folder=run_folder)


def _is_without_design(card: dict[str, object]) -> bool:
    """Whether `card`'s rows come from the models step's record rather than the card: a
    Bayesian network's, and those of a card written before cards held their design."""
    return card["model"] == BAYESIAN_NETWORK_ROW or "design" not in card


def _trained_rows_of(run_folder: Path, card: dict[str, object]) -> ModelRows:
    """The rows `card`'s model was fitted on: rebuilt by the card alone
    (`model_cards.design_of`) from the columns the run read (`_columns_offered_to`), or, for a
    card without its design, from the models step's record in the Data packet."""
    if _is_without_design(card):
        return read_model_rows(run_folder, card)
    return design_of(card, _columns_offered_to(run_folder, card))


def _columns_offered_to(run_folder: Path, card: dict[str, object]) -> dict[str, pd.Series]:
    """The columns of the Clean dataset `card` names, and of each Derived set that gave the
    run one of the Predictors offered, such as those read from linked datasets."""
    study_folder = run_folder.parent
    columns = open_clean_dataset(study_folder / str(card["dataset"]))
    profile = _read_packet_json(run_folder, artifact_id_of(PROFILE, card["target"]))
    sources = set(profile.get("column_sources", {}).values())
    for derived in profile["derived_sets"]:
        if derived in sources:
            columns |= open_clean_dataset(study_folder / derived)
    return columns


# --- The paired difference between two runs --------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _EarlierRun:
    """What the paired difference keeps of the earlier run once its rows are let go: the
    Target's labels (each class of a Target of classes, else ""), for each label the model
    each run chose (earlier, newer) and the pairs compared that both runs saved, each row's
    part, and each compared earlier model's predictions of its Validation rows."""

    labels: list[str]
    chosen: dict[str, tuple[str, str] | None]
    compared: dict[str, list[tuple[str, str]]]
    parts: np.ndarray
    predicted: dict[str, np.ndarray]


def paired_targets_of(run_folder: Path, earlier_folder: Path,
                      target: str) -> list[PairedTarget] | Unpaired:
    """What the paired difference of `target` reads between the run in `run_folder` and the
    earlier run in `earlier_folder`, both of one Clean dataset (`comparing.PairedLoader`).

    The models compared are those `comparing.models_compared` names: the model each run chose
    (`comparing.best_model_of`), then each model both runs saved under one name on one
    Predictor list. Each predicts the Validation rows the two runs share
    (`comparing.paired_rows_of`), on the rows its Model card rebuilds from the Clean dataset
    (`_trained_rows_of`), with the weights the models' scores read.

    The rows are rebuilt whole, as the run built them, since some features (lags, a grid
    cell's levels) read every row of the Clean dataset; only Validation rows are predicted and
    measured, and no Confirmation row is.

    One PairedTarget for a number or yes/no Target, and one for each class, against the rest,
    of a Target of classes. Unpaired where a run saved no model of it that can predict its
    rows again, or where the two runs' models leave out different rows. A Bayesian network,
    whose rows come from its Causal graph, and quantile_p90, whose median miss isn't
    comparable, are left out.

    One run's rows are held at a time: the earlier run's predict, then the newer run's."""
    earlier_cards = _paired_cards_of(earlier_folder, target)
    newer_cards = _paired_cards_of(run_folder, target)
    if not earlier_cards or not newer_cards:
        return Unpaired.NOT_SAVED
    earlier = _earlier_run_of(earlier_folder, earlier_cards, run_folder, newer_cards)
    if not any(earlier.compared.values()):
        return Unpaired.NOT_SAVED
    rows = _trained_rows_of(run_folder, next(iter(newer_cards.values())))
    positions = paired_rows_of(earlier.parts, rows.part)
    if positions is None:
        return Unpaired.OTHER_ROWS
    _, newer_names = _names_of(earlier.compared)
    newer_predicted = _validation_predictions_of(run_folder, newer_cards, rows, newer_names,
                                                 compared_with=earlier_folder.name)
    actual = rows.values[positions]
    units = positions if rows.units is None else rows.units[positions]
    weights = None if rows.weights is None else rows.weights[positions]
    paired = []
    for code, label in enumerate(earlier.labels):
        if not earlier.compared[label]:
            continue
        models = [PairedModel(
                      earlier=earlier_name, newer=newer_name,
                      earlier_predicted=_view_of(earlier.predicted[earlier_name], label, code),
                      newer_predicted=_view_of(newer_predicted[newer_name], label, code))
                  for earlier_name, newer_name in earlier.compared[label]]
        if label:
            paired.append(PairedTarget(target=f"{target}, class {label}",
                                       actual=(actual == code).astype(np.float64),
                                       units=units, models=models, yes_no=True,
                                       weights=weights, chosen=earlier.chosen[label]))
        else:
            paired.append(PairedTarget(target=target, actual=actual, units=units,
                                       models=models,
                                       yes_no=rows.target_type not in NUMBER_TYPES,
                                       weights=weights, chosen=earlier.chosen[label]))
    return paired


def _paired_cards_of(run_folder: Path, target: str) -> dict[str, dict[str, object]]:
    """The Model card of each model the run saved for `target` that a paired difference can
    predict with, by its Leaderboard name, such as "ols (full)"."""
    left_out = (BAYESIAN_NETWORK_ROW, *NOT_COMPARED_ROWS)
    cards = {}
    for name in _saved_files_of(run_folder, read_model_hashes(run_folder), target):
        if name.partition(" (")[0] not in left_out:
            cards[name] = _read_packet_json(run_folder, card_id_of(target, name))
    return cards


def saved_fit_names(run_folder: Path, target: str) -> list[str]:
    """The Leaderboard name of each fit the run saved for `target`, opening no fit."""
    return sorted(_saved_files_of(run_folder, read_model_hashes(run_folder), target))


def _earlier_run_of(earlier_folder: Path, earlier_cards: dict[str, dict[str, object]],
                    run_folder: Path, newer_cards: dict[str, dict[str, object]]) -> _EarlierRun:
    """The earlier run's part of the paired difference, from its rows, rebuilt and let go of
    here: the models compared for each label, each both runs saved, and the earlier run's
    predictions of its Validation rows."""
    rows = _trained_rows_of(earlier_folder, next(iter(earlier_cards.values())))
    labels = list(rows.classes) if rows.target_type in CLASS_TYPES else [""]
    predictors = [_predictor_lists_of(earlier_cards), _predictor_lists_of(newer_cards)]
    chosen: dict[str, tuple[str, str] | None] = {}
    compared = {}
    for label in labels:
        earlier_best = best_model_of(earlier_folder, rows.target, label)
        newer_best = best_model_of(run_folder, rows.target, label)
        pairs = []
        chosen[label] = None
        if earlier_best is not None and newer_best is not None:
            chosen[label] = (earlier_best, newer_best)
            pairs = models_compared(*predictors, earlier_best=earlier_best,
                                    newer_best=newer_best)
        compared[label] = [(earlier, newer) for earlier, newer in pairs
                           if earlier in earlier_cards and newer in newer_cards]
    earlier_names, _ = _names_of(compared)
    predicted = _validation_predictions_of(earlier_folder, earlier_cards, rows, earlier_names,
                                           compared_with=earlier_folder.name)
    return _EarlierRun(labels=labels, chosen=chosen, compared=compared, parts=rows.part,
                       predicted=predicted)


def _names_of(compared: dict[str, list[tuple[str, str]]]) -> tuple[set[str], set[str]]:
    """Each model the pairs of `compared` name in each run: the earlier run's, then the newer
    run's."""
    earlier_names: set[str] = set()
    newer_names: set[str] = set()
    for pairs in compared.values():
        for earlier, newer in pairs:
            earlier_names.add(earlier)
            newer_names.add(newer)
    return earlier_names, newer_names


def _predictor_lists_of(cards: dict[str, dict[str, object]]) -> dict[str, tuple[str, ...]]:
    """Each model's Predictor list, in its order, by its Leaderboard name, from its card."""
    return {name: _card_predictors_of(card) for name, card in cards.items()}


def _card_predictors_of(card: dict[str, object]) -> tuple[str, ...]:
    """The Predictor list a Model card names, in its order."""
    return tuple(item["name"] for item in card["predictors"])


def _validation_predictions_of(run_folder: Path, cards: dict[str, dict[str, object]],
                               rows: ModelRows, names: set[str], *,
                               compared_with: str) -> dict[str, np.ndarray]:
    """Each of the run's saved models `names` names, its predictions of the Validation rows of
    `rows`, in their order. Refused, naming the run, the model and its Predictors, where a
    saved model can't be opened for the paired difference with the run `compared_with`."""
    positions = np.flatnonzero(rows.part == VALIDATION)
    predicted = {}
    for name in names:
        card = cards[name]
        opening = (f"The paired difference with {compared_with} reads {run_folder.name}'s "
                   f"saved {name} of {rows.target}, on the Predictors "
                   f"{', '.join(_card_predictors_of(card))}")
        try:
            _, fit = _card_and_fit_of(run_folder, rows.target, str(card["model"]),
                                      str(card["predictor_set"]))
        except Refused as refused:
            refuse(f"{opening}, and it couldn't be opened: {refused} Or set compare_with to "
                   f"null.{RERUN_NOTE}")
        if fit is None:
            refuse(f"{opening}, and the installed libraries can't open it. Install the "
                   f"library versions {_versions_place(run_folder)} lists, or set "
                   f"compare_with to null.{RERUN_NOTE}")
        predicted[name] = predictions_of(fit, rows, positions)
    return predicted


def _view_of(predicted: np.ndarray, label: str, code: int) -> np.ndarray:
    """A model's predictions as its view reads them: a class's chances, for the class `label`
    at `code`, or the predictions as they are."""
    return predicted[:, code] if label else predicted


# --- Replaying a run's Predictors on new Raw data ---------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Transform:
    """One column made by an accepted prepare Decision, with its original inputs."""

    name: str
    proposal: Proposal
    change: dict[str, object]


@dataclass(frozen=True, kw_only=True)
class _CardCalibration:
    """A card's calibrated interval or set (`card["conformal"]`): the calibration, and each
    Grouping column's levels that use the pooled value, `small` for too few Validation rows
    and `known` for every level Validation saw."""

    calibration: ConformalIntervals | ConformalSets
    known: dict[str, frozenset[str]]
    small: dict[str, frozenset[str]]


@dataclass(frozen=True, kw_only=True)
class _Reading:
    """How each new chunk is read into the columns a model's Predictors are made from: the
    Raw data columns' types (`raw_types`), the prepare `transforms` and rote `features` that
    make them, each category's `top_levels`, the Unit key, and the original Raw data
    `sources` with their Cleaning `scripts`."""

    raw_types: dict[str, dict[str, object]]
    transforms: list[_Transform]
    features: list[tuple[RoteFeature, TfidfFit | None]]
    top_levels: dict[str, dict[str, object]]
    unit_key: str | None
    sources: list[str]
    scripts: list[CleaningScriptRecord]


@dataclass(frozen=True, kw_only=True)
class _Replay:
    """The small saved settings and Training summaries each new chunk reads beside how it is
    read (`reading`): `predictors`, the columns each row is encoded for (the model's, and the
    quantile fits' where its interval reads them); `calibrated`, the interval or set its card
    calibrated, or None, and its `level`; `ends`, the quantile fits it widens, or None; and
    `decision`, the
    card's rule from the stated costs, with `costs` for a cost-weighted rule, or None."""

    reading: _Reading
    rows: ModelRows
    predictors: list[str]
    calibrated: _CardCalibration | None
    level: float
    ends: QuantileEnds | None
    decision: dict[str, object] | None
    costs: _Costs | None
    seen_levels: dict[str, np.ndarray]
    pooled_levels: dict[str, str]
    held_only_levels: dict[str, np.ndarray]
    bounds: dict[str, tuple[float, float]]


@dataclass(frozen=True, kw_only=True)
class _Reasons:
    """The reasons present in one chunk, the table's bounded counts by reason, and which rows
    of the chunk are outside what the Training rows held (`is_outside`), None for a
    time-to-event Target, whose card holds no Training range."""

    counts: Counter[str]
    pieces: list[pd.Series]
    is_outside: np.ndarray | None = None


def _target_profile_of(model: FittedModel) -> dict[str, object]:
    """Explore's profile of the model's Target, once its card is checked to be the one the
    Data packet holds."""
    card = model._card
    folder = model._run_folder
    if _read_packet_json(folder, card_id_of(card["target"], model._fit.name)) != card:
        refuse("This model's card changed after it was opened. Call run.model again to "
               "open the current model and its preparation settings.")
    return _read_packet_json(folder, artifact_id_of(PROFILE, card["target"]))


def _reading_of(model: FittedModel, profile: dict[str, object], names: list[str],
                features: list[RoteFeature]) -> _Reading:
    """How each new chunk is read into the Raw data columns `names` and the rote `features`
    made from them, as the run read its own (`_Reading`)."""
    clean_folder = model._run_folder.parent / profile["dataset"]
    prepare = read_run_file(clean_folder / RUN_FILE)
    lineage, scripts = read_lineage(clean_folder)
    raw_types, transforms = _recipes_of(clean_folder, prepare, profile, lineage, names)
    open_columns = partial(_columns_offered_to, model._run_folder, model._card)
    return _Reading(raw_types=raw_types, transforms=transforms,
                    features=replay_fits_of(model._card, open_columns, features),
                    top_levels=profile["top_levels"], unit_key=profile["unit_key"],
                    sources=prepare["inputs"]["raw_data_sources"], scripts=scripts)


def _replay_of(model: FittedModel) -> _Replay:
    """Recover the exact preparation recipe and original Training encoding once, from the
    model's card: its design, its calibrated interval or set, and its decision rule."""
    card = model._card
    folder = model._run_folder
    profile = _target_profile_of(model)
    if model._fit.row == BAYESIAN_NETWORK_ROW:
        profile = profile | {"top_levels": {}}
    clean_folder = folder.parent / profile["dataset"]
    trained = _trained_rows_of(folder, card)
    calibrated = _calibrated_of(card)
    ends = _quantile_ends_of(card, trained)
    predictors = list(model._fit.predictors)
    if ends is not None:
        predictors = list(dict.fromkeys([*predictors, *ends.lower.predictors]))
    indicators = {fill.indicator for fill in trained.fills if fill.indicator is not None}
    needed = [name for name in predictors if name not in indicators]
    if model._fit.row == BAYESIAN_NETWORK_ROW:
        fitted_features, sources = [], needed
    else:
        fitted_features, sources = _pointwise_recipes(_feature_record_of(model), needed)
    decision, costs = _decision_rule_of(folder, card, trained)
    level = np.nan
    if calibrated is not None:
        level = float(card["conformal"]["coverage"])
    extra: list[str] = []
    if calibrated is not None:
        extra.extend(calibrated.known)
    if costs is not None:
        extra.extend(costs.named.values())
    reading = _reading_of(model, profile, sorted({*sources, *extra}), fitted_features)
    bounds = _training_bounds_of(model._fit, trained, needed)
    seen, pooled, held_only = _training_levels_of(clean_folder, profile, trained, needed)
    empty = np.empty(0)
    rows = replace(trained, predictors={}, values=empty, part=empty, filled=empty,
                   units=None, weights=None, counts=pd.DataFrame(), pooled=pd.DataFrame(),
                   sample=replace(trained.sample, rows=empty))
    return _Replay(reading=reading, rows=rows, predictors=predictors, calibrated=calibrated,
                   level=level,
                   ends=ends, decision=decision, costs=costs, held_only_levels=held_only,
                   seen_levels=seen, pooled_levels=pooled, bounds=bounds)


def _feature_record_of(model: FittedModel) -> dict[str, object]:
    """The record of the rote features the model's rows were made with: its card's design, or
    for a card without one, the models step's record in the Data packet."""
    if "design" in model._card:
        return model._card["design"]
    return _read_packet_json(model._run_folder,
                             artifact_id_of(MODELS_PROFILE, model._card["target"]))


def _calibrated_of(card: dict[str, object]) -> _CardCalibration | None:
    """The card's calibrated interval or set, rebuilt from its levels, or None where the run
    calibrated none for this model."""
    conformal = card.get("conformal")
    if not conformal:
        return None
    number = _calibrates_intervals(card)
    scores = {}
    for level in conformal["levels"]:
        # A score left endless is written as None: an endless half width, or a set of every
        # class. A set's threshold is a chance, so its score is the threshold's negative.
        if number:
            score = level["half_width"]
        else:
            score = level["threshold"]
            if score is not None:
                score = -float(score)
        if score is None:
            score = np.inf
        scores[level["grouping_column"], level["level"]] = float(score)
    by_group: dict[str, dict[str, float]] = {}
    small: dict[str, set[str]] = {}
    for level in conformal["levels"]:
        name = level["grouping_column"]
        if not name:
            continue
        by_group.setdefault(name, {})[level["level"]] = (
            np.nan if level["uses_pooled"] else scores[name, level["level"]])
        small.setdefault(name, set())
        if level["uses_pooled"]:
            small[name].add(level["level"])
    calibration = _Calibration(pooled=scores["", ""], by_group={
        name: pd.Series(levels, dtype=float) for name, levels in by_group.items()})
    if number:
        calibrated = ConformalIntervals(calibration=calibration,
                                        uses_quantile_ends=_uses_quantile_ends(card))
    else:
        calibrated = ConformalSets(calibration=calibration)
    known = {name: frozenset(levels) for name, levels in by_group.items()}
    return _CardCalibration(calibration=calibrated, known=known,
                            small={name: frozenset(levels) for name, levels in small.items()})


def _calibrates_intervals(card: dict[str, object]) -> bool:
    """Whether the card calibrated a number Target's interval (its levels hold half widths),
    rather than a Target of classes' set (its levels hold thresholds)."""
    return "half_width" in card["conformal"]["levels"][0]


def _uses_quantile_ends(card: dict[str, object]) -> bool:
    """Whether the card's calibrated interval widens a skewed Target's two quantile fits."""
    return _calibrates_intervals(card) and bool(card["conformal"]["levels"][0].get(
        "quantile_ends"))


def _quantile_ends_of(card: dict[str, object], trained: ModelRows) -> QuantileEnds | None:
    """Where the card's interval widens a skewed Target's two quantile fits, those fits made
    again on the Training rows `trained`, as the run made them; else None."""
    if not card.get("conformal") or not _uses_quantile_ends(card):
        return None
    return quantile_ends_of(trained, "full", coverage=float(card["conformal"]["coverage"]))


def _decision_rule_of(run_folder: Path, card: dict[str, object], trained: ModelRows
                      ) -> tuple[dict[str, object] | None, _Costs | None]:
    """The card's decision rule from the stated costs where it decides a row: a yes/no
    Target's threshold, or a Target of classes' cost-weighted rule with the costs the Run
    file states; None where the run stated no costs or chose no threshold."""
    decision = card.get("decision")
    if decision is None:
        return None, None
    if decision["rule"] == "threshold":
        return (decision if decision["threshold"] is not None else None), None
    matrix = read_run_file(run_folder / RUN_FILE)["objective"]["costs"][card["target"]]
    return decision, _costs_of(pd.Index(trained.classes), matrix)


def _pointwise_recipes(record: dict[str, object], needed: list[str]
                       ) -> tuple[list[RoteFeature], list[str]]:
    """Recover the saved feature recipes of `record` (`_feature_record_of`) for new rows and
    the original columns they read."""
    fitted = []
    sources = set(needed)
    for feature in reversed(feature_recipes_of(record)):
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
        data = read_profile(clean_folder)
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
    return {name: _Transform(name=name, proposal=made.proposal, change=made.change)
            for name, made in _changes_made_of(prepare, lineage).items()}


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
                   replay: _Reading) -> Iterator[tuple[str, pd.DataFrame]]:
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


def _inputs_of(source: Path, replay: _Reading) -> tuple[list[Path], list[str]]:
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


def _prepared_chunk(raw: pd.DataFrame, replay: _Reading,
                    reasons: _Reasons) -> dict[str, pd.Series]:
    """Cast the needed Raw data columns and apply the transforms that made the Predictors."""
    columns = {}
    for name, kind in replay.raw_types.items():
        if name not in raw:
            refuse(f"The new Raw data has no {name!r} column. Supply the columns the "
                   "Model card's Predictors were made from, and any named Derived columns. A "
                   "column that explore read from another dataset goes in under the name the "
                   "Report gives it, holding the last value known before each new row's "
                   "cutoff, or, for a summary (a mean, lowest, highest, count or time since "
                   "the last), that summary of the rows known before it.")
        columns[name] = typed_column(raw[name], kind)
    for transform in replay.transforms:
        name = transform.name
        method = transform.change["transform"]
        proposal = transform.proposal
        if method == WAS_MISSING:
            columns[name] = columns[proposal.columns[0]].isna()
            continue
        if method == "period":
            columns[name] = _period_of(columns, transform)
            continue
        transform_inputs = columns
        if method == "box_cox":
            source = proposal.columns[0]
            good = columns[source].isna() | (columns[source] > 0)
            reasons.is_outside[~good.to_numpy()] = True
            _note_reason(reasons, (~good).to_numpy(), f"{source} outside Box–Cox's "
                         "positive range")
            transform_inputs = columns | {source: columns[source].where(good)}
        row = transform_row(method)
        columns[name] = row.function(transform_inputs, proposal, transform.change,
                                     proposal.artifact_ids[0]).values
    for feature, fit in replay.features:
        columns.update(pointwise_feature_columns(columns, feature, fit))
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
        markers = replay.reading.raw_types.get(name, {}).get("missing", [])
        shown = text.fillna(uncast.mask(uncast.isin(markers)))
    unseen = shown.notna() & (text.isna() | ~_seen_in_training(text, replay.seen_levels[name]))
    missing = text.isna()
    if name in replay.reading.top_levels:
        kept = replay.reading.top_levels[name]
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
        # Text that can't be read as the column's type is missing, not a new level.
        reasons.is_outside[(unseen & ~missing).to_numpy()] = True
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
    reasons.is_outside[below | above] = True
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
    for name in replay.predictors:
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
    reasons = _Reasons(counts=counts, pieces=[], is_outside=np.zeros(len(raw), dtype=bool))
    columns = _prepared_chunk(raw, replay.reading, reasons)
    rows, valid = _new_model_rows(fit, columns, raw, replay, reasons)
    names = _prediction_columns(rows)
    predicted = np.full((len(raw), len(names)), np.nan)
    if len(valid):
        values = predictions_of(fit, rows, valid)
        if rows.target_type == "boolean":
            values = np.column_stack((1 - values, values))
        predicted[valid] = values.reshape(len(valid), len(names))
    table = (_row_index_of(raw, original_rows, replay.reading)
             | dict(zip(names, predicted.T, strict=True)))
    if replay.calibrated is not None:
        table |= _calibrated_columns(replay, rows, columns, predicted, valid, reasons)
    if replay.decision is not None:
        table["decision"] = _decisions_of(replay, columns, predicted, valid, reasons)
    return pd.DataFrame(table | {
        OUTSIDE_COLUMN: np.where(reasons.is_outside, "yes", "no"),
        CHECK_COLUMN: _reasons_text(reasons, raw.index)})


def _calibrated_columns(replay: _Replay, rows: ModelRows, columns: dict[str, pd.Series],
                        predicted: np.ndarray, valid: np.ndarray, reasons: _Reasons
                        ) -> dict[str, np.ndarray]:
    """Each predicted row's prediction interval, or a Target of classes' prediction set
    (its classes joined by "; "), at its card's calibration: the largest of its levels' over
    the Grouping columns, the pooled value at a level with too few Validation rows or never
    seen on Validation, which the row's reasons name."""
    calibrated = replay.calibrated
    grouping = None
    if calibrated.known:
        grouping = pd.DataFrame({name: _level_labels_of(columns[name].iloc[valid])
                                 .reset_index(drop=True) for name in calibrated.known})
        _note_pooled_levels(calibrated, grouping, valid, len(predicted), reasons)
    calibration = calibrated.calibration
    if isinstance(calibration, ConformalSets):
        found = np.full(len(predicted), None, dtype=object)
        if len(valid):
            chances = pd.DataFrame(predicted[valid], columns=rows.classes)
            sets = calibration.prediction_sets(chances, grouping=grouping)["prediction_set"]
            found[valid] = ["; ".join(classes) or None for classes in sets]
        return {"prediction_set": found}
    low, high = np.full(len(predicted), np.nan), np.full(len(predicted), np.nan)
    if len(valid):
        ends = None if replay.ends is None else replay.ends.predict(rows, valid)
        bounds = calibration.intervals(predicted[valid, 0], grouping=grouping,
                                       quantile_ends=ends)
        low[valid], high[valid] = bounds["lower"].to_numpy(), bounds["upper"].to_numpy()
    level = np.where(np.isnan(low), np.nan, replay.level)
    return {"prediction_interval_low": low, "prediction_interval_high": high,
            LEVEL_COLUMN: level}


def _note_pooled_levels(calibrated: _CardCalibration, grouping: pd.DataFrame, valid: np.ndarray,
                        count: int, reasons: _Reasons) -> None:
    """Say on each predicted row (at `valid`, of the chunk's `count`) whose Grouping column
    level gets the pooled interval or set which level, and why: never seen on Validation, or
    too few Validation rows there."""
    kind = "set" if isinstance(calibrated.calibration, ConformalSets) else "interval"
    for name, labels in grouping.items():
        for affected, why in (
                (~labels.isin(calibrated.known[name]).to_numpy(), "not seen on Validation"),
                (labels.isin(calibrated.small[name]).to_numpy(),
                 "that has too few Validation rows")):
            if not affected.any():
                continue
            mask = np.zeros(count, dtype=bool)
            mask[valid[affected]] = True
            pooled = f"so it gets the prediction {kind} pooled over all levels"
            ending = f"' of {name} {why}, {pooled}"
            detail = ("level '" + labels[affected].astype("string") + ending).set_axis(
                valid[affected])
            _note_reason(reasons, mask, f"a level of {name} {why} ({pooled})", detail)


def _decisions_of(replay: _Replay, columns: dict[str, pd.Series], predicted: np.ndarray,
                  valid: np.ndarray, reasons: _Reasons) -> np.ndarray:
    """Each predicted row's decision by its card's rule from the stated costs: "yes" where a
    yes/no Target's chance of a yes reaches the threshold, else "no"; for a Target of
    classes, the class whose expected cost, from the row's chances, is least, blank where a
    cost column the costs name is missing on the row."""
    classes = np.asarray(replay.rows.classes, dtype=object)
    decided = np.full(len(predicted), None, dtype=object)
    if replay.costs is None:
        chosen = predicted[valid, 1] >= float(replay.decision["threshold"])
        decided[valid] = classes[chosen.astype(np.intp)]
        return decided
    named = {name: columns[name].to_numpy(dtype=float, na_value=np.nan)
             for name in dict.fromkeys(replay.costs.named.values())}
    costed = np.ones(len(predicted), dtype=bool)
    for name, values in named.items():
        missing = ~np.isfinite(values)
        unpriced = np.zeros(len(predicted), dtype=bool)
        unpriced[valid] = missing[valid]
        _note_reason(reasons, unpriced,
                     f"{name}, a column the stated costs name, missing, so no decision")
        costed &= ~missing
    ready = valid[costed[valid]]
    if len(ready):
        part = _Part(actual=np.zeros(len(ready), dtype=np.intp), chances=predicted[ready],
                     units=ready,
                     columns={name: values[ready] for name, values in named.items()})
        decided[ready] = classes[_cost_weighted_classes_of(part, replay.costs)]
    return decided


def _write_predictions(model: FittedModel, source: Path) -> Path:
    """Stream a prediction table into the run and publish it only when complete: a
    time-to-event Target's cox fit's shares without the event (`_shares_table_of`), any other
    model's predictions (`_predicted_chunk`)."""
    folder = model._run_folder.resolve() / PREDICTIONS_FOLDER
    if folder.resolve() != folder:
        refuse("Keep the predictions folder inside this run.")
    if isinstance(model._fit.estimator, CoxModel):
        reading = _cox_reading_of(model)
        chunks = _chunks_within(model, source, reading, 8 * model._fit.estimator.width)
        predicted = partial(_shares_table_of, model._fit.estimator, reading=reading)
    else:
        replay = _replay_of(model)
        chunks = _prediction_chunks(model, source, replay)
        predicted = partial(_predicted_chunk, model._fit, replay=replay)
    date = datetime.date.today().isoformat()
    output = folder / f"{model._fit.row}-{date}.csv"
    if output.resolve() == source.resolve():
        refuse("Give a Raw data file other than the prediction output.")
    folder.mkdir(parents=True, exist_ok=True)
    counts: Counter[str] = Counter()
    written = 0
    with TemporaryDirectory(dir=folder) as staging:
        pending = Path(staging) / output.name
        with (closing(chunks), pending.open("w", encoding="utf-8", newline="") as handle):
            for raw in chunks:
                if raw.empty:
                    continue
                table = predicted(raw, counts=counts)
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
    terms = len(_terms_of(replay.rows, replay.predictors))
    output_width = len(_prediction_columns(replay.rows)) + _added_width(replay)
    # These columns are allocated beside the Raw data chunk. The estimator's own inner
    # batches still bound its working arrays, such as a kNN distance matrix.
    bytes_per_row = 8 * (terms + 2 * output_width + len(replay.predictors))
    return _chunks_within(model, source, replay.reading, bytes_per_row)


def _chunks_within(model: FittedModel, source: Path, reading: _Reading,
                   bytes_per_row: int) -> Iterator[pd.DataFrame]:
    """The new rows read and cleaned, in chunks small enough that `bytes_per_row` of work
    on each row fits in the free memory."""
    budget = rows_per_chunk(float(bytes_per_row), free_memory_bytes())
    with closing(_replay_chunks(source, model._run_folder.parent, reading)) as chunks:
        for _, raw in chunks:
            for start in range(0, len(raw), budget):
                yield raw.iloc[start:start + budget]


def _added_width(replay: _Replay) -> int:
    """How many columns `_calibrated_columns` and `_decisions_of` add to each predicted row:
    an interval's two ends and its level or a set's one, and a decision where the card has a
    rule."""
    width = 0
    if replay.calibrated is not None:
        width = 1 if isinstance(replay.calibrated.calibration, ConformalSets) else 3
    if replay.decision is not None:
        width += 1
    return width


# --- A time-to-event Target's shares without the event ----------------------------------------


def _cox_reading_of(model: FittedModel) -> _Reading:
    """How each new chunk is read into the Predictors of the cox fit `model`, which reads
    them as they are: a time-to-event Target is offered no free-text or location Predictor
    (`steps_explore_dataset` keeps them apart) and its models make no rote feature, so
    there is none to replay."""
    profile = _target_profile_of(model)
    return _reading_of(model, profile, list(model._fit.predictors), [])


def _shares_table_of(cox: CoxModel, raw: pd.DataFrame, *, reading: _Reading,
                     counts: Counter[str]) -> pd.DataFrame:
    """A chunk's predicted share without the event at each horizon
    (`share_without_event_<days>_days`), blank on a row cox can't read, which
    `check_this_row` names (`_note_unread_terms`), and past the last day a Training Unit was
    followed, which it says too."""
    original_rows = raw.index.to_numpy() + 1
    raw = raw.reset_index(drop=True)
    reasons = _Reasons(counts=counts, pieces=[])
    columns = _prepared_chunk(raw, reading, reasons)
    columns |= {name: with_top_levels(columns[name], top["levels"], top["other"])
                for name, top in reading.top_levels.items() if name in cox.terms.names}
    blank = _note_unread_terms(cox.terms, columns, reasons)
    for day, share in cox.baseline.items():
        if np.isnan(share):
            _note_reason(reasons, ~blank, no_share_words_of(day))
    shares = {day: np.where(blank, np.nan, values) for day, values in
              cox.shares_of(cox.risk_of(cox.terms.design_of(columns))).items()}
    table = _row_index_of(raw, original_rows, reading) | {
        f"share_without_event_{day}_days": values for day, values in shares.items()}
    return pd.DataFrame(table | {CHECK_COLUMN: _reasons_text(reasons, raw.index)})


def _note_unread_terms(terms: CoxTerms, columns: dict[str, pd.Series],
                       reasons: _Reasons) -> np.ndarray:
    """Which rows cox can't read, each noted in `reasons` as the other models' replay notes
    it (`_category_of`, `_number_of`): a number Predictor missing; a category missing where
    Training never missed it, else read as its missing level; and a category's level Training
    never saw, read as the level cox pooled rare levels into where it pooled any, else
    unread, since no level of the card stands for it."""
    blank = np.zeros(len(columns[terms.names[0]]) if terms.names else 0, dtype=bool)
    for name in terms.names:
        column = columns[name]
        category = terms.categories.get(name)
        if category is None:
            missing = pd.to_numeric(column, errors="coerce").isna().to_numpy()
            _note_reason(reasons, missing, f"{name} missing")
            blank |= missing
            continue
        text = column.astype("string")
        missing = text.isna().to_numpy()
        seen = {*category.kept, *category.pooled}
        if MISSING_LEVEL in seen:
            _note_reason(reasons, missing, f"{name} missing, filled with {MISSING_LEVEL}")
        else:
            _note_reason(reasons, missing, f"{name} missing")
            blank |= missing
        unseen = ~(missing | text.isin(seen).to_numpy())
        if not unseen.any():
            continue
        detail = "level '" + text[unseen] + f"' of {name} not seen in Training"
        if category.pooled:
            detail = detail + f", read as '{category.other}'"
        else:
            blank |= unseen
        _note_reason(reasons, unseen, f"level of {name} not seen in Training", detail)
    return blank


def _row_index_of(raw: pd.DataFrame, original_rows: np.ndarray,
                  reading: _Reading) -> dict[str, object]:
    """A chunk's first columns: each row's original row number, `row`, and its `unit_key`
    where the run has one, refused where the new Raw data leaves the Unit key out."""
    index = {"row": original_rows}
    if reading.unit_key is not None:
        if reading.unit_key not in raw:
            refuse(f"Include the original Unit key column {reading.unit_key!r} in the new "
                   "Raw data, using its original column name.")
        index["unit_key"] = raw[reading.unit_key]
    return index
