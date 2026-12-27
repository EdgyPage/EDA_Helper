"""Score today's explore on Studies of the adversarial set (ticket 01 of 0.7).

One Study: its Clean dataset is written to a scratch folder, explore's own steps run on it (the
dataset step, models, Segments and Leads) at the Run file's defaults, and the figures the
ticket's rules name are added to a file, one JSON line a Study. Run from the repo's folder:

    python measure.py <cells file> <worker> <workers> <results folder> <scratch folder>

A cell is a dict of `CELL_KEYS`, and may list columns `not_offered` to explore. Each worker
takes every `workers`-th Study, in the order the cells file lists them, and skips those its
results file already holds.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import sys
import time
import traceback
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / name) for name in ("tests/toolbox", "tests", "tools", ".")]

import eda_helper  # noqa: E402, F401 - before numpy, for the threads it sets

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from eda_helper import cache as column_cache  # noqa: E402
from eda_helper import (clean_dataset, run_file, steps_explore, steps_explore_dataset,  # noqa: E402
                        steps_explore_models, steps_explore_segments)
from eda_helper.artifacts import artifact_id_of, artifact_of  # noqa: E402
from eda_helper.clean_dataset import PARTS  # noqa: E402
from eda_helper.records import ModelToWrite, StepInputs, StepResult  # noqa: E402
from eda_helper.suite_models import ModelFits, predictions_of  # noqa: E402

from adversarial_studies import PLANS, AdversarialStudy, adversarial_study  # noqa: E402
from test_run_plan import explore_run_file, prepare_run_file  # noqa: E402

FRESH = 4000
GRID = 40
BEHIND = 50
CELL_KEYS = ("plan", "share", "rows", "target_type", "noise", "yes_share", "rows_a_unit",
             "background")
MODELS_RUN = "profile:models"
# What the models step makes after its models are chosen and ranked, which no rule here reads:
# a third of its time. Left out, the pick, the scores and the Proposals are the same.
AFTER_THE_RANKS = ("_measure_model_evidence", "_learning_evidence_of", "_ruled_out_artifacts",
                   "_node_gains_of")
for name in AFTER_THE_RANKS:
    setattr(steps_explore_models, name, lambda *given, **named: [])


def study_of(cell: dict, number: int) -> tuple[AdversarialStudy, pd.DataFrame, np.ndarray]:
    """The cell's Study `number`, its table with probe rows last, and each row's part: Training
    `rows`, Validation a third of that, then the fresh rows and the probes, both put in the
    Confirmation part, which the models and Segments steps never read."""
    training = cell["rows"]
    unit = cell["rows_a_unit"]
    validation = training // 3 // unit * unit
    seed = [2027, sorted(PLANS).index(cell["plan"]), int(cell["share"] * 1000), training,
            int(cell["target_type"] == "boolean"), ("normal", "skewed", "spreading").index(
                cell["noise"]), int(cell["yes_share"] * 100), unit,
            int(cell["background"] * 1000), number]
    options = {key: cell[key] for key in CELL_KEYS if key != "rows"}
    study = adversarial_study(seed, rows=training + validation + FRESH, **options)
    table = study.table
    probes = table.iloc[:0]
    if is_probed(cell["plan"]):
        name = study.truth.predictors[0]
        values = np.quantile(table[name], np.linspace(0.01, 0.99, GRID))
        behind = table.iloc[np.tile(np.arange(len(table) - BEHIND, len(table)), GRID)]
        probes = behind.assign(**{name: np.repeat(values, BEHIND)})
    whole = pd.concat([table, probes], ignore_index=True)
    last = int(study.units[-1]) + 1
    whole["unit_id"] = [f"u{code}" for code in np.concatenate(
        [study.units, last + np.arange(len(probes))])]
    part = np.repeat(PARTS, [training, validation, FRESH + len(probes)])
    return study, whole, part


def is_probed(plan: str) -> bool:
    """Whether the plan plants one curve in one column, for every row alike."""
    planted = PLANS[plan]
    return (len(planted.relations) == 1 and not planted.split
            and planted.relations[0].by_site is False and planted.shape != "ratio")


def inputs_of(folder: Path, whole: pd.DataFrame, part: np.ndarray, cell: dict) -> StepInputs:
    """explore's inputs at a new Run file's own settings, the site or store named as the
    Grouping column, and the date as the Split's where the Study holds one."""
    types = {name: {"type": "numeric"} for name in whole}
    types |= {name: {"type": "categorical"} for name in ("site", "store", "channel")
              if name in whole}
    types |= {"rush": {"type": "boolean"}, "unit_id": {"type": "identifier"}}
    if cell["target_type"] == "boolean":
        types["value"] = {"type": "boolean"}
    table = whole.copy()
    for name in ("rush", "value"):
        if table[name].dtype == bool:
            table[name] = np.where(table[name], "true", "false")
    prepare = prepare_run_file("unit_id")
    if "order_date" in table:
        types["order_date"] = {"type": "date"}
        table["order_date"] = table["order_date"].dt.strftime("%Y-%m-%d")
        prepare["split"]["date_column"] = "order_date"
    folder.mkdir(parents=True)
    cache_folder, prepare_path = folder / "cache-orders", folder / "prepare.json"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    run_file.write_run_file(prepare, prepare_path)
    clean_dataset.write_clean_dataset(
        folder / "clean-orders-1", cache_folder=cache_folder, cached_columns=list(table),
        new_columns={}, part=pd.Series(part), lineage={"entries": [], "cleaning_scripts": []},
        profile={}, run_file=prepare_path)
    not_offered = ("value", "unit_id", "order_date", *cell.get("not_offered", []))
    predictors = [name for name in table if name not in not_offered]
    content = explore_run_file(targets={"value": predictors}, periods=[],
                               grouping=["store" if "store" in table else "site"],
                               clean_datasets=["clean-orders-1"])
    inputs = StepInputs(run_file=content, study_folder=folder)
    read = steps_explore_dataset.clean_dataset_and_objective(inputs)
    return dataclasses.replace(inputs, earlier={
        steps_explore.STEP_TWO: read, steps_explore_models.PRUNING_STEP: StepResult()})


