"""The Copilot evaluation: how well the Copilot files make Copilot help with the Toolbox, scored
offline (build tickets 49 and 40; v1-28 Q115, Q116). Ported lean from SQL-Composer's evaluation.

    .venv/Scripts/python tools/copilot_eval.py plan C --split dev --model haiku
    .venv/Scripts/python tools/copilot_eval.py batch C --split dev --model haiku --round r1
    (the session spawns one copilot-proxy agent per line `batch` printed)
    .venv/Scripts/python tools/copilot_eval.py collect r1
    .venv/Scripts/python tools/copilot_eval.py score r1
    .venv/Scripts/python tools/copilot_eval.py record r1 --proxy c-1 --tokens 41000 \\
        --seconds 38 --commit <sha>
    .venv/Scripts/python tools/copilot_eval.py export-check <folder holding main's tree>
    .venv/Scripts/python tools/copilot_eval.py export-record
    .venv/Scripts/python tools/copilot_eval.py sources --latest
    .venv/Scripts/python tools/copilot_eval.py session start|status|end

`docs/copilot-eval.md` has the steps. In short:

- **Tasks** live in `tools/copilot_tasks/`, one TOML file per Copilot file, named as the file
  it measures (`02-writing-a-run-file.toml` measures `copilot/02-writing-a-run-file.md`).
  Each task has an id (`T0201`: the file's number, then its own), a split (`dev` or
  `held_out`), a kind, the request a person sends (`prompt`), a good answer, and what its kind
  needs to score a reply (see `Task`).
- **Arms**: C loads the task's Copilot file (and the files it is loaded with, `loads_with`);
  R loads the routing files, 00 with the Rules and the list of files (`ROUTING_FILES`), and
  asks which files to load; A0 loads nothing, a baseline, and asks no routing task.
- **Proxies**: `batch` writes one message file per proxy, at most `PER_PROXY` tasks that load
  the same files, under `.eval-local/copilot/runs/<round>/`, and prints one line per proxy:
  `copilot-proxy | <model> | <prompt>`. The proxy (`.claude/agents/copilot-proxy.md`) reads
  its message file and writes its answers file, a `## T0201` heading per task.
- **The memo**, `.eval-local/copilot/memo/`, keeps every reply scored, keyed by the task's id
  and request text, the arm, the model and the text loaded before it. A round asks only tasks
  with no reply kept under their key now; `--fresh` asks the dev tasks again, never a
  held-out one, which is asked once per version of what it loads. Each memo reply keeps the
  hash of each input it was asked on (`memo_inputs`), so `plan` says why a task is asked:
  no reply was ever kept, its request changed, a loaded file changed (named), or `--fresh`.
  A change to a public name or the Run file's shape re-asks nothing: the proxy never sees
  them, and every round scores its kept replies again against the Toolbox as it is now.
- **Sources**, `.eval-local/copilot/sources.csv`: one row per new reply, with the ids its
  `Used:` line cites (`02:R1`; a bare id is the first loaded file's), those no loaded file
  defines, and the hash of the text it loaded (`SOURCE_FIELDS`). `sources` ranks the ids by
  the share of failing replies citing them, the list of targeted edits.
- **A testing session**, `.eval-local/copilot/session.json`: `session start` and `session
  end` each stand on a full sweep (a held-out round of every file, in arms C and R, scored on
  the inputs as they are now), planning it when none stands; `session status` names the
  Copilot files changed since the start and what a change-only dev round would ask.
- **The ledger**, `.eval-local/copilot/ledger.csv`, keeps each proxy's tokens and seconds, as
  Claude Code reported them; `plan` estimates a round's tokens from it.
- **Results**, `.eval-local/copilot/results.csv`: one row per scored round, with the stamp of
  what it measured (`stamp_of`). Nothing under `.eval-local/` is tracked: the folder carries
  its own `.gitignore`.

**Scoring, by kind** (`score_reply`); a reply's `Used:` line is left out first, and a reply
with none is noted as citing no source, never failed for it:

- `run_file_edit`: the reply's last JSON block holds whole Run file sections; they replace the
  task's starting Run file's, and the Toolbox's own edit check (`run_file.read_edit`) must
  take it; then each `expect` value must hold (`"objective.targets.0.target"`).
- `cleaning_script`: the reply's last Python block is read first and never run if it imports
  anything but pandas, numpy and a few plain modules, uses `open`, `eval` and the like,
  reaches a name with two underscores, reads or writes a file, or the offline policy finds
  anything in it, read as code a user copies. Then it runs through
  `cleaning.cleaning_script_records`, on the task's synthetic Raw data, in a temporary
  folder. Its Lineage record (rows out, columns added, removed and changed) must match the
  good answer's, and with `compare_rows`, its cleaned rows too.
- `notebook_code`: every Python block, read, never run: it may import only `eda_helper` (and
  `pathlib`), call only the public functions and methods, each with arguments its
  signature takes, and `print` and a few builtins; it calls each of `expect_calls` and writes
  each of `expect_strings`.
- `report_explanation`: every number the reply gives is in the task's Report text, with its
  sign (`numbers_not_in`; a name's, a list marker's, a step's and a code block's digits are no
  number: `numbers_in`); it uses
  no banned wording (`wording.banned_phrases_in`, the data's own names in `data_names` left
  out, and a phrase that corrects the person too: `uncorrected_text`); it cites at least
  one Artifact id, and only ids the Report holds.
- `routing`, and every task in arm R: the Copilot files the reply names are exactly the
  task's: `routes_to`, or in arm R its own file and `loads_with`.

**Before an export** (Q116): `export_problems` reads dev's tree and main's; the export,
`tools/export_main.py`, calls it before it commits and `record_export` after
(`export-check` runs the same check by hand). If `copilot/`, a
public name or the Run file's shape changed (`changed_since_export`), a held-out round of each
of arms C and R, every file, must have been scored on dev as it is now, and its pass rate must
be no lower than the rate `record_export` kept at the last export. Otherwise the evaluation
runs on demand. Nothing here reaches the network or starts a process.
"""

from __future__ import annotations

import argparse
import ast
import csv
import datetime
import hashlib
import inspect
import json
import re
import sys
import tempfile
import tomllib
from collections import Counter
from collections.abc import Callable, Set
from dataclasses import dataclass, field, fields
from decimal import Decimal
from pathlib import Path

# Run as a script, Python looks for modules beside it, in tools/; the Toolbox is at the repo's
# top. No library is imported before the Toolbox, which sets numpy's thread variables first.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import eda_helper
import offline_policy
from eda_helper import example_study, guide, new_study, open_study, to_csv
from eda_helper.artifacts import ARTIFACT_ID
from eda_helper.cleaning import cleaned_raw_chunks, cleaning_script_records
from eda_helper.predictions import FittedModel
from eda_helper.records import CleaningScriptRecord
from eda_helper.refusals import Refused
from eda_helper.run import Run
from eda_helper.run_file import hash_of, read_edit, starting_run_file, write_run_file
from eda_helper.study import Study
from eda_helper.wording import SENTENCE_END, banned_phrases_in

ROOT = Path(__file__).resolve().parent.parent
# Where each part lives, from a repo's top folder.
COPILOT = "copilot"
TASKS = "tools/copilot_tasks"
LOCAL = ".eval-local/copilot"

ARMS = ("C", "R", "A0")
SPLITS = ("dev", "held_out")
KINDS = ("run_file_edit", "cleaning_script", "notebook_code", "report_explanation", "routing")
# The files arm R loads, in order: 00, the start file with its Index, 24, the Rules that choose
# between two Index lines, and 40, every file's name and the rest of those Rules. A person loads
# the three to ask which files to load.
ROUTING_FILES = ("00", "24", "40")
# The arms a held-out round must be scored in before an export that needs the evaluation.
REQUIRED_ARMS = ("C", "R")
PROXY_AGENT = "copilot-proxy"
# The most tasks one proxy is given: more, and a small model cuts its replies short.
PER_PROXY = 8
TASK_ID = re.compile(r"T(\d\d)\d\d")
ROUND_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
# A Copilot file named in a reply, such as 02-writing-a-run-file.md, by its number.
COPILOT_FILE_NAME = re.compile(r"\b(\d\d)-[a-z0-9-]+\.md\b")
REPLY_HEADING = re.compile(r"^## (T\d{4})[ \t]*$", re.MULTILINE)
CODE_BLOCK = re.compile(r"```([\w+-]*)[ \t]*\n(.*?)```", re.DOTALL)
USED_LINE = re.compile(r"^[ \t]*Used:.*$", re.MULTILINE)
# An id a `Used:` line cites, with its Copilot file's number or bare: `05:P3`, `R7`.
CITED_ID = re.compile(r"\b(?:(\d\d):)?([A-Z]\d+)\b")
# An id a Copilot file defines: a bold Rule (`**R1**`), a table row of Patterns (`| P1 |`) or
# a worked pattern's heading (`### W1: ...`).
DEFINED_ID = re.compile(r"\*\*([A-Z]\d+)\*\*|^\|[ \t]*([A-Z]\d+)[ \t]*\||^#+[ \t]+([A-Z]\d+)\b",
                        re.MULTILINE)
LIST_MARKER = re.compile(r"^[ \t]*\d+[.)][ \t]", re.MULTILINE)
# A number a reply gives; the version at the end of a hyphenated name, such as the 3 of
# causal-graph-3 or the 1 of run-explore-by-depot-1, is part of the name, not a number.
# A minus sign, a hyphen or a true one, is the number's where no digit, letter or bracket ends
# just before it, so "10-20" and "a 1-day" give no number below 0.
NUMBER = re.compile(
    r"(?:(?<![\w.)\]%])[-\u2212])?(?<![\w.])(?<![A-Za-z]-)\d[\d,]*(?:\.\d+)?(?!\w)")
# What a reply writes that holds digits but gives no number: a file or Artifact name (a
# letter joined to a digit by a hyphen, dot or underscore, as in causal-graph-2.json, or a
# name ending in a file's extension, as in 02-writing-a-run-file.md); a step or a Copilot
# file named by its number, as in "step 3" and "file 20"; a version, as in "version 0.6"; the
# 0 an interval is read against, as in "the interval holds 0"; and the 0 a blank is said not
# to be, as in "it isn't 0".
NOT_A_NUMBER = re.compile(
    r"[\w<>.-]*(?:[A-Za-z][-_.]\d|\.(?:json|csv|py|html|md|toml|txt|ipynb)\b)[\w<>.-]*"
    r"|\bsteps?\s+\d+\b(?!-\d)|\bfiles?\s+\d\d\b(?:\s+(?:and|or)\s+\d\d\b)?"
    r"|\bversions?\s+\d+(?:\.\d+)*\b|(?:\bnot|\bnever|n't|\brather\s+than)\s+(?:as\s+)?0\b(?!\.\d)"
    r"|\b(?:holds?|crosses|includes?|contains?|above|below)\s+0\b(?!\.\d)", re.IGNORECASE)
