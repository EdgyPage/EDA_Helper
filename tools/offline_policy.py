"""The offline policy: read the repo's code for anything that could reach the network.

The work computer has no network, so the Toolbox reaches nothing at all, and nor does a Report,
the Dashboard or any page it writes; the rest of the repo reaches only this computer. This is
the one reader of that rule: the hook, the tests and the export all call it, and it holds the
allowlist, `ALLOWED`. It only reads text. It never imports or runs the code it reads. Ported
from SQL-Composer's policy of the same name.

What it looks for, in a Python file, by walking its syntax tree:

- **network:** importing or using a network module (`socket`, `urllib.request`, `requests` and
  the rest of `NETWORK_MODULES`), or `asyncio.open_connection` / `start_server`;
- **process:** starting a process or calling native code: `subprocess`, `os.system`,
  `os.popen`, `os.spawn*`, `os.exec*`, `pty`, `ctypes`, `multiprocessing`;
- **dynamic code:** `eval`, `exec`, `compile`, `__import__`, and `importlib.import_module`,
  `getattr`, `vars(module)[...]` or `module.__dict__[...]` on a module with a name that isn't
  written out, or `from module import *`, which could reach any of the above unseen; and what
  loads code from a file or from bytes: `runpy`, `pickle`, `marshal`, `shelve`, `zipimport`,
  `importlib.machinery`'s loaders, and `importlib.util`'s `spec_from_file_location` and
  `module_from_spec`;
- **library fetcher:** a library function that downloads when given a URL or told to:
  `pd.read_*`, `np.loadtxt` / `genfromtxt` / `DataSource`, scikit-learn's `datasets.fetch_*`,
  statsmodels' `datasets.get_rdataset` and `webuse`, and `scipy.datasets`;
- **URL:** `http(s)://`, `ftp://`, `ws(s)://` or a cloud store's (`s3://`, `gs://` and the
  like) in a string the code uses. A docstring, or any string that stands as a statement of its
  own, is prose, so only the `>>>` examples in it are read, as code.

A name is followed however it is reached: through an alias (`import socket as s`), from an
import (`from socket import create_connection`), through getattr, `vars()`, `__dict__`,
`sys.modules` or `__builtins__` with a name written out, through `importlib.import_module` with
a module written out, and through strings added up (`"soc" + "ket"`). The calls in an
annotation or an except clause's type are read, since Python runs them. What it can't follow:
a module kept in a variable (`m = os`), a name imported as two modules (the last is read), and
a method on an object it can't name, such as a DataFrame's `to_csv` given a URL.

A `.pyw` is read as a Python file. A notebook's code cells are read as one Python file, and a
`!` or `%` line in one, which runs a shell command or an IPython magic, is a process. A Python
file that doesn't parse can't be read, and says so ("unreadable"), and so can one that declares
an encoding other than UTF-8 (`# coding: utf-7`), which Python would read differently.

In a page (`.html`, `.js`), it looks for anything that loads or sends something outside the
page, `external_references`: a source, a stylesheet, a fetch, a form, a link off the page or to
`javascript:`, a `data:` URI, a page that sends itself elsewhere (`window.open`, `location =`, a
meta refresh), and a script that runs text as code (`eval`, `new Function`, `setTimeout` given a
string).

What is allowed depends on the folder, strictest first:

- **user-copied code** (`copilot/`): nothing at all, since users copy these files into their
  own work;
- **the Toolbox** (`eda_helper/`): nothing, apart from the sites `ALLOWED` lists;
- **everything else** (`tools/`, `tests/`, `.claude/hooks/`): the same, apart from URLs in
  strings, which tests and tools hold as text to check pages against.

The tracker, `.scratch/`, holds notes and reports, not code, and isn't read, nor are caches and
Python environments; but inside the Toolbox and user-copied code, every folder is read.

Run it to read the repo, or the files and folders named:

    .venv/Scripts/python tools/offline_policy.py [paths...]

It prints each finding as `file:line kind: code` and exits 1 if there is any. Read whole, the
repo also reports any `ALLOWED` entry that no longer matches anything, so the list can't go
stale.
"""

from __future__ import annotations

import ast
import builtins
import doctest
import io
import json
import os
import re
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent

# --- The rules --------------------------------------------------------------------------------

NETWORK_MODULES = (
    "socket", "_socket", "ssl", "_ssl", "http.client", "http.server", "http.cookiejar",
    "urllib.request", "urllib3", "requests",
    "httpx", "aiohttp", "websocket", "websockets", "ftplib", "smtplib", "poplib", "imaplib",
    "nntplib", "telnetlib", "xmlrpc", "socketserver", "webbrowser", "grpc", "paramiko",
    "boto3", "botocore", "fsspec", "pooch", "pyarrow.fs", "pyarrow.flight",
    "multiprocessing.connection", "multiprocessing.managers",
)
NETWORK_FUNCTIONS = ("asyncio.open_connection", "asyncio.start_server")
# multiprocessing's connection and managers are network modules (above); the rest of it
# starts processes.
PROCESS_MODULES = ("subprocess", "_posixsubprocess", "_winapi", "pty", "ctypes", "_ctypes",
                   "multiprocessing", "concurrent.futures.process",
                   "concurrent.futures.ProcessPoolExecutor")
