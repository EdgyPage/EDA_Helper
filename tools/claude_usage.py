"""The Claude usage log: what Claude Code's tokens cost on this repo, and what they bought.

A dev-only record, never exported to main, so the user can show what the repo costs to build and
what it would cost to build again. Run it at the end of each build wave and before each push:

    .venv/Scripts/python tools/claude_usage.py [--transcripts FOLDER]

It writes three files in `usage/`, each anonymized and rewritten whole, so a second run changes
nothing:

- `claude-usage.csv`, the log: one row per session or subagent, day and model, read from
  Claude Code's transcripts of this repo, the one folder under the home folder's
  `.claude/projects` named for the repo's path (each character not a letter or digit a dash).
  It reads only that folder (`--transcripts` names another, for tests), and never settings or
  credentials. Tokens are counted once per request. A session's id is kept only as the first 8
  hex characters of its SHA-256, a day only as its date, and a prompt only as the ticket label
  it names. Rows whose transcripts Claude Code has since pruned (after about 30 days) are kept.
  Beside the tokens: the messages the user typed, the minutes from the day's first line to its
  last, the tool calls by kind, compactions, and the tool calls a hook refused.
- `output.csv`, what the tokens bought: per dev commit whose subject ends "(ticket NN)" or
  "(v1 ticket NN)", the files touched, lines added and removed and tests added, by area. Read
  from `git log`, with no subject or author kept.
- `report.html`, one offline page of both, costed from `PRICES`, the dated price table below.
  Costs are never stored in the log. An optional `usage/baseline.json` the user writes, a list
  of `{"label": ..., "low": ..., "high": ...}` (estimated analyst hours, say), is shown beside
  them; the page shows no baseline when there is none.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from datetime import datetime
from pathlib import Path, PurePath

ROOT = Path(__file__).resolve().parent.parent
USAGE = ROOT / "usage"
LOG_NAME = "claude-usage.csv"
OUTPUT_NAME = "output.csv"
REPORT_NAME = "report.html"
BASELINE_NAME = "baseline.json"
# What a text column holds when there is nothing to say: no parent, no ticket, no model.
NO_VALUE = "-"
DEV = "dev"

# --- The price table --------------------------------------------------------------------------

PRICES_DATE = "2026-11-03"
PRICES_SOURCE = (
    "the claude-api skill bundled with Claude Code 2.1.334: its model table (cached "
    "2026-11-03) for the input, output and cache-read prices, and its prompt-caching guide for "
    "cache writes (5-minute writes at 1.25 times the input price, 1-hour writes at 2 times). "
    "Anthropic's current prices: platform.claude.com/docs/en/about-claude/pricing")


@dataclass(frozen=True)
class Price:
    """One model's prices, in US dollars per million tokens."""

    input: float
    cache_write_5m: float
    cache_write_1h: float
    cache_read: float
    output: float


# Each model the transcripts hold. A model missing here is shown unpriced, never at nothing.
PRICES = {
    "claude-opus-5-5": Price(input=4.00, cache_write_5m=5.00, cache_write_1h=8.00,
                             cache_read=0.20, output=20.00),
    "claude-sonnet-5-5": Price(input=2.00, cache_write_5m=2.50, cache_write_1h=4.00,
                               cache_read=0.10, output=10.00),
}

# --- The records ------------------------------------------------------------------------------

TOKEN_KINDS = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")
# The tool calls' kinds, each a column `calls_<kind>`, and the tools of each; any other tool is
# "other".
TOOL_KINDS = {"read": ("Read", "Grep", "Glob"), "edit": ("Edit", "Write", "NotebookEdit"),
              "shell": ("Bash", "PowerShell"), "agent": ("Agent", "Task")}
CALL_KINDS = (*TOOL_KINDS, "other")


@dataclass(frozen=True)
class UsageRow:
    """One row of the log: a session or subagent's use of one model on one day."""

    date: str
    session: str
    parent: str
    agent: str
    model: str
    ticket: str
    requests: int = 0
    input: int = 0
    cache_write_5m: int = 0
    cache_write_1h: int = 0
    cache_read: int = 0
    output: int = 0
    user_messages: int = 0
    minutes: int = 0
    calls_read: int = 0
    calls_edit: int = 0
    calls_shell: int = 0
    calls_agent: int = 0
    calls_other: int = 0
    compactions: int = 0
    hook_refusals: int = 0


@dataclass(frozen=True)
class OutputRow:
    """What one ticket's commit changed in one area of the repo."""

    date: str
    commit: str
    ticket: str
    area: str
    files: int = 0
    added: int = 0
    removed: int = 0
    tests_added: int = 0


USAGE_COLUMNS = tuple(column.name for column in fields(UsageRow))
OUTPUT_COLUMNS = tuple(column.name for column in fields(OutputRow))
USAGE_TEXT_COLUMNS = ("date", "session", "parent", "agent", "model", "ticket")
OUTPUT_TEXT_COLUMNS = ("date", "commit", "ticket", "area")
# The log's columns that count: every column from `requests` on.
USAGE_COUNT_COLUMNS = USAGE_COLUMNS[len(USAGE_TEXT_COLUMNS):]

# --- Reading a transcript ---------------------------------------------------------------------