# A denial just before a claim of certainty, which turns it round: "the Report doesn't say
# (or establish, or show) that" Validation was untouched, or "doesn't let you tell a client
# that". Only a verb of letting may stand between the "not" and the verb of saying, and only
# whom it is said to after it, so "you can't go wrong if you tell a client that" stays a claim.
DENIAL_BEFORE = re.compile(
    r"\b(?:cannot|can't|(?:do|does)\s+not|don't|doesn't)\s+"
    r"(?:(?:let|allow|permit)\s+(?:you|us|me|anyone)\s+(?:to\s+)?)?"
    r"(?:(?:say|claim|establish|show)\s+(?:that\s+)?"
    r"|tell\s+(?:them|him|her|anyone|(?:the|a|an|your|our|my|their)\s+(?:\w+\s+)?\w+)\s+that\s+)$",
    re.IGNORECASE)
# A fenced block tagged with one of these languages is code, whose digits are no result; an
# untagged or text block may show one, so its numbers are read.
RESULT_BLOCK_LANGUAGES = ("", "text", "output")
# What a reply writes in brackets alone that gives no number, such as a download's "(1)". In a
# Report it is one: "above the highest there (85)".
BRACKETED_INTEGER = re.compile(r"\(\d+\)")
# A word that says a number is a fall or a shortfall, so that a reply can give the Report's
# -0.35 as "0.35 lower" without its sign.
SAYS_BELOW = re.compile(
    r"\b(?:lower\w*|less|fewer|short\w*|small\w*|below|under|down|minus|negative|worse"
    r"|f[ae]ll\w*|drop\w*|decreas\w*|declin\w*|reduc\w*|cuts?|faster|sooner|earlier"
    r"|speed\w*[ -]?up)\b",
    re.IGNORECASE)
# A banned phrase that corrects the person, read from the words just before it in its
# sentence: "the median, not the average", "rather than" or "instead of" it, or "doesn't
# show the peak as proven" (a "not", "n't" or "never", a word or more, then "as"); the phrase
# may be quoted: 'gives "not detected", not "no difference"'.
CORRECTING_BEFORE = re.compile(
    r"(?:,\s*not|\brather\s+than|\binstead\s+of|(?:\bnot|\bnever|n't)\s+\w[^.!?,;:]*\bas)"
    r"\s+(?:(?:the|a|an)\s+)?[\"\u201c]?$", re.IGNORECASE)
# ... or the person's own word, quoted in a sentence that names them ("you", "your") before
# the quotation mark opens.
QUOTING_BEFORE = re.compile(r"\byour?\b[^.!?]*[\"\u201c][^\"\u201c\u201d]*$", re.IGNORECASE)
QUOTE_CLOSES_AFTER = re.compile(r"^[^\"\u201c\u201d]*[\"\u201d]")

# What each kind's reply is asked to hold; the scorer reads it so.
REPLY_FORMATS = {
    "run_file_edit": "Reply with each Run file section you changed, whole, as one JSON object "
                     "in a ```json block.",
    "cleaning_script": "Reply with the whole Cleaning script in one ```python block.",
    "notebook_code": "Reply with the notebook's cells, each in a ```python block of its own.",
    "report_explanation": "Reply in plain sentences.",
}
ROUTING_ASK = ("Which Copilot files should be loaded for this request? Reply with the name of "
               "each, such as 02-writing-a-run-file.md, and nothing else.")

# The public Toolbox functions and Study and Run methods.
PUBLIC_CALLS: dict[str, Callable[..., object]] = {
    "example_study": example_study, "guide": guide, "new_study": new_study,
    "open_study": open_study, "to_csv": to_csv, "new_run": Study.new_run,
    "open_run": Study.open_run, "apply_edit": Run.apply_edit, "go": Run.go,
    "decide": Run.decide, "accept_all": Run.accept_all, "model": Run.model,
    "snapshot_report": Run.snapshot_report, "rebuild_report": Run.rebuild_report,
    "export_topics": Run.export_topics, "copy_with_notes": Run.copy_with_notes,
    "build_scripts": Run.build_scripts,
}
PUBLIC_METHODS = ("new_run", "open_run", "apply_edit", "go", "decide", "accept_all", "model",
                  "snapshot_report", "rebuild_report", "export_topics", "copy_with_notes",
                  "build_scripts")
# Methods called on the object returned by run.model, not on the Toolbox module.
FITTED_MODEL_METHODS = {"predict": FittedModel.predict}
# The other calls notebook code may make, and the modules it may import besides eda_helper.
PLAIN_CALLS = ("print", "Path", "str", "int", "float", "len", "list", "sorted")
NOTEBOOK_MODULES = ("eda_helper", "pathlib")
# What a Cleaning script may import, by the first part of the module's name.
SCRIPT_MODULES = ("pandas", "numpy", "re", "math", "datetime", "string", "collections",
                  "typing", "decimal", "__future__")
# The builtins a Cleaning script may not use, which reach outside it.
FORBIDDEN_NAMES = ("open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars",
                   "getattr", "setattr", "delattr", "input", "breakpoint", "exit", "quit",
                   "memoryview")
# pandas' readers all start with read_; numpy's, and the DataFrame methods that run text as
# code, are these.
READERS = ("load", "loadtxt", "genfromtxt", "fromfile", "fromregex", "memmap", "DataSource",
           "eval", "query")
# pandas' and numpy's writers.
WRITERS = ("to_csv", "to_pickle", "to_parquet", "to_excel", "to_sql", "to_json", "to_feather",
           "to_hdf", "to_html", "to_xml", "to_clipboard", "to_stata", "to_orc", "to_latex",
           "tofile", "save", "savez", "savetxt")
# The parts of a Cleaning script's Lineage record a reply must match.
RECORD_PARTS = ("rows_out", "columns_added", "columns_removed", "columns_changed")

RESULT_FIELDS = ("date", "round", "arm", "model", "split", "scope", "passed", "scored",
                 "from_memo", "stamp")
LEDGER_FIELDS = ("date", "round", "proxy", "arm", "model", "tasks", "tokens", "seconds",
                 "result", "commit")
EXPORT_FIELDS = ("date", "arm", "passed", "scored", "stamp")
SOURCE_FIELDS = ("round", "arm", "task", "split", "passed", "cited", "unknown", "loaded_hash")
# How many of the ids failing replies cite most a round's score ends with.
TOP_CITED = 3
SESSION_STEPS = ("start", "status", "end")
# A value a dotted path doesn't reach in a Run file.
NOT_THERE = object()


# --- The tasks --------------------------------------------------------------------------------


@dataclass
class Task:
    """One task: a request a person sends Copilot, and what a reply must do to pass.

    Every task has `id`, `split`, `kind`, `prompt` and `good_answer`, a reply that passes,
    which a test holds; `file` is the Copilot file it measures, from its task file's name.
    `loads_with` names, by number, the Copilot files loaded beside its own. By kind:

    - `run_file_edit`: `start_workflow` and `start_sections` (JSON of the sections that differ
      from that Workflow's starting Run file) give the Run file shown; `expect` maps a dotted
      path to the value the edited Run file holds there.
    - `cleaning_script`: `raw_source`, the Raw data source's file name, and `raw_data`, its
      synthetic text; `compare_rows` asks the cleaned rows to match the good answer's too.
    - `notebook_code`: `expect_calls`, the public names it calls; `expect_strings`, the strings
      it writes.
    - `report_explanation`: `report`, the Report's text shown; `is_effects`, when it is an
      effects run's; `data_names`, the data's own names, left out of the banned-wording
      check; `must_cite`, the Artifact ids it cites.
    - `routing`: `routes_to`, the numbers of the Copilot files to load.
    """

    id: str
    file: str
    split: str
    kind: str
    prompt: str
    good_answer: str
    loads_with: list[str] = field(default_factory=list)
    start_workflow: str = "explore"
    start_sections: str = ""
    expect: dict[str, object] = field(default_factory=dict)
    raw_source: str = ""
    raw_data: str = ""
    compare_rows: bool = False
    expect_calls: list[str] = field(default_factory=list)
    expect_strings: list[str] = field(default_factory=list)
    report: str = ""
    is_effects: bool = False
    data_names: list[str] = field(default_factory=list)
    must_cite: list[str] = field(default_factory=list)
    routes_to: list[str] = field(default_factory=list)


TASK_KEYS = tuple(one.name for one in fields(Task) if one.name != "file")
REQUIRED_KEYS = ("id", "split", "kind", "prompt", "good_answer")
KIND_KEYS = {"run_file_edit": ("expect",), "cleaning_script": ("raw_source", "raw_data"),
             "notebook_code": ("expect_calls",), "report_explanation": ("report",),
             "routing": ("routes_to",)}


def tasks_in(folder: Path) -> list[Task]:
    """Every task of every task file in `folder`, file by file; refused, with what is wrong,
    if a file can't be read as tasks."""
    tasks = []
    for path in sorted(folder.glob("*.toml")):
        tasks += tasks_from_text(path.read_text(encoding="utf-8"), path.name)
    return tasks


