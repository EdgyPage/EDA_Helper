"""The export to `main`, `tools/export_main.py`: main's tree, built from a dev commit, checked,
and committed to `main` locally, never pushed.

Each test builds its own synthetic dev tree, or a git repo holding one, in a temporary folder,
so none depends on what the repo's `eda_helper/` holds.
"""

from __future__ import annotations

import datetime
import json
import os
from pathlib import Path

import pytest

import copilot_eval
import export_main
import toolbox_registry

WHEN = datetime.datetime(2026, 12, 3, 14, 5)
COMMIT = "0123456789abcdef0123456789abcdef01234567"
# A near-empty Toolbox, as dev holds it.
TOOLBOX = {
    "__init__.py": '"""A synthetic Toolbox."""\n\nANSWER = 42\n',
    "version.txt": "EDA Helper 0.1.0\n",
}
DEV_FILES = {
    "docs/main-readme.md": "# EDA Helper\n\nThis is <!-- VERSION -->.\n",
    "CHANGES.md": "# Changes\n\n## 0.1.0\n\n- The first export.\n",
    "LICENSE": "MIT No Attribution\n\nPermission is hereby granted.\n",
    "requirements.txt": "# Pins.\nnumpy==2.1.3\n",
    ".github/workflows/nightly.yml": ("# The nightly run.\nname: nightly\n\n"
                                      "permissions:\n  contents: read\n"),
    ".github/workflows/dev.yml": "# The push's run.\nname: dev\n",
    ".scratch/drift.md": "# Drift\n\n## Items\n\n## Reviewed commits\n",
    "tools/a_dev_tool.py": "x = 1\n",
    "tests/test_something.py": "def test_x() -> None:\n    pass\n",
}


def write_files(folder: Path, files: dict[str, str]) -> None:
    """Write each of `files`, a path under `folder` with its text."""
    for path, text in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding="utf-8", newline="\n")


@pytest.fixture
def registered(monkeypatch: pytest.MonkeyPatch) -> None:
    """The registry lists the synthetic Toolbox's files."""
    monkeypatch.setattr(toolbox_registry, "FILES", tuple(TOOLBOX))


@pytest.fixture
def dev(tmp_path: Path, registered: None) -> Path:
    """A synthetic dev tree: the Toolbox, the README template, the root files, and files of
    dev's own that main never ships."""
    folder = tmp_path / "dev"
    write_files(folder, {f"eda_helper/{name}": text for name, text in TOOLBOX.items()})
    write_files(folder, DEV_FILES)
    return folder


def files_in(folder: Path) -> list[str]:
    """Every file under `folder`, as sorted paths from it."""
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*")
                  if path.is_file())


def test_main_s_tree_holds_the_allowlist_and_nothing_else(dev: Path, tmp_path: Path) -> None:
    built = export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    assert built == "EDA Helper 0.1.0, exported 2026-12-03 14:05"
    assert files_in(tmp_path / "main") == [
        ".github/README.md", ".github/workflows/nightly.yml", "CHANGES.md", "LICENSE",
        "eda_helper/__init__.py", "eda_helper/version.txt", "requirements.txt"]


def test_version_txt_says_which_version_and_when_and_from_which_dev_commit(
        dev: Path, tmp_path: Path) -> None:
    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    assert (tmp_path / "main/eda_helper/version.txt").read_text(encoding="utf-8") == (
        "EDA Helper 0.1.0\n"
        "exported 2026-12-03 14:05 from dev commit 0123456789abcdef0123456789abcdef01234567\n")


def test_the_readme_is_the_template_with_the_version_put_in(dev: Path, tmp_path: Path) -> None:
    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    lines = (tmp_path / "main/.github/README.md").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("<!-- EDA Helper 0.1.0, exported 2026-12-03 14:05")
    assert lines[1:] == ["# EDA Helper", "", "This is EDA Helper 0.1.0."]


@pytest.mark.parametrize("path", ["eda_helper/__init__.py", "CHANGES.md", "LICENSE",
                                  "requirements.txt", ".github/workflows/nightly.yml"])
def test_every_other_file_is_dev_s_word_for_word(dev: Path, tmp_path: Path, path: str) -> None:
    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    assert (tmp_path / "main" / path).read_bytes() == (dev / path).read_bytes()


def test_a_file_dev_wrote_with_crlf_ships_with_lf(dev: Path, tmp_path: Path) -> None:
    (dev / "CHANGES.md").write_bytes(b"# Changes\r\n\r\n- One.\r\n")

    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    assert (tmp_path / "main/CHANGES.md").read_bytes() == b"# Changes\n\n- One.\n"


def test_the_copilot_files_ship_at_dev_s_paths_once_dev_has_them(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"copilot/00-start-here.md": "# Start here\n",
                      "copilot/examples/cleaning.py": "x = 1\n"})

    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    assert [path for path in files_in(tmp_path / "main") if path.startswith("copilot/")] == [
        "copilot/00-start-here.md", "copilot/examples/cleaning.py"]
    assert (tmp_path / "main/copilot/examples/cleaning.py").read_text(encoding="utf-8") == (
        "x = 1\n")


def test_main_ships_dev_s_nightly_workflow_byte_for_byte_and_its_tree_checks_pass_on_it(
        dev: Path, tmp_path: Path) -> None:
    """GitHub runs a schedule only from the default branch, main: main ships dev's own
    nightly.yml, the one source, and main's tree checks read it like every shipped file."""
    path = ".github/workflows/nightly.yml"
    (dev / path).write_bytes((export_main.ROOT / path).read_bytes())

    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    # As git holds it: a Windows checkout may write the file with CRLF line endings.
    held = (export_main.ROOT / path).read_bytes().replace(b"\r\n", b"\n")
    assert (tmp_path / "main" / path).read_bytes() == held
    assert ".github/workflows/dev.yml" not in files_in(tmp_path / "main")


