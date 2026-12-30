"""Which held-out observations a Study's Reports have made available."""

import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from .clean_dataset import CONFIRMATION, VALIDATION, rows_in_parts
from .run_log.lineage import raw_columns_of
from .paths import OVERVIEW, REPORT_FILE, next_version_name
from .records import Exposure, ExposureScope
from .run_file import runs_of

_WORKING_BYTES = 8 * 1024 * 1024
# The statuses of an earlier record, weakest first: one record checked against several of this
# run's scopes keeps its strongest.
_STATUS_ORDER = ("disjoint", "unknown", "possible")


@dataclass(frozen=True, kw_only=True)
class _HeldOutRows:
    variables: list[str]
    positions: np.ndarray
    identities: np.ndarray
    complete: bool


def _identity_hashes(row_ids: list[str | None] | pd.Series | None, held_out_rows: np.ndarray,
                     working_bytes: int) -> np.ndarray:
    """Keep one typed vector. Only convert the current slice to strings."""
    if row_ids is None:
        return np.empty(0, dtype=np.uint64)
    hashes = np.empty(np.count_nonzero(held_out_rows), dtype=np.uint64)
    # Allow for string pointers, selection indices, masks and pandas hash workspace.
    batch = max(1, working_bytes // 96)
    count = 0
    for start in range(0, len(row_ids), batch):
        section = slice(start, start + batch)
        values = row_ids.iloc[section] if isinstance(row_ids, pd.Series) else row_ids[section]
        keys = pd.Series(values, dtype="string")[held_out_rows[section]].dropna()
        hashes[count:count + len(keys)] = pd.util.hash_pandas_object(
            keys, index=False, categorize=False).to_numpy()
        count += len(keys)
    hashes = hashes[:count]
    hashes.sort()
    return hashes


def _held_out_rows_of(scope: ExposureScope, working_bytes: int) -> _HeldOutRows:
    held_out_rows = rows_in_parts(scope.columns, [VALIDATION, CONFIRMATION])
    variables = []
    if scope.lineage is not None and scope.target is not None:
        roots = raw_columns_of(scope.lineage, scope.target)
        if len(roots) > 0:
            variables = sorted({scope.target, *roots})
    identities = _identity_hashes(scope.row_ids, held_out_rows, working_bytes)
    return _HeldOutRows(variables=variables, positions=np.packbits(held_out_rows),
                        identities=identities,
                        complete=bool(identities.size == np.count_nonzero(held_out_rows)))


def _evidence_path(path: Path, index: int, kind: str) -> Path:
    return path.with_name(f"{path.stem}-{index}-{kind}.npy")


def has_historical_report(run_folder: Path) -> bool:
    """Whether the run in `run_folder` holds an older run's one-file `report.html`."""
    return (run_folder / REPORT_FILE).is_file()


def has_report(run_folder: Path) -> bool:
    """An earlier Report may have either entry point during the Workflow migration."""
    return (run_folder / OVERVIEW).is_file() or has_historical_report(run_folder)


def record_exposure(run_folder: Path, scopes: list[ExposureScope], *,
                    replacing: bool = False, working_bytes: int = _WORKING_BYTES) -> None:
    """Keep each publication, including Training only. Pass replacing for an existing Report."""
    name = next_version_name(run_folder, "exposure")
    if replacing and name == "exposure-1":
        # Reserve the older Report's number without claiming to know what it held.
        (run_folder / name).touch()
        name = next_version_name(run_folder, "exposure")
    # Keep the publication number even if its metadata goes missing.
    (run_folder / name).touch()
    path = run_folder / f"{name}.json"
    records = []
    for index, scope in enumerate(scopes):
        evidence = _held_out_rows_of(scope, working_bytes)
        np.save(_evidence_path(path, index, "positions"), evidence.positions)
        np.save(_evidence_path(path, index, "identities"), evidence.identities)
        records.append({"dataset": scope.dataset, "target": scope.target,
                        "variables": evidence.variables, "complete": evidence.complete})
        del evidence
    path.write_text(json.dumps(records, ensure_ascii=False, indent=1),
                    encoding="utf-8", newline="\n")


def _overlap(path: Path, index: int, same_version: bool, current: _HeldOutRows,
             complete: bool, working_bytes: int) -> str:
    if same_version:
        positions = np.load(_evidence_path(path, index, "positions"))
        if positions.shape != current.positions.shape:
            return "unknown"
        overlap = np.any(positions & current.positions)
    else:
        earlier = _evidence_path(path, index, "identities")
        identities = np.load(earlier, mmap_mode="r")
        if _shares_identity(identities, current.identities, working_bytes):
            return "possible"
        if complete and current.complete:
            return "disjoint"
        return "unknown"
    if overlap:
        return "possible"
    return "disjoint"


def _shares_identity(earlier: np.ndarray, current: np.ndarray, working_bytes: int) -> bool:
    """Search the sorted current hashes in batches, without loading a whole earlier set."""
    if current.size == 0:
        return False
    # Mapped keys, search indices, selected hashes and a comparison mask.
    row_bytes = earlier.itemsize + np.dtype(np.intp).itemsize + current.itemsize + 1
    batch = max(1, working_bytes // row_bytes)
    for start in range(0, earlier.size, batch):
        keys = earlier[start:start + batch]
        indices = np.searchsorted(current, keys)
        if np.any(current.take(indices, mode="clip") == keys):
            return True
    return False


def _exposures_in_publication(path: Path, current: _HeldOutRows, dataset: str,
                              working_bytes: int) -> list[Exposure]:
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        return [Exposure(run=path.parent.name)]
    findings = []
    for index, record in enumerate(records):
        variables = record["variables"]
        if (len(variables) > 0 and len(current.variables) > 0
                and set(variables).isdisjoint(current.variables)):
            continue
        status = _overlap(path, index, record["dataset"] == dataset, current,
                          record["complete"], working_bytes)
        findings.append(Exposure(run=path.parent.name, dataset=record["dataset"],
                                 target=record["target"], status=status))
    return findings


def prior_exposure(study_folder: Path, scope: ExposureScope, *,
                   working_bytes: int = _WORKING_BYTES) -> list[Exposure]:
    """Check earlier Reports one scope at a time. Missing history leaves overlap unknown."""
    current = _held_out_rows_of(scope, working_bytes)
    findings = []
    for run in runs_of(study_folder):
        folder = study_folder / run.folder_name
        next_number = int(next_version_name(folder, "exposure").removeprefix("exposure-"))
        if next_number == 1 and has_report(folder):
            findings.append(Exposure(run=folder.name))
        for number in range(1, next_number):
            path = folder / f"exposure-{number}.json"
            try:
                findings.extend(_exposures_in_publication(path, current, scope.dataset,
                                                          working_bytes))
            except (OSError, ValueError, TypeError, KeyError, EOFError):
                findings.append(Exposure(run=folder.name))
    return findings


def _strength_of(exposure: Exposure) -> int:
    """How strongly `exposure` says a record saw this run's rows: disjoint 0, unknown 1,
    possible 2."""
    return _STATUS_ORDER.index(exposure.status)


def prior_exposure_of(study_folder: Path, scopes: list[ExposureScope], *, run: str = "",
                      working_bytes: int = _WORKING_BYTES) -> list[Exposure]:
    """What the Study's earlier Reports showed, for the Report of the run named `run` that is
    being written. That Report has no record yet, so the run lists itself only where it wrote
    one before, which showed its held-out results too. Each earlier record's overlap with any
    of `scopes`, the held-out rows of each dataset this run reads: one finding a record, in the
    order first found, at the strongest status any scope gives it (possible over unknown over
    disjoint), since a record that overlaps one dataset's rows has shown results for rows this
    run uses."""
    strongest: dict[tuple[str, str | None, str | None], Exposure] = {}
    for scope in scopes:
        for finding in prior_exposure(study_folder, scope, working_bytes=working_bytes):
            key = (finding.run, finding.dataset, finding.target)
            kept = strongest.get(key)
            if kept is None or _strength_of(finding) > _strength_of(kept):
                strongest[key] = finding
    return [replace(finding, is_own=finding.run == run) for finding in strongest.values()]
