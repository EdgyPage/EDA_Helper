"""The Claude usage log, `tools/claude_usage.py`: what it counts, what it keeps, what it hides.

Each test builds a made-up transcripts folder in `tmp_path`, shaped as Claude Code writes one:
a `<session>.jsonl` per session, and `<session>/subagents/agent-<id>.jsonl` beside its
`agent-<id>.meta.json`; the tests of `output.csv` build a made-up git repo. Nothing here reads
the real transcripts or the repo's own history.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path, PurePosixPath

import pytest

import claude_usage
import code_audit
import local_paths
import offline_policy

SESSION = "11111111-aaaa-4bbb-8ccc-000000000001"
OTHER_SESSION = "22222222-aaaa-4bbb-8ccc-000000000002"
AGENT = "a0123456789abcdef"
OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
# Text that must never reach the log or the page: a prompt's words, a folder, a branch, a title.
SECRET_PROMPT = "Quartzwhistle build ticket 07 for the plant at Lindenfeld"
SECRET_FOLDER = "D:/Quartzwhistle-Projects/Lindenfeld"
SECRET_BRANCH = "feature/quartzwhistle-lindenfeld"
SECRET_TITLE = "Lindenfeld session title"
SECRET_SUBJECT = "Quartzwhistle subject line"
HUMAN = {"kind": "human"}


def hash_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def prompt_line(text: str, timestamp: str = "2026-11-01T08:00:00.000Z",
                **extra: object) -> dict[str, object]:
    """A user line, with the fields Claude Code writes beside it."""
    line = {"type": "user", "sessionId": SESSION, "timestamp": timestamp,
            "cwd": SECRET_FOLDER, "gitBranch": SECRET_BRANCH,
            "message": {"role": "user", "content": text}}
    line.update(extra)
    return line


def tool_result_line(text: str, timestamp: str, is_error: bool) -> dict[str, object]:
    """A user line carrying one tool's result."""
    block = {"type": "tool_result", "tool_use_id": "toolu_1", "is_error": is_error,
             "content": [{"type": "text", "text": text}]}
    return {"type": "user", "sessionId": SESSION, "timestamp": timestamp,
            "toolUseResult": text, "message": {"role": "user", "content": [block]}}


def reply_line(request: str, timestamp: str, model: str = OPUS, input_tokens: int = 10,
               write_5m: int = 100, write_1h: int = 1000, read: int = 10000,
               output: int = 5, tools: tuple[tuple[str, str], ...] = ()) -> dict[str, object]:
    """One line of an assistant's reply, carrying its request's usage and any tool calls, each
    an (id, tool name)."""
    usage = {"input_tokens": input_tokens, "cache_creation_input_tokens": write_5m + write_1h,
             "cache_read_input_tokens": read, "output_tokens": output,
             "cache_creation": {"ephemeral_5m_input_tokens": write_5m,
                                "ephemeral_1h_input_tokens": write_1h}}
    content: list[dict[str, object]] = [{"type": "text", "text": SECRET_PROMPT}]
    for call_id, name in tools:
        content.append({"type": "tool_use", "id": call_id, "name": name, "input": {}})
    return {"type": "assistant", "sessionId": SESSION, "requestId": request,
            "timestamp": timestamp, "cwd": SECRET_FOLDER, "gitBranch": SECRET_BRANCH,
            "message": {"model": model, "role": "assistant", "usage": usage,
                        "content": content}}


def write_transcript(path: Path, lines: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(line) + "\n" for line in lines)
    path.write_text(text, encoding="utf-8")


def write_session(folder: Path, lines: list[dict[str, object]],
                  session: str = SESSION) -> None:
    write_transcript(folder / f"{session}.jsonl", lines)


def write_subagent(folder: Path, lines: list[dict[str, object]], agent_type: str | None,
                   session: str = SESSION, agent: str = AGENT) -> None:
    subagents = folder / session / "subagents"
    write_transcript(subagents / f"agent-{agent}.jsonl", lines)
    meta: dict[str, object] = {"description": SECRET_TITLE, "toolUseId": "toolu_x"}
    if agent_type is not None:
        meta["agentType"] = agent_type
    (subagents / f"agent-{agent}.meta.json").write_text(json.dumps(meta), encoding="utf-8")