def refusal_of(dev: Path, into: Path) -> str:
    """The message of the build's refusal of `dev`."""
    with pytest.raises(export_main.ExportRefused) as refused:
        export_main.build(dev, into, WHEN, COMMIT)
    return str(refused.value)


def test_a_folder_that_isn_t_empty_is_refused(dev: Path, tmp_path: Path) -> None:
    write_files(tmp_path / "main", {"left.txt": "left over\n"})

    assert "isn't empty" in refusal_of(dev, tmp_path / "main")


def test_a_commit_without_the_toolbox_is_refused(dev: Path, tmp_path: Path) -> None:
    for name in TOOLBOX:
        (dev / "eda_helper" / name).unlink()
    (dev / "eda_helper").rmdir()

    assert "doesn't have eda_helper/" in refusal_of(dev, tmp_path / "main")


@pytest.mark.parametrize("text", ["0.1.0\n", "EDA Helper 0.1\n", "EDA Helper 0.1.0\nmore\n",
                                  "EDA Helper 0.1.0\nexported 2026-12-03 14:05\n"])
def test_a_version_file_that_isn_t_one_line_naming_the_version_is_refused(
        dev: Path, tmp_path: Path, text: str) -> None:
    write_files(dev, {"eda_helper/version.txt": text})

    assert 'such as "EDA Helper 0.1.0"' in refusal_of(dev, tmp_path / "main")


def test_a_folder_inside_the_toolbox_the_registry_doesn_t_list_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/inner/x.py": "x = 1\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert "eda_helper/inner/x.py" in message
    assert "doesn't list" in message


def test_a_registered_folder_inside_the_toolbox_ships_whole(
        dev: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inner = {"inner/__init__.py": '"""Inside."""\n', "inner/x.py": "X = 1\n"}
    monkeypatch.setattr(toolbox_registry, "FILES", (*TOOLBOX, *inner))
    write_files(dev, {f"eda_helper/{name}": text for name, text in inner.items()})

    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    for name, text in inner.items():
        assert (tmp_path / "main/eda_helper" / name).read_text(encoding="utf-8") == text


def test_a_toolbox_file_the_registry_doesn_t_list_is_refused(dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/stray.py": "x = 1\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert "eda_helper/stray.py" in message
    assert "doesn't list" in message


def test_a_file_the_registry_lists_but_the_toolbox_lacks_is_refused(
        dev: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(toolbox_registry, "FILES", (*TOOLBOX, "guide.html"))

    message = refusal_of(dev, tmp_path / "main")
    assert "eda_helper/guide.html" in message
    assert "doesn't have" in message


@pytest.mark.parametrize("path", ["CHANGES.md", "LICENSE", "requirements.txt",
                                  "docs/main-readme.md", ".github/workflows/nightly.yml"])
def test_a_commit_without_a_file_main_ships_is_refused(
        dev: Path, tmp_path: Path, path: str) -> None:
    (dev / path).unlink()

    assert f"doesn't have {path}" in refusal_of(dev, tmp_path / "main")


@pytest.mark.parametrize("template", ["# EDA Helper\n", "<!-- VERSION --> <!-- VERSION -->\n"])
def test_a_readme_template_without_its_marker_exactly_once_is_refused(
        dev: Path, tmp_path: Path, template: str) -> None:
    write_files(dev, {"docs/main-readme.md": template})

    assert "<!-- VERSION -->` exactly once" in refusal_of(dev, tmp_path / "main")


def test_a_file_that_isn_t_utf_8_is_refused(dev: Path, tmp_path: Path) -> None:
    (dev / "CHANGES.md").write_bytes(b"caf\xe9\n")

    assert "CHANGES.md isn't UTF-8" in refusal_of(dev, tmp_path / "main")


# A user's own folder, put together here so that this file holds none.
A_USER_PATH = "/".join(["", "home", "jo", "data.csv"])
ZERO_WIDTH = "\u200b"


def test_a_local_path_in_a_file_main_ships_is_refused(dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"CHANGES.md": f"# Changes\n\nRead {A_USER_PATH}.\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert "CHANGES.md:3 user path" in message


def test_a_local_path_in_the_nightly_workflow_main_ships_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {".github/workflows/nightly.yml": f"# Reads {A_USER_PATH}.\nname: x\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert ".github/workflows/nightly.yml:1 user path" in message


def test_a_local_path_in_a_file_main_doesn_t_ship_is_left_to_dev(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"tools/a_dev_tool.py": f"x = {A_USER_PATH!r}\n"})

    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)


def test_a_toolbox_file_that_could_reach_the_network_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/__init__.py": "import socket\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert "could reach the network" in message
    assert "eda_helper/__init__.py:1 network" in message


def test_a_copilot_file_that_could_reach_the_network_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"copilot/examples/fetch.py": "import urllib.request\n"})

    assert "copilot/examples/fetch.py:1 network" in refusal_of(dev, tmp_path / "main")


def test_a_readme_that_embeds_a_picture_from_outside_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"docs/main-readme.md":
                      "# <!-- VERSION -->\n\n![logo](https://example.com/logo.png)\n"})

    assert ".github/README.md:4 page reference" in refusal_of(dev, tmp_path / "main")