# The functions of os (and of posix and nt, which os takes them from) that start a process or
# hand a path to the system to open, which may be a URL.
PROCESS_FUNCTIONS = ("system", "popen", "startfile", "fork", "forkpty")
PROCESS_PREFIXES = ("spawn", "exec", "posix_spawn")
PROCESS_FUNCTION_MODULES = ("os", "posix", "nt")
PROCESS_ASYNCIO = ("asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell")
DYNAMIC_FUNCTIONS = ("eval", "exec", "compile", "__import__", "importlib.__import__",
                     "importlib.util.spec_from_file_location",
                     "importlib.util.module_from_spec", "importlib.util.spec_from_loader")
# The calls that import a module by its name, given as a string.
IMPORTERS = ("importlib.import_module", "__import__", "importlib.__import__")
# runpy runs a module or a file by its name; the others load code from a file or from bytes.
DYNAMIC_MODULES = ("runpy", "pickle", "_pickle", "cPickle", "marshal", "shelve", "dill",
                   "cloudpickle", "joblib", "zipimport", "importlib.machinery")
# The libraries' modules that download: numpy's DataSource behind loadtxt, and SciPy's sample
# datasets.
FETCHER_MODULES = ("numpy.lib._datasource", "scipy.datasets")
# The functions of a library that read a URL, wherever in it they are reached from: numpy's,
# and statsmodels' R and Stata datasets (`sm.datasets.get_rdataset` through statsmodels.api).
LIBRARY_FETCHERS = {"numpy": ("loadtxt", "genfromtxt", "DataSource"),
                    "statsmodels": ("get_rdataset", "webuse", "check_internet")}
PANDAS_READER = re.compile(r"pandas(\.\w+)*\.read_\w+")
SKLEARN_FETCHER = re.compile(r"sklearn(\.\w+)*\.fetch_\w+")
# What a network finding gives as its address when no host is written out: a call given its
# host in a variable, or a network function named but not called, which could be called with
# any host.
PASSED_IN = "<passed in>"
NOT_CALLED = "<not called>"
# A string that names a URL, or a cloud store pandas and pyarrow read through fsspec.
URL_START = r"\b(?:https?|s?ftp|wss?|s3a?|gs|gcs|abfss?|az|adl|hdfs|webhdfs)://"
URL = re.compile(URL_START, re.IGNORECASE)
# What a page may not hold: anything that loads or sends something outside the page.
PAGE_REFERENCE = re.compile(
    r"\bsrc\s*=|\bsrcset\s*=|<link\b|@import\b|\burl\s*\(|\bfetch\s*\(|XMLHttpRequest|WebSocket"
    r"|sendBeacon|EventSource|<iframe\b|<object\b|<embed\b|\bimport\(|<form\b"
    r"|\bhref\s*=\s*[\"']?\s*(?://|data:)|\bjavascript:|\bdata:[\w.+-]+/[\w.+-]+[;,]"
    r"|\bwindow\.open\s*\(|\b(?:window|document|self|top)\.location\b(?:\.href)?\s*=(?!=)"
    r"|\blocation\.href\s*=(?!=)|\blocation\.(?:assign|replace)\s*\("
    r"|http-equiv\s*=\s*[\"']?refresh|\bimportScripts\b|\beval\s*\(|\bnew\s+Function\s*\("
    r"|\bset(?:Timeout|Interval)\s*\(\s*[\"'`]|" + URL_START,
    re.IGNORECASE,
)
# The names Python has without an import, such as eval; any other name not imported is the
# file's own.
BUILTIN_NAMES = frozenset(dir(builtins))
# The libraries a module may come from that the repo doesn't write, besides the standard
# library: getattr on one of them with a name that isn't written out could reach anything.
LIBRARIES = ("numpy", "pandas", "scipy", "statsmodels", "sklearn", "pyarrow", "matplotlib")

# The Toolbox's folder. Ticket 04's tools/toolbox_registry.py becomes the one place that
# names it.
TOOLBOX = ("eda_helper",)
USER_COPIED = ("copilot",)
# Folders never read: the tracker's notes, and what tools and Pythons leave behind, the dev
# virtual environment's installed libraries among them, and `Prototype/`, the git-ignored
# demo Studies made from the example data, which hold a run's generated files.
NOT_READ = frozenset({".git", ".scratch", "__pycache__", ".pytest_cache", ".ruff_cache",
                      ".mypy_cache", ".venv", "node_modules", "Prototype"})
# A `.pyw` is a Python file that Windows runs without a console, and imports like a `.py`.
PYTHON_FILES = (".py", ".pyw")
PAGE_FILES = (".html", ".htm", ".js", ".mjs")
READ_FILES = PYTHON_FILES + PAGE_FILES + (".ipynb",)