def records_of(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def rows_of(transcripts: Path, usage: Path) -> list[dict[str, str]]:
    """The log's rows after one run, as the CSV holds them."""
    claude_usage.update_usage_log(transcripts, usage)
    return records_of(usage / claude_usage.LOG_NAME)


def page_of(usage: Path) -> str:
    claude_usage.write_report(usage)
    return (usage / claude_usage.REPORT_NAME).read_text(encoding="utf-8")


# --- The log --------------------------------------------------------------------------------


def test_the_project_folder_is_the_repo_path_with_each_other_character_a_dash() -> None:
    assert (claude_usage.project_folder_name(PurePosixPath("/srv/code repos/EDA_Helper"))
            == "-srv-code-repos-EDA-Helper")


def test_a_request_on_several_lines_is_counted_once(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("Hello"),
        reply_line("req_1", "2026-11-01T08:00:01.000Z"),
        reply_line("req_1", "2026-11-01T08:00:02.000Z"),
        reply_line("req_1", "2026-11-01T08:00:03.000Z"),
        reply_line("req_2", "2026-11-01T08:01:00.000Z", output=7),
    ])
    [row] = rows_of(transcripts, tmp_path / "usage")
    assert row["requests"] == "2"
    assert (row["input"], row["cache_write_5m"], row["cache_write_1h"]) == ("20", "200", "2000")
    assert (row["cache_read"], row["output"]) == ("20000", "12")


def test_each_day_has_a_row_of_its_own_with_no_time(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("Hello", "2026-11-01T23:58:00.000Z"),
        reply_line("req_1", "2026-11-01T23:59:00.000Z"),
        reply_line("req_2", "2026-11-02T00:01:00.000Z"),
        reply_line("req_3", "2026-11-02T09:00:00.000Z"),
    ])
    rows = rows_of(transcripts, tmp_path / "usage")
    assert [(row["date"], row["requests"]) for row in rows] == [
        ("2026-11-01", "1"), ("2026-11-02", "2")]


def test_a_main_session_is_hashed_and_has_no_parent(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [prompt_line("Hello"), reply_line("r", "2026-11-01T08:00:00Z")])
    [row] = rows_of(transcripts, tmp_path / "usage")
    assert (row["session"], row["parent"], row["agent"]) == (hash_of(SESSION), "-", "main")
    assert row["model"] == OPUS


def test_a_subagent_names_its_parent_and_its_type(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [prompt_line("Hello"), reply_line("r1", "2026-11-01T08:00:00Z")])
    write_subagent(transcripts, [prompt_line("Review it"),
                                 reply_line("r2", "2026-11-01T08:05:00Z")], "review-spec")
    rows = rows_of(transcripts, tmp_path / "usage")
    [subagent] = [row for row in rows if row["agent"] != "main"]
    assert subagent["agent"] == "review-spec"
    assert (subagent["session"], subagent["parent"]) == (hash_of(AGENT), hash_of(SESSION))


def test_a_subagent_with_no_type_says_so(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [prompt_line("Hello")])
    write_subagent(transcripts, [prompt_line("Go"), reply_line("r", "2026-11-01T08:00:00Z")],
                   None)
    rows = rows_of(transcripts, tmp_path / "usage")
    assert [row["agent"] for row in rows if row["parent"] != "-"] == ["unknown"]


def test_two_models_on_one_day_get_a_row_each(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("Hello", "2026-11-01T08:00:00Z", origin=HUMAN),
        reply_line("r1", "2026-11-01T08:01:00Z", model=SONNET),
        reply_line("r2", "2026-11-01T08:02:00Z"),
        reply_line("r3", "2026-11-01T08:03:00Z"),
    ])
    rows = rows_of(transcripts, tmp_path / "usage")
    assert sorted((row["model"], row["requests"], row["user_messages"]) for row in rows) == [
        (OPUS, "2", "1"), (SONNET, "1", "0")]