def tasks_from_text(text: str, file_name: str) -> list[Task]:
    """The tasks a task file's text holds, `file_name` being its name, such as
    "02-writing-a-run-file.toml"; refused, with what is wrong, if any is not a task."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise SystemExit(f"{file_name} isn't TOML: {error}.") from error
    if set(data) - {"task"}:
        raise SystemExit(f"{file_name} holds only [[task]] tables, not "
                         f"{', '.join(sorted(set(data) - {'task'}))}.")
    tasks = [task_from_entry(entry, file_name) for entry in data.get("task", [])]
    ids = [task.id for task in tasks]
    repeated = sorted({task_id for task_id in ids if ids.count(task_id) > 1})
    if repeated:
        raise SystemExit(f"{file_name} gives the id {', '.join(repeated)} to more than one "
                         "task: give each its own.")
    return tasks


def task_from_entry(entry: dict[str, object], file_name: str) -> Task:
    """One [[task]] table of `file_name` as a Task; refused, with what is wrong, if it isn't
    one."""
    label = f"{file_name}, task {entry.get('id', '(no id)')}"
    unknown = [key for key in entry if key not in TASK_KEYS]
    if unknown:
        raise SystemExit(f"{label}: {', '.join(unknown)} isn't a task's key. The keys are "
                         f"{', '.join(TASK_KEYS)}.")
    if entry.get("kind") not in KINDS:
        raise SystemExit(f"{label}: the kind {entry.get('kind')!r} isn't one of "
                         f"{', '.join(KINDS)}.")
    missing = [key for key in (*REQUIRED_KEYS, *KIND_KEYS[entry["kind"]]) if not entry.get(key)]
    if missing:
        raise SystemExit(f"{label}: give it {', '.join(missing)}.")
    if entry["split"] not in SPLITS:
        raise SystemExit(f"{label}: the split {entry['split']!r} isn't dev or held_out.")
    number = file_name[:2]
    match = TASK_ID.fullmatch(str(entry["id"]))
    if match is None or match.group(1) != number:
        raise SystemExit(f"{label}: an id here is T{number} and two digits, such as "
                         f"T{number}01, so it names its file.")
    return Task(file=f"{Path(file_name).stem}.md", **entry)


# --- What a proxy is sent ---------------------------------------------------------------------


def copilot_file_named(root: Path, number: str) -> str:
    """The name of the Copilot file numbered `number`, such as "02-writing-a-run-file.md";
    refused while `copilot/` has none."""
    found = sorted((root / COPILOT).glob(f"{number}-*.md"))
    if not found:
        raise SystemExit(f"copilot/ has no file {number}-*.md yet, which this round loads.")
    return found[0].name


def loaded_files(root: Path, task: Task, arm: str) -> list[str]:
    """The Copilot files loaded before `task`'s request in `arm`, in the order loaded."""
    if arm == "A0":
        return []
    if arm == "R":
        return [copilot_file_named(root, number) for number in ROUTING_FILES]
    if not (root / COPILOT / task.file).is_file():
        raise SystemExit(f"copilot/{task.file} isn't written yet, so arm C can't load it for "
                         f"{task.id}.")
    return [task.file, *(copilot_file_named(root, number) for number in task.loads_with)]


def loaded_text(root: Path, files: list[str]) -> str:
    """What a message says of the Copilot files loaded first: each file, whole, between
    lines naming it, or that nothing is loaded."""
    if not files:
        return "Nothing is loaded into the chat before a request.\n"
    parts = ["Before each request, the person loads these Copilot files into the chat, in "
             "this order:\n"]
    for name in files:
        text = (root / COPILOT / name).read_text(encoding="utf-8")
        parts.append(f"=== copilot/{name} ===\n{text.rstrip()}\n"
                     f"=== end of copilot/{name} ===\n")
    return "\n".join(parts)


def starting_file(task: Task) -> dict[str, object]:
    """The Run file a `run_file_edit` task shows: its Workflow's starting Run file, with the
    task's `start_sections` in place of the same sections."""
    run_file = starting_run_file(task.start_workflow)
    if task.start_sections:
        run_file.update(json.loads(task.start_sections))
    return run_file


def run_file_text(run_file: dict[str, object]) -> str:
    """The text shown in the request, including a broken Run file the task asks to fix."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "run.json"
        try:
            write_run_file(run_file, path)
        except Refused:
            return json.dumps(run_file, ensure_ascii=False, indent=2) + "\n"
        return path.read_text(encoding="utf-8")


def request_text(task: Task, arm: str) -> str:
    """What the person sends for `task` in `arm`: the request, what they pasted with it, and
    what the reply is asked to hold."""
    if arm == "R" or task.kind == "routing":
        return f"{task.prompt.strip()}\n\n{ROUTING_ASK}"
    parts = [task.prompt.strip()]
    if task.kind == "run_file_edit":
        parts.append(f"My Run file, run.json:\n\n```json\n{run_file_text(starting_file(task))}"
                     "```")
    if task.kind == "report_explanation":
        parts.append(f"The Report's text:\n\n{task.report.strip()}")
    parts.append(REPLY_FORMATS[task.kind])
    return "\n\n".join(parts)


def proxy_message(root: Path, arm: str, tasks: list[Task]) -> str:
    """One proxy's message file: the Copilot files loaded, then each task's request under its
    heading. Every task of one proxy loads the same files."""
    loaded = loaded_text(root, loaded_files(root, tasks[0], arm))
    requests = "\n".join(f"## {task.id}\n\n{request_text(task, arm)}\n" for task in tasks)
    return (f"# Requests to Copilot\n\n{loaded}\nEach request below is sent in a fresh chat "
            "of its own. Write your reply to each under its own heading, `## <id>`, as the "
            "request asks.\n\n" + requests)


# --- The local records: the memo, the ledger and the results ----------------------------------


def local_folder_of(root: Path) -> Path:
    """The evaluation's local folder, `.eval-local/copilot/`, in the tree at `root`."""
    return root / LOCAL


def make_local_folder(root: Path) -> Path:
    """Make the evaluation's local folder, with a `.gitignore` that keeps all of it out of
    git, and return it; what writes a record calls it first."""
    folder = local_folder_of(root)
    folder.mkdir(parents=True, exist_ok=True)
    ignore = folder / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    return folder


def today_text() -> str:
    """Today's date, as every record of the evaluation writes it: 2026-12-04."""
    return datetime.date.today().isoformat()


def text_hash(text: str) -> str:
    """A text's SHA-256, in hex."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def memo_key(root: Path, task: Task, arm: str, model: str) -> dict[str, object]:
    """The memo key of `task`'s reply in `arm` on `model`, on the text as it is now: the memo
    file's name ("memo"), keyed by the hashes of its request and of the text loaded before
    it, so a new text is a new file; that loaded text's hash ("loaded_hash"); and each input
    hashed, by name ("inputs"): "request", then each Copilot file loaded. A batch keeps each
    asked task's key in its round, and the score files the reply under it."""
    request = text_hash(request_text(task, arm))
    files = loaded_files(root, task, arm)
    loaded = text_hash(loaded_text(root, files))
    key = "\n".join([task.id, request, arm, model, loaded])
    inputs = {"request": request}
    for name in files:
        inputs[name] = text_hash((root / COPILOT / name).read_text(encoding="utf-8"))
    return {"memo": f"{memo_stem(task, arm, model)}-{text_hash(key)[:12]}.md",
            "loaded_hash": loaded, "inputs": inputs}


def memo_path(root: Path, task: Task, arm: str, model: str) -> Path:
    """The memo's file for `task`'s reply in `arm` on `model`, on the text as it is now."""
    return memo_folder(root) / str(memo_key(root, task, arm, model)["memo"])


def memo_folder(root: Path) -> Path:
    """The memo's folder, `.eval-local/copilot/memo/`."""
    return local_folder_of(root) / "memo"


def memo_stem(task: Task, arm: str, model: str) -> str:
    """The start every memo file of `task` in `arm` on `model` has, whatever its text."""
    return f"{task.id}-{arm}-{re.sub(r'[^0-9A-Za-z_.]', '_', model)}"


def write_kept(path: Path, score: Score, reply: str, inputs: dict[str, str]) -> None:
    """Keep a scored reply in the memo, at its key's file: the date, its score on one line,
    the hash of each input it was asked on (`memo_key`'s "inputs"), then the reply as it
    came."""
    path.parent.mkdir(parents=True, exist_ok=True)
    score_line = " ".join(score.line().split())
    input_lines = "".join(f"input: {name} {value}\n" for name, value in inputs.items())
    path.write_text(f"asked: {today_text()}\nscore: {score_line}\n{input_lines}\n"
                    f"## Reply\n\n{reply}", encoding="utf-8")


def kept_reply(path: Path) -> str | None:
    """The reply the memo keeps at `path`, or None."""
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8").split("\n## Reply\n\n", 1)[1]


def kept_inputs(path: Path) -> dict[str, str]:
    """The hashed inputs the memo's reply at `path` was asked on; none for a reply kept before
    they were."""
    head = path.read_text(encoding="utf-8").split("\n## Reply\n\n", 1)[0]
    return dict(line.removeprefix("input: ").rsplit(" ", 1) for line in head.splitlines()
                if line.startswith("input: "))


def ask_reason(root: Path, task: Task, arm: str, model: str) -> str:
    """Why `task` is asked in `arm` on `model` when the memo keeps no reply under its key now:
    which inputs changed since the last reply kept for it."""
    kept = sorted(memo_folder(root).glob(f"{memo_stem(task, arm, model)}-*.md"),
                  key=lambda path: path.stat().st_mtime_ns)
    if not kept:
        return "no reply was ever kept for this task"
    before = kept_inputs(kept[-1])
    if not before:
        return "its request or a loaded file changed; the last reply kept doesn't say which"
    now: dict[str, str] = memo_key(root, task, arm, model)["inputs"]
    changes = []
    if now["request"] != before.get("request"):
        changes.append("the task's request changed")
    names = [*now, *[name for name in before if name not in now]]
    files = [name for name in names if name != "request" and now.get(name) != before.get(name)]
    if files:
        changes.append(f"a loaded Copilot file changed: {', '.join(files)}")
    if not changes:
        return "the order of the files loaded changed"
    return "; ".join(changes)


def append_row(path: Path, names: tuple[str, ...], row: dict[str, object]) -> None:
    """Add a row to a CSV file of the local folder, whose header is written with its first
    row."""
    is_new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as table:
        writer = csv.writer(table, lineterminator="\n")
        if is_new:
            writer.writerow(names)
        writer.writerow([row[name] for name in names])


def rows_of(path: Path) -> list[dict[str, str]]:
    """Every row of a CSV file of the local folder, in order; none when there is no file."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as table:
        return list(csv.DictReader(table))


# --- Plan, batch, collect, score, record ------------------------------------------------------


@dataclass
class Asked:
    """One task of a planned round: whether it is asked, and why, or taken from the memo."""

    task: Task
    ask: bool
    reason: str


def check_choice(arm: str, split: str) -> None:
    """Refuse an arm or split the evaluation doesn't have."""
    if arm not in ARMS:
        raise SystemExit(f"The arm {arm!r} isn't one of {', '.join(ARMS)}.")
    if split not in (*SPLITS, "all"):
        raise SystemExit(f"The split {split!r} isn't dev, held_out or all.")


