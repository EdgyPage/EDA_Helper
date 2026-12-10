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
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import (model_cards, period_search, predictions, read, search, steps_explore,
                        suite_models)
from eda_helper.artifacts import artifact_id_of, citation_file_of
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.read import raw_chunks
from eda_helper.refusals import Refused
from eda_helper.run import Run
from scaling import ROWS, check_peak_flat, check_time_scales
from explore_walks import (
    opened_run,
    decide_warned,
    edit_run_file,
    fewer_resamples,
    go_to_the_end,
    narrowed_run_file,
    new_explore_run,
    printed_by,
    read_content,
    stub_report_in_place,
)

TARGETS = {
    "order_value": ["site", "channel", "items", "distance_km_log"],
    "late": ["site", "channel", "items", "distance_km_log"],
}
ONLY = ["ols", "logit", "knn"]
SLUG = "saved-models"
# The models each Target's run fitted that the exactness tests read: a closed form and kNN.
COMPARED = [("order_value", "ols"), ("order_value", "knn"), ("late", "logit"),
            ("late", "knn")]
UNREADABLE = b"unreadable model file"
# A pickle of the number 42.
FORTY_TWO = b"I42\n."
CLEAN_SCRIPT = """def clean(chunk):
    chunk["items"] = chunk["items"].replace({"1": "2"})
    return chunk
"""


def small_orders(rows: int = 3_000, seed: int = 4) -> pd.DataFrame:
    """Small synthetic orders over a year at four sites, each order its own Unit: a value
    that grows with the items and the distance, and a yes/no of being late that grows with the
    distance."""
    rng = np.random.default_rng(seed)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, rows), "D")
    sites = rng.choice(["north", "south", "east", "west"], rows)
    channels = rng.choice(["true", "false"], rows)
    items = rng.integers(1, 10, rows)
    distance = np.exp(rng.normal(2.6, 0.85, rows))
    value = 20 + 6 * items + 0.8 * distance + rng.normal(0, 5, rows)
    late = rng.random(rows) < 1 / (1 + np.exp(3 - 0.1 * distance))
    orders = pd.DataFrame({
        "order_id": [f"o{number}" for number in range(rows)],
        "order_date": days.strftime("%Y-%m-%d"), "site": sites, "channel": channels,
        "items": items.astype(str), "distance_km": np.round(distance, 2).astype(str),
        "order_value": np.round(value, 2).astype(str),
        "late": np.where(late, "true", "false")})
    orders.loc[::43, "items"] = ""
    orders.loc[::21, "channel"] = "invalid channel flag"
    return orders


@dataclass(frozen=True)
class FinishedRun:
    """The finished run: its Study's folder and its own."""

    study_folder: Path
    run_folder: Path


@pytest.fixture(scope="module")
def saved(tmp_path_factory: pytest.TempPathFactory) -> FinishedRun:
    folder = tmp_path_factory.mktemp("models") / "study"
    study = eh.new_study(folder)
    small_orders().to_csv(folder / "raw" / "orders.csv", index=False)
    (folder / "cleaning" / "orders-1.py").write_text(CLEAN_SCRIPT, encoding="utf-8")
    printed_by(lambda: study.new_run("prepare", "first-look"))
    run = opened_run(folder, "first-look")
    edit_run_file(run._folder, _prepare_orders)
    go_to_the_end(run, _decide_orders)
    run = new_explore_run(folder, TARGETS, slug=SLUG)
    edit_run_file(run._folder, _explore_orders)
    run = opened_run(folder, SLUG)
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(run, decide_warned)
    return FinishedRun(study_folder=folder, run_folder=run._folder)


def _prepare_orders(content: dict[str, object]) -> None:
    """Read the orders through the script, using their actual date column."""
    content["inputs"]["raw_data_sources"] = ["orders.csv"]
    content["cleaning_scripts"] = ["orders-1.py"]
    content["split"]["date_column"] = "order_date"


