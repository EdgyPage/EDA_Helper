"""PreToolUse hook: no Edit, Write or NotebookEdit that would leave network code in the repo.

The Toolbox reaches nothing at all, and the rest of the repo reaches only this computer
(AGENTS.md, "Offline"). This works out the file's text as the edit would leave it and judges it
with `tools/offline_policy.py`, the one reader of that policy:

- **Write:** the new content.
- **Edit:** the file on disk (empty if there is none) with `old_string` replaced by
  `new_string`, every one with `replace_all` and the first without, matched as Claude Code
  matches it (LF line ends, straight quotes matching curly ones). If Claude Code would find no
  `old_string`, it refuses the Edit itself; the hook still judges `new_string` on its own.
- **NotebookEdit:** the notebook on disk with the cell replaced, inserted or deleted; if the
  notebook or the cell can't be found, the new source alone, as a code cell.

It refuses with each finding as `file:line kind: code`, and the way through. It only reads
text: it never imports or runs the code it judges, and it reaches nothing.

**Which checkout and which policy.** The session's project is `$CLAUDE_PROJECT_DIR`, or this
hook's own checkout without it. A file in one of Claude Code's worktrees in it
(`.claude/worktrees/<name>/`) is judged at its own path there, and every file by the project's
own `tools/offline_policy.py`, never a worktree's copy, which an edit in that worktree could
have changed, or removed, to pass anything: an `ALLOWED` entry counts once the project holds
it. A file outside the project, or in a project without the policy, isn't the repo's and
passes; so does a file the policy doesn't read (another kind, or in `.scratch/` and the other
folders it skips outside the Toolbox).

**The policy is judged like any other file.** An edit to `tools/offline_policy.py` is read as
maintainer code, as `tools/` is, so its allowlist can be edited, and the names and strings it
holds to look for aren't refused.

**Code that doesn't parse** (the policy's "unreadable") could hide anything the policy can't
read, so in the Toolbox and user-copied code it is refused like any finding: an edit there must
leave the file whole. Elsewhere it passes, since tools and tests may pass through a broken state
mid-change.

**When the hook itself fails** (input that isn't a call, a file it can't read, a broken
policy), it fails closed for a file in the Toolbox or user-copied code (`STRICT_FOLDERS`) of a
kind the policy reads: those reach the user, so an edit there that can't be judged is refused,
and says why. Anywhere else it fails open, saying so on stderr with exit code 1, which Claude
Code shows the user without blocking: the policy itself lives in `tools/`, and a broken policy
must not refuse the edit that fixes it. Input that isn't a call names no file, so it fails open.
Ported from SQL-Composer's hook of the same name.
"""

from __future__ import annotations

import json
import os
import re
import sys
import textwrap
from pathlib import Path, PurePosixPath
from typing import NoReturn

from hook_io import (
    cwd_of,
    deny,
    first_findings,
    plain_line,
    read_hook_input,
    text_field,
    tool_input_of,
)

# The policy's strict folders and the kinds of file it reads, known here without it, for when
# it can't be loaded. A test holds them to `offline_policy.TOOLBOX`, `USER_COPIED` and
# `READ_FILES`.
STRICT_FOLDERS = ("eda_helper", "copilot")
USER_COPIED = ("copilot",)
READ_FILES = (".py", ".pyw", ".html", ".htm", ".js", ".mjs", ".ipynb")
WORKTREES = (".claude", "worktrees")

# Claude Code matches an Edit's straight quotes to curly ones in the file.
STRAIGHT_QUOTES = str.maketrans("\u2018\u2019\u201c\u201d", "''\"\"")

# Each finding goes into Claude's context as one plain line (see hook_io), and only so many.
LONGEST_LINE = 160
MOST_FINDINGS = 20

WAY_THROUGH = (
    "The Toolbox reaches nothing at all, and the repo's other code reaches nothing outside "
    "this computer except at the sites `tools/offline_policy.py`'s ALLOWED lists. If this "
    "site is reviewed and needed, it goes in ALLOWED with a reason, and only with the user's "
    "OK: ask them first."
)
NOTHING_ALLOWED = (
    "Users copy this folder's files into their own work, so nothing in it may reach the "
    "network, start a process or run code it builds, and `tools/offline_policy.py`'s ALLOWED "
    "doesn't apply here."
)