# A ticket label, from the first match in a prompt, in this order: the words "build ticket 05",
# "ticket 04 of the EDA Helper v1 map", then a path into the tracker.
TICKET_PATTERNS = (
    (re.compile(r"\bbuild ticket (\d+)", re.IGNORECASE), "build"),
    (re.compile(r"\bticket (\d+) of (?:the )?EDA Helper\b", re.IGNORECASE), "v1"),
    (re.compile(r"\.scratch[\\/]eda-helper-v1-build[\\/]issues[\\/](\d+)-"), "build"),
    (re.compile(r"\.scratch[\\/]eda-helper-v1[\\/](?:issues|research)[\\/](\d+)-"), "v1"),
)
SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
# A tool result that says a PreToolUse or PostToolUse hook refused the call, as Claude Code
# words it: "PreToolUse:Edit hook error: ...". A Stop hook that keeps a turn going refuses no
# tool call, so it isn't counted.
HOOK_REFUSAL = re.compile(r"^\s*(?:Pre|Post)ToolUse:\S+ hook (?:blocking )?error")
# An agent type or a model id is kept only if it is a plain name.
PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}")


@dataclass
class DayActivity:
    """What a transcript shows of one day, beside its tokens."""

    first: datetime
    last: datetime
    user_messages: int = 0
    tool_calls: Counter[str] = field(default_factory=Counter)
    compactions: int = 0
    hook_refusals: int = 0


@dataclass
class Transcript:
    """What one transcript file holds. `requests` maps each request's id to its day, its
    model and its token counts."""

    first_prompt: str = ""
    requests: dict[str, tuple[str, str, dict[str, int]]] = field(default_factory=dict)
    days: dict[str, DayActivity] = field(default_factory=dict)
    tool_call_ids: set[str] = field(default_factory=set)


def project_folder_name(root: PurePath) -> str:
    """The name of Claude Code's transcripts folder for a repo at `root`."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(root))


def transcripts_folder(root: Path) -> Path:
    """Claude Code's transcripts of the repo at `root`, on this computer."""
    return Path.home() / ".claude" / "projects" / project_folder_name(root)


def hash_of(text: str) -> str:
    """The first 8 hex characters of `text`'s SHA-256: an id that names nothing."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def ticket_label(prompt: str) -> str:
    """The ticket a prompt names, such as "build-05" or "v1-04", or NO_VALUE."""
    for pattern, effort in TICKET_PATTERNS:
        match = pattern.search(prompt)
        if match:
            return f"{effort}-{int(match.group(1)):02d}"
    return NO_VALUE


def plain_name(name: object) -> str:
    """`name` if it is a plain name such as "review-spec", else "other"."""
    if isinstance(name, str) and PLAIN_NAME.fullmatch(name):
        return name
    return "other"


def count_in(mapping: object, key: str) -> int:
    """The whole number `mapping` holds at `key`, or 0."""
    if not isinstance(mapping, dict):
        return 0
    value = mapping.get(key)
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return 0


def tokens_of(usage: dict[str, object]) -> dict[str, int]:
    """A request's token counts by kind. Cache writes not split by duration count as 5-minute
    writes, the default."""
    breakdown = usage.get("cache_creation")
    if isinstance(breakdown, dict):
        write_5m = count_in(breakdown, "ephemeral_5m_input_tokens")
        write_1h = count_in(breakdown, "ephemeral_1h_input_tokens")
    else:
        write_5m = count_in(usage, "cache_creation_input_tokens")
        write_1h = 0
    return {"input": count_in(usage, "input_tokens"), "cache_write_5m": write_5m,
            "cache_write_1h": write_1h,
            "cache_read": count_in(usage, "cache_read_input_tokens"),
            "output": count_in(usage, "output_tokens")}


def blocks_of(line: dict[str, object]) -> list[dict[str, object]]:
    """The content blocks of a line's message; none when its content is a plain string."""
    message = line.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("content"), list):
        return []
    return [block for block in message["content"] if isinstance(block, dict)]


def prompt_text(line: dict[str, object]) -> str:
    """The text a user line says, its system reminders taken out; "" for a tool result."""
    message = line.get("message")
    if not isinstance(message, dict):
        return ""
    content = message.get("content")
    if isinstance(content, str):
        text = content
    else:
        texts = [block.get("text") for block in blocks_of(line) if block.get("type") == "text"]
        text = " ".join(item for item in texts if isinstance(item, str))
    return SYSTEM_REMINDER.sub("", text).strip()


def is_prompt(line: dict[str, object]) -> bool:
    """Whether a user line is a prompt: not Claude Code's own note, a compaction summary or a
    tool result."""
    if line.get("isMeta") is True or line.get("isCompactSummary") is True:
        return False
    return "toolUseResult" not in line and prompt_text(line) != ""


def is_typed_message(line: dict[str, object]) -> bool:
    """Whether a user line is a message the user typed. Claude Code marks one with the origin
    "human"; a notification, another session's message or a subagent's prompt has another
    origin or none."""
    origin = line.get("origin")
    if not isinstance(origin, dict) or origin.get("kind") != "human":
        return False
    return is_prompt(line) and not prompt_text(line).startswith("<task-notification>")


def is_hook_refusal(block: dict[str, object]) -> bool:
    """Whether a tool result says a hook refused the call."""
    if block.get("type") != "tool_result" or block.get("is_error") is not True:
        return False
    content = block.get("content")
    if isinstance(content, list):
        texts = [item.get("text") for item in content if isinstance(item, dict)]
        content = " ".join(text for text in texts if isinstance(text, str))
    return isinstance(content, str) and HOOK_REFUSAL.match(content) is not None


def tool_kind(name: object) -> str:
    """The kind of a tool call, one of CALL_KINDS."""
    for kind, tools in TOOL_KINDS.items():
        if name in tools:
            return kind
    return "other"