@dataclass(frozen=True)
class Finding:
    """One place the code could reach the network, or a page reaches outside itself.

    `function` is the function it is in, as `outer.inner`, or "<module>"; `name` is what it
    uses, as the module imported or the function called, such as "socket.create_server", or the
    string; `address`, for a network finding other than an import, is the host a call is
    given when it is written out, PASSED_IN when it isn't, and NOT_CALLED for a network
    function named but not called.
    """

    path: str
    line: int
    kind: str
    code: str
    function: str = "<module>"
    name: str = ""
    address: str | None = None

    def __str__(self) -> str:
        return f"{self.path}:{self.line} {self.kind}: {self.code}"


@dataclass(frozen=True)
class Allowed:
    """One reviewed site where code may do what the policy otherwise refuses.

    It matches a finding in `file` (from the repo's root), in `function`, of `kind`, using
    `name`, or anything in it for a name ending ".*"; with `address`, only an import or a call
    given exactly that host, or PASSED_IN for a host that comes from a variable.
    """

    file: str
    function: str
    kind: str
    name: str
    reason: str
    address: str | None = None

    def matches(self, finding: Finding) -> bool:
        """Whether this entry covers `finding`."""
        place = (self.file, self.function, self.kind)
        if place != (finding.path, finding.function, finding.kind):
            return False
        if not self.covers(finding.name):
            return False
        return self.address is None or finding.address in (None, self.address)

    def covers(self, name: str) -> bool:
        """`name` is the entry's; an entry's "ctypes.*" covers ctypes and all in it."""
        if self.name.endswith(".*"):
            return is_under(name, (self.name.removesuffix(".*"),))
        return name == self.name


# Every reviewed site, by file. A new entry needs a reason and the user's OK: ask before
# adding one. Each says what the site runs or reaches, and why that is local.
GIT = "runs git on a local repository, the repo's own"
IMPORTS_GIT = "imports subprocess, to run git on a local repository"
IMPORTS_PYTHON = "imports subprocess, to run this same Python in a process of its own"
IMPORTS_RUFF = "imports subprocess, to run ruff in this same Python"
ALLOWED: tuple[Allowed, ...] = (
    # All nine reviewed with the user, 2026-12-03 (ticket 03).
    Allowed(".claude/hooks/drift_list.py", "<module>", "process", "subprocess", IMPORTS_GIT),
    Allowed(".claude/hooks/drift_list.py", "git", "process", "subprocess.run", GIT),
    Allowed("tests/offline_trap.py", "<module>", "network", "socket",
            "imports socket, to put the trap and its backstop in front of its methods"),
    Allowed("tests/offline_trap.py", "_backstop_the_socket_methods", "network",
            "socket.socket.*",
            "wraps socket's methods given an address with the backstop; it calls none",
            address=NOT_CALLED),
    Allowed("tests/offline_trap.py", "_refuse_the_network", "network", "socket.socket.*",
            "wraps socket's methods given an address so one off this computer is refused "
            "before Python looks it up; it calls none",
            address=NOT_CALLED),
    Allowed("tests/test_offline_trap.py", "<module>", "process", "subprocess",
            IMPORTS_PYTHON),
    Allowed("tests/test_offline_trap.py",
            "test_the_real_calls_are_refused_before_anything_is_sent", "process",
            "subprocess.run",
            "runs this same Python on the test's own script, which tries the network under "
            "the offline trap and its backstop, so nothing is sent"),
    Allowed("tests/repo/test_standard.py", "<module>", "process", "subprocess", IMPORTS_RUFF),
    Allowed("tests/repo/test_standard.py", "test_ruff_passes_with_the_standard_s_rules",
            "process", "subprocess.run", "runs ruff, in this same Python, on the repo"),
    # All three reviewed with the user, 2026-12-03 (ticket 05).
    Allowed("tools/export_main.py", "<module>", "process", "subprocess",
            "imports subprocess, to run git on the repo and this same Python on main's tree"),
    Allowed("tools/export_main.py", "git", "process", "subprocess.run",
            "runs git on the repo: reads the dev commit, stores main's tree and commit, and "
            "moves refs/heads/main; it never pushes"),
    Allowed("tools/export_main.py", "run_in_fresh_python", "process", "subprocess.run",
            "runs this same Python, isolated, to import the exported Toolbox, whose files the "
            "offline policy and the code audit have read first"),
    # Both reviewed with the user, 2026-12-03 (build ticket 01).
    Allowed("tests/toolbox/test_threads.py", "<module>", "process", "subprocess",
            IMPORTS_PYTHON),
    Allowed("tests/toolbox/test_threads.py", "output_of_a_fresh_python", "process",
            "subprocess.run",
            "runs this same Python on the test's own script, which imports the Toolbox and "
            "numpy, so the thread variables are read in a Python that hasn't loaded numpy"),
    # Both approved by the user, 2026-12-05 (0.2 ticket 19's Q23; build tickets 54 and 60):
    # each Workflow of the memory test in a fresh Python, so its whole peak is held too.
    Allowed("tests/toolbox/test_memory_budget.py", "<module>", "process", "subprocess",
            IMPORTS_PYTHON),
    Allowed("tests/toolbox/test_memory_budget.py", "in_a_fresh_python", "process",
            "subprocess.run",
            "runs this same Python on one run, so its whole memory peak is its own"),
    # Asked of the user, 2026-12-25 (0.6's D26): what a Replay script needs is checked here, by
    # the repo's tests, and the Toolbox itself starts no process.
    Allowed("tests/toolbox/test_model_weights.py", "<module>", "process", "subprocess",
            IMPORTS_PYTHON),
    Allowed("tests/toolbox/test_model_weights.py", "predicted_alone", "process",
            "subprocess.run",
            "runs this same Python, isolated, on the test's own script, so saved weights are "
            "shown to predict with numpy alone"),
    Allowed("tests/toolbox/test_replay_script.py", "<module>", "process", "subprocess",
            IMPORTS_PYTHON),
    Allowed("tests/toolbox/test_replay_script.py", "fresh_python", "process", "subprocess.run",
            "runs this same Python on the Replay script a test's run wrote, isolated and with "
            "the Toolbox refused, and on the test's own script, which builds one again"),
    # Approved by the user, 2026-12-03 (build ticket 02): "Add them all".
    Allowed("eda_helper/read.py", "_chunks_of_one_csv", "library fetcher", "pandas.read_csv",
            "reads one CSV file or one zip member that read.py has already opened from a path "
            "on this computer, as a file handle; never a URL"),
    # Approved by the user, 2026-12-03 (build ticket 06).
    Allowed("eda_helper/artifacts.py", "standalone_svg_of", "URL", "http://",
            "the SVG namespace, an XML name a standalone SVG file must carry to be drawn; "
            "nothing fetches it"),
    # Approved by the user, 2026-12-03: the usage log counts what each ticket's commits added.
    Allowed("tools/claude_usage.py", "<module>", "process", "subprocess",
            "imports subprocess, to run git on this repo"),
    Allowed("tools/claude_usage.py", "git", "process", "subprocess.run",
            "runs git log on this repo's dev branch, read-only; it never fetches or pushes"),
    # Approved by the user, 2026-12-04 (build ticket 33): importlib, not compile and exec.
    Allowed("eda_helper/cleaning.py", "clean_function_of", "dynamic code",
            "importlib.util.spec_from_file_location",
            "finds the person's own Cleaning script, a file in their Study's cleaning/ folder "
            "named in the Run file, to load its clean function"),
    Allowed("eda_helper/cleaning.py", "clean_function_of", "dynamic code",
            "importlib.util.module_from_spec",
            "makes a module for that Cleaning script, never put in sys.modules, which "
            "exec_module then runs"),
    # The user approved the loader in the model reuse decision and the writer at build time.
    Allowed("eda_helper/predictions.py", "load_model_file", "dynamic code", "pickle",
            "imports pickle for the hash-checked reads from the Study's own runs"),
    Allowed("eda_helper/predictions.py", "load_model_file", "dynamic code", "pickle.loads",
            "loads a model from the Study's own runs after checking its saved hash"),
    Allowed("eda_helper/predictions.py", "write_model_file", "dynamic code", "pickle",
            "imports pickle to save one fitted model in its own run, outside the Data packet"),
    Allowed("eda_helper/predictions.py", "write_model_file", "dynamic code", "pickle.dump",
            "saves one fitted model outside its run's Data packet, for later hash checking"),
    # Both approved by the user, 2026-12-26 (0.7): a measurement's jobs run side by side on dev.
    # The tool never ships, and the Toolbox still starts no process.
    Allowed("tools/side_by_side.py", "<module>", "process", "multiprocessing",
            "imports multiprocessing, to run a measurement's jobs in this same Python"),
    Allowed("tools/side_by_side.py", "_started", "process", "multiprocessing.get_context",
            "starts this same Python on one share of a measurement's jobs, on this computer"),
)


