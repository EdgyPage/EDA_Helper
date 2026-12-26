"""Export `main`: build main's tree from a `dev` commit, check it, and commit it locally.

    .venv/Scripts/python tools/export_main.py

It exports the commit the `dev` branch points at, whatever this checkout has checked out or
holds uncommitted, except the files the Copilot evaluation measures (below), and builds
main's tree from it in a temporary folder:

- `eda_helper/`, the Toolbox's one folder, as dev holds it, with the Statistics guide,
  `eda_helper/guide.html`, inside it. Each file must be one that `tools/toolbox_registry.py`
  lists, and each file it lists must be there. Its `version.txt`, one line on dev such as
  "EDA Helper 0.1.0", gains when it was exported and from which dev commit;
- `copilot/`, the Copilot files, at dev's paths, as dev holds them, once dev has them;
- `.github/README.md`, written from `docs/main-readme.md`, with the version put in at
  `<!-- VERSION -->` and line 1 saying it was generated;
- `CHANGES.md`, `LICENSE` (MIT No Attribution) and `requirements.txt`, as dev holds them;
- `.github/workflows/nightly.yml`, as dev holds it: GitHub runs a schedule only from the default
  branch, main, and the nightly's jobs check out dev.

Each file is written as UTF-8 with LF line ends. Before anything in the tree is imported or
run, it reads every file, and refuses on any finding:

- a file outside that allowlist;
- a local path or a personal detail, as `tools/local_paths.py` reads them;
- anything that could reach the network, as `tools/offline_policy.py` reads it, every file it
  doesn't read as code (Markdown, plain text, the license) read as a page;
- anything `tools/code_audit.py` finds: hidden text, encoded payloads, reaches for credentials;
- a planning record or "work computer", the repo's planning words, which mean nothing to a
  person who gets main: a ticket, a build ticket, the wayfinder, the whiteboard, the build map,
  an ADR, a gap's id, a question id such as Q57, or a `v1` id such as v1-29;
- a Toolbox import that the registry doesn't allow;
- a Statistics guide page, `eda_helper/guide.html`, older than its sources on dev (its
  Markdown entries in `docs/guide/` and the files that build it), or holding an entry whose
  sources weren't checked first-hand, "Source checked: no" (v1-29 Q120).

Then `eda_helper` must import in a fresh Python, in main's tree and copied on its own, as a user
pastes it.

Then the Copilot evaluation (`tools/copilot_eval.py`, v1-28 Q116) must let it go: if
`copilot/`, a public name or the Run file's shape changed since the old `main`, whose tree it
extracts to compare, each of arms C and R needs a held-out round of every file, scored on dev
as the commit holds it, at a pass rate no lower than the last export's. The evaluation keeps
its rounds in this checkout and measures it, so the checkout must hold what the commit holds
of the Copilot files, their task files, the public names and the Run file's shape.

Only then does it commit the tree to `main`, as one new commit on top of the old `main`, and
keep the held-out pass rates it went on, for the next export to compare with. It never checks
`main` out and never pushes: pushing `main` is your step. It refuses, and leaves `main` as it
was, while the dev commit's `.scratch/drift.md` has an open item, or while `main` is checked
out in a worktree.

AGENTS.md: export only a commit whose CI jobs passed. CI's results are on the network, which
this script never reaches, so you write them into a record it reads, `.ci.json` in this
checkout, which git ignores. Write it, from the repo's folder, just before you export:

    gh run list -L 200 --json workflowName,event,headSha,status,conclusion,createdAt > .ci.json

The export refuses unless the record shows:

- a passing push run of the `dev` workflow for the commit `dev` points at, or for an earlier
  commit dev holds whose commits since touch no `eda_helper/` file: the newest such run counts,
  so one still going, or failed, refuses;
- a passing latest run of the `nightly` workflow, started no earlier than dev's last commit that
  touched `eda_helper/`; waived, with a line saying so, while main holds no nightly workflow,
  since GitHub runs the nightly only from main and only an export puts it there.

To look at main's tree without committing anything, build this checkout, uncommitted changes
included, into a new or empty folder; a preview runs while a drift item is open:

    .venv/Scripts/python tools/export_main.py --preview <folder>

Before the first full export, main may hold only the nightly's workflow, so that the nightly
runs on dev while main holds none of the Toolbox (the user's decision, 2026-12-14). The
nightly-only export puts it there:

    .venv/Scripts/python tools/export_main.py --nightly

It commits to `main` locally, on top of the old `main`, the files the old `main` holds, each
byte for byte, with `.github/workflows/nightly.yml` added or replaced, the same bytes the full
export ships; nothing of the Toolbox, the guide, the Copilot files, the README, the change
notes, the license or the requirements. It reads the workflow as the full export reads main's
tree, for a local path, anything that could reach the network, anything the code audit finds
and a planning word, and refuses on a finding. The old `main`'s files it leaves as they are,
unread, since it doesn't write them and the full export replaces them: the repo's first
commit, a `.gitignore`, holds links in its comments. It refuses while dev's commit holds no
nightly workflow, or while `main` is checked out. It needs no CI record, since nothing runs
from main but the nightly, which tests dev. When `main` already holds that tree, it commits
nothing and says so. It never pushes. Once it has run, main holds a nightly workflow, so the
full export's waiver no longer applies: the first full export then needs a passing nightly
run.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

import build_guide
import code_audit
import copilot_eval
import local_paths
import offline_policy
import toolbox_registry

ROOT = Path(__file__).resolve().parent.parent
PRODUCT = "EDA Helper"
FOLDER = toolbox_registry.FOLDER
# The one place the Toolbox's version is written (AGENTS.md).
VERSION_FILE = "version.txt"
DEV = "refs/heads/dev"
MAIN = "refs/heads/main"
DRIFT_LIST = ".scratch/drift.md"
# The CI record, in the checkout and git-ignored, and the command that writes it: the docstring
# says it, and each refusal over the record quotes it.
CI_RECORD = ".ci.json"
CI_RECORD_COMMAND = ("gh run list -L 200 --json "
                     f"workflowName,event,headSha,status,conclusion,createdAt > {CI_RECORD}")
README = ".github/README.md"
README_TEMPLATE = "docs/main-readme.md"
VERSION_MARKER = "<!-- VERSION -->"
# The Copilot files, which main holds at dev's paths for the user to copy.
COPILOT = "copilot"
# The files main holds at its root, each as dev holds it: the change notes, the license, and
# what the Toolbox needs beyond the standard library.
ROOT_FILES = ("CHANGES.md", "LICENSE", "requirements.txt")
# The nightly's workflow, which main holds as dev does, since GitHub runs a schedule only from
# the default branch; its jobs check out dev. Dev's other workflow, the push's, stays on dev.
NIGHTLY_WORKFLOW = ".github/workflows/nightly.yml"
# The files main ships as dev holds them, beside the Toolbox and the Copilot files.
DEV_FILES = (*ROOT_FILES, NIGHTLY_WORKFLOW)
# What the export reads on dev, beside what main ships, to check the Statistics guide's page:
# the page's sources (tools/build_guide.py).
GUIDE_SOURCES = (build_guide.GUIDE_FOLDER, "tools/build_guide.py")
# Dev's version.txt: one line, the Toolbox and its version, such as "EDA Helper 0.1.0".
DEV_VERSION = re.compile(rf"{re.escape(PRODUCT)} (?P<version>\d+\.\d+\.\d+)\n?")
# The planning words main never says, wherever a line breaks them: "work computer", and the
# words that cite a planning record. "v1" names the planning effort (the Toolbox is 0.x), so a
# v1 id such as v1-29 is found by its "v1".
PLANNING_WORDS = re.compile(
    r"\bwork[\s-]+computers?\b|\btickets?\b|\bwayfinder\b|\bwhiteboard\b|\bbuild\s+maps?\b"
    r"|\bv1\b|\bADRs?\b|\bgaps?\s+G\d+\b", re.IGNORECASE)
# A question id as the planning records write it: a capital Q and digits, standing alone, as
# in "Q57", "(Q3)" or "Q57-Q60"; not inside a name, such as a Study's "Q3-review" or
# "sales-Q3.csv".
QUESTION_ID = re.compile(r"(?<![\w./-])Q\d+(?=-Q\d|\.(?!\w)|[^\w.-]|\Z)")


class ExportRefused(Exception):
    """The export stopped before touching `main`; the message says why and what to do."""


def build(source: Path, into: Path, when: datetime.datetime, commit: str) -> str:
    """Build main's tree from the dev folder `source`, the dev commit `commit`, into the new or
    empty folder `into`, and check it.

    Returns what the tree is, as main's commit names it, such as "EDA Helper 0.1.0, exported
    2026-12-03 14:05".
    """
    if into.exists() and any(into.iterdir()):
        raise ExportRefused(f"{into} isn't empty. Build main's tree into a new or empty "
                            "folder.")
    check_shipped_files_there(source)
    version = toolbox_version_of(source)
    for path in shipped_sources(source):
        if path == f"{FOLDER}/{VERSION_FILE}":
            write_file(into / path, version_file_text(version, when, commit))
        elif path == README_TEMPLATE:
            template = shipped_text(source / README_TEMPLATE, README_TEMPLATE)
            write_file(into / README, readme_text(template, version, when))
        else:
            copy_file(source, into, path)
    check_tree(into)
    check_guide(source, into)
    check_imports(into)
    return f"{PRODUCT} {version}, {exported_on(when)}"


def exported_on(when: datetime.datetime) -> str:
    """When the export ran, as main's files say it, such as "exported 2026-12-03 14:05"."""
    return f"exported {when:%Y-%m-%d %H:%M}"