def read_transcript(path: Path) -> Transcript:
    """Read one transcript file, skipping any line that isn't JSON."""
    transcript = Transcript()
    with path.open(encoding="utf-8", errors="replace") as lines:
        for number, text in enumerate(lines, 1):
            try:
                line = json.loads(text)
            except ValueError:
                continue
            if isinstance(line, dict):
                add_line(transcript, line, f"{path.name}:{number}")
    return transcript


def add_line(transcript: Transcript, line: dict[str, object], where: str) -> None:
    """Add one line of a transcript; `where` names it, for a request with no id."""
    stamp = line.get("timestamp")
    if not isinstance(stamp, str):
        return
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return
    day = stamp[:10]
    if day not in transcript.days:
        transcript.days[day] = DayActivity(first=moment, last=moment)
    activity = transcript.days[day]
    activity.first = min(activity.first, moment)
    activity.last = max(activity.last, moment)
    if line.get("type") == "assistant":
        add_reply(transcript, line, day, where)
    if line.get("type") == "user":
        add_user_line(transcript, line, activity)


def add_reply(transcript: Transcript, line: dict[str, object], day: str, where: str) -> None:
    """Add an assistant line: its request's tokens, kept once per request, and its tool calls,
    each counted once."""
    activity = transcript.days[day]
    for block in blocks_of(line):
        call_id = str(block.get("id"))
        if block.get("type") == "tool_use" and call_id not in transcript.tool_call_ids:
            transcript.tool_call_ids.add(call_id)
            activity.tool_calls[tool_kind(block.get("name"))] += 1
    message = line.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
        return
    model = message.get("model")
    if isinstance(model, str) and model.startswith("<"):
        return  # Claude Code's stand-in for a reply no model wrote, such as "<synthetic>"
    request = line.get("requestId")
    if not isinstance(request, str):
        request = message.get("id")
    if not isinstance(request, str):
        request = where
    transcript.requests[request] = (day, plain_name(model), tokens_of(message["usage"]))


def add_user_line(transcript: Transcript, line: dict[str, object],
                  activity: DayActivity) -> None:
    """Add a user line: the first prompt, a typed message, a compaction, a hook's refusal."""
    if transcript.first_prompt == "" and is_prompt(line):
        transcript.first_prompt = prompt_text(line)
    if is_typed_message(line):
        activity.user_messages += 1
    if line.get("isCompactSummary") is True:
        activity.compactions += 1
    for block in blocks_of(line):
        if is_hook_refusal(block):
            activity.hook_refusals += 1


def agent_type_of(transcript_path: Path) -> str:
    """A subagent's type, from the `.meta.json` beside its transcript, or "unknown"."""
    meta_path = transcript_path.with_name(transcript_path.stem + ".meta.json")
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "unknown"
    if not isinstance(meta, dict) or "agentType" not in meta:
        return "unknown"
    return plain_name(meta["agentType"])


# --- The log ----------------------------------------------------------------------------------


def rows_of_transcript(transcript: Transcript, owner: UsageRow) -> list[UsageRow]:
    """The log's rows for one transcript: one per day and model. `owner` holds the session,
    parent, agent and ticket. A day's minutes, messages and calls go on the row of the model
    it made the most requests of."""
    tokens: dict[tuple[str, str], Counter[str]] = {}
    for day, model, counts in transcript.requests.values():
        tally = tokens.setdefault((day, model), Counter())
        tally.update(counts)
        tally["requests"] += 1
    rows = []
    for day in sorted(set(transcript.days) | {day for day, _ in tokens}):
        models = sorted((model for when, model in tokens if when == day),
                        key=lambda model: (-tokens[(day, model)]["requests"], model))
        if not models:
            models = [NO_VALUE]
        for model in models:
            counts = dict(tokens.get((day, model), Counter()))
            if model == models[0] and day in transcript.days:
                counts.update(activity_counts(transcript.days[day]))
            rows.append(UsageRow(day, owner.session, owner.parent, owner.agent, model,
                                 owner.ticket, **counts))
    return rows


def activity_counts(activity: DayActivity) -> dict[str, int]:
    """A day's counts beside its tokens, by the log's column names."""
    counts = {"user_messages": activity.user_messages,
              "minutes": round((activity.last - activity.first).total_seconds() / 60),
              "compactions": activity.compactions, "hook_refusals": activity.hook_refusals}
    for kind in CALL_KINDS:
        counts[f"calls_{kind}"] = activity.tool_calls[kind]
    return counts


def usage_rows(transcripts: Path) -> tuple[list[UsageRow], set[str]]:
    """The log's rows for every transcript under `transcripts`, and the hashed id of each
    session and subagent read. A request already counted in an earlier file is skipped."""
    rows = []
    sessions_read = set()
    counted: set[str] = set()
    labels = {}
    for path in sorted(transcripts.glob("*.jsonl")):
        transcript = read_transcript(path)
        labels[path.stem] = ticket_label(transcript.first_prompt)
        owner = UsageRow("", hash_of(path.stem), NO_VALUE, "main", "", labels[path.stem])
        rows += rows_of_transcript(uncounted(transcript, counted), owner)
        sessions_read.add(owner.session)
    for path in sorted(transcripts.glob("*/subagents/agent-*.jsonl")):
        transcript = read_transcript(path)
        parent = path.parent.parent.name
        ticket = ticket_label(transcript.first_prompt)
        if ticket == NO_VALUE and parent in labels:
            ticket = labels[parent]
        owner = UsageRow("", hash_of(path.stem.removeprefix("agent-")), hash_of(parent),
                         agent_type_of(path), "", ticket)
        rows += rows_of_transcript(uncounted(transcript, counted), owner)
        sessions_read.add(owner.session)
    return rows, sessions_read


