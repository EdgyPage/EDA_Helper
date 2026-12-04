# Beginner reader: main's README, ticket 05

Run 2026-12-03 by `.claude/agents/beginner-reader.md` (Opus), over the first draft of
`docs/main-readme.md` and the files main ships beside it (`CHANGES.md`, `LICENSE`,
`requirements.txt`, the pasted `eda_helper/`). Advisory only. Its eleven stops, each with what
this ticket did:

1. Capitalized words (Report, Toolbox, Workflows, Study) read as undefined terms. **Done:** the
   intro uses plain words; Toolbox, Statistics guide and Copilot files are defined where used.
2. It never said what 0.1.0 is for, or whether to call the other names. **Done:** "This version
   is for setting up only", and nothing more to run after the self-check.
3. It said the Statistics guide explains each method, but `guide.html` is a placeholder.
   **Done:** "In this version it holds no entries yet."
4. "`copilot/`, once a version ships it" was unclear. **Done:** "not in this version".
5. "At the top of its list" was ambiguous, and `pip list` may show another environment.
   **Done:** a notebook cell prints the five libraries' versions.
6. The self-check said "every library in `pip list`"; `requirements.txt` pins more than five.
   **Done:** only the five count, the rest are what they need in turn.
7. `requirements.txt` says "Install with: pip install -r", against the README's "ask whoever
   looks after the workspace", and carries dev's notes (ticket 01, CI, floor). **Not changed
   here:** `requirements.txt` is ticket 04's file; left to the user as a follow-up.
8. `requirements.txt` doesn't say what is lost without pyarrow and matplotlib. **Not changed
   here**, as 7.
9. "Tested only at those versions and the newest" read as if versions between were untested.
   **Done:** "tested at the version `requirements.txt` gives and at the newest release, and not
   below", with "or newer" ready.
10. `__init__` says to import it first; the README didn't, nor how to recover from the warning.
    **Done:** step 2, "Import it first", with the restart-the-kernel branch.
11. No step for a version mismatch. **Done:** step 1's branch, paste the folder from this
    download.

Its one change that would help most: name exactly the five libraries and give a cell that checks
them (done), and make `requirements.txt` agree with the README (item 7, the user's follow-up).