# --- Reading one file -------------------------------------------------------------------------


def findings_in(text: str, path: str, allowed: tuple[Allowed, ...] = ALLOWED) -> list[Finding]:
    """Each finding in a file's text, read as the file at `path` in the repo, that `allowed`
    doesn't cover.

    `path` is from the repo's root, such as "eda_helper/reading.py"; its folder decides what is
    allowed, and its suffix how the text is read. A file of any other kind has no findings.
    """
    path = repo_path(path)
    return not_allowed(all_findings(text, path), path, allowed)


def not_allowed(found: list[Finding], path: str, allowed: tuple[Allowed, ...]
                ) -> list[Finding]:
    """The findings in the file at `path` that `allowed` doesn't cover: all of them in
    user-copied code."""
    if scope_of(path) == "user-copied":
        return found
    uncovered = []
    for finding in found:
        if not any(entry.matches(finding) for entry in allowed):
            uncovered.append(finding)
    return uncovered


def scope_of(path: str) -> str:
    """Which rules a file is read by: "toolbox", "user-copied" or "maintainer". A folder's
    name is read in any letters' case, as Windows and macOS read it."""
    parts = PurePosixPath(repo_path(path)).parts
    if not parts:
        return "maintainer"
    top = parts[0].lower()
    if top in TOOLBOX:
        return "toolbox"
    if top in USER_COPIED:
        return "user-copied"
    return "maintainer"


def external_references(text: str) -> list[str]:
    """Each thing a page holds that loads or sends something outside it, as "line N: what"."""
    return [f"line {line}: {what}" for line, what, _ in page_references(text)]


