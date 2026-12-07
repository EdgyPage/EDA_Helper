"""A run's models after the run, `eda_helper/predictions.py`: `run.model(target, model,
predictors)` loads the model the run saved, or fits it again exactly where the installed
libraries can't read the saved file, and returns it with its `card`; and the one loader,
`load_model_file`, opens only a file inside the Study's own runs whose hash matches.

The run saved each fitted model as `<run>/models/<target>/<model>-<predictors>.pkl`, outside
the Data packet, and kept each file's SHA-256 in `<run>/models/models.json`, which maps the
file's path under `models/` (such as `late/logit-full.pkl`) to its hash, and on its Model card
(`sha256`).

The tests run one short explore run to its end, on a small synthetic Study of orders the test
makes, its models narrowed to OLS, Logit and kNN (kNN, like the baseline, holds Training
values), and read it after. A test
that changes a saved file works on its own copy of the Study. The loader's own tests use an
unreadable file and an inert number to check path and hash validation.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import predictions, suite_models
from eda_helper.refusals import Refused
from eda_helper.run import Run

from test_steps_explore import (_opened_run, decide_warned, edit_run_file, fewer_resamples,
                                go_to_the_end, narrowed_run_file, new_explore_run,
                                prepared_study, printed_by, stub_report_in_place)

TARGETS = {
    "order_value": ["site", "channel", "items", "distance_km"],
    "late": ["site", "channel", "items", "distance_km"],
}
ONLY = ["ols", "logit", "knn"]
SLUG = "saved-models"
# The models each Target's run fitted that the exactness tests read: a closed form and kNN.
COMPARED = [("order_value", "ols"), ("order_value", "knn"), ("late", "logit"),
            ("late", "knn")]
UNREADABLE = b"unreadable model file"
# A pickle of the number 42.
FORTY_TWO = b"I42\n."


def small_orders(rows: int = 3_000, seed: int = 4) -> pd.DataFrame:
    """Small synthetic orders over a year at four sites, each order its own Unit: a value
    that grows with the items and the distance, and a yes/no of being late that grows with the
    distance."""
    rng = np.random.default_rng(seed)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, rows), "D")
    sites = rng.choice(["north", "south", "east", "west"], rows)
    channels = rng.choice(["web", "phone"], rows)
    items = rng.integers(1, 10, rows)
    distance = rng.gamma(4.0, 5.0, rows)
    value = 20 + 6 * items + 0.8 * distance + rng.normal(0, 5, rows)
    late = rng.random(rows) < 1 / (1 + np.exp(3 - 0.1 * distance))
    return pd.DataFrame({
        "order_id": [f"o{number}" for number in range(rows)],
        "order_date": days.strftime("%Y-%m-%d"), "site": sites, "channel": channels,
        "items": items.astype(str), "distance_km": np.round(distance, 2).astype(str),
        "order_value": np.round(value, 2).astype(str),
        "late": np.where(late, "true", "false")})


@dataclass(frozen=True)
class FinishedRun:
    """The finished run: its Study's folder and its own."""

    study_folder: Path
    run_folder: Path


@pytest.fixture(scope="module")
def saved(tmp_path_factory: pytest.TempPathFactory) -> FinishedRun:
    folder = prepared_study(tmp_path_factory.mktemp("models") / "study",
                            {"orders.csv": small_orders()})
    run = new_explore_run(folder, TARGETS, slug=SLUG)
    edit_run_file(run._folder, lambda content: narrowed_run_file(content, ONLY))
    run = _opened_run(folder, SLUG)
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(run, decide_warned)
    return FinishedRun(study_folder=folder, run_folder=run._folder)


def copied(saved: FinishedRun, tmp_path: Path) -> FinishedRun:
    """A copy of the finished run's Study in `tmp_path`, for a test that changes it."""
    folder = tmp_path / "study"
    shutil.copytree(saved.study_folder, folder)
    return FinishedRun(study_folder=folder, run_folder=folder / saved.run_folder.name)


def opened(saved: FinishedRun) -> Run:
    """The finished run, opened quietly."""
    return _opened_run(saved.study_folder, SLUG)


def model_of(saved: FinishedRun, target: str, model: str, predictors: str = "full"
             ) -> tuple[predictions.FittedModel, str]:
    """`run.model(target, model, predictors)` on the finished run, and what it printed."""
    found = []
    printed = printed_by(lambda: found.append(opened(saved).model(target, model, predictors)))
    return found[0], printed