@pytest.mark.parametrize(("prompt", "label"), [
    ("Please do build ticket 05 now.", "build-05"),
    ("You are implementing one build ticket.\nTicket: build ticket 7, x", "build-07"),
    ("Resolve ticket 04 of the EDA Helper v1 map.", "v1-04"),
    ("The spec is `.scratch/eda-helper-v1-build/issues/11-effect-sizes.md`.", "build-11"),
    ("Read `.scratch/eda-helper-v1/research/12-finding-periods.md` first.", "v1-12"),
    ("Tidy the README.", "-"),
])
def test_a_ticket_label_is_matched_from_the_first_prompt(prompt: str, label: str) -> None:
    assert claude_usage.ticket_label(prompt) == label


def test_the_ticket_comes_from_the_first_prompt_past_system_reminders(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("<system-reminder>\nbuild ticket 99 is idle\n</system-reminder>"),
        prompt_line("<system-reminder>build ticket 98</system-reminder>Do build ticket 03."),
        prompt_line("Now build ticket 04."),
        reply_line("r", "2026-11-01T08:00:00Z"),
    ])
    [row] = rows_of(transcripts, tmp_path / "usage")
    assert row["ticket"] == "build-03"


def test_a_subagent_with_no_label_takes_its_parent_s(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [prompt_line("Work on build ticket 06."),
                                reply_line("r1", "2026-11-01T08:00:00Z")])
    write_subagent(transcripts, [prompt_line("Review the change."),
                                 reply_line("r2", "2026-11-01T08:05:00Z")], "review-spec")
    write_subagent(transcripts, [prompt_line("Read build ticket 09."),
                                 reply_line("r3", "2026-11-01T08:06:00Z")], "general-purpose",
                   agent="a99")
    rows = rows_of(transcripts, tmp_path / "usage")
    assert sorted((row["agent"], row["ticket"]) for row in rows) == [
        ("general-purpose", "build-09"), ("main", "build-06"), ("review-spec", "build-06")]


def test_only_the_messages_the_user_typed_are_counted(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("Start build ticket 01", origin=HUMAN),
        prompt_line("Yes, commit", "2026-11-01T08:10:00Z", origin=HUMAN),
        prompt_line("<task-notification>done</task-notification>", origin=HUMAN),
        prompt_line("<task-notification>done</task-notification>",
                    origin={"kind": "task-notification"}),
        prompt_line("Another Claude session sent a message", isMeta=True),
        prompt_line("Stop hook feedback: keep going", isMeta=True, origin=HUMAN),
        prompt_line("This session is being continued", isCompactSummary=True, origin=HUMAN),
        prompt_line("<system-reminder>a note</system-reminder>", origin=HUMAN),
        tool_result_line("file text", "2026-11-01T08:11:00Z", is_error=False),
        reply_line("r1", "2026-11-01T08:12:00Z"),
    ])
    write_subagent(transcripts, [prompt_line("Review it"),
                                 reply_line("r2", "2026-11-01T08:05:00Z")], "review-spec")
    rows = rows_of(transcripts, tmp_path / "usage")
    assert sorted((row["agent"], row["user_messages"]) for row in rows) == [
        ("main", "2"), ("review-spec", "0")]


def test_minutes_run_from_a_day_s_first_line_to_its_last(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("Hello", "2026-11-01T08:00:00Z"),
        reply_line("r1", "2026-11-01T08:30:00Z"),
        tool_result_line("ok", "2026-11-01T09:15:29Z", is_error=False),
        reply_line("r2", "2026-11-02T10:00:00Z"),
    ])
    rows = rows_of(transcripts, tmp_path / "usage")
    assert [(row["date"], row["minutes"]) for row in rows] == [
        ("2026-11-01", "75"), ("2026-11-02", "0")]