def uncounted(transcript: Transcript, counted: set[str]) -> Transcript:
    """`transcript` without the requests in `counted`, which then holds its own too."""
    for request in set(transcript.requests) & counted:
        del transcript.requests[request]
    counted.update(transcript.requests)
    return transcript


def read_usage_rows(path: Path) -> list[UsageRow]:
    """The log's rows, or none when there is no log yet. A column the log lacks reads as 0."""
    rows = []
    for record in read_records(path):
        texts = {column: record[column] for column in USAGE_TEXT_COLUMNS}
        numbers = {column: whole_number(record.get(column)) for column in USAGE_COUNT_COLUMNS}
        rows.append(UsageRow(**texts, **numbers))
    return rows


def read_output_rows(path: Path) -> list[OutputRow]:
    """`output.csv`'s rows, or none when there is no such file yet."""
    rows = []
    counted = OUTPUT_COLUMNS[len(OUTPUT_TEXT_COLUMNS):]
    for record in read_records(path):
        texts = {column: record[column] for column in OUTPUT_TEXT_COLUMNS}
        numbers = {column: whole_number(record.get(column)) for column in counted}
        rows.append(OutputRow(**texts, **numbers))
    return rows


def read_records(path: Path) -> list[dict[str, str]]:
    """A CSV file's rows by column name, or none when there is no file."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def whole_number(text: str | None) -> int:
    """A cell as a whole number; an empty or missing cell, or git's "-" for a binary file's
    lines, is 0."""
    if text is None or text in ("", "-"):
        return 0
    return int(text)


def write_records(path: Path, columns: tuple[str, ...],
                  rows: list[UsageRow] | list[OutputRow]) -> None:
    """Write rows as CSV with LF line ends, the columns in order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([getattr(row, column) for column in columns])


def update_usage_log(transcripts: Path, usage: Path) -> None:
    """Rewrite the log in `usage` from `transcripts`: every session read gets its rows anew,
    and a session no longer there keeps the rows it had."""
    log = usage / LOG_NAME
    rows, sessions_read = usage_rows(transcripts)
    kept = [row for row in read_usage_rows(log) if row.session not in sessions_read]
    every_row = sorted(kept + rows, key=lambda row: (row.date, row.session, row.model))
    write_records(log, USAGE_COLUMNS, every_row)


# --- What the tokens bought, from git ---------------------------------------------------------

COMMIT_START = "\x01"
COMMIT_TICKET = re.compile(r"\((?P<v1>v1 )?ticket (?P<number>\d+)\)\s*$")
COMMIT_SCOPE = re.compile(r"^\w+\((?P<scope>[^)]*)\)")
NUMSTAT = re.compile(r"^(\d+|-)\t(\d+|-)\t(.+)$")
AREAS = ("eda_helper", "tests", "tools", "docs", ".scratch", "other")


def git(repo: Path, *args: str) -> str:
    """Run git in `repo`, and return what it prints; a failure stops the run with git's
    words."""
    process = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                             encoding="utf-8", check=False)
    if process.returncode != 0:
        raise ValueError(f"`git {' '.join(args)}` failed: {process.stderr.strip()}")
    return process.stdout


def commit_ticket(subject: str) -> str:
    """The ticket a commit's subject ends with, such as "build-08" for "feat(v1-build): ...
    (ticket 08)", "v1-05" for "chore(v1): ... (ticket 05)" or "... (v1 ticket 05)"; or
    NO_VALUE."""
    match = COMMIT_TICKET.search(subject)
    if not match:
        return NO_VALUE
    scope = COMMIT_SCOPE.match(subject)
    effort = "v1"
    if match.group("v1") is None and scope and "build" in scope.group("scope"):
        effort = "build"
    return f"{effort}-{int(match.group('number')):02d}"


def area_of(path: str) -> str:
    """The area of the repo a file is in, one of AREAS."""
    top = path.split("/", 1)[0]
    if top in AREAS:
        return top
    return "other"


def output_rows(repo: Path) -> list[OutputRow]:
    """What each ticket's commit on dev changed, oldest first, by area."""
    text = git(repo, "-c", "core.quotePath=false", "log", DEV, "--reverse", "--no-renames",
               "--numstat", "--patch", "--unified=0", "--format=%x01%h%x09%cs%x09%s")
    rows = []
    for commit in text.split(COMMIT_START)[1:]:
        rows += rows_of_commit(commit)
    return rows


def rows_of_commit(text: str) -> list[OutputRow]:
    """One commit's rows, from its line "hash, date, subject", its numstat lines and then its
    patch; none for a commit that names no ticket."""
    header, _, body = text.partition("\n")
    commit, date, subject = header.split("\t", 2)
    ticket = commit_ticket(subject)
    if ticket == NO_VALUE:
        return []
    counts: dict[str, Counter[str]] = {}
    in_patch = False
    area = "other"
    previous = ""
    for line in body.splitlines():
        numbers = NUMSTAT.match(line)
        if line.startswith("diff --git "):
            in_patch = True
        elif not in_patch and numbers:
            tally = counts.setdefault(area_of(numbers.group(3)), Counter())
            tally["files"] += 1
            tally["added"] += whole_number(numbers.group(1))
            tally["removed"] += whole_number(numbers.group(2))
        elif line.startswith("+++ ") and previous.startswith("--- "):
            area = area_of(line.removeprefix("+++ ").removeprefix("b/"))
        elif in_patch and is_added_test(line):
            counts.setdefault(area, Counter())["tests_added"] += 1
        previous = line
    return [OutputRow(date, commit, ticket, name, **counts[name]) for name in AREAS
            if name in counts]