def saved_file(run_folder: Path, target: str, model: str, predictors: str = "full") -> Path:
    """The file the run saved `target`'s `model` fitted on `predictors` in."""
    return run_folder / "models" / target / f"{model}-{predictors}.pkl"


def recorded_hashes(run_folder: Path) -> dict[str, str]:
    """The run's `models/models.json`: each saved file's SHA-256, by its path under
    `models/`."""
    return json.loads((run_folder / "models" / "models.json").read_text(encoding="utf-8"))


def card_copy(run_folder: Path, target: str, model: str, predictors: str = "full"
              ) -> dict[str, object]:
    """The JSON copy of a model's Model card in the run's Data packet."""
    path = card_file(run_folder, target, model, predictors)
    return json.loads(path.read_text(encoding="utf-8"))


def card_file(run_folder: Path, target: str, model: str, predictors: str = "full") -> Path:
    """The JSON file of a fit's Model card."""
    return run_folder / "packet" / "model-card" / f"{target}-{model}-{predictors}.json"


def sha256_of(path: Path) -> str:
    """The SHA-256 of the file at `path`, as hex."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unreadable_by_the_libraries(run_folder: Path, target: str, model: str) -> None:
    """Make the run's saved file of `target`'s `model` one the installed libraries can't read,
    its hash recorded as the run's, as a file saved under another library version is."""
    path = saved_file(run_folder, target, model)
    path.write_bytes(UNREADABLE)
    sha256 = sha256_of(path)
    hashes = recorded_hashes(run_folder)
    hashes[f"{target}/{model}-full.pkl"] = sha256
    (run_folder / "models" / "models.json").write_text(json.dumps(hashes), encoding="utf-8")
    card = card_copy(run_folder, target, model)
    card["sha256"] = sha256
    card_file(run_folder, target, model).write_text(json.dumps(card), encoding="utf-8")


def fitted_again(printed: str) -> bool:
    """Whether `run.model` said it fitted the model again."""
    return re.search(r"\bfit\w*\b[^.]*\bagain\b", printed, re.IGNORECASE) is not None


# --- Loading the saved file -------------------------------------------------------------------


def test_a_saved_model_loads_when_its_file_is_as_the_run_left_it(saved: FinishedRun) -> None:
    fitted, printed = model_of(saved, "order_value", "ols")
    assert re.search(r"\bloaded\b", printed, re.IGNORECASE), printed
    assert not fitted_again(printed), printed
    assert fitted.card["model"] == "ols"