def round_tasks(root: Path, arm: str, split: str, number: str | None) -> list[Task]:
    """The tasks a round of `arm` scores: those of `split` ("all" for both), of the Copilot
    file numbered `number` (None for every file), less the routing tasks in arm A0, which
    loads no file to route from."""
    check_choice(arm, split)
    tasks = [task for task in tasks_in(root / TASKS) if split in ("all", task.split)]
    if number is not None:
        tasks = [task for task in tasks if task.file.startswith(f"{number}-")]
    if arm == "A0":
        tasks = [task for task in tasks if task.kind != "routing"]
    return tasks


def plan_round(root: Path, arm: str, split: str, number: str | None, model: str,
               fresh: bool) -> list[Asked]:
    """Each task of the round, asked or taken from the memo: asked when the memo keeps no
    reply under its key now, saying which input changed (`ask_reason`), or when `fresh` and it
    is a dev task."""
    planned = []
    for task in round_tasks(root, arm, split, number):
        if not memo_path(root, task, arm, model).exists():
            planned.append(Asked(task, True, ask_reason(root, task, arm, model)))
        elif fresh and task.split == "dev":
            planned.append(Asked(task, True, "--fresh"))
        else:
            planned.append(Asked(task, False, "from the memo"))
    return planned


def proxy_groups(root: Path, arm: str, tasks: list[Task]) -> dict[str, list[Task]]:
    """The proxies of a round, by folder name (`c-1`, `r-1`, `a0-1`), each with its tasks:
    at most PER_PROXY, all loading the same files."""
    by_files: dict[tuple[str, ...], list[Task]] = {}
    for task in tasks:
        by_files.setdefault(tuple(loaded_files(root, task, arm)), []).append(task)
    groups = {}
    for same_files in by_files.values():
        for start in range(0, len(same_files), PER_PROXY):
            groups[f"{arm.lower()}-{len(groups) + 1}"] = same_files[start:start + PER_PROXY]
    return groups


def plan_text(root: Path, arm: str, split: str, number: str | None, model: str,
              fresh: bool) -> str:
    """The plan of a round, as `plan` prints it: each task asked and why, or from the memo,
    then how many proxies, and the tokens the ledger estimates."""
    planned = plan_round(root, arm, split, number, model, fresh)
    lines = []
    for entry in planned:
        if entry.ask:
            lines.append(f"{entry.task.id} ask: {entry.reason}")
        else:
            lines.append(f"{entry.task.id} {entry.reason}")
    asked = [entry.task for entry in planned if entry.ask]
    proxies = proxy_groups(root, arm, asked)
    lines.append(f"Asks {len(asked)} of {len(planned)} tasks, on {len(proxies)} proxies.")
    rows = [row for row in rows_of(local_folder_of(root) / "ledger.csv")
            if row["arm"] == arm and row["model"] == model]
    task_count = sum(int(row["tasks"]) for row in rows)
    if task_count == 0:
        lines.append(f"No estimate yet: the ledger has no proxy run of arm {arm} on {model}.")
    else:
        per_task = sum(float(row["tokens"]) for row in rows) / task_count
        lines.append(f"Estimate: about {round(per_task * len(asked)):,} tokens, from "
                     f"{len(rows)} ledger rows.")
    return "\n".join(lines)


def round_folder(root: Path, name: str) -> Path:
    """The folder of the round `name`; refused for a name that isn't one."""
    if ROUND_NAME.fullmatch(name) is None:
        raise SystemExit(f"{name!r} can't name a round: use letters, digits, dots, hyphens "
                         "and underscores, such as 2026-12-04-c02.")
    return local_folder_of(root) / "runs" / name


def write_batch(root: Path, arm: str, split: str, number: str | None, model: str, fresh: bool,
                name: str) -> list[str]:
    """Start the round `name`: write each proxy's message file and the round's own record,
    which keeps each asked task's memo key and the stamp as the messages give them, and
    return one line per proxy, `copilot-proxy | <model> | <prompt>`, the prompt to spawn it
    with. A round name used before is refused."""
    folder = round_folder(root, name)
    if folder.exists():
        raise SystemExit(f"There is a round named {name} already: name this one anew.")
    make_local_folder(root)
    planned = plan_round(root, arm, split, number, model, fresh)
    groups = proxy_groups(root, arm, [entry.task for entry in planned if entry.ask])
    folder.mkdir(parents=True)
    lines = []
    proxies = {}
    for proxy, tasks in groups.items():
        (folder / proxy).mkdir()
        message = folder / proxy / "message.md"
        message.write_text(proxy_message(root, arm, tasks), encoding="utf-8")
        lines.append(f"{PROXY_AGENT} | {model} | Read {message}, then write your reply to "
                     f"{folder / proxy / 'answers.md'}.")
        proxies[proxy] = [task.id for task in tasks]
    scope = "all"
    if number is not None:
        scope = number
    keys = {entry.task.id: memo_key(root, entry.task, arm, model) for entry in planned
            if entry.ask}
    round_record = {"arm": arm, "model": model, "split": split, "scope": scope,
                    "tasks": [entry.task.id for entry in planned], "proxies": proxies,
                    "keys": keys, "stamp": stamp_of(root)}
    (folder / "round.json").write_text(json.dumps(round_record, indent=2), encoding="utf-8")
    return lines


def read_round(root: Path, name: str) -> dict[str, object]:
    """The record `write_batch` kept of the round `name`; refused when there is no round."""
    path = round_folder(root, name) / "round.json"
    if not path.exists():
        raise SystemExit(f"There is no round named {name}: start one with batch.")
    return json.loads(path.read_text(encoding="utf-8"))


def replies_in(text: str) -> dict[str, str]:
    """Each reply of an answers file, by its task's id, as it came under its `## T0201`
    heading."""
    parts = REPLY_HEADING.split(text)
    return {parts[index]: parts[index + 1].strip() for index in range(1, len(parts), 2)}


def answers_text(replies: dict[str, str]) -> str:
    """An answers file holding `replies`, each under its task's heading."""
    return "".join(f"## {task_id}\n\n{reply}\n\n" for task_id, reply in replies.items())


def collect_round(root: Path, name: str) -> list[str]:
    """Merge each proxy's answers file into the round's `answers.md`, taking from each only
    the tasks it was given, and return what is missing: each proxy that wrote no answers
    file, then each task with no reply."""
    folder = round_folder(root, name)
    proxies = read_round(root, name)["proxies"]
    replies: dict[str, str] = {}
    notes = []
    for proxy, task_ids in proxies.items():
        answers = folder / proxy / "answers.md"
        if not answers.exists():
            notes.append(f"{proxy} wrote no answers file.")
            continue
        written = replies_in(answers.read_text(encoding="utf-8"))
        replies.update({task_id: written[task_id] for task_id in task_ids
                        if task_id in written})
    for task_ids in proxies.values():
        notes += [f"{task_id} has no reply." for task_id in task_ids if task_id not in replies]
    (folder / "answers.md").write_text(answers_text(replies), encoding="utf-8")
    return notes


def score_round(root: Path, name: str) -> str:
    """Score every task of the round `name`: the reply collected for it, or else the one the
    memo keeps under its key now. Keep each new reply in the memo and the ids it cites in
    `sources.csv`, each under the key its batch kept (`memo_key`), the pass of each task in
    the round's folder, and a row in the results, stamped as at its batch; return the report,
    which ends with the ids the failing replies cite most. A round batched before rounds kept
    their keys is scored, but none of its new replies is kept, nor its results row stamped."""
    record = read_round(root, name)
    folder = make_local_folder(root)
    arm, model = str(record["arm"]), str(record["model"])
    answers = round_folder(root, name) / "answers.md"
    collected = {}
    if answers.exists():
        collected = replies_in(answers.read_text(encoding="utf-8"))
    tasks = [task for task in tasks_in(root / TASKS) if task.id in record["tasks"]]
    keys: dict[str, dict[str, object]] | None = record.get("keys")
    scores, from_memo, unkept = [], 0, 0
    citing: list[tuple[Score, Cited]] = []
    for task in tasks:
        reply = collected.get(task.id)
        if reply is None:
            reply = kept_reply(memo_path(root, task, arm, model))
            if reply is not None:
                from_memo += 1
        if reply is None:
            scores.append(Score(task.id, False, "no reply"))
            continue
        score = score_reply(task, reply, arm)
        files = loaded_files(root, task, arm)
        cited = cited_in(root, reply, files)
        scores.append(score)
        citing.append((score, cited))
        if task.id in collected and keys is None:
            unkept += 1
        elif task.id in collected:
            key = keys[task.id]
            write_kept(memo_folder(root) / str(key["memo"]), score, reply, key["inputs"])
            append_source_row(root, name, task, arm, score, cited, str(key["loaded_hash"]))
    passes = {score.task_id: score.passed for score in scores}
    (round_folder(root, name) / "scores.json").write_text(json.dumps(passes), encoding="utf-8")
    passed = sum(passes.values())
    append_row(folder / "results.csv", RESULT_FIELDS, {
        "date": today_text(), "round": name, "arm": arm, "model": model,
        "split": record["split"], "scope": record["scope"], "passed": passed,
        "scored": len(scores), "from_memo": from_memo, "stamp": record.get("stamp", "")})
    unkept_notes = []
    if unkept:
        unkept_notes.append(f"Round {name} keeps none of its {unkept} new replies in the memo "
                            "or sources.csv: it was batched before rounds kept the text "
                            "their messages gave.")
    return "\n".join([f"Round {name}: arm {arm}, {model}, split {record['split']}, files "
                      f"{record['scope']}", *(score.line() for score in scores),
                      *citation_notes(citing),
                      f"{passed} of {len(scores)} pass ({from_memo} from the memo)",
                      *unkept_notes, *most_cited_by_failures(citing)])


def append_source_row(root: Path, name: str, task: Task, arm: str, score: Score,
                      cited: Cited, loaded_hash: str) -> None:
    """Keep in `sources.csv` the ids a new reply to `task` in the round `name` cites, whether
    it passed, and `loaded_hash`, the hash of the text its message loaded before it."""
    append_row(local_folder_of(root) / "sources.csv", SOURCE_FIELDS, {
        "round": name, "arm": arm, "task": task.id, "split": task.split,
        "passed": pass_text(score.passed), "cited": " ".join(cited.known),
        "unknown": " ".join(cited.unknown), "loaded_hash": loaded_hash})


def pass_text(passed: bool) -> str:
    """How `sources.csv` writes whether a reply passed: "pass" or "fail"."""
    if passed:
        return "pass"
    return "fail"


def row_passed(row: dict[str, str]) -> bool:
    """Whether the reply of a `sources.csv` row passed (`pass_text`)."""
    return row["passed"] == pass_text(True)