class CantJudge(Exception):
    """The hook can't work out or judge the file as the edit would leave it."""


def project_folder() -> Path:
    """The session's project: `$CLAUDE_PROJECT_DIR`, or this hook's own checkout."""
    named = os.environ.get("CLAUDE_PROJECT_DIR")
    if not named:
        return Path(__file__).resolve().parents[2]
    return Path(named).resolve()


def checkout_of(file: Path) -> Path | None:
    """The checkout `file` is judged in: one of Claude Code's worktrees in the session's
    project, or the project itself; None for a file outside the project."""
    project = project_folder()
    if project not in file.parents:
        return None
    parts = file.relative_to(project).parts
    if parts[:2] == WORKTREES and len(parts) > 3:
        return project.joinpath(*parts[:3])
    return project


def text_on_disk(file: Path) -> str:
    """The file's text, or "" if there is none, read as the policy reads a file. The hook
    reads it itself, not with `offline_policy.text_of`, since it must work out the edit even
    when the policy won't load."""
    try:
        return file.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""
    except OSError as error:
        raise CantJudge(f"it can't read {file.name} ({error})") from error


def edited(text: str, old: str, new: str, every: bool) -> str | None:
    """`text` with `old` replaced by `new`, as Claude Code's Edit replaces it, or None if Claude
    Code would find no `old` to replace: it reads the file with LF line ends, and matches
    straight quotes to curly ones."""
    text = text.replace("\r\n", "\n")
    if old not in text:
        start = text.translate(STRAIGHT_QUOTES).find(old.translate(STRAIGHT_QUOTES))
        if start == -1:
            return None
        old = text[start:start + len(old)]
    if every:
        return text.replace(old, new)
    return text.replace(old, new, 1)


def after_edit(tool_input: dict[str, object], file: Path) -> str:
    """The file as an Edit would leave it, or the new text alone when the old isn't found."""
    new = text_field(tool_input, "new_string")
    after = edited(text_on_disk(file), text_field(tool_input, "old_string"), new,
                   bool(tool_input.get("replace_all")))
    if after is None:
        return textwrap.dedent(new)
    return after


def after_notebook_edit(tool_input: dict[str, object], file: Path) -> str:
    """The notebook as the edit would leave it, or the new cell alone when the notebook or the
    cell can't be found."""
    source = text_field(tool_input, "new_source")
    kind = text_field(tool_input, "cell_type")
    if not kind:
        kind = "code"
    new_cell = {"cell_type": kind, "source": source}
    mode = text_field(tool_input, "edit_mode")
    try:
        notebook = json.loads(text_on_disk(file))
        cells = notebook["cells"]
        at = cell_index(cells, tool_input.get("cell_id"))
        if mode == "delete":
            del cells[at]
        elif mode == "insert":
            cells.insert(at + 1, new_cell)
        else:
            if not text_field(tool_input, "cell_type"):
                kind = cells[at]["cell_type"]
            cells[at] = {**cells[at], "source": source, "cell_type": kind}
    except (ValueError, LookupError, TypeError):
        return json.dumps({"cells": [new_cell]})
    return json.dumps(notebook)


def cell_index(cells: list[dict[str, object]], cell_id: object) -> int:
    """Where the cell is: by its id, or as `cell-N`; -1 for none given, so that an insert goes
    before the first."""
    if cell_id is None:
        return -1
    for at, cell in enumerate(cells):
        if cell.get("id") == cell_id:
            return at
    numbered = re.fullmatch(r"cell-(\d+)", str(cell_id))
    if numbered and int(numbered.group(1)) < len(cells):
        return int(numbered.group(1))
    raise KeyError(cell_id)


def text_after(tool: str, tool_input: dict[str, object], file: Path) -> str:
    """The file's text as the call would leave it."""
    if tool == "NotebookEdit":
        return after_notebook_edit(tool_input, file)
    if tool == "Edit":
        return after_edit(tool_input, file)
    return text_field(tool_input, "content")


