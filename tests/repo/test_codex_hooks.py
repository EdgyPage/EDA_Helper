"""The hooks' one entry for each client: Claude Code's `dispatch.py` and Codex's `codex_hook.py`
route a call to each check that applies, and Codex patch decisions use the same offline policy
in linked and ordinary checkouts.

The dispatcher runs as Claude Code runs it: one Python process with the call on stdin,
`$CLAUDE_PROJECT_DIR` naming the session's project, and a deny printed on stdout. A test that
needs a checkout on `main` or `dev` makes one of its own.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

import pytest
from export_main import git, run_in_fresh_python

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))

import codex_hook  # noqa: E402

HOOKS = ROOT / ".claude" / "hooks"
NO_REPLY = "123+jo@users.noreply.github.com"
CLAUDE_TOOLS = ("Bash", "PowerShell", "Edit", "Write", "NotebookEdit")


def run_hook(script: str, call: dict[str, object], project: Path = ROOT
             ) -> tuple[str, str, int]:
    """The stdout, stderr and exit code of one hook process given `call`: the hook runs as its
    own script in a fresh Python, with the call's bytes on its stdin."""
    sent = json.dumps(call).encode("utf-8")
    code = ("import io, os, runpy, sys; "
            f"os.environ['CLAUDE_PROJECT_DIR'] = {str(project)!r}; "
            f"sys.stdin = io.TextIOWrapper(io.BytesIO({sent!r}), encoding='utf-8'); "
            f"sys.argv = [{str(HOOKS / script)!r}]; "
            f"runpy.run_path({str(HOOKS / script)!r}, run_name='__main__')")
    done = run_in_fresh_python(HOOKS, code)
    return done.stdout, done.stderr, done.returncode


def dispatched_refusal(tool: str, tool_input: dict[str, object], cwd: Path,
                       project: Path = ROOT) -> str | None:
    """The dispatcher's reason for a deny, or None when it lets the call through."""
    call = {"tool_name": tool, "tool_input": tool_input, "cwd": str(cwd)}
    out, err, code = run_hook("dispatch.py", call, project)
    assert code == 0, err
    if not out.strip():
        return None
    decision = json.loads(out)["hookSpecificOutput"]
    assert decision["hookEventName"] == "PreToolUse"
    assert decision["permissionDecision"] == "deny"
    return decision["permissionDecisionReason"]


def checkout_on(folder: Path, branch: str) -> Path:
    """A git checkout at `folder` with one commit on `main`, then `branch` checked out, its
    commits by the no-reply address."""
    folder.mkdir()
    git(folder, "init", "-qb", "main")
    git(folder, "config", "user.name", "test")
    git(folder, "config", "user.email", NO_REPLY)
    git(folder, "commit", "--allow-empty", "-qm", "base")
    if branch != "main":
        git(folder, "checkout", "-qb", branch)
    return folder


def registered_commands(tool: str) -> list[str]:
    """The commands `.claude/settings.json` registers as PreToolUse hooks for `tool`."""
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    return [hook["command"] for entry in settings["hooks"]["PreToolUse"]
            if re.fullmatch(entry["matcher"], tool) for hook in entry["hooks"]]


def test_claude_code_starts_one_hook_process_a_call() -> None:
    for tool in CLAUDE_TOOLS:
        commands = registered_commands(tool)
        assert len(commands) == 1, tool
        assert "dispatch.py" in commands[0]


def test_a_harmless_call_goes_through_the_dispatcher() -> None:
    assert dispatched_refusal("Bash", {"command": "git status"}, ROOT) is None
    assert dispatched_refusal("Write", {"file_path": str(ROOT / "eda_helper" / "new_x.py"),
                                        "content": "x = 1\n"}, ROOT) is None


def test_the_dispatcher_refuses_an_edit_in_a_checkout_of_main(tmp_path: Path) -> None:
    checkout = checkout_on(tmp_path / "r", "main")
    why = dispatched_refusal("Edit", {"file_path": str(checkout / "a.md"), "old_string": "a",
                                      "new_string": "b"}, checkout)
    assert why and "checkout of `main`" in why


