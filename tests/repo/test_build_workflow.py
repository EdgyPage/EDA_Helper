"""The build workflow and AGENTS.md run the tests through `tools/run_tests.py`'s levels.

`.claude/workflows/phased-build.js` is read as text (no test starts Node: the offline policy
allows no process here), and AGENTS.md by section.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".claude" / "workflows" / "phased-build.js"
AGENTS = ROOT / "AGENTS.md"
WORKFLOW_TEXT = WORKFLOW.read_text(encoding="utf-8")
AGENTS_TEXT = AGENTS.read_text(encoding="utf-8")
# A name for the build map's Checkpoints, which retired.
CHECKPOINT = re.compile(r"(?i)checkpoint")


def one_line(text: str) -> str:
    """`text` with each run of white space one space."""
    return " ".join(text.split())


def markdown_section(text: str, title: str) -> str:
    """The text of the `## title` section of `text`."""
    pattern = rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)"
    found = re.search(pattern, text, re.MULTILINE | re.DOTALL)
    assert found, title
    return found.group(1)


# --- the build workflow's scopes --------------------------------------------------------------

def test_the_workflow_s_nearby_scope_runs_run_tests_near_from_the_ticket_s_base() -> None:
    assert re.search(r"tools/run_tests\.py\"? near \$\{tip\}", WORKFLOW_TEXT)


def test_the_workflow_s_whole_scope_runs_run_tests_standard() -> None:
    assert re.search(r"tools/run_tests\.py\"? standard\b", WORKFLOW_TEXT)


def test_the_workflow_s_failed_scope_reruns_the_failing_tests_by_node_id() -> None:
    assert "failed.txt" in WORKFLOW_TEXT


def test_the_workflow_keeps_no_checkpoints_and_runs_whole_at_every_ticket_s_end() -> None:
    assert not CHECKPOINT.search(WORKFLOW_TEXT)
    assert "suiteUntilGreen(t, 'whole')" in WORKFLOW_TEXT


# --- AGENTS.md --------------------------------------------------------------------------------

def test_agents_md_s_checks_run_near_while_working_and_standard_before_each_commit() -> None:
    checks = one_line(markdown_section(AGENTS_TEXT, "Checks"))
    assert "tools/run_tests.py near" in checks
    assert "standard" in checks and "before each commit" in checks
    assert "`full`" in checks


def test_agents_md_s_checks_say_what_dev_yml_and_nightly_yml_run() -> None:
    checks = one_line(markdown_section(AGENTS_TEXT, "Checks"))
    assert ".github/workflows/dev.yml" in checks and ".github/workflows/nightly.yml" in checks
    assert "memory" in checks and "nightly" in checks


def test_agents_md_names_no_checkpoints_and_no_repo_wide_full_after_a_build_stage() -> None:
    text = one_line(AGENTS_TEXT)
    assert not CHECKPOINT.search(text)
    assert "build stage's tickets are merged" not in text
    assert "pytest --full" not in text


def test_agents_md_s_first_step_reads_ci_and_writes_its_record() -> None:
    text = one_line(AGENTS_TEXT)
    assert "gh run list" in text
    assert "run_tests.py history" in text


def test_agents_md_s_opening_lists_nightly_yml_among_what_main_holds() -> None:
    opening = one_line(AGENTS_TEXT.split("\n## ", 1)[0])
    assert ".github/workflows/nightly.yml" in opening


def test_agents_md_names_the_one_hook_dispatcher() -> None:
    assert ".claude/hooks/dispatch.py" in AGENTS_TEXT


INSTRUCTIONS = ("AGENTS.md", "docs/agents/*.md", ".claude/agents/*.md", "tests/conftest.py")


def test_no_instruction_names_the_build_map_s_checkpoints_or_a_check_after_each_stage() -> None:
    naming = []
    for pattern in INSTRUCTIONS:
        for path in sorted(ROOT.glob(pattern)):
            text = one_line(path.read_text(encoding="utf-8"))
            if re.search(r"\[Checkpoints\]|map\.md#checkpoints|after each build stage", text):
                naming.append(path.relative_to(ROOT).as_posix())
    assert naming == []