def findings(tool: str, tool_input: dict[str, object], file: Path, root: Path) -> list[str]:
    """Each finding in the file as the edit would leave it, as `file:line kind: code`, judged
    by the project's own policy, whichever checkout `root` is."""
    sys.path.insert(0, str(project_folder() / "tools"))
    try:
        import offline_policy
    except Exception as error:
        raise CantJudge(f"its policy, tools/offline_policy.py, doesn't load ({error!r})") \
            from error
    if not offline_policy.is_read(root, file):
        return []
    relative = file.relative_to(root).as_posix()
    strict = offline_policy.scope_of(relative) != "maintainer"
    found = offline_policy.findings_in(text_after(tool, tool_input, file), relative)
    return [str(finding) for finding in found if strict or finding.kind != "unreadable"]


def why_refused(relative: PurePosixPath, found: list[str]) -> str:
    """The refusal: each finding as one plain line, and the way through."""
    shown = first_findings(found, MOST_FINDINGS, LONGEST_LINE)
    way = WAY_THROUGH
    if relative.parts[0].lower() in USER_COPIED:
        way = NOTHING_ALLOWED
    return (f"The offline hook refuses this edit: it would leave code in "
            f"{plain_line(str(relative), LONGEST_LINE)} that tools/offline_policy.py refuses.\n"
            + "\n".join(shown) + "\n" + way)


def is_strict(relative: PurePosixPath) -> bool:
    """A file in the Toolbox or user-copied code, of a kind the policy reads."""
    in_a_strict_folder = relative.parts[0].lower() in STRICT_FOLDERS
    return in_a_strict_folder and relative.name.lower().endswith(READ_FILES)


def let_through(why: str) -> NoReturn:
    """Let the edit through unjudged, saying why on stderr with exit code 1."""
    print(f"The offline hook let this edit through unjudged: {plain_line(why, LONGEST_LINE)}",
          file=sys.stderr)
    sys.exit(1)


def edited_file(hook: dict[str, object]) -> tuple[str, dict[str, object], Path]:
    """The tool, its input and the file it edits, from a hook's call; raises KeyError for
    input that names no file."""
    tool_input = tool_input_of(hook)
    named = text_field(tool_input, "file_path")
    if not named:
        named = text_field(tool_input, "notebook_path")
    if not named:
        raise KeyError("the call names no file_path or notebook_path")
    return text_field(hook, "tool_name"), tool_input, (Path(cwd_of(hook)) / named).resolve()


# What a hook's call that can't be read raises: input that isn't a call names no file.
NOT_A_CALL = (ValueError, KeyError, TypeError, AttributeError, OSError)


def refusal(hook: dict[str, object]) -> str | None:
    """Why this Edit, Write or NotebookEdit is refused, or None to let it through; an edit it
    can't judge outside the strict folders is let through with `let_through`."""
    try:
        tool, tool_input, file = edited_file(hook)
    except NOT_A_CALL as error:
        let_through(f"its input isn't a file tool's call ({error!r})")
    root = checkout_of(file)
    if root is None or not (project_folder() / "tools" / "offline_policy.py").is_file():
        return None
    relative = PurePosixPath(file.relative_to(root).as_posix())
    try:
        found = findings(tool, tool_input, file, root)
    except Exception as error:
        why = f"it couldn't judge the edit to {relative}: {error}"
        if is_strict(relative):
            return ("The offline hook refuses this edit, since "
                    f"{plain_line(why, LONGEST_LINE)}. "
                    "This folder reaches the user, so an edit the hook can't judge waits until "
                    "what stops it is fixed: the file, or tools/offline_policy.py.")
        let_through(why)
    if found:
        return why_refused(relative, found)
    return None


def main() -> None:
    try:
        hook = read_hook_input()
    except NOT_A_CALL as error:
        let_through(f"its input isn't a file tool's call ({error!r})")
    why = refusal(hook)
    if why:
        deny(why)


if __name__ == "__main__":
    main()