def _decide_orders(run: Run) -> None:
    """Choose a yes/no field and a fitted log transform so replay must rebuild both."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["id"] == "transform:distance_km":
            chosen = content["decisions"].get(proposal["id"], {}).get("new_value")
            change = {"transform": "box_cox", "lambda": 0.0}
            if chosen != change:
                run.decide(proposal["id"], change, reason="Use the log of distance.")
        if proposal["id"] == "type:channel":
            chosen = content["decisions"].get(proposal["id"], {}).get("new_value")
            if chosen != "boolean":
                run.decide(proposal["id"], "boolean", reason="Channel is a yes/no flag.")
    decide_warned(run)


def _explore_orders(content: dict[str, object]) -> None:
    """Fit just the named models with a Training fill for missing items."""
    narrowed_run_file(content, ONLY)
    content["columns"]["fills"] = {"items": "median"}


def copied(saved: FinishedRun, tmp_path: Path) -> FinishedRun:
    """A copy of the finished run's Study in `tmp_path`, for a test that changes it."""
    folder = tmp_path / "study"
    shutil.copytree(saved.study_folder, folder)
    return FinishedRun(study_folder=folder, run_folder=folder / saved.run_folder.name)


def opened(saved: FinishedRun) -> Run:
    """The finished run, opened quietly."""
    return opened_run(saved.study_folder, SLUG)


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


@pytest.mark.parametrize(("target", "model"), [("order_value", "ols"), ("late", "logit")])
def test_predict_on_the_raw_validation_rows_replays_the_run_s_predictions(
        saved: FinishedRun, tmp_path: Path, target: str, model: str) -> None:
    fitted, _ = model_of(saved, target, model)
    rows = predictions.read_model_rows(saved.run_folder, fitted.card)
    positions = np.flatnonzero(rows.part == suite_models.VALIDATION)
    source = tmp_path / "validation.csv"
    raw = small_orders().iloc[positions].drop(columns=["order_value", "late"])
    raw.to_csv(source, index=False)
    saved_path = fitted.predict(source)
    assert saved_path.parent == saved.run_folder / "predictions"
    output = pd.concat([chunk for _, chunk in raw_chunks([saved_path])])
    assert output["row"].tolist() == list(map(str, range(1, len(raw) + 1)))
    assert output["unit_key"].tolist() == raw["order_id"].tolist()
    expected = suite_models.predictions_of(fitted._fit, rows, positions)
    if target == "late":
        np.testing.assert_allclose(output["chance_yes"].to_numpy(dtype=float), expected)
        np.testing.assert_allclose(output["chance_no"].to_numpy(dtype=float), 1 - expected)
    else:
        np.testing.assert_allclose(output["prediction"].to_numpy(dtype=float), expected,
                                   rtol=1e-9, atol=1e-12)
    assert "distance_km_log" in fitted._fit.predictors
    assert "items_was_missing" in fitted._fit.predictors
    assert "order_date_month" in fitted._fit.predictors
    assert "site_frequency" in fitted._fit.predictors


