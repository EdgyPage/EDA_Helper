"""Apply the shared repository checks to Codex PreToolUse calls."""

from __future__ import annotations

import re
import sys
from pathlib import Path, PurePosixPath

import drift_gate
import local_paths_hook
import offline_hook
import protect_main
from drift_list import git
from hook_io import cwd_of, deny, plain_line, read_hook_input, text_field, tool_input_of

FILE_HEADER = re.compile(r"\*\*\* (Add|Update|Delete) File: (.+)")


def updated_text(text: str, patch: list[str]) -> str:
    """Replay unambiguous context hunks without writing the file."""
    lines = text.removesuffix("\n").split("\n") if text else []
    cursor = 0
    if patch and patch[0][:1] in {" ", "+", "-"}:
        patch = ["@@", *patch]
    while patch:
        heading, *patch = patch
        if heading != "@@" and not heading.startswith("@@ "):
            raise ValueError("expected a hunk heading")
        if heading.startswith("@@ "):
            cursor = lines.index(heading[3:], cursor) + 1
        size = 0
        while size < len(patch) and patch[size][:1] in {" ", "+", "-"}:
            size += 1
        changes, patch = patch[:size], patch[size:]
        if not changes:
            raise ValueError("empty update hunk")
        before = [line[1:] for line in changes if not line.startswith("+")]
        after = [line[1:] for line in changes if not line.startswith("-")]
        if patch[:1] == ["*** End of File"]:
            patch = patch[1:]
            starts = [len(lines) - len(before)]
        elif before:
            starts = range(cursor, len(lines) - len(before) + 1)
        else:
            starts = [len(lines)]
        matches = [start for start in starts
                   if start >= cursor and lines[start:start + len(before)] == before]
        if len(matches) != 1:
            raise ValueError("use exact, unique context for the edit")
        start = matches[0]
        lines[start:start + len(before)] = after
        cursor = start + len(after)
    return "\n".join(lines) + ("\n" if lines else "")


def body_length(lines: list[str]) -> int:
    """Count the hunk lines before the next file header."""
    for index, line in enumerate(lines):
        if FILE_HEADER.fullmatch(line):
            return index
    return len(lines)


def patch_refusal(command: str, cwd: Path, project: Path) -> str | None:
    """Check patch paths and the post-edit text before Codex writes it."""
    lines = command.replace("\r\n", "\n").strip("\n").split("\n")
    if lines[:1] != ["*** Begin Patch"] or lines[-1:] != ["*** End Patch"]:
        return "Use the standard apply_patch envelope so the repository can check the edit."
    lines = lines[1:-1]
    seen: set[Path] = set()
    while lines:
        header, *lines = lines
        match = FILE_HEADER.fullmatch(header)
        if not match:
            return "The repository hook could not read a file header in the patch."
        action, name = match.groups()
        source = (cwd / name).resolve()
        target = source
        if action == "Update" and lines and lines[0].startswith("*** Move to: "):
            target = (cwd / lines[0].removeprefix("*** Move to: ")).resolve()
            lines = lines[1:]
        end = body_length(lines)
        body, lines = lines[:end], lines[end:]
        why = operation_refusal(action, source, target, project, body, seen)
        if why:
            return why
    return None


def operation_refusal(action: str, source: Path, target: Path, project: Path,
                      body: list[str], seen: set[Path]) -> str | None:
    """Protect both ends of a move and check the file where it will be written."""
    paths = {source, target}
    for path in paths:
        why = protect_main.edit_refusal({"file_path": str(path)}, str(project))
        if why:
            return why
    root = checkout_of(target, project)
    if root is None:
        if project in target.parents:
            return "Could not identify the Git checkout for the edit."
        return None
    if seen.intersection(paths):
        return "Use one patch operation per file so the repository can check the result."
    seen.update(paths)
    if action == "Delete":
        return None
    return file_refusal(action, source, target, root, body)


def checkout_of(file: Path, project: Path) -> Path | None:
    """Find the linked checkout owning a path, including a newly created folder."""
    folder = file.parent
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    common = git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not common or Path(common).resolve() != (project / ".git").resolve():
        return None
    return Path(git(folder, "rev-parse", "--show-toplevel")).resolve()


def file_refusal(action: str, source: Path, target: Path, root: Path,
                 body: list[str]) -> str | None:
    """Judge the final contents at the path where Codex will write them."""
    relative = PurePosixPath(target.relative_to(root).as_posix())
    if target.suffix.lower() not in offline_hook.READ_FILES:
        return None
    try:
        if action == "Add":
            if any(not line.startswith("+") for line in body):
                raise ValueError("expected added lines")
            content = "".join(line[1:] + "\n" for line in body)
        else:
            content = updated_text(offline_hook.text_on_disk(source), body)
    except (ValueError, OSError, offline_hook.CantJudge) as error:
        reason = f"Cannot replay the edit to {relative}: {error}"
        return plain_line(reason, offline_hook.LONGEST_LINE)
    try:
        found = offline_hook.findings("Write", {"content": content}, target, root)
    except Exception as error:
        reason = plain_line(f"{relative}: {error}", offline_hook.LONGEST_LINE)
        if offline_hook.is_strict(relative):
            return f"The offline hook could not check {reason}"
        print(f"The offline hook let this edit through unjudged: {reason}", file=sys.stderr)
        return None
    if found:
        return offline_hook.why_refused(relative, found)
    return None


def shell_refusal(tool_input: dict[str, object], cwd: str) -> str | None:
    """Run the same command gates Claude uses, with the Codex call's working directory."""
    command = text_field(tool_input, "command")
    why = protect_main.command_refusal(command, cwd)
    if why:
        return why
    why = local_paths_hook.refusal(tool_input, cwd)
    if why:
        return why
    return drift_gate.command_refusal(command, cwd)


def main() -> None:
    """Dispatch the event using Git to locate the checkout and its shared policy."""
    hook = read_hook_input()
    tool = text_field(hook, "tool_name")
    tool_input = tool_input_of(hook)
    cwd = Path(cwd_of(hook))
    if text_field(tool_input, "workdir"):
        cwd = (cwd / text_field(tool_input, "workdir")).resolve()
    if tool == "apply_patch":
        project = Path(__file__).resolve().parents[2]
        why = patch_refusal(text_field(tool_input, "command"), cwd, project)
    else:
        why = shell_refusal(tool_input, str(cwd))
    if why:
        deny(why)


if __name__ == "__main__":
    main()