def measured(cell: dict, number: int, folder: Path) -> dict:
    """The figures of one Study."""
    study, whole, part = study_of(cell, number)
    inputs = inputs_of(folder, whole, part, cell)
    started = time.perf_counter()
    result = steps_explore_models.models(inputs)
    inputs.earlier["models"] = result
    models_seconds = time.perf_counter() - started
    written = [item for item in result.study_items if isinstance(item, ModelToWrite)]
    # The Segments step would fit every model again on the same rows: it is given those.
    rows, fits = written[0].rows, ModelFits(fits=[item.fit for item in written], warnings=[])
    original = steps_explore_segments._rows_and_fits_again_of
    steps_explore_segments._rows_and_fits_again_of = lambda *given: (rows, fits)
    try:
        found = steps_explore_segments.segments_and_leads(inputs)
    finally:
        steps_explore_segments._rows_and_fits_again_of = original
    segments_seconds = time.perf_counter() - started - models_seconds
    board = artifact_of(result, artifact_id_of("table:leaderboard", "value")).data
    pick = str(board["model"].iloc[0])
    figures = {"cell": cell, "number": number, "seconds": [models_seconds, segments_seconds],
               "pick": pick, "picked": not pick.startswith("baseline"),
               "ruled_out": sorted(artifact_of(result, artifact_id_of(
                   MODELS_RUN, "value")).data.get("ruled_out", {}))}
    figures |= closeness_of(study, whole, {item.fit.name: item for item in written}, pick, cell)
    figures |= said_of(result, found, study, written, pick)
    return figures


def closeness_of(study: AdversarialStudy, whole: pd.DataFrame, written: dict[str, ModelToWrite],
                 pick: str, cell: dict) -> dict:
    """How closely the pick, and every other model, follows the truth on the fresh rows, and
    the pick's own curve along the planted column at the probes."""
    size = len(study.table)
    fresh = np.arange(size - FRESH, size)
    truth = study.truth.expected_of(study.table.iloc[fresh])
    closeness = {}
    for name, item in written.items():
        predicted = np.asarray(predictions_of(item.fit, item.rows, fresh), dtype=float)
        closeness[name] = scores_of(truth, predicted)
    figures = {"fresh": closeness[pick], "each": closeness,
               "missing_fresh": int((written[pick].rows.part[fresh] < 0).sum())}
    if len(whole) > size:
        probes = np.arange(size, len(whole))
        item = written[pick]
        predicted = np.asarray(predictions_of(item.fit, item.rows, probes), dtype=float)
        curve = predicted.reshape(GRID, BEHIND).mean(axis=1)
        true = study.truth.expected_of(whole.iloc[probes]).reshape(GRID, BEHIND).mean(axis=1)
        figures["curve"] = {"r": correlation_of(true, curve), "true": true.round(5).tolist(),
                            "predicted": curve.round(5).tolist()}
    return figures