def shipped_sources(source: Path) -> list[str]:
    """Each file of the dev folder `source` that main ships, as a path from dev's top, in the
    order the build writes them: the Toolbox's files, the Copilot files, the root files, the
    README's template, `docs/main-readme.md`, which main ships as `.github/README.md`, and the
    nightly's workflow. Dev's `version.txt` is listed too, though main's gains when and from
    which commit."""
    return [*(f"{FOLDER}/{name}" for name in toolbox_files(source)), *copilot_files(source),
            *ROOT_FILES, README_TEMPLATE, NIGHTLY_WORKFLOW]


def check_shipped_files_there(source: Path) -> None:
    """Refuse a dev folder without the Toolbox's folder, the README template, a root file or the
    nightly's workflow."""
    missing = [path for path in (README_TEMPLATE, *DEV_FILES) if not (source / path).is_file()]
    if not (source / FOLDER).is_dir():
        missing.insert(0, f"{FOLDER}/")
    if missing:
        raise ExportRefused(f"main ships what dev holds, but this commit doesn't have "
                            f"{', '.join(missing)}. Commit it on dev.")


def toolbox_version_of(source: Path) -> str:
    """The version dev's `version.txt` names, such as "0.1.0"; refuses a file holding anything
    but that one line."""
    path = f"{FOLDER}/{VERSION_FILE}"
    found = None
    if (source / path).is_file():
        found = DEV_VERSION.fullmatch(shipped_text(source / path, path))
    if found is None:
        raise ExportRefused(
            f'{path} must hold one line on dev, the Toolbox and its version, such as '
            f'"{PRODUCT} 0.1.0": the export adds when and from which commit. Put it back, and '
            "commit it. Only the user sets the version.")
    return found["version"]


