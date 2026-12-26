"""The trace of a run's Data packet (0.6 build ticket 21): `packet/trace.json` leads every
packet file back to the Raw data's hash, `packet/rows.csv` says which row of the Raw data each
row is, and `packet/cleaning/` holds the Cleaning scripts.

One small Study is walked once: a prepare run, whose Cleaning script drops rows, then an explore
run. Between the two, the Raw data and the script are edited in the Study, so an explore packet
that read them again, in place of what prepare recorded, fails here.
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import scaling
from eda_helper import cache, report_publish
from eda_helper.clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, CleanOrigin,
                                      open_clean_dataset, write_clean_dataset)
from eda_helper.records import ArtifactData, StepInputs, StepResult
from eda_helper.report_history import published_generation
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, opened_run, printed_by,
                           stub_report_in_place)
from synthetic import write_csv_chunks

ROWS = 3_000
SOURCE = "raw/orders"
SCRIPT = "orders-1.py"
# Drops the test orders, so a kept row's place isn't its number in the source.
CLEANING_SCRIPT = '''"""Drops the test orders."""


def clean(chunk):
    return chunk[chunk["channel"] != "test"]
'''
# Each Target misses other rows, so the two Targets' models read different rows.
TARGETS = {"order_value": ["site", "distance_km"], "weight_kg": ["site", "distance_km"]}
RUNS = ["prepare", "explore"]


def orders() -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string: every seventh is a test order, and
    each Target and a Predictor miss some values."""
    rng = np.random.default_rng(21)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, ROWS), "D")
    distance = rng.normal(50, 9, ROWS)
    raw = pd.DataFrame({
        "order_date": days.strftime("%Y-%m-%d"),
        "site": rng.choice(["north", "south", "east"], ROWS),
        "channel": rng.choice(["web", "phone"], ROWS),
        "distance_km": np.round(distance, 3).astype(str),
        "order_value": np.round(20 + 2 * distance + rng.normal(0, 30, ROWS), 3).astype(str),
        "weight_kg": np.round(5 + distance / 10 + rng.normal(0, 1, ROWS), 3).astype(str),
    }, dtype=object)
    raw.loc[::7, "channel"] = "test"
    raw.loc[::43, "distance_km"] = ""
    raw.loc[::31, "order_value"] = ""
    raw.loc[::29, "weight_kg"] = ""
    return raw


@dataclass(frozen=True)
class Walked:
    """The Study's folder, each run's folder by its Workflow, and each Raw data file's bytes
    as prepare read them, by its path in the Study."""

    study_folder: Path
    run_folders: dict[str, Path]
    raw_files: dict[str, bytes]


