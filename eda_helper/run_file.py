"""The one reader and writer of a run's Run file, `run.json`, and of the edit the
Dashboard saves, `run.edit.json`: its sections, the check that says every reason a Run
file isn't valid, its hash, and which Decisions went stale.

Written by build ticket 05 (the Run file); until then a stub.
"""

from __future__ import annotations

from pathlib import Path


def read_run_file(path: Path) -> dict[str, object]:
    """The Run file at `path`, by section name."""
    raise NotImplementedError("build ticket 05 writes read_run_file")


def write_run_file(run_file: dict[str, object], path: Path) -> None:
    """Write `run_file` to `path`, indented, its sections in their fixed order."""
    raise NotImplementedError("build ticket 05 writes write_run_file")


def hash_of(run_file: dict[str, object]) -> str:
    """The hash of a Run file's content, which an edit carries so it is refused if the
    Run file changed since the edit began."""
    raise NotImplementedError("build ticket 05 writes hash_of")