def page_findings(text: str, path: str) -> list[Finding]:
    """Each reference in `text` that loads or sends something outside it, as a finding in the
    file at `path`, whatever its suffix: the export reads main's Markdown so, since a preview of
    it loads what it embeds. `findings_in` and `scan` leave Markdown alone, so the repo's notes
    may cite their sources."""
    found = []
    for line, what, around in page_references(text):
        found.append(Finding(repo_path(path), line, "page reference", around, name=what))
    return found


def repo_path(path: str | Path) -> str:
    """A path as the policy names it: forward slashes."""
    return PurePosixPath(str(path).replace("\\", "/")).as_posix()


def all_findings(text: str, path: str) -> list[Finding]:
    """Each finding in a file's text, read as the file at `path`, allowed or not."""
    suffix = PurePosixPath(path).suffix.lower()
    if suffix in PAGE_FILES:
        return page_findings(text, path)
    if suffix in PYTHON_FILES:
        declared = declared_encoding(text)
        if declared not in ("utf-8", "utf-8-sig"):
            return [Finding(path, 1, "unreadable", f"it declares its encoding as {declared}, "
                            "which Python would read it in, so it can't be read as UTF-8")]
        return python_findings(text, path)
    if suffix == ".ipynb":
        return notebook_findings(text, path)
    return []


def declared_encoding(text: str) -> str:
    """The encoding a Python file's first two lines declare (`# coding: ...`), which Python
    reads the file in, or "utf-8" for none."""
    first_lines = io.BytesIO(text.encode("utf-8", "replace")).readline
    try:
        encoding, _ = tokenize.detect_encoding(first_lines)
    except SyntaxError as error:
        return f"one Python doesn't know ({error.msg})"
    return encoding


def page_references(text: str) -> list[tuple[int, str, str]]:
    """Each reference's line, what it is, and up to 40 characters either side of it on its
    line, since a page's line can be long."""
    found = []
    for match in PAGE_REFERENCE.finditer(text):
        start = max(text.rfind("\n", 0, match.start()) + 1, match.start() - 40)
        line_end = text.find("\n", match.end())
        if line_end == -1:
            line_end = len(text)
        end = min(line_end, match.end() + 40)
        line = text.count("\n", 0, match.start()) + 1
        found.append((line, match.group(), text[start:end].strip()))
    return found


def python_findings(text: str, path: str) -> list[Finding]:
    """Each finding in a Python file's text, or that it can't be read."""
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        return [Finding(path, error.lineno or 0, "unreadable",
                        f"it doesn't parse as Python ({error.msg}), so it can't be read")]
    reader = Reader(path, text.splitlines(), aliases_of(tree),
                    read_strings=scope_of(path) != "maintainer")
    reader.visit(tree)
    return reader.found


def notebook_findings(text: str, path: str) -> list[Finding]:
    """A notebook's code cells, read as one Python file, line by line as joined; a `!` or `%`
    line, which runs a shell command or an IPython magic, is a process."""
    try:
        cells = json.loads(text).get("cells", [])
    except (ValueError, AttributeError):
        return [Finding(path, 0, "unreadable",
                        "it isn't a notebook's JSON, so it can't be read")]
    lines: list[str] = []
    for cell in cells:
        if cell.get("cell_type") == "code":
            lines += cell_source(cell).splitlines()
    found = []
    code_lines = []
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith(("!", "%")):
            found.append(Finding(path, number, "process", line.strip(),
                                 name=line.strip().split()[0]))
            code_lines.append("")
        else:
            code_lines.append(line)
    return found + python_findings("\n".join(code_lines), path)


def cell_source(cell: dict[str, object]) -> str:
    """A notebook cell's source as one text, which a notebook keeps as a list of lines or as
    one string."""
    source = cell.get("source", "")
    if isinstance(source, list):
        return "".join(source)
    return str(source)


# --- What a name is ---------------------------------------------------------------------------


def is_under(name: str, modules: tuple[str, ...]) -> bool:
    """Whether `name` is one of `modules`, or something in one."""
    return any(name == module or name.startswith(module + ".") for module in modules)


def kind_of(name: str) -> str | None:
    """The kind of finding that using `name`, a module or a function by its full name, is."""
    name = name.removeprefix("builtins.")
    if is_under(name, NETWORK_MODULES) or name in NETWORK_FUNCTIONS:
        return "network"
    if is_under(name, PROCESS_MODULES) or name in PROCESS_ASYNCIO or starts_a_process(name):
        return "process"
    if name in DYNAMIC_FUNCTIONS or is_under(name, DYNAMIC_MODULES):
        return "dynamic code"
    if is_a_fetcher(name):
        return "library fetcher"
    return None


def starts_a_process(name: str) -> bool:
    """Whether `name` is one of os's functions that start a process."""
    module, _, function = name.rpartition(".")
    if module not in PROCESS_FUNCTION_MODULES:
        return False
    return function in PROCESS_FUNCTIONS or function.startswith(PROCESS_PREFIXES)