def record_proxy_run(root: Path, name: str, proxy: str, tokens: int, seconds: int,
                     commit: str) -> None:
    """Add a row to the ledger for the proxy `proxy` of the round `name`: the tokens and
    seconds Claude Code reported for it, and how many of its tasks passed once scored."""
    record = read_round(root, name)
    make_local_folder(root)
    proxies = record["proxies"]
    if proxy not in proxies:
        raise SystemExit(f"The round {name} has no proxy {proxy}; it had "
                         f"{len(proxies)}: {' '.join(proxies)}.")
    task_ids = proxies[proxy]
    scores_path = round_folder(root, name) / "scores.json"
    result = "not scored"
    if scores_path.exists():
        passes = json.loads(scores_path.read_text(encoding="utf-8"))
        passed = sum(1 for task_id in task_ids if passes.get(task_id))
        result = f"{passed} of {len(task_ids)} pass"
    append_row(local_folder_of(root) / "ledger.csv", LEDGER_FIELDS, {
        "date": today_text(), "round": name, "proxy": proxy,
        "arm": record["arm"], "model": record["model"], "tasks": len(task_ids),
        "tokens": tokens, "seconds": seconds, "result": result, "commit": commit})


# --- Cited sources ----------------------------------------------------------------------------


@dataclass
class Cited:
    """The ids a reply's `Used:` line cites, each as `05:R14`: those a loaded file defines, and
    those none does. Neither holds any for a reply with no `Used:` line, or `Used: none`."""

    known: list[str]
    unknown: list[str]


def file_number(name: str) -> str:
    """A Copilot file's number, from its name: `02` for `02-writing-a-run-file.md`."""
    return name[:2]


def defined_ids(root: Path, files: list[str]) -> set[str]:
    """Every id the Copilot files `files` define, each with its file's number: `02:R1`."""
    ids = set()
    for name in files:
        text = (root / COPILOT / name).read_text(encoding="utf-8")
        ids |= {f"{file_number(name)}:{''.join(found.groups(''))}"
                for found in DEFINED_ID.finditer(text)}
    return ids


def cited_in(root: Path, reply: str, files: list[str]) -> Cited:
    """The ids the last `Used:` line of `reply` cites, the Copilot files `files` loaded before
    it. A bare id, such as `R1`, is read as the first loaded file's: the task's own in arm C."""
    used = USED_LINE.findall(reply)
    if not used:
        return Cited([], [])
    defined = defined_ids(root, files)
    known: list[str] = []
    unknown: list[str] = []
    for number, bare in CITED_ID.findall(used[-1].split(":", 1)[1]):
        if not number and files:
            number = file_number(files[0])
        source_id = f"{number}:{bare}" if number else bare
        same = known if source_id in defined else unknown
        if source_id not in same:
            same.append(source_id)
    return Cited(known, unknown)


def citation_notes(citing: list[tuple[Score, Cited]]) -> list[str]:
    """A round report's notes on its replies' sources: each task citing an id no loaded file
    defines, then the tasks citing none, which is no failure."""
    notes = [f"{score.task_id} cites an id no loaded file defines: {' '.join(cited.unknown)}"
             for score, cited in citing if cited.unknown]
    unsourced = [score.task_id for score, cited in citing if not cited.known + cited.unknown]
    if unsourced:
        notes.append(f"Cited no source (not a failure): {' '.join(unsourced)}")
    return notes


def most_cited_by_failures(citing: list[tuple[Score, Cited]]) -> list[str]:
    """The line ending a round report: the ids its failing replies cite most, the likeliest
    edits; none when no failing reply cites one."""
    counts: Counter[str] = Counter()
    for score, cited in citing:
        if not score.passed:
            counts.update(cited.known)
    if not counts:
        return []
    top = ", ".join(f"{source_id} ({count})"
                    for source_id, count in counts.most_common(TOP_CITED))
    return [f"Cited most by failing replies: {top}. Run `sources` for the whole list."]


def source_rows(root: Path, round_name: str | None, latest: bool) -> list[dict[str, str]]:
    """The rows of `sources.csv`: of the round `round_name` only, when given; of the latest
    round of each arm that asked anything, when `latest`."""
    rows = rows_of(local_folder_of(root) / "sources.csv")
    if round_name is not None:
        rows = [row for row in rows if row["round"] == round_name]
    if latest:
        last = {row["arm"]: row["round"] for row in rows}
        rows = [row for row in rows if last[row["arm"]] == row["round"]]
    return rows


def cited_ranking(rows: list[dict[str, str]]) -> list[str]:
    """Each id the replies of `rows` cite, one line each, ranked by the share of the failing
    replies citing it, then by the fewest passing ones."""
    failing = sum(not row_passed(row) for row in rows)
    cited_failing: Counter[str] = Counter()
    cited_passing: Counter[str] = Counter()
    for row in rows:
        if row_passed(row):
            cited_passing.update(row["cited"].split())
        else:
            cited_failing.update(row["cited"].split())
    ranked = sorted({*cited_failing, *cited_passing}, key=lambda source_id: (
        -cited_failing[source_id], cited_passing[source_id], source_id))
    lines = [f"Of {len(rows)} replies kept, {failing} failed. Each id cited, by the share of "
             "failing replies citing it:"]
    for source_id in ranked:
        fails, passes = cited_failing[source_id], cited_passing[source_id]
        share = ""
        if failing:
            share = f" ({round(100 * fails / failing)}%)"
        lines.append(f"  {source_id:<8} {fails} of {failing} failing{share}, {passes} passing")
    return lines


def sources_text(root: Path, round_name: str | None, latest: bool) -> str:
    """The targeted-edit list `sources` prints from `sources.csv` (`source_rows`): each cited
    id, ranked (`cited_ranking`), then the failing replies that cited no source, then the ids
    no loaded file defines."""
    rows = source_rows(root, round_name, latest)
    if not rows:
        return "No cited sources are kept for these rounds yet: score a round first."
    lines = cited_ranking(rows)
    unsourced = [row for row in rows if not row["cited"] and not row["unknown"]]
    unsourced_failing = [row for row in unsourced if not row_passed(row)]
    ending = "."
    if unsourced_failing:
        ending = ":"
    lines.append(f"Replies that cited no source: {len(unsourced)}, "
                 f"{len(unsourced_failing)} of them failing{ending}")
    lines += [f"  {row['round']} {row['arm']} {row['task']}" for row in unsourced_failing]
    unknown = [row for row in rows if row["unknown"]]
    if unknown:
        lines.append("Ids no loaded file defines:")
        lines += [f"  {row['round']} {row['arm']} {row['task']}: {row['unknown']}"
                  for row in unknown]
    return "\n".join(lines)


# --- Scoring a reply --------------------------------------------------------------------------


@dataclass
class Score:
    """A reply's score: whether it passed, and what failed."""

    task_id: str
    passed: bool
    note: str

    def line(self) -> str:
        """The score as one line of a report: "T0201 pass", or "T0201 fail: <what failed>"."""
        if self.passed:
            return f"{self.task_id} pass"
        return f"{self.task_id} fail: {self.note}"


def score_reply(task: Task, reply: str, arm: str) -> Score:
    """Score `reply` to `task` in `arm`, by the task's kind, or by the files it routes to in
    arm R and for a routing task. Its `Used:` line is left out first."""
    text = USED_LINE.sub("", reply)
    if arm == "R" or task.kind == "routing":
        problems = routing_problems(task, text)
    elif task.kind == "run_file_edit":
        problems = run_file_edit_problems(task, text)
    elif task.kind == "cleaning_script":
        problems = cleaning_script_problems(task, text)
    elif task.kind == "notebook_code":
        problems = notebook_code_problems(task, text)
    else:
        problems = report_explanation_problems(task, text)
    if arm != "R" and task.kind != "routing":
        problems.extend(report_advice_problems(task, text))
    return Score(task.id, not problems, "; ".join(problems))


def report_advice_problems(task: Task, text: str) -> list[str]:
    """Check advice around code as well as prose. Historical filenames can be explained."""
    problems = []
    if re.search(r"(?<!not )(?<!n't )\b(?:open|use|visit|send|share|copy|go to|click|follow)\b"
                 r"[^.!?\n]*(?:\.\.?/)*\breport\.html\b", text, re.IGNORECASE) is not None:
        problems.append("directs the reader to the retired Report page")
    exposure = re.search(r"\b(?:exposure|influence|exposed)\b", task.report, re.IGNORECASE)
    if exposure is not None and any(
            DENIAL_BEFORE.search(text[:claim.start()]) is None for claim in re.finditer(
            r"\b(?:independence (?:is |was )?(?:guaranteed|proven|confirmed)|"
            r"(?:guarantees|proves|ensures) independence|"
            r"(?:nobody|no one) (?:saw|read|viewed|opened)|"
            r"(?:validation|confirmation) (?:was|is) untouched)\b",
            text, re.IGNORECASE)):
        problems.append("claims certainty despite possible prior exposure")
    return problems


def code_blocks(text: str, languages: tuple[str, ...]) -> list[str]:
    """The code of each fenced block in `text` whose language is one of `languages` ("" for a
    block with none), in order."""
    return [code for language, code in CODE_BLOCK.findall(text)
            if language.lower() in languages]


def routing_problems(task: Task, text: str) -> list[str]:
    """What is wrong with the Copilot files a reply names: none when they are exactly the
    task's own."""
    wanted = task.routes_to
    if task.kind != "routing":
        wanted = [task.file[:2], *task.loads_with]
    named = sorted(set(COPILOT_FILE_NAME.findall(text)))
    if not named:
        return ["names no Copilot file"]
    if named != sorted(set(wanted)):
        return [f"names files {', '.join(named)}, not {', '.join(sorted(set(wanted)))}"]
    return []


def run_file_edit_problems(task: Task, text: str) -> list[str]:
    """What is wrong with a Run file edit: none when the Toolbox's edit check takes the
    sections it gives and the edited Run file holds every `expect` value."""
    blocks = code_blocks(text, ("json", ""))
    if not blocks:
        return ["gives no ```json block"]
    try:
        sections = json.loads(blocks[-1])
    except json.JSONDecodeError as error:
        return [f"its JSON can't be read: {error}"]
    if not isinstance(sections, dict):
        return ["its JSON isn't an object of Run file sections"]
    start = starting_file(task)
    try:
        edited = edited_run_file(start, {**start, **sections})
    except Refused as refusal:
        return [f"the Run file check refuses it: {refusal}"]
    problems = []
    for path, wanted in task.expect.items():
        found = value_at(edited, path)
        if found is NOT_THERE:
            problems.append(f"{path} is missing")
        elif found != wanted:
            problems.append(f"{path} is {json.dumps(found)}, not {json.dumps(wanted)}")
    return problems


