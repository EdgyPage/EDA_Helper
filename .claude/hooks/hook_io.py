"""What every hook shares with Claude Code: reading its call, refusing one, and printing text
into the session safely. Ported from SQL-Composer's hook of the same name."""

from __future__ import annotations

import json
import re
import sys

# Text a hook prints into the session goes as one plain line of bounded length: a file name or
# a line of code crafted with newlines, Unicode line breaks, direction marks or terminal codes
# can't read as an instruction.
UNPRINTABLE = re.compile("[\x00-\x1f\x7f-\x9f\u200e\u200f\u2028\u2029"
                         "\u202a-\u202e\u2066-\u2069]+")


def read_hook_input() -> dict[str, object]:
    """The hook's call, read as the bytes Claude Code sends: a piped stdin on Windows would
    otherwise be decoded in the local code page, not UTF-8. An empty call reads as {}."""
    sent = sys.stdin.buffer.read()
    if not sent:
        return {}
    return json.loads(sent)


def text_field(call: dict[str, object], name: str) -> str:
    """One text field of a hook's call or its tool input, or "" when it is missing."""
    value = call.get(name)
    if isinstance(value, str):
        return value
    return ""


def tool_input_of(hook: dict[str, object]) -> dict[str, object]:
    """The tool input of a hook's call, or {} when it has none."""
    tool_input = hook.get("tool_input")
    if isinstance(tool_input, dict):
        return tool_input
    return {}


def cwd_of(hook: dict[str, object]) -> str:
    """The folder a hook's call was made in, or "." when the call doesn't say."""
    cwd = text_field(hook, "cwd")
    if not cwd:
        return "."
    return cwd


def plain_line(text: str, longest: int) -> str:
    """`text` as one plain line of at most `longest` characters, cut short with "..."."""
    shown = UNPRINTABLE.sub(" ", text).strip()
    if len(shown) <= longest:
        return shown
    return shown[:longest] + "..."


def first_findings(found: list[str], most: int, longest: int) -> list[str]:
    """The first `most` findings a hook refuses on, each as one plain line of at most `longest`
    characters, then "... and N more" for the rest."""
    shown = [plain_line(finding, longest) for finding in found[:most]]
    if len(found) > most:
        shown.append(f"... and {len(found) - most} more")
    return shown


def deny(why: str) -> None:
    """Refuse the tool call a PreToolUse hook was given, saying why."""
    decision = {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": why,
    }
    print(json.dumps({"hookSpecificOutput": decision}))