def is_a_fetcher(name: str) -> bool:
    """Whether `name` is a library's function that downloads when given a URL or told to."""
    if is_under(name, FETCHER_MODULES):
        return True
    if PANDAS_READER.fullmatch(name) or SKLEARN_FETCHER.fullmatch(name):
        return True
    library = name.split(".")[0]
    return name.rpartition(".")[2] in LIBRARY_FETCHERS.get(library, ())


def aliases_of(tree: ast.AST) -> dict[str, str]:
    """What each name a file imports stands for, by full name, wherever it is imported.

    A relative import names the file's own folder, so it stands for something starting ".".
    """
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    names[alias.asname] = alias.name
                else:
                    names[alias.name.split(".")[0]] = alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + module_of(node)
            for alias in node.names:
                as_name = alias.name if alias.asname is None else alias.asname
                names[as_name] = f"{base}.{alias.name}".replace("..", ".")
    return names


def module_of(node: ast.ImportFrom) -> str:
    """The module a `from ... import` names, or "" for `from . import x`."""
    if node.module is None:
        return ""
    return node.module


def imported(node: ast.Import | ast.ImportFrom) -> list[str]:
    """The full name of each module or name an import brings in; a relative import's none."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if node.level:
        return []
    module = module_of(node)
    return [module] + [f"{module}.{alias.name}" for alias in node.names]


def literal(node: ast.AST | None) -> str | None:
    """A string written out, or added up from strings written out, as "soc" + "ket"."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = literal(node.left), literal(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def direct_name(name: str) -> str:
    """A full name without the ways round to it: builtins.eval is eval, os.__dict__.system and
    sys.modules.os.system are os.system."""
    name = name.replace(".__dict__", "").removeprefix("sys.modules.")
    if name == "builtins":
        return name
    return name.removeprefix("builtins.")


def address_of(call: ast.Call) -> str:
    """The host a network call is given first, as in socket.create_server(("127.0.0.1", 0)), or
    PASSED_IN when it isn't written out."""
    first = None
    if call.args:
        first = call.args[0]
    if isinstance(first, ast.Tuple) and first.elts:
        first = first.elts[0]
    host = literal(first)
    if host is None:
        return PASSED_IN
    return host


def is_from_outside(module: str) -> bool:
    """Whether a module is one the repo doesn't write: the standard library's, or a
    library's."""
    top = module.split(".")[0]
    return not module.startswith(".") and (top in sys.stdlib_module_names or top in LIBRARIES)