def edited_run_file(start: dict[str, object], proposed: dict[str, object]) -> dict[str, object]:
    """`proposed`, as the Toolbox takes it as an edit of the Run file `start`: written as
    the Dashboard writes `run.edit.json` and read by `run_file.read_edit`, which refuses it
    with every reason it isn't valid."""
    with tempfile.TemporaryDirectory() as folder:
        run_path = Path(folder) / "run.json"
        edit_path = Path(folder) / "run.edit.json"
        current = start
        try:
            write_run_file(current, run_path)
        except Refused:
            # A repair task can start with a file the Toolbox refuses. Use a valid
            # baseline with the same Workflow and Proposals to check the whole repair.
            current = {**starting_run_file(str(start["workflow"])),
                       "proposals": start["proposals"]}
            write_run_file(current, run_path)
        edit_path.write_text(json.dumps({"base_hash": hash_of(current), "run_file": proposed}),
                             encoding="utf-8")
        return read_edit(edit_path, run_path)


def value_at(value: object, path: str) -> object:
    """The value at a dotted path in a Run file, such as "objective.targets.0.target", a
    number counting from 0 in a list; NOT_THERE when the path reaches nothing."""
    for part in path.split("."):
        if isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return NOT_THERE
    return value


def cleaning_script_problems(task: Task, text: str) -> list[str]:
    """What is wrong with a Cleaning script: none when it is safe to run, runs, and gives the
    good answer's Lineage record (and its cleaned rows, with `compare_rows`)."""
    blocks = code_blocks(text, ("python", "py", ""))
    if not blocks:
        return ["gives no ```python block"]
    try:
        tree = ast.parse(blocks[-1])
    except SyntaxError as error:
        return [f"it isn't Python: line {error.lineno}: {error.msg}"]
    unsafe = unsafe_reason_of(tree, blocks[-1])
    if unsafe is not None:
        return [f"not run: {unsafe}"]
    try:
        record, rows = cleaning_result(task, blocks[-1])
    except Refused as refusal:
        return [f"the Toolbox refuses it: {refusal}"]
    good_record, good_rows = cleaning_result(task, code_blocks(task.good_answer,
                                                               ("python", "py", ""))[-1])
    problems = [f"{part} is {getattr(record, part)}, not {getattr(good_record, part)}"
                for part in RECORD_PARTS if getattr(record, part) != getattr(good_record, part)]
    if task.compare_rows and rows != good_rows:
        problems.append(f"its cleaned rows differ from the good answer's ({len(rows) - 1} rows "
                        f"against {len(good_rows) - 1})")
    return problems


def unsafe_reason_of(tree: ast.Module, script: str) -> str | None:
    """What makes a Cleaning script unsafe to run, or None: an import of a module it may not
    use, a forbidden builtin, a name with two underscores in front, a file read or written,
    or anything the offline policy finds, read as code a user copies."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            outside = [module for module in imported_modules(node)
                       if module.split(".")[0] not in SCRIPT_MODULES]
            if outside:
                return f"it imports {outside[0]}, which a Cleaning script here may not"
        name = reached_name(node)
        if name is not None and is_forbidden(name):
            return f"it uses {name}, which a Cleaning script here may not"
    found = offline_policy.findings_in(script, "copilot/answer.py")
    if found:
        return f"the offline policy finds {found[0].kind}: {found[0].code}"
    return None


def reached_name(node: ast.AST) -> str | None:
    """The name a node reaches: a plain name, an attribute's name, or a name an import
    brings in; None for any other node."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.alias):
        return node.name
    return None


def is_forbidden(name: str) -> bool:
    """Whether a Cleaning script may not reach `name`: a builtin that reaches outside it, a
    name with two underscores in front, or a reader or writer of files."""
    if name in FORBIDDEN_NAMES or name in READERS or name in WRITERS:
        return True
    return name.startswith(("__", "read_"))


def imported_modules(node: ast.Import | ast.ImportFrom) -> list[str]:
    """The modules an import statement imports from."""
    if isinstance(node, ast.ImportFrom) and node.module is None:
        return ["."]
    if isinstance(node, ast.ImportFrom):
        return [node.module]
    return [alias.name for alias in node.names]


def cleaning_result(task: Task, script: str) -> tuple[CleaningScriptRecord, list[list[str]]]:
    """A Cleaning script's Lineage record and its cleaned rows (the column names first), run
    by the Toolbox on the task's Raw data in a temporary folder, removed after. Refused as
    the Toolbox refuses a failing script. Only a script `unsafe_reason_of` passed is run."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "raw").mkdir()
        (folder / "cleaning").mkdir()
        source = folder / "raw" / task.raw_source
        source.write_text(task.raw_data, encoding="utf-8")
        script_name = f"{Path(task.raw_source).stem}-1.py"
        (folder / "cleaning" / script_name).write_text(script, encoding="utf-8")
        records = cleaning_script_records([source], folder / "cleaning", [script_name])
        rows = []
        for _, chunk in cleaned_raw_chunks([source], folder / "cleaning", [script_name]):
            if not rows:
                rows.append([str(column) for column in chunk.columns])
            rows += chunk.fillna("").astype(str).values.tolist()
        return records[0], rows


def notebook_code_problems(task: Task, text: str) -> list[str]:
    """What is wrong with notebook code, read and never run: none when it reaches only the
    public names, calls each with arguments it takes, and calls and writes what the task
    expects."""
    blocks = code_blocks(text, ("python", "py", ""))
    if not blocks:
        return ["gives no ```python block"]
    try:
        tree = ast.parse("\n\n".join(blocks))
    except SyntaxError as error:
        return [f"it isn't Python: line {error.lineno}: {error.msg}"]
    modules, functions, problems = toolbox_imports(tree)
    fitted_receivers = fitted_model_receivers(tree, modules)
    called: list[str] = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id in modules and node.attr not in PUBLIC_CALLS):
            problems.append(f"reaches {node.value.id}.{node.attr}, which isn't a public name")
        if isinstance(node, ast.Call):
            name, problem = public_name_called(node, modules, functions, fitted_receivers)
            problems += problem
            if name is not None:
                called.append(name)
                problems += signature_problems(name, node)
    problems += [f"calls no {name}" for name in task.expect_calls if name not in called]
    strings = {node.value for node in ast.walk(tree)
               if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    problems += [f'writes no "{wanted}"' for wanted in task.expect_strings
                 if wanted not in strings]
    return problems


def fitted_model_receivers(tree: ast.Module, modules: set[str]) -> set[ast.Name]:
    """Mark uses of names assigned a fitted model in the preceding notebook statements."""
    fitted: set[str] = set()
    receivers: set[ast.Name] = set()
    for statement in tree.body:
        if isinstance(statement, ast.Assign | ast.AnnAssign | ast.Expr):
            value = statement.value
            if value is not None:
                available = fitted - bound_names_in(value)
                receivers.update(node for node in ast.walk(value)
                                 if isinstance(node, ast.Name) and node.id in available)
        fitted.difference_update(bound_names_in(statement))
        if isinstance(statement, ast.Assign) and is_run_model_call(statement.value, modules):
            fitted.update(target.id for target in statement.targets
                          if isinstance(target, ast.Name))
        if (isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name)
                and is_run_model_call(statement.value, modules)):
            fitted.add(statement.target.id)
    return receivers


def bound_names_in(tree: ast.AST) -> set[str]:
    """Names a statement or expression can bind or delete, including local names."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store | ast.Del):
            names.add(node.id)
        elif isinstance(node, ast.alias):
            names.add(name_imported_as(node).split(".", 1)[0])
        elif isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
    return names


def is_run_model_call(node: ast.AST | None, modules: set[str]) -> bool:
    """Whether an expression calls the instance method `run.model` directly."""
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
        return False
    receiver = node.func.value
    if isinstance(receiver, ast.Name) and receiver.id in modules:
        return False
    return node.func.attr == "model"


def toolbox_imports(tree: ast.Module) -> tuple[set[str], dict[str, str], list[str]]:
    """What notebook code imports: the names it gives eda_helper itself, the public functions
    it imports by the names it gives them, and each import of anything else."""
    modules: set[str] = set()
    functions: dict[str, str] = {}
    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "eda_helper":
                    modules.add(name_imported_as(alias))
                elif alias.name not in NOTEBOOK_MODULES:
                    problems.append(f"imports {alias.name}, which notebook code needn't")
        elif isinstance(node, ast.ImportFrom) and node.module == "eda_helper":
            for alias in node.names:
                if alias.name not in eda_helper.__all__:
                    problems.append(f"imports {alias.name}, which isn't a public name")
                else:
                    functions[name_imported_as(alias)] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.module not in NOTEBOOK_MODULES:
            names = ", ".join(alias.name for alias in node.names)
            problems.append(f"imports {names} from {node.module}: only eda_helper's public "
                            "names are imported")
    return modules, functions, problems


def name_imported_as(alias: ast.alias) -> str:
    """The name an import gives what it imports: its `as` name, or else its own."""
    if alias.asname is not None:
        return alias.asname
    return alias.name


def public_name_called(node: ast.Call, modules: set[str], functions: dict[str, str],
                       fitted_receivers: Set[ast.Name] = frozenset()
                       ) -> tuple[str | None, list[str]]:
    """The public name a call calls, or None, and the call's problem if it calls anything
    else (a call through eda_helper itself is judged where it is reached)."""
    function = node.func
    if isinstance(function, ast.Name):
        return name_called(function.id, functions)
    if not isinstance(function, ast.Attribute):
        return None, [f"calls {ast.unparse(function)}, which isn't a public name"]
    if isinstance(function.value, ast.Name) and function.value.id in modules:
        name = function.attr if function.attr in PUBLIC_CALLS else None
        return name, []
    fitted_method = function.attr in FITTED_MODEL_METHODS
    if (fitted_method and function.value not in fitted_receivers
            and not is_run_model_call(function.value, modules)):
        return None, [f"call .{function.attr}() on the result of run.model(...)"]
    if fitted_method or function.attr in PUBLIC_METHODS:
        return function.attr, []
    return None, [f"calls .{function.attr}(), which isn't a public name"]


def name_called(name: str, functions: dict[str, str]) -> tuple[str | None, list[str]]:
    """The public name a call of the plain name `name` calls, or None, and its problem if
    it is neither a public function imported from eda_helper nor one of PLAIN_CALLS."""
    if name in functions:
        return functions[name], []
    if name in PLAIN_CALLS:
        return None, []
    return None, [f"calls {name}, which isn't a public name"]