def toolbox_files(source: Path) -> list[str]:
    """Each file of dev's Toolbox folder, by its path there: exactly the files the registry
    lists. Refuses any other file in the folder or in one inside it, and a file the registry
    lists that the folder lacks."""
    folder = source / FOLDER
    unregistered = toolbox_registry.files_unregistered(folder)
    if unregistered:
        raise ExportRefused(
            f"dev holds {', '.join(f'{FOLDER}/{name}' for name in unregistered)}, but "
            "tools/toolbox_registry.py's FILES doesn't list it: the Toolbox is one folder "
            "of the files FILES lists. Add it to FILES, or move it out of the folder on dev.")
    missing = toolbox_registry.files_missing(folder)
    if missing:
        raise ExportRefused(
            f"tools/toolbox_registry.py's FILES lists "
            f"{', '.join(f'{FOLDER}/{name}' for name in missing)}, but this commit doesn't "
            "have it. Commit it on dev, or take it out of FILES.")
    return sorted(toolbox_registry.FILES)


def copilot_files(source: Path) -> list[str]:
    """Each Copilot file dev holds, as a sorted path from dev's top, such as
    "copilot/00-start-here.md", Python's caches left out; none before dev has the folder."""
    folder = source / COPILOT
    if not folder.is_dir():
        return []
    return sorted(path.relative_to(source).as_posix() for path in folder.rglob("*")
                  if path.is_file() and "__pycache__" not in path.parts)


def version_file_text(version: str, when: datetime.datetime, commit: str) -> str:
    """Main's version.txt: the Toolbox and its version, then when and from which dev commit it
    was exported."""
    return (f"{PRODUCT} {version}\n"
            f"{exported_on(when)} from dev commit {commit}\n")


def readme_text(template: str, version: str, when: datetime.datetime) -> str:
    """Main's README: the template with the version put in, below a line saying it was
    generated."""
    if template.count(VERSION_MARKER) != 1:
        raise ExportRefused(f"{README_TEMPLATE} must have `{VERSION_MARKER}` exactly once, "
                            "where the export puts in the version.")
    stamp = (f"<!-- {PRODUCT} {version}, {exported_on(when)} by "
             "tools/export_main.py from dev: don't edit it here -->")
    return f"{stamp}\n{template.replace(VERSION_MARKER, f'{PRODUCT} {version}')}"


def shipped_text(file: Path, path: str) -> str:
    """The text of the file main ships at `path`, read from `file`, with LF line ends; refuses
    a file that isn't UTF-8 text."""
    try:
        return file.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ExportRefused(f"{path} isn't UTF-8 text, which every file main ships must be: "
                            f"{error.reason} at byte {error.start}. Save it as UTF-8 on "
                            "dev.") from error


def copy_file(source: Path, into: Path, path: str) -> None:
    """Copy the file at `path` from `source` into `into`, as UTF-8 with LF line ends."""
    write_file(into / path, shipped_text(source / path, path))