def test_tool_calls_are_counted_by_kind_and_once_each(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    calls = (("t1", "Read"), ("t2", "Grep"), ("t3", "Edit"), ("t4", "Write"),
             ("t5", "NotebookEdit"), ("t6", "Bash"), ("t7", "PowerShell"), ("t8", "Agent"),
             ("t9", "WebFetch"), ("t10", "mcp__x__y"))
    write_session(transcripts, [
        prompt_line("Hello"),
        reply_line("r1", "2026-11-01T08:00:00Z", tools=calls),
        reply_line("r1", "2026-11-01T08:00:01Z", tools=calls[:3]),
    ])
    [row] = rows_of(transcripts, tmp_path / "usage")
    counts = [row[f"calls_{kind}"] for kind in ("read", "edit", "shell", "agent", "other")]
    assert counts == ["2", "3", "2", "1", "2"]


def test_compactions_and_hook_refusals_are_counted(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    write_session(transcripts, [
        prompt_line("Hello"),
        prompt_line("This session is being continued", isCompactSummary=True),
        tool_result_line("PreToolUse:Write hook error: The offline hook refuses this edit",
                         "2026-11-01T08:01:00Z", is_error=True),
        tool_result_line("PreToolUse:Bash hook error: `main` is only moved by the export",
                         "2026-11-01T08:02:00Z", is_error=True),
        tool_result_line("Exit code 1 a hook error in the output", "2026-11-01T08:03:00Z",
                         is_error=True),
        tool_result_line("PreToolUse:Edit hook error: quoted in a file", "2026-11-01T08:04:00Z",
                         is_error=False),
        reply_line("r1", "2026-11-01T08:05:00Z"),
    ])
    [row] = rows_of(transcripts, tmp_path / "usage")
    assert (row["compactions"], row["hook_refusals"]) == ("1", "2")


def test_running_twice_changes_nothing(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("build ticket 01"),
                                reply_line("r1", "2026-11-01T08:00:00Z")])
    write_subagent(transcripts, [prompt_line("Go"), reply_line("r2", "2026-11-02T08:00:00Z")],
                   "review-spec")
    names = (claude_usage.LOG_NAME, claude_usage.REPORT_NAME)
    claude_usage.update_usage_log(transcripts, usage)
    claude_usage.write_report(usage)
    first = [(usage / name).read_bytes() for name in names]
    claude_usage.update_usage_log(transcripts, usage)
    claude_usage.write_report(usage)
    assert [(usage / name).read_bytes() for name in names] == first


def test_rows_whose_transcripts_are_gone_are_kept_the_rest_rewritten(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("Hello", "2026-10-01T07:00:00Z"),
                                reply_line("r1", "2026-10-01T08:00:00Z")],
                  session=OTHER_SESSION)
    write_session(transcripts, [prompt_line("Hello"), reply_line("r2", "2026-11-01T08:00:00Z")])
    claude_usage.update_usage_log(transcripts, usage)
    (transcripts / f"{OTHER_SESSION}.jsonl").unlink()
    write_session(transcripts, [prompt_line("Hello"), reply_line("r2", "2026-11-01T08:00:00Z"),
                                reply_line("r3", "2026-11-01T09:00:00Z")])
    rows = rows_of(transcripts, usage)
    assert sorted((row["session"], row["requests"]) for row in rows) == sorted([
        (hash_of(OTHER_SESSION), "1"), (hash_of(SESSION), "2")])


def test_no_prompt_text_path_branch_or_title_reaches_the_log_or_page(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line(SECRET_PROMPT, origin=HUMAN),
                                reply_line("r1", "2026-11-01T08:00:00Z")])
    write_subagent(transcripts, [prompt_line(SECRET_PROMPT),
                                 reply_line("r2", "2026-11-01T08:00:00Z")], "review-spec")
    claude_usage.update_usage_log(transcripts, usage)
    claude_usage.write_report(usage)
    for name in (claude_usage.LOG_NAME, claude_usage.REPORT_NAME):
        text = (usage / name).read_text(encoding="utf-8")
        for secret in ("Quartzwhistle", "Lindenfeld", SESSION, AGENT, str(tmp_path),
                       tmp_path.name, "08:00", "toolu_x"):
            assert secret not in text, f"{name} holds {secret!r}"
        assert local_paths.findings_in(text, name) == []
    assert "build-07" in (usage / claude_usage.LOG_NAME).read_text(encoding="utf-8")