def test_a_loaded_model_refuses_to_predict_before_prediction_is_available(
        saved: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    with pytest.raises(Refused, match="isn't built yet"):
        fitted.predict(tmp_path / "new-orders.csv")


def test_every_saved_model_loads_with_its_card_the_same_as_its_json_copy(
        saved: FinishedRun) -> None:
    saved_files = recorded_hashes(saved.run_folder)
    assert saved_files
    for path, sha256 in saved_files.items():
        target, name = path.removesuffix(".pkl").split("/")
        model, predictors = name.rsplit("-", 1)
        fitted, _ = model_of(saved, target, model, predictors)
        assert fitted.card == card_copy(saved.run_folder, target, model, predictors), path
        assert fitted.card["sha256"] == sha256, path


def test_printing_a_model_shows_its_card_in_plain_words(saved: FinishedRun) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    shown = str(fitted)
    card = fitted.card
    assert "order_value" in shown
    assert "ols" in shown
    assert str(card["formula"]) in shown
    for predictor in card["predictors"]:
        assert predictor["name"] in shown, predictor["name"]
    assert "{" not in shown, "plain words, not a dict"
    assert " object at 0x" not in shown


# --- Fitted again exactly where the libraries can't read the file -----------------------------


def test_a_file_the_libraries_cant_read_is_fitted_again_saying_so(saved: FinishedRun,
                                                                  tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    unreadable_by_the_libraries(changed.run_folder, "order_value", "ols")
    fitted, printed = model_of(changed, "order_value", "ols")
    assert fitted_again(printed), printed
    assert fitted.card == card_copy(changed.run_folder, "order_value", "ols")


@pytest.mark.parametrize(("target", "model"), COMPARED)
def test_a_loaded_model_and_one_fitted_again_predict_the_same(
        saved: FinishedRun, tmp_path: Path, target: str, model: str) -> None:
    loaded, printed = model_of(saved, target, model)
    assert not fitted_again(printed), printed
    changed = copied(saved, tmp_path)
    unreadable_by_the_libraries(changed.run_folder, target, model)
    refitted, printed = model_of(changed, target, model)
    assert fitted_again(printed), printed
    rows = predictions.read_model_rows(changed.run_folder, refitted.card)
    positions = np.flatnonzero(rows.part == suite_models.VALIDATION)
    assert len(positions) > 0
    np.testing.assert_allclose(suite_models.predictions_of(refitted._fit, rows, positions),
                               suite_models.predictions_of(loaded._fit, rows, positions),
                               rtol=1e-9, atol=1e-12)


# --- Refused: a changed file, and a model the run never fitted --------------------------------


def test_a_file_changed_since_the_run_is_refused_and_never_fitted_again(
        saved: FinishedRun, tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    path = saved_file(changed.run_folder, "order_value", "ols")
    path.write_bytes(path.read_bytes() + b"\n")
    changed_bytes = path.read_bytes()
    run = opened(changed)
    printed = []
    with pytest.raises(Refused, match="changed since the run"):
        printed.append(printed_by(lambda: run.model("order_value", "ols")))
    assert not any(fitted_again(text) for text in printed)
    assert path.read_bytes() == changed_bytes, "the changed file is left as it is"


def test_a_model_card_whose_hash_differs_from_the_index_is_refused(
        saved: FinishedRun, tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    card = card_copy(changed.run_folder, "order_value", "ols")
    card["sha256"] = "0" * 64
    path = card_file(changed.run_folder, "order_value", "ols")
    path.write_text(json.dumps(card), encoding="utf-8")
    with pytest.raises(Refused, match="Model card and models/models.json disagree"):
        opened(changed).model("order_value", "ols")


def test_a_model_the_run_never_fitted_is_refused_naming_those_it_did(
        saved: FinishedRun) -> None:
    run = opened(saved)
    with pytest.raises(Refused, match="ols") as refused:
        run.model("order_value", "gradient_boosting")
    assert "gradient_boosting" in str(refused.value)
    with pytest.raises(Refused, match="order_value"):
        run.model("no_such_target", "ols")
    with pytest.raises(Refused, match=r"full.*pruned|pruned.*full"):
        run.model("order_value", "ols", predictors="half")


# --- The one loader ---------------------------------------------------------------------------


def written(path: Path, data: bytes) -> tuple[Path, str]:
    """`data` written to `path`, its folders made; the path and its SHA-256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path, sha256_of(path)


def test_the_loader_opens_a_file_inside_the_study_s_runs_whose_hash_matches(
        saved: FinishedRun, tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    path, sha256 = written(changed.run_folder / "models" / "order_value" / "forty-two.pkl",
                           FORTY_TWO)
    assert predictions.load_model_file(changed.study_folder, path, sha256) == 42


def test_the_loader_refuses_a_file_whose_hash_doesnt_match(saved: FinishedRun,
                                                           tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    path, _ = written(changed.run_folder / "models" / "order_value" / "changed.pkl",
                      UNREADABLE)
    with pytest.raises(Refused, match="changed since the run"):
        predictions.load_model_file(changed.study_folder, path,
                                    hashlib.sha256(b"what the run saved").hexdigest())


@pytest.mark.parametrize("where", ["outside the Study", "in the Study, in no run",
                                   "out of a run by .."])
def test_the_loader_never_opens_a_file_outside_the_study_s_runs(
        saved: FinishedRun, tmp_path: Path, where: str) -> None:
    changed = copied(saved, tmp_path)
    places = {
        "outside the Study": tmp_path / "elsewhere" / "model.pkl",
        "in the Study, in no run": changed.study_folder / "raw" / "model.pkl",
        "out of a run by ..": (changed.run_folder / "models" / ".." / ".." / ".."
                               / "elsewhere-by-dots" / "model.pkl"),
    }
    path, sha256 = written(places[where], FORTY_TWO)
    with pytest.raises(Refused, match="from .*run"):
        predictions.load_model_file(changed.study_folder, path, sha256)