def write_file(target: Path, text: str) -> None:
    """Write `text` into `target`, as UTF-8 with LF line ends, making its folder."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


# --- Reading main's tree, before anything in it runs ------------------------------------------


def check_tree(into: Path) -> None:
    """Refuse main's tree, built in `into`, on anything a reader finds in its files: a file
    outside the allowlist, what `check_contents` finds, or a Toolbox import the registry
    doesn't allow. It reads only text, so nothing in the tree has run yet."""
    outside = outside_allowlist(files_in(into))
    if outside:
        raise ExportRefused(f"main's tree holds files outside its allowlist: "
                            f"{', '.join(outside)}.")
    check_contents(into)
    imports = toolbox_registry.imports_outside(into / FOLDER)
    if imports:
        raise ExportRefused(
            "The Toolbox may import only the standard library and what "
            "tools/toolbox_registry.py allows each file: "
            f"{'; '.join(f'{FOLDER}/{found}' for found in imports)}. Take each out on dev.")


def check_contents(into: Path) -> None:
    """Refuse main's tree, in `into`, on a local path, anything that could reach the network,
    anything the code audit finds, or a planning record or "work computer", in any file."""
    found_paths = local_paths.scan_tree(into)
    if found_paths:
        raise ExportRefused(local_paths.refusal(found_paths) + " Take each out on dev.")
    check_offline(into)
    audited = code_audit.audit(into)
    if audited:
        raise ExportRefused("The code audit (tools/code_audit.py) found, as main would hold "
                            "it:\n" + findings_text(audited) + "Take each out on dev.")
    planning = []
    for path in files_in(into):
        planning += planning_references((into / path).read_text(encoding="utf-8"), path)
    if planning:
        raise ExportRefused(
            'main names no planning record and no "work computer", which mean nothing to a '
            "person who gets it, but holds:\n" + "".join(f"  {found}\n" for found in planning)
            + "On dev, delete each decision's citation, or write its reason in plain words "
            'where the reason matters, and write the plain thing for "the work computer", such '
            'as "your computer".')


def planning_references(text: str, path: str) -> list[str]:
    """Each planning word in `text`, the file at `path`, as "path:line" and the words found,
    such as 'CHANGES.md:3 "Q57"', in the order they stand."""
    found = sorted([*PLANNING_WORDS.finditer(text), *QUESTION_ID.finditer(text)],
                   key=lambda match: match.start())
    references = []
    for match in found:
        line = text.count("\n", 0, match.start()) + 1
        words = " ".join(match.group().split())
        references.append(f'{path}:{line} "{words}"')
    return references


def outside_allowlist(paths: list[str]) -> list[str]:
    """The paths main may not hold: it holds the Toolbox's files, the Copilot files, the README,
    the root files and the nightly's workflow, and nothing else."""
    outside = []
    for path in paths:
        parts = path.split("/")
        # A file right in the folder is checked against the registry when the tree is built.
        is_in_the_toolbox = parts[0] == FOLDER and (
            len(parts) == 2 or path.removeprefix(f"{FOLDER}/") in toolbox_registry.FILES)
        is_a_copilot_file = len(parts) > 1 and parts[0] == COPILOT
        if path == README or path in DEV_FILES or is_in_the_toolbox or is_a_copilot_file:
            continue
        outside.append(path)
    return outside


def check_offline(into: Path) -> None:
    """Refuse main's tree, in `into`, if any file holds anything that could reach the network,
    as `tools/offline_policy.py` reads it under main's path: code as code, in the Toolbox with
    only the reviewed sites of ALLOWED, and every other file (Markdown, plain text, the
    license) as a page, for what a preview of it would load."""
    found = offline_policy.scan(into)
    for path in files_in(into):
        if not path.lower().endswith(offline_policy.READ_FILES):
            text = (into / path).read_text(encoding="utf-8")
            found += offline_policy.page_findings(text, path)
    if found:
        raise ExportRefused(
            "main's tree holds something that could reach the network, but nothing main ships "
            "may reach one. tools/offline_policy.py found, as main would hold it:\n"
            + findings_text(found)
            + "Take each out on dev. A Toolbox site that must stay needs a reviewed entry in "
            "ALLOWED, in tools/offline_policy.py, with the user's OK.")


def check_guide(source: Path, into: Path) -> None:
    """Refuse main's tree, built in `into`, whose Statistics guide page is older than its
    sources in the dev folder `source`, or holds an entry whose sources weren't checked
    first-hand. A tree without the page is left to the registry's check."""
    path = into / build_guide.PAGE
    if not path.is_file():
        return
    page_text = path.read_text(encoding="utf-8")
    recorded = build_guide.sources_fingerprint_in(page_text)
    if recorded != build_guide.sources_fingerprint_of(source):
        raise ExportRefused(
            f"{build_guide.PAGE} is older than its sources: its Markdown entries in "
            f"{build_guide.GUIDE_FOLDER}/ or the files that build it changed after it was "
            "built. Run .venv/Scripts/python tools/build_guide.py on dev, and commit the page.")
    unchecked = build_guide.unchecked_entries_in(page_text)
    if unchecked:
        raise ExportRefused(
            "The Statistics guide holds entries whose sources weren't checked first-hand "
            f"(Source checked: no): {', '.join(unchecked)}. Check each "
            "entry against its sources on dev, set its line to yes, rebuild the page with "
            "tools/build_guide.py, and commit both.")