# --- What the tokens bought ------------------------------------------------------------------


def commit_files(repo: Path, files: dict[str, str], subject: str) -> None:
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8", newline="\n")
    claude_usage.git(repo, "add", "--all")
    claude_usage.git(repo, "commit", "--quiet", "-m", subject)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A git repo whose dev branch holds a commit with no ticket, then two tickets' commits."""
    repo = tmp_path / "repo"
    repo.mkdir()
    claude_usage.git(repo, "init", "--quiet", "--initial-branch=dev")
    claude_usage.git(repo, "config", "user.name", "Test")
    claude_usage.git(repo, "config", "user.email", "test@example.com")
    commit_files(repo, {"README.md": "# x\n", "tools/a.py": "a = 1\nb = 2\n"},
                 f"plan(v1): {SECRET_SUBJECT}")
    commit_files(repo, {
        "eda_helper/read.py": "def read():\n    return 1\n",
        "tests/toolbox/test_read.py": ("def test_one():\n    pass\n\n\n"
                                       "def test_two():\n    pass\n"),
        ".scratch/eda-helper-v1-build/issues/02-reading.md": "Status: resolved\n",
        "tools/a.py": "a = 1\n",
    }, f"feat(v1-build): {SECRET_SUBJECT} (ticket 02)")
    commit_files(repo, {"docs/guide.md": "# guide\nmore\n", "other.txt": "x\n"},
                 f"chore(v1): {SECRET_SUBJECT} (v1 ticket 05)")
    return repo


def test_a_ticket_s_commits_are_counted_by_area(repo: Path, tmp_path: Path) -> None:
    usage = tmp_path / "usage"
    claude_usage.update_output_log(repo, usage)
    rows = records_of(usage / claude_usage.OUTPUT_NAME)
    found = [(row["ticket"], row["area"], row["files"], row["added"], row["removed"],
              row["tests_added"]) for row in rows]
    assert found == [
        ("build-02", "eda_helper", "1", "2", "0", "0"),
        ("build-02", "tests", "1", "6", "0", "2"),
        ("build-02", "tools", "1", "0", "1", "0"),
        ("build-02", ".scratch", "1", "1", "0", "0"),
        ("v1-05", "docs", "1", "2", "0", "0"),
        ("v1-05", "other", "1", "1", "0", "0"),
    ]
    assert all(len(row["commit"]) >= 7 and len(row["date"]) == 10 for row in rows)


@pytest.mark.parametrize(("subject", "label"), [
    ("feat(v1-build): the page module (ticket 08)", "build-08"),
    ("chore(v1): the export to main (ticket 05)", "v1-05"),
    ("fix(v1-build): a fix (v1 ticket 03)", "v1-03"),
    ("plan(v1-build): ticket 48 adds new_run's notebook call, after 32", "-"),
])
def test_a_commit_s_ticket_comes_from_the_end_of_its_subject(subject: str, label: str) -> None:
    assert claude_usage.commit_ticket(subject) == label


def test_no_subject_or_author_reaches_the_output_log(repo: Path, tmp_path: Path) -> None:
    usage = tmp_path / "usage"
    claude_usage.update_output_log(repo, usage)
    text = (usage / claude_usage.OUTPUT_NAME).read_text(encoding="utf-8")
    assert "Quartzwhistle" not in text and "Test" not in text and "example.com" not in text


# --- The page --------------------------------------------------------------------------------


def test_the_page_reaches_nothing_and_passes_the_audit(tmp_path: Path, repo: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("build ticket 02"),
                                reply_line("r1", "2026-11-01T08:00:00Z")])
    claude_usage.update_usage_log(transcripts, usage)
    claude_usage.update_output_log(repo, usage)
    page = page_of(usage)
    assert offline_policy.external_references(page) == []
    assert " style=" not in page and "<svg" in page
    assert code_audit.audit(usage, audited=()) == []


