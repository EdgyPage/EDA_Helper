"""Codex patch decisions use the same offline policy in linked and ordinary checkouts."""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

import pytest
from export_main import git

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))

import codex_hook  # noqa: E402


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