def findings_text(found: list[offline_policy.Finding]) -> str:
    """One indented line per finding, as the readers print them."""
    return "".join(f"  {finding}\n" for finding in found)


def files_in(folder: Path) -> list[str]:
    """Every file under `folder`, as sorted paths from it, such as ".github/README.md"."""
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*")
                  if path.is_file())


# --- Importing the Toolbox --------------------------------------------------------------------


def check_imports(into: Path) -> None:
    """Refuse a Toolbox that doesn't import in a fresh Python, in main's tree in `into`, and
    copied on its own, as a user pastes it into a folder of theirs."""
    check_imports_in(into, "in main's tree")
    with tempfile.TemporaryDirectory() as alone:
        shutil.copytree(into / FOLDER, Path(alone) / FOLDER)
        check_imports_in(Path(alone), "copied on its own")


def check_imports_in(folder: Path, which_copy: str) -> None:
    """Refuse a Toolbox that doesn't import in a fresh Python started in `folder`, or that
    imports from somewhere other than `folder`'s copy, its `__init__.py`. `which_copy` names
    the copy in the message, such as "in main's tree"."""
    process = run_in_fresh_python(folder, f"import {FOLDER}; print({FOLDER}.__file__)")
    if process.returncode != 0:
        raise ExportRefused(f"The Toolbox doesn't import {which_copy}, so nothing was "
                            f"exported:\n{last_error(process.stderr)}")
    imported = process.stdout.strip()
    expected = (folder / FOLDER / "__init__.py").resolve()
    # A folder without __init__.py imports as a namespace package, whose __file__ is None.
    is_its_init_file = imported != "None"
    if is_its_init_file:
        is_its_init_file = Path(imported).resolve() == expected
    if not is_its_init_file:
        raise ExportRefused(f"Importing the Toolbox {which_copy} didn't import its "
                            f"{FOLDER}/__init__.py, but {imported}. Commit "
                            f"{FOLDER}/__init__.py on dev.")


def run_in_fresh_python(folder: Path, code: str) -> subprocess.CompletedProcess[str]:
    """Run `code` in a fresh Python started in `folder`: this same Python, isolated from the
    environment's variables and the user's site folder, writing no .pyc, with only `folder`
    put on its path."""
    return subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", "-c",
         f"import sys; sys.path.insert(0, '.'); {code}"],
        cwd=folder, capture_output=True, text=True, encoding="utf-8", check=False)


def last_error(stderr: str) -> str:
    """The last line of a traceback, which names the error and its message."""
    lines = stderr.strip().splitlines()
    if not lines:
        return "Python gave no message."
    return lines[-1]


# --- Committing to main -----------------------------------------------------------------------


def export(repo: Path, when: datetime.datetime) -> str:
    """Build main's tree from the commit `dev` points at in `repo`, and commit it to `main`, on
    top of the old `main`; return the new commit's hash. Nothing is pushed."""
    check_main_not_checked_out(repo)
    dev = git(repo, "rev-parse", "--verify", f"{DEV}^{{commit}}")
    still_open = open_drift_items(git(repo, "show", f"{dev}:{DRIFT_LIST}"))
    if still_open:
        raise ExportRefused(f"Drift items {', '.join(still_open)} are still open in dev's "
                            f"{DRIFT_LIST}. Fix them on dev first: drift never reaches main.")
    old_main = git(repo, "for-each-ref", "--format=%(objectname)", MAIN)
    check_ci_record(repo, dev, old_main)
    with tempfile.TemporaryDirectory() as temporary:
        source = extract_committed_files(repo, dev, Path(temporary) / "dev")
        built = build(source, Path(temporary) / "main", when, dev)
        # The old main's tree, to compare what the Copilot evaluation measures; an empty
        # folder before the first export, when there is no main yet.
        main_before = Path(temporary) / "old-main"
        if old_main:
            extract_committed_files(repo, old_main, main_before)
        else:
            main_before.mkdir()
        check_copilot_evaluation(repo, source, main_before)
        tree = store_tree(repo, Path(temporary) / "main", Path(temporary) / "index")
    message = (f"{built}\n\nGenerated from dev {dev} by tools/export_main.py. Never edit this "
               "branch by hand.")
    commit = commit_to_main(repo, tree, old_main, message)
    # The held-out pass rates this export went on, which the next export must not fall below:
    # kept only once main has moved, so only for an export that committed. Should keeping
    # them fail, main has its commit all the same; `copilot_eval.py export-record` keeps them.
    copilot_eval.record_export(repo)
    return commit