def scores_of(truth: np.ndarray, predicted: np.ndarray) -> dict:
    """The correlation with the truth, and the share of its variance the predictions caught."""
    caught = None
    if truth.std() > 0:
        caught = float(1 - np.mean((truth - predicted) ** 2) / truth.var())
    return {"r": correlation_of(truth, predicted), "caught": caught,
            "spread": float(predicted.std())}


def correlation_of(first: np.ndarray, second: np.ndarray) -> float | None:
    """Their correlation: 0 where the predictions are one number, None where the truth is."""
    if first.std() < 1e-12:
        return None
    if second.std() < 1e-12:
        return 0.0
    return float(np.corrcoef(first, second)[0, 1])


def said_of(result: object, found: object, study: AdversarialStudy,
            written: list[ModelToWrite], pick: str) -> dict:
    """What the steps' output says: its Proposals, the interactions kept and those the pick
    reads, the shallow tree's splits on the planted columns, and the Leads."""
    setup = artifact_of(result, artifact_id_of(MODELS_RUN, "value")).data
    reads = next(item.fit.predictors for item in written if item.fit.name == pick)
    made = {}
    for item in setup["search"]["interactions"]:
        made[item["name"]] = [item["operation"], list(item["columns"])]
    proposals = []
    for proposal in result.proposals:
        proposals.append({"id": proposal.id, "columns": list(proposal.columns),
                          "change": {key: value for key, value in proposal.change.items()
                                     if key in ("feature", "operation", "name", "straightened",
                                                "model")}})
    splits = []
    for artifact in result.artifacts:
        if artifact.id.startswith("table:tree-value"):
            splits = tree_splits_of(artifact.data, study)
    leads = [artifact.data[["segment", "not_passed"]].to_dict("records")
             for artifact in found.artifacts if artifact.id.startswith("table:leads")]
    tests = [artifact.data for artifact in result.artifacts
             if artifact.id.startswith("table:interaction-candidates")]
    kept = []
    for table in tests:
        kept += table.loc[table["kept"].astype(bool), ["operation", "first", "second", "name"]
                          ].to_dict("records")
    return {"proposals": proposals, "interactions_searched": made, "interactions_kept": kept,
            "pick_reads": list(map(str, reads)), "tree_splits": splits,
            "leads": leads[0] if leads else None, "truth": {
                "shape": study.truth.shape, "predictors": study.truth.predictors,
                "steps": study.truth.steps,
                "breaks": [dataclasses.asdict(item) for item in study.truth.breaks],
                "segments": [dataclasses.asdict(item) for item in study.truth.segments],
                "columns": list(study.table.columns)}}


def tree_splits_of(tree: pd.DataFrame, study: AdversarialStudy) -> list[dict]:
    """The plain shallow tree's splits on the planted number columns, each as a percentile."""
    splits = []
    for rule in tree["split"]:
        name, _, text = rule.partition(" ≤ ")
        if name in study.truth.predictors and text:
            value = float(text.replace(",", "").replace("\N{MINUS SIGN}", "-"))
            splits.append({"column": name, "value": value, "percentile": float(
                100 * np.mean(study.table[name].to_numpy() <= value))})
    return splits


def main() -> None:
    cells_file, worker, workers, results, scratch = sys.argv[1:]
    listed = json.loads(Path(cells_file).read_text(encoding="utf-8"))
    out = Path(results) / f"worker-{worker}.jsonl"
    held = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            held.add(json.dumps([entry["cell"], entry["number"]], sort_keys=True))
    for place, (cell, number) in enumerate(listed):
        key = json.dumps([cell, number], sort_keys=True)
        if place % int(workers) != int(worker) or key in held:
            continue
        folder = Path(scratch) / f"study-{worker}"
        shutil.rmtree(folder, ignore_errors=True)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                entry = measured(cell, number, folder)
            except Exception as error:
                entry = {"cell": cell, "number": number, "failed": repr(error),
                         "trace": traceback.format_exc()[-1500:].replace(str(ROOT), "<repo>")}
        with out.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, default=str) + "\n")
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main()