class Reader(ast.NodeVisitor):
    """Collects the findings of one Python file's tree."""

    def __init__(self, path: str, lines: list[str], aliases: dict[str, str],
                 read_strings: bool, offset: int = 0, functions: tuple[str, ...] = ()) -> None:
        self.path = path
        self.lines = lines
        self.aliases = aliases
        self.read_strings = read_strings
        self.offset = offset
        self.functions = functions
        self.found: list[Finding] = []

    def add(self, node: ast.AST, kind: str, name: str, address: str | None = None) -> None:
        """Add a finding at `node`'s line."""
        line = self.offset + node.lineno
        code = name
        if 0 < line <= len(self.lines):
            code = self.lines[line - 1].strip()
        function = ".".join(self.functions)
        if not function:
            function = "<module>"
        self.found.append(Finding(self.path, line, kind, code, function, name, address))

    def full_name(self, node: ast.AST) -> str | None:
        """What an expression stands for, by full name, when it names a module or what is in
        one: "socket.create_server" for s.create_server after `import socket as s`, and the
        same through getattr(s, "create_server"), s.__dict__["create_server"] or
        importlib.import_module("socket").create_server; None for anything else."""
        if isinstance(node, ast.Name):
            return self.name_of(node.id)
        if isinstance(node, ast.Attribute | ast.Subscript):
            base = self.full_name(node.value)
            if isinstance(node, ast.Attribute):
                last = node.attr
            else:
                last = literal(node.slice)
            if base and last:
                return direct_name(f"{base}.{last}")
            return None
        if isinstance(node, ast.Call):
            return self.called_name(node)
        return None

    def name_of(self, name: str) -> str | None:
        """What a bare name stands for: an import, a builtin, or None for the file's own."""
        if name == "__builtins__":
            return "builtins"
        if name in self.aliases:
            return direct_name(self.aliases[name])
        if name in BUILTIN_NAMES:
            return name
        return None

    def called_name(self, node: ast.Call) -> str | None:
        """The module or name a call gives: an import, getattr or vars given names written
        out."""
        function = self.full_name(node.func)
        strings = [literal(argument) for argument in node.args]
        if function in IMPORTERS:
            if strings:
                return strings[0]
            return None
        if function == "getattr" and len(strings) >= 2 and strings[1] is not None:
            base = self.full_name(node.args[0])
            if base:
                return direct_name(f"{base}.{strings[1]}")
            return None
        if function == "vars" and len(node.args) == 1:
            return self.full_name(node.args[0])
        return None

    # Imports.

    def visit_Import(self, node: ast.Import | ast.ImportFrom) -> None:
        for name in imported(node):
            kind = kind_of(name)
            if kind:
                self.add(node, kind, name)
        if not isinstance(node, ast.ImportFrom) or node.level:
            return
        star = any(alias.name == "*" for alias in node.names)
        if star and is_from_outside(module_of(node)):
            # Everything it brings in is named nowhere, so nothing it brings in can be read.
            self.add(node, "dynamic code", f"{node.module}.*")

    visit_ImportFrom = visit_Import

    # Functions and classes: what is in their body is in them.

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for outside in [*node.decorator_list, *node.args.defaults, *node.args.kw_defaults]:
            if outside is not None:
                self.visit(outside)
        arguments = node.args
        for argument in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs,
                         arguments.vararg, arguments.kwarg]:
            if argument is not None:
                self.visit_calls_in(argument.annotation)
        self.visit_calls_in(node.returns)
        self.enter(node.name, node.body)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for outside in [*node.decorator_list, *node.bases, *node.keywords]:
            self.visit(outside)
        self.enter(node.name, node.body)

    def enter(self, name: str, body: list[ast.stmt]) -> None:
        """Read a function's or a class's body as in it."""
        self.functions += (name,)
        for statement in body:
            self.visit(statement)
        self.functions = self.functions[:-1]

    # Annotations and the types an except clause names: a name there is only looked up, so
    # only a call in one is read.

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.visit_calls_in(node.annotation)
        if node.value is not None:
            self.visit(node.value)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        self.visit_calls_in(node.type)
        for statement in node.body:
            self.visit(statement)

    def visit_calls_in(self, node: ast.AST | None) -> None:
        """Read only the calls in an annotation or an except clause's type."""
        if isinstance(node, ast.Call):
            self.visit(node)
        elif node is not None:
            for part in ast.iter_child_nodes(node):
                self.visit_calls_in(part)

    # Names, and calls.

    def visit_Name(self, node: ast.Name | ast.Attribute | ast.Subscript) -> None:
        name = None
        if isinstance(node.ctx, ast.Load):
            name = self.full_name(node)
        if name is None:
            self.add_dynamic_subscript(node)
            self.generic_visit(node)
            return
        kind = kind_of(name)
        # A constant, such as subprocess.PIPE, only names a value.
        is_a_constant = "." in name and name.rpartition(".")[2].isupper()
        if kind and not is_a_constant:
            self.add(node, kind, name, network_address(kind, NOT_CALLED))

    visit_Attribute = visit_Name
    visit_Subscript = visit_Name

    def add_dynamic_subscript(self, node: ast.AST) -> None:
        """A module's names looked up by a name that isn't written out, as vars(os)[name],
        os.__dict__[name] or __builtins__[name], on a module the repo doesn't write."""
        if not (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)):
            return
        if literal(node.slice) is not None:
            return
        names = node.value
        a_namespace = ((isinstance(names, ast.Attribute) and names.attr == "__dict__")
                       or (isinstance(names, ast.Call) and self.full_name(names.func) == "vars")
                       or (isinstance(names, ast.Name) and names.id == "__builtins__"))
        module = self.full_name(names)
        if a_namespace and module and is_from_outside(module):
            self.add(node, "dynamic code", f"{module}[...]")

    def visit_Call(self, node: ast.Call) -> None:
        name = self.full_name(node.func)
        name_given = self.called_name(node)
        if name in IMPORTERS:
            self.add_import_call(node, name, name_given)
        elif name_given and kind_of(name_given):
            kind = kind_of(name_given)
            self.add(node, kind, name_given, network_address(kind, NOT_CALLED))
        elif name == "getattr" and self.is_dynamic_getattr(node):
            self.add(node, "dynamic code", name)
        elif name and kind_of(name):
            kind = kind_of(name)
            self.add(node, kind, name, network_address(kind, address_of(node)))
        else:
            self.visit(node.func)
        for argument in [*node.args, *node.keywords]:
            self.visit(argument)

    def add_import_call(self, node: ast.Call, name: str, module: str | None) -> None:
        """An import by a call: of a name not written out, or by __import__, dynamic code; of a
        module the rules name, what that module is."""
        if module is None or name != "importlib.import_module":
            self.add(node, "dynamic code", name)
        if module and kind_of(module):
            self.add(node, kind_of(module), module)

    def is_dynamic_getattr(self, node: ast.Call) -> bool:
        """getattr with a name that isn't written out, on a module the repo doesn't write."""
        if len(node.args) < 2 or literal(node.args[1]) is not None:
            return False
        module = self.full_name(node.args[0])
        return module is not None and (is_from_outside(module) or kind_of(module) is not None)

    # Strings: prose is not read, apart from its >>> examples; a used string is.

    def visit_Expr(self, node: ast.Expr) -> None:
        prose = literal(node.value)
        if prose is None:
            self.visit(node.value)
            return
        self.read_examples(node.value, prose)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            self.add_url(node, node.value)
        elif isinstance(node.value, bytes):
            self.add_url(node, node.value.decode("latin-1"))

    def visit_BinOp(self, node: ast.BinOp) -> None:
        added = literal(node)
        if added is None:
            self.generic_visit(node)
        else:
            self.add_url(node, added)

    def add_url(self, node: ast.AST, text: str) -> None:
        """Add the URL a used string holds, if any, where the file's rules read strings."""
        if not self.read_strings:
            return
        match = URL.search(text)
        if match:
            self.add(node, "URL", match.group())

    def read_examples(self, node: ast.expr, prose: str) -> None:
        """Read a docstring's >>> examples as code, each at its own line of the file."""
        try:
            examples = doctest.DocTestParser().get_examples(prose)
        except ValueError:
            return
        for example in examples:
            try:
                tree = ast.parse(example.source)
            except SyntaxError:
                # An example that doesn't parse can't run, as prose showing a doctest's layout.
                continue
            offset = self.offset + node.lineno + example.lineno - 1
            reader = Reader(self.path, self.lines, {**self.aliases, **aliases_of(tree)},
                            self.read_strings, offset, self.functions)
            reader.visit(tree)
            self.found += reader.found