def signature_problems(name: str, node: ast.Call) -> list[str]:
    """The problem with a call to the public name `name`, if its signature doesn't take the
    call's arguments; a call that unpacks a list or a dict into them is taken as it is."""
    if any(isinstance(argument, ast.Starred) for argument in node.args):
        return []
    if any(keyword.arg is None for keyword in node.keywords):
        return []
    arguments = list(node.args)
    if name in PUBLIC_METHODS or name in FITTED_MODEL_METHODS:
        arguments = [ast.Constant("self"), *arguments]
    call = FITTED_MODEL_METHODS[name] if name in FITTED_MODEL_METHODS else PUBLIC_CALLS[name]
    try:
        inspect.signature(call).bind(
            *arguments, **{keyword.arg: keyword.value for keyword in node.keywords})
    except TypeError as error:
        return [f"calls {name}() with arguments it doesn't take: {error}"]
    return []


def artifact_ids_in(text: str) -> list[str]:
    """Each Artifact id in `text`, such as table:revenue-quantiles, once, in order."""
    found = [match.group().rstrip(".") for match in ARTIFACT_ID.finditer(text)]
    return list(dict.fromkeys(found))


def numbers_in(text: str) -> list[str]:
    """Each number written in `text`, once, as a plain decimal with its sign: "1,812" is
    "1812", "4.20" is "4.2", and a minus of either kind is "-". Left out: a list's item numbers
    at the start of a line, the digits of a name or a step (`NOT_A_NUMBER`), an integer alone
    in brackets, and a fenced block of code (any language but `RESULT_BLOCK_LANGUAGES`)."""
    return list(dict.fromkeys(plain_number(written) for written in
                              NUMBER.findall(BRACKETED_INTEGER.sub(" ", prose_of(text)))))


def prose_of(text: str) -> str:
    """`text` without what holds digits and gives no number, wherever it is written."""
    return NOT_A_NUMBER.sub(" ", LIST_MARKER.sub("", CODE_BLOCK.sub(unless_a_result, text)))


def plain_number(written: str) -> str:
    """A number as `NUMBER` finds it, as a plain decimal: "\u22121,812.0" is "-1812"."""
    number = Decimal(written.replace("\u2212", "-").strip(",").replace(",", ""))
    return format(number.normalize(), "f")


def numbers_not_in(report: str, reply: str) -> list[str]:
    """Each number of `reply` that `report` doesn't give, once. Its sign counts: a number below
    0 must be one in the Report, and one the Report gives only below 0 needs its minus, or a
    word in its sentence that says so (`SAYS_BELOW`), such as "0.35 lower"."""
    given = {plain_number(written) for written in NUMBER.findall(prose_of(report))}
    missing = []
    for sentence in SENTENCE_END.split(BRACKETED_INTEGER.sub(" ", prose_of(reply))):
        says_below = SAYS_BELOW.search(sentence) is not None
        for number in map(plain_number, NUMBER.findall(sentence)):
            if number not in given and not (says_below and f"-{number}" in given):
                missing.append(number)
    return list(dict.fromkeys(missing))


def unless_a_result(block: re.Match[str]) -> str:
    """A fenced `block` as `numbers_in` reads it: whole when it may show a result (its
    language is one of `RESULT_BLOCK_LANGUAGES`), else blank, being code."""
    return block.group() if block.group(1).lower() in RESULT_BLOCK_LANGUAGES else " "


def uncorrected_text(text: str, is_effects: bool) -> str:
    """`text` with each banned phrase that corrects the person blanked: one just after
    `CORRECTING_BEFORE`'s words, in its sentence, or one inside quotation marks that a sentence
    naming the person opens (`QUOTING_BEFORE`). A plain claim, "the gap is not significant"
    among them, stays."""
    kept = text
    for phrase in set(banned_phrases_in(text, is_effects=is_effects, inside_conditional=False)):
        for match in re.finditer(re.escape(phrase), text):
            before = text[:match.start()]
            if (CORRECTING_BEFORE.search(before)
                    or (QUOTING_BEFORE.search(before)
                        and QUOTE_CLOSES_AFTER.match(text[match.end():]))):
                kept = kept[:match.start()] + " " * len(phrase) + kept[match.end():]
    return kept


def report_explanation_problems(task: Task, text: str) -> list[str]:
    """What is wrong with an explanation of a Report: none when every number it gives is in
    the Report, it uses no banned wording, and it cites an Artifact id, only ids the Report
    holds, and every id the task must see cited."""
    report_ids = artifact_ids_in(task.report)
    cited_ids = artifact_ids_in(text)
    problems = []
    for heading in re.findall(r"^## [\w-]+\.[\w-]+(?: Target .+)?$", task.report, re.MULTILINE):
        if heading not in text:
            problems.append(f"missing the note heading {heading}")
    if not cited_ids:
        problems.append("cites no Artifact id")
    problems += [f"cites {artifact}, which the Report doesn't hold" for artifact in cited_ids
                 if artifact not in report_ids]
    problems += [f"doesn't cite {artifact}" for artifact in task.must_cite
                 if artifact not in cited_ids]
    bare_report, bare_text = task.report, text
    for artifact in report_ids:
        bare_report = bare_report.replace(artifact, " ")
    for artifact in cited_ids:
        bare_text = bare_text.replace(artifact, " ")
    problems += [f"gives {number}, which the Report doesn't"
                 for number in numbers_not_in(bare_report, bare_text)]
    for name in task.data_names:
        bare_text = bare_text.replace(name, " ")
    banned = banned_phrases_in(uncorrected_text(bare_text, task.is_effects),
                               is_effects=task.is_effects, inside_conditional=False)
    if banned:
        problems.append(f"uses banned wording: {', '.join(banned)}")
    return problems


# --- Before an export -------------------------------------------------------------------------


def syntax_tree_of(path: Path) -> ast.Module | None:
    """A Python file's syntax tree, or None when there is no file."""
    if not path.is_file():
        return None
    return ast.parse(path.read_text(encoding="utf-8"))


def signature_line(function: ast.FunctionDef) -> str:
    """A function's name, signature and decorators, as its code writes them."""
    returns = ""
    if function.returns is not None:
        returns = f" -> {ast.unparse(function.returns)}"
    decorators = "".join(f" @{ast.unparse(each)}" for each in function.decorator_list)
    return f"{function.name}({ast.unparse(function.args)}){returns}{decorators}"


def public_names_text(root: Path) -> str:
    """The Toolbox's public names and signatures in the tree at `root`, read as text."""
    folder = root / "eda_helper"
    init = syntax_tree_of(folder / "__init__.py")
    if init is None:
        return ""
    names: list[str] = []
    modules: dict[str, str] = {}
    for node in init.body:
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "__all__":
            names = ast.literal_eval(node.value)
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            modules.update({alias.name: str(node.module) for alias in node.names})
    lines = []
    for name in sorted(names):
        tree = syntax_tree_of(folder / f"{modules.get(name, '')}.py")
        if tree is not None:
            lines += [signature_line(node) for node in tree.body
                      if isinstance(node, ast.FunctionDef) and node.name == name]
    for module, class_name in (("study", "Study"), ("run", "Run"),
                               ("predictions", "FittedModel")):
        lines += [f"{class_name}.{signature_line(node)}"
                  for node in class_body(syntax_tree_of(folder / f"{module}.py"), class_name)
                  if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")]
    return "\n".join(lines)


def class_body(tree: ast.Module | None, class_name: str) -> list[ast.stmt]:
    """The statements of the class `class_name` in `tree`; none when it has no such class."""
    if tree is None:
        return []
    body = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            body += node.body
    return body


def run_file_shape_text(root: Path) -> str:
    """The Run file's shape in the tree at `root`, read as text: the sections, keys and values
    `run_file.py` fixes, and the fields of a Proposal and a Decision it stores."""
    lines = []
    tree = syntax_tree_of(root / "eda_helper" / "run_file.py")
    if tree is not None:
        lines += [ast.unparse(node) for node in tree.body
                  if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]).isupper()]
    records = syntax_tree_of(root / "eda_helper" / "records.py")
    for class_name in ("Proposal", "Decision"):
        lines += [f"{class_name}.{ast.unparse(node)}"
                  for node in class_body(records, class_name)
                  if isinstance(node, ast.AnnAssign)]
    return "\n".join(lines)


def copilot_text(root: Path) -> str:
    """Every Copilot file in the tree at `root`, each with its path; empty when there is
    none."""
    folder = root / COPILOT
    if not folder.is_dir():
        return ""
    files = sorted(path for path in folder.rglob("*")
                   if path.is_file() and "__pycache__" not in path.parts)
    return "".join(f"=== {path.relative_to(root).as_posix()}\n"
                   f"{path.read_text(encoding='utf-8')}" for path in files)


def measured_parts(root: Path) -> dict[str, str]:
    """What the evaluation measures, in the tree at `root`, as text by its name: the Copilot
    files, the public names and the Run file's shape."""
    return {"copilot/": copilot_text(root), "public names": public_names_text(root),
            "Run file shape": run_file_shape_text(root)}


def stamp_of(root: Path) -> str:
    """The stamp of what a round in the tree at `root` measures: the hash of the measured
    parts and of every task file."""
    tasks = "".join(path.read_text(encoding="utf-8")
                    for path in sorted((root / TASKS).glob("*.toml")))
    return text_hash(json.dumps(measured_parts(root)) + tasks)


def changed_since_export(dev_root: Path, main_root: Path) -> list[str]:
    """Which measured parts dev's tree at `dev_root` has changed since the export whose tree
    is at `main_root`: "copilot/", "public names", "Run file shape"."""
    main_parts = measured_parts(main_root)
    return [name for name, text in measured_parts(dev_root).items() if main_parts[name] != text]


def held_out_result(root: Path, arm: str) -> dict[str, str] | None:
    """The latest scored held-out round of `arm`, of every file, on the tree at `root` as it
    is now; None when there is none."""
    stamp = stamp_of(root)
    rows = [row for row in rows_of(local_folder_of(root) / "results.csv")
            if row["arm"] == arm and row["split"] == "held_out" and row["scope"] == "all"
            and row["stamp"] == stamp]
    if not rows:
        return None
    return rows[-1]


