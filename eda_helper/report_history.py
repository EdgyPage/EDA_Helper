"""Preserve published Reports and recover compatible Checkpoints without running steps."""

import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .checkpoints import saved_result
from .notes import NOTES_FILE
from .paths import OVERVIEW, REBUILD_STEM, SNAPSHOTS_FOLDER, next_version_name
from .records import StepResult
from .refusals import refuse
from .report_publish import published_generation, verify_snapshot


def snapshot(run_folder: Path, name: str) -> Path:
    """Copy only the generation linked from the published overview, including its packet."""
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]*", name):
        refuse("Start the snapshot name with a letter or digit. Use only A-Z, a-z, "
               "0-9, spaces, underscores and hyphens.")
    if name.endswith(" "):
        refuse("Remove the trailing space from the snapshot name.")
    generation = published_generation(run_folder)
    parent = run_folder / SNAPSHOTS_FOLDER
    parent.mkdir(exist_ok=True)
    destination = parent / name
    if destination.exists():
        refuse(f"Snapshot {name!r} already exists. Choose another name.")
    with tempfile.TemporaryDirectory(dir=parent) as temporary:
        candidate = Path(temporary) / name
        candidate.mkdir()
        entry = run_folder / OVERVIEW
        try:
            shutil.copyfile(entry, candidate / OVERVIEW)
            shutil.copytree(generation, candidate / generation.name)
            verify_snapshot(candidate / generation.name, run_folder.name)
        except (OSError, ValueError, KeyError, TypeError):
            refuse("The Report copy is incomplete. Restore the run folder from a complete "
                   "copy or publish again with run.go() before saving a snapshot.")
        candidate.rename(destination)
    return destination / OVERVIEW


def saved_results(run_folder: Path, fingerprints: dict[str, str]) -> dict[str, StepResult]:
    """Require every current step's completed Checkpoint before creating a new Report."""
    results = {}
    for step, fingerprint in fingerprints.items():
        try:
            result = saved_result(run_folder, step, fingerprint)
        except (OSError, ValueError, KeyError, TypeError, EOFError):
            result = None
        if result is None:
            refuse(f"Missing, unreadable or incompatible saved evidence for step {step}. "
                   "Keep the original Report or restore the complete run folder. No steps ran.")
        results[step] = result
    return results


@contextmanager
def rebuild_folder(run_folder: Path) -> Iterator[Path]:
    """Keep changes to notes and the working packet inside a new, numbered folder."""
    folder = run_folder / next_version_name(run_folder, REBUILD_STEM)
    folder.mkdir()
    try:
        notes = run_folder / NOTES_FILE
        if notes.is_file():
            shutil.copyfile(notes, folder / NOTES_FILE)
        yield folder
    except BaseException:
        shutil.rmtree(folder)
        raise