def is_added_test(line: str) -> bool:
    """Whether a patch line adds a test function."""
    return line.startswith("+") and line[1:].lstrip().startswith(("def test_",
                                                                   "async def test_"))


def update_output_log(repo: Path, usage: Path) -> None:
    """Rewrite `output.csv` in `usage` from the repo's dev history."""
    write_records(usage / OUTPUT_NAME, OUTPUT_COLUMNS, output_rows(repo))


# --- Costs and totals -------------------------------------------------------------------------


def tokens_in(row: UsageRow) -> int:
    """All the tokens of a row, of every kind."""
    return sum(getattr(row, kind) for kind in TOKEN_KINDS)


def cost_of(row: UsageRow) -> float | None:
    """A row's estimated cost in US dollars, or None when its model has no price. A row with
    no tokens costs nothing, priced or not."""
    if tokens_in(row) == 0:
        return 0.0
    if row.model not in PRICES:
        return None
    price = PRICES[row.model]
    dollars = sum(getattr(row, kind) * getattr(price, kind) for kind in TOKEN_KINDS)
    return dollars / 1_000_000


@dataclass
class Total:
    """The log's rows added up for one name: a ticket, a model, an agent kind or a day.
    `counts` adds up each counting column of the log."""

    tokens: int = 0
    cost: float = 0.0
    unpriced_tokens: int = 0
    counts: Counter[str] = field(default_factory=Counter)


def totals_by(rows: list[UsageRow], key: Callable[[UsageRow], str]) -> dict[str, Total]:
    """The rows added up by `key`, such as each row's ticket."""
    totals: dict[str, Total] = {}
    for row in rows:
        total = totals.setdefault(key(row), Total())
        total.tokens += tokens_in(row)
        cost = cost_of(row)
        if cost is None:
            total.unpriced_tokens += tokens_in(row)
        else:
            total.cost += cost
        for column in USAGE_COUNT_COLUMNS:
            total.counts[column] += getattr(row, column)
    return totals


@dataclass
class Output:
    """What the commits of one ticket or stage bought. `counts` holds the files touched, the
    tests added, and the lines added in each area as `added_<area>`."""

    commits: set[str] = field(default_factory=set)
    tickets: set[str] = field(default_factory=set)
    counts: Counter[str] = field(default_factory=Counter)


def output_by(rows: list[OutputRow], key: Callable[[OutputRow], str]) -> dict[str, Output]:
    """The commits' rows added up by `key`, such as each row's ticket."""
    outputs: dict[str, Output] = {}
    for row in rows:
        output = outputs.setdefault(key(row), Output())
        output.commits.add(row.commit)
        output.tickets.add(row.ticket)
        output.counts["files"] += row.files
        output.counts["tests_added"] += row.tests_added
        output.counts[f"added_{row.area}"] += row.added
    return outputs


def stage_of(ticket: str) -> str:
    """The stage a ticket label belongs to: its effort, "v1" or "build", or NO_VALUE."""
    if ticket == NO_VALUE:
        return NO_VALUE
    return ticket.split("-", 1)[0]


def read_baseline(usage: Path) -> list[dict[str, object]] | None:
    """The user's baseline estimates, or None when there is no `baseline.json`. Each entry is
    `{"label": text, "low": number, "high": number}`."""
    path = usage / BASELINE_NAME
    if not path.is_file():
        return None
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError(f"{BASELINE_NAME} must hold a list of {{label, low, high}}")
    for entry in entries:
        if not is_baseline_entry(entry):
            raise ValueError(f"{BASELINE_NAME}: {entry!r} isn't {{label, low, high}}: a text "
                             "label, and numbers for low and high")
    return entries


def is_baseline_entry(entry: object) -> bool:
    """Whether a baseline entry has a text label and numbers for low and high."""
    if not isinstance(entry, dict) or not isinstance(entry.get("label"), str):
        return False
    numbers = [entry.get("low"), entry.get("high")]
    return all(isinstance(value, int | float) and not isinstance(value, bool)
               for value in numbers)


# --- The page ---------------------------------------------------------------------------------

# Every colour of the page, written once: each token's light and dark value.
COLOURS = {
    "surface": ("#ffffff", "#191919"),
    "text": ("#191919", "#efefef"),
    "text-muted": ("#666666", "#9c9c9c"),
    "rule": ("#dddddd", "#3a3a3a"),
    "tile": ("#f4f6f8", "#232629"),
    "bar": ("#257de0", "#338ced"),
}
PAGE_CSS = """
body { margin: 2rem auto; max-width: 62rem; padding: 0 1rem; background: var(--surface);
  color: var(--text); font: 15px/1.5 system-ui, sans-serif; }
h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
h2 { font-size: 1.15rem; margin-top: 2.25rem; border-bottom: 1px solid var(--rule); }
.muted, .tile-label, figcaption { color: var(--text-muted); }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr));
  gap: 0.75rem; margin: 1.25rem 0; }
.tile { background: var(--tile); border-radius: 6px; padding: 0.75rem; }
.tile-value { font-size: 1.4rem; font-weight: 600; margin: 0; }
.tile-label { font-size: 0.85rem; margin: 0.15rem 0 0; }
table { border-collapse: collapse; margin: 0.75rem 0; font-variant-numeric: tabular-nums; }
th, td { padding: 0.2rem 0.6rem; border-bottom: 1px solid var(--rule); text-align: right; }
th:first-child, td:first-child { text-align: left; white-space: nowrap; }
th { font-weight: 600; }
figure { margin: 1rem 0; }
svg text { fill: var(--text); font-size: 12px; }
svg .value, svg .axis { fill: var(--text-muted); }
svg .bar { fill: var(--bar); }
svg .baseline { stroke: var(--rule); }
"""
CHART_WIDTH = 640
LABEL_WIDTH = 170
BAR_SPACE = 360
ROW_HEIGHT = 22
COLUMN_HEIGHT = 160
WIDEST_COLUMN = 40
STAGE_NAMES = {"v1": "v1 map: planning and the guards", "build": "Toolbox build",
               NO_VALUE: "No ticket named"}