def export_nightly(repo: Path) -> str | None:
    """Commit to `main`, on top of the old `main`, the old `main`'s files with dev's nightly
    workflow put in as the full export ships it, and nothing of the Toolbox; return the new
    commit's hash, or None when `main` already holds that tree. It reads only the workflow,
    the one file it writes. Nothing is pushed."""
    check_main_not_checked_out(repo)
    dev = git(repo, "rev-parse", "--verify", f"{DEV}^{{commit}}")
    if not git(repo, "ls-tree", "--name-only", dev, "--", NIGHTLY_WORKFLOW):
        raise ExportRefused(f"dev's commit {dev[:7]} holds no {NIGHTLY_WORKFLOW}, the "
                            "nightly's workflow this export puts on main. Commit it on dev "
                            "first.")
    old_main = git(repo, "for-each-ref", "--format=%(objectname)", MAIN)
    with tempfile.TemporaryDirectory() as temporary:
        into = Path(temporary) / "main"
        into.mkdir()
        source = extract_files(repo, dev, Path(temporary) / "dev", NIGHTLY_WORKFLOW)
        copy_file(source, into, NIGHTLY_WORKFLOW)
        check_contents(into)
        tree = tree_with_file(repo, old_main, into, NIGHTLY_WORKFLOW, Path(temporary) / "index")
    if old_main and tree == git(repo, "rev-parse", f"{old_main}^{{tree}}"):
        return None
    message = (f"The nightly's workflow, from dev {dev[:7]}\n\nGenerated from dev {dev} by "
               "tools/export_main.py --nightly: main holds the nightly's workflow and none of "
               "the Toolbox yet. Never edit this branch by hand.")
    return commit_to_main(repo, tree, old_main, message)


def commit_to_main(repo: Path, tree: str, old_main: str, message: str) -> str:
    """Commit `tree` to `main` with `message`, on top of the old `main`'s commit `old_main`
    ("" before the first export), as the repo's git config names its author; return the new
    commit's hash."""
    parents = []
    if old_main:
        parents = ["-p", old_main]
    commit = git(repo, "commit-tree", tree, *parents, "-m", message)
    # Moves main only if it still points where it did when the export started; "" means it
    # must not exist yet.
    git(repo, "update-ref", MAIN, commit, old_main)
    return commit


def preview(repo: Path, into: Path, when: datetime.datetime) -> str:
    """Build main's tree from the checkout `repo`, uncommitted changes included, into the new
    or empty folder `into`, and commit nothing; return what the tree is."""
    head = git(repo, "rev-parse", "HEAD")
    return build(repo, into, when, f"{head} (a preview of the checkout)")


def check_copilot_evaluation(repo: Path, source: Path, main_before: Path) -> None:
    """Refuse the export while the Copilot evaluation doesn't let dev's commit, extracted in
    `source`, go over the old `main`'s tree in `main_before` (v1-28 Q116).

    `tools/copilot_eval.py` keeps its rounds in the checkout `repo`, each measuring the
    checkout as it was, so the checkout must hold what dev's commit holds of what they measure.
    """
    if copilot_eval.stamp_of(repo) != copilot_eval.stamp_of(source):
        raise ExportRefused(
            "The Copilot evaluation's rounds are kept in this checkout and measure it, but its "
            f"Copilot files, task files ({copilot_eval.TASKS}/), public names or Run file "
            "shape differ from dev's commit. Check out dev with nothing of those left "
            "uncommitted, score the held-out rounds again if they changed, then export.")
    problems = copilot_eval.export_problems(repo, main_before)
    if problems:
        raise ExportRefused("The Copilot evaluation doesn't let the export go yet:\n"
                            + "".join(f"  {problem}\n" for problem in problems))


@dataclass(frozen=True)
class CiRun:
    """One run the CI record lists: its workflow, the event that started it, the commit it
    tested, when it started, and how it ended or, while it runs, where it is."""
    workflow: str
    event: str
    commit: str
    started: datetime.datetime
    status: str
    conclusion: str

    def has_passed(self) -> bool:
        """Whether the run has finished, and passed."""
        return self.status == "completed" and self.conclusion == "success"

    def outcome(self) -> str:
        """How the run ended, or, while it runs, where it is."""
        if self.conclusion:
            return self.conclusion
        return self.status


def check_ci_record(repo: Path, dev: str, old_main: str) -> None:
    """Refuse unless the CI record in `repo` shows a passing push run that tested the Toolbox
    as dev's commit `dev` holds it, and a passing latest nightly run started no earlier than
    dev's last Toolbox change. The nightly run is waived, saying so, while the old main's
    commit `old_main` ("" before the first export) holds no nightly workflow: GitHub runs the
    nightly only from main, and only an export puts its workflow there."""
    runs = read_ci_record(repo)
    check_push_run(repo, dev, [run for run in runs_of(runs, "dev") if run.event == "push"])
    if old_main and git(repo, "ls-tree", "--name-only", old_main, "--", NIGHTLY_WORKFLOW):
        check_nightly_run(repo, dev, runs_of(runs, "nightly"))
    else:
        print("The nightly check was waived, because main holds no nightly workflow yet; the "
              "next export needs a passing nightly run.")