def test_the_headline_shows_the_cost_and_what_it_bought(tmp_path: Path, repo: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [
        prompt_line("build ticket 02", origin=HUMAN),
        reply_line("r1", "2026-11-01T08:00:00Z", input_tokens=1_000_000, write_5m=0,
                   write_1h=0, read=0, output=0),
    ])
    claude_usage.update_usage_log(transcripts, usage)
    claude_usage.update_output_log(repo, usage)
    page = page_of(usage)
    headline = page.split('<div class="tiles">', 1)[1].split("</div></div>", 1)[0]
    price = claude_usage.PRICES[OPUS].input
    for shown in (f"${price:,.2f}", ">2<", ">8<", ">1<"):
        assert shown in headline
    assert f"${price / 2:,.2f}" in headline  # the cost over the two tickets resolved
    assert "Cost to replicate" in page and "Cache hit rate" in page


def test_work_with_no_ticket_has_a_stage_row_of_its_own(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("Tidy up"), reply_line("r1", "2026-11-01T08:00Z")])
    claude_usage.update_usage_log(transcripts, usage)
    assert claude_usage.STAGE_NAMES["-"] in page_of(usage)


def test_an_unpriced_model_is_shown_unpriced_never_at_nothing(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("Hello"),
                                reply_line("r1", "2026-11-01T08:00:00Z", model="claude-new-9")])
    claude_usage.update_usage_log(transcripts, usage)
    rows = claude_usage.read_usage_rows(usage / claude_usage.LOG_NAME)
    assert claude_usage.cost_of(rows[0]) is None
    page = page_of(usage)
    assert "claude-new-9" in page and "unpriced" in page
    assert "$0.00" not in page


def test_a_priced_model_costs_its_tokens_at_the_table_s_prices() -> None:
    price = claude_usage.PRICES[OPUS]
    row = claude_usage.UsageRow(
        date="2026-11-01", session="00000000", parent="-", agent="main", model=OPUS,
        ticket="-", requests=1, input=1_000_000, cache_write_5m=1_000_000,
        cache_write_1h=1_000_000, cache_read=1_000_000, output=1_000_000)
    assert claude_usage.cost_of(row) == pytest.approx(
        price.input + price.cache_write_5m + price.cache_write_1h + price.cache_read
        + price.output)


def test_the_page_says_the_price_table_s_date_and_source(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("Hello"), reply_line("r1", "2026-11-01T08:00:00Z")])
    claude_usage.update_usage_log(transcripts, usage)
    page = page_of(usage)
    assert claude_usage.PRICES_DATE in page and "claude-api skill" in page


def test_the_baseline_is_shown_only_when_the_user_wrote_one(tmp_path: Path) -> None:
    transcripts = tmp_path / "transcripts"
    usage = tmp_path / "usage"
    write_session(transcripts, [prompt_line("Hello"), reply_line("r1", "2026-11-01T08:00:00Z")])
    claude_usage.update_usage_log(transcripts, usage)
    assert "Baseline" not in page_of(usage)
    baseline = [{"label": "Analyst hours for the same work", "low": 120, "high": 200.5}]
    (usage / claude_usage.BASELINE_NAME).write_text(json.dumps(baseline), encoding="utf-8")
    page = page_of(usage)
    assert "Baseline" in page and "Analyst hours for the same work" in page
    assert "120" in page and "200.5" in page


def test_a_baseline_that_isn_t_a_list_of_label_low_high_is_refused(tmp_path: Path) -> None:
    usage = tmp_path / "usage"
    usage.mkdir()
    (usage / claude_usage.BASELINE_NAME).write_text('[{"label": "x", "low": "a lot"}]',
                                                     encoding="utf-8")
    with pytest.raises(ValueError, match="label, low, high"):
        claude_usage.write_report(usage)
