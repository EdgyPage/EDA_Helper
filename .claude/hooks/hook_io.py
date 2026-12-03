"""What every hook shares with Claude Code: reading its call, and refusing one. Ported from
SQL-Composer's hook of the same name."""

from __future__ import annotations

import json
import sys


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


def deny(why: str) -> None:
    """Refuse the tool call a PreToolUse hook was given, saying why."""
    decision = {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": why,
    }
    print(json.dumps({"hookSpecificOutput": decision}))