KIND_NAMES = {"input": "Input", "cache_writes": "Cache writes", "cache_read": "Cache reads",
              "output": "Output"}


def colour_css() -> str:
    """The colour tokens, light and then dark, as CSS custom properties."""
    light = " ".join(f"--{name}: {pair[0]};" for name, pair in COLOURS.items())
    dark = " ".join(f"--{name}: {pair[1]};" for name, pair in COLOURS.items())
    return (f":root {{ color-scheme: light; {light} }}\n"
            f"@media (prefers-color-scheme: dark) {{ :root {{ color-scheme: dark; {dark} }} }}")


def money(dollars: float) -> str:
    """Dollars as "$1,234.56"."""
    return f"${dollars:,.2f}"


def cost_text(total: Total) -> str:
    """A total's estimated cost, saying so when some or all of its tokens have no price."""
    if total.unpriced_tokens == 0:
        return money(total.cost)
    if total.unpriced_tokens == total.tokens:
        return "unpriced"
    return f"{money(total.cost)} + unpriced"


def percent(part: int, whole: int) -> float:
    """`part` as a percentage of `whole`; 0 when `whole` is 0."""
    if whole == 0:
        return 0.0
    return 100 * part / whole


def cache_hit_rate(total: Total) -> float:
    """The percentage of a total's input tokens read from the cache."""
    counts = total.counts
    every_input = (counts["input"] + counts["cache_write_5m"] + counts["cache_write_1h"]
                   + counts["cache_read"])
    return percent(counts["cache_read"], every_input)


def escaped(value: object) -> str:
    """Any value as text a page can show."""
    return html.escape(str(value))