def test_the_dispatcher_refuses_a_commit_on_main(tmp_path: Path) -> None:
    checkout = checkout_on(tmp_path / "r", "main")
    why = dispatched_refusal("PowerShell", {"command": 'git commit -m "x"'}, checkout)
    assert why and "only committed to by the export script" in why


def test_the_dispatcher_refuses_a_commit_holding_a_local_path(tmp_path: Path) -> None:
    checkout = checkout_on(tmp_path / "r", "dev")
    (checkout / "a.md").write_text("C:/" + "Users/jo/x\n", encoding="utf-8")
    git(checkout, "add", "a.md")
    why = dispatched_refusal("Bash", {"command": 'git commit -m "x"'}, checkout)
    assert why and "a.md:1 user path" in why


def test_the_dispatcher_refuses_a_push_while_a_drift_item_is_open(tmp_path: Path) -> None:
    checkout = checkout_on(tmp_path / "r", "dev")
    (checkout / ".scratch").mkdir()
    (checkout / ".scratch" / "drift.md").write_text("- [ ] D1 | abcdef1 | x\n",
                                                   encoding="utf-8")
    why = dispatched_refusal("Bash", {"command": "git push origin dev"}, checkout)
    assert why and "Drift items D1 are open" in why


def test_the_dispatcher_refuses_an_edit_adding_network_code() -> None:
    why = dispatched_refusal("Write", {"file_path": str(ROOT / "eda_helper" / "new_x.py"),
                                       "content": "import socket\n"}, ROOT)
    assert why and "network" in why


def test_the_dispatcher_keeps_the_offline_checks_let_through_message() -> None:
    call = {"tool_name": "Write", "tool_input": {"content": "x = 1\n"}, "cwd": str(ROOT)}
    out, err, code = run_hook("dispatch.py", call)
    assert (out, code) == ("", 1)
    assert "let this edit through unjudged" in err


def test_both_clients_route_a_shell_call_to_the_same_checks(tmp_path: Path) -> None:
    checkout = checkout_on(tmp_path / "r", "main")
    call = {"tool_name": "Bash", "tool_input": {"command": 'git commit -m "x"'},
            "cwd": str(checkout)}
    claude, _, _ = run_hook("dispatch.py", call)
    codex, _, _ = run_hook("codex_hook.py", call)
    assert claude.strip() and claude == codex


def test_registered_roles_point_to_shared_briefs() -> None:
    for file in (ROOT / ".codex/agents").glob("*.toml"):
        role = tomllib.loads(file.read_text(encoding="utf-8"))
        assert role["name"] == file.stem
        brief = role["developer_instructions"].split()[1]
        assert (ROOT / brief).is_file()
    settings = json.loads((ROOT / ".codex/hooks.json").read_text(encoding="utf-8"))
    assert settings["hooks"]["PreToolUse"]


@pytest.mark.parametrize("location", ["external", ".claude/worktrees/inside"])
def test_patch_checks_the_owning_worktree(tmp_path_factory: pytest.TempPathFactory,
                                          location: str) -> None:
    # Keep Git's nested worktree metadata within the Windows path limit on xdist workers.
    tmp_path = tmp_path_factory.mktemp("wt")
    project = tmp_path / "r"
    project.mkdir()
    git(project, "init", "-qb", "dev")
    git(project, "-c", "user.name=test", "-c", "user.email=test",
        "commit", "--allow-empty", "-qm", "base")
    linked = tmp_path / location if location == "external" else project / location
    git(project, "worktree", "add", "-qb", "ticket", str(linked))
    target = linked / "eda_helper" / "example.py"
    target.parent.mkdir()
    target.write_text("x = 1\n", encoding="utf-8")
    patch = f"*** Begin Patch\n*** Update File: {target}\n-x = 1\n+import socket\n*** End Patch"
    why = codex_hook.patch_refusal(patch, project, project)
    assert why and "network" in why
    assert codex_hook.patch_refusal(patch.replace("import socket", "x = 2"),
                                    project, project) is None
    git(linked, "branch", "-m", "main")
    why = codex_hook.patch_refusal(patch, project, project)
    assert why and "main" in why