@pytest.fixture(scope="module")
def small_walk(tmp_path_factory: pytest.TempPathFactory) -> Walked:
    folder = tmp_path_factory.mktemp("trace") / "study"
    study = eh.new_study(folder)
    source = folder / SOURCE
    source.mkdir()
    write_csv_chunks(orders(), source, ROWS // 2)
    raw_files = {path.relative_to(folder).as_posix(): path.read_bytes()
                 for path in source.iterdir()}
    script = folder / "cleaning" / SCRIPT
    script.write_text(CLEANING_SCRIPT, encoding="utf-8", newline="\n")
    printed_by(lambda: study.new_run("prepare", "look"))
    prepare = opened_run(folder, "look")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [source.name]
        content["cleaning_scripts"] = [SCRIPT]
        content["split"]["date_column"] = "order_date"

    edit_run_file(prepare._folder, name_the_data)
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(prepare, decide_warned)
        script.write_text(CLEANING_SCRIPT + "# Edited since.\n", encoding="utf-8", newline="\n")
        for path in source.iterdir():
            path.write_bytes(path.read_bytes() + b"\n")
        explore = new_explore_run(folder, TARGETS, slug="models")
        edit_run_file(explore._folder, lambda content: narrowed_run_file(content, ["ols"]))
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Walked(study_folder=folder, raw_files=raw_files,
                  run_folders={"prepare": prepare._folder, "explore": explore._folder})


def trace_of(packet: Path) -> dict[str, dict[str, dict[str, object]]]:
    """The `trace.json` of the Data packet `packet`."""
    return json.loads((packet / "trace.json").read_text(encoding="utf-8"))


def files_in(packet: Path) -> dict[str, str]:
    """Each file of `packet` but the trace itself, by its path there, with its SHA-256."""
    return {path.relative_to(packet).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in packet.rglob("*") if path.is_file() and path.name != "trace.json"}


def raw_files_behind(trace: dict[str, dict[str, dict[str, object]]], name: str) -> set[str]:
    """The Raw data files the packet file `name` leads to: from the step that made it, through
    what each step was given: steps, Raw data files or other files."""
    waiting = [trace["files"][name]["step"]]
    assert waiting[0] in trace["steps"], f"{name} was made by a step the trace doesn't hold"
    seen = set()
    while waiting:
        item = waiting.pop()
        if item not in seen:
            seen.add(item)
            waiting += trace["steps"].get(item, {"given": []})["given"]
    return seen & set(trace["raw_data"])


def rows_of(walked: Walked, workflow: str) -> pd.DataFrame:
    """The packet's `rows.csv` of the `workflow` run, its row numbers and marks read as numbers
    and booleans."""
    path = walked.run_folders[workflow] / "packet" / "rows.csv"
    with path.open(encoding="utf-8", newline="") as opened:
        header, *lines = csv.reader(opened)
    rows = pd.DataFrame(lines, columns=header)
    rows["row"] = pd.to_numeric(rows["row"])
    for name in rows.columns:
        if name.startswith("models_read:"):
            # Any other text becomes missing, so the column isn't boolean.
            rows[name] = rows[name].map({"True": True, "False": False})
    return rows


def clean_columns(walked: Walked) -> dict[str, pd.Series]:
    """The Clean dataset's columns."""
    (folder,) = walked.study_folder.glob("clean-*")
    return open_clean_dataset(folder)


@pytest.mark.parametrize("workflow", RUNS)
def test_every_packet_file_is_in_the_trace_with_its_hash(small_walk: Walked,
                                                        workflow: str) -> None:
    run_folder = small_walk.run_folders[workflow]
    for packet in (run_folder / "packet", published_generation(run_folder) / "packet"):
        saved = {name: entry["sha256"] for name, entry in trace_of(packet)["files"].items()}
        assert saved == files_in(packet)


@pytest.mark.parametrize("workflow", RUNS)
def test_any_packet_file_leads_back_to_the_raw_data(small_walk: Walked, workflow: str) -> None:
    trace = trace_of(small_walk.run_folders[workflow] / "packet")
    assert trace["files"]
    astray = [name for name in trace["files"]
              if raw_files_behind(trace, name) != set(small_walk.raw_files)]
    assert astray == []


@pytest.mark.parametrize("workflow", RUNS)
def test_the_trace_holds_each_raw_data_file_as_prepare_read_it(small_walk: Walked,
                                                              workflow: str) -> None:
    trace = trace_of(small_walk.run_folders[workflow] / "packet")
    assert trace["raw_data"] == {
        name: {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
        for name, content in small_walk.raw_files.items()}


@pytest.mark.parametrize("workflow", RUNS)
def test_the_packet_holds_the_cleaning_script_prepare_ran(small_walk: Walked,
                                                         workflow: str) -> None:
    folder = small_walk.run_folders[workflow] / "packet" / "cleaning"
    assert {path.name: path.read_text(encoding="utf-8") for path in folder.iterdir()} == {
        SCRIPT: CLEANING_SCRIPT}


@pytest.mark.parametrize("workflow", RUNS)
def test_each_row_is_named_by_its_source_its_number_there_and_its_split_part(
        small_walk: Walked, workflow: str) -> None:
    rows = rows_of(small_walk, workflow)
    raw = orders()
    assert set(rows["source"]) == {SOURCE}
    assert rows["row"].tolist() == raw.index[raw["channel"] != "test"].tolist()
    assert rows["part"].tolist() == clean_columns(small_walk)[PART_COLUMN].tolist()


def test_explore_marks_the_rows_each_target_s_models_read(small_walk: Walked) -> None:
    rows = rows_of(small_walk, "explore")
    columns = clean_columns(small_walk)
    left_out = columns.get(LEFT_OUT_COLUMN, pd.Series(False, index=range(len(rows))))
    for target, predictors in TARGETS.items():
        read = ~left_out.to_numpy(dtype=bool)
        for name in (target, *predictors):
            read &= columns[name].notna().to_numpy()
        assert 0 < read.sum() < len(rows)
        assert rows[f"models_read:{target}"].tolist() == read.tolist()


@pytest.mark.parametrize(("workflow", "marks"), [
    ("prepare", []), ("explore", [f"models_read:{target}" for target in TARGETS])])
def test_the_rows_file_and_the_trace_hold_no_cell_of_the_data(
        small_walk: Walked, workflow: str, marks: list[str]) -> None:
    rows = rows_of(small_walk, workflow)
    split = ["left_out", "weight"]
    assert list(rows.columns) == ["source", "row", "part", *split, *marks]
    assert pd.api.types.is_integer_dtype(rows["row"])
    assert set(rows["part"]) <= {"training", "validation", "confirmation"}
    assert all(rows[mark].dtype == bool for mark in marks)
    packet = small_walk.run_folders[workflow] / "packet"
    assert set(trace_of(packet)) == {"raw_data", "steps", "files"}
    text = (packet / "trace.json").read_text(encoding="utf-8")
    raw = orders()
    cells = {cell for name in ("order_date", "distance_km", "order_value", "weight_kg")
             for cell in raw[name] if cell}
    assert [cell for cell in cells if f'"{cell}"' in text] == []
    assert small_walk.study_folder.parent.name not in text


def test_a_report_rebuilt_with_no_step_run_is_traced_whole(small_walk: Walked,
                                                          tmp_path: Path) -> None:
    study_folder = tmp_path / "study"
    shutil.copytree(small_walk.study_folder, study_folder)
    run = opened_run(study_folder, "models")
    before = trace_of(run._folder / "packet")
    with stub_report_in_place([]):
        assert "no step ran" in printed_by(run.go)
    after = trace_of(run._folder / "packet")
    assert after["raw_data"] == before["raw_data"]
    assert {name: entry["sha256"] for name, entry in after["files"].items()} == files_in(
        run._folder / "packet")
    assert all(raw_files_behind(after, name) == set(small_walk.raw_files)
               for name in after["files"])


def grown_mid_run(folder: Path, *, after_the_export_reads: bool = False) -> tuple[Walked, str]:
    """A prepare run of two Raw data files, the first of which gains rows at its top while the
    run is under way: once the types are proposed, or, `after_the_export_reads`, once every
    column is read as its type. With what its last `go` printed."""
    study = eh.new_study(folder / "study")
    raw = orders()
    paths = [folder / "study" / "raw" / name for name in ("first.csv", "second.csv")]
    for number, path in enumerate(paths):
        write_csv(raw.iloc[number * 1_000:(number + 1) * 1_000], path)
    printed_by(lambda: study.new_run("prepare", "look"))
    run = opened_run(folder / "study", "look")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [path.name for path in paths]
        content["split"]["date_column"] = "order_date"
        content["quality_rules"] = [{"rule": "distance_km <= 60", "if_failing": "leave_out",
                                     "notes": ""}]

    edit_run_file(run._folder, name_the_data)
    with stub_report_in_place([]):
        printed_by(run.go)
        if after_the_export_reads:
            for _ in range(2):
                printed_by(run.accept_all)
                printed_by(run.go)
            assert list((folder / "study").glob("typed-columns-*"))
        write_csv(raw.iloc[:1_400], paths[0])
        printed = go_to_the_end(run, decide_warned)
    return Walked(study_folder=folder / "study", run_folders={"prepare": run._folder},
                  raw_files={f"raw/{path.name}": path.read_bytes() for path in paths}
                  ), "".join(printed)


def write_csv(raw: pd.DataFrame, path: Path) -> None:
    """Write `raw` as one CSV file at `path`, header first."""
    path.write_text(raw.to_csv(index=False, lineterminator="\n"), encoding="utf-8",
                    newline="\n")


def test_raw_data_changed_mid_run_is_warned_of_and_traced_as_last_read(tmp_path: Path) -> None:
    walked, printed = grown_mid_run(tmp_path)
    assert printed.count("Warning: raw/first.csv changed while this prepare run") == 1
    trace = trace_of(walked.run_folders["prepare"] / "packet")
    assert trace["raw_data"] == {
        name: {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
        for name, content in walked.raw_files.items()}
    # Each row's number is its place in the files as they were read last.
    rows = rows_of(walked, "prepare")
    raw = orders()
    places = raw["order_value"].to_numpy()[
        rows["row"] + np.where(rows["source"] == "raw/second.csv", 1_000, 0)]
    clean = clean_columns(walked)["order_value"]
    assert set(rows["source"]) == {"raw/first.csv", "raw/second.csv"}
    assert rows.loc[rows["source"] == "raw/first.csv", "row"].max() > 1_300
    assert np.array_equal(pd.to_numeric(pd.Series(places)).to_numpy(), clean.to_numpy(),
                          equal_nan=True)


def test_raw_data_changed_after_its_last_read_is_neither_warned_of_nor_traced(
        tmp_path: Path) -> None:
    walked, printed = grown_mid_run(tmp_path, after_the_export_reads=True)
    assert "changed while" not in printed
    trace = trace_of(walked.run_folders["prepare"] / "packet")
    assert trace["raw_data"]["raw/first.csv"]["bytes"] < len(walked.raw_files["raw/first.csv"])


def test_a_new_prepare_run_reads_a_changed_file_again(tmp_path: Path) -> None:
    walked, _ = grown_mid_run(tmp_path)
    # The file changes once more, under its own name, and the Decisions stay the same.
    first = walked.study_folder / "raw" / "first.csv"
    write_csv(orders().iloc[:1_200], first)
    study = eh.open_study(walked.study_folder)
    content = eh.run_file.read_run_file(walked.run_folders["prepare"] / "run.json")
    printed_by(lambda: study.new_run("prepare", "again"))
    again = opened_run(walked.study_folder, "again")
    edit_run_file(again._folder, lambda new: new.update(
        {key: content[key] for key in ("inputs", "split", "quality_rules")}))
    with stub_report_in_place([]):
        printed = "".join(go_to_the_end(again, decide_warned))
    assert "changed while" not in printed
    assert trace_of(again._folder / "packet")["raw_data"]["raw/first.csv"]["sha256"] == (
        hashlib.sha256(first.read_bytes()).hexdigest())
    rows = rows_of(Walked(study_folder=walked.study_folder, raw_files={},
                          run_folders={"again": again._folder}), "again")
    assert 1_100 < rows.loc[rows["source"] == "raw/first.csv", "row"].max() < 1_200


# --- Growth -----------------------------------------------------------------------------------

# What a stand-in replay of one Target's rows holds beside each row's part: eight Predictors.
REPLAYED_PREDICTORS = 8


def rows_job(folder: Path, rows: int, targets: int = 1,
             datasets: int = 1) -> Callable[[], object]:
    """Writing `rows.csv` for `datasets` Clean datasets of `rows` rows each, the first with
    `targets` Targets modelled, whose rows the tests below replay with a stand-in."""
    study = Path(tempfile.mkdtemp(dir=folder))
    (study / "run.json").write_text("{}", encoding="utf-8")
    part = pd.Series(np.resize(["training", "validation", "confirmation"], rows))
    origins = []
    for number in range(1, datasets + 1):
        columns = study / f"cache-{number}"
        cache.write_column_cache([pd.DataFrame({"value": np.full(rows, "1.5")})],
                                 {"value": {"type": "numeric"}}, columns)
        clean = study / f"clean-orders-{number}"
        write_clean_dataset(clean, cache_folder=columns, cached_columns=["value"],
                            new_columns={}, part=part, lineage={}, profile={},
                            run_file=study / "run.json")
        origins.append(CleanOrigin(
            folder=clean, sources=[{"path": "raw/orders.csv", "rows": rows}], scripts=[]))
    artifacts = []
    for target in range(targets):
        for prefix in ("profile:explore", "profile:models"):
            artifacts.append(ArtifactData(
                id=f"{prefix}-target_{target}", kind="test result", title="", caption="",
                n=rows,
                data={"target": f"target_{target}", "dataset": "clean-orders-1"}))
    inputs = StepInputs(study_folder=study, run_file={"objective": {"confidence": 0.95}},
                        earlier={"models": StepResult(artifacts=artifacts)})

    def write() -> None:
        (study / "rows.csv").unlink(missing_ok=True)
        report_publish._write_rows(study, inputs, origins)

    return write


@pytest.fixture
def replayed_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replays a Target's rows as the models step's do, in size: each row's part and its
    Predictors, from no fitted model."""
    def replay(study_folder: Path, *_: object, **__: object) -> SimpleNamespace:
        (part,) = open_clean_dataset(study_folder / "clean-orders-1", [PART_COLUMN]).values()
        rows = len(part)
        return SimpleNamespace(part=np.zeros(rows, dtype=np.int8),
                               predictors=np.ones((rows, REPLAYED_PREDICTORS)))

    monkeypatch.setattr(report_publish, "_model_rows_again_of", replay)


@pytest.mark.scaling
@pytest.mark.usefixtures("replayed_rows")
def test_writing_the_rows_scales_as_the_rows_and_the_targets_double(tmp_path: Path) -> None:
    scaling.check_time_scales(lambda rows: rows_job(tmp_path, rows), scaling.ROWS)
    scaling.check_time_scales(lambda targets: rows_job(tmp_path, 100_000, targets), (4, 8))


@pytest.mark.scaling
@pytest.mark.usefixtures("replayed_rows")
def test_writing_the_rows_keeps_its_peak_flat_as_the_targets_and_datasets_grow(
        tmp_path: Path) -> None:
    scaling.check_peak_flat(
        lambda targets: rows_job(tmp_path, scaling.ROWS[0], targets), (1, 8))
    scaling.check_peak_flat(
        lambda datasets: rows_job(tmp_path, scaling.ROWS[0], datasets=datasets), (1, 4))


def test_several_clean_datasets_rows_share_one_header(tmp_path: Path,
                                                      replayed_rows: None) -> None:
    rows_job(tmp_path, 3, datasets=2)()
    (path,) = tmp_path.glob("*/rows.csv")
    header, *lines = path.read_text(encoding="utf-8").splitlines()
    assert header == "clean_dataset,source,row,part,models_read:target_0"
    assert lines == [f"clean-orders-{number},raw/orders.csv,{row},{part},{number == 1}"
                     for number in (1, 2)
                     for row, part in enumerate(["training", "validation", "confirmation"])]