def table_html(headers: list[str], rows: list[list[object]]) -> str:
    """A plain table, each cell escaped."""
    head = "".join(f"<th>{escaped(header)}</th>" for header in headers)
    body = []
    for row in rows:
        cells = "".join(f"<td>{escaped(cell)}</td>" for cell in row)
        body.append(f"<tr>{cells}</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def bar_chart(title: str, bars: list[tuple[str, float, str]]) -> str:
    """A horizontal bar chart: each bar's label, value and value as shown. Hovering a bar shows
    its label and value."""
    if not bars:
        return ""
    height = ROW_HEIGHT * len(bars) + 4
    largest = max(value for _, value, _ in bars)
    marks = []
    for number, (label, value, shown) in enumerate(bars):
        top = number * ROW_HEIGHT + 2
        width = 0
        if largest > 0:
            width = round(BAR_SPACE * value / largest)
        marks.append(
            f'<g><title>{escaped(label)}: {escaped(shown)}</title>'
            f'<text x="0" y="{top + 15}">{escaped(label)}</text>'
            f'<rect class="bar" x="{LABEL_WIDTH}" y="{top + 3}" width="{width}" height="14" '
            f'rx="2"/><text class="value" x="{LABEL_WIDTH + width + 6}" y="{top + 15}">'
            f'{escaped(shown)}</text></g>')
    return (f'<figure><figcaption>{escaped(title)}</figcaption><svg role="img" '
            f'aria-label="{escaped(title)}" viewBox="0 0 {CHART_WIDTH} {height}" '
            f'width="{CHART_WIDTH}" height="{height}">{"".join(marks)}</svg></figure>')


def column_chart(title: str, columns: list[tuple[str, float, str]]) -> str:
    """A column chart over days: each column's day, value and value as shown, the first and
    last day named under it. Hovering a column shows its day and value."""
    if not columns:
        return ""
    step = min(CHART_WIDTH / len(columns), WIDEST_COLUMN)
    largest = max(value for _, value, _ in columns)
    marks = []
    for number, (label, value, shown) in enumerate(columns):
        height = 0
        if largest > 0:
            height = round(COLUMN_HEIGHT * value / largest)
        marks.append(
            f'<g><title>{escaped(label)}: {escaped(shown)}</title><rect class="bar" '
            f'x="{round(number * step + 1)}" y="{COLUMN_HEIGHT - height}" '
            f'width="{max(round(step) - 2, 1)}" height="{height}" rx="2"/></g>')
    # The last day's name ends under the last column, but no nearer the first's than the width
    # of a label, so the two never overlap.
    right_edge = max(round(len(columns) * step), LABEL_WIDTH)
    axis = (f'<line class="baseline" x1="0" x2="{right_edge}" y1="{COLUMN_HEIGHT}" '
            f'y2="{COLUMN_HEIGHT}"/><text class="axis" x="0" y="{COLUMN_HEIGHT + 16}">'
            f'{escaped(columns[0][0])}</text>')
    if len(columns) > 1:
        axis += (f'<text class="axis" x="{right_edge}" y="{COLUMN_HEIGHT + 16}" '
                 f'text-anchor="end">{escaped(columns[-1][0])}</text>')
    total_height = COLUMN_HEIGHT + 22
    return (f'<figure><figcaption>{escaped(title)}</figcaption><svg role="img" '
            f'aria-label="{escaped(title)}" viewBox="0 0 {CHART_WIDTH} {total_height}" '
            f'width="{CHART_WIDTH}" height="{total_height}">{"".join(marks)}{axis}</svg>'
            '</figure>')


def tile(value: str, label: str) -> str:
    """One headline number and what it counts."""
    return (f'<div class="tile"><p class="tile-value">{escaped(value)}</p>'
            f'<p class="tile-label">{escaped(label)}</p></div>')


def headline_html(rows: list[UsageRow], output: list[OutputRow]) -> str:
    """The headline row: the cost, and what it bought."""
    everything = totals_by(rows, key=lambda row: "all").get("all", Total())
    bought = output_by(output, key=lambda row: "all").get("all", Output())
    tickets = len(bought.tickets)
    per_ticket = "none yet"
    if tickets > 0:
        per_ticket = money(everything.cost / tickets)
    lines = bought.counts["added_eda_helper"] + bought.counts["added_tests"]
    tiles = [
        tile(cost_text(everything), "Cost to replicate: every token at the prices below"),
        tile(f"{tickets:,}", "Tickets resolved: tickets a commit names"),
        tile(f"{lines:,}", "Toolbox and test lines written"),
        tile(f"{bought.counts['tests_added']:,}", "Tests written"),
        tile(f"{everything.counts['user_messages']:,}", "Messages the user typed"),
        tile(per_ticket, "Cost per ticket resolved: all the cost over the tickets"),
    ]
    note = ""
    if everything.unpriced_tokens > 0:
        note = (f'<p class="muted">{everything.unpriced_tokens:,} tokens are of a model with '
                "no price in the table, so every cost leaves them out.</p>")
    return f'<div class="tiles">{"".join(tiles)}</div>{note}'


def ticket_order(ticket: str) -> tuple[int, str]:
    """Sort tickets by stage, v1 first, then by label; any other label last."""
    stages = list(STAGE_NAMES)
    if stage_of(ticket) not in stages:
        return (len(stages), ticket)
    return (stages.index(stage_of(ticket)), ticket)


def capability_row(name: str, total: Total, bought: Output) -> list[object]:
    """One row of a capability table: the cost beside what it bought."""
    return [name, cost_text(total), f"{total.tokens:,}", total.counts["user_messages"],
            len(bought.tickets), len(bought.commits), f"{bought.counts['added_eda_helper']:,}",
            f"{bought.counts['added_tests']:,}", bought.counts["tests_added"],
            bought.counts["files"]]


CAPABILITY_HEADERS = ["Estimated cost", "Tokens", "Messages typed", "Tickets resolved",
                      "Commits", "Toolbox lines", "Test lines", "Tests written",
                      "Files touched"]


def capability_html(rows: list[UsageRow], output: list[OutputRow]) -> str:
    """Capability beside cost, per stage and per ticket."""
    stage_totals = totals_by(rows, key=lambda row: stage_of(row.ticket))
    stage_bought = output_by(output, key=lambda row: stage_of(row.ticket))
    stage_table = []
    for stage, name in STAGE_NAMES.items():
        if stage in stage_totals or stage in stage_bought:
            stage_table.append(capability_row(name, stage_totals.get(stage, Total()),
                                              stage_bought.get(stage, Output())))
    totals = totals_by(rows, key=lambda row: row.ticket)
    bought = output_by(output, key=lambda row: row.ticket)
    ticket_table = []
    costs = []
    for ticket in sorted(set(totals) | set(bought), key=ticket_order):
        total = totals.get(ticket, Total())
        ticket_table.append(capability_row(ticket, total, bought.get(ticket, Output())))
        if ticket in totals:
            costs.append((ticket, total.cost, cost_text(total)))
    return ("<h2>Capability beside cost</h2>"
            "<p class=\"muted\">A session's ticket comes from its first prompt, and a "
            "subagent with none takes its session's. What a ticket bought comes from the dev "
            "commits whose subject names it; lines are lines added. The v1 map planned EDA "
            "Helper and built its guards; the Toolbox build writes the Toolbox.</p>"
            + table_html(["Stage", *CAPABILITY_HEADERS], stage_table)
            + table_html(["Ticket", *CAPABILITY_HEADERS], ticket_table)
            + bar_chart("Estimated cost by ticket", costs))


def baseline_html(baseline: list[dict[str, object]] | None) -> str:
    """The user's own baseline estimates, or nothing when there are none."""
    if baseline is None:
        return ""
    rows = [[entry["label"], entry["low"], entry["high"]] for entry in baseline]
    return ("<h2>Baseline</h2><p class=\"muted\">The user's own estimates, from "
            f"usage/{BASELINE_NAME}, to set beside the cost.</p>"
            + table_html(["Estimate", "Low", "High"], rows))


def tokens_html(rows: list[UsageRow]) -> str:
    """Where the tokens went: by kind, the cache hit rate, the model mix, by agent kind."""
    everything = totals_by(rows, key=lambda row: "all").get("all", Total())
    counts = everything.counts
    kinds = {"input": counts["input"],
             "cache_writes": counts["cache_write_5m"] + counts["cache_write_1h"],
             "cache_read": counts["cache_read"], "output": counts["output"]}
    by_kind = [(KIND_NAMES[kind], tokens, f"{tokens:,}") for kind, tokens in kinds.items()]
    models = totals_by(rows, key=lambda row: row.model)
    mix = [(model, percent(total.tokens, everything.tokens),
            f"{percent(total.tokens, everything.tokens):.1f}%")
           for model, total in sorted(models.items())]
    model_table = [[model, cost_text(total), f"{total.tokens:,}", total.counts["requests"],
                    f"{cache_hit_rate(total):.1f}%"] for model, total in sorted(models.items())]
    agents = totals_by(rows, key=lambda row: row.agent)
    agent_costs = [(agent, total.cost, cost_text(total))
                   for agent, total in sorted(agents.items(), key=lambda item: -item[1].cost)]
    return ("<h2>Where the tokens went</h2>"
            + bar_chart("Tokens by kind", by_kind)
            + f"<p>Cache hit rate: {cache_hit_rate(everything):.1f}% of input tokens were read "
            "from the cache, at a tenth of the input price or less.</p>"
            + bar_chart("Model mix: share of all tokens", mix)
            + table_html(["Model", "Estimated cost", "Tokens", "Requests", "Cache hit rate"],
                         model_table)
            + bar_chart("Estimated cost by agent kind", agent_costs))


def days_html(rows: list[UsageRow]) -> str:
    """Cost and cache hit rate by day."""
    days = sorted(totals_by(rows, key=lambda row: row.date).items())
    costs = [(day, total.cost, cost_text(total)) for day, total in days]
    rates = [(day, cache_hit_rate(total), f"{cache_hit_rate(total):.1f}%")
             for day, total in days]
    table = [[day, cost_text(total), f"{total.tokens:,}", total.counts["requests"],
              total.counts["user_messages"], f"{cache_hit_rate(total):.1f}%"]
             for day, total in days]
    return ("<h2>By day</h2>" + column_chart("Estimated cost by day", costs)
            + column_chart("Cache hit rate by day", rates)
            + table_html(["Day", "Estimated cost", "Tokens", "Requests", "Messages typed",
                          "Cache hit rate"], table))


def work_shape_html(rows: list[UsageRow]) -> str:
    """How the work was done, by agent kind: time, tool calls, compactions, refusals."""
    agents = totals_by(rows, key=lambda row: row.agent)
    table = []
    for agent, total in sorted(agents.items()):
        counts = total.counts
        table.append([agent, counts["requests"], f"{counts['minutes']:,}",
                      *[counts[f"calls_{kind}"] for kind in CALL_KINDS],
                      counts["compactions"], counts["hook_refusals"]])
    return ("<h2>Work shape</h2><p class=\"muted\">Minutes run from each session's first "
            "line to its last on each day, so idle time counts. Hook refusals are tool calls "
            "a guard of the repo stopped.</p>"
            + table_html(["Agent kind", "Requests", "Minutes", "Reads", "Edits", "Shell",
                          "Agents", "Other calls", "Compactions", "Hook refusals"], table))


def prices_html() -> str:
    """The price table, its date and its source."""
    rows = []
    for model, price in sorted(PRICES.items()):
        rows.append([model, *[f"${getattr(price, kind):.2f}" for kind in TOKEN_KINDS]])
    return ("<h2>Prices</h2>"
            + table_html(["Model", "Input", "5-minute cache write", "1-hour cache write",
                          "Cache read", "Output"], rows)
            + f"<p class=\"muted\">US dollars per million tokens, as of {PRICES_DATE}, from "
            f"{escaped(PRICES_SOURCE)}. A model not in this table is shown unpriced.</p>")


def report_html(rows: list[UsageRow], output: list[OutputRow],
                baseline: list[dict[str, object]] | None) -> str:
    """The whole report page."""
    days = sorted({row.date for row in rows})
    covered = "no sessions yet"
    if days:
        covered = f"{days[0]} to {days[-1]}"
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>EDA Helper: what Claude Code cost, and what it bought</title>"
            f"<style>{colour_css()}{PAGE_CSS}</style></head><body>"
            "<h1>EDA Helper: what Claude Code cost, and what it bought</h1>"
            f"<p class=\"muted\">Sessions from {escaped(covered)}, counted from Claude Code's "
            "transcripts of this repo; costs are estimates at the API prices at the foot of "
            "the page.</p>"
            + headline_html(rows, output) + capability_html(rows, output)
            + baseline_html(baseline) + tokens_html(rows) + days_html(rows)
            + work_shape_html(rows) + prices_html() + "</body></html>\n")


def write_report(usage: Path) -> None:
    """Write the report page in `usage` from the logs there, and the baseline if any."""
    page = report_html(read_usage_rows(usage / LOG_NAME),
                       read_output_rows(usage / OUTPUT_NAME), read_baseline(usage))
    usage.mkdir(parents=True, exist_ok=True)
    (usage / REPORT_NAME).write_text(page, encoding="utf-8", newline="\n")


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Update the Claude usage log and its report.")
    parser.add_argument("--transcripts", type=Path,
                        help="the transcripts folder to read, in place of this repo's")
    options = parser.parse_args(arguments)
    transcripts = options.transcripts
    if transcripts is None:
        transcripts = transcripts_folder(ROOT)
    if not transcripts.is_dir():
        print("No transcripts of this repo on this computer: the log keeps its rows.")
    try:
        update_usage_log(transcripts, USAGE)
        update_output_log(ROOT, USAGE)
        write_report(USAGE)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Wrote usage/{LOG_NAME}, usage/{OUTPUT_NAME} and usage/{REPORT_NAME}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