def test_hidden_text_in_a_file_main_ships_is_refused(dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"copilot/00-start-here.md": f"# Start{ZERO_WIDTH} here\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert "code audit" in message
    assert "copilot/00-start-here.md:1 hidden text" in message


def test_a_toolbox_import_the_registry_doesn_t_allow_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/__init__.py": "import sqlglot\n"})

    assert "__init__.py imports sqlglot" in refusal_of(dev, tmp_path / "main")


def test_a_toolbox_that_stops_on_import_is_refused(dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/__init__.py": "raise ValueError('a stop on import')\n"})

    message = refusal_of(dev, tmp_path / "main")
    assert "doesn't import in main's tree" in message
    assert "ValueError: a stop on import" in message


def test_a_toolbox_that_imports_only_beside_main_s_other_files_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/__init__.py":
                      "from pathlib import Path\n\n"
                      "LICENSE = (Path(__file__).parent.parent / 'LICENSE').read_text()\n"})

    assert "doesn't import copied on its own" in refusal_of(dev, tmp_path / "main")


def test_a_toolbox_without_its_init_file_is_refused(
        dev: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (dev / "eda_helper/__init__.py").unlink()
    monkeypatch.setattr(toolbox_registry, "FILES", ("version.txt",))

    assert "eda_helper/__init__.py" in refusal_of(dev, tmp_path / "main")


def test_the_built_toolbox_imports_and_leaves_no_cache_behind(
        dev: Path, tmp_path: Path) -> None:
    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)

    assert not list((tmp_path / "main").rglob("__pycache__"))


def test_the_files_main_ships_are_read_from_dev_s_paths(dev: Path) -> None:
    write_files(dev, {"copilot/00-start-here.md": "# Start here\n"})

    assert export_main.shipped_sources(dev) == [
        "eda_helper/__init__.py", "eda_helper/version.txt", "copilot/00-start-here.md",
        "CHANGES.md", "LICENSE", "requirements.txt", "docs/main-readme.md",
        ".github/workflows/nightly.yml"]


@pytest.mark.parametrize(("text", "found"), [
    ("Runs on the work computer.", "work computer"),
    ("Fits the work\n    computer's memory.", "work computer"),
    ("Two work-computers.", "work-computers"),
    ("Decided in ticket 19.", "ticket"),
    ("Written by build ticket 23.", "ticket"),
    ("As the Tickets say.", "Tickets"),
    ("The wayfinder's map.", "wayfinder"),
    ("From the whiteboard.", "whiteboard"),
    ("Reading R1 of the build\nmap.", "build map"),
    ("The user's answer (Q3).", "Q3"),
    ("Settled in Q57-Q60.", "Q57"),
    ("As Q120.", "Q120"),
    ("Research v1-26 measured it.", "v1"),
    ("The table (ADR 0001).", "ADR"),
    ("A Report over 10 MB warns (gap G9).", "gap G9"),
])
def test_a_planning_reference_is_found_on_its_line(text: str, found: str) -> None:
    assert export_main.planning_references(f"# A file\n{text}\n", "CHANGES.md") == [
        f'CHANGES.md:2 "{found}"']


@pytest.mark.parametrize("text", [
    'study = eh.new_study("q3-review")', "studies/Q3-review/raw", "Read sales-Q3.csv.",
    "The skewness G1 with bias=False.", "IQ3 and FAQ12 aren't ids.", "a v10 of it",
    "a computer at work", "the build's map of names", "Worker computes it."])
def test_a_name_that_only_looks_like_a_planning_reference_is_left(text: str) -> None:
    assert export_main.planning_references(text, "CHANGES.md") == []


def test_a_planning_reference_in_a_file_main_ships_is_refused(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"eda_helper/__init__.py":
                      '"""A synthetic Toolbox, for the work computer (Q57)."""\n'})

    message = refusal_of(dev, tmp_path / "main")
    assert 'eda_helper/__init__.py:1 "work computer"' in message
    assert 'eda_helper/__init__.py:1 "Q57"' in message


def test_a_planning_reference_in_a_file_main_doesn_t_ship_is_left_to_dev(
        dev: Path, tmp_path: Path) -> None:
    write_files(dev, {"tools/a_dev_tool.py": "# Written by ticket 63 (Q57).\nx = 1\n"})

    export_main.build(dev, tmp_path / "main", WHEN, COMMIT)


def test_anything_outside_the_allowlist_is_named(monkeypatch: pytest.MonkeyPatch
                                                 ) -> None:
    monkeypatch.setattr(toolbox_registry, "FILES", (*TOOLBOX, "run_log/x.py"))
    paths = [".github/README.md", "CHANGES.md", "LICENSE", "requirements.txt",
             "eda_helper/__init__.py", "copilot/00-start-here.md", "copilot/examples/a.py",
             "eda_helper/run_log/x.py", "eda_helper/inner/x.py", "tools/export_main.py",
             ".scratch/drift.md", "README.md", ".github/workflows/nightly.yml",
             ".github/workflows/dev.yml"]

    assert export_main.outside_allowlist(paths) == [
        "eda_helper/inner/x.py", "tools/export_main.py", ".scratch/drift.md", "README.md",
        ".github/workflows/dev.yml"]


# --- Committing to main ---------------------------------------------------------------------


# When the fixtures' commits are made, unless a test dates one: a fixed time, so a CI run the
# record stamps LATER starts after each of them however long the tests take.
COMMITTED = "2026-01-01T00:00:00Z"


