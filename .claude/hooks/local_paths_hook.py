"""PreToolUse hook: no commit that would hold a local path or a personal detail, and none by
a personal email.

No tracked file names a folder of someone's computer, the user's folder name or an email
(AGENTS.md, "Records stay local, and git holds no local path"). When Claude runs a
`git commit`, this reads the files the commit would hold with `tools/local_paths.py`, the one
reader of that rule, and refuses the commit, saying where each one is.

- **The index:** every added, copied or modified file, read as it is on disk.
- **`git commit -a` or `--all`**, or a command that also runs `git add`, which the index doesn't
  show yet: every modified and every untracked, not-ignored file as well.
- **Who the commit is by:** the author's and committer's emails, as git works them out, must
  be the no-reply address GitHub gives the account (`<id>+<name>@users.noreply.github.com`),
  since every commit pushed to the public repo shows them.
- **A push:** every commit it sends, from the branch's upstream (or `main`, before it has one)
  to `HEAD`, by that address too, so a commit made any other way can't reach GitHub with one.

It runs git through `drift_list.git`, the hooks' one way to git, which gives nothing when git
fails: then the commit goes through, and so does one made any other way (by the user's own
hand), which the test that reads every tracked file catches. Ported from SQL-Composer's hook of
the same name.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from drift_list import MAKES_A_COMMIT, PUSHES, git
from hook_io import cwd_of, deny, first_findings, read_hook_input, text_field, tool_input_of

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import local_paths  # noqa: E402

# `git commit` alone: the same words `MAKES_A_COMMIT` reads, with commit the only subcommand.
COMMIT = re.compile(MAKES_A_COMMIT.pattern.replace(
    "(commit|merge|pull|cherry-pick|revert|am|rebase)", "commit"))
# A command that runs `git add` or `git stage`, or `git commit -a` or `--all`.
ADDS_ON_THE_WAY = re.compile(
    r"(?<![\w.])git\b[^;&|\n]*\b(add|stage)\b"
    r"|(?<![\w.])git\b[^;&|\n]*\bcommit\b[^;&|\n]*\s(-[a-zA-Z]*a[a-zA-Z]*|--all)(\s|$)")
# Who the next commit is by, as git works it out from its config and environment.
IDENTITIES = ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT")
IDENT_EMAIL = re.compile(r"<([^>]*)>")
NO_REPLY_HOW = ("Commit as the no-reply address GitHub gives the account, "
                "<id>+<name>@users.noreply.github.com, set in this repo with "
                "`git config user.email <that address>`")
# Each finding goes into Claude's context as one plain line (see hook_io), and only so many.
SHOWN = 12
LONGEST_LINE = 160


def paths(repo: Path, *args: str) -> list[str]:
    """The paths git prints, NUL-separated, for `args` in `repo`."""
    return [name for name in git(repo, *args, "-z").split("\0") if name]


def files_to_read(repo: Path, command: str) -> list[tuple[str, bytes]]:
    """Each file the commit `command` would hold, as `(path, bytes)` read from `repo`."""
    names = paths(repo, "diff", "--cached", "--name-only", "--diff-filter=ACM")
    if ADDS_ON_THE_WAY.search(command):
        names += paths(repo, "ls-files", "--modified", "--others", "--exclude-standard")
    return [(name, (repo / name).read_bytes()) for name in dict.fromkeys(names)
            if (repo / name).is_file()]


def commit_emails(repo: Path) -> list[str]:
    """The author's and committer's emails the next commit in `repo` would carry."""
    found = (IDENT_EMAIL.search(git(repo, "var", name)) for name in IDENTITIES)
    return [match.group(1) for match in found if match]


def commits_by_a_personal_email(repo: Path) -> int:
    """How many of the commits a push of this branch sends carry a personal email as author
    or committer: from its upstream to HEAD, or from `main` before it has one."""
    base = "@{upstream}" if git(repo, "rev-parse", "--abbrev-ref", "@{upstream}") else "main"
    count = 0
    for line in git(repo, "log", "--format=%ae %ce", f"{base}..HEAD").splitlines():
        if not all(local_paths.is_shareable_email(email) for email in line.split()):
            count += 1
    return count


def refusal(tool_input: dict[str, object], cwd: str,
            names: tuple[str, ...] | None = None) -> str | None:
    """Why this call is refused, or None to let it through. `names` is the user's folder
    names, `local_paths.own_names()` when not given. No email is repeated in the refusal."""
    command = text_field(tool_input, "command")
    repo = Path(cwd)
    reasons = []
    if COMMIT.search(command):
        if not all(local_paths.is_shareable_email(email) for email in commit_emails(repo)):
            reasons.append("This commit would be by a personal email, which the public repo's "
                           f"history must not show (AGENTS.md). {NO_REPLY_HOW}.")
        found = local_paths.scan_files(files_to_read(repo, command), names)
        if found:
            shown = first_findings(found, SHOWN, LONGEST_LINE)
            reasons.append("This commit would hold a local path or a personal detail, which "
                           "git must not hold (AGENTS.md). Write each path relative to the "
                           "repo, or as <user folder> or <scratchpad>, and leave out names and "
                           "emails: "
                           + "; ".join(shown))
    if PUSHES.search(command):
        count = commits_by_a_personal_email(repo)
        if count:
            reasons.append(f"This push would send {count} commit(s) by a personal email, which "
                           "the public repo's history must not show (AGENTS.md). Rewrite their "
                           "author and committer to the no-reply address before pushing. "
                           f"{NO_REPLY_HOW}.")
    return " ".join(reasons) or None


def main() -> None:
    hook = read_hook_input()
    why = refusal(tool_input_of(hook), cwd_of(hook))
    if why:
        deny(why)


if __name__ == "__main__":
    main()
