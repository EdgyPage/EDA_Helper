"""PreToolUse hook: no commits and no file edits while `main` is checked out.

`main` is written only by the export script, `tools/export_main.py`. This refuses Claude's
Edit, Write and NotebookEdit on a file in a checkout of `main`, any git command that would
make a commit there, and moving `main` by hand: with `git update-ref` or `git branch -f`,
which is how the export writes it, a forced checkout or switch, or deleting or renaming it. A
command that only runs `tools/export_main.py` goes through; naming the script in a longer
command excuses nothing. The user's own edits are theirs to make; this only stops agents.
Ported from SQL-Composer's hook of the same name.
"""

from __future__ import annotations

import re
from pathlib import Path

from drift_list import MAKES_A_COMMIT, git
from hook_io import cwd_of, deny, read_hook_input, text_field, tool_input_of

MAIN_BRANCH = "main"
# The export script run alone, as `python tools/export_main.py` with any path and arguments.
RUNS_THE_EXPORT = re.compile(
    r"""^\s*(python3?|py)(\.exe)?\s+["']?([^\s"';&|]*[/\\])?tools[/\\]export_main\.py["']?"""
    r"""(\s+[^;&|<>`$\n]*)?$"""
)
# Moving `main` by hand: update-ref, the way the export writes it; a forced, deleted or
# renamed branch; a forced checkout or switch; or fetching or pushing into it from this repo.
MAIN_REF = r"(refs/heads/)?main(?![\w./-])"
MOVES_MAIN = re.compile(
    r"\bgit\b[^;&|\n]*\b("
    rf"update-ref\s+(-d\s+|--no-deref\s+|-m\s+\S+\s+)*{MAIN_REF}"
    rf"|branch\s+(-f|--force|-M|-C|-D|-d|-m|--delete|--move)\s+{MAIN_REF}"
    rf"|branch\s+{MAIN_REF}\s+(-f|--force)"
    rf"|branch\s+(-m|-M|--move)\s+\S+\s+{MAIN_REF}"
    rf"|checkout\s+(-\S+\s+)*-B\s+{MAIN_REF}"
    rf"|switch\s+(-\S+\s+)*(-C|--force-create)\s+{MAIN_REF}"
    rf"|(fetch|push)\s+\.\s+\S*:{MAIN_REF}"
    r")"
)
FILE_TOOLS = frozenset({"Edit", "Write", "NotebookEdit"})
SWITCHES_TO_MAIN = re.compile(rf"\bgit\b[^;&|\n]*\b(checkout|switch)(\s+-\S+)*\s+{MAIN_REF}")


def branch_at(path: Path) -> str:
    """The branch checked out where `path` is, or "" outside a git checkout."""
    folder = path if path.is_dir() else path.parent
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    return git(folder, "rev-parse", "--abbrev-ref", "HEAD")


def edited_path(tool_input: dict[str, object], cwd: str) -> str:
    """The file an Edit, Write or NotebookEdit call names, or the session's folder if none."""
    for name in ("file_path", "notebook_path"):
        path = text_field(tool_input, name)
        if path:
            return path
    return cwd


def refusal(tool: str, tool_input: dict[str, object], cwd: str) -> str | None:
    """Why this call is refused, or None to let it through."""
    if tool in FILE_TOOLS:
        return edit_refusal(tool_input, cwd)
    return command_refusal(text_field(tool_input, "command"), cwd)


def edit_refusal(tool_input: dict[str, object], cwd: str) -> str | None:
    """Why an Edit, Write or NotebookEdit is refused, or None to let it through."""
    target = Path(edited_path(tool_input, cwd))
    if branch_at(target) == MAIN_BRANCH:
        return f"{target} is in a checkout of `main`, which only the export script writes."
    return None


def command_refusal(command: str, cwd: str) -> str | None:
    """Why a shell command is refused, or None to let it through."""
    if RUNS_THE_EXPORT.match(command):
        return None
    if MOVES_MAIN.search(command):
        return "`main` is only moved by the export script: run `python tools/export_main.py`."
    if not MAKES_A_COMMIT.search(command):
        return None
    if branch_at(Path(cwd)) == MAIN_BRANCH or SWITCHES_TO_MAIN.search(command):
        return "`main` is only committed to by the export script. Commit on `dev` instead."
    return None


def main() -> None:
    hook = read_hook_input()
    cwd = cwd_of(hook)
    why = refusal(text_field(hook, "tool_name"), tool_input_of(hook), cwd)
    if why:
        deny(why)


if __name__ == "__main__":
    main()