def commit_all(repo: Path, message: str, date: str = COMMITTED) -> str:
    """Commit everything in `repo`'s checkout, authored and committed at `date`, and return
    the commit's hash."""
    export_main.git(repo, "add", "--all")
    environment = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    export_main.git(repo, "commit", "--quiet", "-m", message, environment=environment)
    return export_main.git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(dev: Path) -> Path:
    """A git repo whose `dev` branch holds the synthetic dev tree, and whose `main` holds an
    earlier commit, with a passing CI record for dev's commit."""
    export_main.git(dev, "init", "--quiet", "--initial-branch=dev")
    export_main.git(dev, "config", "user.name", "Test")
    export_main.git(dev, "config", "user.email", "test@example.com")
    write_files(dev, {"README.md": "# dev\n"})
    commit_all(dev, "the first commit")
    export_main.git(dev, "branch", "main")
    write_files(dev, {"tools/another_dev_tool.py": "y = 2\n"})
    commit_all(dev, "the commit to export")
    # The record is git-ignored in the repo, as here.
    (dev / ".git" / "info").mkdir(parents=True, exist_ok=True)
    with (dev / ".git" / "info" / "exclude").open("a", encoding="utf-8") as exclude:
        exclude.write(f"\n{export_main.CI_RECORD}\n")
    record_passing_ci(dev)
    return dev


def main_ref(repo: Path) -> str:
    """The commit `main` points at, or "" if there is none."""
    return export_main.git(repo, "for-each-ref", "--format=%(objectname)", "refs/heads/main")


def tree_of(repo: Path, commit: str) -> list[str]:
    """Every file `commit` holds, as sorted paths."""
    return export_main.git(repo, "ls-tree", "-r", "--name-only", commit).splitlines()


def test_the_export_commits_main_s_tree_on_top_of_main(repo: Path) -> None:
    old_main = main_ref(repo)
    dev_commit = export_main.git(repo, "rev-parse", "dev")

    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit
    assert export_main.git(repo, "rev-parse", f"{commit}^") == old_main
    assert tree_of(repo, commit) == [
        ".github/README.md", ".github/workflows/nightly.yml", "CHANGES.md", "LICENSE",
        "eda_helper/__init__.py", "eda_helper/version.txt", "requirements.txt"]
    version = export_main.git(repo, "show", f"{commit}:eda_helper/version.txt")
    assert version.splitlines()[1] == f"exported 2026-12-03 14:05 from dev commit {dev_commit}"
    message = export_main.git(repo, "log", "-1", "--format=%B", commit)
    assert message.startswith("EDA Helper 0.1.0, exported 2026-12-03 14:05\n")
    assert dev_commit in message


def test_the_export_leaves_the_checkout_on_dev_as_it_was(repo: Path) -> None:
    head = export_main.git(repo, "rev-parse", "HEAD")

    export_main.export(repo, WHEN)

    assert export_main.git(repo, "symbolic-ref", "HEAD") == "refs/heads/dev"
    assert export_main.git(repo, "rev-parse", "HEAD") == head
    assert export_main.git(repo, "status", "--porcelain") == ""


def test_the_first_export_starts_main(repo: Path) -> None:
    export_main.git(repo, "branch", "--delete", "--force", "main")

    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit
    assert export_main.git(repo, "rev-list", "--count", commit) == "1"


def test_the_export_ships_what_dev_committed_not_what_the_checkout_holds(repo: Path) -> None:
    write_files(repo, {"CHANGES.md": "# Changes, not committed\n",
                       "eda_helper/stray.py": "x = 1\n"})

    commit = export_main.export(repo, WHEN)

    assert export_main.git(repo, "show", f"{commit}:CHANGES.md") == (
        DEV_FILES["CHANGES.md"].strip())
    assert "eda_helper/stray.py" not in tree_of(repo, commit)


def test_the_export_takes_dev_while_another_branch_is_checked_out(repo: Path) -> None:
    export_main.git(repo, "switch", "--quiet", "--create", "elsewhere")
    write_files(repo, {"CHANGES.md": "# Changes on another branch\n"})
    commit_all(repo, "another branch")

    commit = export_main.export(repo, WHEN)

    assert export_main.git(repo, "show", f"{commit}:CHANGES.md") == (
        DEV_FILES["CHANGES.md"].strip())


def test_the_export_refuses_while_a_drift_item_is_open(repo: Path) -> None:
    write_files(repo, {".scratch/drift.md": "# Drift\n\n## Items\n\n"
                       "- [ ] D1 | 1a2b3c4 | glossary | a word drifted\n"})
    commit_all(repo, "a drift item")
    old_main = main_ref(repo)

    with pytest.raises(export_main.ExportRefused, match="D1"):
        export_main.export(repo, WHEN)
    assert main_ref(repo) == old_main


def test_only_open_items_under_the_items_heading_count() -> None:
    text = ("# Drift\n\n    - [ ] D3 | 1a2b3c4 | glossary | the format's example\n\n"
            "## Items\n\n- [x] D1 | 1a2b3c4 | version | closed - closed by 9f8e7d6\n"
            "- [ ] D2 | 1a2b3c4 | docs | still open\n\n"
            "## Reviewed commits\n\n- [ ] D4 | not an item\n")

    assert export_main.open_drift_items(text) == ["D2"]


def test_a_drift_list_without_its_items_heading_is_refused() -> None:
    with pytest.raises(export_main.ExportRefused, match="## Items"):
        export_main.open_drift_items("# Drift\n\n- [ ] D1 | 1a2b3c4 | x | y\n")


# --- The CI record --------------------------------------------------------------------------

# A time after every commit a test makes now, and one before all of them.
# A run started after the fixtures' commits, COMMITTED.
LATER = "2026-01-02T00:00:00Z"
LONG_AGO = "2000-01-01T00:00:00Z"
NIGHTLY_SHA = "fedcba9876543210fedcba9876543210fedcba98"


def ci_run(workflow: str, event: str, sha: str, conclusion: str, at: str) -> dict[str, str]:
    """One run as `gh run list --json` lists it."""
    return {"workflowName": workflow, "event": event, "headSha": sha, "status": "completed",
            "conclusion": conclusion, "createdAt": at}