def check_push_run(repo: Path, dev: str, pushes: list[CiRun]) -> None:
    """Refuse unless the newest of the dev workflow's push runs `pushes` for dev's commit `dev`
    passed or, with none for it, the newest for an earlier commit dev holds passed, with no
    Toolbox change since its commit."""
    tested = [run for run in pushes if run.commit == dev]
    if not tested:
        tested = [run for run in pushes if is_ancestor(repo, run.commit, dev)]
    if not tested:
        raise ci_refused(f"The CI record has no push run of the dev workflow for dev's commit "
                         f"{dev[:7]}, or for an earlier commit dev holds.")
    push = latest_run_of(tested)
    if not push.has_passed():
        raise ci_refused(f"CI's newest push run on dev's history, for {push.commit[:7]}, is "
                         f"{push.outcome()}, not a pass.")
    if git(repo, "log", "-1", "--format=%H", f"{push.commit}..{dev}", "--", FOLDER):
        raise ci_refused(f"CI's newest push run tested {push.commit[:7]}, and dev's commits "
                         f"since change {FOLDER}/. Wait for the push run of dev's commit.")


def check_nightly_run(repo: Path, dev: str, nightlies: list[CiRun]) -> None:
    """Refuse unless the latest of the nightly runs `nightlies` passed, and started no earlier
    than dev's last commit, of those `dev` holds, that touched the Toolbox."""
    if not nightlies:
        raise ci_refused("The CI record has no nightly run.")
    nightly = latest_run_of(nightlies)
    if not nightly.has_passed():
        raise ci_refused(f"CI's latest nightly run is {nightly.outcome()}, not a pass.")
    changed = git(repo, "log", "-1", "--format=%cI", dev, "--", FOLDER)
    if changed and nightly.started < datetime.datetime.fromisoformat(changed):
        raise ci_refused(f"CI's latest nightly run started before dev's last change to "
                         f"{FOLDER}/, on {changed}. Run the nightly workflow on request.")


def runs_of(runs: list[CiRun], workflow: str) -> list[CiRun]:
    """The runs of `runs` that are of the workflow named `workflow`."""
    return [run for run in runs if run.workflow == workflow]


def latest_run_of(runs: list[CiRun]) -> CiRun:
    """The run of `runs` started last."""
    return max(runs, key=lambda run: run.started)


def read_ci_record(repo: Path) -> list[CiRun]:
    """The runs the CI record in `repo` lists. PowerShell's `>` may write it as UTF-16."""
    try:
        data = (repo / CI_RECORD).read_bytes()
    except FileNotFoundError:
        raise ci_refused(f"There is no CI record, {CI_RECORD}.") from None
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        encoding = "utf-16"
    else:
        encoding = "utf-8-sig"
    try:
        listed = json.loads(data.decode(encoding))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ci_refused(f"{CI_RECORD} is not JSON.") from None
    if not isinstance(listed, list):
        raise ci_refused(f"{CI_RECORD} is not the list of runs `gh run list --json` prints.")
    return [ci_run_from(run) for run in listed]


def ci_run_from(listed: object) -> CiRun:
    """The run `gh run list --json` lists as `listed`; refused unless it holds each field the
    CI record's command asks for, as text, and a start time `gh` writes."""
    fields = ("workflowName", "event", "headSha", "createdAt", "status", "conclusion")
    if not isinstance(listed, dict) or not all(isinstance(listed.get(field), str)
                                               for field in fields):
        raise ci_refused(f"{CI_RECORD} lists a run without each field its command asks for.")
    try:
        started = datetime.datetime.fromisoformat(listed["createdAt"])
    except ValueError:
        raise ci_refused(not_a_start(listed["createdAt"])) from None
    if started.tzinfo is None:
        raise ci_refused(not_a_start(listed["createdAt"]))
    return CiRun(workflow=listed["workflowName"], event=listed["event"],
                 commit=listed["headSha"], started=started, status=listed["status"],
                 conclusion=listed["conclusion"])


def not_a_start(created: str) -> str:
    """Why a run whose start `gh` should have written as `created` is refused."""
    return f"{CI_RECORD} lists a run whose start, {created}, is not a time with its zone."


def is_ancestor(repo: Path, commit: str, dev: str) -> bool:
    """Whether dev's commit `dev` is `commit` or comes after it; False for a commit the repo
    doesn't have."""
    try:
        git(repo, "merge-base", "--is-ancestor", commit, dev)
    except ExportRefused:
        return False
    return True


def ci_refused(why: str) -> ExportRefused:
    """A refusal over the CI record, which says how to write it afresh."""
    return ExportRefused(f"{why} Export only a commit whose CI runs passed: once they have, "
                         f"write the CI record from the repo's folder with\n\n"
                         f"    {CI_RECORD_COMMAND}\n\nthen export.")


