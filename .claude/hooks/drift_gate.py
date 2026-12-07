"""PreToolUse hook: no push of dev while a commit it pushes has had no drift review.

A drift review runs once, when a session's planned work is done, over every commit the push
would send that touches a watched path: one subagent on Sonnet for all of them, not one a
commit (SQL-Composer's lesson: a reviewer on every commit was most of the maintainers' cost).
So this hook asks nothing after a commit; it refuses a `git push` from dev while any such
commit has no line under "Reviewed commits" in `.scratch/drift.md`, or any item there is open,
and says what to run.

The user may skip the review for a small push: `DRIFT_REVIEW=skip git push ...` goes through,
and the commits it sends stay unreviewed. The export to `main` refuses on its own while an
item is open.
"""

from __future__ import annotations

from pathlib import Path

from drift_list import (
    DRIFT_LIST,
    PUSHES,
    REVIEWER_BRIEF,
    changed_paths,
    git,
    is_same_commit,
    new_commits,
    open_items,
    reviewed_commits,
    watched_paths_of,
)
from hook_io import cwd_of, deny, read_hook_input, text_field, tool_input_of

SKIP = "DRIFT_REVIEW=skip"
# The most commits a refusal names one by one; more are given as their range.
MOST_NAMED = 40


def unreviewed(repo: str | Path, drift_text: str) -> list[str]:
    """Each commit the push would send, oldest first, that touches a watched path and has no
    review line yet."""
    reviewed = reviewed_commits(drift_text)
    found = []
    for commit in new_commits(repo):
        if any(is_same_commit(commit, done) for done in reviewed):
            continue
        message = git(repo, "log", "-1", "--format=%B", commit)
        if watched_paths_of(changed_paths(repo, commit), message):
            found.append(commit[:7])
    return found


def refusal(commits: list[str], items: list[str]) -> str | None:
    """Why the push waits, and what to run, or None to let it through."""
    reasons = []
    if commits:
        named = " ".join(commits)
        if len(commits) > MOST_NAMED:
            named = (f"{commits[0]}^..{commits[-1]} (each of the {len(commits)} that touches "
                     "a watched path)")
        reasons.append(
            f"Before this push, run one drift review over the {len(commits)} commit(s) it "
            f"sends that touch watched paths: one drift reviewer as AGENTS.md specifies with "
            f"the prompt \"Read {REVIEWER_BRIEF.as_posix()} and follow it for commits "
            f"{named}.\" Fix any item it opens as your next commits, then push.")
    if items:
        reasons.append(
            f"Drift items {', '.join(items)} are open in {DRIFT_LIST.as_posix()}: fix them, or "
            "close a false alarm with a `No-drift:` line.")
    if not reasons:
        return None
    reasons.append(f"Only if the user said to skip the review for this push: {SKIP} git "
                   "push ...")
    return " ".join(reasons)


def main() -> None:
    hook = read_hook_input()
    command = text_field(tool_input_of(hook), "command")
    why = command_refusal(command, cwd_of(hook))
    if why:
        deny(why)


def command_refusal(command: str, cwd: str) -> str | None:
    """Check the outgoing dev commits before a push."""
    if not PUSHES.search(command) or SKIP in command:
        return None
    if git(cwd, "rev-parse", "--abbrev-ref", "HEAD") != "dev":
        return None
    repo = Path(git(cwd, "rev-parse", "--show-toplevel"))
    drift_file = repo / DRIFT_LIST
    drift_text = drift_file.read_text(encoding="utf-8") if drift_file.exists() else ""
    return refusal(unreviewed(repo, drift_text), [item for item, _ in open_items(drift_text)])


if __name__ == "__main__":
    main()