def write_ci_record(repo: Path, runs: list[dict[str, str]]) -> None:
    """Write the CI record the maintainer's `gh run list` command writes, in the checkout."""
    (repo / export_main.CI_RECORD).write_text(json.dumps(runs, indent=2), encoding="utf-8")


def record_passing_ci(repo: Path, *, push_sha: str | None = None, push: str = "success",
                      nightly: str = "success", nightly_at: str = LATER) -> None:
    """A record of one push run, for dev's commit unless `push_sha` names another, and one
    nightly run."""
    sha = push_sha or export_main.git(repo, "rev-parse", "dev")
    write_ci_record(repo, [ci_run("dev", "push", sha, push, LATER),
                           ci_run("nightly", "schedule", NIGHTLY_SHA, nightly, nightly_at)])


def commit_dated(repo: Path, files: dict[str, str], message: str, date: str) -> str:
    """Write `files` and commit them on the checked-out branch, authored and committed at
    `date`; return the commit's hash."""
    write_files(repo, files)
    return commit_all(repo, message, date)


def ci_refusal(repo: Path) -> str:
    """Why the export refuses `repo`, having checked main didn't move."""
    old_main = main_ref(repo)
    with pytest.raises(export_main.ExportRefused) as refused:
        export_main.export(repo, WHEN)
    assert main_ref(repo) == old_main
    return str(refused.value)


def test_the_command_that_writes_the_record_is_in_the_export_s_docstring() -> None:
    assert "gh run list" in export_main.CI_RECORD_COMMAND
    assert export_main.CI_RECORD in export_main.CI_RECORD_COMMAND
    assert export_main.CI_RECORD_COMMAND in export_main.__doc__


def test_the_ci_record_is_git_ignored() -> None:
    # `git check-ignore` exits 1, which refuses, for a path git doesn't ignore.
    export_main.git(export_main.ROOT, "check-ignore", "--quiet", "--no-index",
                    export_main.CI_RECORD)


def test_the_export_goes_on_a_good_record(repo: Path) -> None:
    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit


def test_the_export_refuses_without_a_record_and_says_the_command(repo: Path) -> None:
    (repo / export_main.CI_RECORD).unlink()

    refusal = ci_refusal(repo)

    assert export_main.CI_RECORD_COMMAND in refusal


def test_the_export_refuses_a_failed_push_run(repo: Path) -> None:
    record_passing_ci(repo, push="failure")

    assert export_main.CI_RECORD_COMMAND in ci_refusal(repo)


def test_the_export_refuses_a_push_run_still_going(repo: Path) -> None:
    sha = export_main.git(repo, "rev-parse", "dev")
    run = ci_run("dev", "push", sha, "", LATER) | {"status": "in_progress"}
    write_ci_record(repo, [run, ci_run("nightly", "schedule", NIGHTLY_SHA, "success", LATER)])

    ci_refusal(repo)


def test_the_export_refuses_a_failed_nightly_run(repo: Path) -> None:
    record_passing_ci(repo, nightly="failure")

    ci_refusal(repo)


def test_the_export_refuses_a_record_with_no_nightly_run(repo: Path) -> None:
    sha = export_main.git(repo, "rev-parse", "dev")
    write_ci_record(repo, [ci_run("dev", "push", sha, "success", LATER)])

    assert "nightly" in ci_refusal(repo)


def move_main_to_a_commit_without_the_nightly_workflow(repo: Path) -> None:
    """Point `main` at a commit whose tree holds no nightly workflow, as before the first
    export put it there; the checkout stays on dev."""
    export_main.git(repo, "checkout", "--quiet", "-b", "old-main", "main")
    export_main.git(repo, "rm", "--quiet", export_main.NIGHTLY_WORKFLOW)
    commit_all(repo, "main without the nightly workflow")
    export_main.git(repo, "checkout", "--quiet", "dev")
    export_main.git(repo, "branch", "--force", "main", "old-main")


