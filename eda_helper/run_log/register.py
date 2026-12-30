"""The register: every fit of a run's models step by its number, with the full name a person
reads, what it was fitted on, its scores, whether the run kept it and what decided that. It is
made from the run log alone (`register_of`), and `write_register` puts it in the Data packet."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from ..records import LogRow
from .log import standing_rows

REGISTER_FILE = "model-register.csv"
# Its columns that hold a list or a dict, which the file holds as JSON.
_HELD_AS_JSON = ("settings", "predictors", "sets", "sample", "scores")


def register_of(rows: list[LogRow]) -> pd.DataFrame | None:
    """The register of the run whose log holds `rows`, a row for each fit in the order they
    began; None for a run from before fits had numbers. `kept` marks a fit that has a Model
    card, and `stands` one the models step made or read when it last ran. `decision` is the id
    of what kept or rejected the fit, "" where nothing decided on it, and `reason` why it
    failed, or else why that was decided. `sets` names each set the fit is in, and `scores`
    holds its Training and Validation loss in the search and each score the run published of
    it."""
    standing = standing_rows(rows)
    tried = [row for row in standing if row.action == "model_tried"]
    if not tried:
        return None
    number_of, reasons = {}, {}
    sets: dict[int, list[str]] = {}
    for row in standing:
        if row.action == "model_fitted" and "fit" in row.parameters:
            number_of[row.model] = row.parameters["fit"]
        if row.action != "model_tried" and row.parameters.get("decision"):
            reasons[row.parameters["decision"]] = row.reason
        if "set" in row.parameters:
            for number in row.parameters.get("fits", []):
                sets.setdefault(number, []).append(row.parameters["set"])
    published: dict[int, dict[str, float]] = {}
    for row in standing:
        if row.action == "model_scored" and row.model in number_of:
            published.setdefault(number_of[row.model], {}).update(_scores_in(row))
    kept = set(number_of.values())
    tried.sort(key=lambda row: row.parameters["fit"])
    fits = [row.parameters for row in tried]
    numbers = [fit["fit"] for fit in fits]
    decisions = [fit.get("decision", "") for fit in fits]
    return pd.DataFrame({
        "number": numbers, "full_name": [fit["full_name"] for fit in fits],
        "target": [row.parameters.get("predicts", row.target) for row in tried],
        "model": [fit["row"] for fit in fits],
        "settings": [fit["settings"] for fit in fits],
        "predictors": [fit["predictors"] for fit in fits],
        "segment_rule": [fit["segment_rule"] for fit in fits],
        "branch": [fit["branch"] for fit in fits],
        "sets": [sets.get(number, []) for number in numbers],
        "sample": [fit["sample"] for fit in fits], "rows": [fit["rows_read"] for fit in fits],
        "scores": [fit["scores"] | published.get(fit["fit"], {}) for fit in fits],
        "kept": [number in kept for number in numbers],
        "stands": [fit.get("stands", True) for fit in fits], "decision": decisions,
        "reason": [_reason_of(row, reasons) for row in tried],
        "hash": [fit["hash"] for fit in fits]})


def _reason_of(row: LogRow, reasons: dict[str, str]) -> str:
    """Why the fit of a `model_tried` row failed, or else why its decision was made, from the
    `reasons` by decision."""
    if row.parameters.get("failed"):
        return row.reason
    return reasons.get(row.parameters.get("decision", ""), row.reason)


def _scores_in(row: LogRow) -> dict[str, float]:
    """The scores a `model_scored` row holds, each by its part, its measure and the class it is
    for, where it is for one."""
    return {" ".join([row.parameters["part"], score["measure"],
                      *([f"for {score['class']}"] if "class" in score else [])]): score["value"]
            for score in row.parameters["scores"]}


def write_register(packet: Path, rows: list[LogRow], run: str) -> None:
    """Write to `packet` the register of the run named `run`, from its log's `rows`, behind a
    column that names the run; nothing where it has none."""
    register = register_of(rows)
    if register is None:
        return
    for name in _HELD_AS_JSON:
        register[name] = [json.dumps(value, ensure_ascii=False) for value in register[name]]
    register.insert(0, "run", run)
    packet.mkdir(parents=True, exist_ok=True)
    register.to_csv(packet / REGISTER_FILE, index=False, encoding="utf-8", lineterminator="\n")