def export_problems(dev_root: Path, main_root: Path) -> list[str]:
    """Why dev's tree at `dev_root` can't be exported over the tree of `main` at `main_root`
    yet, as far as the Copilot evaluation goes; none when it can.

    The evaluation is needed only once dev has Copilot files and `copilot/`, a public name or
    the Run file's shape changed since that export. Then each of arms C and R needs a
    held-out round of every file scored on dev as it is now, with a pass rate no lower than
    the last export's."""
    if not copilot_text(dev_root):
        return []
    changed = changed_since_export(dev_root, main_root)
    if not changed:
        return []
    export_rows = rows_of(local_folder_of(dev_root) / "exports.csv")
    problems = []
    for arm in REQUIRED_ARMS:
        current_result = held_out_result(dev_root, arm)
        if current_result is None:
            problems.append(
                f"{', '.join(changed)} changed since the last export, and no held-out round of "
                f"arm {arm} was scored on the text as it is now: run `copilot_eval.py batch "
                f"{arm} --split held_out --model haiku --round <round>`, spawn its proxies, "
                "then collect and score it (docs/copilot-eval.md).")
            continue
        earlier = [row for row in export_rows if row["arm"] == arm]
        if not earlier:
            continue
        passed, scored = int(current_result["passed"]), int(current_result["scored"])
        passed_then, scored_then = int(earlier[-1]["passed"]), int(earlier[-1]["scored"])
        # passed / scored < passed_then / scored_then, in whole numbers.
        if passed * scored_then < passed_then * scored:
            problems.append(
                f"Arm {arm}'s held-out pass rate fell: {passed} of {scored} pass now (round "
                f"{current_result['round']}), against {passed_then} of {scored_then} at the "
                "last export. Fix the Copilot files until it is back, then score again.")
    return problems


def record_export(dev_root: Path) -> None:
    """Keep each required arm's held-out pass rate on dev as it is now, the rate the next
    export must not fall below; the export calls it once it has committed."""
    make_local_folder(dev_root)
    for arm in REQUIRED_ARMS:
        current_result = held_out_result(dev_root, arm)
        if current_result is not None:
            append_row(local_folder_of(dev_root) / "exports.csv", EXPORT_FIELDS, {
                "date": today_text(), "arm": arm, "passed": current_result["passed"],
                "scored": current_result["scored"], "stamp": current_result["stamp"]})


# --- Testing sessions -------------------------------------------------------------------------


def session_path(root: Path) -> Path:
    """The record of the testing session, `.eval-local/copilot/session.json`."""
    return local_folder_of(root) / "session.json"


def session_state(root: Path) -> dict[str, object]:
    """The testing session's record: whether one is open and, once one was, the day it started
    and each Copilot file's hash then."""
    path = session_path(root)
    if not path.exists():
        return {"open": False}
    return json.loads(path.read_text(encoding="utf-8"))


def write_session(root: Path, state: dict[str, object]) -> None:
    """Keep `state` as the testing session's record."""
    make_local_folder(root)
    session_path(root).write_text(json.dumps(state, indent=2), encoding="utf-8")


def copilot_hashes(root: Path) -> dict[str, str]:
    """Each Copilot file's hash, by its name within `copilot/`."""
    folder = root / COPILOT
    return {path.relative_to(folder).as_posix(): text_hash(path.read_text(encoding="utf-8"))
            for path in sorted(folder.rglob("*.md"))}


def full_sweep(root: Path) -> dict[str, dict[str, str] | None]:
    """The full sweep on the inputs as they are now: each required arm's held-out round of
    every file scored on them (`held_out_result`), or None for an arm still to run. It stands
    once no arm is None."""
    return {arm: held_out_result(root, arm) for arm in REQUIRED_ARMS}


def sweep_text(root: Path, sweep: dict[str, dict[str, str] | None], model: str) -> str:
    """What to say of `sweep`: its rounds once it stands, or else the plan of each round
    still to run."""
    if all(sweep.values()):
        rounds = ", ".join(f"round {row['round']} (arm {arm}, {row['passed']} of "
                           f"{row['scored']} pass)" for arm, row in sweep.items() if row)
        return f"The full sweep on the inputs as they are now stands: {rounds}."
    lines = ["A full sweep scores every held-out task of each required arm, on the inputs as "
             "they are now."]
    for arm, row in sweep.items():
        if row is not None:
            lines.append(f"Arm {arm}: round {row['round']} was scored on the inputs as they "
                         "are now.")
            continue
        lines += [f"Arm {arm}: run `copilot_eval.py batch {arm} --split held_out --model "
                  f"{model} --round <round>`, spawn its proxies, then collect and score it. "
                  "It asks:", plan_text(root, arm, "held_out", None, model, False)]
    return "\n".join(lines)


def start_session(root: Path, model: str) -> str:
    """Open a testing session on the Copilot files as they are now, restarting one still
    open, and say whether the last full sweep stands, its start, or plan it."""
    before = session_state(root)
    write_session(root, {"open": True, "started": today_text(),
                         "files": copilot_hashes(root)})
    opened = "A session is open."
    if before["open"]:
        opened = (f"The session open since {before['started']} restarts on the Copilot files "
                  "as they are now.")
    sweep = full_sweep(root)
    said = sweep_text(root, sweep, model)
    if all(sweep.values()):
        return (f"{opened} {said} It is this session's start: nothing reruns. Edit the "
                "Copilot files and run change-only dev rounds.")
    return f"{opened} It starts on a full sweep, still to score:\n{said}"


def end_session(root: Path, model: str) -> str:
    """Plan the session's end sweep, and once it stands close the session on it, the next
    session's start."""
    sweep = full_sweep(root)
    said = sweep_text(root, sweep, model)
    if not all(sweep.values()):
        return ("The session ends on a full sweep of the files as they are now:\n"
                f"{said}\nOnce both are scored, run `session end` again to close it.")
    state = session_state(root)
    if not state["open"]:
        return f"No session is open. {said} It is the next session's start."
    write_session(root, {**state, "open": False})
    return f"The session is closed. {said} It is the next session's start."


def session_status(root: Path, model: str) -> str:
    """Whether a session is open, which Copilot files changed since its start, and which dev
    tasks a change-only round of each required arm would ask now, and why."""
    state = session_state(root)
    if not state["open"]:
        return "No session is open: `session start` opens one."
    started = state["files"]
    now = copilot_hashes(root)
    changed = [name for name in sorted({*started, *now}) if started.get(name) != now.get(name)]
    lines = [f"A session is open since {state['started']}."]
    if changed:
        lines.append(f"Copilot files changed since its start: {', '.join(changed)}")
    else:
        lines.append("No Copilot file changed since its start.")
    for arm in REQUIRED_ARMS:
        asked = [entry for entry in plan_round(root, arm, "dev", None, model, False)
                 if entry.ask]
        if not asked:
            lines.append(f"A change-only dev round of arm {arm} would ask nothing.")
            continue
        lines.append(f"A change-only dev round of arm {arm} would ask:")
        lines += [f"  {entry.task.id}: {entry.reason}" for entry in asked]
    return "\n".join(lines)


# --- The command line -------------------------------------------------------------------------


def batch_text(root: Path, arm: str, split: str, number: str | None, model: str, fresh: bool,
               name: str) -> str:
    """Write the round `name`'s messages (`write_batch`) and say what to do with them."""
    lines = write_batch(root, arm, split, number, model, fresh, name)
    if not lines:
        return "Nothing to ask: every task comes from the memo. Score the round next."
    return "\n".join(lines)


def collect_text(root: Path, name: str) -> str:
    """Merge the round `name`'s answers (`collect_round`) and say what is missing."""
    notes = collect_round(root, name)
    if not notes:
        return "Every task has a reply."
    return "\n".join(notes)


def add_round_choice(parser: argparse.ArgumentParser) -> None:
    """The arguments that choose a round's tasks: its arm, split, Copilot file and model."""
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("--split", choices=(*SPLITS, "all"), default="dev")
    parser.add_argument("--file", default=None, help="one Copilot file's number, such as 02")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--fresh", action="store_true", help="ask the dev tasks again")


def parser_of() -> argparse.ArgumentParser:
    """The command line's parser, one subcommand per step."""
    parser = argparse.ArgumentParser(prog="copilot_eval.py", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    add_round_choice(commands.add_parser("plan", help="say what a round would ask"))
    batch = commands.add_parser("batch", help="write a round's messages")
    add_round_choice(batch)
    batch.add_argument("--round", required=True)
    commands.add_parser("collect", help="merge a round's answers").add_argument("round")
    commands.add_parser("score", help="score a round").add_argument("round")
    record = commands.add_parser("record", help="keep a proxy's tokens in the ledger")
    record.add_argument("round")
    record.add_argument("--proxy", required=True)
    record.add_argument("--tokens", type=int, required=True)
    record.add_argument("--seconds", type=int, required=True)
    record.add_argument("--commit", default="-")
    check = commands.add_parser("export-check", help="say whether an export may go ahead")
    check.add_argument("main_tree", type=Path, help="a folder holding main's tree")
    commands.add_parser("export-record", help="keep the held-out rates once an export is done")
    sources = commands.add_parser("sources", help="rank the ids failing replies cite")
    rounds = sources.add_mutually_exclusive_group()
    rounds.add_argument("--round", default=None, help="only this round")
    rounds.add_argument("--latest", action="store_true", help="only each arm's latest round")
    session = commands.add_parser("session", help="start, check or end a testing session")
    session.add_argument("step", choices=SESSION_STEPS)
    session.add_argument("--model", default="haiku")
    return parser


def main(arguments: list[str], root: Path = ROOT) -> int:
    """Run one step of the evaluation; 1 when the export check finds a problem."""
    given = parser_of().parse_args(arguments)
    if given.command == "plan":
        print(plan_text(root, given.arm, given.split, given.file, given.model, given.fresh))
    elif given.command == "batch":
        print(batch_text(root, given.arm, given.split, given.file, given.model, given.fresh,
                         given.round))
    elif given.command == "collect":
        print(collect_text(root, given.round))
    elif given.command == "score":
        print(score_round(root, given.round))
    elif given.command == "sources":
        print(sources_text(root, given.round, given.latest))
    elif given.command == "session":
        steps = {"start": start_session, "status": session_status, "end": end_session}
        print(steps[given.step](root, given.model))
    elif given.command == "record":
        record_proxy_run(root, given.round, given.proxy, given.tokens, given.seconds,
                         given.commit)
    elif given.command == "export-record":
        record_export(root)
    else:
        problems = export_problems(root, given.main_tree)
        if problems:
            print("\n".join(problems))
            return 1
        print("The Copilot evaluation lets the export go.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