def test_a_main_without_the_nightly_workflow_waives_the_nightly_run_and_says_so(
        repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    move_main_to_a_commit_without_the_nightly_workflow(repo)
    sha = export_main.git(repo, "rev-parse", "dev")
    write_ci_record(repo, [ci_run("dev", "push", sha, "success", LATER)])

    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit
    said = capsys.readouterr().out
    assert said.count("\n") == 1
    assert "waived" in said
    assert "main holds no nightly workflow yet" in said
    assert "next export needs a passing nightly" in said


def test_the_first_export_waives_the_nightly_run(repo: Path) -> None:
    export_main.git(repo, "branch", "--delete", "--force", "main")
    sha = export_main.git(repo, "rev-parse", "dev")
    write_ci_record(repo, [ci_run("dev", "push", sha, "success", LATER)])

    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit


def test_a_main_without_the_nightly_workflow_still_needs_the_push_run(repo: Path) -> None:
    move_main_to_a_commit_without_the_nightly_workflow(repo)
    write_ci_record(repo, [ci_run("nightly", "schedule", NIGHTLY_SHA, "success", LATER)])

    assert "push run" in ci_refusal(repo)


def test_the_export_reads_the_latest_nightly_run(repo: Path) -> None:
    sha = export_main.git(repo, "rev-parse", "dev")
    later_still = "2999-01-01T00:00:00Z"
    write_ci_record(repo, [ci_run("dev", "push", sha, "success", LATER),
                           ci_run("nightly", "schedule", NIGHTLY_SHA, "failure", later_still),
                           ci_run("nightly", "schedule", NIGHTLY_SHA, "success", LATER)])

    ci_refusal(repo)


def test_the_export_refuses_a_nightly_run_older_than_the_last_toolbox_change(
        repo: Path) -> None:
    record_passing_ci(repo, nightly_at=LONG_AGO)

    ci_refusal(repo)


def test_a_nightly_run_need_be_no_newer_than_the_last_toolbox_change(repo: Path) -> None:
    commit_dated(repo, {"eda_helper/__init__.py": "ANSWER = 43\n"}, "a Toolbox change",
                 "2090-01-01T00:00:00Z")
    commit_dated(repo, {"tools/a_dev_tool.py": "x = 2\n"}, "a dev tool's change",
                 "2090-12-01T00:00:00Z")
    record_passing_ci(repo, nightly_at="2090-06-01T00:00:00Z")

    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit


def test_a_nightly_run_before_a_later_toolbox_change_is_stale(repo: Path) -> None:
    commit_dated(repo, {"eda_helper/__init__.py": "ANSWER = 43\n"}, "a Toolbox change",
                 "2090-12-01T00:00:00Z")
    record_passing_ci(repo, nightly_at="2090-06-01T00:00:00Z")

    ci_refusal(repo)


def test_the_export_refuses_a_record_for_another_commit(repo: Path) -> None:
    record_passing_ci(repo, push_sha="0" * 40)

    assert export_main.CI_RECORD_COMMAND in ci_refusal(repo)


def test_a_push_run_for_an_earlier_commit_does_if_no_toolbox_file_changed_since(
        repo: Path) -> None:
    tested = export_main.git(repo, "rev-parse", "dev")
    write_files(repo, {"tools/a_dev_tool.py": "x = 2\n", "CHANGES.md": "# Changes\n\nMore.\n"})
    commit_all(repo, "no Toolbox change")
    record_passing_ci(repo, push_sha=tested)

    commit = export_main.export(repo, WHEN)

    assert main_ref(repo) == commit


def test_a_push_run_for_an_earlier_commit_doesn_t_once_a_toolbox_file_changed_since(
        repo: Path) -> None:
    tested = export_main.git(repo, "rev-parse", "dev")
    write_files(repo, {"eda_helper/__init__.py": "ANSWER = 43\n"})
    commit_all(repo, "a Toolbox change")
    record_passing_ci(repo, push_sha=tested)

    ci_refusal(repo)


def test_a_push_run_for_a_commit_dev_doesn_t_hold_doesn_t(repo: Path) -> None:
    export_main.git(repo, "switch", "--quiet", "--create", "elsewhere")
    write_files(repo, {"tools/a_dev_tool.py": "x = 3\n"})
    elsewhere = commit_all(repo, "a commit dev doesn't hold")
    export_main.git(repo, "switch", "--quiet", "dev")
    record_passing_ci(repo, push_sha=elsewhere)

    ci_refusal(repo)


def test_the_export_refuses_while_main_is_checked_out_in_a_worktree(
        repo: Path, tmp_path: Path) -> None:
    export_main.git(repo, "worktree", "add", "--quiet", str(tmp_path / "on-main"), "main")
    old_main = main_ref(repo)

    with pytest.raises(export_main.ExportRefused, match="checked out"):
        export_main.export(repo, WHEN)
    assert main_ref(repo) == old_main


def test_a_refused_build_leaves_main_as_it_was(repo: Path) -> None:
    write_files(repo, {"eda_helper/__init__.py": "import socket\n"})
    commit_all(repo, "network code")
    record_passing_ci(repo)
    old_main = main_ref(repo)

    with pytest.raises(export_main.ExportRefused, match="network"):
        export_main.export(repo, WHEN)
    assert main_ref(repo) == old_main


def test_a_preview_builds_the_checkout_and_commits_nothing(repo: Path, tmp_path: Path) -> None:
    write_files(repo, {"CHANGES.md": "# Changes, not committed\n"})
    old_main = main_ref(repo)

    built = export_main.preview(repo, tmp_path / "preview", WHEN)

    assert built == "EDA Helper 0.1.0, exported 2026-12-03 14:05"
    assert (tmp_path / "preview/CHANGES.md").read_text(encoding="utf-8") == (
        "# Changes, not committed\n")
    assert "a preview of the checkout" in (
        tmp_path / "preview/eda_helper/version.txt").read_text(encoding="utf-8")
    assert main_ref(repo) == old_main


def test_a_preview_runs_while_a_drift_item_is_open(repo: Path, tmp_path: Path) -> None:
    write_files(repo, {".scratch/drift.md": "# Drift\n\n## Items\n\n- [ ] D1 | a | b | c\n"})

    export_main.preview(repo, tmp_path / "preview", WHEN)


# --- The nightly-only export ----------------------------------------------------------------

# As the real main's first commit, GitHub's .gitignore, holds: a link the full export's tree
# checks would refuse, in a file only the full export replaces.
MAIN_S_FILE = {".gitignore": "# See https://github.com/github/gitignore\r\n__pycache__/\r\n"}


@pytest.fixture
def first_main(repo: Path) -> Path:
    """The repo, its `main` a commit of its own holding only a `.gitignore`, as the real main
    held before any export: written with CRLF, which main keeps byte for byte, unread."""
    export_main.git(repo, "checkout", "--quiet", "--orphan", "first-main")
    export_main.git(repo, "rm", "-r", "--quiet", "--cached", ".")
    (repo / ".gitignore").write_bytes(MAIN_S_FILE[".gitignore"].encode("utf-8"))
    export_main.git(repo, "-c", "core.autocrlf=false", "add", ".gitignore")
    export_main.git(repo, "commit", "--quiet", "-m", "the initial commit")
    export_main.git(repo, "branch", "--force", "main", "first-main")
    (repo / ".gitignore").unlink()
    export_main.git(repo, "checkout", "--quiet", "--force", "dev")
    return repo


def blob_of(repo: Path, commit: str, path: str) -> str:
    """The hash of the bytes git holds of `path` in `commit`."""
    return export_main.git(repo, "rev-parse", f"{commit}:{path}")


def blob_of_file(repo: Path, file: Path) -> str:
    """The hash git gives the bytes of `file`, as they are."""
    return export_main.git(repo, "hash-object", "--no-filters", str(file))


def test_the_nightly_only_export_adds_dev_s_nightly_workflow_to_main_s_files_and_no_toolbox(
        first_main: Path, tmp_path: Path) -> None:
    """The user's decision, 2026-12-14: main holds none of the Toolbox yet, but the nightly
    runs on dev. main keeps what it holds and gains dev's nightly.yml, as the full export
    ships it."""
    repo = first_main
    path = export_main.NIGHTLY_WORKFLOW
    (repo / path).write_bytes((export_main.ROOT / path).read_bytes())
    commit_all(repo, "the real nightly workflow")
    old_main = main_ref(repo)
    dev_commit = export_main.git(repo, "rev-parse", "dev")
    (repo / export_main.CI_RECORD).unlink()

    commit = export_main.export_nightly(repo)

    assert main_ref(repo) == commit
    assert export_main.git(repo, "rev-parse", f"{commit}^") == old_main
    assert tree_of(repo, commit) == [".github/workflows/nightly.yml", ".gitignore"]
    assert blob_of(repo, commit, ".gitignore") == blob_of(repo, old_main, ".gitignore")
    # As git holds it, LF, and the same bytes the full export ships.
    held = tmp_path / "held.yml"
    held.write_bytes((export_main.ROOT / path).read_bytes().replace(b"\r\n", b"\n"))
    shipped = blob_of(repo, commit, path)
    assert shipped == blob_of_file(repo, held)
    export_main.build(repo, tmp_path / "full", WHEN, COMMIT)
    assert shipped == blob_of_file(repo, tmp_path / "full" / path)
    assert dev_commit in export_main.git(repo, "log", "-1", "--format=%B", commit)
    assert export_main.git(repo, "symbolic-ref", "HEAD") == "refs/heads/dev"


def test_the_nightly_only_export_starts_main_with_only_the_nightly_workflow(repo: Path) -> None:
    export_main.git(repo, "branch", "--delete", "--force", "main")

    commit = export_main.export_nightly(repo)

    assert tree_of(repo, commit) == [export_main.NIGHTLY_WORKFLOW]
    assert export_main.git(repo, "rev-list", "--count", commit) == "1"


def test_a_rerun_of_the_nightly_only_export_is_a_no_op(first_main: Path) -> None:
    commit = export_main.export_nightly(first_main)

    assert export_main.export_nightly(first_main) is None
    assert main_ref(first_main) == commit


def test_the_nightly_only_export_refuses_a_dev_without_the_nightly_workflow(repo: Path) -> None:
    export_main.git(repo, "rm", "--quiet", export_main.NIGHTLY_WORKFLOW)
    commit_all(repo, "no nightly")
    old_main = main_ref(repo)

    with pytest.raises(export_main.ExportRefused, match="nightly.yml"):
        export_main.export_nightly(repo)
    assert main_ref(repo) == old_main


@pytest.mark.parametrize(("files", "found"), [
    ({".github/workflows/nightly.yml": f"# Reads {A_USER_PATH}.\nname: x\n"}, "user path"),
    ({".github/workflows/nightly.yml": "name: x\nrun: curl https://example.com/x\n"},
     "network"),
    ({".github/workflows/nightly.yml": f"name: x{ZERO_WIDTH}\n"}, "code audit"),
])
def test_the_nightly_only_export_refuses_what_main_s_tree_checks_find(
        first_main: Path, files: dict[str, str], found: str) -> None:
    write_files(first_main, files)
    commit_all(first_main, "a finding")
    old_main = main_ref(first_main)

    with pytest.raises(export_main.ExportRefused, match=found):
        export_main.export_nightly(first_main)
    assert main_ref(first_main) == old_main


def test_the_nightly_only_export_reads_only_the_workflow_it_writes(repo: Path) -> None:
    """The fixture's old main holds dev's first commit, the whole synthetic dev tree, whose
    dev.yml the code audit would refuse: the export doesn't write it, so leaves it as it is."""
    write_files(repo, {export_main.NIGHTLY_WORKFLOW: ("# A new nightly.\nname: nightly\n\n"
                                                         "permissions:\n  contents: read\n")})
    commit_all(repo, "a new nightly")
    old_main = main_ref(repo)

    commit = export_main.export_nightly(repo)

    assert tree_of(repo, commit) == tree_of(repo, old_main)
    assert blob_of(repo, commit, ".github/workflows/dev.yml") == blob_of(
        repo, old_main, ".github/workflows/dev.yml")


def test_the_nightly_only_export_never_pushes_and_says_the_push_is_yours(
        first_main: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    repo = first_main
    origin = tmp_path / "origin.git"
    export_main.git(tmp_path, "init", "--quiet", "--bare", str(origin))
    export_main.git(repo, "remote", "add", "origin", str(origin))
    export_main.git(repo, "push", "--quiet", "origin", "main")
    pushed = export_main.git(origin, "rev-parse", "refs/heads/main")
    monkeypatch.setattr(export_main, "ROOT", repo)

    assert export_main.main(["--nightly"]) == 0

    assert export_main.git(origin, "rev-parse", "refs/heads/main") == pushed
    assert main_ref(repo) != pushed
    said = capsys.readouterr().out
    assert "Nothing was pushed" in said
    assert "git push origin main" in said
    assert export_main.main(["--nightly"]) == 0
    assert "already holds" in capsys.readouterr().out


def test_after_the_nightly_only_export_a_full_export_needs_a_passing_nightly(
        first_main: Path) -> None:
    repo = first_main
    export_main.export_nightly(repo)
    sha = export_main.git(repo, "rev-parse", "dev")
    write_ci_record(repo, [ci_run("dev", "push", sha, "success", LATER)])

    assert "nightly run" in ci_refusal(repo)


@pytest.mark.parametrize("arguments", [["--preview"], ["--push"], ["a", "b"]])
def test_anything_but_no_arguments_or_a_preview_folder_shows_how_to_run_it(
        arguments: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert export_main.main(arguments) == 2
    assert "--preview <folder>" in capsys.readouterr().out


# --- The sources on dev ---------------------------------------------------------------------


def test_the_license_main_ships_is_mit_no_attribution() -> None:
    text = (export_main.ROOT / "LICENSE").read_text(encoding="utf-8")

    assert text.splitlines()[0] == "MIT No Attribution"


def test_the_readme_template_has_the_version_marker_once() -> None:
    text = (export_main.ROOT / export_main.README_TEMPLATE).read_text(encoding="utf-8")

    assert text.count(export_main.VERSION_MARKER) == 1


# --- The Copilot evaluation before an export (v1-28 Q116) -----------------------------------

COPILOT_FILE = {"copilot/00-start-here.md": "# Start here\n\nLoad this file first.\n"}


def score_held_out(repo: Path, arm: str, passed: int, scored: int) -> None:
    """Keep a scored held-out round of `arm`, every file, on the checkout of `repo` as it is
    now, as `copilot_eval.py score` keeps one."""
    copilot_eval.make_local_folder(repo)
    copilot_eval.append_row(copilot_eval.local_folder_of(repo) / "results.csv",
                            copilot_eval.RESULT_FIELDS, {
                                "date": "2026-12-04", "round": f"h-{arm}", "arm": arm,
                                "model": "haiku", "split": "held_out", "scope": "all",
                                "passed": passed, "scored": scored, "from_memo": 0,
                                "stamp": copilot_eval.stamp_of(repo)})


@pytest.fixture
def repo_with_copilot_files(repo: Path) -> Path:
    """The synthetic repo, whose dev commit adds a Copilot file that `main` lacks."""
    write_files(repo, COPILOT_FILE)
    commit_all(repo, "a Copilot file")
    return repo


def test_the_export_refuses_new_copilot_files_no_held_out_round_measured(
        repo_with_copilot_files: Path) -> None:
    old_main = main_ref(repo_with_copilot_files)

    with pytest.raises(export_main.ExportRefused, match="no held-out round of arm C"):
        export_main.export(repo_with_copilot_files, WHEN)
    assert main_ref(repo_with_copilot_files) == old_main


def test_the_export_goes_once_both_arms_held_out_rounds_are_measured_and_keeps_their_rates(
        repo_with_copilot_files: Path) -> None:
    score_held_out(repo_with_copilot_files, "C", 7, 8)
    score_held_out(repo_with_copilot_files, "R", 6, 8)

    commit = export_main.export(repo_with_copilot_files, WHEN)

    assert main_ref(repo_with_copilot_files) == commit
    kept = copilot_eval.rows_of(
        copilot_eval.local_folder_of(repo_with_copilot_files) / "exports.csv")
    assert [(row["arm"], row["passed"], row["scored"]) for row in kept] == [
        ("C", "7", "8"), ("R", "6", "8")]


def test_the_export_needs_no_round_while_main_holds_the_same_copilot_files_and_names(
        repo_with_copilot_files: Path) -> None:
    score_held_out(repo_with_copilot_files, "C", 8, 8)
    score_held_out(repo_with_copilot_files, "R", 8, 8)
    export_main.export(repo_with_copilot_files, WHEN)
    write_files(repo_with_copilot_files, {"tools/a_dev_tool.py": "x = 2\n"})
    commit_all(repo_with_copilot_files, "a change main doesn't ship")
    (copilot_eval.local_folder_of(repo_with_copilot_files) / "results.csv").unlink()

    commit = export_main.export(repo_with_copilot_files, WHEN)

    assert main_ref(repo_with_copilot_files) == commit


def test_the_export_refuses_a_held_out_pass_rate_below_the_last_export_s(
        repo_with_copilot_files: Path) -> None:
    score_held_out(repo_with_copilot_files, "C", 8, 8)
    score_held_out(repo_with_copilot_files, "R", 8, 8)
    export_main.export(repo_with_copilot_files, WHEN)
    write_files(repo_with_copilot_files, {"copilot/00-start-here.md": "# Changed\n"})
    commit_all(repo_with_copilot_files, "a changed Copilot file")
    score_held_out(repo_with_copilot_files, "C", 6, 8)
    score_held_out(repo_with_copilot_files, "R", 8, 8)
    old_main = main_ref(repo_with_copilot_files)

    with pytest.raises(export_main.ExportRefused, match="Arm C's held-out pass rate fell"):
        export_main.export(repo_with_copilot_files, WHEN)
    assert main_ref(repo_with_copilot_files) == old_main


def test_the_export_refuses_rounds_measured_on_a_checkout_that_isn_t_dev_s_commit(
        repo_with_copilot_files: Path) -> None:
    write_files(repo_with_copilot_files, {"copilot/00-start-here.md": "# Not committed\n"})
    score_held_out(repo_with_copilot_files, "C", 8, 8)
    score_held_out(repo_with_copilot_files, "R", 8, 8)
    old_main = main_ref(repo_with_copilot_files)

    with pytest.raises(export_main.ExportRefused, match="differ from dev's commit"):
        export_main.export(repo_with_copilot_files, WHEN)
    assert main_ref(repo_with_copilot_files) == old_main
