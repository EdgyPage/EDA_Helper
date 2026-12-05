"""The commit hook that refuses a commit holding a local path or a personal detail, checked
without running Claude Code or git: `git` is replaced by what it would print.

The hooks live in `.claude/hooks/` and import each other by name, so that folder goes on
`sys.path` here the way Claude Code's `python <script>` puts it there.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))

import local_paths_hook  # noqa: E402

NAMES = ("zorbax",)
COMMIT = 'git commit -m "x"'
# The address GitHub gives each account to commit with, in place of its own email.
NO_REPLY = "123+jo@users.noreply.github.com"


def repo_with(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, files: dict[str, str],
              staged: list[str], on_disk: Sequence[str] = (), email: str = NO_REPLY,
              pushed: Sequence[str] = ()) -> Path:
    """A folder holding `files`, and a `git` that says `staged` is in the index, `on_disk`
    is modified or untracked, `email` is who the next commit is by, and `pushed` are the
    author and committer emails of the commits a push would send."""
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")

    def fake_git(folder: Path, *args: str) -> str:
        assert Path(folder) == tmp_path
        if args[0] == "diff":
            return "\0".join(staged)
        if args[0] == "var":
            return f"Jo <{email}> 1700000000 +0000"
        if args[0] == "rev-parse":
            return "main"
        if args[0] == "log":
            return "\n".join(pushed)
        assert args[0] == "ls-files"
        return "\0".join(on_disk)

    monkeypatch.setattr(local_paths_hook, "git", fake_git)
    return tmp_path


def refusal(command: str, repo: Path) -> str | None:
    return local_paths_hook.refusal({"command": command}, str(repo), NAMES)


def test_a_commit_of_a_staged_file_with_a_local_path_is_refused(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "ok", "b.md": "x\nC:/Users/jo/x"},
                     staged=["a.md", "b.md"])
    why = refusal(COMMIT, repo)
    assert why and "b.md:2 user path" in why and "<user folder>" in why
    assert "a.md" not in why


def test_a_commit_with_no_findings_goes_through(monkeypatch: pytest.MonkeyPatch,
                                                 tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "ok"}, staged=["a.md"])
    assert refusal(COMMIT, repo) is None


def test_the_users_folder_name_and_an_email_refuse_a_commit_too(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "by zorbax", "b.md": "jo@corp.co"},
                     staged=["a.md", "b.md"])
    why = refusal(COMMIT, repo)
    assert why and "a.md:1 user's folder name" in why and "b.md:1 email" in why


def test_a_file_outside_the_index_is_not_read_without_an_add_or_all(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "C:/Users/jo/x"}, staged=[],
                     on_disk=["a.md"])
    assert refusal(COMMIT, repo) is None


@pytest.mark.parametrize("command", [
    "git commit -am x", "git commit -a -m x", "git commit --all -m x",
    "git add . && git commit -m x", "git add -A; git commit -m x",
    "git -C . stage a.md && git commit -m x",
])
def test_a_command_that_adds_on_the_way_reads_the_files_on_disk(
        command: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "C:/Users/jo/x"}, staged=[],
                     on_disk=["a.md"])
    why = refusal(command, repo)
    assert why is not None and "a.md:1 user path" in why


@pytest.mark.parametrize("command", [
    "git status", "git log --grep=commit", "git add a.md", "git merge dev", "ls",
    "git commit-tree HEAD^{tree}",
])
def test_a_command_that_makes_no_commit_is_not_judged(
        command: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "C:/Users/jo/x"}, staged=["a.md"])
    assert refusal(command, repo) is None


def test_a_file_that_names_the_patterns_or_is_not_text_passes(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"tests/repo/test_local_paths.py": "C:/Users/jo/x"},
                     staged=["tests/repo/test_local_paths.py", "b.bin"])
    (tmp_path / "b.bin").write_bytes(b"\xff\xfe C:/Users/jo/x")
    assert refusal(COMMIT, repo) is None


def test_a_file_staged_and_modified_is_read_once(monkeypatch: pytest.MonkeyPatch,
                                                 tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "C:/Users/jo/x"}, staged=["a.md"],
                     on_disk=["a.md"])
    why = refusal("git add a.md && git commit -m x", repo)
    assert why is not None and why.count("a.md:1") == 1


def test_a_deleted_file_is_skipped(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {}, staged=["gone.md"])
    assert refusal(COMMIT, repo) is None


def test_a_long_list_names_the_first_and_counts_the_rest(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    names = [f"f{number}.md" for number in range(20)]
    repo = repo_with(monkeypatch, tmp_path, dict.fromkeys(names, "C:/Users/jo/x"), staged=names)
    why = refusal(COMMIT, repo)
    assert why is not None and "and 8 more" in why


def test_the_hook_denies_a_commit_when_run_as_a_hook(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
        capsys: pytest.CaptureFixture[str]) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "C:/Users/jo/x"}, staged=["a.md"])
    call = {"tool_input": {"command": COMMIT}, "cwd": str(repo)}
    monkeypatch.setattr(local_paths_hook, "read_hook_input", lambda: call)
    monkeypatch.setattr(local_paths_hook.local_paths, "own_names", lambda: NAMES)
    local_paths_hook.main()
    decision = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "a.md:1 user path" in decision["permissionDecisionReason"]


def test_the_hook_is_registered_for_bash_and_powershell() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    entries = [entry for entry in settings["hooks"]["PreToolUse"]
               if any("local_paths_hook.py" in hook["command"] for hook in entry["hooks"])]
    assert [entry["matcher"] for entry in entries] == ["Bash|PowerShell"]


def test_a_commit_by_a_personal_email_is_refused(monkeypatch: pytest.MonkeyPatch,
                                                tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "ok"}, staged=["a.md"],
                     email="jo@corp.co")
    why = refusal(COMMIT, repo)
    assert why and "jo@corp.co" not in why and "users.noreply.github.com" in why
    assert "git config user.email" in why


def test_a_commit_by_the_no_reply_address_goes_through(monkeypatch: pytest.MonkeyPatch,
                                                      tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {"a.md": "ok"}, staged=["a.md"])
    assert refusal(COMMIT, repo) is None


def test_a_push_that_sends_a_commit_by_a_personal_email_is_refused(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {}, staged=[],
                     pushed=[NO_REPLY, NO_REPLY, "jo@corp.co", NO_REPLY])
    why = refusal("git push -u origin dev", repo)
    assert why and "1 commit" in why and "jo@corp.co" not in why


def test_a_push_of_commits_by_the_no_reply_address_goes_through(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = repo_with(monkeypatch, tmp_path, {}, staged=[], pushed=[NO_REPLY, NO_REPLY])
    assert refusal("git push origin dev", repo) is None
