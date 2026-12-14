"""Claude Code's one PreToolUse hook: it reads the call once and runs each check that applies to
its tool, in one Python process, so a call starts one process however many checks there are.

- **A shell call** (Bash, PowerShell): protect-main, local paths, the drift gate
  (`shell_refusal`, which Codex's `codex_hook.py` runs too, so each shell check is registered
  here for both clients).
- **A file tool's call** (Edit, Write, NotebookEdit): protect-main, then the offline check.

The first check that refuses gives the refusal, in its own words; the offline check's
let-through message (stderr, exit code 1) comes through as it is.
"""

from __future__ import annotations

import sys

import drift_gate
import local_paths_hook
import offline_hook
import protect_main
from hook_io import cwd_of, deny, read_hook_input, text_field, tool_input_of


def shell_refusal(tool_input: dict[str, object], cwd: str) -> str | None:
    """Why a shell command is refused, or None to let it through: the first refusal of the
    shell checks, run in `cwd`."""
    command = text_field(tool_input, "command")
    why = protect_main.command_refusal(command, cwd)
    if why:
        return why
    why = local_paths_hook.refusal(tool_input, cwd)
    if why:
        return why
    return drift_gate.command_refusal(command, cwd)


def edit_refusal(hook: dict[str, object]) -> str | None:
    """Why an Edit, Write or NotebookEdit is refused, or None to let it through."""
    why = protect_main.edit_refusal(tool_input_of(hook), cwd_of(hook))
    if why:
        return why
    return offline_hook.refusal(hook)


def main() -> None:
    try:
        hook = read_hook_input()
    except offline_hook.NOT_A_CALL as error:
        print(f"The hooks let this call through unchecked: its input isn't a call ({error!r})",
              file=sys.stderr)
        sys.exit(1)
    if text_field(hook, "tool_name") in protect_main.FILE_TOOLS:
        why = edit_refusal(hook)
    else:
        why = shell_refusal(tool_input_of(hook), cwd_of(hook))
    if why:
        deny(why)


if __name__ == "__main__":
    main()