def check_main_not_checked_out(repo: Path) -> None:
    """Refuse while `main` is checked out in any of the repo's worktrees, since the export
    moves it."""
    if f"branch {MAIN}" in git(repo, "worktree", "list", "--porcelain").splitlines():
        raise ExportRefused("main is checked out in one of this repo's worktrees. Check out "
                            "another branch there first, since the export moves main.")


def open_drift_items(drift_text: str) -> list[str]:
    """The open items in `.scratch/drift.md`, such as ["D5"], read only under `## Items`: the
    indented lines above it show the format, and are not items."""
    text = "\n" + drift_text.replace("\r\n", "\n")
    if "\n## Items\n" not in text:
        raise ExportRefused(f"{DRIFT_LIST} has no `## Items` heading, so the export can't tell "
                            "whether a drift item is open. Put the heading back on dev.")
    items = text.split("\n## Items\n", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^- \[ \] (D\d+)\b", items, re.MULTILINE)


def extract_committed_files(repo: Path, commit: str, into: Path) -> Path:
    """Write what `commit`, of dev or of the old `main`, holds of the files main ships, of the
    README template, of the Statistics guide's sources and of the Copilot evaluation's task
    files, into `into`, and return it.

    The build reads these, not the checkout, so neither an uncommitted change nor a file git
    ignores can reach main. A file the commit lacks is left out, for the build to refuse.
    """
    return extract_files(repo, commit, into, FOLDER, COPILOT, README_TEMPLATE, *DEV_FILES,
                         *GUIDE_SOURCES, copilot_eval.TASKS)


def extract_files(repo: Path, commit: str, into: Path, *pathspecs: str) -> Path:
    """Write what `commit` holds under `pathspecs`, or every file it holds when none is given,
    into the new folder `into`, and return it."""
    into.mkdir()
    listed = git(repo, "ls-tree", "-r", "-z", "--name-only", commit, "--", *pathspecs)
    paths = [path for path in listed.split("\0") if path]
    if not paths:
        return into
    archive = into.parent / f"{into.name}.tar"
    git(repo, "archive", "--format=tar", f"--output={archive}", commit, *paths)
    with tarfile.open(archive) as files:
        files.extractall(into, filter="data")
    return into


def store_tree(repo: Path, into: Path, index: Path) -> str:
    """Store main's tree, built in `into`, in the repo's objects, byte for byte, and return the
    tree's hash.

    It uses an index file of its own, so the checkout's index is never touched.
    """
    git_dir = git(repo, "rev-parse", "--absolute-git-dir")
    environment = dict(os.environ, GIT_INDEX_FILE=str(index))
    where = ["-c", "core.autocrlf=false", "--git-dir", git_dir, "--work-tree", str(into)]
    git(into, *where, "add", "--all", "--force", environment=environment)
    tree = git(into, *where, "write-tree", environment=environment)
    stored = git(repo, "ls-tree", "-r", "-z", "--name-only", tree).split("\0")
    stored = [path for path in stored if path]
    built_paths = files_in(into)
    if stored != built_paths:
        raise ExportRefused(f"git stored {stored}, but the export built {built_paths}.")
    return tree


def tree_with_file(repo: Path, base: str, into: Path, path: str, index: Path) -> str:
    """Store the tree of the commit `base` ("" for none) with the file at `path`, built in
    `into`, put in byte for byte, and return the tree's hash. Every other file stays the blob
    `base` holds. It uses an index file of its own, so the checkout's index is never touched."""
    environment = dict(os.environ, GIT_INDEX_FILE=str(index))
    git(repo, "read-tree", base or "--empty", environment=environment)
    blob = git(repo, "hash-object", "-w", "--no-filters", str(into / path))
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}",
        environment=environment)
    return git(repo, "write-tree", environment=environment)


def git(repo: Path, *args: str, environment: dict[str, str] | None = None) -> str:
    """Run git in `repo` and return what it prints, stripped; a failure refuses the export."""
    process = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                             encoding="utf-8", env=environment, check=False)
    if process.returncode != 0:
        raise ExportRefused(f"`git {' '.join(args)}` failed: {process.stderr.strip()}")
    return process.stdout.strip()


def main(arguments: list[str]) -> int:
    try:
        if len(arguments) == 2 and arguments[0] == "--preview":
            built = preview(ROOT, Path(arguments[1]), datetime.datetime.now())
            print(f"Built {built} into {arguments[1]}. Nothing was committed.")
            return 0
        if arguments == ["--nightly"]:
            commit = export_nightly(ROOT)
        elif arguments:
            print(__doc__)
            return 2
        else:
            commit = export(ROOT, datetime.datetime.now())
    except ExportRefused as why:
        print(f"Export refused, and main is as it was: {why}", file=sys.stderr)
        return 1
    if commit is None:
        print("main already holds dev's nightly workflow, byte for byte. Nothing was "
              "committed.")
        return 0
    print(f"main is now {commit[:7]}: {git(ROOT, 'log', '-1', '--format=%s', commit)}.")
    print("Nothing was pushed. Push main yourself, once you have checked it:\n\n"
          "    git push origin main")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
