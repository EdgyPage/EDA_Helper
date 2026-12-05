"""What `main` ships names no planning record and no "work computer".

"The work computer" is this repo's planning word for the computer a person runs the Toolbox
on, and tickets, question ids such as Q57, `v1-29` and build tickets are its planning records.
Neither means anything to a person who receives `main`. This reads every file on dev that the
export ships, or builds a shipped file from, through the export's own list
(`export_main.shipped_sources`) and its own reader (`export_main.planning_references`), which
the export's `check_tree` also runs on main's built tree. Dev-only files keep their planning
words.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import export_main

ROOT = Path(__file__).resolve().parent.parent.parent


@pytest.mark.parametrize("path", export_main.shipped_sources(ROOT))
def test_a_file_main_ships_names_no_planning_record(path: str) -> None:
    text = (ROOT / path).read_text(encoding="utf-8")

    assert export_main.planning_references(text, path) == []