def test_a_prediction_batch_explains_new_levels_fills_and_extrapolation(
        saved: FinishedRun, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    batch = tmp_path / "next-batch"
    batch.mkdir()
    raw = small_orders(4).drop(columns=["order_value", "late"])
    raw["items"] = "5"
    raw["channel"] = "true"
    raw.loc[0, "site"] = "unseen site"
    raw.loc[1, "distance_km"] = "9400"
    raw.loc[2, "items"] = ""
    raw.loc[3, "channel"] = "unknown channel flag"
    raw.iloc[:2].to_csv(batch / "a.csv", index=False)
    raw.iloc[2:].to_csv(batch / "b.csv", index=False)
    path = fitted.predict(batch)
    output = pd.concat([chunk for _, chunk in raw_chunks([path])])
    assert output["row"].tolist() == ["1", "2", "3", "4"]
    unseen = output.iloc[0]["uncertain_because"]
    assert "level 'unseen site' of site not seen in Training" in unseen
    assert "read as 'unseen site'" not in unseen
    assert "above the Training range" in output.iloc[1]["uncertain_because"]
    assert "items missing, filled with " in output.iloc[2]["uncertain_because"]
    unclear = output.iloc[3]["uncertain_because"]
    assert "unknown channel flag" in unclear
    assert "channel missing, filled with" in unclear
    assert pd.isna(output.iloc[0]["prediction"])
    assert output.iloc[1:]["prediction"].notna().all()
    printed = capsys.readouterr().out
    assert "Wrote 4 rows to " in printed
    assert "1 row with level of site not seen in Training" in printed
    assert "1 row with items missing, filled with " in printed


def test_predict_checks_the_saved_cleaning_script_before_use(
        saved: FinishedRun, tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    script = changed.study_folder / "cleaning" / "orders-1.py"
    script.write_text(CLEAN_SCRIPT + "\n", encoding="utf-8")
    fitted, _ = model_of(changed, "order_value", "ols")
    with pytest.raises(Refused, match="Restore the original Cleaning script orders-1.py"):
        fitted.predict(changed.study_folder / "raw" / "orders.csv")


def test_predict_explains_how_to_supply_a_dataframe_as_raw_data(saved: FinishedRun) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    with pytest.raises(Refused, match="frame.to_csv"):
        fitted.predict(pd.DataFrame())


def test_a_prediction_names_the_missing_unit_key_column(
        saved: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    source = tmp_path / "no-unit.csv"
    raw = small_orders(2).drop(columns=["order_value", "late", "order_id"])
    raw.to_csv(source, index=False)
    with pytest.raises(Refused, match="Unit key column 'order_id'"):
        fitted.predict(source)


def test_predict_refuses_a_model_handle_after_its_card_changes(
        saved: FinishedRun, tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    fitted, _ = model_of(changed, "order_value", "ols")
    card = fitted.card | {"seed": 0}
    card_file(changed.run_folder, "order_value", "ols").write_text(
        json.dumps(card), encoding="utf-8")
    with pytest.raises(Refused, match="card changed after it was opened"):
        fitted.predict(changed.study_folder / "raw" / "orders.csv")


def test_a_batch_replays_each_named_source_and_keeps_original_row_numbers(
        saved: FinishedRun, tmp_path: Path) -> None:
    changed = copied(saved, tmp_path)
    fitted, _ = model_of(changed, "order_value", "ols")
    replay = predictions._replay_of(fitted)
    batch = tmp_path / "two-sources"
    batch.mkdir()
    for name in ("orders.csv", "returns.csv"):
        small_orders(3).to_csv(batch / name, index=False)
    script = changed.study_folder / "cleaning" / "orders-1.py"
    script.write_text("def clean(chunk):\n    return chunk.iloc[:-1]\n", encoding="utf-8")
    record = replace(replay.scripts[0], script_hash=sha256_of(script))
    replay = replace(replay, sources=["orders.csv", "returns.csv"], scripts=[record])
    chunks = list(predictions._replay_chunks(batch, changed.study_folder, replay))
    assert [name for name, _ in chunks] == ["orders.csv", "returns.csv"]
    assert chunks[0][1].index.tolist() == [0, 1]
    assert chunks[1][1].index.tolist() == [3, 4, 5]


@pytest.mark.parametrize(("kind", "labels", "expected"), [
    ("timeline", ["Period 1 (2024-01-01 to 2024-01-07)", "Period 2 (2024-01-08 to 2024-01-14)"],
     [0, 1, 2, 2]),
    ("recurring", ["Period 1 (weeks 1 to 1)", "Period 2 (weeks 2 to the year's end)"],
     [0, 1, 1, 2]),
    ("day_group", ["Mon", "Tue"], [0, 0, 0, 2]),
])
def test_a_saved_period_column_replays_its_labels(
        kind: str, labels: list[str], expected: list[int]) -> None:
    dates = pd.Series(pd.to_datetime(["2024-01-01", "2024-01-08", "2024-01-22", None]))
    periods = period_search.period_column_from_labels(dates, kind, labels)
    assert periods.cat.categories.tolist() == [*labels, "outside"]
    assert periods.cat.codes.tolist() == expected


def test_predict_adapts_chunk_size_to_file_width_and_available_memory(
        saved: FinishedRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    raw = small_orders(10_000).drop(columns=["order_value", "late"])
    narrow = tmp_path / "narrow.csv"
    wide = tmp_path / "wide.csv"
    raw.to_csv(narrow, index=False)
    raw.assign(note="x" * 150).to_csv(wide, index=False)
    chunk_sizes = []
    original = predictions._predicted_chunk

    def record_chunk(fit: suite_models.FittedModel, chunk: pd.DataFrame,
                     replay: predictions._Replay, counts: Counter[str]
                     ) -> pd.DataFrame:
        chunk_sizes.append(len(chunk))
        return original(fit, chunk, replay, counts)

    def largest_chunk(path: Path, free_bytes: int) -> int:
        monkeypatch.setattr(read, "free_memory_bytes", lambda: free_bytes)
        chunk_sizes.clear()
        fitted.predict(path)
        assert sum(chunk_sizes) == len(raw)
        return max(chunk_sizes)

    monkeypatch.setattr(predictions, "_predicted_chunk", record_chunk)
    wider = largest_chunk(wide, 32 * 2**20)
    assert wider < largest_chunk(narrow, 32 * 2**20)
    assert wider < largest_chunk(wide, 128 * 2**20)


def test_prediction_chunks_shrink_when_the_design_or_class_count_grows(
        saved: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    replay = predictions._replay_of(fitted)
    raw = small_orders(10_000)
    source = tmp_path / "one-file.csv"
    raw.to_csv(source, index=False)
    predictors = [f"category_{number}" for number in range(40)]
    levels = [str(number) for number in range(30)]
    wide_model = replace(fitted, _fit=replace(fitted._fit, predictors=predictors))
    wide_rows = replace(replay.rows, levels=dict.fromkeys(predictors, levels))
    many_classes = replace(replay.rows, target_type="categorical",
                           classes=[str(number) for number in range(500)])
    narrow = max(len(chunk) for chunk in predictions._prediction_chunks(fitted, source, replay))
    for model, rows in [(wide_model, wide_rows), (fitted, many_classes)]:
        changed = replace(replay, rows=rows)
        sizes = [len(chunk) for chunk in predictions._prediction_chunks(model, source, changed)]
        assert max(sizes) < narrow
        assert sum(sizes) == len(raw)


@pytest.mark.scaling
def test_predict_scales_with_rows_and_keeps_its_peak_flat(
        saved: FinishedRun, tmp_path: Path) -> None:
    fitted, _ = model_of(saved, "order_value", "ols")
    raw = small_orders(1_000).drop(columns=["order_value", "late"])
    paths = {}
    for size in ROWS:
        path = tmp_path / f"orders-{size}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            raw.to_csv(handle, index=False)
            batch = raw.to_csv(index=False, header=False)
            for _ in range(size // len(raw) - 1):
                handle.write(batch)
        paths[size] = path

    def job_at(size: int) -> Callable[[], object]:
        return lambda: printed_by(lambda: fitted.predict(paths[size]))

    check_time_scales(job_at, ROWS)
    check_peak_flat(job_at, ROWS)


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


@pytest.mark.parametrize(("target", "model"), COMPARED)
def test_fitting_again_reads_the_card_and_the_clean_dataset_alone_never_searching(
        saved: FinishedRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, target: str,
        model: str) -> None:
    loaded, _ = model_of(saved, target, model)
    changed = copied(saved, tmp_path)
    unreadable_by_the_libraries(changed.run_folder, target, model)
    # The models step's own record of its choices is gone: the card holds what the fit needs.
    setup = artifact_id_of(steps_explore.MODELS_PROFILE, target)
    citation_file_of(setup, changed.run_folder / "packet").unlink()

    def searched_again(*_args: object, **_options: object) -> None:
        raise AssertionError("an exact refit fits the card's choices, never a new search")

    monkeypatch.setattr(search, "run_search", searched_again)
    refitted, printed = model_of(changed, target, model)
    assert fitted_again(printed), printed
    columns = open_clean_dataset(changed.study_folder / str(refitted.card["dataset"]))
    design = model_cards.design_of(refitted.card, columns)
    positions = np.flatnonzero(design.part == suite_models.VALIDATION)
    assert len(positions) > 0
    np.testing.assert_allclose(suite_models.predictions_of(refitted._fit, design, positions),
                               suite_models.predictions_of(loaded._fit, design, positions),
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