def network_address(kind: str, address: str) -> str | None:
    """The address a finding of `kind` carries: `address` for a network finding, else None."""
    if kind == "network":
        return address
    return None


# --- Reading the repo -------------------------------------------------------------------------


def scan(root: Path = ROOT, paths: list[str | Path] | None = None,
         allowed: tuple[Allowed, ...] = ALLOWED) -> list[Finding]:
    """Each finding in the files under `root`, or in the files and folders `paths` names (from
    `root`, or absolute), that `allowed` doesn't cover."""
    found = []
    for file in files_under(root, paths):
        if file.is_file():
            found += findings_in(file_text(file), path_from(root, file), allowed)
        else:
            found.append(Finding(path_from(root, file), 0, "unreadable",
                                 "there is no such file or folder"))
    return found


def stale_entries(root: Path = ROOT, allowed: tuple[Allowed, ...] = ALLOWED) -> list[Finding]:
    """Each entry of `allowed` that matches nothing in the files under `root`, and any that
    names user-copied code, where nothing is allowed."""
    stale = []
    findings_by_file: dict[str, list[Finding]] = {}
    for entry in allowed:
        if entry.file not in findings_by_file:
            findings_by_file[entry.file] = entry_findings(root / entry.file, entry.file)
        if scope_of(entry.file) == "user-copied":
            why = "names user-copied code, where nothing is allowed"
        elif not any(entry.matches(finding) for finding in findings_by_file[entry.file]):
            why = "matches nothing: remove it, or correct it"
        else:
            continue
        stale.append(Finding(entry.file, 0, "stale entry",
                             f"ALLOWED's {entry.kind} entry for {entry.name} in "
                             f"{entry.function} {why}", entry.function, entry.name))
    return stale


def entry_findings(file: Path, path: str) -> list[Finding]:
    """Every finding in the file an entry names, none allowed."""
    if not file.is_file():
        return []
    return all_findings(file_text(file), path)


def files_under(root: Path, paths: list[str | Path] | None) -> list[Path]:
    """Each file the policy reads under `root`, or under each of `paths`; a path that is no
    folder is given back as it is, read or reported missing by `scan`."""
    if paths is None:
        starts = [root]
    else:
        starts = [Path(root, path) for path in paths]
    files = []
    for start in starts:
        if not start.is_dir():
            files.append(start)
            continue
        for folder, subfolders, names in os.walk(start):
            subfolders[:] = sorted(name for name in subfolders
                                   if not not_read(Path(folder, name), root))
            files += [Path(folder, name) for name in sorted(names)
                      if name.lower().endswith(READ_FILES)]
    return files


def is_read(root: Path, file: Path) -> bool:
    """Whether the hook reads `file` in the repo at `root`, before an edit, which may not exist
    yet: a file of a kind it reads, in no folder it skips."""
    if not file.name.lower().endswith(READ_FILES):
        return False
    return not any(not_read(folder, root) for folder in file.parents if root in folder.parents)


def not_read(folder: Path, root: Path) -> bool:
    """Whether reading the repo at `root` skips `folder`, which holds no code of the repo's:
    one NOT_READ names, one of Claude Code's worktrees, which are other checkouts, or a Python's
    own folder, which holds pyvenv.cfg. Nothing in the Toolbox or user-copied code is skipped,
    since a file there could import what a skipped folder holds."""
    path = path_from(root, folder)
    if scope_of(path) != "maintainer":
        return False
    if folder.name in NOT_READ or (folder / "pyvenv.cfg").exists():
        return True
    return path == ".claude/worktrees"


def path_from(root: Path, file: Path) -> str:
    """`file`'s path from `root`, or as it is when it lies outside `root`."""
    try:
        return file.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return file.as_posix()


def file_text(file: Path) -> str:
    """A file's text, as the policy reads it: UTF-8, any byte that isn't replaced."""
    return file.read_text(encoding="utf-8", errors="replace")


def main(arguments: list[str]) -> int:
    paths: list[str | Path] | None = None
    if arguments[1:]:
        paths = [Path(path).resolve() for path in arguments[1:]]
    found = scan(ROOT, paths)
    if paths is None:
        found += stale_entries(ROOT)
    sys.stdout.reconfigure(errors="replace")
    for finding in found:
        print(finding)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
